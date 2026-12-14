# Graph Report - JoeFX  (2026-12-14)

## Corpus Check
- 89 files · ~66,914 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 19 file(s) not represented in the graph (top: (none) 5, .woff2 5, .cmd 2)

## Summary
- 1041 nodes · 2564 edges · 70 communities (58 shown, 12 thin omitted)
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 224 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `30f2fb83`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Service
- app.js
- test_mcp_server.py
- json
- snapshot
- JoeFX: repository review and build blueprint
- create_app
- evaluate_risk
- app.py
- run_backtest
- scanner.py
- test_scanner.py
- test_gold.py
- json
- test_hosted.py
- package.json
- app.py
- browser_smoke.cjs
- Code review — November 2026
- test_api.py
- JoeFX: six additional repositories, free news sources and social-source limits
- Research and strategy selection
- JoeFX
- How the Claude API helps JoeFX
- JoeFX MT4 / MT5 integration
- LocalSecurity
- JoeFX implementation plan
- Gold extension — 19 November 2026
- README.md
- mcp_server.py
- steps
- __main__.py
- JoeFX instrument terminal
- ARCHITECTURE.md
- core.py
- test_robustness.py
- tests
- THIRD_PARTY_NOTICES.md
- ci.yml
- local_llm.py
- with
- test_review_fixes.py
- test_research_context.py
- news.py
- sample_candles
- README.md
- on
- browser
- forecast
- windows-launchers
- browser_multitab.cjs
- tests
- test_core.py
- JoeFX implementation and validation report
- Shared implementation contracts
- JoeFX skills, MCP and connector setup
- Hosted research demo on Vercel
- Real-money readiness — status on 20 November 2026
- mcp
- Review of December skill and MCP additions
- AGENTS.md
- automation_tick
- JoeFX — instructions for Claude Code
- package_source.py
- Free tools: what was installed, integrated or rejected (19 November 2026)
- MarketImport

## God Nodes (most connected - your core abstractions)
1. `create_app()` - 97 edges
2. `Service` - 65 edges
3. `iso()` - 49 edges
4. `Candle` - 40 edges
5. `$` - 40 edges
6. `run_backtest()` - 37 edges
7. `sample_candles()` - 35 edges
8. `snapshot()` - 30 edges
9. `RiskPolicy` - 28 edges
10. `text()` - 28 edges

## Surprising Connections (you probably didn't know these)
- `Non-negotiable boundaries` --references--> `RiskPolicy`  [INFERRED]
  CLAUDE.md → joefx/core.py
- `Hard boundaries (keep these)` --references--> `RiskPolicy`  [INFERRED]
  docs/CLAUDE_API.md → joefx/core.py
- `API (`joefx/app.py`)` --references--> `instrument_options()`  [INFERRED]
  docs/CONTRACTS.md → joefx/core.py
- `Project skills — how to use them together` --references--> `create_app()`  [INFERRED]
  CLAUDE.md → joefx/app.py
- `Project skills — how to use them together` --references--> `Candle`  [INFERRED]
  CLAUDE.md → joefx/core.py

## Import Cycles
- None detected.

## Communities (70 total, 12 thin omitted)

### Community 0 - "Service"
Cohesion: 0.06
Nodes (51): Core module (`joefx/core.py`), canonical_symbol(), instrument(), instrument_options(), iso(), reference_costs(), reference_spec(), utc_time() (+43 more)

### Community 1 - "app.js"
Cohesion: 0.11
Nodes (73): api(), bootstrap(), connect(), dispatchStream(), dockTabs, observer, onQuote(), onReplay() (+65 more)

### Community 2 - "test_mcp_server.py"
Cohesion: 0.13
Nodes (5): test_http_errors_do_not_expose_response_bodies(), test_http_transport_only_gets_fixed_loopback_paths(), client(), handle(), test_protocol_lists_only_read_tools_and_rejects_arming()

### Community 3 - "json"
Cohesion: 0.14
Nodes (17): EventHub, format_sse(), _offer(), stream_events(), parse(), test_format_sse_is_single_data_line(), test_hub_delivers_events_published_from_other_threads(), scenario() (+9 more)

### Community 4 - "snapshot"
Cohesion: 0.07
Nodes (35): local(), test_agent_headline_analysis_and_explicit_news_refresh_tools(), test_bad_timestamp_and_csv_cells_are_not_reflected_in_api_errors(), test_closed_candle_freshness_blocks_demo_with_fresh_quote(), test_explicit_stop_reset_preserves_broker_lock_and_does_not_rearm(), test_headline_payload_cannot_invoke_agent_control_tools(), test_mt5_placed_or_timeout_cannot_be_reported_as_confirmed_fill(), test_paper_causal_fill_conservative_path_and_costs() (+27 more)

### Community 5 - "JoeFX: repository review and build blueprint"
Cohesion: 0.05
Nodes (41): A concrete first research baseline, Build phases with observable completion gates, Cost and practicality, Findings that change the design, First implementation stack and structure, Implementation brief for Joe, JoeFX: repository review and build blueprint, The account and product requirements (+33 more)

### Community 6 - "create_app"
Cohesion: 0.05
Nodes (7): create_app(), bootstrap(), health(), stream(), client(), test_legacy_payload_migrates_without_wiping_news_loss_or_unknown(), hosted()

### Community 7 - "evaluate_risk"
Cohesion: 0.17
Nodes (11): Account, evaluate_risk(), _floor_volume(), Quote, _simulate(), cash_per_price(), close(), mark() (+3 more)

### Community 8 - "app.py"
Cohesion: 0.14
Nodes (18): FiniteModel, AckRequest, AgentRequest, ArmRequest, AutomationRequest, BacktestRequest, CalendarEvent, CalendarImport (+10 more)

### Community 9 - "run_backtest"
Cohesion: 0.13
Nodes (21): _monte_carlo(), run_backtest(), sample_candles(), test_backtest_has_explicit_costs_validation_and_json_safe_output(), test_backtest_small_account_skips_infeasible_lots(), test_backtest_validates_inputs(), test_gap_through_stop_uses_worse_open_and_no_impossible_stop_fill(), fixed_setup() (+13 more)

### Community 10 - "scanner.py"
Cohesion: 0.23
Nodes (10): execution_symbol(), pnl_conversion(), SymbolSpec, usd_per_price_unit(), _account(), _backtest_summary(), scan_instrument(), _sized() (+2 more)

### Community 11 - "test_scanner.py"
Cohesion: 0.39
Nodes (6): _candidate_key(), scan_datasets(), dataset(), test_scan_api(), test_scan_reports_data_quality_setups_and_affordability(), test_small_account_scan_says_nothing_is_affordable()

### Community 12 - "test_gold.py"
Cohesion: 0.22
Nodes (13): gold_spec(), test_csv_actual_gold_spec_and_symbol_switch_disarm(), test_gold_backtest_cash_is_tick_based_and_costs_are_price_units(), fixed(), test_gold_gap_stop_uses_adverse_open(), test_gold_native_route_rounding_costs_terminal_import_and_off_disarm(), test_gold_paper_cash_matches_actual_contract_units(), test_gold_risk_uses_price_spread_and_actual_tick_value() (+5 more)

### Community 13 - "json"
Cohesion: 0.17
Nodes (3): ask_claude(), load_example(), test_tool_runner_executes_joefx_tools_locally()

### Community 14 - "test_hosted.py"
Cohesion: 0.15
Nodes (5): test_a_link_from_another_site_opens_the_page_but_never_the_api(), test_hosted_refuses_terminal_execution_automation_and_streaming(), test_hosted_runs_no_background_automation(), test_local_mode_still_trusts_only_loopback(), test_vercel_entrypoint_builds_the_hosted_app()

### Community 15 - "package.json"
Cohesion: 0.20
Nodes (11): description, devDependencies, axe-core@4.11.0, playwright@1.62.1, name, private, scripts, test:browser (+3 more)

### Community 16 - "app.py"
Cohesion: 0.14
Nodes (4): Snapshot, test_actual_adapter_download_contains_complete_original_sources(), test_atr_levels_snap_toward_entry_before_native_risk_check(), test_native_wire_roundtrip_preserves_identity_and_uncertainty()

### Community 17 - "browser_smoke.cjs"
Cohesion: 0.08
Nodes (21): assert, {chromium}, appRoot, assert, {chromium}, downloadEvidence, fs, path (+13 more)

### Community 18 - "Code review — November 2026"
Cohesion: 0.18
Nodes (11): Architecture, Capital (highest impact), Code quality and process, Code review — November 2026, Design critique (not changed — recommendations, ranked), Hardening pass — 20 November 2026, News and fundamentals, Strategy and evidence (+3 more)

### Community 19 - "test_api.py"
Cohesion: 0.18
Nodes (5): client(), test_calendar_surprise_blackout_and_invalid_time(), test_local_auth_origin_csrf_and_security_headers(), test_restart_stops_automation_and_retains_risk_and_ledger(), test_state_honest_sample_paper_step_reset_and_export()

### Community 20 - "JoeFX: six additional repositories, free news sources and social-source limits"
Cohesion: 0.22
Nodes (8): Additional source observations, Adopt now, defer, and cost discipline, Free primary news and economic-calendar sources, JoeFX: six additional repositories, free news sources and social-source limits, Main finding, Repository comparison, Strategy comparison and how to evaluate the claims, X and Instagram: what was actually accessible

### Community 21 - "Research and strategy selection"
Cohesion: 0.50
Nodes (3): Fundamentals and sentiment, Primary engineering references, Research and strategy selection

### Community 22 - "JoeFX"
Cohesion: 0.18
Nodes (11): Commit and hosting, December research-desk update, JoeFX, Live updates, Optional Claude API supervisor, Optional free model tools, Optional local language model, Source layout (+3 more)

### Community 23 - "How the Claude API helps JoeFX"
Cohesion: 0.15
Nodes (12): Cost (rough, list prices as of November 2026), Hard boundaries (keep these), Headline classification (verified sketch), How the Claude API helps JoeFX, Recommended architecture, Streaming, What Claude will not do for this project, Where it fits, mapped to today's weaknesses (+4 more)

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

### Community 29 - "mcp_server.py"
Cohesion: 0.29
Nodes (5): Run the optional read-only MCP adapter, joefx_market_context(), joefx_news_context(), joefx_readiness(), read_state()

### Community 30 - "steps"
Cohesion: 0.29
Nodes (8): steps, JOEFX_BROWSER_ARTIFACTS, JOEFX_BROWSER_CHANNEL, env, if, name, shell, steps

### Community 32 - "JoeFX instrument terminal"
Cohesion: 0.25
Nodes (7): Content states, Direction and identity, Interaction, JoeFX instrument terminal, Observations behind the choices, Product contract, Validation

### Community 34 - "core.py"
Cohesion: 0.14
Nodes (15): analyze_candles(), Candle, _ema(), parse_csv(), _rescaled(), _series(), _signal(), strategy_signal() (+7 more)

### Community 35 - "test_robustness.py"
Cohesion: 0.24
Nodes (3): client(), csv_text(), test_valid_operation_sequences_keep_state_healthy()

### Community 36 - "tests"
Cohesion: 0.40
Nodes (5): os, python, fail-fast, matrix, strategy

### Community 42 - "ci.yml"
Cohesion: 0.25
Nodes (7): concurrency, cancel-in-progress, group, jobs, name, permissions, contents

### Community 43 - "local_llm.py"
Cohesion: 0.14
Nodes (14): config(), _context_json(), _loopback(), _post(), summarize(), clean_env(), test_context_is_shrunk_not_cut_mid_json(), test_endpoint_failure_is_contained() (+6 more)

### Community 44 - "with"
Cohesion: 0.29
Nodes (7): with, cache, cache-dependency-path, name, node-version, path, python-version

### Community 45 - "test_review_fixes.py"
Cohesion: 0.16
Nodes (10): agent_intent(), paper_start_cursor(), service(), test_explicit_pause_commands_still_pause(), test_paper_start_cursor_keeps_default_for_normal_datasets(), test_questions_about_stops_do_not_pause_or_disarm(), test_rss_redirect_is_reported_as_redirect(), test_substrings_inside_other_words_do_not_trigger_tools() (+2 more)

### Community 46 - "test_research_context.py"
Cohesion: 0.28
Nodes (9): joefx_research_results(), market_context(), news_context(), readiness_context(), result_context(), select(), test_absent_results_are_empty_not_fabricated(), test_cached_news_is_bounded_and_never_interpreted() (+1 more)

### Community 47 - "news.py"
Cohesion: 0.19
Nodes (9): analyze_headline(), fetch_provider(), iso_codes(), parse_feed(), _text(), test_feed_parser_dates_dedup_and_rejects_entities(), test_headline_provenance_heuristic_and_injection_no_authority(), test_no_redirect_or_arbitrary_fetch_provider() (+1 more)

### Community 48 - "sample_candles"
Cohesion: 0.08
Nodes (20): availability(), _Engine, evaluate(), forecast(), ForecastUnavailable, model_name(), _require_numeric(), sample_paths() (+12 more)

### Community 49 - "README.md"
Cohesion: 0.13
Nodes (12): Browser download limitation, Browser validation — 19 November 2026, December 13 verification, Final review follow-up: broker observation panels, Reproduce, Results, Gold and native adapter stage evidence, Broker checks that cannot be replaced by software tests (+4 more)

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

### Community 55 - "tests"
Cohesion: 0.28
Nodes (9): steps, tests, steps, run, uses, name, runs-on, steps (+1 more)

### Community 56 - "test_core.py"
Cohesion: 0.27
Nodes (13): RiskPolicy, cash_per_price(), mark(), account(), risk(), spec(), test_breached_existing_stop_never_releases_risk_budget(), test_existing_risk_reduces_new_trade_budget() (+5 more)

### Community 57 - "JoeFX implementation and validation report"
Cohesion: 0.25
Nodes (8): Connections delivered and remaining, GitHub Actions: identified external blocker, JoeFX implementation and validation report, Outcome and scope, Reproduce and review, Skills and tool choices, Validation performed, What changed and why

### Community 58 - "Shared implementation contracts"
Cohesion: 0.33
Nodes (5): API (`joefx/app.py`), Native bridge protocol v1, News and agent, Shared implementation contracts, UI

### Community 59 - "JoeFX skills, MCP and connector setup"
Cohesion: 0.40
Nodes (4): Connections and tools, JoeFX skills, MCP and connector setup, Selected skills and why, Validate a change

### Community 60 - "Hosted research demo on Vercel"
Cohesion: 0.40
Nodes (5): Access, Hosted research demo on Vercel, What the hosted demo does, Which link, Why trading stays on your computer

### Community 61 - "Real-money readiness — status on 20 November 2026"
Cohesion: 0.50
Nodes (4): Historical November assessment, Real-money readiness — status on 20 November 2026, Update: 13 December 2026, What to do next, in order

### Community 62 - "mcp"
Cohesion: 0.50
Nodes (4): mcp, name, runs-on, timeout-minutes

### Community 65 - "automation_tick"
Cohesion: 0.29
Nodes (4): automation_tick(), lifespan(), automation_loop(), test_automation_tick_survives_a_failing_shutdown()

### Community 66 - "JoeFX — instructions for Claude Code"
Cohesion: 0.33
Nodes (5): Commands, Free model tools in the app, JoeFX — instructions for Claude Code, Non-negotiable boundaries, Project skills — how to use them together

### Community 67 - "package_source.py"
Cohesion: 0.20
Nodes (3): test_source_archive_excludes_optional_tooling_environment(), package(), source_files()

### Community 68 - "Free tools: what was installed, integrated or rejected (19 November 2026)"
Cohesion: 0.40
Nodes (4): Free LLM summaries, Free tools: what was installed, integrated or rejected (19 November 2026), Set up on your Windows PC, What was verified here, and what was not

## Knowledge Gaps
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `create_app()` connect `create_app` to `Service`, `automation_tick`, `JoeFX — instructions for Claude Code`, `json`, `package_source.py`, `MarketImport`, `snapshot`, `test_robustness.py`, `app.py`, `run_backtest`, `test_scanner.py`, `test_gold.py`, `test_review_fixes.py`, `test_hosted.py`, `app.py`, `sample_candles`, `test_api.py`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `create_app()` (e.g. with `Project skills — how to use them together` and `lifespan()`) actually correct?**
  _`create_app()` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `Service` be split into smaller, more focused modules?**
  _Cohesion score 0.05717653993516063 - nodes in this community are weakly interconnected._
- **Why does `Service` connect `Service` to `JoeFX — instructions for Claude Code`, `core.py`, `json`, `test_mcp_server.py`, `create_app`, `evaluate_risk`, `app.py`, `snapshot`, `scanner.py`, `test_scanner.py`, `json`, `test_research_context.py`, `test_review_fixes.py`, `app.py`, `sample_candles`, `test_core.py`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `Service` (e.g. with `Project skills — how to use them together` and `Account`) actually correct?**
  _`Service` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.11012658227848102 - nodes in this community are weakly interconnected._
- **Why does `Candle` connect `core.py` to `Service`, `JoeFX — instructions for Claude Code`, `snapshot`, `evaluate_risk`, `app.py`, `run_backtest`, `scanner.py`, `test_gold.py`, `sample_candles`, `app.py`, `test_core.py`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._