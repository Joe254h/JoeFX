# Graph Report - joefx  (2026-11-19)

## Corpus Check
- 54 files · ~48,967 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .woff2 5, (none) 2, .cmd 2)

## Summary
- 684 nodes · 1808 edges · 42 communities (29 shown, 13 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 169 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `eb5e4566`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- service.py
- views.js
- test_review_fixes.py
- test_streaming.py
- test_backend_regressions.py
- JoeFX: repository review and build blueprint
- create_app
- RiskPolicy
- app.py
- test_core.py
- test_instruments.py
- scanner.py
- test_gold.py
- core.py
- test_native_protocol.py
- package.json
- claude_supervisor.py
- browser_smoke.cjs
- Design critique (not changed — recommendations, ranked)
- test_api.py
- JoeFX: six additional repositories, free news sources and social-source limits
- README.md
- JoeFX
- How the Claude API helps JoeFX
- JoeFX MT4 / MT5 integration
- LocalSecurity
- JoeFX implementation plan
- Gold extension — 19 November 2026
- Browser validation — 19 November 2026
- Validation record
- Research and strategy selection
- __main__.py
- JoeFX interface direction
- ARCHITECTURE.md
- OPERATOR_ACCEPTANCE.md
- THIRD_PARTY_NOTICES.md

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 77 edges
2. `Service` - 47 edges
3. `iso()` - 43 edges
4. `run_backtest()` - 36 edges
5. `Candle` - 35 edges
6. `$` - 33 edges
7. `sample_candles()` - 29 edges
8. `RiskPolicy` - 27 edges
9. `snapshot()` - 27 edges
10. `FiniteModel` - 25 edges

## Surprising Connections (you probably didn't know these)
- `Hard boundaries (keep these)` --references--> `RiskPolicy`  [INFERRED]
  docs/CLAUDE_API.md → joefx/core.py
- `API (`joefx/app.py`)` --references--> `instrument_options()`  [INFERRED]
  docs/CONTRACTS.md → joefx/core.py
- `Where it fits, mapped to today's weaknesses` --references--> `CalendarEvent`  [INFERRED]
  docs/CLAUDE_API.md → joefx/models.py
- `Working example (verified)` --references--> `scan_instruments()`  [INFERRED]
  docs/CLAUDE_API.md → examples/claude_supervisor.py
- `Working example (verified)` --references--> `market_state()`  [INFERRED]
  docs/CLAUDE_API.md → examples/claude_supervisor.py

## Import Cycles
- None detected.

## Communities (42 total, 13 thin omitted)

### Community 0 - "service.py"
Cohesion: 0.11
Nodes (30): iso(), utc_time(), refresh_feeds(), fetch(), audit(), baseline_update(), bridge_gates(), bridge_recent() (+22 more)

### Community 1 - "views.js"
Cohesion: 0.15
Nodes (55): api(), bootstrap(), connect(), observer, onQuote(), onReplay(), openStream(), perform() (+47 more)

### Community 2 - "test_review_fixes.py"
Cohesion: 0.07
Nodes (24): automation_tick(), lifespan(), automation_loop(), analyze_headline(), fetch_provider(), iso_codes(), parse_feed(), _text() (+16 more)

### Community 3 - "test_streaming.py"
Cohesion: 0.09
Nodes (18): stream(), EventHub, format_sse(), _offer(), stream_events(), load_example(), test_tool_runner_executes_joefx_tools_locally(), parse() (+10 more)

### Community 4 - "test_backend_regressions.py"
Cohesion: 0.10
Nodes (27): local(), test_agent_headline_analysis_and_explicit_news_refresh_tools(), test_bad_timestamp_and_csv_cells_are_not_reflected_in_api_errors(), test_closed_candle_freshness_blocks_demo_with_fresh_quote(), test_explicit_stop_reset_preserves_broker_lock_and_does_not_rearm(), test_headline_payload_cannot_invoke_agent_control_tools(), test_mt5_placed_or_timeout_cannot_be_reported_as_confirmed_fill(), test_paper_causal_fill_conservative_path_and_costs() (+19 more)

### Community 5 - "JoeFX: repository review and build blueprint"
Cohesion: 0.05
Nodes (41): A concrete first research baseline, Build phases with observable completion gates, Cost and practicality, Findings that change the design, First implementation stack and structure, Implementation brief for Joe, JoeFX: repository review and build blueprint, The account and product requirements (+33 more)

### Community 7 - "RiskPolicy"
Cohesion: 0.13
Nodes (23): Account, evaluate_risk(), _floor_volume(), Quote, RiskPolicy, _simulate(), cash_per_price(), close() (+15 more)

### Community 8 - "app.py"
Cohesion: 0.15
Nodes (16): FiniteModel, AckRequest, AgentRequest, ArmRequest, AutomationRequest, BacktestRequest, CalendarEvent, CalendarImport (+8 more)

### Community 9 - "test_core.py"
Cohesion: 0.17
Nodes (26): analyze_candles(), Candle, parse_csv(), _rescaled(), run_backtest(), sample_candles(), strategy_signal(), _validated() (+18 more)

### Community 10 - "test_instruments.py"
Cohesion: 0.13
Nodes (21): API (`joefx/app.py`), Core module (`joefx/core.py`), Native bridge protocol v1, News and agent, Shared implementation contracts, UI, canonical_symbol(), execution_symbol() (+13 more)

### Community 11 - "scanner.py"
Cohesion: 0.18
Nodes (14): pnl_conversion(), _signal(), usd_per_price_unit(), _account(), _backtest_summary(), _candidate_key(), scan_datasets(), scan_instrument() (+6 more)

### Community 12 - "test_gold.py"
Cohesion: 0.21
Nodes (13): gold_spec(), test_csv_actual_gold_spec_and_symbol_switch_disarm(), test_gold_backtest_cash_is_tick_based_and_costs_are_price_units(), fixed(), test_gold_gap_stop_uses_adverse_open(), test_gold_native_route_rounding_costs_terminal_import_and_off_disarm(), test_gold_paper_cash_matches_actual_contract_units(), test_gold_small_demo_cannot_round_up_and_recovery_requires_new_arm() (+5 more)

### Community 13 - "core.py"
Cohesion: 0.15
Nodes (5): _ema(), _monte_carlo(), _series(), _summary(), _wilder()

### Community 14 - "test_native_protocol.py"
Cohesion: 0.18
Nodes (5): MarketImport, Snapshot, test_actual_adapter_download_contains_complete_original_sources(), test_atr_levels_snap_toward_entry_before_native_risk_check(), test_native_wire_roundtrip_preserves_identity_and_uncertainty()

### Community 15 - "package.json"
Cohesion: 0.20
Nodes (11): description, devDependencies, axe-core@4.11.0, playwright@1.62.1, name, private, scripts, test:browser (+3 more)

### Community 16 - "claude_supervisor.py"
Cohesion: 0.25
Nodes (6): Working example (verified), ask_claude(), build_tools(), market_state(), news_context(), scan_instruments()

### Community 17 - "browser_smoke.cjs"
Cohesion: 0.18
Nodes (7): appRoot, assert, {chromium}, downloadEvidence, fs, path, results

### Community 18 - "Design critique (not changed — recommendations, ranked)"
Cohesion: 0.20
Nodes (10): Architecture, Capital (highest impact), Code quality and process, Code review — November 2026, Design critique (not changed — recommendations, ranked), News and fundamentals, Strategy and evidence, Verdict (+2 more)

### Community 19 - "test_api.py"
Cohesion: 0.20
Nodes (5): client(), test_calendar_surprise_blackout_and_invalid_time(), test_local_auth_origin_csrf_and_security_headers(), test_restart_stops_automation_and_retains_risk_and_ledger(), test_state_honest_sample_paper_step_reset_and_export()

### Community 20 - "JoeFX: six additional repositories, free news sources and social-source limits"
Cohesion: 0.22
Nodes (8): Additional source observations, Adopt now, defer, and cost discipline, Free primary news and economic-calendar sources, JoeFX: six additional repositories, free news sources and social-source limits, Main finding, Repository comparison, Strategy comparison and how to evaluate the claims, X and Instagram: what was actually accessible

### Community 22 - "JoeFX"
Cohesion: 0.22
Nodes (9): Commit and hosting, JoeFX, Live updates, Optional Claude API supervisor, Optional local language model, Source layout, Start on Windows, Tests (+1 more)

### Community 23 - "How the Claude API helps JoeFX"
Cohesion: 0.25
Nodes (8): Cost (rough, list prices as of November 2026), Hard boundaries (keep these), Headline classification (verified sketch), How the Claude API helps JoeFX, Recommended architecture, Streaming, What Claude will not do for this project, Where it fits, mapped to today's weaknesses

### Community 24 - "JoeFX MT4 / MT5 integration"
Cohesion: 0.29
Nodes (6): Explicit demo execution, Failure and recovery behavior, Install and observe first, JoeFX MT4 / MT5 integration, UTC offset and history, Validation limits

### Community 25 - "LocalSecurity"
Cohesion: 0.33
Nodes (3): LocalSecurity, respond(), secure_send()

### Community 26 - "JoeFX implementation plan"
Cohesion: 0.33
Nodes (5): Completion boundaries, Delivery sequence, JoeFX implementation plan, Progress, Review findings tracked during implementation

### Community 27 - "Gold extension — 19 November 2026"
Cohesion: 0.33
Nodes (5): API/UI additions, Gold extension — 19 November 2026, Instrument-aware calculations, Primary source checked, Remaining native completion

### Community 28 - "Browser validation — 19 November 2026"
Cohesion: 0.40
Nodes (5): Browser download limitation, Browser validation — 19 November 2026, Final review follow-up: broker observation panels, Reproduce, Results

### Community 29 - "Validation record"
Cohesion: 0.40
Nodes (5): Broker checks that cannot be replaced by software tests, Final handover checks, Research limits, Validation record, Verified software behavior

### Community 30 - "Research and strategy selection"
Cohesion: 0.50
Nodes (3): Fundamentals and sentiment, Primary engineering references, Research and strategy selection

## Knowledge Gaps
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `service.py`, `test_review_fixes.py`, `test_streaming.py`, `test_backend_regressions.py`, `app.py`, `test_instruments.py`, `scanner.py`, `test_gold.py`, `test_native_protocol.py`, `test_api.py`?**
  _High betweenness centrality (0.112) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `create_app()` (e.g. with `lifespan()` and `AckRequest`) actually correct?**
  _`create_app()` has 16 INFERRED edges - model-reasoned connections that need verification._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10807453416149068 - nodes in this community are weakly interconnected._
- **Why does `Service` connect `service.py` to `test_review_fixes.py`, `test_streaming.py`, `create_app`, `RiskPolicy`, `app.py`, `test_core.py`, `scanner.py`, `claude_supervisor.py`?**
  _High betweenness centrality (0.096) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `Service` (e.g. with `Account` and `Candle`) actually correct?**
  _`Service` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_review_fixes.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06787330316742081 - nodes in this community are weakly interconnected._
- **Why does `iso()` connect `service.py` to `test_review_fixes.py`, `test_streaming.py`, `RiskPolicy`, `test_core.py`, `test_instruments.py`, `scanner.py`, `test_gold.py`, `core.py`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._