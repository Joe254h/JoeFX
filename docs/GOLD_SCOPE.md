# Gold extension — 19 November 2026

The user asked to continue the complete local application and add gold. Preserve all previously reviewed controls. Both EURUSD and ordinary spot-gold XAUUSD (with recognized broker suffixes) are supported on H1. XAUUSD247 is a distinct product and is excluded until separately tested. One active account/terminal route remains the scope.

## Instrument-aware calculations

- Shared risk and P/L use price difference / tick_size * tick_value * lots, in account currency. Never apply EURUSD's 100,000 contract or 0.0001 pip convention to gold.
- Persist market.symbol and market.spec. Reference profiles are labelled illustrative; a terminal import carries the actual SymbolSpec. USD demo execution only. Native MT5 also verifies monetary loss with OrderCalcProfit. MT4 uses supported deposit-currency tick metadata.
- EURUSD's existing API pip-cost fields remain backward compatible. Gold costs use explicit `spread_price` / `slippage_price` in USD per ounce; reject ambiguous gold pip overrides. Gold reference defaults: spread_price .40, slippage_price .05 per leg, commission_per_lot 7 USD round trip. These are research assumptions, not HFM prices.
- Gold reference metadata: tick_size .01, tick_value 1 USD per lot, volume_min/step .01, illustrative margin_per_lot 1500. This represents a 100-ounce lot and an intentionally declared static reference margin; actual terminal metadata takes precedence.
- Gold's observed-spread cap is a separate RiskPolicy.gold_max_spread_price (default .60 USD/oz), not the forex 25-point cap. Native uses the same price-based cap and an explicit .05-price slippage reserve per leg. Neither reserve nor stop guarantees maximum loss across gaps.
- Sample data, CSV imports, paper replay, historical tests, agent comparisons and terminal research imports all preserve selected symbol/spec. Changing instrument resets the paper experiment and disarms execution. No user balance is changed.

## API/UI additions

- POST `/api/market/sample` {symbol:'EURUSD'|'XAUUSD'} loads an explicitly synthetic sample, resets research/paper state and disarms. Samples never masquerade as live market data.
- POST `/api/market/import` accepts either canonical symbol and optional validated spec. POST `/api/market/use-terminal` accepts either supported broker symbol, retaining actual spec and provenance.
- GET `/api/state` adds instrument_options; market.spec provides reference/actual contract metadata. The strategy lab and paper ledger use that spec.
- POST `/api/backtest` supports symbol/spec (where appropriate) and explicit price-cost fields. Results identify symbol, price units, tick value and all cost/margin assumptions. Preserve the existing EURUSD tests and API behavior.
- News can identify XAU/gold relevance; gold event blackouts use relevant USD scheduled events. Sentiment remains descriptive with no order authority.

## Remaining native completion

The prior native implementation stopped at a usage limit. Inspect its files and tests; retain the good work. Complete the already-authorized correction: `execution_enabled:false` snapshots disarm an armed route and audit the reason. Preserve loss latches and unresolved intents. Finish source documentation, strict protocol tests, actual clean MT5 compilation and fresh native review. MT4 compilation remains unavailable until a suitable compiler exists; never claim it passed.

## Primary source checked

[HFM international XAUUSD product specification](https://www.hfm.com/int/en/trading-instruments/single-product?symbol=XAUUSD), checked 19 November 2026, lists 100 ounces per Pro lot, minimum .01 lot, .01 minimum price increment and 1 USD tick value per lot. HFM's Cent column differs. This is an international reference, not independent confirmation of Kenyan account terms; query the user's terminal for actual conditions. [MetaQuotes OrderCalcProfit](https://www.mql5.com/en/docs/trading/ordercalcprofit) returns the estimate in account currency.

At a 100-ounce lot, .01 lot is one ounce: a $5 adverse gold move corresponds to roughly $5 before costs. A $50 paper balance's .5% nominal budget is $.25, so many entries must be skipped. Do not loosen limits to force trades.
