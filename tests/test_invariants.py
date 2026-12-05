import math

import pytest

from yubi_portfolio.engine import PortfolioOrchestrator
from yubi_portfolio.invariants import InvariantViolation, assert_portfolio_invariants
from yubi_portfolio.models import Asset, ClientMandate, Portfolio


def test_mandate_weights_must_sum_to_one():
    with pytest.raises(ValueError):
        ClientMandate("C-1", "balanced", {Asset.EQUITY: 0.8, Asset.CASH: 0.1})


def test_simulation_returns_actual_portfolios_that_satisfy_invariants():
    report = PortfolioOrchestrator(seed=123).run(50, 24)
    mandates = {m.client_id: m for m in PortfolioOrchestrator.create_mandates(50)}
    assert report.final_aum > 0
    assert len(report.final_portfolios) == 50
    for client_id, portfolio in report.final_portfolios.items():
        assert_portfolio_invariants(mandates[client_id], portfolio, report.final_prices)


def test_invalid_simulation_parameters_fail_fast():
    with pytest.raises(ValueError):
        PortfolioOrchestrator().run(2, 0)


def test_mandate_rejects_invalid_risk_limits():
    with pytest.raises(ValueError):
        ClientMandate("C-2", "balanced", {Asset.EQUITY: 0.8, Asset.CASH: 0.2}, max_single_asset_weight=0)


def test_mandate_rejects_nan_weights():
    with pytest.raises(ValueError):
        ClientMandate("C-3", "balanced", {Asset.EQUITY: math.nan, Asset.CASH: 0.2})


def test_invariant_rejects_negative_position():
    mandate = ClientMandate("C-4", "balanced", {
        Asset.EQUITY: 0.45, Asset.BONDS: 0.30, Asset.GOLD: 0.10, Asset.CASH: 0.15
    })
    portfolio = Portfolio("C-4", 1_000.0)
    portfolio.units[Asset.EQUITY] = -1.0
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    with pytest.raises(InvariantViolation, match="short position"):
        assert_portfolio_invariants(mandate, portfolio, prices)


def test_invariant_rejects_non_finite_cash():
    mandate = ClientMandate("C-5", "balanced", {
        Asset.EQUITY: 0.45, Asset.BONDS: 0.30, Asset.GOLD: 0.10, Asset.CASH: 0.15
    })
    portfolio = Portfolio("C-5", math.nan)
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    with pytest.raises(InvariantViolation, match="cash"):
        assert_portfolio_invariants(mandate, portfolio, prices)


@pytest.mark.parametrize("bad_price", [math.nan, math.inf, -1.0, "invalid"])
def test_invariant_rejects_invalid_market_marks_as_invariant_violation(bad_price):
    mandate = ClientMandate("C-6", "balanced", {
        Asset.EQUITY: 0.45, Asset.BONDS: 0.30, Asset.GOLD: 0.10, Asset.CASH: 0.15
    })
    portfolio = Portfolio("C-6", 1_000.0)
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    prices[Asset.GOLD] = bad_price
    with pytest.raises(InvariantViolation, match="invalid price"):
        assert_portfolio_invariants(mandate, portfolio, prices)


def test_invariant_rejects_missing_market_mark_as_invariant_violation():
    mandate = ClientMandate("C-7", "balanced", {
        Asset.EQUITY: 0.45, Asset.BONDS: 0.30, Asset.GOLD: 0.10, Asset.CASH: 0.15
    })
    portfolio = Portfolio("C-7", 1_000.0)
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.CASH: 1.0}
    with pytest.raises(InvariantViolation, match="invalid price"):
        assert_portfolio_invariants(mandate, portfolio, prices)


def test_invariant_rejects_unknown_portfolio_ledger_key():
    mandate = ClientMandate("C-8", "balanced", {
        Asset.EQUITY: 0.45, Asset.BONDS: 0.30, Asset.GOLD: 0.10, Asset.CASH: 0.15
    })
    portfolio = Portfolio("C-8", 1_000.0)
    portfolio.units["UNLISTED_ASSET"] = 1.0
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    with pytest.raises(InvariantViolation, match="asset key"):
        assert_portfolio_invariants(mandate, portfolio, prices)
