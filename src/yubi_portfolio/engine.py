from __future__ import annotations

import math

from .agents import AllocationAgent, ComplianceAgent, ExecutionAgent, RiskAgent
from .invariants import assert_portfolio_invariants
from .market import MarketSimulator
from .models import Asset, ClientMandate, Portfolio, SimulationReport


class PortfolioOrchestrator:
    """Coordinates independent client books through a sequential monthly cycle."""

    def __init__(self, seed: int = 41) -> None:
        self.market = MarketSimulator(seed)
        self.allocation = AllocationAgent()
        self.risk = RiskAgent()
        self.compliance = ComplianceAgent()
        self.execution = ExecutionAgent()

    @staticmethod
    def create_mandates(count: int) -> list[ClientMandate]:
        profiles = [
            ("conservative", {Asset.EQUITY: 0.25, Asset.BONDS: 0.45, Asset.GOLD: 0.10, Asset.CASH: 0.20}, 0.55),
            ("balanced", {Asset.EQUITY: 0.45, Asset.BONDS: 0.30, Asset.GOLD: 0.10, Asset.CASH: 0.15}, 0.65),
            ("growth", {Asset.EQUITY: 0.65, Asset.BONDS: 0.15, Asset.GOLD: 0.10, Asset.CASH: 0.10}, 0.70),
        ]
        mandates = []
        for i in range(count):
            profile, weights, concentration = profiles[i % len(profiles)]
            mandates.append(ClientMandate(f"CLIENT-{i + 1:03d}", profile, weights, max_single_asset_weight=concentration))
        return mandates

    def run(self, clients: int = 50, months: int = 24, capital_per_client: float = 100_000.0) -> SimulationReport:
        if not isinstance(clients, int) or not isinstance(months, int) or clients <= 0 or months <= 0:
            raise ValueError("clients and months must be positive integers")
        if not isinstance(capital_per_client, (int, float)) or not math.isfinite(capital_per_client) or capital_per_client <= 0:
            raise ValueError("capital_per_client must be finite and positive")
        mandates = self.create_mandates(clients)
        portfolios = {
            mandate.client_id: Portfolio(mandate.client_id, float(capital_per_client), peak_value=float(capital_per_client))
            for mandate in mandates
        }
        initial_aum = capital_per_client * clients
        approved = rejected = actual_breaches = unsuitable = prevented = 0
        max_drawdown = 0.0
        audit: list[dict] = []
        monthly_aum: list[float] = []
        total_traded_notional = 0.0

        for month in range(1, months + 1):
            snapshot = self.market.next(month)
            prices = dict(snapshot.prices)
            monthly_turnover = {mandate.client_id: 0.0 for mandate in mandates}
            for mandate in mandates:
                portfolio = portfolios[mandate.client_id]
                current_value = portfolio.market_value(prices)
                portfolio.peak_value = max(portfolio.peak_value, current_value)
                drawdown = max(0.0, 1.0 - current_value / portfolio.peak_value) if portfolio.peak_value else 0.0
                max_drawdown = max(max_drawdown, drawdown)

                for trade in self.allocation.propose(mandate, portfolio, prices, month):
                    valid, risk_reason = self.risk.validate(
                        mandate, portfolio, trade, prices, monthly_turnover[mandate.client_id]
                    )
                    if not valid:
                        rejected += 1
                        audit.append({
                            "month": month, "client": mandate.client_id, "asset": trade.asset.value,
                            "status": "risk_rejected", "reason": risk_reason,
                        })
                        continue

                    decision = self.compliance.review(mandate, portfolio, trade, prices)
                    if not decision.approved:
                        rejected += 1
                        prevented += 1
                        unsuitable += 1
                        audit.append({
                            "month": month, "client": mandate.client_id, "asset": trade.asset.value,
                            "status": "compliance_prevented", "reason": decision.reason,
                        })
                        continue

                    try:
                        self.execution.execute(portfolio, trade)
                    except ValueError as exc:
                        rejected += 1
                        audit.append({
                            "month": month, "client": mandate.client_id, "asset": trade.asset.value,
                            "status": "execution_rejected", "reason": str(exc),
                        })
                        continue

                    # A post-fill audit independently verifies that the executed
                    # order left the account within the applicable mandate controls.
                    post_fill = self.compliance.audit_execution(mandate, portfolio, trade, prices)
                    if not post_fill.approved:
                        actual_breaches += 1
                        audit.append({
                            "month": month, "client": mandate.client_id, "asset": trade.asset.value,
                            "status": "executed_compliance_breach", "reason": post_fill.reason,
                            "side": trade.side, "units": round(trade.units, 8),
                            "price": round(trade.price, 6),
                        })

                    # Accounting invariant failures remain fatal system defects.
                    assert_portfolio_invariants(mandate, portfolio, prices)
                    approved += 1
                    monthly_turnover[mandate.client_id] += trade.notional
                    total_traded_notional += trade.notional
                    audit.append({
                        "month": month, "client": mandate.client_id, "asset": trade.asset.value,
                        "status": "filled", "side": trade.side, "units": round(trade.units, 8),
                        "price": round(trade.price, 6), "reason": trade.reason,
                    })
                    if not post_fill.approved:
                        # Freeze further orders for this account after any
                        # executed breach; retain the fill and its audit trail.
                        break

                assert_portfolio_invariants(mandate, portfolio, prices)

            monthly_aum.append(sum(portfolio.market_value(prices) for portfolio in portfolios.values()))

        final_prices = dict(self.market.prices)
        final_values = {client_id: portfolio.market_value(final_prices) for client_id, portfolio in portfolios.items()}
        return SimulationReport(
            months=months,
            clients=clients,
            initial_aum=initial_aum,
            final_aum=sum(final_values.values()),
            approved_trades=approved,
            rejected_trades=rejected,
            compliance_breaches=actual_breaches,
            unsuitable_trades=unsuitable,
            max_observed_drawdown=max_drawdown,
            client_values=final_values,
            final_portfolios=portfolios,
            final_prices=final_prices,
            compliance_preventions=prevented,
            audit_log=audit,
            monthly_aum=monthly_aum,
            total_traded_notional=total_traded_notional,
        )
