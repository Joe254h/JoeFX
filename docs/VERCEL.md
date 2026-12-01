# Hosted research demo on Vercel

The repository is linked to a Vercel project, which deploys every push. Before
`main.py` existed every deployment failed (`FASTAPI_ENTRYPOINT_NOT_FOUND`: the
only "app" Vercel could find was a test fixture), and the local app would have
refused Vercel's host names anyway.

`main.py` now builds `create_app(hosted=True)`. Hosted mode is entered only
from that file, never from an environment variable, so `python -m joefx` on
your computer behaves exactly as before.

## What the hosted demo does

| Works | Refused with 403 (`HOSTED_REFUSED` in `joefx/app.py`) |
|---|---|
| Watchlist (all 30 instruments, filled with labelled synthetic samples at each new instance), charts, position size, Strategy lab backtests, Scanner, CSV import, paper replay **Step**, agent tools, news and calendar, risk settings, Emergency stop, export | Terminal bridge (`/api/bridge/*`), bridge key, demo arming/disarming and the MQL download (`/api/integration/*`), "use terminal history", paper automation, the live event stream |

The other differences:
- **No background automation loop.** The page polls every 15 s instead of
  streaming, so a serverless function is never held open.
- **Temporary state.** It is stored in the instance's temp directory and
  resets whenever Vercel starts a new instance. Your local `.runtime` data is
  never uploaded.
- **Origin check instead of loopback rules.** Requests must come from the same
  origin; a link opened from another site may load the page, never the API.
  The session cookie is `Secure`.
- **No Kronos.** PyTorch isn't installed there, so Kronos reports "not
  installed". Local LLM summaries need a model on your own computer.

`.vercelignore` ships only `main.py`, `requirements.txt` and `joefx/`.

## Access

The app has **no login of its own**. Keep Vercel **Deployment Protection**
(Vercel Authentication) on, so only members of your Vercel team can open
deployments. Treat any "share link" Vercel creates as public for its lifetime.

This project's protection covers "all deployments except custom domains". **Do
not attach a custom domain** unless protection is extended to it: a custom
domain would serve this app, which has no login, to anyone.

## Which link

- Each push to a branch gets a preview URL plus a stable branch URL of the form
  `<project>-git-<branch>-<team>.vercel.app`.
- The production URL (`<project>-<team>.vercel.app`) serves `main`. PR #2
  (merged 20 Nov) brought `main.py` to `main`, so production serves the hosted
  demo too; later branch work appears there only after it is merged.

## Why trading stays on your computer

Vercel functions are short-lived and stateless, and they cannot reach a
MetaTrader terminal on your PC. The demo route, the bridge key and automation
therefore exist only in the local app. See [DEPLOYMENT.md](DEPLOYMENT.md) and
[REAL_MONEY_READINESS.md](REAL_MONEY_READINESS.md).
