# Architecture and operating boundaries

```mermaid
flowchart LR
  UI[Local web workbench] --> API[Local authenticated API]
  API --> Agent[Bounded research supervisor]
  Agent --> Lab[Indicators and cost-aware replay]
  Agent --> News[Read-only news and event tools]
  API --> Risk[Deterministic risk vetoes]
  Risk --> Ledger[Durable intent ledger]
  Ledger --> EA[MT4 or MT5 demo EA]
  EA --> Broker[Broker demo server]
  Broker --> EA
  EA --> Reconcile[Snapshots and execution reconciliation]
  Reconcile --> Ledger
  API --> DB[(Local SQLite state)]
```

The agent can inspect data, compare fixed strategies, summarize news and explain decisions. It cannot invent a new execution tool, alter risk limits from a headline, install generated trading code, or arm a broker account through chat. The optional local language model has read-only summarization authority. Core functions operate without a model or paid service.

The web API authenticates the local browser with a session cookie and CSRF token. A separate bridge key identifies terminal requests. Nothing requires broker login details in the web UI. The terminal is the only component that owns the broker session. The first release refuses real-account entry commands in both the server and the EA.

An execution intent is saved before dispatch. If an acknowledgement is lost, the result is uncertain; the system does not assume failure and retry. Account snapshots and broker history resolve recognized intent comments. Unknown exposure blocks further entries. The key account identity includes platform, broker server and login, because two servers may reuse login numbers.

The risk engine checks executable bid/ask, actual tick value in account currency, stop distance, volume step/minimum, margin, existing exposure and equity-based loss limits. Fees and adverse slippage need an additional reserve. Stops cannot guarantee maximum loss during gaps or execution failures. Kill switches stop new entries; this release does not close manual positions on the operator's behalf.

Equity baselines begin at the first observed snapshot and persist across restarts. A UTC day's baseline is its first observed equity, not a reconstructed broker-day opening equity from before the application existed. Losses, cash transfers and floating exposure before observation are not independently reconstructed. Use a dedicated demo account and inspect the displayed baseline. Cash-flow-aware accounting and complete broker-day reconciliation remain additional live-release work.

Paper replay is a separate environment. Its cash, timestamps and source are labelled as simulated. Backtests use declared reference EURUSD assumptions and preserve a chronological reporting split. Repeatedly inspecting a holdout makes it unsuitable as an untouched final validation set.

The database and bridge key are local runtime data, excluded from Git and the source archive. The running app's local-user trust model is suitable for an individually controlled PC, not a hosted multi-user service. A domain deployment requires a separately reviewed authenticated gateway; see DEPLOYMENT.md.
