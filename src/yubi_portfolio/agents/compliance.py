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
