# Vendored Claude Code skills

Project-scoped skills that load when Claude Code opens this repository. Each was
cloned at a pinned commit, scanned with NVIDIA SkillSpector 2.12.0
(`skillspector scan <dir> --no-llm`), and the source behind every HIGH/CRITICAL
finding was read before approval. Re-vet before updating: use the
`skill-inspector` skill.

| Skill | Source @ commit | Licence | Static verdict | Review result |
|-------|-----------------|---------|----------------|---------------|
| `graphify` | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) @ `340268a` (`graphify/skill.md`) | Apache-2.0 (LICENSE, NOTICE) | DO_NOT_INSTALL | **Approved.** All HIGH findings were `rm -f` of its own cache files under `graphify-out/`. Needs the CLI: `pip install graphifyy==0.9.112` (PyPI package verified to point at this repo). Code graphs are built locally with no LLM. |
| `ui-ux-pro-max` | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) @ `2de1134` (`.claude/skills/ui-ux-pro-max`) | MIT | DO_NOT_INSTALL (risk 100) | **Approved.** HIGH findings were keyword matches in design-guideline CSV rows ("password", `dangerouslySetInnerHTML` as don'ts) and a test copying `os.environ`; no invisible/encoded text; scripts only read local CSVs (no network, no subprocess). Local changes: removed `scripts/tests`; rewrote `${CLAUDE_PLUGIN_ROOT}/.claude/skills/ui-ux-pro-max/` paths to repo-relative `.claude/skills/ui-ux-pro-max/`. |
| `skill-inspector` | [NVIDIA/SkillSpector](https://github.com/NVIDIA/skillspector) @ `4e415c1` (`skills/skill-inspector`) | Apache-2.0 | — | **Approved.** Wraps the SkillSpector CLI with a read-only review workflow. Needs `skillspector` installed (Python 3.12/3.13). |

## Reviewed and not installed

| Project | Why not |
|---------|---------|
| ui-ux-pro-max sibling skills `design`, `brand` | `design` sends `GEMINI_API_KEY`, `ATLASCLOUD_API_KEY`, `MUAPI_API_KEY`, `UBERLLM_API_KEY` to third-party image APIs; not needed here. |
| [Panniantong/agent-reach](https://github.com/Panniantong/agent-reach) | Static scan clean, semantic review rejected: drives an anti-bot-detection browser and auto-copies the user's Chrome site logins to scrape platforms behind login (terms-of-service and account risk). |
| [lemomo-ai/lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) | CAUTION (benign `rm -rf` of its own venv); a filmmaking toolkit unrelated to trading research. |
| [storytold/craft-anything](https://github.com/storytold/craft-anything) | Recreates other people's websites/apps/games; large Rust app; unrelated. |
| [smol-ai/godmode](https://github.com/smol-ai/godmode) | 2023 Electron desktop browser for consumer chat web apps; not a Claude Code tool. |
