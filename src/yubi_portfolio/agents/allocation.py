from __future__ import annotations

from ..models import Asset, ClientMandate, Portfolio, Trade


class AllocationAgent:
    """Creates deterministic rebalance proposals for one client mandate."""

    def propose(self, mandate: ClientMandate, portfolio: Portfolio, prices: dict[Asset, float], month: int) -> list[Trade]:
        total = portfolio.market_value(prices)
        if total <= 0:
            return []
        current = portfolio.weights(prices)
        turnover_budget = total * mandate.max_monthly_turnover
        proposals: list[Trade] = []
        # Sell overweight positions first so proceeds can fund purchases.
        for asset in (Asset.EQUITY, Asset.BONDS, Asset.GOLD):
            target = mandate.target_weights.get(asset, 0.0)
            delta_value = target * total - current.get(asset, 0.0) * total
            if delta_value < -1e-8:
                notional = min(-delta_value, turnover_budget)
                units = notional / prices[asset]
                if units > 1e-10:
                    proposals.append(Trade(mandate.client_id, asset, "SELL", units, prices[asset], f"rebalance month {month}"))
                    turnover_budget -= notional
        for asset in (Asset.EQUITY, Asset.BONDS, Asset.GOLD):
            target = mandate.target_weights.get(asset, 0.0)
            delta_value = target * total - current.get(asset, 0.0) * total
            if delta_value > 1e-8 and turnover_budget > 1e-8:
                notional = min(delta_value, turnover_budget)
                units = notional / prices[asset]
                if units > 1e-10:
                    proposals.append(Trade(mandate.client_id, asset, "BUY", units, prices[asset], f"rebalance month {month}"))
                    turnover_budget -= notional
        return proposals
