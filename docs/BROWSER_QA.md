# Browser validation — 19 November 2026

## Latest interface checks: 14 December 2026

The instrument terminal passed 18 existing browser workflow groups and 11
read-only broker-fixture groups. All seven views fit the four regression widths;
seven normal and fourteen fixture axe scans returned zero WCAG-tag violations.
`tests/browser_terminal.cjs` adds nine browser-only fixture groups for chart
geometry, pinned selection, search, keyboard dock controls, risk-veto text,
import navigation, mobile layout, loading/error states and broker permissions.
It makes no API mutations. `tests/browser_watch.cjs` separately verifies real
dataset switching, reset/disarm behavior and keyboard focus on isolated data.
`tests/terminal_evidence.cjs` checks eight recorded-evidence assertions.

Use `JOEFX_BROWSER_ARTIFACTS` for terminal screenshots and results. The target
viewports for visual review are 1440x900 and 390x844. See
`TERMINAL_REBUILD_REPORT.md` and `DESIGN.md` for scope and current evidence.

## Historical validation

The original six-view dashboard was exercised against an isolated SQLite data directory, with no broker connection or credentials. Microsoft Edge 157.0.4341.60 ran headlessly through Playwright 1.62.1; axe-core 4.11.0 supplied automated accessibility checks. Node is a development dependency only. The delivered web application uses local ES modules, CSS and SVG without a build step, external fonts, CDN or analytics.

## Results

Sixteen automated check groups passed. The integration group validates the authenticated HTTP ZIP contents and the browser's truthful error handling; it **does not claim that browser file saving passed**. The two browser ZIP saves were blocked by the current browser environment, as described below.

- Startup, synthetic-data provenance, disconnected terminal and unavailable live execution were displayed accurately.
- Gold selection exposed USD/oz costs; an actual API backtest rendered metrics, assumptions, holdout windows and an equity curve.
- Paper reset, single-step replay, persisted reload, server automation and pause completed; no broker balance was changed.
- The agent displayed actual bounded tool results with no order authority.
- An HTML-shaped headline rendered as literal text, with no injected element or script execution.
- Imported calendar data retained its source and calculated actual-minus-consensus surprise. Invalid CSV produced an error without replacing the dataset.
- Switching to EURUSD restored pip cost inputs. Stop/reset left broker arming and automation off.
- Both authenticated integration HTTP responses returned ZIP data with the ZIP signature: MT5 115,078 bytes; MT4 16,322 bytes. Separate archive integrity checks are recorded in the main validation report.
- Keyboard activation of chart range controls and a visible focus outline passed.
- All six views had no body overflow at 320, 768, 1024 and 1440 pixels. Wide tables scroll within their own region; narrow navigation scrolls horizontally.
- All six views returned **zero axe violations** for WCAG 2 A/AA and WCAG 2.1 A/AA tags at the desktop viewport. This is an automated scan, not a full accessibility certification or screen-reader audit.
- No unhandled browser JavaScript exceptions occurred.

The desktop and mobile overview screenshots were visually inspected. They show synthetic gold data dated **30 January 2025**, an isolated **$5,000 simulated** QA balance and a disconnected terminal. This is test data, not the user's funds or a return claim. Dataset and full replay/activity timestamps include the year. Screenshot captures contain no revealed key, account identity or credentials.

## Browser download limitation

For both ZIP links, the headless browser's network path replaced the application's download with an empty **204** response carrying `cache-control: no-cache`, `connection: close` and `pragma: no-cache`, without the application's headers. The same browser session's authenticated HTTP request returned the correct **200 application/zip** body. Direct navigation and a normal authenticated fetch both encountered the restriction. Browser security was not disabled or bypassed.

The UI now checks for status 200 and a nonempty body before offering a Blob download. It surfaces a useful error if the response is blocked, rather than producing an empty file or claiming success. Browser save completion remains **unverified** in this environment. Use the separately supplied MT4/MT5 ZIP artifacts or retry the local UI in your normal browser. The export control uses the same checked download handler.

## Reproduce

Use an isolated data directory and an unconnected terminal. The suite mutates paper settings, loads both synthetic samples, imports QA headline/calendar records, and tests stop/reset. Do not run it against a broker-connected or valued local database.

From the project directory, in a first PowerShell terminal:

```powershell
$env:JOEFX_DATA_DIR = Join-Path (Get-Location) '.browser-qa-runtime'
.\.venv\Scripts\python.exe -m joefx
```

In a second terminal, install development packages and run the suite. It uses an installed Microsoft Edge by default:

```powershell
npm install --ignore-scripts
npm run test:browser
```

`PLAYWRIGHT_MODULE` and `AXE_CORE_PATH` may point to already installed development dependencies. `JOEFX_BROWSER_URL`, `JOEFX_BROWSER_CHANNEL` and `JOEFX_BROWSER_ARTIFACTS` override the default loopback URL, `msedge` channel and test output directory. The machine-readable result contains a separate `downloadEvidence` array, including `browserSaved: false` when delivery is blocked. Accessibility violation JSON and screenshots accompany it. `--boot-only` checks initial rendering without mutation. Screenshots are written only when `JOEFX_SCREENSHOTS_DIR` is set (for example `JOEFX_SCREENSHOTS_DIR=docs/screenshots` to refresh the documentation images), so a test run never modifies tracked files. `tests/browser_multitab.cjs` separately checks that eight tabs share one live stream and that Emergency stop works from any tab.

Artifacts: [desktop overview](screenshots/overview-desktop.png), [320px overview](screenshots/overview-mobile.png). Broker demo execution, native terminal runtime and profitability are separate outstanding operator checks.

## Final review follow-up: broker observation panels

The Integrations view now exposes the actual terminal quote, UTC tick timestamp with seconds, quote age/staleness, snapshot status, broker contract, reported positions, account capital and loss baseline. Currency labels follow the observed account/tick-value currency rather than assuming USD. Contract details include precision, point/tick size, tick value, minimum/step/maximum lots, stop distance and estimated margin. The broker loss latch and uninitialized baseline have distinct visible states. Zero position stops display as unprotected. These are read-only observations, separate from the research contract and paper funds.

An additional **11 check groups passed** through `--observations-only`. This mode reads initial local state, then intercepts state responses **inside the browser** with fixtures; it aborts any attempted POST and verifies that none occurs. No fixture is uploaded as a broker snapshot and no broker arm is requested. Fixtures cover three-digit gold quotes, account-currency tick values, exact UTC tick time, nonzero/zero protective stops, malicious-looking text rendered literally, masked account identity, stale quotes, latched loss limits and a zero-capital uninitialized baseline. Paper replay controls also show their stored gold/forex costs and round-trip commission, independently of Strategy lab inputs.

Both observed and disconnected fixture states passed all six views at all four widths (**48 view/width combinations**) and twelve desktop axe scans returned zero WCAG-tag violations. An initially detected keyboard-access issue in the scrolling broker position table was fixed by making its labelled region focusable. This validates the browser presentation only; it adds no evidence of a real terminal connection or broker execution.

Run this read-only fixture check with:

```powershell
npm run test:browser -- --observations-only
```


## December 13 verification

The redesigned research desk passed 18 full workflow groups on Windows with
Edge 159.0.4402.55: all seven views at four widths (28 combinations), seven
zero-violation WCAG-tag axe scans and no unhandled JavaScript exceptions.
The read-only broker fixture mode passed 11 groups, 56 view/width combinations
and fourteen zero-violation scans. The fixture assertions were updated to the
existing canonical gold units and three-decimal cost formatting.

`node tests/desk_status.cjs` checks seven freshness cases. The additional
`node tests/browser_desk.cjs` verifies source, quote state, UTC time and real
navigation using browser-only fixtures without POSTs. The multi-tab suite now
accepts `JOEFX_BROWSER_CHANNEL=msedge` locally and waits for the replacement
stream response before generating the handover event, with explicit action
response checks. Chromium remains its CI default.

Use a fresh isolated runtime for the multi-tab suite. For SkillSpector use a
separate tooling environment. Screenshots show synthetic history and simulated
QA cash. See DECEMBER_REPORT.md for commands, scope and remaining limits.
