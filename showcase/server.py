#!/usr/bin/env python3
"""Local web server + Gemini API proxy for the ENDO-TWIN NEXUS Showcase website.

Zero external dependencies (Python standard library only).
Loads GEMINI_API_KEY from the environment or from a local `.env` file
(project root `.env` or `showcase/.env`), keeps the key strictly server-side,
and exposes:
  - GET  /api/chat/status  -> {"gemini_configured": bool, "model": str}
  - POST /api/chat         -> {"reply": str, "model": str}
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

SHOWCASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SHOWCASE_DIR.parent
DEFAULT_MODEL = "gemini-3.5-flash-lite"
GEMINI_ENDPOINT_TEMPLATE = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)

SYSTEM_PROMPT = (
    "You are the friendly, concise AI assistant for ENDO-TWIN NEXUS, a multimodal "
    "Digital Hormone Twin research prototype for women's endocrine health. "
    "Core facts about ENDO-TWIN NEXUS: "
    "(1) Tracks continuous 28-day personal baselines across 5 disease branches: "
    "PCOS (Rotterdam 2023), Endometriosis, Thyroid, Diabetes / Insulin Resistance, and Autonomic POTS. "
    "(2) Uses an ESP32-S3 wearable (PPG/HRV, BBT temperature, EDA/GSR) alongside local SQLite storage, "
    "FHIR R4 export, SHAP feature attributions, DiCE counterfactuals, and MAPIE conformal uncertainty gating. "
    "(3) Emphasizes honest AI evaluation (leakage-free nested CV, strict PASS/FAIL gates) and privacy-first "
    "local-first patient data isolation. "
    "CRITICAL SAFETY RULE: ENDO-TWIN NEXUS is a research and risk-screening prototype and is NOT a medical "
    "device. Never claim to diagnose, prescribe, or replace a licensed clinician. "
    "Keep answers warm, clear, accurate, and concise (typically 2-5 short sentences or brief bullet points)."
)

PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "paste_your_key_here", "CHANGE_ME"}


def load_dotenv_file(path: Path) -> dict[str, str]:
    """Parse simple KEY=VALUE pairs from a .env file without external dependencies."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key:
            values[key] = val
    return values


def get_gemini_config(root: Path = PROJECT_ROOT) -> tuple[str, str]:
    """Return (api_key, model) from environment variables or local .env files."""
    file_env: dict[str, str] = {}
    for candidate in (root / ".env", root / "showcase" / ".env"):
        file_env.update(load_dotenv_file(candidate))

    api_key = (os.environ.get("GEMINI_API_KEY") or file_env.get("GEMINI_API_KEY") or "").strip()
    if api_key in PLACEHOLDER_KEYS:
        api_key = ""

    model = (
        os.environ.get("GEMINI_MODEL")
        or file_env.get("GEMINI_MODEL")
        or DEFAULT_MODEL
    ).strip() or DEFAULT_MODEL
    return api_key, model


def call_gemini_api(
    message: str,
    history: list[dict[str, Any]] | None = None,
    *,
    api_key: str,
    model: str = DEFAULT_MODEL,
    timeout: int = 25,
) -> str:
    """Send a chat turn to the Gemini REST API and return the reply text."""
    contents: list[dict[str, Any]] = []
    for turn in (history or [])[-10:]:
        if not isinstance(turn, dict):
            continue
        role = "model" if turn.get("role") in ("model", "assistant") else "user"
        text = str(turn.get("text", "")).strip()
        if text:
            contents.append({"role": role, "parts": [{"text": text[:2000]}]})

    contents.append({"role": "user", "parts": [{"text": message[:4000]}]})

    payload = json.dumps(
        {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.6,
                "maxOutputTokens": 512,
            },
        }
    ).encode("utf-8")

    url = GEMINI_ENDPOINT_TEMPLATE.format(model=model)
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini returned no candidates")
    parts = candidates[0].get("content", {}).get("parts") or []
    reply_text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
    if not reply_text:
        raise RuntimeError("Gemini returned an empty response")
    return reply_text


class ShowcaseHandler(SimpleHTTPRequestHandler):
    """Serves static project files and proxies /api/chat requests to Gemini."""

    project_root: Path = PROJECT_ROOT

    def do_GET(self) -> None:
        if self.path == "/api/chat/status":
            api_key, model = get_gemini_config(self.project_root)
            self._send_json(
                200,
                {"gemini_configured": bool(api_key), "model": model},
            )
            return
        if self.path in ("/", "/showcase"):
            self.send_response(302)
            self.send_header("Location", "/showcase/index.html")
            self.end_headers()
            return
        super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self._send_json(404, {"error": "Not found"})
            return

        api_key, model = get_gemini_config(self.project_root)
        if not api_key:
            self._send_json(
                503,
                {"error": "GEMINI_API_KEY is not configured. Using offline fallback."},
            )
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0
        if content_length <= 0 or content_length > 65536:
            self._send_json(400, {"error": "Invalid request payload size"})
            return

        try:
            raw_body = self.rfile.read(content_length)
            body = json.loads(raw_body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        message = str(body.get("message", "")).strip()
        history = body.get("history") if isinstance(body.get("history"), list) else []
        if not message:
            self._send_json(400, {"error": "Message cannot be empty"})
            return

        try:
            reply = call_gemini_api(
                message,
                history,
                api_key=api_key,
                model=model,
            )
        except urllib.error.HTTPError as exc:
            err_detail = f"Gemini HTTP {exc.code}"
            try:
                err_json = json.loads(exc.read().decode("utf-8"))
                msg = err_json.get("error", {}).get("message")
                if msg:
                    err_detail = f"{err_detail}: {msg}"
            except Exception:
                pass
            self._send_json(502, {"error": err_detail})
            return
        except Exception as exc:
            self._send_json(502, {"error": f"Gemini request failed: {exc}"})
            return

        self._send_json(200, {"reply": reply, "model": model})

    def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    root: Path = PROJECT_ROOT,
) -> ThreadingHTTPServer:
    handler_cls = functools.partial(ShowcaseHandler, directory=str(root))

    class BoundHandler(ShowcaseHandler):
        project_root = root

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            kwargs.setdefault("directory", str(root))
            super().__init__(*args, **kwargs)

    del handler_cls
    class ReusableThreadingHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True

    return ReusableThreadingHTTPServer((host, port), BoundHandler)


def main() -> None:
    parser = argparse.ArgumentParser(description="ENDO-TWIN NEXUS Showcase server with Gemini chat proxy")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("SHOWCASE_PORT", "8080")),
        help="Bind port (default: 8080 or $SHOWCASE_PORT)",
    )
    args = parser.parse_args()

    api_key, model = get_gemini_config(PROJECT_ROOT)
    server = create_server(args.host, args.port, PROJECT_ROOT)
    mode = f"LIVE GEMINI ({model})" if api_key else "OFFLINE ML FALLBACK (set GEMINI_API_KEY in .env to enable Gemini)"
    print(f"Serving ENDO-TWIN NEXUS Showcase at http://{args.host}:{args.port}/showcase/index.html")
    print(f"Chatbot mode: {mode}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down showcase server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
