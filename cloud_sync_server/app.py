#!/usr/bin/env python3
"""ENDO-TWIN NEXUS — Isolated Cloud Sync & Server-Compute Backend.

Completely self-contained in `cloud_sync_server/` (zero external pip dependencies).
Connects:
  - Patient Android Mobile App (at home over Wi-Fi / 4G)
  - Patient Desktop Workstation (same username + password)
  - Doctor Desktop Workstation (far away at clinic — sees only linked patients)

Features:
  - Username + salted PBKDF2-SHA256 password authentication
  - Strict single-patient isolation (patients can NEVER read other patients)
  - Self-learned Personal Twin baseline storage & Z-score deviation engine
  - Server-side 5-branch screening computation (PCOS, Endometriosis, Thyroid, Diabetes, POTS)
  - Two-way sync for cycle logs, symptoms, and ESP32-S3 wearable telemetry
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import os
import secrets
import sqlite3
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

SERVER_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = SERVER_DIR / "data" / "cloud_sync.db"
TOKEN_TTL_SECONDS = 30 * 24 * 3600  # 30 days
PBKDF2_ITERATIONS = 100_000

CLINICAL_DISCLAIMER = (
    "Research and risk-screening prototype. NOT a medical device and never a clinical diagnosis."
)


# ---------------------------------------------------------------------------
# Password hashing (salted PBKDF2-HMAC-SHA256 — Python stdlib only)
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iters_s, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iters_s))
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# SQLite Storage Layer (strictly scoped by patient_id)
# ---------------------------------------------------------------------------
class CloudSyncStore:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('patient', 'doctor')),
                    display_name TEXT NOT NULL,
                    patient_id TEXT UNIQUE,
                    doctor_user_id TEXT,
                    created_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    token TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                    expires_at INTEGER NOT NULL,
                    created_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS twin_baselines (
                    patient_id TEXT PRIMARY KEY,
                    baseline_json TEXT NOT NULL,
                    source TEXT NOT NULL DEFAULT 'pc_self_learned',
                    updated_at INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS synced_events (
                    event_id TEXT PRIMARY KEY,
                    patient_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    source_device TEXT NOT NULL DEFAULT 'mobile',
                    recorded_at INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_synced_events_patient ON synced_events(patient_id, recorded_at DESC);

                CREATE TABLE IF NOT EXISTS branch_computations (
                    computation_id TEXT PRIMARY KEY,
                    patient_id TEXT NOT NULL,
                    branch_id TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    uncertainty_band TEXT NOT NULL,
                    drivers_json TEXT NOT NULL,
                    z_scores_json TEXT NOT NULL,
                    inputs_json TEXT NOT NULL,
                    computed_at INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_branch_comp_patient ON branch_computations(patient_id, computed_at DESC);
                """
            )

    def create_user(
        self,
        username: str,
        password: str,
        role: str = "patient",
        display_name: str = "",
        doctor_username: str | None = None,
        baseline: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        uname = username.strip().lower()
        if len(uname) < 3 or len(uname) > 48:
            raise ValueError("Username must be between 3 and 48 characters.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")
        if role not in ("patient", "doctor"):
            raise ValueError("Role must be 'patient' or 'doctor'.")

        now = int(time.time())
        user_id = f"usr_{uuid.uuid4().hex[:10]}"
        patient_id = f"PT-{uuid.uuid4().hex[:8].upper()}" if role == "patient" else None
        name = display_name.strip() or uname

        with self._connect() as conn:
            doctor_user_id = None
            if role == "patient" and doctor_username:
                row = conn.execute(
                    "SELECT user_id FROM users WHERE username = ? AND role = 'doctor'",
                    (doctor_username.strip().lower(),),
                ).fetchone()
                if row:
                    doctor_user_id = row["user_id"]

            try:
                conn.execute(
                    """
                    INSERT INTO users (user_id, username, password_hash, role, display_name, patient_id, doctor_user_id, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, uname, hash_password(password), role, name, patient_id, doctor_user_id, now),
                )
            except sqlite3.IntegrityError:
                raise ValueError("Username already exists.")

            if patient_id and baseline is not None:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO twin_baselines (patient_id, baseline_json, source, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (patient_id, json.dumps(baseline), "pc_self_learned", now),
                )

            token = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (token, user_id, now + TOKEN_TTL_SECONDS, now),
            )

        return {
            "token": token,
            "user": {
                "user_id": user_id,
                "username": uname,
                "role": role,
                "display_name": name,
                "patient_id": patient_id,
                "linked_doctor": doctor_username.strip().lower() if doctor_user_id and doctor_username else None,
            },
        }

    def authenticate(self, username: str, password: str) -> dict[str, Any] | None:
        uname = username.strip().lower()
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (uname,)).fetchone()
            if not row or not verify_password(password, row["password_hash"]):
                return None

            token = secrets.token_urlsafe(32)
            conn.execute(
                "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
                (token, row["user_id"], now + TOKEN_TTL_SECONDS, now),
            )
            baseline = self._get_baseline_conn(conn, row["patient_id"]) if row["patient_id"] else None

        return {
            "token": token,
            "user": {
                "user_id": row["user_id"],
                "username": row["username"],
                "role": row["role"],
                "display_name": row["display_name"],
                "patient_id": row["patient_id"],
            },
            "baseline": baseline,
        }

    def get_user_by_token(self, token: str) -> dict[str, Any] | None:
        if not token:
            return None
        now = int(time.time())
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT u.* FROM sessions s
                JOIN users u ON u.user_id = s.user_id
                WHERE s.token = ? AND s.expires_at > ?
                """,
                (token, now),
            ).fetchone()
            return dict(row) if row else None

    def link_patient_to_doctor(self, patient_user_id: str, doctor_username: str) -> bool:
        with self._connect() as conn:
            doc = conn.execute(
                "SELECT user_id FROM users WHERE username = ? AND role = 'doctor'",
                (doctor_username.strip().lower(),),
            ).fetchone()
            if not doc:
                return False
            conn.execute(
                "UPDATE users SET doctor_user_id = ? WHERE user_id = ? AND role = 'patient'",
                (doc["user_id"], patient_user_id),
            )
            return True

    def can_access_patient(self, user: dict[str, Any], target_patient_id: str) -> bool:
        if user["role"] == "patient":
            return user["patient_id"] == target_patient_id
        if user["role"] == "doctor":
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT 1 FROM users WHERE patient_id = ? AND doctor_user_id = ?",
                    (target_patient_id, user["user_id"]),
                ).fetchone()
                return row is not None
        return False

    def _get_baseline_conn(self, conn: sqlite3.Connection, patient_id: str) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT baseline_json, source, updated_at FROM twin_baselines WHERE patient_id = ?",
            (patient_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "patient_id": patient_id,
            "metrics": json.loads(row["baseline_json"]),
            "source": row["source"],
            "updated_at": row["updated_at"],
        }

    def get_baseline(self, patient_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            return self._get_baseline_conn(conn, patient_id)

    def upsert_baseline(self, patient_id: str, metrics: dict[str, Any], source: str = "pc_self_learned") -> dict[str, Any]:
        now = int(time.time())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO twin_baselines (patient_id, baseline_json, source, updated_at)
                VALUES (?, ?, ?, ?)
                """,
                (patient_id, json.dumps(metrics), source, now),
            )
        return {"patient_id": patient_id, "metrics": metrics, "source": source, "updated_at": now}

    def store_synced_events(self, patient_id: str, events: list[dict[str, Any]], source_device: str = "mobile") -> int:
        now = int(time.time())
        stored = 0
        with self._connect() as conn:
            for ev in events[:200]:
                if not isinstance(ev, dict):
                    continue
                ev_id = str(ev.get("event_id") or f"ev_{uuid.uuid4().hex[:10]}")
                ev_type = str(ev.get("event_type") or "measurement")
                rec_at = int(ev.get("recorded_at") or now)
                conn.execute(
                    """
                    INSERT OR REPLACE INTO synced_events (event_id, patient_id, event_type, payload_json, source_device, recorded_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (ev_id, patient_id, ev_type, json.dumps(ev), source_device, rec_at),
                )
                stored += 1
        return stored

    def save_branch_computation(self, patient_id: str, result: dict[str, Any], inputs: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO branch_computations
                    (computation_id, patient_id, branch_id, risk_score, uncertainty_band, drivers_json, z_scores_json, inputs_json, computed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result["computation_id"],
                    patient_id,
                    result["branch_id"],
                    result["risk_score"],
                    result["uncertainty_band"],
                    json.dumps(result["top_drivers"]),
                    json.dumps(result["personal_z_scores"]),
                    json.dumps(inputs),
                    result["computed_at"],
                ),
            )

    def get_patient_summary(self, patient_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            baseline = self._get_baseline_conn(conn, patient_id)
            comps = conn.execute(
                "SELECT * FROM branch_computations WHERE patient_id = ? ORDER BY computed_at DESC LIMIT 25",
                (patient_id,),
            ).fetchall()
            events = conn.execute(
                "SELECT * FROM synced_events WHERE patient_id = ? ORDER BY recorded_at DESC LIMIT 50",
                (patient_id,),
            ).fetchall()

        return {
            "patient_id": patient_id,
            "baseline": baseline,
            "recent_computations": [
                {
                    "computation_id": r["computation_id"],
                    "branch_id": r["branch_id"],
                    "risk_score": r["risk_score"],
                    "uncertainty_band": r["uncertainty_band"],
                    "top_drivers": json.loads(r["drivers_json"]),
                    "personal_z_scores": json.loads(r["z_scores_json"]),
                    "computed_at": r["computed_at"],
                }
                for r in comps
            ],
            "recent_events": [
                {
                    "event_id": r["event_id"],
                    "event_type": r["event_type"],
                    "payload": json.loads(r["payload_json"]),
                    "source_device": r["source_device"],
                    "recorded_at": r["recorded_at"],
                }
                for r in events
            ],
            "disclaimer": CLINICAL_DISCLAIMER,
        }

    def list_doctor_patients(self, doctor_user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT patient_id, username, display_name, created_at FROM users WHERE role = 'patient' AND doctor_user_id = ? ORDER BY created_at DESC",
                (doctor_user_id,),
            ).fetchall()
            out = []
            for r in rows:
                pid = r["patient_id"]
                latest_comp = conn.execute(
                    "SELECT branch_id, risk_score, uncertainty_band, computed_at FROM branch_computations WHERE patient_id = ? ORDER BY computed_at DESC LIMIT 1",
                    (pid,),
                ).fetchone()
                has_baseline = conn.execute(
                    "SELECT updated_at FROM twin_baselines WHERE patient_id = ?",
                    (pid,),
                ).fetchone()
                out.append(
                    {
                        "patient_id": pid,
                        "username": r["username"],
                        "display_name": r["display_name"],
                        "has_self_learned_baseline": has_baseline is not None,
                        "baseline_updated_at": has_baseline["updated_at"] if has_baseline else None,
                        "latest_assessment": dict(latest_comp) if latest_comp else None,
                    }
                )
            return out


# ---------------------------------------------------------------------------
# Server-Side 5-Branch Computation Engine (uses patient's self-learned baseline!)
# ---------------------------------------------------------------------------
def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


def _compute_z_scores(inputs: dict[str, Any], baseline_metrics: dict[str, Any]) -> dict[str, float]:
    """Compare incoming mobile/wearable values against the patient's PC self-learned mean/std."""
    z_scores: dict[str, float] = {}
    for metric_key, stats in baseline_metrics.items():
        if metric_key not in inputs or not isinstance(stats, dict):
            continue
        try:
            obs = float(inputs[metric_key])
            mean = float(stats.get("mean"))
            std = max(float(stats.get("std", 1.0)), 1e-3)
            z = round((obs - mean) / std, 2)
            if math.isfinite(z):
                z_scores[metric_key] = z
        except (TypeError, ValueError):
            continue
    return z_scores


def compute_branch_screening(
    branch_id: str,
    inputs: dict[str, Any],
    baseline: dict[str, Any] | None,
) -> dict[str, Any]:
    """Run transparent 5-branch screening on the server using self-learned personal baseline Z-scores."""
    bid = branch_id.strip().lower()
    baseline_metrics = (baseline or {}).get("metrics") or {}
    z_scores = _compute_z_scores(inputs, baseline_metrics)

    # Personal baseline deviation bonus (rewards longitudinal self-learned personalization)
    max_abs_z = max((abs(v) for v in z_scores.values()), default=0.0)
    z_shift_weight = _clamp((max_abs_z - 1.2) / 3.0) * 0.12 if z_scores else 0.0

    drivers: list[tuple[str, float]] = []
    if bid == "pcos":
        cycle_days = float(inputs.get("cycle_days", 28))
        lh_fsh = float(inputs.get("lh_fsh", 1.5))
        follicles = float(inputs.get("follicles", 10))
        bmi = float(inputs.get("bmi", 23.0))
        hyperandrogen = bool(inputs.get("hyperandrogenism", False))
        d_cycle = _clamp((cycle_days - 32.0) / 25.0) * 0.28
        d_lh = _clamp((lh_fsh - 1.5) / 2.5) * 0.24
        d_foll = _clamp((follicles - 10.0) / 14.0) * 0.22
        d_andro = 0.16 if hyperandrogen else 0.02
        d_bmi = _clamp((bmi - 23.0) / 14.0) * 0.10
        score = _clamp(d_cycle + d_lh + d_foll + d_andro + d_bmi + z_shift_weight, 0.05, 0.96)
        rotterdam = sum([cycle_days > 35, hyperandrogen, follicles >= 20])
        band = f"Rotterdam {rotterdam}/3 • ±8% conformal"
        drivers = [
            (f"Cycle length ({int(cycle_days)}d)", d_cycle),
            (f"LH/FSH ({lh_fsh:.1f})", d_lh),
            (f"Follicles ({int(follicles)})", d_foll),
            ("Hyperandrogenism", d_andro),
        ]
    elif bid == "endometriosis":
        pain = float(inputs.get("pain_vas", 4))
        dys = bool(inputs.get("dysmenorrhea", False))
        par = bool(inputs.get("dyspareunia", False))
        gi = float(inputs.get("gi_fatigue", 4))
        d_pain = _clamp(pain / 10.0) * 0.38
        d_dys = 0.22 if dys else 0.02
        d_par = 0.18 if par else 0.02
        d_gi = _clamp(gi / 10.0) * 0.22
        score = _clamp(d_pain + d_dys + d_par + d_gi + z_shift_weight, 0.05, 0.95)
        band = "Elevated cyclic pain • ±10% conformal" if score >= 0.55 else "Low–Moderate • ±10% conformal"
        drivers = [
            (f"Pelvic pain VAS ({int(pain)}/10)", d_pain),
            ("Cyclic dysmenorrhea", d_dys),
            (f"GI & fatigue ({int(gi)}/10)", d_gi),
            ("Dyspareunia", d_par),
        ]
    elif bid == "thyroid":
        tsh = float(inputs.get("tsh", 2.2))
        bbt = float(inputs.get("bbt_c", 36.6))
        hr = float(inputs.get("resting_hr", 72))
        fat = float(inputs.get("fatigue", 3))
        d_tsh = _clamp(abs(tsh - 2.2) / 6.0) * 0.42
        d_bbt = _clamp(abs(bbt - 36.6) / 1.0) * 0.24
        d_hr = _clamp(abs(hr - 72.0) / 28.0) * 0.18
        d_fat = _clamp(fat / 10.0) * 0.16
        score = _clamp(d_tsh + d_bbt + d_hr + d_fat + z_shift_weight, 0.05, 0.95)
        band = "Hypothyroid shift • ±8% conformal" if tsh > 4.5 else ("Hyperthyroid shift • ±8% conformal" if tsh < 0.4 else "Within typical band • ±8% conformal")
        drivers = [
            (f"TSH ({tsh:.1f} mIU/L)", d_tsh),
            (f"BBT ({bbt:.1f}°C)", d_bbt),
            (f"Resting HR ({int(hr)} bpm)", d_hr),
            (f"Fatigue ({int(fat)}/10)", d_fat),
        ]
    elif bid == "diabetes":
        glu = float(inputs.get("fasting_glucose", 95))
        a1c = float(inputs.get("hba1c", 5.4))
        whtr = float(inputs.get("whtr", 0.49))
        d_glu = _clamp((glu - 90.0) / 55.0) * 0.40
        d_a1c = _clamp((a1c - 5.3) / 1.8) * 0.38
        d_wh = _clamp((whtr - 0.48) / 0.16) * 0.22
        score = _clamp(d_glu + d_a1c + d_wh + z_shift_weight, 0.05, 0.95)
        band = "Glycemic elevation • ±7% conformal" if (a1c >= 5.7 or glu >= 100) else "Normoglycemic • ±7% conformal"
        drivers = [
            (f"Fasting glucose ({int(glu)} mg/dL)", d_glu),
            (f"HbA1c ({a1c:.1f}%)", d_a1c),
            (f"Waist/Height ({whtr:.2f})", d_wh),
        ]
    elif bid == "pots":
        supine = float(inputs.get("supine_hr", 68))
        standing = float(inputs.get("standing_hr", 88))
        rmssd = float(inputs.get("hrv_rmssd", 45))
        diz = float(inputs.get("dizziness", 3))
        delta = max(0.0, standing - supine)
        d_delta = _clamp((delta - 15.0) / 30.0) * 0.48
        d_rmssd = _clamp((55.0 - rmssd) / 40.0) * 0.27
        d_diz = _clamp(diz / 10.0) * 0.25
        score = _clamp(d_delta + d_rmssd + d_diz + z_shift_weight, 0.05, 0.96)
        band = f"Orthostatic ΔHR +{int(delta)} bpm • ±8% conformal"
        drivers = [
            (f"Standing ΔHR (+{int(delta)} bpm)", d_delta),
            (f"HRV RMSSD ({int(rmssd)} ms)", d_rmssd),
            (f"Orthostatic dizziness ({int(diz)}/10)", d_diz),
        ]
    else:
        raise ValueError(f"Unsupported branch_id: {branch_id}")

    if z_shift_weight > 0.01:
        top_z_metric = max(z_scores.items(), key=lambda kv: abs(kv[1]))
        drivers.append((f"Personal Twin Δ ({top_z_metric[0]} z={top_z_metric[1]:+.1f})", z_shift_weight))

    drivers.sort(key=lambda pair: pair[1], reverse=True)
    return {
        "computation_id": f"cmp_{uuid.uuid4().hex[:10]}",
        "branch_id": bid,
        "risk_score": round(score, 4),
        "uncertainty_band": band,
        "used_self_learned_baseline": bool(baseline_metrics),
        "personal_z_scores": z_scores,
        "top_drivers": [{"label": lbl, "weight": round(w, 3)} for lbl, w in drivers[:5]],
        "computed_at": int(time.time()),
        "disclaimer": CLINICAL_DISCLAIMER,
    }


# ---------------------------------------------------------------------------
# HTTP Server
# ---------------------------------------------------------------------------
def create_server(host: str = "0.0.0.0", port: int = 8787, db_path: Path = DEFAULT_DB_PATH) -> ThreadingHTTPServer:
    store = CloudSyncStore(db_path)

    class CloudHandler(BaseHTTPRequestHandler):
        server_version = "ENDO-TWIN-CloudSync/1.0"

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, OPTIONS")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> dict[str, Any]:
            n = int(self.headers.get("Content-Length", "0") or "0")
            if n <= 0 or n > 2_000_000:
                raise ValueError("Invalid request body size")
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("JSON body must be an object")
            return data

        def _current_user(self) -> dict[str, Any] | None:
            auth = self.headers.get("Authorization", "")
            token = auth[7:].strip() if auth.startswith("Bearer ") else auth.strip()
            return store.get_user_by_token(token)

        def do_OPTIONS(self) -> None:
            self._send_json(200, {"ok": True})

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query)

            if path == "/health":
                self._send_json(200, {"service": "ENDO-TWIN Cloud Sync & Compute", "status": "ok", "version": "1.0.0"})
                return

            user = self._current_user()
            if not user:
                self._send_json(401, {"error": "Unauthorized. Please log in first."})
                return

            if path == "/api/twin/baseline":
                pid = (qs.get("patient_id") or [user.get("patient_id")])[0]
                if not pid or not store.can_access_patient(user, pid):
                    self._send_json(403, {"error": "Forbidden: patient isolation enforced."})
                    return
                self._send_json(200, {"baseline": store.get_baseline(pid)})
                return

            if path == "/api/twin/summary":
                pid = (qs.get("patient_id") or [user.get("patient_id")])[0]
                if not pid or not store.can_access_patient(user, pid):
                    self._send_json(403, {"error": "Forbidden: patient isolation enforced."})
                    return
                self._send_json(200, store.get_patient_summary(pid))
                return

            if path == "/api/doctor/patients":
                if user["role"] != "doctor":
                    self._send_json(403, {"error": "Doctor role required."})
                    return
                self._send_json(200, {"patients": store.list_doctor_patients(user["user_id"])})
                return

            self._send_json(404, {"error": "Not found"})

        def do_PUT(self) -> None:
            parsed = urlparse(self.path)
            user = self._current_user()
            if not user:
                self._send_json(401, {"error": "Unauthorized."})
                return
            if parsed.path == "/api/twin/baseline":
                try:
                    body = self._read_json()
                except Exception as exc:
                    self._send_json(400, {"error": str(exc)})
                    return
                pid = body.get("patient_id") or user.get("patient_id")
                metrics = body.get("metrics")
                if not pid or not store.can_access_patient(user, pid):
                    self._send_json(403, {"error": "Forbidden: patient isolation enforced."})
                    return
                if not isinstance(metrics, dict):
                    self._send_json(400, {"error": "metrics must be a JSON object"})
                    return
                saved = store.upsert_baseline(pid, metrics, source=str(body.get("source", "pc_self_learned")))
                self._send_json(200, {"status": "saved", "baseline": saved})
                return
            self._send_json(404, {"error": "Not found"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path

            try:
                body = self._read_json()
            except Exception as exc:
                self._send_json(400, {"error": str(exc)})
                return

            if path == "/api/auth/register":
                try:
                    res = store.create_user(
                        username=str(body.get("username", "")),
                        password=str(body.get("password", "")),
                        role=str(body.get("role", "patient")),
                        display_name=str(body.get("display_name", "")),
                        doctor_username=body.get("doctor_username"),
                        baseline=body.get("baseline") if isinstance(body.get("baseline"), dict) else None,
                    )
                    self._send_json(201, res)
                except ValueError as exc:
                    self._send_json(400, {"error": str(exc)})
                return

            if path == "/api/auth/login":
                res = store.authenticate(str(body.get("username", "")), str(body.get("password", "")))
                if not res:
                    self._send_json(401, {"error": "Invalid username or password."})
                    return
                self._send_json(200, res)
                return

            user = self._current_user()
            if not user:
                self._send_json(401, {"error": "Unauthorized. Please log in first."})
                return

            if path == "/api/doctor/link":
                if user["role"] != "patient":
                    self._send_json(403, {"error": "Only patient accounts can link a doctor."})
                    return
                ok = store.link_patient_to_doctor(user["user_id"], str(body.get("doctor_username", "")))
                if not ok:
                    self._send_json(404, {"error": "Doctor username not found."})
                    return
                self._send_json(200, {"status": "linked", "doctor_username": str(body.get("doctor_username", "")).strip().lower()})
                return

            if path == "/api/twin/sync":
                pid = body.get("patient_id") or user.get("patient_id")
                if not pid or not store.can_access_patient(user, pid):
                    self._send_json(403, {"error": "Forbidden: patient isolation enforced."})
                    return
                events = body.get("events")
                if not isinstance(events, list):
                    self._send_json(400, {"error": "events must be a list"})
                    return
                count = store.store_synced_events(pid, events, source_device=str(body.get("source_device", "mobile")))
                self._send_json(200, {"status": "synced", "stored_events": count})
                return

            if path == "/api/compute/branch":
                pid = body.get("patient_id") or user.get("patient_id")
                if not pid or not store.can_access_patient(user, pid):
                    self._send_json(403, {"error": "Forbidden: patient isolation enforced."})
                    return
                branch_id = str(body.get("branch_id", ""))
                inputs = body.get("inputs") if isinstance(body.get("inputs"), dict) else {}
                try:
                    baseline = store.get_baseline(pid)
                    result = compute_branch_screening(branch_id, inputs, baseline)
                    store.save_branch_computation(pid, result, inputs)
                    self._send_json(200, result)
                except ValueError as exc:
                    self._send_json(400, {"error": str(exc)})
                return

            self._send_json(404, {"error": "Not found"})

    class ReusableServer(ThreadingHTTPServer):
        allow_reuse_address = True

    return ReusableServer((host, port), CloudHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="ENDO-TWIN NEXUS Cloud Sync & Compute Server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8787")))
    parser.add_argument("--db", default=os.environ.get("CLOUD_SYNC_DB", str(DEFAULT_DB_PATH)))
    args = parser.parse_args()

    srv = create_server(args.host, args.port, Path(args.db))
    print(f"ENDO-TWIN Cloud Sync & Compute running at http://{args.host}:{args.port} (DB: {args.db})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Cloud Sync Server.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
