# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Harsh Agarwal  
**Institution & Roll Identifier:** VIT-AP University | [Add college roll number]  
**GitHub Repository Link:** https://github.com/no-usefun/Autonomous-Portfolio-Management-System  
**Target Commit Hash:** [Insert the final frozen commit SHA before submission]

## 1. Problem Definition

Build a multi-agent system that continuously manages 50 independent client accounts over a simulated two-year horizon while preventing compliance breaches and unsuitable trades. Each account has an explicit risk profile, target allocation, cash floor, concentration ceiling, turnover budget, and drawdown threshold.

## 2. Solution Approach with Use Case

At each monthly market step, the market simulator publishes asset marks. The allocation agent compares each client's current weights with mandate targets and proposes rebalance orders. The risk agent checks order identity, cash/position sufficiency, concentration, and drawdown policy. A separate compliance agent authorizes only mandate-permitted trades. The execution agent applies an approved fill atomically and emits an audit event. Rejected orders are logged with a reason.

The design favors deterministic, explainable rules over an opaque end-to-end model. This makes decisions reproducible and supports a live engineering defense. The current simulator uses fractional units and immediate fills to isolate orchestration and invariant behavior.

## 3. User Interface Design

The assessment build exposes a CLI summary and structured in-memory audit events. A dashboard is outside the initial systems prototype; a future UI can consume read-only portfolio, trade, and compliance-event APIs.

## 4. System Architecture & Technical Approach

Python 3.11+; standard-library runtime; pytest for tests. Components are MarketSimulator, PortfolioOrchestrator, AllocationAgent, RiskAgent, ComplianceAgent, and ExecutionAgent. Client mandates and portfolio ledgers are separate objects. A seeded geometric-return process generates monthly equity, bond, and gold marks. Allocation is a target-weight rebalance; trade notionals are capped by a monthly turnover budget. The execution path is sequential and fail-closed: risk → compliance → execution.

## 5. Invariants, Concurrency & Edge Conditions

No short selling, negative cash, unauthorized assets, mandate/client mismatch, or buy exceeding available cash. Concentration, minimum cash, turnover, and drawdown controls are mandate-specific. Execution rechecks balances to prevent a time-of-check/time-of-use mutation. Tests cover invalid mandates, overspending, short-sale rejection, atomic failure, deterministic seeded runs, and the 50-client/24-month scenario. The reference engine is sequential; production concurrency requires per-account serializable transactions and idempotent order handling.

## 6. Empirical Benchmarks & Performance Metrics

Reference run (Python 3.13, seed 41, 50 clients × 24 months, initial capital 100,000 per client): initial AUM 5,000,000; final simulated AUM 5,400,295.81; 3,130 approved trades; 0 rejected trades; 0 reported compliance breaches; 0 unsuitable trades; maximum observed drawdown 10.0756%; 3,130 audit events. These are results from one synthetic seeded path, not live performance, statistical validation, or guaranteed future outcomes. Transaction costs, market impact, taxes, and settlement constraints are not modeled.

## 7. Trade-Off Analysis & Scalability Limits

The initial sequential design prioritizes deterministic correctness and straightforward auditability over parallel throughput. At 10× account count or higher-frequency data, the orchestrator and in-memory event log become bottlenecks. A production evolution would partition work by account, persist append-only events, reserve buying power transactionally, and use an outbox for downstream execution. Per-account ordering must remain serial even if independent accounts run concurrently.

## 8. AI Assistance Audit Log

Development assistance: OpenAI ChatGPT (GPT-6). AI-generated initial order sequencing placed buys before sells; this could reject a valid rebalance when an account needed to sell an overweight asset to fund purchases. The issue was identified by tracing cash availability through the sequential execution path. The allocation agent was changed to order sells before buys, while risk and execution retain independent balance checks. All generated logic remains subject to tests and manual review.
