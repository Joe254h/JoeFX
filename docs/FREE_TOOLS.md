# Free tools: what was installed, integrated or rejected (19 November 2026)

Eleven projects were requested. Each was cloned into an isolated folder, read
before anything ran, and — where it is an agent skill — scanned with NVIDIA
SkillSpector (static mode, no LLM) with every HIGH/CRITICAL finding checked by
hand. Nothing here costs money; a few need your own free API keys.

| Project | What it is | Status in JoeFX |
|---------|------------|-----------------|
| [Graphify](https://github.com/Graphify-Labs/graphify) | Codebase → knowledge graph skill + CLI (local tree-sitter, no LLM for code) | **Installed** as `.claude/skills/graphify`; `graphify-out/graph.json` committed |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Searchable UI/UX guideline database skill | **Installed** (`ui-ux-pro-max` only). Its guideline search drove two UI fixes; its dark/landing-page style advice was not adopted |
| [NVIDIA SkillSpector](https://github.com/NVIDIA/skillspector) | Security scanner for agent skills | **Installed** `skill-inspector` skill; used to vet everything below |
| [Kronos](https://github.com/shiyu-coder/Kronos) | Open-weights foundation model for candlestick forecasting (MIT) | **Integrated**: optional forecast + skill check (`joefx/forecast.py`) |
| [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) | Local router over free tiers of many LLM providers (your keys), OpenAI-compatible | **Integrated** as a supported backend for read-only summaries (`joefx/local_llm.py`); run it yourself |
| [TradingAgents](https://github.com/TauricResearch/TradingAgents) | Multi-agent LLM trading framework (equities; needs LLM keys) | **Design reference**: bull/bear/risk-manager roles in the summary prompt. Not installed: stock-ticker focused, and its agents decide trades |
| [ATLAS-GIC](https://github.com/chrisworsey55/atlas-gic) | Self-improving prompt-based trading agents | **Design reference**: "score every recommendation against what happened" became the Kronos skill check. Not installed: rewrites its own prompts against live P/L |
| [Agent Reach](https://github.com/Panniantong/agent-reach) | Lets agents read X/Reddit/YouTube/Xiaohongshu… | **Rejected**: uses an anti-bot-detection browser and auto-copies your Chrome logins to scrape sites behind login (terms-of-service and account-ban risk) |
| [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) | 99 film styles for making videos in code | Not installed: unrelated to trading (static scan: CAUTION, benign) |
| [Craft Anything](https://github.com/storytold/craft-anything) | Inspects and recreates other websites/apps/games | Not installed: unrelated; recreating others' products |
| [GodMode](https://github.com/smol-ai/godmode) | 2023 Electron desktop browser for consumer chat web apps | Not installed: not a Claude Code tool, unmaintained since 2023 |

## Set up on your Windows PC

```powershell
.\setup.ps1 -Development
.\.venv\Scripts\pip install graphifyy==0.9.112            # code graph CLI for the graphify skill
.\.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\pip install -r requirements-forecast.txt  # Kronos; weights download on first forecast
```

SkillSpector (for the `skill-inspector` skill) needs Python 3.12 or 3.13:
`pipx install --python python3.13 git+https://github.com/NVIDIA/skillspector.git`.

### Free LLM summaries

1. Install and start FreeLLMAPI (its README: desktop app or `npx freellmapi`),
   add the free provider keys you sign up for, copy its unified key.
2. Before `start.ps1`:
   ```powershell
   $env:JOEFX_LLM_BASE_URL = "http://127.0.0.1:3001/v1"
   $env:JOEFX_LLM_API_KEY  = "<FreeLLMAPI unified key>"
   ```
3. In the Agent view ask for an "AI summary" or a "bull and bear committee".

Ollama works the same way with `JOEFX_LLM_BASE_URL=http://127.0.0.1:11434/v1`
and `JOEFX_LLM_MODEL=<installed model>` (or the older `JOEFX_OLLAMA_MODEL`).
Prompts sent through FreeLLMAPI reach whichever providers you configured there.

## What was verified here, and what was not

- Graphify built JoeFX's graph (684 nodes, 1,808 edges) locally.
- Kronos: the vendored code ran end to end on CPU with Kronos-mini's exact
  architecture (4,108,032 parameters) and random weights; 16 paths × 24 bars in
  about 6 s. **Trained weights were not tested**: Hugging Face is blocked in this
  build environment. Expected files: `NeoQuasar/Kronos-mini/model.safetensors`
  16,440,776 bytes and `NeoQuasar/Kronos-Tokenizer-2k/model.safetensors`
  15,842,376 bytes. Pin a revision with `JOEFX_KRONOS_REVISION` if you want
  reproducible weights.
- FreeLLMAPI/Ollama: request format and loopback enforcement tested against a
  mocked endpoint; no real provider was called.
- Kronos was pretrained mostly on exchange K-lines (crypto, equities). Its
  usefulness on your broker's FX H1 data is unknown until the skill check says
  it beats "no change" there.
