# Graph Report - joefx  (2026-11-20)

## Corpus Check
- 71 files · ~62,466 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: .woff2 5, (none) 4, .cmd 2)

## Summary
- 971 nodes · 2471 edges · 59 communities (48 shown, 11 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 238 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e7562e92`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- service.py
- views.js
- test_backend_regressions.py
- test_streaming.py
- snapshot
- JoeFX: repository review and build blueprint
- create_app
- core.py
- app.py
- Candle
- test_instruments.py
- scanner.py
- test_gold.py
- test_hosted.py
- package.json
- claude_supervisor.py
- browser_smoke.cjs
- Design critique (not changed — recommendations, ranked)
- test_api.py
- JoeFX: six additional repositories, free news sources and social-source limits
- Research and strategy selection
- JoeFX
- How the Claude API helps JoeFX
- JoeFX MT4 / MT5 integration
- LocalSecurity
- JoeFX implementation plan
- Gold extension — 19 November 2026
- REAL_MONEY_READINESS.md
- Validation record
- steps
- __main__.py
- JoeFX interface direction
- ARCHITECTURE.md
- RiskPolicy
- test_robustness.py
- tests
- THIRD_PARTY_NOTICES.md
- ci.yml
- test_review_fixes.py
- with
- pytest
- test_upgrade.py
- Shared implementation contracts
- forecast.py
- Browser validation — 19 November 2026
- on
- browser
- forecast
- windows-launchers
- browser_multitab.cjs
- test_native_protocol.py
- Hosted research demo on Vercel
- package_source.py
- Free tools: what was installed, integrated or rejected (19 November 2026)

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 102 edges
2. `Service` - 63 edges
3. `iso()` - 49 edges
4. `Candle` - 41 edges
5. `$` - 41 edges
6. `run_backtest()` - 37 edges
7. `sample_candles()` - 35 edges
8. `snapshot()` - 30 edges
9. `RiskPolicy` - 29 edges
10. `FiniteModel` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Hard boundaries (keep these)` --references--> `RiskPolicy`  [INFERRED]
  docs/CLAUDE_API.md → joefx/core.py
- `API (`joefx/app.py`)` --references--> `instrument_options()`  [INFERRED]
  docs/CONTRACTS.md → joefx/core.py
- `Hardening pass — 20 November 2026` --references--> `evaluate_risk()`  [INFERRED]
  docs/CODE_REVIEW.md → joefx/core.py
- `Project skills — how to use them together` --references--> `create_app()`  [INFERRED]
  CLAUDE.md → joefx/app.py
- `Non-negotiable boundaries` --references--> `RiskPolicy`  [INFERRED]
  CLAUDE.md → joefx/core.py

## Import Cycles
- None detected.

## Communities (59 total, 11 thin omitted)

### Community 0 - "service.py"
Cohesion: 0.05
Nodes (50): iso(), utc_time(), refresh_feeds(), fetch(), audit(), baseline_update(), bridge_gates(), bridge_recent() (+42 more)

### Community 1 - "views.js"
Cohesion: 0.09
Nodes (82): api(), bootstrap(), commands(), confirmDialog(), connect(), dispatchStream(), indicators, observer (+74 more)

### Community 2 - "test_backend_regressions.py"
Cohesion: 0.10
Nodes (9): local(), test_agent_headline_analysis_and_explicit_news_refresh_tools(), test_bad_timestamp_and_csv_cells_are_not_reflected_in_api_errors(), test_closed_candle_freshness_blocks_demo_with_fresh_quote(), test_explicit_stop_reset_preserves_broker_lock_and_does_not_rearm(), test_headline_payload_cannot_invoke_agent_control_tools(), test_mt5_placed_or_timeout_cannot_be_reported_as_confirmed_fill(), test_paper_causal_fill_conservative_path_and_costs() (+1 more)

### Community 3 - "test_streaming.py"
Cohesion: 0.11
Nodes (19): EventHub, format_sse(), _offer(), stream_events(), load_example(), test_tool_runner_executes_joefx_tools_locally(), parse(), test_format_sse_is_single_data_line() (+11 more)

### Community 4 - "snapshot"
Cohesion: 0.26
Nodes (18): arm(), commands(), test_ack_routes_to_issuing_server_even_after_other_terminal_uploads(), test_definitive_rejection_or_native_precheck_failure_is_accepted(), test_full_server_identity_required_before_a_command_can_be_consumed(), test_mt4_success_timeout_and_unknown_results_preserve_uncertainty(), test_mt5_ambiguous_or_success_code_cannot_be_definitively_rejected(), test_only_matching_magic_actual_position_or_market_deal_reconciles() (+10 more)

### Community 5 - "JoeFX: repository review and build blueprint"
Cohesion: 0.05
Nodes (41): A concrete first research baseline, Build phases with observable completion gates, Cost and practicality, Findings that change the design, First implementation stack and structure, Implementation brief for Joe, JoeFX: repository review and build blueprint, The account and product requirements (+33 more)

### Community 6 - "create_app"
Cohesion: 0.05
Nodes (9): create_app(), bootstrap(), health(), stream(), client(), test_legacy_payload_migrates_without_wiping_news_loss_or_unknown(), hosted(), test_api_accepts_new_instruments_and_keeps_execution_closed() (+1 more)

### Community 7 - "core.py"
Cohesion: 0.15
Nodes (10): _ema(), _floor_volume(), _monte_carlo(), _series(), _simulate(), cash_per_price(), close(), mark() (+2 more)

### Community 8 - "app.py"
Cohesion: 0.13
Nodes (19): FiniteModel, AckRequest, AgentRequest, ArmRequest, AutomationRequest, BacktestRequest, CalendarEvent, CalendarImport (+11 more)

### Community 9 - "Candle"
Cohesion: 0.12
Nodes (37): Project skills — how to use them together, analyze_candles(), Candle, parse_csv(), _rescaled(), run_backtest(), sample_candles(), strategy_signal() (+29 more)

### Community 10 - "test_instruments.py"
Cohesion: 0.20
Nodes (15): Core module (`joefx/core.py`), canonical_symbol(), execution_symbol(), instrument(), instrument_options(), pnl_conversion(), reference_costs(), reference_spec() (+7 more)

### Community 11 - "scanner.py"
Cohesion: 0.16
Nodes (13): Account, evaluate_risk(), Quote, _signal(), spread_gate(), SymbolSpec, usd_per_price_unit(), _account() (+5 more)

### Community 12 - "test_gold.py"
Cohesion: 0.24
Nodes (12): gold_spec(), test_csv_actual_gold_spec_and_symbol_switch_disarm(), test_gold_backtest_cash_is_tick_based_and_costs_are_price_units(), test_gold_gap_stop_uses_adverse_open(), test_gold_native_route_rounding_costs_terminal_import_and_off_disarm(), test_gold_paper_cash_matches_actual_contract_units(), test_gold_risk_uses_price_spread_and_actual_tick_value(), test_gold_small_demo_cannot_round_up_and_recovery_requires_new_arm() (+4 more)

### Community 14 - "test_hosted.py"
Cohesion: 0.14
Nodes (5): test_a_link_from_another_site_opens_the_page_but_never_the_api(), test_hosted_refuses_terminal_execution_automation_and_streaming(), test_hosted_runs_no_background_automation(), test_local_mode_still_trusts_only_loopback(), test_vercel_entrypoint_builds_the_hosted_app()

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
Cohesion: 0.18
Nodes (11): Architecture, Capital (highest impact), Code quality and process, Code review — November 2026, Design critique (not changed — recommendations, ranked), Hardening pass — 20 November 2026, News and fundamentals, Strategy and evidence (+3 more)

### Community 19 - "test_api.py"
Cohesion: 0.15
Nodes (5): client(), test_calendar_surprise_blackout_and_invalid_time(), test_local_auth_origin_csrf_and_security_headers(), test_restart_stops_automation_and_retains_risk_and_ledger(), test_state_honest_sample_paper_step_reset_and_export()

### Community 20 - "JoeFX: six additional repositories, free news sources and social-source limits"
Cohesion: 0.22
Nodes (8): Additional source observations, Adopt now, defer, and cost discipline, Free primary news and economic-calendar sources, JoeFX: six additional repositories, free news sources and social-source limits, Main finding, Repository comparison, Strategy comparison and how to evaluate the claims, X and Instagram: what was actually accessible

### Community 21 - "Research and strategy selection"
Cohesion: 0.50
Nodes (3): Fundamentals and sentiment, Primary engineering references, Research and strategy selection

### Community 22 - "JoeFX"
Cohesion: 0.20
Nodes (10): Commit and hosting, JoeFX, Live updates, Optional Claude API supervisor, Optional free model tools, Optional local language model, Source layout, Start on Windows (+2 more)

### Community 23 - "How the Claude API helps JoeFX"
Cohesion: 0.25
Nodes (8): Cost (rough, list prices as of November 2026), Hard boundaries (keep these), Headline classification (verified sketch), How the Claude API helps JoeFX, Recommended architecture, Streaming, What Claude will not do for this project, Where it fits, mapped to today's weaknesses

### Community 24 - "JoeFX MT4 / MT5 integration"
Cohesion: 0.29
Nodes (6): Explicit demo execution, Failure and recovery behavior, Install and observe first, JoeFX MT4 / MT5 integration, UTC offset and history, Validation limits

### Community 25 - "LocalSecurity"
Cohesion: 0.29
Nodes (3): LocalSecurity, respond(), secure_send()

### Community 26 - "JoeFX implementation plan"
Cohesion: 0.33
Nodes (5): Completion boundaries, Delivery sequence, JoeFX implementation plan, Progress, Review findings tracked during implementation

### Community 27 - "Gold extension — 19 November 2026"
Cohesion: 0.33
Nodes (5): API/UI additions, Gold extension — 19 November 2026, Instrument-aware calculations, Primary source checked, Remaining native completion

### Community 28 - "REAL_MONEY_READINESS.md"
Cohesion: 0.19
Nodes (5): Local first, domain later, Gold and native adapter stage evidence, Broker demo acceptance and release evidence, Real-money readiness — status on 20 November 2026, What to do next, in order

### Community 29 - "Validation record"
Cohesion: 0.40
Nodes (5): Broker checks that cannot be replaced by software tests, Final handover checks, Research limits, Validation record, Verified software behavior

### Community 30 - "steps"
Cohesion: 0.24
Nodes (12): steps, JOEFX_BROWSER_ARTIFACTS, JOEFX_BROWSER_CHANNEL, steps, env, if, name, run (+4 more)

### Community 34 - "RiskPolicy"
Cohesion: 0.22
Nodes (11): Commands, Free model tools in the app, JoeFX — instructions for Claude Code, Non-negotiable boundaries, RiskPolicy, _candidate_key(), scan_datasets(), dataset() (+3 more)

### Community 35 - "test_robustness.py"
Cohesion: 0.24
Nodes (3): client(), csv_text(), test_valid_operation_sequences_keep_state_healthy()

### Community 36 - "tests"
Cohesion: 0.22
Nodes (9): tests, os, python, fail-fast, matrix, name, runs-on, strategy (+1 more)

### Community 42 - "ci.yml"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 43 - "test_review_fixes.py"
Cohesion: 0.05
Nodes (37): automation_tick(), lifespan(), automation_loop(), config(), _context_json(), _loopback(), _post(), summarize() (+29 more)

### Community 44 - "with"
Cohesion: 0.29
Nodes (7): with, cache, cache-dependency-path, name, node-version, path, python-version

### Community 45 - "pytest"
Cohesion: 0.19
Nodes (9): service(), test_size_at_50_dollars_says_no_trade_and_what_equity_would_fit(), test_size_endpoint_defaults_to_the_active_dataset_and_paper_equity(), test_size_endpoint_rejects_bad_input(), test_size_needs_a_dataset(), test_size_never_exceeds_the_budget_and_never_rounds_up(), test_size_stop_sits_on_the_losing_side(), test_size_uses_the_saved_policy_and_writes_nothing() (+1 more)

### Community 46 - "test_upgrade.py"
Cohesion: 0.26
Nodes (6): client(), ok(), test_every_major_path_works_on_upgraded_state(), test_upgrade_does_not_rewrite_on_read(), test_v1_state_loads_and_gains_new_defaults(), v1_dir()

### Community 47 - "Shared implementation contracts"
Cohesion: 0.33
Nodes (5): API (`joefx/app.py`), Native bridge protocol v1, News and agent, Shared implementation contracts, UI

### Community 48 - "forecast.py"
Cohesion: 0.08
Nodes (20): availability(), _Engine, evaluate(), forecast(), ForecastUnavailable, model_name(), _require_numeric(), sample_paths() (+12 more)

### Community 49 - "Browser validation — 19 November 2026"
Cohesion: 0.33
Nodes (6): Browser download limitation, Browser validation — 19 November 2026, Final review follow-up: broker observation panels, Reproduce, Results, Terminal redesign — 20 November 2026

### Community 50 - "on"
Cohesion: 0.40
Nodes (5): on, pull_request, push, workflow_dispatch, branches

### Community 51 - "browser"
Cohesion: 0.50
Nodes (4): name, runs-on, timeout-minutes, browser

### Community 52 - "forecast"
Cohesion: 0.50
Nodes (4): name, runs-on, timeout-minutes, forecast

### Community 53 - "windows-launchers"
Cohesion: 0.50
Nodes (4): windows-launchers, name, runs-on, timeout-minutes

### Community 55 - "test_native_protocol.py"
Cohesion: 0.21
Nodes (5): MarketImport, Snapshot, test_actual_adapter_download_contains_complete_original_sources(), test_atr_levels_snap_toward_entry_before_native_risk_check(), test_native_wire_roundtrip_preserves_identity_and_uncertainty()

### Community 56 - "Hosted research demo on Vercel"
Cohesion: 0.40
Nodes (5): Access, Hosted research demo on Vercel, What the hosted demo does, Which link, Why trading stays on your computer

### Community 68 - "Free tools: what was installed, integrated or rejected (19 November 2026)"
Cohesion: 0.40
Nodes (4): Free LLM summaries, Free tools: what was installed, integrated or rejected (19 November 2026), Set up on your Windows PC, What was verified here, and what was not

## Knowledge Gaps
- **11 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `service.py`, `test_backend_regressions.py`, `test_streaming.py`, `package_source.py`, `snapshot`, `test_robustness.py`, `RiskPolicy`, `app.py`, `Candle`, `test_instruments.py`, `test_review_fixes.py`, `test_gold.py`, `pytest`, `test_hosted.py`, `test_upgrade.py`, `forecast.py`, `test_api.py`, `test_native_protocol.py`?**
  _High betweenness centrality (0.111) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `create_app()` (e.g. with `Project skills — how to use them together` and `lifespan()`) actually correct?**
  _`create_app()` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.054671382257589156 - nodes in this community are weakly interconnected._
- **Why does `Service` connect `service.py` to `RiskPolicy`, `test_streaming.py`, `create_app`, `app.py`, `Candle`, `scanner.py`, `test_review_fixes.py`, `pytest`, `test_upgrade.py`, `claude_supervisor.py`, `forecast.py`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `Service` (e.g. with `Project skills — how to use them together` and `Account`) actually correct?**
  _`Service` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.js` be split into smaller, more focused modules?**
  _Cohesion score 0.09384404924760602 - nodes in this community are weakly interconnected._
- **Why does `Candle` connect `Candle` to `service.py`, `test_backend_regressions.py`, `core.py`, `app.py`, `test_instruments.py`, `scanner.py`, `test_gold.py`, `forecast.py`, `test_native_protocol.py`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._