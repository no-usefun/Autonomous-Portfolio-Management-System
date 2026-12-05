from __future__ import annotations

import math

from ..models import Asset, ClientMandate, ComplianceDecision, Portfolio, Trade


def _finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


class ComplianceAgent:
    """Independent, fail-closed mandate and suitability gate."""

    def review(
        self,
        mandate: ClientMandate,
        portfolio: Portfolio,
        trade: Trade,
        prices: dict[Asset, float],
    ) -> ComplianceDecision:
        if trade.client_id != mandate.client_id or trade.client_id != portfolio.client_id:
            return ComplianceDecision(False, "client/mandate identity mismatch")
        if not isinstance(trade.asset, Asset) or trade.asset == Asset.CASH or trade.asset not in mandate.target_weights:
            return ComplianceDecision(False, "asset is not authorized by mandate")
        if trade.side not in {"BUY", "SELL"}:
            return ComplianceDecision(False, "invalid order side")
        if not _finite_number(trade.units) or not _finite_number(trade.price):
            return ComplianceDecision(False, "non-finite or non-numeric order fields")
        if trade.units <= 0 or trade.price <= 0:
            return ComplianceDecision(False, "invalid order fields")
        market_price = prices.get(trade.asset)
        if not _finite_number(market_price) or market_price <= 0 or market_price != trade.price:
            return ComplianceDecision(False, "stale or invalid execution price")
        if trade.side == "BUY" and mandate.target_weights.get(trade.asset, 0.0) <= 0:
            return ComplianceDecision(False, "buy is unsuitable for a zero-target asset")
        if trade.side == "SELL" and portfolio.units.get(trade.asset, 0.0) + 1e-10 < trade.units:
            return ComplianceDecision(False, "sale exceeds client holdings")
        return ComplianceDecision(True, "mandate checks passed")

    def audit_execution(
        self,
        mandate: ClientMandate,
        portfolio: Portfolio,
        trade: Trade,
        prices: dict[Asset, float],
    ) -> ComplianceDecision:
        """Independently audit the resulting account state after a simulated fill.

        This is deliberately separate from the pre-trade review: it detects a
        trade that was filled despite violating client suitability controls.
        """
        if trade.client_id != mandate.client_id or trade.client_id != portfolio.client_id:
            return ComplianceDecision(False, "post-fill client/mandate identity mismatch")
        if not isinstance(trade.asset, Asset) or trade.asset == Asset.CASH or trade.asset not in mandate.target_weights:
            return ComplianceDecision(False, "post-fill unauthorized asset")
        if trade.side not in {"BUY", "SELL"}:
            return ComplianceDecision(False, "post-fill invalid order side")
        if not _finite_number(trade.units) or not _finite_number(trade.price) or trade.units <= 0 or trade.price <= 0:
            return ComplianceDecision(False, "post-fill invalid order fields")
        for asset in Asset:
            mark = prices.get(asset)
            if not _finite_number(mark) or mark <= 0:
                return ComplianceDecision(False, f"post-fill missing or invalid market price for {asset.value}")
        market_price = prices[trade.asset]
        if market_price != trade.price:
            return ComplianceDecision(False, "post-fill stale or invalid execution price")
        if trade.side == "BUY" and mandate.target_weights.get(trade.asset, 0.0) <= 0:
            return ComplianceDecision(False, "executed buy breached zero-target asset restriction")

        for asset, units in portfolio.units.items():
            if not isinstance(asset, Asset):
                return ComplianceDecision(False, "post-fill unsupported asset key in portfolio ledger")
            if not _finite_number(units) or units < -1e-10:
                return ComplianceDecision(False, f"post-fill invalid or short position in {asset.value}")
            if asset != Asset.CASH and units > 1e-10 and asset not in mandate.target_weights:
                return ComplianceDecision(False, f"post-fill unauthorized holding in {asset.value}")

        total = portfolio.market_value(prices)
        if not _finite_number(total) or total <= 0 or not _finite_number(portfolio.cash) or portfolio.cash < -1e-7:
            return ComplianceDecision(False, "post-fill invalid portfolio value or cash")

        if trade.side == "BUY":
            cash_weight = portfolio.cash / total
            if cash_weight + 1e-7 < mandate.min_cash_weight:
                return ComplianceDecision(False, "executed buy breached minimum cash reserve")
            asset_weight = portfolio.units.get(trade.asset, 0.0) * market_price / total
            if asset_weight > mandate.max_single_asset_weight + 1e-7:
                return ComplianceDecision(False, "executed buy breached single-asset concentration limit")
            if portfolio.peak_value > 0:
                drawdown = max(0.0, 1.0 - total / portfolio.peak_value)
                if drawdown >= mandate.max_drawdown:
                    return ComplianceDecision(False, "executed buy breached drawdown policy")

        return ComplianceDecision(True, "post-fill compliance audit passed")
