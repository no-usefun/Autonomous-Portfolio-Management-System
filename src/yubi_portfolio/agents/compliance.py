from __future__ import annotations

from ..models import Asset, ClientMandate, ComplianceDecision, Portfolio, Trade


class ComplianceAgent:
    """Independent fail-closed mandate and suitability gate."""

    def review(self, mandate: ClientMandate, portfolio: Portfolio, trade: Trade, prices: dict[Asset, float]) -> ComplianceDecision:
        if trade.client_id != mandate.client_id or trade.client_id != portfolio.client_id:
            return ComplianceDecision(False, "client/mandate identity mismatch")
        if trade.asset not in mandate.target_weights or trade.asset == Asset.CASH:
            return ComplianceDecision(False, "asset is not authorized by mandate")
        if trade.side not in {"BUY", "SELL"} or trade.units <= 0 or trade.price <= 0:
            return ComplianceDecision(False, "invalid order fields")
        if prices.get(trade.asset) != trade.price:
            return ComplianceDecision(False, "stale or mismatched execution price")
        if trade.side == "BUY" and mandate.target_weights.get(trade.asset, 0.0) <= 0:
            return ComplianceDecision(False, "buy is unsuitable for a zero-target asset")
        return ComplianceDecision(True, "mandate checks passed")
