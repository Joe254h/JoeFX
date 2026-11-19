# JoeFX interface direction

An original trading workbench: a quiet charcoal canvas, compact navigation rail, warm off-white typography, teal market traces, amber risk signals, and clear red stop controls. Use system fonts, tabular money, thin borders, generous space around the chart, and aligned dense tables. No external fonts, trackers, CDNs, or paid UI kits.

Reference principles, not copied layouts/assets: [TradingView Lightweight Charts](https://tradingview.github.io/lightweight-charts/) for legible time/price scales and crosshair context; [Grafana OSS](https://grafana.com/oss/grafana/) for operational status and traceability. The application uses its own SVG chart implementation, not either product's source or branding.

At wide sizes the chart and decision context share the main workspace. At 768px the navigation collapses and sections stack; at 320px forms remain usable without page overflow. Tables scroll within their own region. Explicit labels accompany every state/color. Respect reduced motion and visible keyboard focus. Never label sample data live, or present a heuristic headline score as a forecast.

A successful workflow is: inspect provenance and risk budget, test a strategy with visible costs, review the agent's tool trace, optionally import broker data, then connect an observation-only terminal. Demo arming is a separate, explicit operator action. The interface shows an honest disconnected or unvalidated state until evidence exists.

## Screen contract (continued 19 November 2026)

The primary screen is an operational workbench, not a marketing landing page. A narrow desktop rail identifies JoeFX and contains Overview, Strategy lab, News & events, Agent, Risk & ledger, and Integrations. A compact top bar shows local server status, selected instrument, terminal observation state and an always-available stop. Use a gold accent for XAUUSD identification while retaining teal for market traces; gains/losses also have signed text.

Overview: four compact figures (paper equity, nominal risk budget, replay progress, open paper exposure), a large labelled price chart, a decision/context column and a recent activity table. Chart context must distinguish the full research dataset from the replay cursor. Price precision and units come from the selected instrument/spec. Display a visible synthetic/CSV/terminal provenance label with the dataset date. No invented prices, profits, confidence scores or connection states.

Strategy lab: a real symbol-aware cost form, strategy selection, sample/CSV/terminal import controls, labelled equity curve, trade metrics, holdout/forward windows and explicit assumptions. EURUSD uses pip inputs; XAUUSD uses USD/oz price costs. Changing instrument or candidate starts a separate paper experiment. No action claims to fund an account.

News: source status and refresh time, searchable/filterable headline list with safe publisher links, headline analysis form, official-calendar references and event import with provenance. Agent: a concise prompt composer, useful example commands and expandable actual tool traces. Risk/ledger: editable server policy with units, paper controls, order intent/audit tables and readiness evidence. Integrations: complete source ZIP downloads, one active route, platform-specific setup, masked local bridge key and explicit demo identity/arm controls. The default disconnected state should be useful, not a broken-looking panel.

Use labelled fields and status messages, keyboard-visible focus, native form validation, loading/disabled states and a retryable error surface. Render external text using textContent. Do not replace a form while a user is typing during background polling. Keep refreshes quiet for assistive technology. Poll state only while the page is visible and avoid automatic mutation retries after uncertain network outcomes.

Test every primary view at 320, 768, 1024 and 1440 pixels, with no body overflow; tables can scroll within their own regions. Chart SVG dimensions must follow the actual container so mobile labels remain readable. Support keyboard chart zoom/range controls and a textual latest-price summary. Respect reduced motion. External fonts/assets, decorative heroes, purple gradients and uniformly oversized card grids are out of scope.
