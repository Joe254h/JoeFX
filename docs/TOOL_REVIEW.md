# Review of December skill and MCP additions

Reviewed 13 December 2026. Manual verdict: **APPROVE** for the documented local workflow.

NVIDIA SkillSpector 2.13.8 ran with `--no-llm` on seven staged artifacts. The
static assessment was LOW, score 7, with no HIGH or CRITICAL findings and one
MEDIUM finding (LP3). All seven artifacts were inspected. No paid inference ran.

LP3 flags that the staged skill does not declare broad tool permissions while
its adjacent adapter code uses network/MCP capabilities and its configuration
generator writes files. Source review found those capabilities necessary and
bounded: fixed HTTP GETs to 127.0.0.1:8765; no redirects or environment proxies;
allowlisted research output; a known stdio child; configuration output confined
to .runtime/mcp. The skill itself has no bundled execution script. No broad
allowed-tools grant was added to hide the finding.

The reviewer inspected each adapter/tool source and the SDK declaration. The
SDK is the official MCP Python SDK, pinned to 2.3.0, used as an optional
dependency. Registration in a user's host is separate from generating config.

Caveats: the staging directory did not include the project documents referenced
by the skill. Those references were checked in the actual repository. Static
coverage is not a full transitive dependency or binary audit. No blanket claim
of supply-chain safety is made. Re-vet changes and use the privacy/protocol
tests before updating.

A final privacy review also found that terminal provenance in cached backtests
can contain the broker server name. Nested provenance and candle fields are
now explicitly allowlisted. A test injects private markers in account state,
backtest provenance, candles and audit data and verifies they are absent from
all assistant-facing projections.

## Reviewed source digests

| Artifact | SHA256 |
|---|---|
| `.claude/skills/joefx-validation/SKILL.md` | `26468affcc18e25ae1bf0f10dbf491282d1701f2065a15e3db3ce454d73481e7` |
| `joefx/mcp_server.py` | `307f351904d1af532c4eb42b4e05fcd57780ceddfa07c58d68339eef4e4f636e` |
| `joefx/research_context.py` | `50aedb639fa1cef28ba68d40b0ab09c615aeeb762ddb1e35b94b324c1f7550fc` |
| `integrations/mcp/serve.py` | `91222e0cd292dc0d3bc28184a0a6b74b981f393e304e83d33b9a23cddabc5c30` |
| `tools/check_mcp.py` | `cd32e9bd73323c165ecd366fe32e211d1d870ea5db53a9b97b7edb1df4a83fb5` |
| `tools/configure_mcp.py` | `62f1c292c76c6d7dd718d83b0429eebb5e29958730c4a21715ee0ee126cbe0fc` |
| `requirements-mcp.txt` | `795eced1aa35b7ceffc86c4014988f2a007312bcc76e106037bea575913bff9e` |
