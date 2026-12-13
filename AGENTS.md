# JoeFX contributor instructions

Read `CLAUDE.md` for project architecture and authority boundaries. Read
`docs/TOOLING.md` for the selected skills, tools and connection status.
The same constraints apply to Codex and other coding assistants.

- Keep real-account orders unavailable. Research tools, models, stream events
  and MCP tools cannot arm a terminal, create intents, write risk policy or
  clear loss latches. Broker demo acceptance is an operator activity.
- Use the existing Graphify graph to trace changes. Use the project
  `joefx-validation` skill for research, risk and native bridge changes.
- Keep new assistant output allowlisted in `joefx/research_context.py`.
  Never forward raw application state, account identities or bridge keys.
- Follow the UX rules in the vetted `ui-ux-pro-max` skill and the direction in
  `docs/DESIGN.md`. Live connection status must remain distinct from dataset
  provenance. Never animate invented prices or fabricate activity.
- Use isolated runtime directories for tests. On Windows, create `.runtime`
  before using `pytest --basetemp=.runtime/<unique-name>` if system temp is
  inaccessible. Do not run browser mutation suites on a broker-connected app.
- Inspect new third-party tools with the project `skill-inspector` workflow.
  Keep optional MCP and tooling dependencies outside runtime requirements.
- Update documentation, validation evidence and the code graph when changing
  behavior. Do not relabel an old test report as a current successful check.
