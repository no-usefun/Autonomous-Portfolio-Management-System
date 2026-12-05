from __future__ import annotations

from ..models import Asset, ClientMandate, Portfolio, Trade


class RiskAgent:
    """Pre-trade financial-control checks; rejects rather than clips orders."""

    def validate(self, mandate: ClientMandate, portfolio: Portfolio, trade: Trade, prices: dict[Asset, float]) -> tuple[bool, str]:
        if trade.client_id != mandate.client_id or trade.client_id != portfolio.client_id:
            return False, "client/mandate identity mismatch"
        if trade.asset not in mandate.target_weights or trade.asset == Asset.CASH:
            return False, "unauthorized asset"
        if trade.side not in {"BUY", "SELL"} or trade.units <= 0 or trade.price <= 0:
            return False, "invalid order fields"
        if prices.get(trade.asset) != trade.price:
            return False, "stale or mismatched execution price"
        notional = trade.units * trade.price
        if trade.side == "BUY" and portfolio.cash + 1e-8 < notional:
            return False, "insufficient cash"
        if trade.side == "SELL" and portfolio.units.get(trade.asset, 0.0) + 1e-10 < trade.units:
            return False, "insufficient units"
        if trade.side == "BUY":
            projected_units = portfolio.units.get(trade.asset, 0.0) + trade.units
            projected_value = projected_units * prices[trade.asset]
            projected_total = portfolio.market_value(prices)
            projected_weight = projected_value / projected_total if projected_total > 0 else 1.0
            if projected_weight > mandate.max_single_asset_weight + 1e-9:
                return False, "single-asset concentration limit exceeded"
        if trade.side == "BUY" and portfolio.peak_value > 0:
            drawdown = max(0.0, 1.0 - portfolio.market_value(prices) / portfolio.peak_value)
            if drawdown >= mandate.max_drawdown:
                return False, "buy blocked by drawdown policy"
        return True, "risk checks passed"
