# Autonomous Portfolio Management System

Yubi Engineering Campus Challenge — Problem Statement 5.

A deterministic multi-agent portfolio-management simulator for 50 client accounts over 24 monthly periods. Allocation proposals pass independent risk and compliance checks before execution.

## Quick start

    python -m pip install -e '.[dev]'
    make run

Run tests with:

    make test

Run a smaller deterministic scenario with:

    PYTHONPATH=src python -m yubi_portfolio.main --clients 5 --months 12 --seed 99

## Architecture

- **Market simulator:** generates reproducible monthly synthetic asset prices.
- **Allocation agent:** proposes target-weight rebalances and prioritizes sells before buys.
- **Risk agent:** validates order identity, finite numeric values, price freshness, available cash/units, cash reserve, concentration, drawdown policy, and cumulative monthly turnover.
- **Compliance agent:** independently checks client identity, asset authorization, order validity, and suitability.
- **Execution agent:** rechecks execution preconditions and applies fills only after all checks pass.
- **Invariant validator:** verifies portfolio identity, finite/non-negative balances and positions, authorized holdings, positive portfolio value, and weight reconciliation after each fill and monthly cycle.
- **Portfolio orchestrator:** coordinates 50 independent accounts over 24 simulated months and records structured audit events.

Risk controls such as cash-floor and concentration checks are pre-trade policy controls. Market repricing can temporarily move portfolio weights away from mandate targets; the risk agent prevents new trades from increasing a prohibited exposure, while the allocator can propose corrective sells.

## Metric semantics

- **compliance_preventions:** unsuitable or non-compliant orders rejected by the compliance gate.
- **unsuitable_trades_prevented:** count of orders prevented by that gate.
- **executed_compliance_breaches:** trades that passed the gate but were later identified as breaches. The reference execution path is designed to keep this at zero; it is not the same as the number of prevented orders.
- **rejected_trades:** all orders rejected by risk, compliance, or execution controls.

## Scope and limitations

Research simulation only; not an investment product or financial advice. Synthetic market data is used by default. Results are not forecasts or evidence of live-market performance. The simulator currently uses fractional units, immediate fills, no transaction costs, no market impact, and sequential account processing. Compliance guarantees are limited to the explicit rules implemented and tested in this repository.
