# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Harsh Agarwal  
**Institution & Roll Identifier:** VIT-AP University | [Add college roll number]  
**GitHub Repository Link:** https://github.com/no-usefun/Autonomous-Portfolio-Management-System  
**Target Commit Hash:** [Insert the final frozen commit SHA before submission]

## 1. Problem Definition

Build a multi-agent system that manages 50 independent client accounts over a simulated two-year horizon while preventing compliance breaches and unsuitable trades. Each account has a risk profile, target allocation, cash floor, concentration ceiling, turnover budget, and drawdown threshold.

## 2. Solution Approach with Use Case

At each monthly market step, the market simulator publishes asset prices. The allocation agent proposes target-weight rebalance orders, prioritizing sells before buys. The risk agent validates financial constraints and cumulative monthly turnover. The compliance agent independently checks mandate authorization and suitability. Only orders passing both gates reach execution. The execution agent rechecks its preconditions and applies the fill. Rejected orders are recorded with a reason.

The design favors deterministic, explainable rules over an opaque end-to-end model. This supports reproducibility and technical defense. The current simulator uses fractional units and immediate fills to isolate orchestration and invariant behavior.

## 3. User Interface Design

The assessment build exposes a CLI summary and structured audit events. A dashboard is outside the initial systems prototype; a future UI can consume read-only portfolio, trade, and compliance-event APIs.

## 4. System Architecture & Technical Approach

Python 3.11+; standard-library runtime; pytest for tests. Components are MarketSimulator, PortfolioOrchestrator, AllocationAgent, RiskAgent, ComplianceAgent, ExecutionAgent, and an explicit invariant validator. Client mandates and portfolio ledgers are separate objects. A seeded geometric-return process generates monthly equity, bond, and gold marks. Allocation is a target-weight rebalance; trade notionals are capped by a monthly turnover budget. The execution path is sequential and fail-closed: risk → compliance → execution.

## 5. Invariants, Concurrency & Edge Conditions

The invariant validator checks client/mandate identity, finite non-negative cash and positions, no short positions, authorized holdings, positive portfolio value, and portfolio-weight reconciliation. Pre-trade risk controls enforce cash reserve, concentration, drawdown policy, price freshness, order validity, and cumulative monthly turnover. Compliance checks client identity, authorized assets, and suitability. Tests cover invalid mandates, overspending, short-sale rejection, atomic execution failure, non-finite values, turnover and cash-floor limits, deterministic seeded runs, and the 50-client/24-month scenario. The reference engine is sequential; production concurrency requires per-account serializable transactions and idempotent order handling.

## 6. Empirical Benchmarks & Performance Metrics

The earlier single-seed figures in this report are not carried forward because the risk and invariant implementation has since changed. Regenerate the benchmark from the final frozen commit using make run, record the exact Python version and seed, and report initial/final AUM, approved and rejected trades, compliance preventions, executed compliance breaches, maximum drawdown, and runtime. Add multi-seed Sharpe ratio, annualized volatility, turnover, and scenario stress results before final submission. Synthetic-path results are not live-market evidence. Transaction costs, market impact, taxes, and settlement constraints are not modeled.

## 7. Trade-Off Analysis & Scalability Limits

The sequential design prioritizes deterministic correctness and straightforward auditability over parallel throughput. At 10× account count or higher-frequency data, the orchestrator and in-memory event log become bottlenecks. A production evolution would partition work by account, persist append-only events, reserve buying power transactionally, and use an outbox for downstream execution. Per-account ordering must remain serial even if independent accounts run concurrently.

## 8. AI Assistance Audit Log

Development assistance: OpenAI ChatGPT (GPT-6). AI-generated initial order sequencing placed buys before sells; this could reject a valid rebalance when an account needed to sell an overweight asset to fund purchases. The issue was identified by tracing cash availability through the sequential execution path. The allocation agent was changed to order sells before buys, while risk and execution retain independent balance checks. All generated logic remains subject to tests and manual review.
