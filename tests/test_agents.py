import math

import pytest

from yubi_portfolio.agents import ComplianceAgent, ExecutionAgent, RiskAgent
from yubi_portfolio.engine import PortfolioOrchestrator
from yubi_portfolio.models import Asset, ClientMandate, Portfolio, Trade


def setup_case():
    mandate = PortfolioOrchestrator.create_mandates(2)[0]
    portfolio = Portfolio(mandate.client_id, 10_000.0)
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    return mandate, portfolio, prices


def test_no_short_selling():
    mandate, portfolio, prices = setup_case()
    trade = Trade(mandate.client_id, Asset.EQUITY, "SELL", 1.0, 100.0, "test")
    assert RiskAgent().validate(mandate, portfolio, trade, prices)[0] is False
    assert ComplianceAgent().review(mandate, portfolio, trade, prices).approved is False


def test_buy_cannot_overdraw_cash():
    mandate, portfolio, prices = setup_case()
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 101.0, 100.0, "test")
    assert RiskAgent().validate(mandate, portfolio, trade, prices)[0] is False


def test_execution_is_atomic_on_insufficient_cash():
    mandate, portfolio, prices = setup_case()
    before = (portfolio.cash, dict(portfolio.units))
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 101.0, 100.0, "test")
    with pytest.raises(ValueError):
        ExecutionAgent().execute(portfolio, trade)
    assert (portfolio.cash, portfolio.units) == before


def test_simulation_runs_50_clients_24_months_without_breaches():
    report = PortfolioOrchestrator(seed=7).run(50, 24)
    assert report.clients == 50 and report.months == 24
    assert report.compliance_breaches == 0
    assert report.unsuitable_trades == 0
    assert report.compliance_preventions == 0
    assert len(report.final_portfolios) == 50
    assert all(value > 0 for value in report.client_values.values())


def test_seeded_run_is_deterministic():
    a = PortfolioOrchestrator(seed=99).run(3, 6)
    b = PortfolioOrchestrator(seed=99).run(3, 6)
    assert a.final_aum == pytest.approx(b.final_aum)
    assert a.approved_trades == b.approved_trades


def test_compliance_rejects_cross_client_trade():
    mandate, portfolio, prices = setup_case()
    trade = Trade("CLIENT-OTHER", Asset.EQUITY, "BUY", 1.0, 100.0, "tampered identity")
    assert ComplianceAgent().review(mandate, portfolio, trade, prices).approved is False


def test_compliance_rejects_unknown_asset():
    mandate, portfolio, prices = setup_case()
    trade = Trade(mandate.client_id, Asset.CASH, "BUY", 1.0, 1.0, "cash is not traded")
    assert ComplianceAgent().review(mandate, portfolio, trade, prices).approved is False


def test_compliance_rejects_stale_price():
    mandate, portfolio, prices = setup_case()
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 99.0, "stale price")
    assert ComplianceAgent().review(mandate, portfolio, trade, prices).approved is False


def test_post_fill_audit_detects_cash_reserve_breach():
    mandate = ClientMandate(
        client_id="CLIENT-AUDIT",
        risk_profile="balanced",
        target_weights={
            Asset.EQUITY: 0.45,
            Asset.BONDS: 0.30,
            Asset.GOLD: 0.10,
            Asset.CASH: 0.15,
        },
        max_single_asset_weight=0.65,
        min_cash_weight=0.15,
    )
    portfolio = Portfolio(mandate.client_id, 1_400.0)
    portfolio.units[Asset.EQUITY] = 60.0
    portfolio.units[Asset.BONDS] = 20.0
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    trade = Trade(mandate.client_id, Asset.BONDS, "BUY", 6.0, 100.0, "audit cash floor")

    ExecutionAgent().execute(portfolio, trade)
    decision = ComplianceAgent().audit_execution(mandate, portfolio, trade, prices)

    assert not decision.approved
    assert "cash reserve" in decision.reason


def test_post_fill_audit_accepts_compliant_execution():
    mandate, portfolio, prices = setup_case()
    portfolio.cash = 8_000.0
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 10.0, 100.0, "compliant fill")

    ExecutionAgent().execute(portfolio, trade)
    decision = ComplianceAgent().audit_execution(mandate, portfolio, trade, prices)

    assert decision.approved


def test_orchestrator_counts_post_fill_compliance_breaches(monkeypatch):
    from yubi_portfolio.models import ComplianceDecision

    orchestrator = PortfolioOrchestrator(seed=13)
    monkeypatch.setattr(
        orchestrator.compliance,
        "audit_execution",
        lambda mandate, portfolio, trade, prices: ComplianceDecision(False, "injected audit failure"),
    )

    report = orchestrator.run(clients=1, months=1)

    assert report.approved_trades > 0
    assert report.compliance_breaches == report.approved_trades
    assert any(event["status"] == "executed_compliance_breach" for event in report.audit_log)



def test_post_fill_audit_rejects_buy_in_zero_target_asset():
    mandate = ClientMandate(
        client_id="CLIENT-ZERO",
        risk_profile="balanced",
        target_weights={
            Asset.EQUITY: 0.45,
            Asset.BONDS: 0.30,
            Asset.GOLD: 0.0,
            Asset.CASH: 0.25,
        },
        max_single_asset_weight=0.65,
        min_cash_weight=0.25,
    )
    portfolio = Portfolio(mandate.client_id, 9_900.0)
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    trade = Trade(mandate.client_id, Asset.GOLD, "BUY", 1.0, 100.0, "zero target")

    ExecutionAgent().execute(portfolio, trade)
    decision = ComplianceAgent().audit_execution(mandate, portfolio, trade, prices)

    assert not decision.approved
    assert "zero-target" in decision.reason


def test_post_fill_audit_rejects_missing_market_mark():
    mandate, portfolio, prices = setup_case()
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 100.0, "missing mark")
    ExecutionAgent().execute(portfolio, trade)
    del prices[Asset.GOLD]

    decision = ComplianceAgent().audit_execution(mandate, portfolio, trade, prices)

    assert not decision.approved
    assert "market price" in decision.reason


def test_risk_rejects_invalid_side_and_zero_quantity():
    mandate, portfolio, prices = setup_case()
    invalid_side = Trade(mandate.client_id, Asset.EQUITY, "HOLD", 1.0, 100.0, "invalid")
    zero_quantity = Trade(mandate.client_id, Asset.EQUITY, "BUY", 0.0, 100.0, "invalid")
    assert RiskAgent().validate(mandate, portfolio, invalid_side, prices)[0] is False
    assert RiskAgent().validate(mandate, portfolio, zero_quantity, prices)[0] is False


def test_risk_rejects_nan_and_infinite_orders():
    mandate, portfolio, prices = setup_case()
    for units in (math.nan, math.inf):
        trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", units, 100.0, "non-finite")
        assert not RiskAgent().validate(mandate, portfolio, trade, prices)[0]


def test_risk_enforces_minimum_cash_reserve():
    # Set the cash floor explicitly: the production default is 3%, whereas
    # this test is verifying rejection against a 15% client-specific floor.
    mandate = ClientMandate(
        client_id="CLIENT-TEST",
        risk_profile="balanced",
        target_weights={
            Asset.EQUITY: 0.45,
            Asset.BONDS: 0.30,
            Asset.GOLD: 0.10,
            Asset.CASH: 0.15,
        },
        max_single_asset_weight=0.65,
        min_cash_weight=0.15,
    )
    portfolio = Portfolio(mandate.client_id, 2_000.0)
    portfolio.units[Asset.EQUITY] = 60.0
    portfolio.units[Asset.BONDS] = 20.0
    prices = {Asset.EQUITY: 100.0, Asset.BONDS: 100.0, Asset.GOLD: 100.0, Asset.CASH: 1.0}
    # The purchase leaves 14% cash, below the explicitly configured 15% floor.
    trade = Trade(mandate.client_id, Asset.BONDS, "BUY", 6.0, 100.0, "cash floor")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices)
    assert not valid and "cash reserve" in reason


def test_risk_enforces_turnover_across_multiple_orders():
    mandate, portfolio, prices = setup_case()
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 20.0, 100.0, "turnover")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices, turnover_used=2_000.0)
    assert not valid and "turnover" in reason


def test_execution_rejects_non_finite_without_mutation():
    mandate, portfolio, prices = setup_case()
    before = (portfolio.cash, dict(portfolio.units))
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", math.nan, 100.0, "nan")
    with pytest.raises(ValueError):
        ExecutionAgent().execute(portfolio, trade)
    assert (portfolio.cash, portfolio.units) == before


@pytest.mark.parametrize("bad_price", [math.nan, math.inf, -1.0, "invalid"])
def test_risk_rejects_invalid_market_marks_without_raising(bad_price):
    mandate, portfolio, prices = setup_case()
    prices[Asset.GOLD] = bad_price
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 100.0, "bad mark")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices)
    assert not valid
    assert "market price" in reason


def test_risk_rejects_missing_market_mark_without_raising():
    mandate, portfolio, prices = setup_case()
    del prices[Asset.GOLD]
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 100.0, "missing mark")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices)
    assert not valid
    assert "market price" in reason


def test_risk_rejects_unknown_portfolio_ledger_key():
    mandate, portfolio, prices = setup_case()
    portfolio.units["UNLISTED_ASSET"] = 1.0
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 100.0, "tampered ledger")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices)
    assert not valid
    assert "asset key" in reason


def test_post_fill_audit_rejects_unknown_portfolio_ledger_key():
    mandate, portfolio, prices = setup_case()
    portfolio.units["UNLISTED_ASSET"] = 1.0
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 100.0, "tampered ledger")
    decision = ComplianceAgent().audit_execution(mandate, portfolio, trade, prices)
    assert not decision.approved
    assert "asset key" in decision.reason


def test_risk_blocks_buy_when_drawdown_limit_is_reached():
    mandate, portfolio, prices = setup_case()
    portfolio.cash = 8_000.0
    portfolio.units[Asset.EQUITY] = 10.0
    portfolio.peak_value = 20_000.0
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 1.0, 100.0, "drawdown")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices)
    assert not valid
    assert "drawdown" in reason


def test_risk_blocks_buy_that_exceeds_concentration_limit():
    mandate, portfolio, prices = setup_case()
    portfolio.cash = 5_000.0
    portfolio.units[Asset.EQUITY] = 50.0
    trade = Trade(mandate.client_id, Asset.EQUITY, "BUY", 10.0, 100.0, "concentration")
    valid, reason = RiskAgent().validate(mandate, portfolio, trade, prices)
    assert not valid
    assert "concentration" in reason
