from __future__ import annotations

import math

from ..models import Asset, ClientMandate, Portfolio, Trade


def _finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


class RiskAgent:
    """Fail-closed pre-trade controls evaluated against the latest account state."""

    def validate(
        self,
        mandate: ClientMandate,
        portfolio: Portfolio,
        trade: Trade,
        prices: dict[Asset, float],
        turnover_used: float = 0.0,
    ) -> tuple[bool, str]:
        if trade.client_id != mandate.client_id or trade.client_id != portfolio.client_id:
            return False, "client/mandate identity mismatch"
        if not isinstance(trade.asset, Asset) or trade.asset == Asset.CASH or trade.asset not in mandate.target_weights:
            return False, "unauthorized asset"
        if trade.side not in {"BUY", "SELL"}:
            return False, "invalid order side"
        if not all(_finite_number(value) for value in (trade.units, trade.price, turnover_used)):
            return False, "non-finite or non-numeric order/turnover value"
        if trade.units <= 0 or trade.price <= 0 or turnover_used < 0:
            return False, "invalid order fields"

        # Reject unexpected ledger keys before any downstream code assumes
        # that every holding key is a known asset enum.
        if any(not isinstance(asset, Asset) for asset in portfolio.units):
            return False, "unsupported asset key in portfolio ledger"

        # Validate the complete mark set and ledger before market_value() can
        # index prices or perform arithmetic on untrusted account state.
        for asset in Asset:
            market_price = prices.get(asset)
            if not _finite_number(market_price) or market_price <= 0:
                return False, f"missing or invalid market price for {asset.value}"
            units = portfolio.units.get(asset, 0.0)
            if not _finite_number(units) or units < -1e-10:
                return False, f"invalid or short position in {asset.value}"
        if not _finite_number(portfolio.cash) or portfolio.cash < -1e-7:
            return False, "invalid portfolio cash"

        market_price = prices[trade.asset]
        if market_price != trade.price:
            return False, "stale or invalid execution price"

        notional = trade.units * trade.price
        if not _finite_number(notional):
            return False, "invalid order notional"
        total = portfolio.market_value(prices)
        if not _finite_number(total) or total <= 0:
            return False, "invalid portfolio value"
        if turnover_used + notional > total * mandate.max_monthly_turnover + 1e-7:
            return False, "monthly turnover limit exceeded"

        if trade.side == "BUY":
            projected_cash = portfolio.cash - notional
            if projected_cash < -1e-7:
                return False, "insufficient cash"
            if projected_cash / total + 1e-7 < mandate.min_cash_weight:
                return False, "minimum cash reserve would be breached"
            projected_value = (portfolio.units.get(trade.asset, 0.0) + trade.units) * market_price
            if projected_value / total > mandate.max_single_asset_weight + 1e-7:
                return False, "single-asset concentration limit exceeded"
            if portfolio.peak_value > 0:
                drawdown = max(0.0, 1.0 - total / portfolio.peak_value)
                if drawdown >= mandate.max_drawdown:
                    return False, "risk-increasing buy blocked by drawdown policy"
        elif portfolio.units.get(trade.asset, 0.0) + 1e-10 < trade.units:
            return False, "insufficient units"

        return True, "risk checks passed"
