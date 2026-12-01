# Code review — November 2026

Scope: the whole repository at `7744837` (Python backend, web UI, MQL4/MQL5 bridge, tests, docs).
Method: read every source file, ran the 114-test suite, then reproduced each suspected defect
with a script or test **before** changing code. Every fix below has a regression test in
`tests/test_review_fixes.py` and its own commit.

## Verdict

The safety engineering is unusually careful: fail-closed risk checks, durable intents,
CSRF/origin/host checks, a CSP, refusal of real-account orders in both server and EA, and
honest labelling everywhere. The weaknesses are elsewhere:

1. **It cannot do what it is for at the default capital.** At $50 with 0.5% risk the budget is
   $0.25 per trade. All three strategies took **0 trades** on EURUSD and XAUUSD (100% of setups
   skipped). The scanner shows the cheapest minimum-lot 2×ATR stop across all 30 instruments is
   NZDUSD at about **$0.71**; gold needs roughly $5,000 before one trade fits. That is a fact about
   lot sizes, not something more software can fix (see "Capital" below).
2. **No evidence of an edge.** Three textbook baselines with fixed parameters on synthetic data.
3. **The code is hard to audit.** `service.py` and `app.py` are written as dense one-liners with
   semicolons; the CSS was a single 24 KB line. For software that sizes money, readability is a
   safety property.

## Verified defects (fixed)

| # | Defect | Evidence before the fix | Fix |
|---|--------|------------------------|-----|
| 1 | Agent intents used substring matching | Asking "What is the latest stop loss distance?" **paused automation, disarmed the demo route and ran three backtests** ("stop" in "stop loss", "test" in "latest") | `4b7d457` whole-word intent patterns; stop/pause followed by loss/level/order/distance is a question |
| 2 | Headlines containing the pronoun "us" were tagged USD | `"Tell us about Japan"` → `['USD','JPY']` | `84fe537` case-sensitive `US`/`U.S.` |
| 3 | ISO codes and pairs were never recognised | `"EURUSD slips"`, `"GBP/JPY volatility"` → no currencies | `84fe537` code and pair detection |
| 4 | RSS redirect guard was unreachable | httpx `raise_for_status()` raises on 3xx before the `is_redirect` check | `84fe537` check order swapped |
| 5 | Minimum-size datasets could never be replayed | Import accepts 100 bars; replay always started at bar 100 → "Replay is complete" before step 1 (the existing terminal-import test imports exactly 100 bars) | `bfd25dd` start falls back toward the 51-bar warm-up |
| 6 | Every read rewrote the database | 3 read-only `GET /api/state` calls issued 4 full-state `INSERT`s (~100 KB each; MBs with a large CSV) under `BEGIN IMMEDIATE`, every 4 s per open tab | `58408bc` skip unchanged payloads |
| 7 | Startup SQLite connection never closed | `with sqlite3.connect()` commits but does not close | `58408bc` |
| 8 | Paper automation loop could die silently | An exception inside the loop's `except` (e.g. a locked DB while switching automation off) ended the task until restart, with no log | `cd64d6c` logged, loop survives |
| 9 | In-sample bar count included warm-up | in-sample + out-of-sample bars exceeded simulated bars by 51 | `bc055d8` `bars` excludes warm-up; `warmup_bars` reported |
| 10 | Constant tick value is wrong for USD-base pairs | Latent until more pairs existed: USDJPY P/L in USD is `diff × contract / price` | `612124d` price-dependent conversion |
| 11 | An open stream held shutdown ~30 s | Found while testing the new SSE stream: measured 29.2 s | `11d7635` graceful timeout → 2.3 s |

## Design critique (not changed — recommendations, ranked)

### Capital (highest impact)
- With standard 0.01-lot minimums, a $50 account cannot respect a 0.5% stop budget on any
  major pair or metal with ATR-based stops. Honest options: a **cent account** (0.01 lot = 10
  units), more capital, or accepting that this is a research/paper tool for now. Do **not**
  shrink stops or raise risk to force trades; the code correctly refuses to round lots up.

### Strategy and evidence
- Three fixed baselines (EMA trend, Donchian breakout, Bollinger/RSI reversion), H1 only, no
  parameter search, no regime model, no multi-timeframe confirmation. Fine as baselines; nothing
  here is an edge. Synthetic data is the default dataset.
- EMAs are seeded from the first close rather than an SMA, so values differ from MetaTrader's
  built-ins at the start of a series. Research and terminal numbers will not match exactly.
- Paper replay recomputes every indicator over the whole prefix each bar (O(n²)); a 20,000-bar
  replay is slow. Compute the series once and index into it.

### Architecture
- **All state lives in one JSON row.** Every mutation rewrites candles (up to 20,000), the paper
  equity curve (up to 20,000 points), the backtest and the audit log. Bridge snapshots (5 s),
  automation (2 s) and the UI all serialise on one exclusive lock. Split into tables (market
  bars, paper ledger, audit, intents); the new `datasets` table is a first step.
- `/api/state` is ~260 KB and includes every candle and the full backtest. It is now fetched only
  when the stream says something changed, but the payload should still be slimmed to the chart
  window.
- Risk constants are duplicated between Python and MQL (0.5%, 2%, 8%, $7 commission, slippage
  reserves). The native backstop ignores the operator's policy, so raising risk in the UI above
  native limits silently produces rejections. Prefer: server sends the policy, EA enforces
  `min(native cap, server policy)`.
- One terminal/account/instrument route at a time; MT4 source has never been compiled.
- Equity baselines start at first observation and ignore deposits/withdrawals (documented).

### Code quality and process
- Dense one-line style in `service.py`/`app.py`, no formatter/linter config, no type checking,
  no `pyproject.toml`, **no CI workflow** — tests only run when someone remembers.
- The Ollama prompt is cut with `json.dumps(context)[:12000]`, truncating JSON mid-token.
- Windows-only launchers and instructions (`python -m joefx` works anywhere).
- 15 docs, many narrating the build process (`INITIAL_BLUEPRINT`, `BUILD_PLAN`,
  `REPOSITORY_EVIDENCE`) with repeated disclaimers; operational facts are hard to find.

### News and fundamentals
- Lexicon sentiment is naive: "Unemployment falls" scores doubly negative though it is good
  news; "inflation" is always negative; tone is not mapped to a currency direction. Four general
  RSS feeds, nothing FX-specific; the economic calendar is hand-typed JSON. See
  [CLAUDE_API.md](CLAUDE_API.md) for how a model fixes these without gaining order authority.

## What was added in this review

- **30 instruments**: all 28 pairs of EUR GBP AUD NZD USD CAD CHF JPY plus XAUUSD and XAGUSD,
  with correct pip sizes (JPY 0.01), explicit P/L conversion (linear / USD-base / static cross)
  and a silver spread cap. EURUSD/XAUUSD results are byte-identical to before. Demo execution
  stays limited to EURUSD and XAUUSD because the MQL bridge was compiled and reviewed only for
  those; changing native code requires MetaEditor and broker demo tests (not available here).
- **Scanner** (`/api/scan`, Scanner view, agent "scan all pairs"): every library dataset with
  provenance, setups, risk-feasible sizing and min-lot risk versus budget.
- **Live streaming** (`/api/stream`, Server-Sent Events) replacing 4-second full-state polling.
- **UI redesign**: light market-data sheet, IBM Plex type, ruled tables instead of cards, one
  dark live tape. Browser smoke test 16/16, 0 axe WCAG 2 A/AA violations on all seven views.
- **Claude API example** (`examples/claude_supervisor.py`) and design notes.

Test suite: 114 → 199 tests (one optional test skips unless the `anthropic` SDK is installed).

## Hardening pass — 20 November 2026

Everything below was reproduced before fixing, fixed in its own commit, and pinned by a
test that fails on the old code.

| # | Defect | Evidence before the fix | Fix |
|---|--------|------------------------|-----|
| 12 | `requirements-forecast.txt` could not install on Python 3.11 | numpy 2.5.x requires Python ≥ 3.12 | `90822ab` numpy pinned per interpreter (2.4.6 on 3.11) |
| 13 | `database is locked` under load | 45 s soak at 20,000 bars: 7 failures, including a terminal snapshot; heavy maths ran inside the exclusive write lock | `112bc53` read path without the lock, cached analysis, compute-then-verify writes |
| 14 | A failing stream notification reported a committed write as failed | Database held the new value while the caller got `RuntimeError` | `146b646` notify after commit, log on failure |
| 15 | Skill check crashed without optional packages | `POST /api/forecast/evaluate` → 500 `ModuleNotFoundError` | `11214a7` clean 409 |
| 16 | A second tab broke the first tab's actions, including Emergency stop | Chromium: "Valid CSRF token required" after opening a second tab (since the first release) | `3c348f4` tabs share one session |
| 17 | Six tabs locked every tab out of the server | Chromium: 7th tab never loaded; a fetch from tab 1 timed out | `cf93a50` one shared live stream per browser |
| 18 | Idle automation ticks computed indicators (regression from #13) | 826 ms CPU per idle tick at 20,000 bars | `b7fcc4c` cheap checks first: 28 ms |
| 19 | Follower tabs flapped to Polling under throttled timers | Fake-clock jump of 44 s: "Polling" with the owner alive | `5c57941` ask the owner before falling back |

| 20 | Every Vercel deployment failed, including the first on `main` | Build log: `FASTAPI_ENTRYPOINT_NOT_FOUND`; the only candidate was `tests/fixtures/build_state_v1.py`. Had it built, the loopback host check would have answered 400 | `c6adedc` research-only hosted mode from `main.py` (no bridge, arming, automation or stream), `.vercelignore` |
| 21 | Each push to the PR branch ran CI twice | Runs 3 (push) and 4 (pull_request) for the same commit; every check appeared twice on the PR | `8c279d3` push trigger for `main` only |
| 22 | Browser fixture checks failing since the instrument registry | `--observations-only`: gold costs shown as 0.400 USD/oz and an outdated unit label expectation; the mode had not been rerun after `612124d` | `9d155e0` costs show the decimals they need; expectation follows the registry wording |
| 23 | Position size and scanner understated the binding risk limit | With daily loss at 0.3% and per-entry risk at 0.5%, the size tool reported 0.5% and too little equity for a minimum lot; the scanner overstated the budget. Lot sizes were right (they come from `evaluate_risk`) | `4e60f02` lowest of per-entry, aggregate, daily-loss and drawdown limits |
| 24 | Keyboard focus lost after the open dialog | Intermittent browser failure: a stream event redrew the watchlist while the confirmation was open, so Cancel returned focus to a detached row and Enter did nothing | `1c82df6` focus goes back to the row for that symbol; the test forces a redraw during the dialog |
| 25 | Watchlist sparklines disappeared after the visual restyle | Fixed columns, gaps and padding were 268 px in a 264 px rail, so the sparkline column was 0 px | `c1a2533` 300 px rail; the browser test asserts sparkline width and no clipped cell |

Terminal redesign (same day): the user judged the UI AI-generated. Removed the
page slogans, aphorisms, arrows, pill badges, info boxes and giant figures, and
rebuilt it as a research terminal: watchlist with provenance beside every price,
instrument bar, chart with RSI pane and keyboard crosshair, a read-only position
size computed through `evaluate_risk` (`GET /api/size`), a status bar and a
command palette. See [BROWSER_QA.md](BROWSER_QA.md) for the browser results.

Visual identity (1 December): the remaining template tells were removed: all-caps
labels, middle-dot meta strings in the chrome, monospace for small labels, a dark
monospace status band and an orange accent. The app now uses Archivo alone, with
its width axis (wide wordmark, semi-condensed tables, condensed quotes), a
blue-black ink and a bullion accent for marks only. Prices are set as dealer
quotes, big figure small, pips large, pipette raised, with provenance attached
to every price. Warnings are caution chips, status words are sentence case.

Also added: an upgrade test from a real v1 database, a route sweep (every `/api` route,
malformed input, asserting requests reach handlers), seeded valid-operation fuzzing,
a soak, coverage of weight loading and Ollama, the Scanner and Kronos panel in the
browser smoke test, a multi-tab browser test and a CI workflow (Ubuntu and Windows,
Python 3.11 and 3.13). An earlier version of the route sweep passed hollowly: a
mid-sweep bootstrap made every later POST fail authentication before reaching a
handler; it now asserts that requests get through. Tests now: 277 passed on
Python 3.13 (4 optional skips) and 268 on 3.11. See [REAL_MONEY_READINESS.md](REAL_MONEY_READINESS.md).
