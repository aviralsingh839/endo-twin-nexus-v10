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
