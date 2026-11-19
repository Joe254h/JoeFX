# JoeFX: repository review and build blueprint

> Historical proposal retained for research context. The delivered README, BUILD_PLAN, CONTRACTS and VALIDATION report describe the actual implementation and take precedence, including the demo-only execution scope. This document is not a claim that every proposed future feature is implemented.

Prepared 9 November 2026, Africa/Nairobi. This is a researched proposal, not an implemented bot or a verified investment strategy.

Joe will help develop **JoeFX**, a small trading-operations application with a supervisory agent, a versioned trading bot, independent risk controls, two MetaTrader adapters, and a research/evaluation workspace. The agent researches, explains and monitors. Tested code controls order eligibility and execution. The first delivery should demonstrate whether the actual HFM Pro account can support the intended position sizes and loss budgets at all.

The review covered **18 repositories**, inspecting default-branch revisions, README/licence status and selected implementation files. Three GitHub searches returned 24 candidate results, supplemented by directly relevant upstream projects. This is a targeted survey, not a complete census of GitHub. No third-party code was installed or executed, and no broker account was connected during that review. Static source findings do not establish HFM compatibility, security certification or profitability. The companion [source evidence appendix](REPOSITORY_EVIDENCE.md) records exact commits and files.

## The account and product requirements

| Item | Working requirement or unresolved fact |
|---|---|
| User's location | Kenya |
| Broker/account choice | Regular HFM Pro; user selected this instead of Cent |
| Opening minimum | User reports KES 6,500 for Pro and KES 13,000 for Pro Plus. These Kenyan minimums have not been independently confirmed; use the actual client-area quote before funding. |
| Trading capital | Original request was USD 40. Selecting a Pro account does not establish the eventual funded balance. Read actual account equity and currency; do not hard-code USD 50 or KES 6,500 as tradable equity. |
| Platforms | Both MT4 and MT5 must be supported and tested. |
| Automation | After initial configuration, the bot can execute a fixed, approved policy without approval for every individual trade. Alerts, exception handling and periodic review remain necessary. |
| Initial environment | Demo/shadow only; live account arming is a separate operator action. |
| Running costs | Hosting, model calls and data costs are separate from trading capital; no paid service has been selected or authorized. |

Kenya's CMA lists HFM Investments Limited under licence 155. The registered account entity and agreement should be checked during the user's own registration. [CMA register](https://licensees.cma.or.ke/licenses/5/?q=HFM). HFM's MT4 FAQ says an MT4 trading account cannot be used to trade through MT5; plan for platform-specific trading-account/server details under the client's myHF area. [HFM platform FAQ](https://www.hfm.com/int/en/platforms/mt4).

## What the repositories actually contribute

The decisions below are our design assessments from the inspected source. A listed licence is not a complete legal review of dependencies. Preserve applicable notices and review obligations before copying code; public visibility alone is not permission to reuse it.

| Repository | Inspected head date UTC / licence | Useful component | Main limitation and decision |
|---|---|---|---|
| [darwinex/dwxconnect](https://github.com/darwinex/dwxconnect) | 2025-05-25; BSD-3-Clause | Source-auditable MT4/MT5 EAs and local command/state exchange | Strongest lightweight dual-platform reference. Add durable intent identity, monetary risk checks and broker reconciliation. Explicitly not a backtester. |
| [darwinex/dwx-zeromq-connector](https://github.com/darwinex/dwx-zeromq-connector) | 2022-05-25; BSD-3-Clause | Older MT4/Python transport | README says no longer actively maintained and points to DWX Connect. Legacy reference. |
| [TheSnowGuru/PyTrader](https://github.com/TheSnowGuru/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop) | 2025-05-05; no repository licence found | Dual-platform Python connector and instrument metadata | Freemium demo plus paid full editions; EA binaries rather than auditable EA source. Not the default foundation. |
| [vdemydiuk/mtapi](https://github.com/vdemydiuk/mtapi) | 2026-09-08; MIT | MT4/MT5 source bridge, typed results and events | Credible alternative if choosing C#/.NET; DLL/build footprint is heavier than the proposed first version. |
| [ariadng/metatrader-mcp-server](https://github.com/ariadng/metatrader-mcp-server) | 2026-03-28; MIT | Agent-facing MT5 tools | MT5 only. Inspected send path does not check trade-result retcode, and entry tool omits SL. Keep as interface reference pending corrections. |
| [mcGeorge66/OpenForexAI](https://github.com/mcGeorge66/OpenForexAI) | 2026-09-22; MIT | Closest open-licensed forex-agent example: tools, events and MT5/Oanda adapters | README explicitly marks beta/practice use and warns against unattended real money. No MT4 broker adapter identified in inspected tree. |
| [flukelaster/ai-trading-agent](https://github.com/flukelaster/ai-trading-agent) | 2026-05-03; README licence badge Private, no LICENSE found | Closest conceptual agent + bot + dashboard example; rollout and model-cost visibility | MT5/XM-oriented. Reference ideas only unless reuse permission is established. Sizing and retry methods need particular scrutiny. |
| [dceoy/mt5api](https://github.com/dceoy/mt5api) | 2026-11-06; MIT | Small MT5 REST adapter with explicit live-send gating | Windows MT5 only; neither strategy orchestration nor a complete account risk controller. |
| [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) | 2026-11-04; Apache-2.0 | Analyst/critic roles, typed decisions, dated evidence and checkpoints | Inspected backtest scores decisions; it is not a position/cash/fill simulator. Use research patterns, not its scores as forex profit evidence. |
| [AI4Finance-Foundation/FinRobot](https://github.com/AI4Finance-Foundation/FinRobot) | 2026-10-24; Apache-2.0 | Deterministic financial calculations, provenance and untouched holdout selection | Current desktop and older pip package differ. Inspected backtest is US-equity-focused and assumes zero commission/slippage. |
| [microsoft/RD-Agent](https://github.com/microsoft/RD-Agent) | 2026-09-23; MIT | Hypothesis → code → experiment → feedback loop | Offline research option. Supplied Qlib baseline has equity-market and very large account assumptions; generated code must stay isolated from live credentials. |
| [microsoft/qlib](https://github.com/microsoft/qlib) | 2026-10-08; MIT | Data, ML, portfolio and simulation research | Significant forex data/cost/calendar work; no native HFM adapter identified. Later research option. |
| [Open-Finance-Lab/AgenticTrading](https://github.com/Open-Finance-Lab/AgenticTrading) | 2026-11-05; OpenMDW-1.0 | Trace/evaluation dashboard and risk/review gate seams | Its v2 paper backend is a stub; a separate Robinhood live module exists. Distinguish those paths; neither establishes HFM support. |
| [freqtrade/freqtrade](https://github.com/freqtrade/freqtrade) | 2026-11-09; GPLv3 | Entry locks, persistence, dry-run and lookahead tests | Crypto-exchange runtime; no native MetaTrader adapter identified. Borrow operational patterns. |
| [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) | 2026-11-09; LGPLv3 | Strongest order reconciliation, unknown-outcome recovery and risk-state reference | Whole-engine adoption needs a custom MetaTrader integration and version review. Use the patterns initially. |
| [QuantConnect/Lean](https://github.com/QuantConnect/Lean) | 2026-11-06; Apache-2.0 | Buying-power checks, brokerage synchronization and fill models | Full multi-market platform; no native HFM adapter identified in inspected catalogue. Optional independent simulation reference. |
| [mementum/backtrader](https://github.com/mementum/backtrader) | 2023-04-19; GPLv3 | Commission/slippage modelling, margin, bracket/OCO and analytics | Older default-branch activity and legacy adapters; default simulated slippage is zero. Lower-priority option. |
| [kernc/backtesting.py](https://github.com/kernc/backtesting.py) | 2026-08-05; AGPL-3.0 | Lightweight independent strategy-research harness | Default cash/cost/margin assumptions are unlike a small HFM account. Optional lab tool after licence/configuration review. |

All inspected archive flags were false; that does not override README maintenance warnings. Dates are default-branch commit dates, not repository-wide activity or stable-release recommendations. No source reviewed demonstrated a profitable, validated Kenyan HFM Pro deployment matching this entire specification.

## Findings that change the design

1. **A bridge is not a loss-budget controller.** DWX Connect has maximum-lot/order checks and recent command deduplication, but those IDs reset and its order defaults permit no stop. Add a durable intent ledger and independent loss-at-stop checks. [EA source](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/mql/DWX_Server_MT5.mq5), [client](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/python/api/dwx_client.py).
2. **Minimum lot size can defeat a small-account risk rule.** One inspected sizing method clamps a computed size upward to MIN_LOT. Our implementation rounds down to the broker step, then rejects if below the minimum or above the monetary loss budget. This is a scoped method finding; a separate upstream guard might reject it later. [Sizing source](https://github.com/flukelaster/ai-trading-agent/blob/e85c1861a0132c870df27b807afa6e9f26205c57/backend/app/risk/manager.py#L107).
3. **A successful API call is not a confirmed fill.** Check broker retcodes, tickets, deals and positions. MetaQuotes explicitly warns that a successful order check does not guarantee execution. [Official order check](https://www.mql5.com/en/docs/python_metatrader5/mt5ordercheck_py), [order send](https://www.mql5.com/en/docs/python_metatrader5/mt5ordersend_py).
4. **A timeout can hide an accepted order.** Persist the intent before sending; an unknown outcome pauses new entries until broker reconciliation resolves it. Nautilus supplies useful source and test specifications for this boundary. [Execution recovery](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/crates/live/src/execution/manager.rs), [restart specifications](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/crates/live/tests/spec/features/startup_reconciliation.feature).
5. **An LLM risk reviewer is not a deterministic money gate.** Research decisions can inform a candidate, while code must enforce account limits outside model control. TradingAgents' decision-quality evaluation and FinRobot's zero-friction equity adapter cannot establish HFM forex returns. [TradingAgents evaluation](https://github.com/TauricResearch/TradingAgents/blob/9fa1196fffbcfd9de5146d2dd2869df84ab99838/tradingagents/backtest.py), [FinRobot simulator](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/finrobot_desktop/finrobot/engine/backtest/backtrader_adapter.py).

## The proposed application

This architecture is our recommendation, not a claim that an upstream repository already supplies the complete system.

```mermaid
flowchart TD
    U[User and private dashboard] --> A[JoeFX supervisory agent]
    A --> R[Isolated research and backtesting]
    R --> V[Candidate registry and evaluation]
    V --> P[Operator-approved strategy version]
    P --> B[Trading bot]
    B --> G[Independent risk gate]
    G --> M4[MT4 executor with local checks]
    G --> M5[MT5 executor with local checks]
    M4 --> H[HFM broker accounts]
    M5 --> H
    H --> L[Durable order and risk ledger]
    L --> O[Operations monitor]
    O --> A
    O --> U
```

**Supervisory agent.** Start with one agent that loads research, critical-review and operations roles on demand. It can explain account state, compare recorded experiments, identify operational problems, propose a candidate and pause new entries. It uses bounded, typed tools with logged inputs/results and explicit model/data spending limits. It does not receive tools to raise risk limits, enable live trading, write deployed code or directly submit arbitrary market orders.

**Trading bot.** One explicit, versioned strategy produces reproducible entry/exit signals from recorded data available at that time. It can continue under its approved policy when the LLM is unavailable. Every decision includes strategy/data/config versions, symbol, account, timestamp and reason. Inactivity is a valid result when there is no eligible signal or the account cannot size the position safely.

**Independent risk gate.** Compute account-currency loss at the proposed stop, transaction costs, volume step/min/max, margin, broker stop distances, spread, price age, market session and aggregate open/pending exposure. Include floating losses and manual/external account positions. Reject unknown contract/currency conversions and below-minimum sizes. Recheck monetary risk after normalization. Live thresholds must be explicit operator-approved settings; they are not copied from example repositories or inferred from model confidence.

**MT4 and MT5 execution adapters.** Produce two native EAs with a common strategy/policy specification and separate broker-specific implementations/tests. Evaluate a pinned DWX-derived local protocol where useful; harden its command identity/result validation first. Keep broker-side stop protection and local risk checks active without the agent. Initially allow one live execution leader; both platform versions can run on demo. Concurrent real-money execution across two trading accounts would require one aggregate capital/exposure budget, not two independent allowances.

**Durable ledger and recovery.** Persist an intent before submission and record validation, rejection, acknowledgement, partial fill, fill, cancellation and closure events. Suggested states are CREATED → VALIDATED → SUBMITTED → ACKNOWLEDGED/FILLED, with REJECTED and UNKNOWN branches. UNKNOWN goes through broker reconciliation before another entry is considered. Preserve intent IDs, risk pauses and daily equity baselines across crashes. Do not promise exactly-once broker execution; combine deduplication, reconciliation and conservative handling of uncertainty.

**Research lab.** Keep historical data, feature definitions, strategy candidates, parameters and trial counts versioned. Use chronological development/validation/untouched-test periods, multiple market conditions and broker-aware costs. Generated code runs in an isolated worker with no broker credentials. Agent reflection creates a research note or candidate; promotion of code/configuration requires reviewed evidence. Drift can trigger a pause/review, not an automatic increase in risk or an untested live rewrite.

**Control room.** Show account/equity, exposure, strategy version, proposed/rejected/executed trades, spread/slippage, terminal heartbeat, unresolved orders, risk pauses, model usage and net performance. Explain why trading is blocked in plain language. Include a pause-new-entries control and separately governed protective exits. Optional alerts can notify the user's chosen channel after configuration; no messaging service is configured by this proposal.

## A concrete first research baseline

For engineering validation, use one liquid FX symbol supported by the actual account and a simple closed-bar trend baseline. A candidate experiment could use H1 EMA-20/EMA-50 crossover entries with ATR-14-based protective stops, one position at a time and at most one intent per completed bar. This is an **unvalidated research hypothesis**, not a recommended live strategy or evidence of an edge. Freeze the exact entry, exit, session, cost and stop rules before evaluating the untouched test data.

Compare it with a no-trade baseline and record all attempted variants. Only add an ML model, regime selector, sentiment filter or another instrument if it improves held-out results after its costs without breaking risk/recovery tests. Agent research must use point-in-time sources; modern LLM knowledge and later news cannot be treated as information available during a historical trade.

For scale, assuming a USD account and EURUSD contract of 100,000 units per standard lot, 0.01 lot is approximately USD 0.10 per pip. An illustrative 20-pip stop therefore exposes about USD 2 before costs: 4% of a USD 50 account or 5% of USD 40. Those are arithmetic examples, not recommended stop distances or risk levels. Actual symbol properties and cash conversion must be obtained from the terminal. If the chosen risk limit cannot accommodate the broker minimum volume, the correct output is a rejected trade, not more leverage or a narrower arbitrary stop.

## First implementation stack and structure

Use a small Python service for orchestration, typed tools and the ledger; FastAPI for a private dashboard/API; SQLite for one-host persistence; and MQL4/MQL5 for the terminal executors. Pin a Python/dependency version only after checking the chosen connector and terminal environment. An LLM provider is optional for the execution path and replaceable for analysis; cap its usage separately. No GPU is required for this first rule-based execution design. A locally hosted language model would add its own hardware requirements.

The first deployment target is one reliable Windows host with the two desktop terminals, protected local communication, a persistent data directory, backups and a restart supervisor. Keep the dashboard private and authenticate control actions. Separate research/model-worker access from broker credentials and executable policy files. Move to PostgreSQL/distributed workers only if a measured requirement justifies it.

Proposed structure (not yet created as a code repository):

```text
joefx/
  agent/             bounded research and operations tools
  contracts/         signals, intents, orders, fills and risk decisions
  strategy/          versioned causal strategy definitions
  risk/              sizing, exposure, entry locks and policy
  execution/         account leadership, acknowledgements, reconciliation
  adapters/          MT4 and MT5 command/state interfaces
  mql4/              MT4 EA and platform-specific tests
  mql5/              MT5 EA and platform-specific tests
  research/          offline replay and candidate evaluation
  ledger/            durable events, balances, state and migrations
  dashboard/         private control room
  tests/             golden cases, recovery, policy and integration tests
```

## Build phases with observable completion gates

| Phase | Deliverable | Completion evidence |
|---|---|---|
| 1. Account feasibility | Read-only inspector for both demo terminals, actual account/symbol specification, small-balance risk calculator | Correct platform/account identity, currencies, broker volume steps, minimum stops, fees and margin; rejected examples when the risk budget cannot fit |
| 2. Bot and ledger | One fixed strategy, risk gate, durable intent state and two native executor adapters | Golden input fixtures produce matching signals/risk amounts; no orders from disabled/demo-only tests reach a live account |
| 3. Agent and control room | Typed read/research/pause tools, experiment registry, heartbeat, cost and execution traces | Model failure cannot bypass execution rules; reports cite recorded values; pause and restart status are observable |
| 4. Historical and failure evaluation | Cost-aware chronological tests, untouched holdout, parameter sensitivity and failure injection | Report net expectancy/drawdown/uncertainty and all trials; recover from timeouts, delayed fills and restarts without blindly resubmitting |
| 5. HFM forward demo | Both adapters exercised against the actual broker's demo conditions | Actual order acknowledgements, fills, stops, costs, terminal disconnects and account reconciliation are demonstrated; discrepancies are recorded |
| 6. Optional live pilot | One explicitly armed, allowlisted account and approved strategy/risk configuration | Operational, strategy and cost gates pass; user chooses whether to proceed; account supports allowed sizing; rollback/pause works |

There is no fixed number of profitable demo days that guarantees success. A working UI or compile/test pass is not strategy validation. If held-out or demo results are weak, or the minimum lot/costs defeat the budget, stop live progression and continue research without relaxing the limits to force trading.

Specific engineering acceptance cases:

- Calculated position below broker minimum: reject with the requested and minimum risk amounts; never round up into an excess loss budget.
- Broker accepts an order but acknowledgement is lost: record UNKNOWN, reconcile its identity/deals/positions, and avoid creating another entry while unresolved.
- Terminal/app restarts: preserve risk pause and submitted-intent state; obtain fresh broker snapshots before new entries.
- Quote, account state or currency conversion is stale/missing: reject entry with a clear reason.
- Two instances target an account: only one execution leader may submit; reservations are transactional and bounded.
- Daily equity/drawdown threshold is breached: halt new entries according to approved policy while protective stops and permitted reducing actions remain separately governed. Gaps and slippage can still exceed intended loss amounts.
- Agent proposes a larger limit, enables live mode or edits a deployed strategy: the runtime denies the action; the candidate remains outside production.
- MT4 versus MT5: adapter tests cover ticket/position semantics, netting/hedging, symbol mapping, digits, partial outcomes, stop/filling rules and result codes.
- Model/data budget is exhausted: skip analysis calls, preserve execution policy and show the reason; do not enter an uncontrolled retry loop.

## Cost and practicality

Start demo work on an existing machine when possible. Software licences, market data, LLM calls, electricity/connectivity and server hosting are separate costs. HFM's published international VPS starts at USD 25/month; its free tier has deposit/trading conditions. A USD 25 fee is half a USD 50 trading balance per month, before market losses or trading costs. It should not be described as a suitable default expense for this pilot. [HFM VPS terms/pricing](https://www.hfm.com/int/en/trading-tools/vps-hosting).

Track trading performance both before and after infrastructure/model/data costs. Profitability, if any, must survive spread, commission, swap, slippage and operating costs. Do not assume an income target, recovery trade, required trade frequency or automatic capital top-up. The first feasibility report may legitimately conclude that this account cannot trade the selected strategy under the chosen risk settings.

The initial system can automate routine operation, but it still needs someone to resolve account changes, persistent failures, loss pauses, model changes and maintenance. Keep the research/agent layer optional and economical. Expansion should be justified by measured net results or better recovery, rather than by adding agent roles alone.

## Implementation brief for Joe

```text
$joe Build the demo-first JoeFX prototype from the repository review and blueprint.

Target Kenya, regular HFM Pro, and both MT4 and MT5. The user reports a KES 6,500 Pro opening minimum; treat the client-area terms and actual terminal account metadata as authoritative. The actual funded balance and approved live risk limits remain unset.

Start with account/contract inspection and small-balance position-sizing feasibility. Implement a common versioned strategy/policy specification, two native executor adapters, an independent risk gate, durable intent/order/fill state and broker reconciliation. Reject any minimum-lot trade that breaches the monetary risk budget. Never blindly retry an unknown order outcome.

Add one supervisory agent with bounded read, offline research, explanation and pause tools, plus a private dashboard and model-cost accounting. Keep generated code, live arming, risk-limit changes and strategy promotion outside the agent's permissions. Execute no real-money orders while building or testing.

Use inspected, pinned open-licensed components selectively; preserve notices. Keep unlicensed/freemium binary projects as references only. Use the actual repository and available tools rather than assuming any upstream framework supplies HFM support.

Demonstrate golden-case parity, cost-aware holdout evaluation, failure recovery and HFM forward-demo execution. Keep an honest record of rejected signals, all strategy trials and limitations. Report implemented, tested locally, verified on demo and unresolved items separately. No profit guarantees or automatic risk escalation.
```

The evidence appendix contains the full inspected-source trail. No licence, integration test or research score in this report should be presented as a verified profitable HFM bot.
