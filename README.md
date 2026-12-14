# JoeFX

An original, free, local trading research workbench for **30 instruments** — all 28 major and minor forex pairs of EUR, GBP, AUD, NZD, USD, CAD, CHF and JPY, plus spot gold (XAUUSD) and silver (XAGUSD) — with a multi-instrument scanner, a bounded supervisory agent, a cost-aware strategy lab, paper replay, live streaming updates, source-linked news tools, and a guarded MT4/MT5 **demo** bridge for EURUSD and XAUUSD.

![JoeFX instrument terminal](docs/screenshots/terminal-desktop.png)

### Instrument terminal — 14 December

The primary workspace now connects Market Watch, a dominant historical chart,
the recorded Decision trail and a tabbed research dock. Opening a dataset keeps
its paper-reset/demo-disarm behavior explicit. See the
[terminal rebuild report](docs/TERMINAL_REBUILD_REPORT.md) for current checks
and the [design contract](docs/DESIGN.md) for the intended workflow.

### December research-desk update

The interface now has persistent workspace navigation, a larger analytical
chart, a UTC clock, dataset coverage and an explicit quote-freshness summary.
Streaming connection status stays separate from synthetic or imported history.
The optional read-only MCP adapter exposes research context to compatible
assistants without granting order authority.

See [skills and connections](docs/TOOLING.md) for setup and actual integration
status, and the [December work report](docs/DECEMBER_REPORT.md) for changes,
reasons, test evidence and outstanding operator checks.

**This release does not place real-account trades.** See [real-money readiness](docs/REAL_MONEY_READINESS.md) for what would have to be true first. Software tests, compilation and synthetic replay cannot certify profitable or unattended real-money operation. Broker demo execution and independent strategy validation remain necessary. The application shows those missing checks explicitly.

## Start on Windows

Requires Python 3.11 or newer. MetaTrader is needed only for terminal integration; the research workbench runs without it. No Node.js, cloud subscription, API key or domain is needed to run the application.

```powershell
.\setup.ps1
.\start.ps1 -Background
```

Open **http://127.0.0.1:8765** on the same computer. `Setup-JoeFX.cmd` and `Start-JoeFX.cmd` provide double-click alternatives. `stop.ps1` stops a background instance started by the launcher. A foreground `start.ps1` stops with Ctrl+C. If PowerShell execution policy blocks a script, use the supplied CMD launchers, which apply the bypass only to that process.

The delivered workspace may already contain its tested `.venv`; a new checkout or extracted source archive needs setup once. Setup installs pinned packages into a private virtual environment. Internet is needed for installation and live news refresh; installed research/paper tools work offline. The source archive excludes this environment and all runtime state.

## Work through the application

1. Inspect the data-source label. The bundled EURUSD and XAUUSD H1 candles are **synthetic** software examples, not live prices or broker history. Load either sample from the strategy lab; changing instruments starts a fresh paper experiment.
2. Run the strategy lab with explicit cash, spread, slippage and commission assumptions. Compare chronological holdout results and forward windows; do not repeatedly tune against a final validation set.
3. Open **Scanner**, load samples (or import CSV/terminal history per pair) and scan every instrument at once: data provenance first, then closed-bar setups, then whether your equity can afford the minimum lot. At $50 the honest answer is usually "none" — see [the code review](docs/CODE_REVIEW.md).
4. Ask the supervisor to scan all pairs, inspect risk, compare strategies or summarize fundamentals. Tool traces show the calculations used. This default supervisor is deterministic and requires no paid language model.
5. Step paper replay or enable its bounded automatic loop. Paper timestamps, cash and orders remain separate from broker accounts. Resetting paper cash changes only the simulation. At $50, many minimum-lot trades should be rejected at the default 0.5% risk limit.
6. Refresh documented public news feeds or analyze a manually supplied headline. Review source, publication time, currency relevance, text tone and stale/missing data. A tone score is not a buy/sell forecast. Import scheduled events with their official source links for blackout checks.
7. Follow the [terminal integration guide](integrations/README.md) for observation first. Demo execution requires both the EA's explicit switch and the dashboard's matching-account/instrument arm. Demo execution supports USD demo accounts and EURUSD or ordinary XAUUSD with recognized broker suffixes; the other 28 instruments are research-only until the native bridge is compiled and broker-tested for them. XAUUSD247 is a separate, unsupported product. Both platform adapters are supplied, but this instance operates **one active terminal/account/instrument route at a time**. Attach one JoeFX EA on one H1 chart. Switching account or instrument disarms execution; account loss limits remain shared across instruments.
8. Inspect the intent ledger and audit after failures. Uncertain broker outcomes block new entries; never clear unknown state by assuming an empty position list proves no fill.

Use the emergency stop to halt new entries. It does not silently close manual positions. The computer, web application and terminal must remain running and connected for automation; a domain does not provide availability.

## Source layout

- `joefx/`: original Python API, core analysis/risk functions and the instrument registry (`core.py`), the scanner (`scanner.py`), Server-Sent Events streaming (`events.py`), persistence, bounded tools, and static web UI.
- `integrations/`: original MQL4/MQL5 EAs and shared protocol helpers.
- `tests/`: calculation, API, security, persistence, bridge and browser checks.
- `examples/synthetic-eurusd-h1.csv` and `synthetic-xauusd-h1.csv`: clearly labelled demonstration inputs.
- `docs/`: build plan, architecture, research, integration, deployment and validation evidence.
- `.runtime/`: generated private SQLite data, bridge key and logs; excluded from Git and source archives.

CSV columns are exactly `time,open,high,low,close,volume`; times need an explicit UTC offset. Import at least 100 ordered closed H1 **bid** candles, without duplicate timestamps/headers. Select the correct instrument and contract metadata. Reference profiles are illustrative; importing terminal history also imports its actual USD-account tick/lot/margin metadata. P/L uses tick size and tick value rather than applying a forex contract multiplier to gold. EURUSD costs can use pips; gold costs use explicit USD-per-ounce price differences. See [research assumptions](docs/RESEARCH_METHOD.md) and [gold scope](docs/GOLD_SCOPE.md).

## Tests

```powershell
.\setup.ps1 -Development
.\.venv\Scripts\python.exe -m pytest -q
```

The [validation report](docs/VALIDATION.md) records what was actually run, compiler availability and outstanding broker checks. [Browser QA](docs/BROWSER_QA.md) uses optional Node.js development tools and isolated test data. On a sandboxed agent runtime, Windows asynchronous test clients may require permission for local loopback sockets; this is separate from a code failure. Normal local Python does not need an external broker connection for these tests.

## Live updates

The browser subscribes to `GET /api/stream` (Server-Sent Events). The server pushes small notifications — a state revision after each committed change, live bid/ask from terminal snapshots, each paper-replay bar, scan results — and the page refetches state only when something changed. If the stream drops, the page falls back to polling. Events are notifications only and carry no authority.

## Optional Claude API supervisor

[`examples/claude_supervisor.py`](examples/claude_supervisor.py) connects Claude to JoeFX's read-only tools through the Anthropic SDK's tool runner. It is opt-in, needs `pip install anthropic` and an `ANTHROPIC_API_KEY`, and has no order authority. See [docs/CLAUDE_API.md](docs/CLAUDE_API.md) for what it adds, costs and limits.

## Optional free model tools

- **Kronos forecasts** (open-weights, MIT): `pip install -r requirements-forecast.txt`, then use the Kronos panel on the Overview. It samples many future paths and has a built-in skill check against a naive "no change" forecast.
- **Free LLM summaries**: point `JOEFX_LLM_BASE_URL` at FreeLLMAPI or Ollama running on this computer.
- **Claude Code skills** in `.claude/skills` (Graphify, UI UX Pro Max, SkillSpector's skill-inspector), vetted and pinned. `CLAUDE.md` explains how Claude Code should combine them.

See [docs/FREE_TOOLS.md](docs/FREE_TOOLS.md) for setup and for the tools that were reviewed and rejected.

## Optional local language model

Ollama is optional and is not installed by this project. If you already run a suitable local model, set `JOEFX_OLLAMA_MODEL` to its installed identifier before starting JoeFX. Ask the agent for an “Ollama summary.” Only the fixed local endpoint `http://127.0.0.1:11434` is used, with bounded input/output and no order authority. Model output is unverified prose and cannot arm a terminal or change risk limits. Check model hardware needs and licence separately. [Ollama API documentation](https://docs.ollama.com/api/generate).

## Commit and hosting

All application source is supplied. The GitHub repository is `Joe254h/JoeFX`; commits use the owner's `Joe254h` identity. Inspect `.gitignore` before adding files. Exclude `.runtime`, `.venv`, broker credentials, bridge keys, account exports and saved EA parameter files containing keys. A compiled EX5 can be distributed as an integration artifact while keeping its `.mq5` source authoritative.

To regenerate a source-only ZIP with per-file SHA256 verification, run `python tools/package_source.py --output ..\JoeFX-source.zip`. It excludes runtime data, environments, secrets, compiled EAs and test artifacts; platform integration ZIPs separately include the available compiled MT5 file.

No domain or hosting purchase is required. The linked Vercel project serves a research-only [hosted demo](docs/VERCEL.md) with no terminal bridge, demo arming or automation. See [deployment ideas](docs/DEPLOYMENT.md) for private remote access, a future authenticated public gateway, and why free static hosting cannot operate a Windows MetaTrader terminal.

The project source is MIT licensed. Referenced repositories are research evidence, not bundled implementations or endorsements. Dependencies retain their own licences. No trading return is promised.
