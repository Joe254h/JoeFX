"""Small transactional SQLite store. No runtime state belongs in source control."""
from contextlib import contextmanager
import json
import logging
from pathlib import Path
import secrets
import sqlite3
import threading


logger = logging.getLogger('joefx.storage')


class Store:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        # Called with the new revision after each committed state change; the
        # service uses it to stream a 'state' event to connected browsers.
        self.on_commit = None
        self.revision = 0
        self._revision_lock = threading.Lock()
        self.path = self.directory / 'joefx.sqlite3'
        # sqlite3's context manager commits but never closes; close explicitly.
        db = sqlite3.connect(self.path)
        try:
            with db:
                db.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)')
                # One research dataset per canonical instrument for the scanner.
                # Kept out of the state blob so polls do not carry 30 datasets.
                db.execute('CREATE TABLE IF NOT EXISTS datasets (symbol TEXT PRIMARY KEY, kind TEXT NOT NULL, '
                           'label TEXT NOT NULL, bars INTEGER NOT NULL, last_time TEXT NOT NULL, '
                           'updated_at TEXT NOT NULL, payload TEXT NOT NULL)')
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

    def save_dataset(self, market):
        """Upsert a market dataset ({symbol, spec, spec_basis, candles, source})."""
        source = market['source']
        row = (market['symbol'], source['kind'], source['label'][:200], len(market['candles']),
               market['candles'][-1]['time'], source.get('updated_at', ''),
               json.dumps(market, allow_nan=False, separators=(',', ':')))
        db = sqlite3.connect(self.path, timeout=10)
        try:
            with db:
                db.execute('INSERT INTO datasets(symbol,kind,label,bars,last_time,updated_at,payload) VALUES(?,?,?,?,?,?,?) '
                           'ON CONFLICT(symbol) DO UPDATE SET kind=excluded.kind,label=excluded.label,bars=excluded.bars,'
                           'last_time=excluded.last_time,updated_at=excluded.updated_at,payload=excluded.payload', row)
        finally:
            db.close()

    def dataset_index(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            rows = db.execute('SELECT symbol,kind,label,bars,last_time,updated_at FROM datasets ORDER BY symbol').fetchall()
        finally:
            db.close()
        return [dict(zip(('symbol', 'kind', 'label', 'bars', 'last_time', 'updated_at'), row)) for row in rows]

    def load_datasets(self, symbols=None):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            if symbols is None:
                rows = db.execute('SELECT payload FROM datasets ORDER BY symbol').fetchall()
            else:
                wanted = sorted(symbols)
                rows = db.execute(f'SELECT payload FROM datasets WHERE symbol IN ({",".join("?" * len(wanted))}) ORDER BY symbol',
                                  wanted).fetchall() if wanted else []
        finally:
            db.close()
        return [json.loads(payload) for (payload,) in rows]

    def read(self):
        """Committed state without the write lock.

        WAL mode lets readers proceed while a writer holds the lock, so read-only
        paths (UI polls, scans) never queue behind slow writes or block them.
        Callers must not write the returned dict back; use transaction().
        """
        db = sqlite3.connect(self.path, timeout=10)
        try:
            row = db.execute('SELECT payload FROM state WHERE id=1').fetchone()
        finally:
            db.close()
        return json.loads(row[0]) if row else {}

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
            changed = payload != original
            if changed:
                db.execute('INSERT INTO state(id,payload) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload', (payload,))
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        if changed:
            self._notify_commit()

    def _notify_commit(self):
        """Tell listeners about a committed change. Never fails the write.

        Runs after commit and outside the transaction: a broken listener must
        not turn a recorded write (for example a broker acknowledgement) into
        an error the caller would treat as 'not recorded'.
        """
        with self._revision_lock:
            self.revision += 1
            revision = self.revision
        if self.on_commit:
            try:
                self.on_commit(revision)
            except Exception:
                logger.exception('Commit notification failed; the write itself succeeded')
