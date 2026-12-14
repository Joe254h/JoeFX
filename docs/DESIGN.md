# JoeFX instrument terminal

Updated 14 December 2026. This replaces the December 13 dashboard composition.

## Product contract

The operator should identify the active instrument, dataset provenance, recorded setup and sizing veto in one desktop viewport. The application is an H1 research terminal. The primary action is to inspect a dataset and step paper replay; a displayed setup never grants broker order authority.

Targets: 1440x900 desktop and 390x844 mobile, with regression layouts at 320, 768, 1024 and 1440px. At desktop, the price chart must begin within 250px of the top, exceed 600px in width and have at least 280px of plot height. Market Watch sits left of it, and the decision inspector sits right. These are tested in browser_terminal.cjs.

## Direction and identity

A narrow burgundy tool spine, white analytical canvas, charcoal type, muted rules and a linked evidence sequence replace the previous large sidebar, summary-card band and stacked chart panels. Bundled IBM Plex Sans and Mono remain; no fonts, icons or UI framework were downloaded.

| Role | Value |
|---|---|
| Tool spine | #542738 |
| Active selection and brand | #763b4e |
| Analytical surface | #ffffff |
| Workspace | #f7f8fa |
| Primary text | #27262c |
| Secondary text | #62616c |
| Rules | #dddde3 |

Green/red describe price direction and accepted/blocked states. The emergency stop retains its dedicated red treatment. Color always has a text counterpart. The EMA series use distinct charcoal and ochre strokes.

```text
JoeFX / Instrument research terminal                    Connection / emergency stop
Actual quote / stream notifications
--------------------------------------------------------------------------
Tool | Market Watch | Historical H1 chart                 | Decision trail
spine| Active pair  | Compact instrument / range controls | Data
     | Dataset rows | Chart canvas                        | Setup
     | Source/bars  | Replay controls                     | Sizing
     | Quote state | Compact paper ledger figures        | Decision
--------------------------------------------------------------------------
     | Activity / Paper trades / Events / Forecasts
     | One selected research panel
--------------------------------------------------------------------------
     | Scope and state refresh timestamp
```

## Observations behind the choices

The official cTrader layout guide separates Market Watch, charts, symbol context and activity. TradingView's published illustration gives the chart nearly all of the working surface. QuantConnect's result documentation connects charts with trades, logs and evaluation evidence. The December 13 reference review records the sources. These are workflow references; JoeFX does not copy their branding or claim their capabilities.

JoeFX's own distinguishing element is the **Decision trail**: Data, Setup, Sizing and Decision. Its four stages expose recorded evidence through native disclosure controls. Synthetic input, missing evaluation, a hold, a minimum-lot veto, paper eligibility and a latched stop have distinct truthful states. It never invents confidence or a trade recommendation.

## Interaction

Market Watch shows all registered instruments with actual loaded-source and bar coverage. It does not display made-up prices for unloaded instruments. The active instrument is pinned. Search and a loaded-only filter support quick selection. Opening another loaded dataset uses the existing API and clearly resets paper replay/disarms demo; keyboard focus returns to the selected row. An unloaded instrument opens CSV import controls without making an API mutation.

The bottom dock contains Activity, Paper trades, Events and Forecasts. It has proper tab/tabpanel relationships, one selected tab and roving keyboard focus with Left/Right/Home/End. The forecast chart redraws when exposed. Empty ledgers and missing calendar coverage remain explicit. Indicator assumptions and optional-model setup sit inside disclosures.

The narrow layout puts the chart first, then the decision inspector and a bounded scrollable watchlist. Native focus, text labels, reduced motion and horizontally scrollable table regions remain available. Broker connection, quote freshness and historical source remain separate.

## Content states

- Loading: stable loading surface until state arrives; no invented prices.
- Empty: searchable watchlist has a clear no-results state and recovery through clearing the query/filter.
- Error: failed state reads expose the real Retry connection control.
- Partial: research remains useful with missing datasets and a disconnected terminal.
- Success: imported/activated research displays the actual instrument, reset paper state and an explicit confirmation.
- Permission: disconnected demo arming remains disabled; no new authority route was added.

## Validation

browser_terminal.cjs tests geometry, pinned selection, filtering, dock keyboard behavior, literal risk reasons, empty/loading/error states, partial data and permission controls with browser-only fixtures and no POSTs. browser_watch.cjs tests actual keyboard dataset activation against isolated local data. browser_smoke.cjs and its observation mode verify the broader workflows and WCAG-tag rules. The final evidence record and screenshots accompany TERMINAL_REBUILD_REPORT.md.
