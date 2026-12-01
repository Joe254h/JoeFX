# Graph Report - joefx  (2026-12-01)

## Corpus Check
- 71 files · ~63,941 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 16 file(s) not represented in the graph (top: (none) 4, .woff2 3, .cmd 2)

## Summary
- 982 nodes · 2498 edges · 65 communities (51 shown, 14 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 230 edges (avg confidence: 0.87)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `aebbe828`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- service.py
- views.js
- test_local_llm.py
- test_streaming.py
- snapshot
- JoeFX: repository review and build blueprint
- create_app
- core.py
- app.py
- Candle
- test_instruments.py
- RiskPolicy
- test_gold.py
- test_review_fixes.py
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
- JoeFX — instructions for Claude Code
- test_core.py
- tests
- THIRD_PARTY_NOTICES.md
- ci.yml
- news.py
- with
- pytest
- automation_tick
- Shared implementation contracts
- forecast.py
- Browser validation — 19 November 2026
- on
- browser
- forecast
- windows-launchers
- browser_multitab.cjs
- test_upgrade.py
- Hosted research demo on Vercel
- test_native_protocol.py
- json
- Free tools: what was installed, integrated or rejected (19 November 2026)

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 102 edges
2. `Service` - 63 edges
3. `iso()` - 49 edges
4. `$` - 43 edges
5. `Candle` - 39 edges
6. `run_backtest()` - 37 edges
7. `sample_candles()` - 35 edges
8. `RiskPolicy` - 30 edges
9. `snapshot()` - 30 edges
10. `FiniteModel` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Hardening pass — 20 November 2026` --references--> `evaluate_risk()`  [INFERRED]
  docs/CODE_REVIEW.md → joefx/core.py
- `Non-negotiable boundaries` --references--> `RiskPolicy`  [INFERRED]
  CLAUDE.md → joefx/core.py
- `Hard boundaries (keep these)` --references--> `RiskPolicy`  [INFERRED]
  docs/CLAUDE_API.md → joefx/core.py
- `API (`joefx/app.py`)` --references--> `instrument_options()`  [INFERRED]
  docs/CONTRACTS.md → joefx/core.py
- `Project skills — how to use them together` --references--> `Service`  [INFERRED]
  CLAUDE.md → joefx/service.py

## Import Cycles
- None detected.

## Communities (65 total, 14 thin omitted)

### Community 0 - "service.py"
Cohesion: 0.06
Nodes (48): iso(), utc_time(), refresh_feeds(), fetch(), audit(), baseline_update(), bridge_gates(), bridge_recent() (+40 more)

### Community 1 - "views.js"
Cohesion: 0.09
Nodes (85): api(), bootstrap(), commands(), confirmDialog(), connect(), dispatchStream(), indicators, observer (+77 more)

### Community 2 - "test_local_llm.py"
Cohesion: 0.14
Nodes (14): config(), _context_json(), _loopback(), _post(), summarize(), clean_env(), test_context_is_shrunk_not_cut_mid_json(), test_endpoint_failure_is_contained() (+6 more)

### Community 3 - "test_streaming.py"
Cohesion: 0.14
Nodes (17): EventHub, format_sse(), _offer(), stream_events(), parse(), test_format_sse_is_single_data_line(), test_hub_delivers_events_published_from_other_threads(), scenario() (+9 more)

### Community 4 - "snapshot"
Cohesion: 0.10
Nodes (27): local(), test_agent_headline_analysis_and_explicit_news_refresh_tools(), test_bad_timestamp_and_csv_cells_are_not_reflected_in_api_errors(), test_closed_candle_freshness_blocks_demo_with_fresh_quote(), test_explicit_stop_reset_preserves_broker_lock_and_does_not_rearm(), test_headline_payload_cannot_invoke_agent_control_tools(), test_mt5_placed_or_timeout_cannot_be_reported_as_confirmed_fill(), test_paper_causal_fill_conservative_path_and_costs() (+19 more)

### Community 5 - "JoeFX: repository review and build blueprint"
Cohesion: 0.05
Nodes (41): A concrete first research baseline, Build phases with observable completion gates, Cost and practicality, Findings that change the design, First implementation stack and structure, Implementation brief for Joe, JoeFX: repository review and build blueprint, The account and product requirements (+33 more)

### Community 6 - "create_app"
Cohesion: 0.05
Nodes (9): create_app(), bootstrap(), health(), stream(), client(), test_legacy_payload_migrates_without_wiping_news_loss_or_unknown(), hosted(), test_api_accepts_new_instruments_and_keeps_execution_closed() (+1 more)

### Community 7 - "core.py"
Cohesion: 0.11
Nodes (13): _ema(), evaluate_risk(), _floor_volume(), _monte_carlo(), _simulate(), cash_per_price(), close(), mark() (+5 more)

### Community 8 - "app.py"
Cohesion: 0.13
Nodes (19): FiniteModel, AckRequest, AgentRequest, ArmRequest, AutomationRequest, BacktestRequest, CalendarEvent, CalendarImport (+11 more)

### Community 9 - "Candle"
Cohesion: 0.18
Nodes (20): Candle, _rescaled(), run_backtest(), sample_candles(), _validated(), _backtest_summary(), test_backtest_has_explicit_costs_validation_and_json_safe_output(), test_backtest_small_account_skips_infeasible_lots() (+12 more)

### Community 10 - "test_instruments.py"
Cohesion: 0.17
Nodes (17): Core module (`joefx/core.py`), canonical_symbol(), instrument(), instrument_options(), pnl_conversion(), reference_costs(), reference_spec(), usd_per_price_unit() (+9 more)

### Community 11 - "RiskPolicy"
Cohesion: 0.16
Nodes (19): analyze_candles(), execution_symbol(), Quote, RiskPolicy, _series(), _signal(), strategy_signal(), _account() (+11 more)

### Community 12 - "test_gold.py"
Cohesion: 0.24
Nodes (12): gold_spec(), test_csv_actual_gold_spec_and_symbol_switch_disarm(), test_gold_backtest_cash_is_tick_based_and_costs_are_price_units(), test_gold_gap_stop_uses_adverse_open(), test_gold_native_route_rounding_costs_terminal_import_and_off_disarm(), test_gold_paper_cash_matches_actual_contract_units(), test_gold_risk_uses_price_spread_and_actual_tick_value(), test_gold_small_demo_cannot_round_up_and_recovery_requires_new_arm() (+4 more)

### Community 13 - "test_review_fixes.py"
Cohesion: 0.16
Nodes (10): agent_intent(), paper_start_cursor(), service(), test_explicit_pause_commands_still_pause(), test_iso_codes_and_pairs_are_recognised(), test_paper_start_cursor_keeps_default_for_normal_datasets(), test_questions_about_stops_do_not_pause_or_disarm(), test_substrings_inside_other_words_do_not_trigger_tools() (+2 more)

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
Cohesion: 0.20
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

### Community 34 - "JoeFX — instructions for Claude Code"
Cohesion: 0.33
Nodes (5): Commands, Free model tools in the app, JoeFX — instructions for Claude Code, Non-negotiable boundaries, Project skills — how to use them together

### Community 35 - "test_core.py"
Cohesion: 0.22
Nodes (15): Account, parse_csv(), SymbolSpec, account(), risk(), spec(), test_breached_existing_stop_never_releases_risk_budget(), test_csv_requires_unique_ordered_bars_and_valid_ranges() (+7 more)

### Community 36 - "tests"
Cohesion: 0.22
Nodes (9): tests, os, python, fail-fast, matrix, name, runs-on, strategy (+1 more)

### Community 42 - "ci.yml"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 43 - "news.py"
Cohesion: 0.20
Nodes (9): analyze_headline(), fetch_provider(), iso_codes(), parse_feed(), _text(), test_feed_parser_dates_dedup_and_rejects_entities(), test_headline_provenance_heuristic_and_injection_no_authority(), test_no_redirect_or_arbitrary_fetch_provider() (+1 more)

### Community 44 - "with"
Cohesion: 0.29
Nodes (7): with, cache, cache-dependency-path, name, node-version, path, python-version

### Community 45 - "pytest"
Cohesion: 0.10
Nodes (14): client(), csv_text(), test_valid_operation_sequences_keep_state_healthy(), service(), test_scanner_affordability_uses_the_binding_limit(), test_size_at_50_dollars_says_no_trade_and_what_equity_would_fit(), test_size_endpoint_defaults_to_the_active_dataset_and_paper_equity(), test_size_endpoint_rejects_bad_input() (+6 more)

### Community 46 - "automation_tick"
Cohesion: 0.29
Nodes (4): automation_tick(), lifespan(), automation_loop(), test_automation_tick_survives_a_failing_shutdown()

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

### Community 55 - "test_upgrade.py"
Cohesion: 0.20
Nodes (6): client(), ok(), test_every_major_path_works_on_upgraded_state(), test_upgrade_does_not_rewrite_on_read(), test_v1_state_loads_and_gains_new_defaults(), v1_dir()

### Community 56 - "Hosted research demo on Vercel"
Cohesion: 0.40
Nodes (5): Access, Hosted research demo on Vercel, What the hosted demo does, Which link, Why trading stays on your computer

### Community 62 - "test_native_protocol.py"
Cohesion: 0.21
Nodes (5): MarketImport, Snapshot, test_actual_adapter_download_contains_complete_original_sources(), test_atr_levels_snap_toward_entry_before_native_risk_check(), test_native_wire_roundtrip_preserves_identity_and_uncertainty()

### Community 63 - "json"
Cohesion: 0.27
Nodes (4): load_example(), test_tool_runner_executes_joefx_tools_locally(), package(), source_files()

### Community 68 - "Free tools: what was installed, integrated or rejected (19 November 2026)"
Cohesion: 0.40
Nodes (4): Free LLM summaries, Free tools: what was installed, integrated or rejected (19 November 2026), Set up on your Windows PC, What was verified here, and what was not

## Knowledge Gaps
- **14 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `service.py`, `JoeFX — instructions for Claude Code`, `test_streaming.py`, `snapshot`, `app.py`, `test_instruments.py`, `RiskPolicy`, `test_gold.py`, `test_review_fixes.py`, `automation_tick`, `test_hosted.py`, `forecast.py`, `pytest`, `test_api.py`, `test_upgrade.py`, `package_source.py`, `test_native_protocol.py`?**
  _High betweenness centrality (0.108) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `create_app()` (e.g. with `Project skills — how to use them together` and `lifespan()`) actually correct?**
  _`create_app()` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05601965601965602 - nodes in this community are weakly interconnected._
- **Why does `Service` connect `service.py` to `JoeFX — instructions for Claude Code`, `test_core.py`, `test_streaming.py`, `create_app`, `app.py`, `Candle`, `RiskPolicy`, `pytest`, `test_review_fixes.py`, `claude_supervisor.py`, `forecast.py`, `test_upgrade.py`, `json`?**
  _High betweenness centrality (0.093) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `Service` (e.g. with `Project skills — how to use them together` and `Account`) actually correct?**
  _`Service` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Should `views.js` be split into smaller, more focused modules?**
  _Cohesion score 0.09013732833957554 - nodes in this community are weakly interconnected._
- **Why does `Candle` connect `Candle` to `service.py`, `JoeFX — instructions for Claude Code`, `test_core.py`, `snapshot`, `core.py`, `app.py`, `test_instruments.py`, `RiskPolicy`, `test_gold.py`, `forecast.py`, `model_validator`, `test_native_protocol.py`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._