# Dependency and research notices

JoeFX's application and MQL source is original and MIT licensed. The source archive does not bundle Python environments, dependency wheels, upstream trading engines or copied third-party UI assets. Dependencies installed through setup retain their own licences; inspect their distributions before redistributing them.

Direct runtime/test packages verified in the isolated development environment:

| Package | Version | Distribution licence metadata |
|---|---|---|
| FastAPI | 0.162.2 | MIT |
| Starlette | 1.10.0 | BSD-3-Clause |
| Uvicorn | 0.52.4 | BSD-3-Clause |
| Pydantic | 2.13.4 | MIT |
| HTTPX | 0.28.1 | BSD-3-Clause |
| AnyIO | 4.16.0 | MIT |
| pytest | 9.1.1 | MIT |

`constraints.txt` also records the transitive versions used in testing. This table is not an exhaustive legal audit. Browser development checks use Playwright when installed; it is not needed to operate the web application.

Browser-check dependencies verified on 19 November 2026: Playwright 1.62.1 (Apache-2.0) and axe-core 4.11.0 (MPL-2.0). They are development dependencies, installed separately; their code is not bundled into the production web UI or source handover archive. The web UI uses original HTML/CSS/JavaScript/SVG without a production JavaScript package dependency. It bundles the IBM Plex Sans (400/500/600) and IBM Plex Mono (400/500) Latin WOFF2 fonts, Copyright 2019 IBM Corp., under the SIL Open Font License 1.1 (`joefx/static/fonts/OFL.txt`), obtained from the @fontsource/ibm-plex-sans 5.2.8 and @fontsource/ibm-plex-mono 5.2.7 packages and served locally (no font CDN).

Vendored source: `joefx/vendor/kronos` contains Kronos model code (MIT, Copyright (c) 2025 ShiYu, https://github.com/shiyu-coder/Kronos at commit 67b630e) with small import/compatibility changes listed in its `__init__.py`; its LICENSE is alongside. Kronos weights are not bundled; they download from Hugging Face (NeoQuasar, MIT). `.claude/skills` contains Graphify's skill file (Apache-2.0, with LICENSE and NOTICE), the ui-ux-pro-max skill (MIT) and SkillSpector's skill-inspector (Apache-2.0); provenance and changes are in `.claude/skills/README.md`.

MetaTrader and MetaEditor are separate proprietary applications supplied by their vendors. No terminal installer, compiler or standard-library source is included here. A compiled JoeFX EX5 is built from the accompanying original MQ5/MQH files, not from an upstream paid EA.

Repository links in the research documents are evidence and architecture references. Their individual licences (including copyleft and unlicensed repositories) do not become JoeFX's licence; no source from those projects was incorporated into this implementation. Public news headlines and external publisher links remain subject to their publishers' rights and terms. This app stores metadata/headlines for the local operator and does not bypass paywalls or bundle full news articles.

Optional December adapter: the official MCP Python SDK 2.3.0 (MIT) is installed separately through requirements-mcp.txt. Its source and transitive dependencies are not vendored. The new JoeFX validation skill, MCP adapter and SVG navigation icons are original project code. SkillSpector 2.13.8 is a development review tool installed in a separate private environment; it is not an application dependency.
