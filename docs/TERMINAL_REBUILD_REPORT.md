# Instrument terminal rebuild

14 December 2026, Africa/Nairobi.

## What changed

The previous redesign retained a dashboard composition: a large sidebar,
introductory bands, summary cards and separate panels below them. This revision
changes the working structure rather than decorating it.

The main screen is now a linked instrument terminal:

- A 62px burgundy navigation spine keeps the tools available with accessible
  names, native tooltips and visible keyboard focus.
- Market Watch shows the active instrument first, then grouped instrument
  coverage. It has search, a loaded-only filter and explicit import actions.
- The chart occupies the primary canvas near the top of the screen. Its
  historical source, price units, range and replay controls stay adjacent.
- A Decision trail explains Data, Setup, Sizing and Decision from recorded
  state. Native disclosures reveal the evidence. It distinguishes synthetic
  data, a missing evaluation, a hold, a risk veto and paper eligibility.
- A bottom dock switches between Activity, Paper trades, Events and Forecasts.
  It supports Left/Right/Home/End keyboard navigation and one selected panel.
- Paper figures are a compact ledger under the replay controls. Optional
  assumptions and setup instructions live inside disclosures.

The identity uses charcoal text, a burgundy tool spine and selection accent,
muted rules, original SVG controls and bundled IBM Plex typography. Large
rounded dashboard cards and the upper summary band have been removed from
the main workspace. On narrow screens the chart appears before the evidence
inspector and a bounded watchlist.

## Behavior and boundaries

Opening a loaded instrument uses the existing activation API: paper replay
resets and the demo route disarms. The watchlist warns about that consequence,
and keyboard focus returns to the newly selected instrument. Selecting an
instrument without data opens its CSV controls without changing the server's
research state. Unloaded instruments are not given invented prices.

The new Decision trail explains recorded replay results. It neither generates
orders nor introduces a new strategy. Stream connectivity, quote freshness,
historical dataset provenance and demo authority remain separate. No backend,
broker, model or risk-policy calculation was changed for this redesign.

## Evidence and validation

Current checks on Windows / Edge 159.0.4402.55:

| Check | Result |
|---|---|
| Existing browser workflow suite | 18 groups passed |
| Broker observation fixture suite | 11 groups passed, no API mutations |
| New terminal browser suite | 9 groups passed, no API mutations or browser exceptions |
| Real watchlist keyboard activation | Dataset switch, paper reset, disarm and focus retention passed |
| Existing desk presentation check | Passed |
| Research-evidence unit assertions | 8 passed |
| Quote-freshness unit assertions | 7 passed |
| API and hosted-mode regression tests | 25 passed in 9.98 seconds |
| Accessibility | Seven normal and fourteen broker-fixture WCAG-tag axe scans, zero violations |
| Responsive layouts | All seven views at 320, 768, 1024 and 1440px; additional 390x844 terminal review |
| JavaScript syntax and diff whitespace | Passed |
| Multi-tab stream ownership, stop and handover | Passed on a fresh isolated runtime |

The terminal browser test enforces chart prominence at 1440x900: the plot
starts within 250px of the top, is wider than 600px and at least 280px high,
with Market Watch on its left and the inspector on its right. The first pass
caught an undersized plot at this height; the workspace was enlarged and the
geometry check passed.

Fixtures test literal HTML-shaped risk reasons, loading, empty search results,
connection failure, missing datasets and disabled broker permissions. The
existing calendar test was scoped to its intended table because events now
also appear in the dock. Dock selection was added to the forecast test because
that panel is now intentionally tabbed.

The full Python suite from 13 December is historical evidence. This revision
ran the 25 relevant API/hosted regressions; it does not relabel the older
257-test run as a new result. Broker compilation and forward acceptance were
not repeated for these frontend changes.

## References and originality

The layout draws workflow lessons from the official cTrader layout guide,
TradingView's chart workspace and QuantConnect's research results. The
December 13 reference review records the sources. JoeFX's evidence sequence,
coverage-oriented watchlist and visual identity are its own implementation.
No third-party UI code, remote fonts or new dependencies were added.

## Review and operation

See `DESIGN.md` for the design contract and `BROWSER_QA.md` for reproducible
commands. CI now includes the new terminal, watchlist and evidence tests.
Source and screenshots are on the existing draft review branch. A clean local
preview uses labelled synthetic data and simulated capital; it is not a broker
connection or a return claim.

Browser ZIP saving remains blocked by this environment. Authenticated HTTP
integration ZIP contents and truthful UI error handling passed, as before.
Real broker history, MT4 compilation, broker demo acceptance and model/strategy
validation remain separate requirements. Automated accessibility scans do not
replace a full accessibility audit.

The handover preview contains 30 labelled synthetic datasets and $50 simulated capital. It is deliberately separate from test records, credentials and broker accounts. The accompanying design evidence record passes the frontend-design-direction evidence checker; that checker validates completeness, not subjective design quality.
