# JoeFX MT4 / MT5 integration

These are original, source-auditable adapters, not purchased black-box robots. Both refuse real-account entries unconditionally. The app uses one active terminal/account route at a time; do not attach JoeFX in both platforms or multiple charts simultaneously.

## Install and observe first

1. Start JoeFX on the same Windows computer at `http://127.0.0.1:8765`.
2. In the dashboard, download the integration ZIP for your platform. Copy its complete `JoeFX` folder beneath the terminal's **File → Open Data Folder → MQL5 → Experts** (or **MQL4 → Experts**). Preserve `JoeFX/common/JoeFXCommon.mqh` alongside the `mt5` or `mt4` subdirectory.
3. Open `JoeFX/mt5/JoeFXBridge.mq5` or `JoeFX/mt4/JoeFXBridge.mq4` in that terminal's MetaEditor and press F7. Review the actual errors/warnings. The supplied MT5 EX5 is compiled from the accompanying source; MT4 requires its own compiler. MetaEditor 5 cannot compile MQ4.
4. In **Tools → Options → Expert Advisors**, allow WebRequest for exactly `http://127.0.0.1:8765`. No DLL imports are needed. These HTTP EAs cannot run inside Strategy Tester.
5. Open one EURUSD or ordinary XAUUSD **H1** chart (a recognizable broker suffix is supported). XAUUSD247 is a separate product and is excluded, including suffixed forms. Reveal the local bridge key in the dashboard and enter it in the EA's `BridgeKey` input. This is not your broker password. Do not save a key-containing parameter `.set` file in Git.
6. Keep `DemoExecutionEnabled=false`. Attach the EA and inspect the dashboard's actual account, platform, broker server, tick UTC time, metadata, positions and connection state. The initial native protocol self-test runs before any requests; failure refuses initialization.

## UTC offset and history

MT5 derives a validated current server offset from `TimeTradeServer()` and `TimeGMT()`. MT4 has no equivalent independent server clock: set `ServerUtcOffsetMinutes` to a broker-verified offset, including DST (for example, 120 means UTC+2; this is an illustration, **not** a claim about your account). The default 9999 is deliberately unset and blocks snapshots/entries. Kenya's timezone is not automatically the broker server timezone. Never infer a fresh quote from a stale `TimeCurrent()` value.

The adapter sends the actual last tick timestamp, and up to 600 completed H1 bars. Current-offset conversion is not a historical timezone/DST database; history spanning an offset transition may need an independently corrected CSV for timestamp-sensitive research. Historical reference backtests also omit swaps, economic calendars and tick-level paths. MT4 history depends on the terminal's loaded Account History range; choose **All History** for reconciliation. MT5 requests recent 30-day deal history, capped at 2,000 serialized market-deal records. Empty or truncated history never proves an uncertain order did not execute.

## Explicit demo execution

Use a **USD demo** account and EURUSD or ordinary XAUUSD H1. After observation and broker acceptance checks, enable Algo/AutoTrading permission and set `DemoExecutionEnabled=true`. Arm the exact observed account/platform/server/broker-symbol using `ARM DEMO`. Changing candidate, account, chart instrument, risk settings, restarting the server or an uncertain result disarms execution. The native adapter also forces an off snapshot on startup/recovery and waits for the server's `armed:false` confirmation before becoming ready again. Re-arming is explicit; a chat or headline cannot do it. Resolve uncertain orders on their original instrument before switching charts.

Changing EA inputs, chart symbol or timeframe can reinitialize the same program instance. Every initialization explicitly restarts the off-report handshake; wait for a later enabled observation before a new operator arm. A prior arm is not carried through a reinitialization.

Independent native backstops: 0.5% stop-risk plus estimated costs, 2% daily equity loss, 8% observed peak drawdown, at most one account-wide position/pending order, `MaxLots=1.0`, 15-second quote freshness, expiry, grid/stop-distance checks and a 5% margin reserve. Forex's observed spread cap is 25 quote points. Gold's separate cap is **.60 USD/oz**, with **.05 USD/oz adverse slippage reserved per leg**, independent of 2/3-digit quote precision. Both reserve 7 USD per lot round trip for commission as a conservative estimate, not an asserted HFM fee. MT5 also checks the broker's OrderCalcProfit monetary loss. These controls can be stricter than dashboard settings and cannot guarantee loss caps through gaps. Stops and targets are included in the original request; no naked-entry-then-attach workflow exists.

Gold size always uses the actual terminal tick size/value and lot constraints. Do not apply a forex pip or 100,000-unit assumption to it. A labelled 100-ounce research lot makes .01 lot one ounce; a $5 move would then be about $5 before costs. A small account may therefore receive no risk-compliant gold entries. The app skips rather than enlarging risk or rounding up. Sample/CSV/terminal research profiles, costs and static margin assumptions remain visible in the lab; native margin/contract checks use current broker metadata.

The backend snaps raw ATR stop/target levels **toward** entry to the broker tick grid, then reruns risk and target checks before persisting an intent. Native code independently checks the same grid without widening a stop or increasing volume. The research backtester retains its declared continuous reference-price assumptions; it is not an exact native tick replay.

## Failure and recovery behavior

The UTF-16 journal lives in MetaTrader's shared `Terminal/Common/Files` area, named `JoeFX_<platform>_<login>_<server-hash>.journal`. Its header includes the full server identity, avoiding reliance on a hash alone. It records capital baselines and IDs before any `OrderSend`, flushes writes, verifies records, and refuses a corrupt/unwritable journal. Do not delete, truncate or edit journals to bypass an unknown order or loss latch.

An interrupted send, partial/placed/timeout result, missing acknowledgement, or unconfirmed protective stop halts entries. A restart never resends an intent. Observation continues. Actual matching market positions/deals (symbol, exact unique comment and magic 760091) can resolve uncertainty; pending orders and an empty position list cannot. An idempotent **acknowledgement** of a durable definitive rejection may be retried; `OrderSend` is never retried automatically. After affirmative reconciliation the native uncertainty halt can clear, while the web layer remains separately disarmed until operator arming. A missing pre-send outcome with no affirmative evidence remains blocked for broker/operator investigation; do not guess that absence means failure.

Loss locks remain sticky across local resets, funding and restarts. Zero equity before any positive observation is uninitialized, while positive equity falling to zero is a loss event. Baselines start at first observation and first observed UTC equity of each day; the adapter does not reconstruct pre-attachment equity or fully adjust deposits/withdrawals. A separately reviewed release is needed for cash-flow-aware live accounting.

If an accepted order's stop cannot be confirmed, the EA reports uncertainty and halts. Inspect the broker immediately and restore/close the **owned demo trade** manually if required. This release does not promise an automatic emergency close and never silently liquidates manual positions.

## Validation limits

Python protocol tests validate wire schemas, complete downloads, identity routing and reconciliation scenarios. Compilation checks MQL5 syntax/types and produces EX5; neither executes a broker trade or validates terminal timing, stop handling, partial fills or journal recovery at runtime. MT4 source is supplied but not compiled in the development environment. Follow `docs/OPERATOR_ACCEPTANCE.md` before making any execution-readiness claim. Live trading is unavailable in this release.

Primary references: [MQL5 WebRequest](https://www.mql5.com/en/docs/network/webrequest), [MQL4 WebRequest](https://docs.mql4.com/common/webrequest), [OrderSend result semantics](https://www.mql5.com/en/docs/trading/ordersend), [server clock](https://www.mql5.com/en/docs/dateandtime/timetradeserver), [MQL4 clock functions](https://docs.mql4.com/dateandtime), [file writes](https://www.mql5.com/en/docs/files/filewritestring).
