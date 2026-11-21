"""Independent, expiring browser sessions. Only token digests reach disk."""
import hashlib
import secrets
import sqlite3
import time
from contextlib import contextmanager

from . import accounts
from .server_mode import SESSION_SECONDS


@contextmanager
def connection():
    root = accounts.ROOT_DATA_DIR
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / 'sessions.sqlite3', timeout=15)
    try:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('CREATE TABLE IF NOT EXISTS sessions (digest TEXT PRIMARY KEY, account_id TEXT NOT NULL, expires REAL NOT NULL, created REAL NOT NULL)')
        with db:
            yield db
    finally:
        db.close()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create(identity):
    token = secrets.token_urlsafe(48)
    now = time.time()
    with connection() as db:
        db.execute('DELETE FROM sessions WHERE expires <= ?', (now,))
        # Bound abandoned browser sessions without invalidating normal concurrent use.
        db.execute('DELETE FROM sessions WHERE digest IN (SELECT digest FROM sessions WHERE account_id=? ORDER BY created DESC LIMIT -1 OFFSET 19)', (identity,))
        db.execute('INSERT INTO sessions VALUES (?,?,?,?)', (digest(token), identity, now + SESSION_SECONDS, now))
    return token


def authenticate(token):
    if not token or len(token) > 256:
        return None
    with connection() as db:
        row = db.execute('SELECT account_id FROM sessions WHERE digest=? AND expires>?', (digest(token), time.time())).fetchone()
    return accounts.get_account(row[0]) if row else None


def revoke(token):
    if token:
        with connection() as db:
            db.execute('DELETE FROM sessions WHERE digest=?', (digest(token),))
