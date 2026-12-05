# Autonomous Portfolio Management System

Yubi Engineering Campus Challenge — Problem Statement 5.

A deterministic multi-agent portfolio-management simulator for 50 client accounts over 24 monthly periods. Each proposed trade is evaluated by an independent compliance gate before execution.

## Quick start

```bash
python -m pip install -e '.[dev]'
make run
```

Run tests with `make test`.

## Architecture

- Market simulator generates reproducible monthly asset returns.
- Allocation agent proposes target allocations from each client's risk profile.
- Risk agent checks concentration, volatility and drawdown constraints.
- Compliance agent applies client eligibility and suitability rules before execution.
- Execution agent applies approved trades and records the audit trail.
- Portfolio engine coordinates 50 independent accounts across 24 monthly periods.

## Scope

Research simulation only, not an investment product or financial advice. Synthetic market data is used by default. Simulation metrics are not forecasts or evidence of live-market performance. Compliance guarantees are limited to the explicit rules implemented and tested in this repository.
