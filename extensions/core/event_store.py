"""Local append-only event/prediction log: SQLite + Fernet-encrypted payloads + SHA-256 hash chain.

Separate DB file (default data/extensions/events.db); never touches existing databases.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid
from pathlib import Path

from cryptography.fernet import Fernet

GENESIS = "0" * 64


class EventStore:
    def __init__(self, path: str | Path, key: bytes):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._f = Fernet(key)
        self.db = sqlite3.connect(str(self.path))
        self.db.execute("""CREATE TABLE IF NOT EXISTS events(
            seq INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT UNIQUE NOT NULL,
            patient_id TEXT NOT NULL, kind TEXT NOT NULL, ts REAL NOT NULL,
            payload BLOB NOT NULL, prev_hash TEXT NOT NULL, hash TEXT NOT NULL)""")
        self.db.commit()

    @staticmethod
    def new_key() -> bytes:
        return Fernet.generate_key()

    @staticmethod
    def _digest(prev: str, event_id: str, patient_id: str, kind: str, ts: float, payload: bytes) -> str:
        h = hashlib.sha256()
        for part in (prev, event_id, patient_id, kind, repr(ts)):
            h.update(part.encode() + b"\x1f")
        h.update(payload)
        return h.hexdigest()

    def _last_hash(self) -> str:
        r = self.db.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        return r[0] if r else GENESIS

    def append(self, patient_id: str, kind: str, data: dict, event_id: str | None = None,
               ts: float | None = None) -> str:
        """Idempotent: re-appending an existing event_id is a no-op returning that id."""
        event_id = event_id or str(uuid.uuid4())
        if self.db.execute("SELECT 1 FROM events WHERE event_id=?", (event_id,)).fetchone():
            return event_id
        ts = time.time() if ts is None else ts
        payload = self._f.encrypt(json.dumps(data, sort_keys=True).encode())
        prev = self._last_hash()
        h = self._digest(prev, event_id, patient_id, kind, ts, payload)
        self.db.execute("INSERT INTO events(event_id,patient_id,kind,ts,payload,prev_hash,hash) VALUES(?,?,?,?,?,?,?)",
                        (event_id, patient_id, kind, ts, payload, prev, h))
        self.db.commit()
        return event_id

    def events(self, patient_id: str, kind: str | None = None) -> list[dict]:
        """Patient-isolated read: always filtered by patient_id."""
        q, a = "SELECT event_id,kind,ts,payload FROM events WHERE patient_id=?", [patient_id]
        if kind:
            q += " AND kind=?"
            a.append(kind)
        rows = self.db.execute(q + " ORDER BY seq", a).fetchall()
        return [{"event_id": e, "kind": k, "ts": t, "data": json.loads(self._f.decrypt(p))} for e, k, t, p in rows]

    def verify_chain(self) -> bool:
        prev = GENESIS
        for e, pid, k, t, p, ph, h in self.db.execute(
                "SELECT event_id,patient_id,kind,ts,payload,prev_hash,hash FROM events ORDER BY seq"):
            if ph != prev or self._digest(prev, e, pid, k, t, p) != h:
                return False
            prev = h
        return True

    def close(self) -> None:
        self.db.close()
