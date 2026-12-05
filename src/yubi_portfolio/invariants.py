from __future__ import annotations

import math
from collections.abc import Mapping

from .models import Asset, ClientMandate, Portfolio


class InvariantViolation(RuntimeError):
    """Raised when a portfolio state violates a non-negotiable accounting invariant."""


def _finite_number(value: object) -> bool:
    return isinstance(value, (int, float)) and math.isfinite(value)


def assert_portfolio_invariants(
    mandate: ClientMandate,
    portfolio: Portfolio,
    prices: Mapping[Asset, float],
) -> None:
    """Validate accounting, identity, and position-integrity invariants.

    Cash-floor and concentration limits are pre-trade policy controls. They can
    temporarily drift after market repricing, so RiskAgent enforces them when
    deciding whether a new order may increase exposure.
    """
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise InvariantViolation(message)

    require(portfolio.client_id == mandate.client_id, "portfolio/mandate identity mismatch")
    require(all(isinstance(asset, Asset) for asset in portfolio.units), "unsupported asset key in portfolio ledger")
    require(_finite_number(portfolio.cash) and portfolio.cash >= -1e-7, "cash must be finite and non-negative")
    require(_finite_number(portfolio.peak_value) and portfolio.peak_value >= 0, "peak value must be finite and non-negative")
    for asset in Asset:
        price = prices.get(asset)
        require(_finite_number(price) and price > 0, f"invalid price for {asset.value}")
        units = portfolio.units.get(asset, 0.0)
        require(_finite_number(units) and units >= -1e-12, f"invalid or short position in {asset.value}")
        if asset != Asset.CASH and units > 1e-12:
            require(asset in mandate.target_weights, f"holding in unauthorized asset {asset.value}")

    total = portfolio.market_value(prices)
    require(_finite_number(total) and total > 0, "portfolio value must be finite and positive")
    weights = portfolio.weights(prices)
    require(all(_finite_number(weight) and weight >= -1e-9 for weight in weights.values()), "portfolio weights must be finite and non-negative")
    require(abs(sum(weights.values()) - 1.0) < 1e-7, "portfolio weights must sum to one")
