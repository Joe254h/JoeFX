# Research and strategy selection

JoeFX compares three deliberately understandable baseline families: EMA trend continuation, Donchian breakout, and Bollinger/RSI mean reversion. ATR normalizes protective-stop distances; ADX and volatility describe regime. These are established methods, not a claim that a newly named indicator predicts prices better. There is no reliable evidence here establishing a single globally most-used or best forex algorithm.

Evaluate a frozen strategy version on chronological unseen data with spread, commission, adverse execution and volume/margin constraints. Keep the final holdout untouched while researching. Report sample size, net returns, equity drawdown, exposure and rejected entries. Walk-forward windows and seeded trade resampling are diagnostics, not independent markets or proof of future performance. Bid-only OHLC cannot recreate every historical ask quote or tick path; conservative same-bar assumptions help expose this limitation without removing it.

The bundled samples are deterministic **synthetic** EURUSD and XAUUSD H1 data for software demonstrations. They are not broker history. Import broker CSV or receive closed candles from the terminal for further research. Neither a positive synthetic result nor a passing unit test qualifies a strategy for real funds. Instrument-specific tick size/value converts price changes to money. Gold costs use price differences, with explicitly illustrative reference metadata until actual terminal specifications are imported.

For illustration: at roughly $0.10 per pip for EURUSD 0.01 lot in a USD account, a 20-pip stop risks about $2 before additional costs. A $50 balance with a 0.5% risk budget allows $0.25. Increasing leverage reduces margin requirements but does not reduce the pip loss at a given lot size. JoeFX therefore skips such an entry; actual sizing always uses the terminal's symbol/tick metadata and account currency.

## Fundamentals and sentiment

Central-bank releases and statistical agencies provide event facts; major publishers provide reported context. A positive headline score is not automatically bullish for EURUSD: a rate rise can strengthen one currency, reflect expectations already priced in, or coincide with deteriorating growth. The headline tool preserves its source and timestamp and labels its lexicon score as a heuristic. It does not execute a trade from sentiment.

Free provider availability is variable. Feed errors must be visible and must not become fabricated news. Reuters, Bloomberg, FT and WSJ require lawful provider access or manually supplied headlines where a suitable free integration is unavailable. Never bypass a paywall or redistribute full articles.

## Primary engineering references

- [MetaTrader WebRequest](https://www.mql5.com/en/docs/network/webrequest): synchronous EA/script requests, URL allowlisting, unavailable in Strategy Tester.
- [MQL4 WebRequest](https://docs.mql4.com/common/webrequest): native MT4 HTTP interface.
- [MT5 OrderSend](https://www.mql5.com/en/docs/trading/ordersend): a true return value is not proof of a fill; inspect execution results.
- [MT5 trade return codes](https://www.mql5.com/en/docs/constants/errorswarnings/enum_trade_return_codes): distinguish filled, placed, rejected and ambiguous outcomes.
- [Federal Reserve feeds](https://www.federalreserve.gov/feeds/feeds.htm) and [ECB feeds](https://www.ecb.europa.eu/home/html/rss.en.html): publisher-maintained provenance.
- [FastAPI documentation](https://fastapi.tiangolo.com/): API framework and testing practices.

The separate repository evidence review records inspected source and licence observations. Inspiration does not imply those repositories validate this bot or share its implementation. Source written for this project is original.
