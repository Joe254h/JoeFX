"""Vercel entrypoint: JoeFX as a hosted, research-only demo.

Run JoeFX on your own computer with ``python -m joefx`` (loopback only). This
module exists for Vercel's FastAPI runtime, which imports ``app`` from it.

Hosted mode has no terminal bridge, no demo arming, no paper automation and no
live stream (see HOSTED_REFUSED in joefx/app.py). State lives in the
instance's temporary directory and resets whenever Vercel starts a new
instance. The app has no login of its own: keep Vercel Deployment Protection on.
"""
import os
from pathlib import Path
import tempfile

from joefx.app import create_app

app = create_app(os.environ.get('JOEFX_DATA_DIR') or Path(tempfile.gettempdir()) / 'joefx', hosted=True)
