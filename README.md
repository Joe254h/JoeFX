# JoeFX

An original, free, local trading research workbench for **EURUSD and XAUUSD gold**, with a bounded supervisory agent, a cost-aware strategy lab, paper replay, source-linked news tools, and a guarded MT4/MT5 **demo** bridge.

**This release does not place real-account trades.** Software tests, compilation and synthetic replay cannot certify profitable or unattended real-money operation. Broker demo execution and independent strategy validation remain necessary. The application shows those missing checks explicitly.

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
3. Ask the supervisor to inspect risk, compare strategies or summarize fundamentals. Tool traces show the calculations used. This default supervisor is deterministic and requires no paid language model.
4. Step paper replay or enable its bounded automatic loop. Paper timestamps, cash and orders remain separate from broker accounts. Resetting paper cash changes only the simulation. At $50, many minimum-lot trades should be rejected at the default 0.5% risk limit.
5. Refresh documented public news feeds or analyze a manually supplied headline. Review source, publication time, currency relevance, text tone and stale/missing data. A tone score is not a buy/sell forecast. Import scheduled events with their official source links for blackout checks.
6. Follow the [terminal integration guide](integrations/README.md) for observation first. Demo execution requires both the EA's explicit switch and the dashboard's matching-account/instrument arm. The first release supports USD demo accounts and EURUSD or ordinary XAUUSD with recognized broker suffixes. XAUUSD247 is a separate, unsupported product. Both platform adapters are supplied, but this instance operates **one active terminal/account/instrument route at a time**. Attach one JoeFX EA on one H1 chart. Switching account or instrument disarms execution; account loss limits remain shared across instruments.
7. Inspect the intent ledger and audit after failures. Uncertain broker outcomes block new entries; never clear unknown state by assuming an empty position list proves no fill.

Use the emergency stop to halt new entries. It does not silently close manual positions. The computer, web application and terminal must remain running and connected for automation; a domain does not provide availability.

## Source layout

- `joefx/`: original Python API, core analysis/risk functions, persistence, bounded tools, and static web UI.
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

## Optional local language model

Ollama is optional and is not installed by this project. If you already run a suitable local model, set `JOEFX_OLLAMA_MODEL` to its installed identifier before starting JoeFX. Ask the agent for an “Ollama summary.” Only the fixed local endpoint `http://127.0.0.1:11434` is used, with bounded input/output and no order authority. Model output is unverified prose and cannot arm a terminal or change risk limits. Check model hardware needs and licence separately. [Ollama API documentation](https://docs.ollama.com/api/generate).

## Commit and hosting

All application source is supplied. The GitHub repository is `Joe254h/JoeFX`; commits use the owner's `Joe254h` identity. Inspect `.gitignore` before adding files. Exclude `.runtime`, `.venv`, broker credentials, bridge keys, account exports and saved EA parameter files containing keys. A compiled EX5 can be distributed as an integration artifact while keeping its `.mq5` source authoritative.

To regenerate a source-only ZIP with per-file SHA256 verification, run `python tools/package_source.py --output ..\JoeFX-source.zip`. It excludes runtime data, environments, secrets, compiled EAs and test artifacts; platform integration ZIPs separately include the available compiled MT5 file.

No domain or hosting purchase is required. See [deployment ideas](docs/DEPLOYMENT.md) for private remote access, a future authenticated public gateway, and why free static hosting cannot operate a Windows MetaTrader terminal.

The project source is MIT licensed. Referenced repositories are research evidence, not bundled implementations or endorsements. Dependencies retain their own licences. No trading return is promised.
