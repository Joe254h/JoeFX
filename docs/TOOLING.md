# JoeFX skills, MCP and connector setup

Updated 13 December 2026. This is an implementation inventory, not a list of
services assumed to be connected. The core app still runs without a paid API.

## Selected skills and why

| Skill | Use | Status |
|---|---|---|
| Graphify | Trace existing code and refresh its dependency map | Existing pinned project skill; used |
| UI UX Pro Max | Accessibility and status-message guidance | Existing vetted project skill; queried |
| Skill Inspector | Source and static review of additions | Existing project workflow; review results recorded in its inventory |
| Frontend Design | Deliberate layout, typography and visual critique | Host skill used; not copied into the repository |
| Systematic Debugging | Reproduce failures and identify their cause before changing code | Host skill used |
| MCP Builder | SDK-based, bounded, documented research tools | Host skill used for the optional adapter |
| JoeFX Validation | Research evidence, Windows checks and MQL compilation/acceptance boundaries | New project skill in `.claude/skills/joefx-validation/` |

The new validation skill consolidates the MQL, research and risk-accounting
requirements. It does not claim to supply a profitable strategy. Use the few
skills relevant to a change; installing dozens of overlapping instructions does
not improve the evidence. `AGENTS.md` gives Codex the same project boundaries.

## Connections and tools

| Connection | What exists | Remaining work |
|---|---|---|
| GitHub | Repository inspected through the connected tool | Account owner must resolve the Actions billing/spending-limit block |
| Browser testing | Pinned Playwright and axe packages; lockfile and browser suites | No separate Playwright MCP is required for these automated checks |
| JoeFX MCP | Four read-only stdio tools, official Python SDK 2.3.0 | Register generated configuration with the MCP host you use |
| MT5 | Source and local compiler validation | Operator must complete broker demo acceptance |
| MT4 | Source supplied | MetaEditor 4 compilation and demo acceptance remain outstanding |
| Broker history | CSV and terminal-history import paths | Supply genuine, verified broker history |
| News | Existing public feeds and manual headline input | Refresh and verify provider availability; no new licensed subscriptions purchased |
| Calendar | Existing manual event import | Choose and authorize a structured provider before automating it |
| Local language model | Existing Ollama/FreeLLMAPI integration | A model must be running and configured locally |
| Claude API | Existing optional example | Requires your API account and explicit configuration; no paid calls made |
| Kronos | Existing optional model integration | Trained weights and usefulness on broker history remain unvalidated |
| Hosting/alerts | Existing research-only hosting design; alerts not added | Select a service only when operations require it |

The GitHub connection here is a development tool. It is not an application
broker connector. Skills, API clients and MCP servers have different jobs.

## Run the optional read-only MCP adapter

The app must already be running on `http://127.0.0.1:8765`. Install the optional
SDK with the interpreter you will use for the adapter:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-mcp.txt -c constraints.txt
.\.venv\Scripts\python.exe tools/configure_mcp.py
.\.venv\Scripts\python.exe tools/check_mcp.py
```

The generator writes `.runtime/mcp/mcp.json` and `.runtime/mcp/codex.toml` with
absolute paths for this checkout. Use the JSON server entry in a compatible MCP
client, or add the TOML entry to your Codex MCP configuration. These are generated
examples; generating them does not activate a server in an already running host.
Regenerate after moving the checkout. Do not commit machine-specific files.

Tools:

- `joefx_market_context`: active dataset provenance, latest historical bar,
  indicators and bounded library coverage.
- `joefx_readiness`: readiness checks, risk policy, stop status and a connection
  boolean; no account identity.
- `joefx_news_context`: at most 20 cached source-labelled headlines.
- `joefx_research_results`: cached backtest and forecast skill summaries.

No tool accepts a URL, path, shell command, order, account, prompt or policy
write. Transport uses fixed loopback GETs, no proxies and no redirects. It
bootstraps a read session and reads `/api/state`, then returns allowlisted
projections. It does not read the database or bridge key. Source text remains
untrusted. The MCP host may send returned research to its selected model
provider; review that host's data settings before connecting private research.

The adapter runs as a separate stdio process. It adds no server route, public
port or execution authority, and does not change hosted mode.

## Validate a change

```powershell
New-Item -ItemType Directory -Force .runtime | Out-Null
.\.venv\Scripts\python.exe -m pytest -q -rs --basetemp=.runtime/pytest-local
node tests/desk_status.cjs
```

Use the browser procedures in `BROWSER_QA.md` against isolated test data. Optional
MCP tests skip if the SDK is absent; CI has a separate SDK test job. `npm ci`
uses the committed lockfile. Tooling such as SkillSpector belongs in a separate
virtual environment, not the application's runtime dependency list.

For native and broker checks, use `integrations/README.md` and
`OPERATOR_ACCEPTANCE.md`. A clean compiler result is not broker execution proof.
