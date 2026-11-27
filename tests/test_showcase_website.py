from html.parser import HTMLParser
from pathlib import Path
import json

ROOT = Path(__file__).parents[1]
SHOWCASE = ROOT / "showcase"
HTML = SHOWCASE / "index.html"
CSS = SHOWCASE / "style.css"
JS = SHOWCASE / "script.js"


def test_showcase_files_and_assets_exist():
    assert HTML.is_file()
    assert CSS.is_file()
    assert JS.is_file()
    expected_banners = [
        "pcos_banner.png",
        "endometriosis_banner.png",
        "diabetes_banner.png",
        "autonomic_pots_banner.png",
        "thyroid_banner.png",
    ]
    for name in expected_banners:
        banner = SHOWCASE / "assets" / name
        assert banner.is_file() and banner.stat().st_size > 1000, f"Missing banner: {name}"


def test_showcase_html_parses_and_contains_sections():
    source = HTML.read_text(encoding="utf-8")
    assert "<!doctype html>" in source.lower()
    parser = HTMLParser()
    parser.feed(source)

    for section_id in (
        'id="home"',
        'id="specimen"',
        'id="lab"',
        'id="twin"',
        'id="pipeline"',
        'id="branches"',
        'id="lab-sim"',
        'id="platform"',
        'id="hardware"',
        'id="contact"',
        'id="bench-console"',
    ):
        assert section_id in source, f"Missing section marker: {section_id}"

    # Verify all referenced local assets resolve inside showcase/
    for banner in (
        "assets/pcos_banner.png",
        "endometriosis_banner.png",
        "diabetes_banner.png",
        "autonomic_pots_banner.png",
        "thyroid_banner.png",
    ):
        assert banner in source


def test_showcase_clinical_and_hardware_honesty_invariants():
    html = HTML.read_text(encoding="utf-8").lower()
    assert "not a medical device" in html or "not</strong> a certified medical device" in html
    assert "demo · synthetic signal" in html
    assert "illustrative" in html
    assert "never provides clinical diagnoses" in html or "never a clinical diagnosis" in html

    # Cross-check displayed V10.0 Tier C ROC-AUC against real honest_eval.json
    eval_path = ROOT / "models" / "trained" / "honest_eval.json"
    if eval_path.is_file():
        data = json.loads(eval_path.read_text(encoding="utf-8"))
        tier_c_auc = data["tiers"]["tier_c"]["models"]["soft_voting_ensemble"]["metrics"]["roc_auc"]["mean"]
        assert f"{tier_c_auc:.3f}" in html


def test_showcase_gemini_proxy_status_and_chat(tmp_path, monkeypatch):
    import importlib.util
    import threading
    import urllib.error
    import urllib.request

    spec = importlib.util.spec_from_file_location("showcase_server", SHOWCASE / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    # Start server bound to an ephemeral port against tmp_path (no .env -> unconfigured)
    server = mod.create_server("127.0.0.1", 0, root=tmp_path)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        # 1) Status reports unconfigured when no key is set
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/chat/status", timeout=5) as resp:
            status = json.loads(resp.read().decode("utf-8"))
        assert status["gemini_configured"] is False

        # 2) POST /api/chat returns 503 when key is not set (triggers client offline fallback)
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/chat",
            data=json.dumps({"message": "What is PCOS?"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=5)
            raise AssertionError("Expected 503 when GEMINI_API_KEY is unset")
        except urllib.error.HTTPError as exc:
            assert exc.code == 503

        # 3) Write a local .env and mock call_gemini_api -> returns 200 with reply
        (tmp_path / ".env").write_text("GEMINI_API_KEY=test-key-123\nGEMINI_MODEL=gemini-2.5-flash\n", encoding="utf-8")
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/chat/status", timeout=5) as resp:
            status_on = json.loads(resp.read().decode("utf-8"))
        assert status_on["gemini_configured"] is True
        assert status_on["model"] == "gemini-2.5-flash"

        monkeypatch.setattr(mod, "call_gemini_api", lambda msg, hist, **kw: f"Mocked Gemini answer for: {msg}")
        req2 = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/chat",
            data=json.dumps({"message": "Explain Endo-Twin", "history": []}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req2, timeout=5) as resp2:
            body = json.loads(resp2.read().decode("utf-8"))
        assert body["reply"] == "Mocked Gemini answer for: Explain Endo-Twin"
        assert body["model"] == "gemini-2.5-flash"
    finally:
        server.shutdown()
        server.server_close()

    # Verify frontend JS wires /api/chat and preserves offline generateReply fallback
    js_src = JS.read_text(encoding="utf-8")
    assert "fetch('/api/chat'" in js_src
    assert "generateReply(q)" in js_src

