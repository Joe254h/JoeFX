# JoeFX implementation and validation report

Date: 13 December 2026, Africa/Nairobi.

## Outcome and scope

JoeFX now has a more structured research-desk interface, an optional read-only
MCP adapter, project-specific validation guidance, reproducible browser
dependencies, expanded checks and updated operating documentation. Work began
from `fb385a2dc5dcef2a779efe6497a347679d8dc654` on the isolated branch
`codex/professional-workbench`.

The local application was exercised on Windows. This work establishes tested
software behavior and a reviewable implementation. It does not establish a
profitable strategy, broker demo acceptance or real-account readiness.

## What changed and why

| Change | Reason |
|---|---|
| Persistent desktop navigation; scrollable navigation on mobile | Keep research tasks discoverable without crowding the top bar |
| Cool workspace, white analytical surfaces, navy typography, blue connection/navigation accent, local SVG icons | Separate navigation, context and results with a coherent visual system |
| Larger price chart and compact shared metric strip | Give price history and decision evidence more space |
| Active dataset, bar count, final timestamp and source summary | Make synthetic/imported history unmistakable |
| UTC clock and recent/stale/unverified broker quote states | Make freshness visible without inventing market activity |
| Stream label changed to “Streaming” | Avoid implying historical candles are live broker prices |
| Optional forecast setup in a disclosure; empty chart collapsed | Keep missing optional dependencies from looking like a broken chart |
| Four read-only MCP tools with allowlisted output | Let compatible assistants inspect research without execution authority or raw private state |
| New `joefx-validation` skill and `AGENTS.md` | Make research evidence, risk boundaries and native validation repeatable across assistants |
| npm lockfile, deterministic CI install, MCP job and desk tests | Make the new behavior reproducible and independently checkable |
| Source archive excludes the separate tooling environment | Avoid distributing developer packages or their configuration |
| Updated design, tooling, readiness and browser documentation | Replace stale assumptions with current evidence and explicit next steps |

No UI framework, cloud database, paid subscription, domain purchase or broker
credential was needed for these changes. Existing execution/risk boundaries
were retained. No model was given arming, intent, policy-write or loss-reset
tools.

## Skills and tool choices

Frontend Design guided the layout, typography and screenshot critique.
UI UX Pro Max supplied contextual-status and accessibility guidance.
Systematic Debugging guided reproduction and root-cause investigation.
Graphify traced frontend dependencies and regenerated the code map.
MCP Builder guided the official-SDK adapter, tool descriptions, annotations,
bounded outputs and protocol tests. The project Skill Inspector workflow
reviewed the additions; its record is in `.claude/skills/README.md`.

The new JoeFX Validation skill combines the relevant MQL, research and risk
evidence practices. It is a workflow, not a substitute for broker testing or
strategy expertise. A large collection of overlapping skills was not installed.

Development packages were installed in private virtual environments. An
initial SkillSpector install into the active development environment failed
on a locked NumPy library; it was moved to a separate `.tooling-venv`.
SkillSpector 2.12.0 was unavailable from the package index; 2.13.8 was selected.
No LLM-backed scan or paid model request was used. Runtime requirements were
not expanded by the optional scanner or MCP SDK.

## Validation performed

| Check | Result |
|---|---|
| Original Windows Python 3.13 baseline | **249 passed, 2 skipped**, 390.35 seconds |
| Updated complete Python suite | **257 passed, 2 skipped**, 415.94 seconds |
| New MCP/privacy/transport/projection/archive tests | **9 passed** in a focused follow-up |
| Stream backend checks during investigation | **10 passed** |
| Quote freshness presentation cases | **7 passed**: disconnected, recent, stale, invalid/future time and stricter policy |
| Real stdio MCP client and running local API | All **4 tools** listed and called successfully |
| Browser desk check | Freshness, synthetic provenance, UTC clock and data navigation passed; no POSTs |
| Full browser workflow suite | **18 groups passed**, including 28 view/width combinations and seven zero-violation WCAG-tag axe scans |
| Read-only broker observation fixtures | **11 groups passed**, including 56 view/width combinations and fourteen zero-violation WCAG-tag axe scans |
| Multi-tab browser test | Eight tabs loaded; one shared stream; stop from another tab, owner handover and throttled-timer checks passed |
| MT5 compilation | Fresh EX5, **0 errors, 0 warnings**, MetaEditor 5, 20,990 ms |
| Windows background launch and stop | Started, health-checked, stopped, confirmed unavailable, then restarted locally |
| Dependency consistency | `pip check`: no broken requirements |

The updated full suite ran before the archive-exclusion regression was added;
that regression was then reproduced failing, fixed and verified passing. A final nested-provenance privacy hardening was also verified by the focused tests and real stdio check. The
focused nine-test run includes it. These counts are separate runs and should
not be added together as though they were one full-suite result.

The skipped modules were the optional Claude SDK example and forecast tests
requiring pandas. Trained Kronos weights and real model-provider requests were
not tested. The core application and new MCP tests passed without them.

The first visual accessibility pass caught insufficient contrast on secondary
workspace text. The text token was darkened and the browser scans passed.
Observation fixtures contained two outdated expected strings: the canonical
gold unit is “USD per troy ounce”, and stored gold costs render three decimal
places. Assertions were corrected to match the existing instrument contract
and formatting; product calculations were not changed to satisfy them.

One initial multi-tab run missed a replay event during handover. The test used
a fixed delay and did not check mutation response codes. It now waits for the
replacement stream's HTTP response and checks reset/step results. The final
run passed. This does not certify fault-free operation under every network
condition.

Browser evidence used Microsoft Edge 159.0.4402.55. Screenshots show synthetic
gold history and a $5,000 simulated QA balance, not live prices or the user's
money. Automated axe results are not a complete accessibility certification.

## GitHub Actions: identified external blocker

The latest inspected run,
[44732096751](https://github.com/Joe254h/JoeFX/actions/runs/44732096751),
failed before any job step and had no assigned runners. Its failure annotation
explicitly states that recent account payments failed or the spending limit
needs to be increased, and directs the owner to Billing & plans.

This is an account prerequisite. No billing settings were changed and no
remote green CI result is claimed. After the owner resolves the block, run
the updated CI workflow and inspect the actual job results.

## Connections delivered and remaining

The JoeFX MCP adapter is implemented and tested, and machine-specific JSON
and Codex TOML configuration examples were generated locally. Registration in
the user's chosen MCP host is a separate step; the current chat does not gain
new tools merely because those files exist. See `TOOLING.md`.

GitHub was used for repository and CI inspection. Playwright and axe were used
directly for browser testing, so a duplicate Playwright MCP was not needed.
Existing news, CSV, terminal-history and optional model integrations remain.
No calendar vendor, alerting account or new external subscription was selected
without a product requirement and authorization.

Remaining acceptance work:

1. Resolve the GitHub Actions account block and obtain actual remote CI results.
2. Compile MT4 with MetaEditor 4; MetaEditor 5 cannot compile MQ4.
3. Complete `OPERATOR_ACCEPTANCE.md` on the operator's own broker demo account.
4. Import verified broker history, including correct timestamps and contract metadata.
5. Freeze a strategy and collect forward demo evidence after real costs.
6. Test trained Kronos weights and evaluate against no-change before relying on forecasts.
7. Register the read-only MCP configuration in the selected host if desired.

The browser environment still replaces ZIP download responses with empty
204s. Authenticated HTTP returned nonempty integration ZIPs with the expected
signature, and the interface reported the browser failure honestly. Normal
browser file-save completion remains unverified here.

## Reproduce and review

Use the commands in `TOOLING.md` and `BROWSER_QA.md`, with isolated data.
Inspect the source diff, screenshots and test logs before merging. The updated
source archive has per-file SHA256 checks; runtime databases, environments,
bridge keys and compiled EAs are excluded. Compilation evidence is supplied
separately. No broker trades were placed during this work.
