from __future__ import annotations

import argparse
import json

from .engine import PortfolioOrchestrator


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the autonomous portfolio management simulation")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--months", type=int, default=24)
    parser.add_argument("--capital", type=float, default=100_000.0)
    parser.add_argument("--seed", type=int, default=41)
    args = parser.parse_args()
    report = PortfolioOrchestrator(args.seed).run(args.clients, args.months, args.capital)
    summary = {
        "clients": report.clients,
        "months": report.months,
        "initial_aum": round(report.initial_aum, 2),
        "final_aum": round(report.final_aum, 2),
        "approved_trades": report.approved_trades,
        "rejected_trades": report.rejected_trades,
        "compliance_preventions": report.compliance_preventions,
        "executed_compliance_breaches": report.compliance_breaches,
        "unsuitable_trades_prevented": report.unsuitable_trades,
        "max_observed_drawdown": round(report.max_observed_drawdown, 6),
        "audit_events": len(report.audit_log),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
