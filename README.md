# Autonomous Portfolio Management System

Yubi Engineering Campus Challenge — Problem Statement 5.

A deterministic multi-agent portfolio-management simulator for 50 client accounts over 24 monthly periods. Allocation proposals pass independent risk and compliance checks before execution.

## One-command execution

Run the full 50-client, 24-month sample simulation (including project installation):

    make run

Run tests:

    make test

Run five-seed quantitative benchmarks:

    make benchmark

Run a smaller deterministic scenario:

    PYTHONPATH=src python -m yubi_portfolio.main --clients 5 --months 12 --seed 99

## Architecture

- **Market simulator:** generates reproducible monthly synthetic asset prices.
- **Allocation agent:** proposes target-weight rebalances and prioritizes sells before buys.
- **Risk agent:** validates order identity, finite numeric values, complete market marks, available cash/units, cash reserve, concentration, drawdown policy, and cumulative monthly turnover.
- **Compliance agent:** independently checks client identity, asset authorization, order validity, and suitability before execution; a separate post-fill audit checks the resulting account state and records executed breaches.
- **Execution agent:** rechecks execution preconditions and applies fills only after all checks pass.
- **Invariant validator:** verifies portfolio identity, finite/non-negative balances and positions, known asset keys, valid prices, authorized holdings, positive portfolio value, and weight reconciliation after each fill and monthly cycle.
- **Portfolio orchestrator:** coordinates independent accounts and records structured audit events and monthly aggregate AUM.

Risk controls such as cash-floor and concentration checks are pre-trade policy controls. Market repricing can temporarily move portfolio weights away from mandate targets; the risk agent prevents new buys from increasing a prohibited exposure, while the allocator can propose corrective sells.

## Metric semantics

- **compliance_preventions:** unsuitable or non-compliant orders rejected by the pre-trade compliance gate.
- **unsuitable_trades_prevented:** count of orders prevented by that gate.
- **executed_compliance_breaches:** filled orders subsequently identified as violating post-fill compliance controls. This is measured by an independent audit, not hardcoded.
- **rejected_trades:** all orders rejected by risk, compliance, or execution controls.
- **aggregate Sharpe and volatility:** calculated by the benchmark script from monthly aggregate AUM returns, assuming a zero risk-free rate and no external cash flows. These are synthetic-simulation statistics, not live-market estimates.

## Reproducible benchmark

The `make benchmark` command runs 50 clients over 24 months for seeds 41–45 and reports runtime, AUM, order counts, gross turnover, compliance outcomes, maximum drawdown, annualized volatility, and Sharpe ratio. It also runs a 500-client, 24-month (10×) scale check and prints Python and platform details. CI additionally verifies `make run` and builds/runs the Docker image. Benchmark results depend on the execution environment and should be copied into the submission report only with that environment recorded.

## Scope and limitations

Research simulation only; not an investment product or financial advice. Synthetic market data is used by default. Results are not forecasts or evidence of live-market performance. The simulator currently uses fractional units, immediate fills, no transaction costs, no market impact, no taxes or settlement constraints, and sequential account processing. The post-fill audit covers the explicit controls implemented here; it is not a substitute for a production compliance framework.
