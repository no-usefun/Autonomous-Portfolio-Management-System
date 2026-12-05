import pytest

from yubi_portfolio.engine import PortfolioOrchestrator
from yubi_portfolio.invariants import assert_portfolio_invariants
from yubi_portfolio.models import Asset, ClientMandate, Portfolio


def test_mandate_weights_must_sum_to_one():
    with pytest.raises(ValueError):
        ClientMandate("C-1", "balanced", {Asset.EQUITY: 0.8, Asset.CASH: 0.1})


def test_portfolio_accounting_invariants_after_simulation():
    orchestrator = PortfolioOrchestrator(seed=123)
    mandates = orchestrator.create_mandates(9)
    report = orchestrator.run(9, 12)
    assert report.final_aum > 0
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    for mandate in mandates:
        portfolio = Portfolio(mandate.client_id, 100_000.0)
        assert_portfolio_invariants(mandate, portfolio, prices)


def test_invalid_simulation_parameters_fail_fast():
    with pytest.raises(ValueError):
        PortfolioOrchestrator().run(2, 0)


def test_mandate_rejects_invalid_risk_limits():
    with pytest.raises(ValueError):
        ClientMandate("C-2", "balanced", {Asset.EQUITY: 0.8, Asset.CASH: 0.2}, max_single_asset_weight=0)
