"""Consolidated V11 Storage, Local Operator Auth, Lab Schema Import & Clinical Guard.

Combines store, local_auth, sense, and clinical_guard into one cohesive module.
"""
from __future__ import annotations

from collections import deque
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import secrets
import sqlite3
import threading
import time
import uuid


# ---------------------------------------------------------------------------
# Clinical Provenance Guard (formerly clinical_guard.py)
# ---------------------------------------------------------------------------

class ClinicalAssessmentUnavailable(ValueError):
    """Raised when strict research mode refuses unvalidated legacy heuristic scoring."""


def require_simulated(profile):
    """Enforce simulated provenance when strict research fail-closed mode is requested."""
    if profile.get("clinical_provenance") != "simulated":
        raise ClinicalAssessmentUnavailable(
            "Legacy clinical assessment unavailable: unvalidated model or incomplete provenance. "
            "Use measured-observation research mode; no diagnostic score is produced."
        )


# ---------------------------------------------------------------------------
# ENDO-SENSE: Validated External Lab Import (formerly sense.py)
# ---------------------------------------------------------------------------

def import_observations(path):
    """Validated-schema external laboratory observation import, not assay validation."""
    required = {"participant_id", "timestamp", "analyte", "value", "unit", "source", "provenance"}
    records = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Required columns: " + ", ".join(sorted(required)))
        for row in reader:
            if any(not str(row.get(k) or "").strip() for k in required):
                raise ValueError("Missing observation field")
            if row["provenance"] not in (
                "external_lab_report",
                "validated_device_export",
                "clinician_verified_entry",
            ):
                raise ValueError("Unsupported provenance; simulation and unverified estimates excluded")
            ts = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            if ts.tzinfo is None:
                raise ValueError("Timestamp must include timezone")
            v = float(row["value"])
            if not math.isfinite(v):
                raise ValueError("Non-finite measurement")
            records.append(
                {
                    **row,
                    "value": v,
                    "timestamp": ts.isoformat(),
                    "verification": "provenance asserted by importer; source authenticity requires review",
                }
            )
    return records


def validate_and_deduplicate(records):
    """Retain original units and source; never infer or convert unknown analytes."""
    allowed = {
        "lh": {"mIU/mL", "IU/L"},
        "fsh": {"mIU/mL", "IU/L"},
        "pdg": {"ug/mL", "µg/mL"},
        "e3g": {"ng/mL"},
        "cortisol": {"nmol/L", "ug/dL", "µg/dL"},
        "glucose": {"mg/dL", "mmol/L"},
        "tsh": {"mIU/L", "uIU/mL", "µIU/mL"},
        "hba1c": {"%", "mmol/mol"},
    }
    seen = {}
    output = []
    for rec in records:
        r = dict(rec)
        a = r["analyte"].strip().lower()
        unit = r["unit"]
        ts = datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
        if (
            ts.tzinfo is None
            or a not in allowed
            or unit not in allowed[a]
            or not math.isfinite(float(r["value"]))
            or float(r["value"]) < 0
        ):
            raise ValueError("Invalid or unsupported analyte measurement")
        if not r.get("participant_id") or not r.get("source") or r.get("provenance") not in (
            "external_lab_report",
            "validated_device_export",
            "clinician_verified_entry",
        ):
            raise ValueError("Missing source metadata")
        r["timestamp"] = ts.astimezone(timezone.utc).isoformat()
        r["analyte"] = a
        r["value"] = float(r["value"])
        r["verification"] = "source authenticity not independently verified"
        u = r.get("uncertainty")
        r["uncertainty"] = None if u in (None, "") else float(u)
        if r["uncertainty"] is not None and (not math.isfinite(r["uncertainty"]) or r["uncertainty"] < 0):
            raise ValueError("Invalid measurement uncertainty")
        k = (r["participant_id"], r["timestamp"], a, unit, r["source"])
        if k in seen:
            if seen[k] != r["value"]:
                raise ValueError("Conflicting duplicate observation; manual review required")
            continue
        seen[k] = r["value"]
        output.append(r)
    return output


# ---------------------------------------------------------------------------
# Durable Consent-Scoped Research SQLite Store (formerly store.py)
# ---------------------------------------------------------------------------

class ResearchStore:
    """Durable local research storage. Explicit consent and participant scoping; not encrypted at rest."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        os.chmod(self.path, 0o600)
        with self.db() as c:
            c.executescript(
                """CREATE TABLE IF NOT EXISTS research_sessions(
                    id TEXT PRIMARY KEY,
                    participant TEXT NOT NULL,
                    mode TEXT NOT NULL CHECK(mode IN ('live','simulation')),
                    consent TEXT NOT NULL,
                    created REAL NOT NULL,
                    closed REAL
                );
                CREATE TABLE IF NOT EXISTS research_samples(
                    session TEXT NOT NULL REFERENCES research_sessions(id) ON DELETE CASCADE,
                    t REAL NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY(session,t)
                );
                CREATE TABLE IF NOT EXISTS research_results(
                    id TEXT PRIMARY KEY,
                    session TEXT NOT NULL REFERENCES research_sessions(id) ON DELETE CASCADE,
                    kind TEXT NOT NULL,
                    created REAL NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS research_audit(
                    id INTEGER PRIMARY KEY,
                    participant TEXT NOT NULL,
                    event TEXT NOT NULL,
                    created REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS research_lab(
                    id TEXT PRIMARY KEY,
                    participant TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    review_status TEXT NOT NULL DEFAULT 'pending',
                    review_ref TEXT,
                    reviewed REAL,
                    UNIQUE(participant, fingerprint)
                );
                CREATE TABLE IF NOT EXISTS research_des(
                    session TEXT PRIMARY KEY REFERENCES research_sessions(id) ON DELETE CASCADE,
                    context TEXT NOT NULL,
                    start_s REAL NOT NULL,
                    end_s REAL NOT NULL,
                    payload TEXT NOT NULL
                );
                PRAGMA user_version=2;"""
            )

    @contextmanager
    def db(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.execute("PRAGMA foreign_keys=ON")
        try:
            with c:
                yield c
        finally:
            c.close()

    def start(self, participant, mode, consent):
        if not participant or mode not in ("live", "simulation") or not isinstance(consent, str) or not consent.strip():
            raise ValueError("Explicit participant, mode and consent record required")
        s = uuid.uuid4().hex
        with self.db() as c:
            c.execute("INSERT INTO research_sessions VALUES(?,?,?,?,?,NULL)", (s, participant, mode, consent, time.time()))
            self._audit(c, participant, "start")
        return s

    def _audit(self, c, p, event):
        c.execute("INSERT INTO research_audit(participant,event,created) VALUES(?,?,?)", (p, event, time.time()))

    def _session(self, c, p, s):
        row = c.execute("SELECT mode,closed FROM research_sessions WHERE participant=? AND id=?", (p, s)).fetchone()
        if row is None:
            raise PermissionError("Unknown or inaccessible session")
        return row

    def append(self, p, s, row):
        with self.db() as c:
            mode, closed = self._session(c, p, s)
            if closed is not None or row.get("provenance") != ("LIVE_HARDWARE" if mode == "live" else "SIMULATION"):
                raise ValueError("Closed session or incompatible provenance")
            t = float(row["timestamp_s"])
            data = json.dumps(row, allow_nan=False)
            if not math.isfinite(t):
                raise ValueError("Invalid timestamp")
            return bool(c.execute("INSERT OR IGNORE INTO research_samples VALUES(?,?,?)", (s, t, data)).rowcount)

    def list(self, p):
        with self.db() as c:
            return [
                dict(id=r[0], mode=r[1], created=r[2], closed=r[3])
                for r in c.execute(
                    "SELECT id,mode,created,closed FROM research_sessions WHERE participant=? ORDER BY created DESC",
                    (p,),
                )
            ]

    def read(self, p, s, limit=20000):
        if not 1 <= limit <= 200000:
            raise ValueError("Invalid read limit")
        with self.db() as c:
            self._session(c, p, s)
            self._audit(c, p, "read")
            return [
                json.loads(r[0])
                for r in c.execute(
                    "SELECT payload FROM (SELECT t,payload FROM research_samples WHERE session=? ORDER BY t DESC LIMIT ?) ORDER BY t",
                    (s, limit),
                )
            ]

    def read_complete(self, p, s, max_rows=200000):
        with self.db() as c:
            mode, closed = self._session(c, p, s)
            if mode != "live" or closed is None:
                raise ValueError("Close the live session before analysis")
            n = c.execute("SELECT count(*) FROM research_samples WHERE session=?", (s,)).fetchone()[0]
            if n > max_rows:
                raise ValueError("Session too large for complete analysis; segment using an approved protocol")
            self._audit(c, p, "read_complete")
            return [json.loads(r[0]) for r in c.execute("SELECT payload FROM research_samples WHERE session=? ORDER BY t", (s,))]

    def close(self, p, s):
        with self.db() as c:
            self._session(c, p, s)
            c.execute("UPDATE research_sessions SET closed=COALESCE(closed,?) WHERE id=?", (time.time(), s))
            self._audit(c, p, "close")

    def delete(self, p, s):
        with self.db() as c:
            self._session(c, p, s)
            c.execute("DELETE FROM research_sessions WHERE id=?", (s,))
            self._audit(c, p, "delete")

    def save_result(self, p, s, kind, result):
        with self.db() as c:
            self._session(c, p, s)
            c.execute(
                "INSERT INTO research_results VALUES(?,?,?,?,?)",
                (uuid.uuid4().hex, s, kind, time.time(), json.dumps(result, allow_nan=False)),
            )

    def results(self, p, s):
        with self.db() as c:
            self._session(c, p, s)
            return [
                dict(kind=r[0], created=r[1], result=json.loads(r[2]))
                for r in c.execute(
                    "SELECT kind,created,payload FROM research_results WHERE session=? ORDER BY created",
                    (s,),
                )
            ]

    def add_lab(self, p, record):
        if record.get("participant_id", p) != p:
            raise PermissionError("Participant mismatch")
        r = validate_and_deduplicate([{**record, "participant_id": p}])[0]
        r.pop("review_status", None)
        r.pop("review_ref", None)
        key = hashlib.sha256(json.dumps([r[k] for k in ("timestamp", "analyte", "unit", "source")]).encode()).hexdigest()
        with self.db() as c:
            old = c.execute("SELECT id,payload FROM research_lab WHERE participant=? AND fingerprint=?", (p, key)).fetchone()
            if old:
                if json.loads(old[1]) != r:
                    raise ValueError("Conflicting duplicate lab observation")
                return old[0]
            i = uuid.uuid4().hex
            c.execute("INSERT INTO research_lab(id,participant,fingerprint,payload) VALUES(?,?,?,?)", (i, p, key, json.dumps(r, allow_nan=False)))
            self._audit(c, p, "lab_add")
            return i

    def review_lab(self, p, i, decision, reference):
        if decision not in ("accepted", "rejected") or not isinstance(reference, str) or not reference.strip():
            raise ValueError("Review reference and decision required")
        with self.db() as c:
            if not c.execute(
                "UPDATE research_lab SET review_status=?,review_ref=?,reviewed=? WHERE participant=? AND id=?",
                (decision, reference, time.time(), p, i),
            ).rowcount:
                raise PermissionError("Unknown observation")
            self._audit(c, p, "lab_review_" + decision)

    def labs(self, p):
        with self.db() as c:
            return [
                {**json.loads(r[1]), "id": r[0], "review_status": r[2], "review_ref": r[3], "reviewed": r[4]}
                for r in c.execute("SELECT id,payload,review_status,review_ref,reviewed FROM research_lab WHERE participant=? ORDER BY reviewed", (p,))
            ]

    def delete_lab(self, p, i):
        with self.db() as c:
            if not c.execute("DELETE FROM research_lab WHERE participant=? AND id=?", (p, i)).rowcount:
                raise PermissionError("Unknown observation")
            self._audit(c, p, "lab_delete")

    def longitudinal(self, p):
        with self.db() as c:
            return [
                {**json.loads(r[1]), "session": r[0]}
                for r in c.execute(
                    "SELECT d.session,d.payload FROM research_des d JOIN research_sessions s ON d.session=s.id WHERE s.participant=? ORDER BY d.start_s",
                    (p,),
                )
            ]

    def record_des(self, p, s, context, record):
        if not isinstance(context, str) or not context.strip() or len(context) > 120:
            raise ValueError("Explicit context label required")
        with self.db() as c:
            mode, closed = self._session(c, p, s)
            if mode != "live" or closed is None:
                raise ValueError("Only closed live sessions can enter longitudinal reference")
            if record["start_s"] >= record["end_s"]:
                raise ValueError("Invalid session interval")
            payload = json.dumps({**record, "context": context}, allow_nan=False)
            if c.execute("SELECT 1 FROM research_des WHERE session=?", (s,)).fetchone():
                raise ValueError("DES already registered; delete session to withdraw")
            c.execute("INSERT INTO research_des VALUES(?,?,?,?,?)", (s, context, record["start_s"], record["end_s"], payload))
            self._audit(c, p, "des_registered")


# ---------------------------------------------------------------------------
# Local Operator Authentication (formerly local_auth.py)
# ---------------------------------------------------------------------------

LOGIN_PAGE = (
    '<!doctype html><html lang="en"><meta charset="utf-8"><title>ENDO-TWIN · Local access</title>'
    '<style>body{font:16px system-ui;max-width:480px;margin:10vh auto;padding:24px;background:#111a23;color:#e7eef6}'
    'input,button{font:inherit;padding:12px;margin-top:10px;display:block;width:100%;box-sizing:border-box}a{color:#8dd}</style>'
    '<h1>Local workstation access</h1><p>Research prototype. Enter the operator passphrase supplied at startup. '
    'This is not a patient login.</p><form id="login"><label>Passphrase<input id="password" type="password" required '
    'autocomplete="current-password"></label><button>Unlock workstation</button></form><p id="message" role="status"></p>'
    '<script>document.getElementById("login").onsubmit=async e=>{e.preventDefault();const p=document.getElementById("password");'
    'try{const r=await fetch("/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},'
    'body:JSON.stringify({password:p.value})});p.value="";if(r.ok){const n=new URLSearchParams(location.search).get("next");'
    'location.replace(["/","/doctor","/research","/self-learning"].includes(n)?n:"/");}'
    'else document.getElementById("message").textContent="Access refused or temporarily rate limited."}'
    'catch(e){document.getElementById("message").textContent="Connection failed."}}</script></html>'
)


class LocalAuth:
    """Single local operator authentication with PBKDF2-SHA256, rate limits, and rotating session cookie."""

    cookie = "endo_operator_session"

    def __init__(self, password, ttl_s=8 * 3600, clock=time.monotonic):
        if not isinstance(password, str) or len(password) < 12:
            raise ValueError("Operator passphrase must contain at least 12 characters")
        self.salt = secrets.token_bytes(32)
        self.password_hash = self._hash(password)
        self.ttl = ttl_s
        self.clock = clock
        self.sessions = {}
        self.attempts = deque()
        self.lock = threading.RLock()

    def _hash(self, p):
        return hashlib.pbkdf2_hmac("sha256", p.encode(), self.salt, 200000)

    @staticmethod
    def _key(token):
        return hashlib.sha256(token.encode()).digest()

    def login(self, password):
        now = self.clock()
        with self.lock:
            while self.attempts and now - self.attempts[0] >= 60:
                self.attempts.popleft()
            if len(self.attempts) >= 5:
                return None, 429
            self.attempts.append(now)
            if not isinstance(password, str) or len(password) > 1024 or not hmac.compare_digest(self._hash(password), self.password_hash):
                return None, 401
            self.attempts.clear()
            self.sessions = {k: v for k, v in self.sessions.items() if v > now}
            self.sessions.clear()
            token = secrets.token_urlsafe(32)
            self.sessions[self._key(token)] = now + self.ttl
            return token, 200

    def valid(self, token):
        if not token or len(token) > 256:
            return False
        with self.lock:
            return self.sessions.get(self._key(token), 0) > self.clock()

    def revoke(self, token):
        if token:
            with self.lock:
                self.sessions.pop(self._key(token), None)

    def install_routes(self, app):
        from fastapi import Request
        from fastapi.responses import HTMLResponse, JSONResponse

        @app.get("/auth/login", include_in_schema=False)
        async def login_page():
            return HTMLResponse(LOGIN_PAGE, headers={"Cache-Control": "no-store"})

        @app.post("/auth/login", include_in_schema=False)
        async def login_submit(request: Request):
            try:
                raw = await request.body()
                if len(raw) > 4096:
                    return JSONResponse({"error": "Invalid request"}, status_code=400)
                body = json.loads(raw)
                password = body.get("password") if isinstance(body, dict) else None
            except Exception:
                return JSONResponse({"error": "Invalid request"}, status_code=400)
            import asyncio

            token, status = await asyncio.to_thread(self.login, password)
            res = JSONResponse(
                {"status": "authenticated" if token else "refused"},
                status_code=status,
                headers={"Cache-Control": "no-store"},
            )
            if token:
                res.set_cookie(self.cookie, token, httponly=True, samesite="strict", max_age=self.ttl, path="/")
            return res

        @app.post("/auth/logout", include_in_schema=False)
        async def logout(request: Request):
            self.revoke(request.cookies.get(self.cookie))
            res = JSONResponse({"status": "logged_out"}, headers={"Cache-Control": "no-store"})
            res.delete_cookie(self.cookie, path="/")
            return res

    async def protect(self, request, call_next):
        from fastapi.responses import JSONResponse, RedirectResponse

        if request.url.path != "/auth/login" and not self.valid(request.cookies.get(self.cookie)):
            if request.method == "GET" and not request.url.path.startswith("/api/"):
                target = (
                    "/auth/login?next=" + request.url.path
                    if request.url.path in {"/", "/doctor", "/research", "/self-learning"}
                    else "/auth/login"
                )
                return RedirectResponse(target, status_code=303)
            return JSONResponse(
                {"error": "Operator authentication required"},
                status_code=401,
                headers={"Cache-Control": "no-store"},
            )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response
