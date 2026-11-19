"""Vendored Kronos model code (MIT, (c) 2025 ShiYu): https://github.com/shiyu-coder/Kronos

Pinned at commit 67b630e67f6a18c9e9be918d9b4337c960db1e9a; files model/kronos.py and model/module.py.
JoeFX changes: removed the import-time `sys.path.append("../")`, made the
`model.module` import package-relative, made tqdm optional, and used
`Series.dt.day_of_week` (identical values; `.dt.weekday` is deprecated in pandas 3). Weights are
not vendored; they download from Hugging Face (NeoQuasar/*) on first use.
"""
from .kronos import Kronos, KronosPredictor, KronosTokenizer

__all__ = ['Kronos', 'KronosPredictor', 'KronosTokenizer']
