"""SHA-256 hash-chained offline queue (SQLite) with UUID idempotency for retry-safe FHIR/ABDM sync."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import uuid

GENESIS = "0" * 64


def _h(prev, uid, body):
    return hashlib.sha256(f"{prev}|{uid}|{body}".encode()).hexdigest()


class SyncQueue:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS q(seq INTEGER PRIMARY KEY, uid TEXT UNIQUE, body TEXT,"
                        " prev TEXT, hash TEXT, sent INTEGER DEFAULT 0)")

    def _last(self):
        r = self.db.execute("SELECT hash FROM q ORDER BY seq DESC LIMIT 1").fetchone()
        return r[0] if r else GENESIS

    def enqueue(self, payload: dict, uid: str | None = None) -> str:
        uid = uid or str(uuid.uuid4())
        if self.db.execute("SELECT 1 FROM q WHERE uid=?", (uid,)).fetchone():
            return uid  # idempotent
        body = json.dumps({"ts": time.time(), **payload}, sort_keys=True)
        prev = self._last()
        self.db.execute("INSERT INTO q(uid,body,prev,hash) VALUES(?,?,?,?)", (uid, body, prev, _h(prev, uid, body)))
        self.db.commit()
        return uid

    def pending(self):
        return [{"uid": u, "body": json.loads(b), "hash": h}
                for u, b, h in self.db.execute("SELECT uid,body,hash FROM q WHERE sent=0 ORDER BY seq")]

    def mark_sent(self, uids):
        self.db.executemany("UPDATE q SET sent=1 WHERE uid=?", [(u,) for u in uids])
        self.db.commit()

    def verify(self) -> bool:
        prev = GENESIS
        for uid, body, p, h in self.db.execute("SELECT uid,body,prev,hash FROM q ORDER BY seq"):
            if p != prev or _h(p, uid, body) != h:
                return False
            prev = h
        return True

    def flush(self, receiver: "SyncReceiver") -> int:
        if not self.verify():
            raise RuntimeError("hash chain broken - refusing to sync")
        acked = [r["uid"] for r in self.pending() if receiver.receive(r)]
        self.mark_sent(acked)
        return len(acked)


class SyncReceiver:
    """Server-side stand-in: dedups by UUID so retries are no-ops."""

    def __init__(self):
        self.store: dict[str, dict] = {}

    def receive(self, rec: dict) -> bool:
        self.store.setdefault(rec["uid"], rec["body"])
        return True
