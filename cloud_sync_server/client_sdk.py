"""Zero-dependency Python client SDK for ENDO-TWIN Cloud Sync & Compute Server.

Used by:
  - PC Self-Learning Profile Wizard (register username/password + upload self-learned baseline)
  - PC Patient Workstation (login with same username/password, sync & compute)
  - PC Doctor Workstation (login as doctor, view linked patients remotely from anywhere)
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


class CloudSyncError(RuntimeError):
    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code
        self.message = message


class CloudSyncClient:
    def __init__(self, base_url: str, token: str | None = None, timeout: int = 15) -> None:
        self.base_url = base_url.strip().rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json; charset=utf-8"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                msg = json.loads(raw).get("error", raw)
            except Exception:
                msg = raw
            raise CloudSyncError(exc.code, msg) from exc

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def register(
        self,
        username: str,
        password: str,
        *,
        role: str = "patient",
        display_name: str = "",
        doctor_username: str | None = None,
        baseline: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        res = self._request(
            "POST",
            "/api/auth/register",
            {
                "username": username,
                "password": password,
                "role": role,
                "display_name": display_name,
                "doctor_username": doctor_username,
                "baseline": baseline,
            },
        )
        self.token = res.get("token")
        return res

    def login(self, username: str, password: str) -> dict[str, Any]:
        res = self._request("POST", "/api/auth/login", {"username": username, "password": password})
        self.token = res.get("token")
        return res

    def get_baseline(self, patient_id: str | None = None) -> dict[str, Any]:
        q = f"?patient_id={patient_id}" if patient_id else ""
        return self._request("GET", f"/api/twin/baseline{q}")

    def push_baseline(self, metrics: dict[str, Any], patient_id: str | None = None, source: str = "pc_self_learned") -> dict[str, Any]:
        body: dict[str, Any] = {"metrics": metrics, "source": source}
        if patient_id:
            body["patient_id"] = patient_id
        return self._request("PUT", "/api/twin/baseline", body)

    def sync_events(self, events: list[dict[str, Any]], source_device: str = "pc_workstation") -> dict[str, Any]:
        return self._request("POST", "/api/twin/sync", {"events": events, "source_device": source_device})

    def compute_branch(self, branch_id: str, inputs: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/compute/branch", {"branch_id": branch_id, "inputs": inputs})

    def get_summary(self, patient_id: str | None = None) -> dict[str, Any]:
        q = f"?patient_id={patient_id}" if patient_id else ""
        return self._request("GET", f"/api/twin/summary{q}")

    def list_doctor_patients(self) -> dict[str, Any]:
        return self._request("GET", "/api/doctor/patients")

    def link_doctor(self, doctor_username: str) -> dict[str, Any]:
        return self._request("POST", "/api/doctor/link", {"doctor_username": doctor_username})
