# JoeFX implementation plan

JoeFX is an original, local-first research and execution-control application. The source is left uncommitted for its owner. Free software does not imply free hosting, licensed news, or profitable trading.

## Delivery sequence

1. Implement and test market validation, causal technical indicators, three baseline strategies, monetary risk sizing, and a cost-aware replay/backtester.
2. Review step 1, fix material findings, then implement persistent storage, local authentication, bounded agent tools, news provenance/sentiment, paper automation, and the broker bridge protocol.
3. Review step 2, fix findings, then implement original MT5 and MT4 Expert Advisors, including idempotency, reconciliation, protective stops, and explicit execution switches. Compile where a compiler is available.
4. Review step 3, then build an accessible, responsive local dashboard with real API interactions and clear sample/live/demo distinctions.
5. Run integration, security, browser, failure-recovery, and strategy calculation checks; fix failures; perform a fresh final review.
6. Supply source, launchers, integration instructions, evidence, an honest validation report, and a source archive. Launch the local application. Do not commit, deploy, fund accounts, or place broker trades.

## Completion boundaries

- Automated tests and compilation establish software behavior, not profitability.
- No broker account credentials are required by the web application; the terminal owns broker login.
- The delivered bridge permits observation and explicitly armed **demo** execution. Live execution remains unavailable until independent broker forward tests and a separate reviewed release. This avoids presenting unverified execution as money-ready.
- A $50-equivalent account may be unable to place the broker's minimum lot within the configured monetary risk. The correct result is a skipped trade.
- X/Instagram examples are leads for falsifiable experiments, never evidence of returns.

## Progress

- [x] 1. Core and tests — 34 passed; fresh reviews resolved breached-stop, RSI-seed, duplicate-header and cost-stress cases.
- [x] 2. API, persistence, agent, feeds, paper, bridge — fresh independent review: 50 backend tests passed; material routing/reconciliation/ack findings fixed.
- [x] 3. MT4/MT5 source and available MT5 compilation — clean MT5 build; MT4 compiler and broker runtime remain operator checks.
- [x] 3a. Gold extension — reviewed instrument-aware calculations, migration, route/recovery guards; 114 Python tests pass (see GOLD_NATIVE_VALIDATION.md).
- [x] 4. Frontend and browser checks — 16 workflow groups, 24 view/width combinations, six zero-violation axe scans. Browser ZIP saving is environment-blocked; authenticated HTTP packages validate, with direct handover artifacts supplied.
- [x] 5. Final source review — material observation-panel gap fixed and independently rechecked; no remaining Critical/Important findings. Read-only broker fixture, viewport and accessibility checks passed.
- [x] 6. Source archive, both integration ZIPs and localhost handover — extracted-source smoke and archive/hash/private-key exclusion checks passed. See VALIDATION.md for actual evidence and remaining broker checks.

## Review findings tracked during implementation

- Core: breached existing stops, RSI seeding and duplicate CSV headers fixed and rechecked.
- Cost-stress review: observed spread gating is separate from simulated slippage; regression/fix rechecked, 34 core tests pass.
- Environment: Python asynchronous test clients require socket permission in the sandbox; trivial request succeeds outside it. This is not an application defect.
- Compiler probe: installed MetaEditor 5 compiles MQ5 successfully; it rejects MQ4 as an unsupported extension. MT4 compilation remains a separate validation requirement.
- API review: broker-server routing, affirmative fill evidence, acknowledgement semantics, error privacy, candidate isolation and zero-equity initialization fixed and independently rechecked.
- Gold/native review: every reinitialization forces an off/disarm handshake; drawdown observes ordered bar opens/closes while chart points remain close-only. Both findings fixed and rechecked.
- Frontend checks: percentage input step alignment fixed so the default 0.5% submits. Full timestamps include years, external headlines stay literal text, and blocked/empty downloads report errors instead of preparing empty files.
- Final review: actual broker quote/spec/capital/baseline/positions panels added and verified independently, including unsupported observation-currency formatting and literal broker comments. Paper costs now state their independence from Lab inputs.
