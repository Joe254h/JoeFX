# JoeFX: source evidence appendix

Reviewed 9 November 2026. Four complementary source reviews cover 18 unique repositories. Findings are static, scoped and pinned; no code was executed and no broker was connected.

# MetaTrader connector evidence for Joe's supervised forex bot

Reviewed 2026-11-09. This is a primary-source code/document review, not an execution test or security certification. No repository code was run, installed, or connected to a trading account. HFM compatibility remains to be demonstrated on HFM demo accounts; a generic MT4/MT5 bridge does not establish HFM approval or account compatibility.

## Evidence summary

| Repository | Platforms / transport | Source status | Last inspected default-branch commit | Assessment |
|---|---|---|---|---|
| darwinex/dwxconnect | MT4 + MT5 source EAs; Python/C#/Java; local file exchange | BSD-3-Clause; not archived | 2025-05-25, ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142 | Best lightweight dual-platform reference; needs a durable order ledger, strict risk gate and reconciliation. Not a backtester. |
| darwinex/dwx-zeromq-connector | MT4; ZeroMQ with external DLL dependencies | BSD-3-Clause; not archived in GitHub metadata, but README says no longer actively maintained and directs users to DWX Connect | 2022-05-25, 5b0cf41b15d8811fab4e8164710f9c2c3f899609 | Legacy reference, not the foundation for a new dual-platform system. |
| TheSnowGuru/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop | MT4 + MT5; Python TCP client, precompiled EA binaries | GitHub reports no detected licence; no LICENSE/COPYING file or EA source .mq4/.mq5 file in the inspected recursive tree; demo restricted to five symbols, full editions linked to paid Market listings | 2025-05-05, ddbc2752aa2ca64b2aaa71f0ce6527fe0e7fbb27 | Treat as freemium binary connector rather than a fully auditable open-source foundation. |
| vdemydiuk/mtapi | MT4 + MT5; MQL EAs, C++ DLLs, .NET 8 C# client over WebSocket | MIT; not archived | 2026-09-08, dac342da2cdfc53b0b227e1d831c87a843aa525a | Strong source-available alternative when a C#/.NET stack is wanted; more build/dependency work than a small Python/MQL system. |
| ariadng/metatrader-mcp-server | MT5 only; Python SDK wrapped as MCP/HTTP/quotes | MIT; not archived | 2026-03-28, bd2ff591e32cb492fafefe74221d502dd78b71ef | Useful read-only agent-tool interface example; execution path requires correction and independent safety controls before consideration. |

Repository metadata comes from the public GitHub REST repository endpoints and default-branch commit endpoints. A recent repository updated_at/pushed_at does not establish a recent default-branch change; for example mtapi pushed_at was 2026-11-06 while the inspected master head was 2026-09-08. Licences are recorded for the main repository, not a legal audit of bundled third-party dependencies.

## DWX Connect: reusable bridge, incomplete execution assurance

The [README](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/README.md) describes file-based command/data exchange and both MT4/MT5 EAs, and explicitly excludes backtesting. It exposes ticks, bars, historical data/trades, account state, opening/modifying/closing orders. The source files and BSD licence allow adaptation with required notices.

Useful inspected controls:
- The [MT5 EA](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/mql/DWX_Server_MT5.mq5#L277) checks a maximum order count, broker min/max volumes, and a configurable maximum lot size before requesting a trade.
- The [Python client](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/python/api/dwx_client.py#L592) serializes command writes with a lock and retries occupied command files for a bounded time.
- The [client restart path](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/python/api/dwx_client.py#L344) restores a last recorded order/account snapshot.

Important gaps in inspected paths:
- [Command deduplication](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/mql/DWX_Server_MT5.mq5#L241) uses only an in-memory ring of 1,000 IDs, [reset on EA initialization](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/mql/DWX_Server_MT5.mq5#L148). The [Python constructor](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/python/api/dwx_client.py#L112) also resets command IDs. This does not provide durable exactly-once strategy intent handling across restarts.
- The [order API defaults](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/python/api/dwx_client.py#L482) allow SL=0 and TP=0. The EA's nominal maximum lot size is not an account-currency loss budget or aggregate open-risk limit.
- OpenOrder rounds volume to a fixed decimal count and checks min/max; a broker volume-step normalization check is not present in that inspected routine.
- MT5 [OpenOrder](https://github.com/darwinex/dwxconnect/blob/ca43c7ba5c0a4dcc5d7906e68f64f5e5be56b142/mql/DWX_Server_MT5.mq5#L329) selects ORDER_FILLING_RETURN during initialization and reports a successful send from the CTrade call boolean. Our adapter must use symbol-supported filling modes, inspect broker return codes, and reconcile actual broker deals/positions before declaring a fill.
- Restored snapshots can be stale while the EA was stopped. Reconcile to fresh broker positions/orders/deals before accepting any new entry.
- The inspected file protocol has no cryptographic message authentication. Protect terminal directories with OS permissions and keep one authorized local writer. Network exposure is not required for this design.

Recommendation: evaluate a pinned fork or a small source-level derivative on demo. Add durable intent IDs, per-account execution leadership, atomic file writes, command acknowledgements, rejected/unknown status handling, mandatory SL and dollar-risk sizing. Use broker-native Strategy Tester or a separate replay engine for testing; do not present DWX Connect as a backtesting solution.

## Legacy DWX ZeroMQ

The [README](https://github.com/darwinex/dwx-zeromq-connector/blob/5b0cf41b15d8811fab4e8164710f9c2c3f899609/README.md) states that the project is not actively maintained and points to DWX Connect as successor, adding MT5 support and removing third-party messaging dependencies. The tree contains an MQL4 server, not an MQL5 server. Setup requires mql-zmq plus libzmq/libsodium DLLs.

It offers asynchronous request/response and market-data messaging but is not a complete strategy or risk service. Source of interest: [Python connector](https://github.com/darwinex/dwx-zeromq-connector/blob/5b0cf41b15d8811fab4e8164710f9c2c3f899609/v2.0.1/python/api/DWX_ZeroMQ_Connector_v2_0_1_RC8.py). Prefer its successor for a new dual-platform build.

## PyTrader: auditability and licensing boundary

The [README](https://github.com/TheSnowGuru/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop/blob/ddbc2752aa2ca64b2aaa71f0ce6527fe0e7fbb27/README.md#L6) limits the demo to EURUSD, AUDCHF, NZDCHF, GBPNZD, and USDCAD, and links paid full MT4/MT5 editions. The public tree contains precompiled EA binaries; the inspected Python implementation does not establish what the binary EA enforces. No clearly stated repository licence was found, so do not assume permission to vendor the code.

The [Python client](https://github.com/TheSnowGuru/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop/blob/ddbc2752aa2ca64b2aaa71f0ce6527fe0e7fbb27/Pytrader_API_V4_01.py#L244) uses a plain TCP socket and optional shared authorization string; this is not proof of transport encryption. Its [instrument metadata](https://github.com/TheSnowGuru/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop/blob/ddbc2752aa2ca64b2aaa71f0ce6527fe0e7fbb27/Pytrader_API_V4_01.py#L792) includes min/max lots, lot step, tick value/size, stop level and contract size. The [order request](https://github.com/TheSnowGuru/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop/blob/ddbc2752aa2ca64b2aaa71f0ce6527fe0e7fbb27/Pytrader_API_V4_01.py#L2207) accepts an instrument mapping, volume, SL/TP, magic number and comment. A command send can time out after delivery; without a persistent intent/broker reconciliation layer, a blind resubmission remains unsafe. Such a layer was not found in the inspected request function.

Assessment: evaluate only if the paid connector, limited source visibility, and licensing are acceptable. Not the first choice for this small-budget, auditable project.

## MtApi: comprehensive dual-platform .NET bridge

The [README](https://github.com/vdemydiuk/mtapi/blob/dac342da2cdfc53b0b227e1d831c87a843aa525a/README.md) specifies MT4 and MT5 variants, source EAs, .NET 8, native DLLs, Visual Studio/installer dependencies, and local/remote connections. It is a terminal bridge, not a direct broker-server API. Its [MIT licence](https://github.com/vdemydiuk/mtapi/blob/dac342da2cdfc53b0b227e1d831c87a843aa525a/LICENSE) permits reuse subject to notices.

The inspected [MT5 C# client](https://github.com/vdemydiuk/mtapi/blob/dac342da2cdfc53b0b227e1d831c87a843aa525a/MtApi5/MtApi5Client.cs#L251) exposes MqlTradeRequest/MqlTradeResult, OrderCheck, margin/profit queries, account/symbol queries and trade events. The [MQL server](https://github.com/vdemydiuk/mtapi/blob/dac342da2cdfc53b0b227e1d831c87a843aa525a/mq5/MtApi5.mq5#L3109) serializes trade results and transaction events. These are useful building blocks for reconciling sends and actual broker outcomes.

The [RPC transport](https://github.com/vdemydiuk/mtapi/blob/dac342da2cdfc53b0b227e1d831c87a843aa525a/MtClient/MtRpcClient.cs#L26) connects using plain ws:// and request IDs in process memory. Connection events and timeouts are available; persistent risk policy, strategy intent deduplication, and account-wide leadership are still application responsibilities, not proven by this bridge. Keep it local or add authenticated encrypted transport for remote use.

Assessment: credible alternative for a C# product, but its DLL/.NET/toolchain footprint is unnecessary for a small first Python/MQL implementation unless its richer API is specifically needed.

## MetaTrader MCP Server: useful agent example with execution caveats

The [README](https://github.com/ariadng/metatrader-mcp-server/blob/bd2ff591e32cb492fafefe74221d502dd78b71ef/README.md) and [client](https://github.com/ariadng/metatrader-mcp-server/blob/bd2ff591e32cb492fafefe74221d502dd78b71ef/src/metatrader_client/client.py) identify MT5, not both platforms. It offers account/quote/history tools and direct trading actions. The README warns about unauthenticated remote SSE exposure and describes a bind-all-interfaces default; its suggested direct execution behaviour should not be imported into a production risk policy.

Static code findings:
- The [MCP market-order tool](https://github.com/ariadng/metatrader-mcp-server/blob/bd2ff591e32cb492fafefe74221d502dd78b71ef/src/metatrader_mcp/server.py#L149) accepts symbol, volume and type only, then invokes an order function whose SL defaults to zero. An independent adapter must require stop protection at entry.
- In [send_order](https://github.com/ariadng/metatrader-mcp-server/blob/bd2ff591e32cb492fafefe74221d502dd78b71ef/src/metatrader_client/order/send_order.py#L197), after order_send it checks last_error and reports success without inspecting response.retcode. MetaQuotes' [official Python order_send example](https://www.mql5.com/en/docs/python_metatrader5/mt5ordersend_py) explicitly checks the trade result retcode. A local API call succeeding does not prove broker execution.
- The inspected volume check is a generic 0–100 lot range; an account-equity loss budget and broker volume-step validation are not present in that routine.

These are static observations, not live reproductions or an exhaustive security audit. Reuse tool separation and observation schemas as reference; initially expose only read-only account/market/analytics tools to the agent, with execution exclusively through a separately tested risk-controlled bot.

## Integration requirements for the parent design

1. Broker/terminal identity, server, account currency and contract metadata must be queried; never hard-code a dollar-to-cent scaling or a symbol suffix from memory.
2. MT4 and MT5 need adapter-specific order semantics, netting/hedging handling and separate platform tests.
3. One account/execution leader; a second terminal/agent cannot independently consume the same remaining loss budget.
4. Stable intent ID persisted before send; unknown outcome => reconcile, do not blindly retry.
5. Validate loss at SL in account currency, spread, quote age, volume min/step/max, margin, broker stop distance, session state and open exposure before every entry.
6. Broker-side stop protection is needed; loss limits can trigger halts but cannot guarantee a loss ceiling during gaps/slippage.
7. Reconcile broker positions/orders/deals on startup and after reconnect; preserve risk budget and kill state across crashes.
8. No bridge or agent framework reviewed here demonstrates a profitable HFM forex strategy or validates a KES6,500 opening minimum. Those remain separate account/strategy questions.



---

# Financial-agent repository evidence

Reviewed 2026-11-09. Read-only review of repository metadata, full READMEs, and the named source files below. No dependencies installed, code executed, account connected, or trades placed. This is a targeted source review, not a complete security audit or independent verification of trading returns.

## Main finding

These five projects offer useful research, evaluation, provenance and control patterns. None is a ready-made HFM forex execution system for both MT4 and MT5 in the inspected README/tree/code paths. That absence is limited to the scope inspected; integration remains possible through a new broker adapter. Agent output and a broker-ready, quantity-sized, reconciled order are materially different things.

| Repository | Default-branch commit inspected | Commit date UTC | Archive flag | License | Decision for this project |
|---|---|---|---|---|---|
| TauricResearch/TradingAgents | 9fa1196fffbcfd9de5146d2dd2869df84ab99838 | 2026-11-04 | false | Apache-2.0 | Borrow research-role separation, typed reports, dated evidence, checkpointing. Do not use its decision-quality backtest as a live portfolio simulator. |
| AI4Finance-Foundation/FinRobot | 63e1884a42ea7b729551a5424b4bd6a65af636e0 | 2026-10-24 | false | Apache-2.0, including desktop subtree | Borrow deterministic calculation/provenance and held-out strategy-selection patterns; do not use its stock, zero-friction backtest unchanged for forex. |
| microsoft/RD-Agent | 484776c211e4fbbeef03e0ec00d6bbee7362a4f4 | 2026-09-23 | false | MIT | Later, isolated offline research loop. Keep away from live credentials and deployed strategy mutation. |
| microsoft/qlib | 54355232463878d2eebb91fe0ee5fa7fa1f5976c | 2026-10-08 | false | MIT | Later ML research/backtest component if the data and task justify it; not an HFM execution adapter. |
| Open-Finance-Lab/AgenticTrading | e27b5eb141265df618a228a99aab41b3b97e9767 | 2026-11-05 | false | OpenMDW-1.0 (GitHub SPDX NOASSERTION) | Borrow trace/evaluation/control seams; distinguish its simulations, paper stub, and separate Robinhood live path. |

Dates are actual default-branch commit committer dates, not GitHub pushed_at (which can refer to other branches). Licenses were checked in source; all five metadata archive flags are false. These facts do not establish code quality or profitability.

## TradingAgents

The README describes analyst roles, opposing research arguments and a risk/portfolio-manager discussion. It supports multiple hosted LLMs and local Ollama; external data includes Yahoo, optional Alpha Vantage/FRED and social feeds. More analyst/debate rounds mean more model work; no per-run dollar estimate was measured here. [README](https://github.com/TauricResearch/TradingAgents/blob/9fa1196fffbcfd9de5146d2dd2869df84ab99838/README.md)

Actual code is more useful than the broad diagram: TradingAgentsGraph.propagate returns a final state and a rating, while the portfolio manager produces a typed decision with a free-text fallback. It has NO_EXTERNAL_TOOLS rather than a broker order call in that node. This is analysis and recommendation generation, not a deterministic account-loss gate. [Graph](https://github.com/TauricResearch/TradingAgents/blob/9fa1196fffbcfd9de5146d2dd2869df84ab99838/tradingagents/graph/trading_graph.py), [portfolio manager](https://github.com/TauricResearch/TradingAgents/blob/9fa1196fffbcfd9de5146d2dd2869df84ab99838/tradingagents/agents/managers/portfolio_manager.py)

The backtest module explicitly defines its scope as decision-quality scoring across ticker/date cells. It has no carried-forward position, fill quantity, fill price or cash ledger. Its results text also acknowledges one model sample per cell and unarchived text feeds, limiting repeatability. Therefore a favorable score is not evidence that the proposed HFM bot will survive spreads, stop-outs or low balance. [Backtest source](https://github.com/TauricResearch/TradingAgents/blob/9fa1196fffbcfd9de5146d2dd2869df84ab99838/tradingagents/backtest.py)

Adopt: dated evidence, constrained analyst tools, typed output, checkpoint/resume and separate evaluation log. For a small project begin with one supervisory agent, adding research roles only when a measured evaluation improvement justifies the cost. Keep actual position sizing/execution outside the LLM. [License](https://github.com/TauricResearch/TradingAgents/blob/9fa1196fffbcfd9de5146d2dd2869df84ab99838/LICENSE)

## FinRobot

The current repository has three generations. V0 AutoGen is educational and is what pip install finrobot installs; V1 is an equity-report web application; V2 finrobot_desktop uses PydanticAI, FastAPI, SQLite and React/Tauri. The README calls V2 production, but that claim was not independently certified by this review. Its research inputs are principally company data/filings/news; the listed FX provider does not establish a MetaTrader trade connector. [Root README](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/README.md)

The desktop data agent gets validated data tools; other subagents do not all receive arbitrary data access. Its documentation separates pure-Python finance calculations from model-written narrative and records provenance. This is a strong design pattern for our bot's account statistics, risk amounts, observed prices and performance report. It requires the user's LLM key for analysis; some data providers are optional. Browser-only mode is documented as loopback but unauthenticated, so do not copy that deployment default into a remotely accessible trading control panel. [Agent factory](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/finrobot_desktop/finrobot/engine/agents/factory.py), [desktop documentation](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/finrobot_desktop/README.md)

Its strategy-selection function tunes only on an in-sample segment, evaluates the selected parameters once on an untouched out-of-sample tail, and marks a warning when an honest holdout cannot be formed. That is useful. However, its actual BackTrader adapter restricts itself to US-equity T+0 and explicitly warns that commission and slippage are zero. The adapter has no HFM margin, rollover, bid/ask spread or cent-account model demonstrated here. Its default strategy-selection cash is USD100,000, not our budget. [Selection source](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/finrobot_desktop/finrobot/engine/backtest/strategy_agent.py), [BackTrader adapter](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/finrobot_desktop/finrobot/engine/backtest/backtrader_adapter.py)

Adopt: deterministic numbers, traceable evidence, validated tool inputs and untouched holdout. Replace the market/cost/execution simulation before considering its strategy results applicable to forex. [Desktop license](https://github.com/AI4Finance-Foundation/FinRobot/blob/63e1884a42ea7b729551a5424b4bd6a65af636e0/finrobot_desktop/LICENSE)

## RD-Agent

RD-Agent generates research hypotheses, implements factors/models, runs experiments, and feeds results into the next proposal. The quant loop has distinct proposal, coding, running and feedback stages. Its Qlib workspace executes in Docker or Conda and reads Qlib experiment metrics, making it an R&D system rather than an HFM broker router. [Quant loop](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/app/qlib_rd_loop/quant.py), [workspace](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/scenarios/qlib/experiment/workspace.py)

The provided baseline is CSI300 equities against SH000300, daily TopkDropoutStrategy, account value 100,000,000, minimum cost 5 and LightGBM configured with 20 threads. Its chronological train/valid/test segments are useful, but the default data, market and transaction assumptions are unsuitable for a USD40/50 forex pilot. [Baseline configuration](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/rdagent/scenarios/qlib/experiment/factor_template/conf_baseline.yaml)

The README configures chat and embedding providers/API keys and warns that the web UI can launch generated code, requiring trusted operator access and isolated least-privileged workers. Its paper's performance and cost claims are research claims, not measured costs/returns for this user's HFM account. Adopt the proposal-versus-evaluation separation only in an offline sandbox with a fixed experiment budget and no broker secrets. Never let the research loop replace the live risk policy or automatically promote its latest candidate. [README](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/README.md), [MIT license](https://github.com/microsoft/RD-Agent/blob/484776c211e4fbbeef03e0ec00d6bbee7362a4f4/LICENSE)

## Qlib

Qlib is a modular data, forecasting, portfolio and backtest research framework. The examined exchange computes simulated fills, transaction costs, market-impact costs, stock suspension checks and market limits; executors pass decisions into that exchange and update an account ledger. These are substantial simulation components, not evidence of a MetaTrader order_send integration. [Exchange](https://github.com/microsoft/qlib/blob/54355232463878d2eebb91fe0ee5fa7fa1f5976c/qlib/backtest/exchange.py), [executor](https://github.com/microsoft/qlib/blob/54355232463878d2eebb91fe0ee5fa7fa1f5976c/qlib/backtest/executor.py)

The README says its official dataset is temporarily disabled and points to community-provided data. Current source also carries warnings about restricted artifact/config loading and unreleased source migrations. Pin a known revision/release and control artifact trust rather than copying a random latest-main installation guide. For forex we must supply suitable timestamped data, bid/ask and broker-cost semantics, session calendar and leverage/margin behavior. Adopt as a later research option if simpler native Strategy Tester baselines are insufficient. [README](https://github.com/microsoft/qlib/blob/54355232463878d2eebb91fe0ee5fa7fa1f5976c/README.md), [MIT license](https://github.com/microsoft/qlib/blob/54355232463878d2eebb91fe0ee5fa7fa1f5976c/LICENSE)

## AgenticTrading

The project is an experimental agent research/evaluation platform with a dashboard, decision logs, backtests, leaderboards and a separate orchestration framework. Its simulated live leaderboard uses no real money; the README says a news feed is paused and shows a labelled snapshot. It describes Alpaca/Robinhood integrations, not HFM/MT4/MT5. [README](https://github.com/Open-Finance-Lab/AgenticTrading/blob/e27b5eb141265df618a228a99aab41b3b97e9767/README.md)

Important source distinction: v2 PaperBackend explicitly raises NotImplementedError; the AlpacaPaperTradingClient inspected is read-only. In a separate module there IS a real-money Robinhood path with pure risk/review helpers, an environment-controlled live arming switch and a per-order notional cap. Its idempotency cache and per-user locks shown in that module are process-memory structures, so a durable restart-safe order ledger is still necessary in our design; this observation is not a repo-wide security verdict. [Paper stub](https://github.com/Open-Finance-Lab/AgenticTrading/blob/e27b5eb141265df618a228a99aab41b3b97e9767/dashboard/backend/execution/paper_backend.py), [Alpaca reader](https://github.com/Open-Finance-Lab/AgenticTrading/blob/e27b5eb141265df618a228a99aab41b3b97e9767/dashboard/backend/infrastructure/brokers/alpaca_paper.py), [Robinhood live service](https://github.com/Open-Finance-Lab/AgenticTrading/blob/e27b5eb141265df618a228a99aab41b3b97e9767/dashboard/backend/execution/robinhood_live_service.py)

Its simulated trading execution has deterministic cash, cost, tick-rounding and rejection accounting; adapt the principle rather than stock-specific quantities. Its license is OpenMDW-1.0, which grants broad use/modification/distribution subject to its actual notice and other terms; it is not labelled noncommercial here. Read that license and third-party notices before copying components. [Simulation source](https://github.com/Open-Finance-Lab/AgenticTrading/blob/e27b5eb141265df618a228a99aab41b3b97e9767/dashboard/backend/domain/trading/execution.py), [license](https://github.com/Open-Finance-Lab/AgenticTrading/blob/e27b5eb141265df618a228a99aab41b3b97e9767/LICENSE)

## Architecture recommendation for the parent report (design inference)

Use a small supervisor/research agent with typed tools for reading account and execution state, requesting bounded offline experiments, explaining evidence, and pausing execution. The bot beneath it executes one fixed, versioned strategy through MT4/MT5 adapters. Independent deterministic policy checks compute loss-at-stop, lot step/minimum, margin, spread, fresh-price status, cumulative exposure and loss pause rules. The LLM cannot raise limits, enable live mode or edit deployed strategy code.

Keep a durable intent/order/fill ledger and reconcile broker state before retrying unknown-status submissions; the connector needs to distinguish an acknowledgement timeout from an unfilled order. Maintain only one live executor initially, even while testing both platform versions on demo. Model hosting/data calls are an operating budget separate from trade capital. Prefer infrequent summaries/research to LLM calls on every tick.

Candidate evaluation must use broker-specific costs, chronological holdouts, recorded data availability and realistic position constraints. A clean test suite, many agents, a risk-manager persona, GitHub stars or a research-paper return do not establish a live profitable edge. These are engineering recommendations from the reviewed seams, not claims of guaranteed safety or profitability.


---

# Execution engines: source inspection for an HFM agent + bot
Reviewed 2026-11-09. Read-only GitHub review; no project was installed or executed, no broker connection or trade was made. This is source evidence, not a security audit or verified performance benchmark.

## Scope and conclusion
Four established repositories were examined at pinned default-branch commits. They contain useful execution, reconciliation, simulation and risk-control patterns. None of their inspected adapter catalogues/tree paths exposes a native HFM/MT4/MT5 adapter. That bounded negative finding does not claim that no third-party adapter or fork exists.

For a small HFM account requiring both MT4 and MT5, use these as design references around a small MetaTrader-native executor/connector; adopting a whole generic engine would add adapter, deployment and parity work. A research agent should propose strategy/configuration candidates, while fixed code enforces limits independently. These repositories do not establish that an HFM forex strategy will be profitable.

## Repository matrix
| Repository | Pinned commit / latest default-branch commit date (UTC) | License inspected | What the inspected source actually offers | Reuse decision |
|---|---|---|---|---|
| [Freqtrade](https://github.com/freqtrade/freqtrade) | `227997806986013fb6544d9253429855c603ca97`, 2026-11-09 06:08 | GPLv3 | Python crypto-exchange bot; dry run, backtests, protections, persisted trade/order state and startup order refresh | Adopt protection, recovery and testing patterns; do not present as an HFM connector |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | `772f35e5b5a0ad9204962503873a458692680540`, 2026-11-09 08:50 | LGPLv3 | Rust/Python event-driven multi-asset engine, venue adapters, risk gateway, event-backed reconciliation | Strongest reference for order/state correctness; integrating entire engine is a later option |
| [QuantConnect LEAN](https://github.com/QuantConnect/Lean) | `cc98c42f5543256cea0a33e4521401e42303b7d7`, 2026-11-06 19:00 | Apache 2.0 | Event-driven backtest/live engine, brokerage contracts, buying-power validation, fill/slippage models and portfolio risk models | Useful reference/optional independent research harness; requires HFM integration work |
| [Backtrader](https://github.com/mementum/backtrader) | `b853d7c90b6721476eb5a5ea3135224e33db1f14`, 2023-04-19 14:13 | GPLv3 | Python research/backtest engine, simulated broker, configurable slippage/commission and drawdown analyzers; README lists IB, Visual Chart and Oanda integrations | Optional prototype backtester, lower priority given old default-branch activity and legacy connector examples |

All four metadata responses report `archived=false`. Recent commit activity is a maintenance signal, not a proof of safety or quality. The Freqtrade and Nautilus pins are development branches, not recommendations to deploy unreleased tips.

License source links: [Freqtrade](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/LICENSE), [Nautilus](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/LICENSE), [LEAN](https://github.com/QuantConnect/Lean/blob/cc98c42f5543256cea0a33e4521401e42303b7d7/LICENSE), [Backtrader](https://github.com/mementum/backtrader/blob/b853d7c90b6721476eb5a5ea3135224e33db1f14/LICENSE). Before code reuse/distribution, review the specific license obligations; architectural ideas need not be copied as source. This report is not a legal opinion.

## Freqtrade: concretely useful controls
- [README](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/README.md) explicitly describes a crypto bot and exchange integrations, with Python 3.12+, optional web/Telegram control, and recommended minimum resources of 2 GB RAM, 2 vCPU and 1 GB disk. It is not a forex/MetaTrader runtime.
- [StoplossGuard](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/freqtrade/plugins/protections/stoploss_guard.py) inspects recent closed trades and creates timed global/per-pair/per-side entry locks after a configured number of loss exits. This is a real code path, not merely an agent's promise to be cautious.
- [MaxDrawdown](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/freqtrade/plugins/protections/max_drawdown_protection.py) computes a configurable drawdown window from closed trades and returns a lock. Its equity mode uses starting balance and realized closed-trade profits. It is not by itself a continuously marked-to-market account loss limit; an HFM implementation should also check current broker equity, floating P/L, manual/external positions and reserved risk.
- [Protection documentation](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/docs/includes/protections.md) says protections must be explicitly enabled for backtests; otherwise strategy-only results can omit live entry locks. [Protection unit tests](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/tests/plugins/test_protections.py) cover these handlers. Tests were inspected, not run.
- [freqtradebot.py](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/freqtrade/freqtradebot.py#L573) refreshes persisted open orders from venue reports during startup, and uses locks around interacting exit paths. Recovery should be adapted, not copied blindly: this source also has exchange-specific assumptions, including treating some sufficiently old invalid orders as cancelled.
- [Lookahead analysis](https://github.com/freqtrade/freqtrade/blob/227997806986013fb6544d9253429855c603ca97/docs/lookahead-analysis.md) detects changes between full-history and sliced strategy calculations. Adopt the causal-data testing idea for forex features. Passing such a test does not prove out-of-sample profitability.

## NautilusTrader: strongest state/recovery model
- [README](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/README.md) describes Rust-native execution with Python composition, a common backtest/live runtime and optional Redis state persistence. It includes crypto and traditional-market integrations; its inspected integration catalogue does not list HFM/MetaTrader.
- [Adapters documentation](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/docs/concepts/adapters.md) separates instrument provider, market-data client and execution client, with explicit routing. This is a useful design for a common strategy/risk interface feeding MT4 and MT5 adapters.
- [Risk configuration](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/crates/risk/src/engine/config.rs#L46) contains submit/modify rate limits and per-instrument maximum notional caps. A bypass option exists, so defaults/settings must be reviewed. The trading agent should not be allowed to change or bypass the HFM risk policy.
- [Risk engine](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/crates/risk/src/engine/mod.rs#L415) implements halted trading state and validated reducing-position submissions. These are distinct controls rather than conflating “pause new entries” with “disable protective exits”.
- [Reconciliation guide](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/docs/concepts/execution/reconciliation.md) treats explicit venue position reports as authoritative and missing reports as unknown rather than flat. Unresolved included position reports block startup. This is exactly the issue a reconnecting MT4/MT5 bot must handle before sending fresh orders.
- [Execution manager](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/crates/live/src/execution/manager.rs#L141) handles startup, inflight orders, external order discovery and fill validation. Submission recovery preserves unresolved identities rather than erasing them when retries expire. A timed-out submit must not simply be sent again with a new identity.
- [Startup reconciliation specifications](https://github.com/nautechsystems/nautilus_trader/blob/772f35e5b5a0ad9204962503873a458692680540/crates/live/tests/spec/features/startup_reconciliation.feature) cover strategy startup after reconciliation, missing opening prices, and late reports after restart without double-counting recovered fills. These are inspected scenarios, not test results independently reproduced here.
- Practical caveat: this inspected branch has a Rust-native v2 migration. Prefer a vetted stable version if adopting it later; avoid turning a first HFM prototype into an engine migration project.

## LEAN: buying power and simulation are separate from strategy signals
- [README](https://github.com/QuantConnect/Lean/blob/cc98c42f5543256cea0a33e4521401e42303b7d7/readme.md) describes multi-market backtesting/live execution and local Docker workflows, with .NET/C# core and Python algorithm support. It is a full platform; local software, commercial services, brokerage connectivity and market data have distinct availability/costs. No dollar hosting estimate is inferred here.
- [BrokerageTransactionHandler](https://github.com/QuantConnect/Lean/blob/cc98c42f5543256cea0a33e4521401e42303b7d7/Engine/TransactionHandlers/BrokerageTransactionHandler.cs) validates buying power, handles broker account updates, synchronizes balances and tracks asynchronous order requests. Code paths and errors distinguish order processing failures from completed trading actions.
- [BacktestingBrokerage](https://github.com/QuantConnect/Lean/blob/cc98c42f5543256cea0a33e4521401e42303b7d7/Brokerages/Backtesting/BacktestingBrokerage.cs) rechecks buying power before simulated fills, applies each security's fill model and marks insufficient buying power invalid.
- [FillModel](https://github.com/QuantConnect/Lean/blob/cc98c42f5543256cea0a33e4521401e42303b7d7/Common/Orders/Fills/FillModel.cs#L297) addresses stale prices and configurable slippage. Its behavior depends on configured model/data; do not advertise a generic backtest as realistic merely because it uses LEAN.
- [MaximumDrawdownPercentPortfolio](https://github.com/QuantConnect/Lean/blob/cc98c42f5543256cea0a33e4521401e42303b7d7/Algorithm.Framework/Risk/MaximumDrawdownPercentPortfolio.cs) emits zero-position targets and cancels insights after a threshold, but its implementation also resets its initialized baseline. Despite the class summary's manual-restart wording, do not treat that model as a permanent risk halt without checking the surrounding algorithm. Our desired HFM halt should be persisted and explicitly reset under policy.

## Backtrader: useful simulator, not current broker evidence
- [README](https://github.com/mementum/backtrader/blob/b853d7c90b6721476eb5a5ea3135224e33db1f14/README.rst) is a live/backtesting library with a simulated broker, multiple data feeds and legacy IB/Oanda/Visual Chart examples. It does not establish HFM support.
- [BackBroker](https://github.com/mementum/backtrader/blob/b853d7c90b6721476eb5a5ea3135224e33db1f14/backtrader/brokers/bbroker.py) checks cash/margin on submitted orders, supports fixed/percentage slippage, bracket/OCO handling and commission accounting. Default slippage is zero and some modes cap prices to bar highs/lows, so test configuration matters.
- [Drawdown analyzers](https://github.com/mementum/backtrader/blob/b853d7c90b6721476eb5a5ea3135224e33db1f14/backtrader/analyzers/drawdown.py) calculate percentage/money drawdowns and duration; analytics are not enforcement.
- Maintenance caveat: default-branch last commit is 2023-04-19, though repository metadata says not archived. Avoid claiming compatibility with today's HFM or Python environment without separate verification.

## Minimum controls to carry into the HFM design (recommendation)
1. One authoritative account-level risk ledger shared across both platform adapters; duplicate instances cannot each consume the full risk budget.
2. Persist an intent ID and submission state before sending. Unknown outcome means reconcile broker orders/deals/positions before retrying.
3. Startup/reconnect must compare broker state, retained tickets/deals and local state. A missing snapshot is not proof of no exposure.
4. Enforce symbol contract/tick value, lot min/step, stop distance, account currency, spread, margin, price freshness and total open risk in executable code.
5. Persistent entry pauses for daily equity loss, drawdown, repeated failures and stale data; protective broker stops and risk-reducing actions remain separately governed. Thresholds are user-approved strategy/risk inputs, not taken from repository demo defaults.
6. Record both proposed and rejected intents, broker acknowledgements, fills and realized/unrealized P/L. Reconcile periodically and on restart.
7. Match actual broker costs and protections in historical tests; run unseen-period and demo forward tests; evaluate server disconnections, timeouts, duplicate deliveries and restarts.
8. Agent research/model changes stay offline/in a candidate registry. Neither research confidence nor an LLM “risk manager” can promote live code or relax an independent guard.

These controls improve operational correctness. They do not make losses impossible, guarantee stop prices, create a proven trading edge, or establish that the user's small balance supports an intended stop distance.



---

# Additional agent/bot source evidence

Reviewed 2026-11-09. Read-only repository metadata, pinned README, licence files where present, and selected source paths. No repository code was installed or executed and no broker account was connected. The following observations are scoped static findings; they are not reproduced live failures or complete security audits.

| Repository | Revision / default-branch commit date UTC | Licence | Actual relevance and decision |
|---|---|---|---|
| [mcGeorge66/OpenForexAI](https://github.com/mcGeorge66/OpenForexAI/tree/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5) | 96e20b1a6f7466a7840cbe654c5b00945c8bd2b5 / 2026-09-22 | MIT | Close agent-plus-forex example, with MT5/Oanda adapters. README explicitly labels beta/practice use and warns against unattended real money. Useful event/tool/adaptor patterns; no MT4 adapter found in inspected broker tree. |
| [flukelaster/ai-trading-agent](https://github.com/flukelaster/ai-trading-agent/tree/e85c1861a0132c870df27b807afa6e9f26205c57) | e85c1861a0132c870df27b807afa6e9f26205c57 / 2026-05-03 | README labels licence Private; no LICENSE found in inspected tree/API licence field absent | Very close conceptual dashboard/agent/bot example, but MT5/XM-oriented. Reference only; do not assume permission to copy publicly visible code. |
| [dceoy/mt5api](https://github.com/dceoy/mt5api/tree/9d607c643002f4907906fbdbeb932d2d22d89951) | 9d607c643002f4907906fbdbeb932d2d22d89951 / 2026-11-06 | MIT | Small Windows MT5 REST adapter, not strategy/agent orchestration and not MT4. Useful explicit live-send gating pattern. |
| [kernc/backtesting.py](https://github.com/kernc/backtesting.py/tree/ca2e2611621e472542ba90f7243a1fa06a7d7108) | ca2e2611621e472542ba90f7243a1fa06a7d7108 / 2026-08-05 | AGPL-3.0 | Lightweight research simulator, with configurable spread/commission/margin. Not an HFM connector and not a substitute for broker-specific fill tests. |

All four metadata archive flags were false at inspection. Source activity is not a certification. Broker compatibility and performance remain untested.

## OpenForexAI

The [README](https://github.com/mcGeorge66/OpenForexAI/blob/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5/README.md) describes a configurable multi-agent forex system and explicitly restricts its readiness claim to beta/practice use. The [MIT licence](https://github.com/mcGeorge66/OpenForexAI/blob/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5/LICENSE.md) was inspected.

Its [MT5 broker adapter](https://github.com/mcGeorge66/OpenForexAI/blob/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5/openforexai/adapters/brokers/mt5.py) implements real order_send calls and checks trade retcode; it is more than a narrative-only agent. This does not demonstrate HFM broker compatibility or complete handling of all partial/pending/unknown results. The inspected broker tree contained MT5 and Oanda, not MT4.

The [tool dispatcher](https://github.com/mcGeorge66/OpenForexAI/blob/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5/openforexai/tools/dispatcher.py) documents direct execution as the default, supervisor gating, and an unimplemented human approval mode in its module contract. Its [auto-order schema](https://github.com/mcGeorge66/OpenForexAI/blob/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5/openforexai/tools/trading/auto_place_order.py) permits explicit size and risk-percentage overrides. The [shared execution routine](https://github.com/mcGeorge66/OpenForexAI/blob/96e20b1a6f7466a7840cbe654c5b00945c8bd2b5/openforexai/tools/trading/order_execution.py) contains sizing, source snapshots and event-based execution.

Design inference: borrow typed broker/event interfaces and inspection UI ideas. Establish a separate immutable risk policy and an explicit operator-owned release state; do not import beta autonomy defaults or assume any LLM supervisor provides a monetary safety boundary.

## ai-trading-agent

The [README](https://github.com/flukelaster/ai-trading-agent/blob/e85c1861a0132c870df27b807afa6e9f26205c57/README.md) describes eight roles, a dashboard, token accounting and an MT5 bridge for an XM deployment. It includes a Private licence badge; a repository LICENSE file was not found. These are feature claims, not independently run tests or verified returns.

The actual [broker tool wrapper](https://github.com/flukelaster/ai-trading-agent/blob/e85c1861a0132c870df27b807afa6e9f26205c57/backend/mcp_server/tools/broker.py) does validate guardrails before submitting and branches across shadow/paper/micro/live modes. This is a useful architectural seam, not evidence that every execution path is secure.

In the [risk-sizing method](https://github.com/flukelaster/ai-trading-agent/blob/e85c1861a0132c870df27b807afa6e9f26205c57/backend/app/risk/manager.py#L107), the calculated size is rounded and clamped upward to MIN_LOT. A separate check would have to reject any resulting loss-at-stop above the monetary budget; the method by itself does not guarantee that. Its [order executor](https://github.com/flukelaster/ai-trading-agent/blob/e85c1861a0132c870df27b807afa6e9f26205c57/backend/app/mt5/order_executor.py) retries generic transient failures with backoff without showing persistent intent reconciliation inside that method. The [circuit breaker](https://github.com/flukelaster/ai-trading-agent/blob/e85c1861a0132c870df27b807afa6e9f26205c57/backend/app/risk/circuit_breaker.py) tracks daily outcomes in Redis.

Design inference: extract ideas about rollout visibility, cost accounting and traces without copying unlicensed code. Our implementation must reject below-minimum risk sizing and distinguish an unknown broker outcome from a rejected order before resubmission.

## mt5api

The [README](https://github.com/dceoy/mt5api/blob/9d607c643002f4907906fbdbeb932d2d22d89951/README.md) identifies a FastAPI/pdmt5 adapter running beside a logged-in Windows MT5 terminal; clients can be remote. It explicitly excludes strategy orchestration.

The [trading router](https://github.com/dceoy/mt5api/blob/9d607c643002f4907906fbdbeb932d2d22d89951/mt5api/routers/trading.py#L71) refuses order submission unless an environment flag is enabled and API-key authentication is configured. General auth is optional for other operations; deployment still needs appropriate protection. The [MIT licence](https://github.com/dceoy/mt5api/blob/9d607c643002f4907906fbdbeb932d2d22d89951/LICENSE) was checked. This is a useful small adapter/reference; it supplies neither MT4 support nor an account-wide strategy loss gate.

## backtesting.py

The [research example](https://github.com/kernc/backtesting.py/blob/ca2e2611621e472542ba90f7243a1fa06a7d7108/README.md) and [Backtest implementation](https://github.com/kernc/backtesting.py/blob/ca2e2611621e472542ba90f7243a1fa06a7d7108/backtesting/backtesting.py#L1196) support configured cash, spread, commission and margin. Defaults include cash 10,000, zero spread/commission and margin 1.0. A small leveraged forex account must be configured explicitly, with broker-specific quantity/currency and execution modelling; default charts are insufficient evidence. The [licence](https://github.com/kernc/backtesting.py/blob/ca2e2611621e472542ba90f7243a1fa06a7d7108/LICENSE.md) is AGPL-3.0. Consider it an optional research harness after reviewing reuse obligations; retain terminal-specific demo validation.

## Discovery record

Three GitHub repository queries were screened, eight results each: metatrader agent language:Python; mt4 mt5 connector; forex llm agent. Additional known upstream frameworks/connectors were selected for their direct architectural relevance. The combined review examined 18 repositories across these evidence files, with metadata, README/licence status and selected code paths pinned. Search hits without a source-level review are not counted as inspected. This is a targeted survey, not a complete census of GitHub.

OpenBB metadata was reachable, but its complete retrieval did not finish in the chosen pipeline; it was not counted as inspected and no adoption recommendation is based on it. Forks, trading screenshots and paper-return claims were not used as independent profitability evidence.



---

