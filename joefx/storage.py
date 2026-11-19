"""Small transactional SQLite store. No runtime state belongs in source control."""
from contextlib import contextmanager
import json
from pathlib import Path
import secrets
import sqlite3


class Store:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / 'joefx.sqlite3'
        # sqlite3's context manager commits but never closes; close explicitly.
        db = sqlite3.connect(self.path)
        try:
            with db:
                db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)')
            db.execute('PRAGMA journal_mode=WAL')
        finally:
            db.close()
        key_path = self.directory / 'bridge.key'
        try:
            with key_path.open('x', encoding='ascii') as key_file:
                key_file.write(secrets.token_urlsafe(36))
        except FileExistsError:
            pass
        self.bridge_key = key_path.read_text(encoding='ascii').strip()
        if len(self.bridge_key) < 32:
            raise RuntimeError('Invalid bridge key file; refuse startup rather than weaken authentication')

    @contextmanager
    def transaction(self):
        # BEGIN IMMEDIATE also serializes independent processes, not just threads.
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT payload FROM state WHERE id=1').fetchone()
            original = row[0] if row else None
            state = json.loads(original) if row else {}
            yield state
            payload = json.dumps(state, allow_nan=False, separators=(',', ':'))
            # Read-only transactions (every 4-second UI poll) used to rewrite
            # and fsync the whole state blob. Skip the write when unchanged.
            if payload != original:
                db.execute('INSERT INTO state(id,payload) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload', (payload,))
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
