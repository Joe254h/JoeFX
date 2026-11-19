# Validation record

Latest verification: **19 November 2026**, on Windows with Python 3.13. Initial research and earlier checks began on 9 November. This records observed software behavior; it does not establish profitability or certify broker execution.

## Verified software behavior

- Clean isolated Python 3.13 installation with pinned dependencies and no broken requirements.
- Final Python run: **114 tests passed in 52.10 seconds**, using isolated data at `work/final-pytest-20261119-001`. One upstream Starlette TestClient deprecation warning remains; there were no test failures. `pip check` found no broken requirements and `compileall` passed for the application and packaging tool.
- Reviews reproduced and fixed monetary sizing, existing-stop exposure, RSI seeding, duplicate CSV headers, observed-spread/slippage separation, account/server routing, pending-order reconciliation, acknowledgement ambiguity, malformed headers, private validation errors, paper candidate isolation and zero-equity initialization.
- Windows PowerShell 5.1 launcher started the real loopback server; health returned JoeFX. Stop script shut down the recorded server and its child; a subsequent health request could not connect.
- Actual application RSS adapters retrieved and parsed **103 headlines** in an isolated check on 19 November at approximately 07:32:49 UTC: Federal Reserve 12, ECB 15, BBC Business 46, CNBC Economy 30. All four provider statuses were `ok`. Counts and availability change over time. An earlier 9 November check retrieved 110 headlines.
- During that check market data remained explicitly synthetic, broker connection was false, and live execution availability was false.
- The actual delivered **MT5 adapter compiled with 0 errors and 0 warnings**, X64 Regular, 12,877 ms. Its EX5 SHA256 is `4E884D3A9BF812B3AE2EE736C93C23302737A99E65CFCC89B7F150A5D375BF75`. The installed MetaEditor 5 rejects MQ4 as unsupported extension error 208; an MT4 compiler is unavailable. See [gold/native evidence](GOLD_NATIVE_VALIDATION.md).
- Gold regressions cover contract scaling, costs, gap losses, same-bar adverse paths, 2/3-digit quotes, minimum-volume refusal, terminal/CSV metadata, legacy migration, symbol routing, account-wide loss latches and XAUUSD247 exclusion. A fresh review also fixed reinitialization disarm ordering and opening-equity drawdown measurement.

## Final handover checks

- Browser: **16 workflow groups** passed on isolated data; six views fit 320/768/1024/1440px, with six zero-violation desktop axe scans. **11 additional read-only observation groups** passed using browser-memory fixtures, including 48 observed/disconnected view/width combinations and 12 zero-violation axe scans. No unhandled JavaScript errors or fixture POST mutations occurred. These scans are not a full accessibility certification. See [Browser QA](BROWSER_QA.md).
- Fresh final review found and resolved an integration-screen gap: actual broker quote/tick time, contract metadata, currency-correct capital, loss baselines and reported positions are now visible separately from research data. Paper costs are also shown separately from editable Lab assumptions. Broker text renders literally. No Critical or Important findings remained after independent recheck.
- The reviewer independently reran **49 gold/identity/native-protocol tests**, all passing in 31.85 seconds, plus the 11 read-only browser groups. These 49 tests are a subset of the 114-test suite, not additional unique tests.
- Source archive: **61 source files plus a per-file SHA256 manifest**, with ZIP integrity and every manifest hash verified. Environments, private runtime data, keys, logs and compiled EAs are excluded. An extracted copy served every UI module and completed a gold backtest and both integration-source downloads using isolated data and the tested Python environment. This is an extraction check, not another clean dependency installation.
- Separate MT5 and MT4 integration archives passed ZIP integrity, exact member checks and private-key exclusion. MT5 includes the source, shared include, guide and matching compiled EX5; MT4 includes source, shared include and guide. Archive hashes and sizes accompany the handover as `JoeFX-handover-checks.json`.
- Browser file saving remains **unverified**: the development browser replaced ZIP responses with empty 204 responses, while authenticated HTTP returned correct 200 ZIP bodies. The UI reports that failure, and separately saved platform archives are supplied. Browser security was not disabled.
- The normal localhost application was relaunched and its initial dashboard passed a read-only browser check. Handover state: XAUUSD synthetic research data, $50 simulated paper cash, automation off, broker disconnected and live execution unavailable. Four public feeds refreshed successfully; the persistent cache contains 165 current/older deduplicated headlines, with publication dates retained.

## Broker checks that cannot be replaced by software tests

No broker credentials were supplied, no account was connected, and no broker orders were placed. MT4 compilation, either platform's actual broker demo runtime, protective-stop acceptance, partial fills, connectivity recovery and strategy forward validation have not been independently performed. Optional Ollama summarization has no installed-model runtime certification; deterministic agent tools work without it.

Read OPERATOR_ACCEPTANCE.md before any future live-release decision. This version refuses real-account entries in its server and native execution design. Headlines are heuristic text analysis; calendar coverage is operator-imported and incomplete; reference backtests omit financing and cannot reconstruct broker tick paths. Equity baselines begin at first observation, not an independently reconstructed prior broker-day opening.

## Research limits

Twenty-four repositories were inspected as a targeted source survey. No inspected evidence established profitable unattended HFM trading at the proposed capital. Original X posts returned 403 and Instagram reel opens returned cache misses; no inaccessible video was watched or used as verified strategy evidence. See ADDITIONAL_RESEARCH.md and REPOSITORY_EVIDENCE.md for links and pinned findings.
