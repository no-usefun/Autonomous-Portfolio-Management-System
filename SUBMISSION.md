# Problem 5 – Autonomous Portfolio Management System

**Candidate Name:** Harsh Agarwal  
**Institution & Roll Identifier:** VIT-AP University | [Add college roll number]  
**GitHub Repository Link:** https://github.com/no-usefun/Autonomous-Portfolio-Management-System  
**Target Commit Hash:** [Insert final frozen commit SHA before submission]

## 1. Problem Definition

Build a multi-agent system to manage 50 independent client accounts over a simulated two-year horizon while preventing unsuitable trades and compliance breaches. Each account has a risk profile, target allocation, cash floor, concentration ceiling, monthly turnover budget and drawdown threshold.

## 2. Solution Approach with Use Case

At each monthly market step, the market simulator publishes prices. The allocation agent proposes target-weight rebalances, prioritizing sells before buys. The risk agent checks financial constraints and cumulative turnover. The compliance agent independently checks mandate authorization and suitability. Only orders passing both gates reach execution. A separate post-fill compliance audit checks the resulting account state. Rejections and fills are recorded in a structured audit log.

The system uses deterministic, explainable rules rather than an opaque end-to-end model. Fractional units and immediate fills isolate orchestration and invariant behavior. CI verifies the one-command run and Docker build/run.

## 3. User Interface Design

The prototype exposes a CLI summary and structured audit events. A dashboard is outside the current scope; a future UI can consume read-only portfolio, trade and compliance-event APIs.

## 4. System Architecture & Technical Approach

Python 3.11+; standard-library runtime; pytest for tests. Components include MarketSimulator, PortfolioOrchestrator, AllocationAgent, RiskAgent, ComplianceAgent, ExecutionAgent and an explicit invariant validator. Client mandates and portfolio ledgers are separate objects. A seeded geometric-return process generates monthly equity, bond and gold prices. The execution path is sequential and fail-closed: risk → pre-trade compliance → execution → post-fill compliance audit.

## 5. Invariants, Concurrency & Edge Conditions

The invariant validator checks client identity, finite non-negative cash and positions, known asset keys, valid prices, authorized holdings, positive portfolio value and weight reconciliation. Pre-trade risk checks enforce available cash/units, cash reserve, concentration, drawdown policy, price freshness and cumulative monthly turnover. Post-fill compliance independently detects executed buys that breach cash, concentration or drawdown controls. Tests cover invalid mandates, overspending, short sales, atomic execution failure, non-finite values, missing/invalid market marks, unknown ledger keys, turnover, cash-floor, concentration, drawdown, deterministic runs and 50-client/24-month execution. Processing is sequential; production concurrency would require per-account serializable transactions and idempotent order handling.

## 6. Empirical Benchmarks & Performance Metrics

Measured in GitHub Actions on Python 3.12.16, Linux x86_64 (Azure runner), with 50 clients, 24 months, ₹100,000 initial capital per client and synthetic seeded market paths (seeds 41–45). Initial aggregate AUM was ₹5,000,000. Across five runs, mean final AUM was ₹5,532,687; mean simulation runtime ranged from 0.1071–0.1656 s across two CI invocations; each run executed 3,467 trades with zero rejected trades, compliance preventions or post-fill compliance breaches. Mean gross traded notional was 1.2634× initial AUM. Mean aggregate annualized volatility was 7.74%; mean Sharpe ratio was 0.712 using a zero risk-free rate. Worst observed aggregate drawdown was 10.62%; worst client drawdown was 16.36%.

Gross traded notional averaged 1.2634× initial AUM across the five 50-client runs. A 10× scale check (500 clients, 24 months, seed 41) completed in 1.0541–1.6411 s across those CI invocations with 34,667 fills and zero rejected trades or executed compliance breaches. These are small-sample synthetic simulation measurements, not live-market forecasts. Sharpe and volatility use monthly aggregate AUM returns without external cash flows. Transaction costs, market impact, taxes and settlement are not modeled.

## 7. Trade-Off Analysis & Scalability Limits

Sequential processing prioritizes deterministic correctness and auditability over parallel throughput. At higher account counts or data frequency, the orchestrator and in-memory event log become bottlenecks. A production design would partition work by account, persist append-only events, reserve buying power transactionally and use an outbox for downstream execution. Per-account order must remain serial even when independent accounts run concurrently.

## 8. AI Assistance Audit Log

Development assistance: OpenAI ChatGPT (GPT-6). An AI-generated cash-reserve test incorrectly assumed the balanced profile's 15% target cash allocation was also its configured minimum; the actual default floor was 3%. CI exposed the faulty assertion. The test was corrected to configure the intended 15% floor explicitly. AI-generated logic and tests were reviewed against the mandate defaults and then verified through CI.