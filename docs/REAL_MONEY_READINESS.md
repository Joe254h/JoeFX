# Real-money readiness — status on 20 November 2026

## Update: 13 December 2026

The November table below is historical. A fresh Windows Python 3.13 baseline
ran **249 tests successfully**, with two optional dependency modules skipped.
MT5 was compiled again locally with **0 errors and 0 warnings**. Current change
validation is recorded in [DECEMBER_REPORT.md](DECEMBER_REPORT.md).

The latest inspected Actions run is still blocked before any job step. Its
failure annotation explicitly says recent account payments failed or the
spending limit needs to be increased. The account owner must review GitHub
Settings → Billing & plans. No billing change was made by this work.

These checks do not satisfy broker demo acceptance, independent strategy
evidence, trained-model evaluation or a separately reviewed live release.
Real-account entries remain unavailable.

## Historical November assessment

**Verdict: not ready. This release cannot place real-account orders, by design.**
Both the server (`service.py`: "Live execution is unavailable in this research
release") and the EA (`JoeFXCommon.mqh`: "Real/contest account execution is
unavailable") refuse them independently, and tests pin that. No software change in
this repository can make trading profitable or safe for real funds; the gates below
are about evidence, most of which only you and your broker demo can produce.

| # | Gate | Status | Evidence / what is missing |
|---|------|--------|----------------------------|
| 1 | Software works where you run it | **Partly** | On Linux: 258 tests pass on Python 3.13 on 20 Nov, 4 optional ones skipped (PyTorch, anthropic); 3.11 passed 240 before the hosted mode was added; upgrade from a v1 database, concurrency at 20,000 bars, malformed input and multi-tab use are tested. **Nothing has run on Windows yet**: the CI workflow exists, but in all five runs so far (to 20 Nov) every job failed within 1–4 s, before any step ran, with no runner assigned. The reason is shown on each failed job's page on GitHub; it could not be read from here. The green checks on the pull request are Vercel's hosted demo, not tests. |
| 2 | Native bridge compiled and reviewed | **Partly** | MT5 compiled with 0 errors on 19 Nov (see VALIDATION.md). **MT4 has never been compiled.** Only EURUSD and XAUUSD routes exist. |
| 3 | Broker demo runtime acceptance | **Not started** | Every step of [OPERATOR_ACCEPTANCE.md](OPERATOR_ACCEPTANCE.md) on your own HFM demo: protective stops on the server, rejections, partial fills, disconnects, restarts, emergency stop. |
| 4 | Evidence of an edge | **None** | Three textbook strategies with fixed parameters; all research so far is on synthetic data. Needs a frozen strategy and a forward **demo** record across market regimes, with positive expectancy after real spreads, commission and swaps. Backtests on data you have already seen do not count. |
| 5 | Capital fits the risk rules | **No, at $50** | At 0.5% risk a $50 account may lose $0.25 per trade. With 0.01-lot minimums no instrument fits: every strategy took 0 trades. Required equity ≈ minimum-lot stop risk ÷ 0.005; the Scanner shows the minimum-lot stop risk per instrument on your data. On the synthetic samples that was about $0.71 (NZDUSD) to $13.94 (gold), i.e. roughly $140–$2,800 of equity per instrument. A cent account is the other honest option. |
| 6 | Model tools add value | **Unknown** | Kronos has not run with trained weights; its skill check must beat "no change" on your broker's data. LLM summaries are prose. Neither is evidence for gate 4 and neither has order authority. |
| 7 | A reviewed live-execution release | **Does not exist** | Would need: live gates in server and EA, real-account loss limits with deposit/withdrawal accounting, operating monitoring, and a separate review. Not something to switch on by editing a flag. |

## What to do next, in order

1. Open the latest failed CI run on GitHub (Actions tab) and read the message
   at the top of a job; fix whatever it names (often Actions billing or a
   spending limit on private repositories) so CI runs on Windows, and check it
   is green. Keep the repository private.
2. Run JoeFX on your PC and import your terminal's real H1 history for each pair
   you care about; use the Scanner to see which instruments your equity can afford.
3. Work through OPERATOR_ACCEPTANCE.md on a **demo** account with
   `DemoExecutionEnabled=true` on EURUSD or XAUUSD only.
4. Freeze one strategy and let it trade demo for months; keep the intent ledger
   and broker history. Judge expectancy after costs, drawdown and losing streaks.
5. Only then consider a separately reviewed live release, sized so a minimum-lot
   stop fits the 0.5% rule, with money you can afford to lose.

Trading foreign exchange and metals on margin carries a high risk of losing your
deposit. Nothing in this repository, its tests or its model outputs is a promise of
return.
