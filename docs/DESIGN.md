# JoeFX research desk design

Updated 13 December 2026. This direction supersedes the original dark-canvas proposal.

## Audience and task

An operator needs to distinguish research history, simulated cash, terminal observations and demo execution permissions while comparing a strategy. The chart and its evidence are the primary content. Navigation, source and freshness should be legible without searching through settings.

## Visual system

- Workspace: cool slate `#edf1f6`; analytical surfaces: white `#ffffff`.
- Primary text and actions: navy `#182b43`; supporting text: `#53647b`.
- Active navigation and stream connection: blue `#285cc4`.
- Gains and accepted states: green; losses and blocked states: red. The emergency stop retains its dedicated danger role. Status also has text, so color is never the only explanation.
- Typography: bundled IBM Plex Sans for the interface and figures, IBM Plex Mono for exact prices, time and tabular evidence. No remote fonts or paid UI kit.
- A 196px navigation rail, a compact masthead and a single dark event tape frame the white research surfaces. Small radii distinguish controls from larger panels. No gradients, decorative shadows or automatic entrance animation.

```text
Brand / workspace                       Stream / server / emergency stop
Terminal quote observation              Actual stream events
Navigation | Page title                         Dataset provenance
           | Active research / broker quote age / manage data
           | Paper equity / risk budget / replay / exposure
           | Historical price chart             Decision context
           | Optional forecast and baseline evaluation
           | Recorded activity
```

The previous all-white sheet did not sufficiently separate navigation, research context and results. The revised system uses workspace depth and alignment rather than decorative graphics. The compact figures remain a single strip rather than four oversized independent cards. The research chart is the strongest visual element.

## Data and interaction

The page shows active instrument, H1 timeframe, bar count, source and final dataset timestamp. Historical candles remain historical when the application stream is connected. The stream label says **Streaming**, not a claim that the price chart is live.

The quote summary distinguishes not connected, recent quote, stale quote and an unverified timestamp. Freshness updates locally each second while visible, respects a stricter configured limit and never exceeds the native 15-second ceiling. This is a browser observation; server risk checks remain authoritative. The UTC clock is a quiet time element, not a constantly announced live region.

Manage research data opens the real Strategy lab. All existing import, replay, scanner, backtest, risk and integration controls retain their actual handlers. No invented market activity, confidence score or profit figure is introduced. Empty optional forecast charts collapse; setup commands sit inside a disclosure instead of occupying the main message.

On smaller screens the rail becomes a scrollable navigation row, analytical columns stack, tables scroll inside their labelled regions and controls remain keyboard accessible. Focus outlines and reduced-motion preferences remain supported. Source text is rendered literally.

## Verification

Test all seven views at 320, 768, 1024 and 1440px. Use the existing browser workflow suite, the read-only broker fixtures and the desk freshness checks. Inspect actual screenshots after automated checks; axe scans cover only automated accessibility rules, not a complete accessibility audit. Current evidence and remaining limits are in DECEMBER_REPORT.md.
