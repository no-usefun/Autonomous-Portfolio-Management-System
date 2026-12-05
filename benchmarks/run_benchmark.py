from __future__ import annotations

import json
import platform
import statistics
import sys
import time

from yubi_portfolio.engine import PortfolioOrchestrator


def max_drawdown(values: list[float]) -> float:
    peak = values[0]
    worst = 0.0
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = max(worst, 1.0 - value / peak)
    return worst


def summarize_seed(seed: int) -> dict[str, float | int]:
    started = time.perf_counter()
    report = PortfolioOrchestrator(seed=seed).run(clients=50, months=24)
    elapsed = time.perf_counter() - started

    returns = [
        current / previous - 1.0
        for previous, current in zip([report.initial_aum, *report.monthly_aum[:-1]], report.monthly_aum)
    ]
    mean_return = statistics.fmean(returns) if returns else 0.0
    monthly_volatility = statistics.pstdev(returns) if len(returns) > 1 else 0.0
    annualized_volatility = monthly_volatility * (12.0 ** 0.5)
    sharpe = (
        (mean_return * 12.0) / (monthly_volatility * (12.0 ** 0.5))
        if monthly_volatility > 0
        else 0.0
    )

    return {
        "seed": seed,
        "runtime_seconds": round(elapsed, 6),
        "initial_aum": round(report.initial_aum, 2),
        "final_aum": round(report.final_aum, 2),
        "approved_trades": report.approved_trades,
        "rejected_trades": report.rejected_trades,
        "compliance_preventions": report.compliance_preventions,
        "executed_compliance_breaches": report.compliance_breaches,
        "unsuitable_trades_prevented": report.unsuitable_trades,
        "gross_traded_notional_to_initial_aum": round(report.total_traded_notional / report.initial_aum, 6),
        "max_client_drawdown": round(report.max_observed_drawdown, 6),
        "aggregate_aum_max_drawdown": round(max_drawdown([report.initial_aum, *report.monthly_aum]), 6),
        "aggregate_annualized_volatility": round(annualized_volatility, 6),
        "aggregate_sharpe_zero_risk_free": round(sharpe, 6),
    }


def main() -> None:
    seeds = [41, 42, 43, 44, 45]
    results = [summarize_seed(seed) for seed in seeds]
    runtimes = [float(item["runtime_seconds"]) for item in results]

    scale_started = time.perf_counter()
    scale_report = PortfolioOrchestrator(seed=41).run(clients=500, months=24)
    scale_runtime = time.perf_counter() - scale_started

    payload = {
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "clients": 50,
            "months": 24,
            "capital_per_client": 100_000.0,
            "seeds": seeds,
            "market_data": "seeded synthetic geometric-return process",
            "risk_free_rate": 0.0,
            "return_series": "monthly aggregate AUM returns, no external cash flows",
        },
        "summary": {
            "mean_runtime_seconds": round(statistics.fmean(runtimes), 6),
            "median_runtime_seconds": round(statistics.median(runtimes), 6),
            "min_runtime_seconds": round(min(runtimes), 6),
            "max_runtime_seconds": round(max(runtimes), 6),
            "all_runs_zero_executed_compliance_breaches": all(
                item["executed_compliance_breaches"] == 0 for item in results
            ),
        },
        "ten_x_scale_check": {
            "clients": scale_report.clients,
            "months": scale_report.months,
            "runtime_seconds": round(scale_runtime, 6),
            "approved_trades": scale_report.approved_trades,
            "rejected_trades": scale_report.rejected_trades,
            "executed_compliance_breaches": scale_report.compliance_breaches,
        },
        "runs": results,
    }
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
