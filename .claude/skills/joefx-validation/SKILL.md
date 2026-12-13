---
name: joefx-validation
description: Validate JoeFX research, Windows behavior and MT4/MT5 demo bridge evidence. Use when changing research calculations, risk sizing, bridge code or release readiness.
---

# JoeFX validation

Read `CLAUDE.md`, `docs/RESEARCH_METHOD.md`, `docs/OPERATOR_ACCEPTANCE.md`
and `docs/REAL_MONEY_READINESS.md` before assessing a trading change.

1. Trace affected functions using the existing Graphify graph. Reproduce any
   defect before fixing it. Keep a regression test for each verified bug.
2. Use an isolated `JOEFX_DATA_DIR` and an unconnected terminal for automated
   tests. Never use a valued runtime database for browser mutation tests.
3. State dataset provenance, instrument, bid/ask basis, UTC/DST treatment,
   minimum lot, tick size/value, spread, commission, slippage and missing costs.
   Synthetic input establishes software behavior only.
4. Validate monetary sizing against actual contract metadata. Never increase
   risk or round volume up to make an entry fit. Keep Python and native
   rejection paths independently effective.
5. For research, freeze rules before evaluating chronological holdouts. Track
   all trials; do not tune against the final validation set. Compare against a
   simple baseline, and report costs, skipped trades and uncertainty.
6. Run Python tests and browser checks appropriate to the change. Verify all
   seven views at 320, 768, 1024 and 1440px, keyboard focus and axe checks.
7. Compile MQ5 only with MetaEditor 5 and MQ4 only with MetaEditor 4. Require
   a fresh binary and compiler log. Compilation is not broker acceptance.
8. Broker demo acceptance requires the operator's account and explicit action.
   Never arm a terminal, place an order, clear a loss latch or change policy
   through an agent or model. Test disconnections, uncertain fills, restarts
   and reconciliation using the documented acceptance procedure.
9. Refresh the code graph and record exact commands, dates, versions, pass/
   fail/skip counts and limitations. Distinguish historical claims from checks
   performed now. Never declare profitability from software tests.

Use `docs/TOOLING.md` to choose tools. Review new dependencies with the existing
`skill-inspector` workflow; do not install a large collection of overlapping skills.
