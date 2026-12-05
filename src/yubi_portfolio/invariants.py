from __future__ import annotations

import math
from collections.abc import Mapping

from .models import Asset, ClientMandate, Portfolio


class InvariantViolation(RuntimeError):
    """Raised when a portfolio state violates a non-negotiable system invariant."""


def assert_portfolio_invariants(
    mandate: ClientMandate,
    portfolio: Portfolio,
    prices: Mapping[Asset, float],
) -> None:
    """Validate the complete post-trade portfolio state; never rely on optimizable assert statements."""
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise InvariantViolation(message)

    require(portfolio.client_id == mandate.client_id, "portfolio/mandate identity mismatch")
    require(math.isfinite(portfolio.cash) and portfolio.cash >= -1e-7, "cash must be finite and non-negative")
    require(math.isfinite(portfolio.peak_value) and portfolio.peak_value >= 0, "peak value must be finite and non-negative")
    for asset in Asset:
        price = prices.get(asset)
        require(price is not None and math.isfinite(price) and price > 0, f"invalid price for {asset.value}")
        units = portfolio.units.get(asset, 0.0)
        require(math.isfinite(units) and units >= -1e-12, f"invalid or short position in {asset.value}")
        if asset != Asset.CASH and units > 1e-12:
            require(asset in mandate.target_weights, f"holding in unauthorized asset {asset.value}")

    total = portfolio.market_value(prices)
    require(math.isfinite(total) and total > 0, "portfolio value must be finite and positive")
    weights = portfolio.weights(prices)
    require(abs(sum(weights.values()) - 1.0) < 1e-7, "portfolio weights must sum to one")
    require(weights[Asset.CASH] + 1e-7 >= mandate.min_cash_weight, "minimum cash reserve violated")
    for asset, weight in weights.items():
        if asset != Asset.CASH:
            require(weight <= mandate.max_single_asset_weight + 1e-7, f"concentration limit violated for {asset.value}")
