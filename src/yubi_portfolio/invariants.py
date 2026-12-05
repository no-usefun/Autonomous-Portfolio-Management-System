from __future__ import annotations

from .models import Asset, ClientMandate, Portfolio


def assert_portfolio_invariants(mandate: ClientMandate, portfolio: Portfolio, prices: dict[Asset, float]) -> None:
    """Raise AssertionError when basic accounting and cash-floor invariants fail."""
    assert portfolio.client_id == mandate.client_id
    assert portfolio.cash >= -1e-7, "cash must never become negative"
    assert all(units >= -1e-12 for units in portfolio.units.values()), "short positions are prohibited"
    total = portfolio.market_value(prices)
    assert total >= -1e-7, "portfolio value must be non-negative"
    weights = portfolio.weights(prices)
    assert all(weight >= -1e-9 for weight in weights.values())
    if total > 0:
        assert abs(sum(weights.values()) - 1.0) < 1e-7
        assert weights.get(Asset.CASH, 0.0) + 1e-7 >= mandate.min_cash_weight
