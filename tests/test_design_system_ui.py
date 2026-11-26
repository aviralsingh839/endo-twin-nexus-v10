"""Behavioral UI tests for ENDO-TWIN NEXUS Phase 1 Design System & Smart Widgets."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from desktop.design_system import (
    AccuracyTimingBanner,
    ComparativeTrendChart,
    ConvertibleUnitInput,
    DisplayPreferencesManager,
    HealthyRangeBarWidget,
    ICONS_DIR,
    InfoPopoverButton,
    c_to_f,
    cm_to_ft_in,
    f_to_c,
    format_height_dual,
    format_metric_for_mode,
    ft_in_to_cm,
    kg_to_lb,
    lb_to_kg,
    load_svg_icon,
    load_svg_pixmap,
    mgdl_to_mmoll,
    mmoll_to_mgdl,
    strip_emojis,
)
from desktop.ui_components import MetricCardWidget, RingProgressWidget
from desktop.workstation_theme import APP_QSS, get_app_qss


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_all_25_production_svgs_exist_and_render(qapp):
    expected_icons = [
        "dashboard", "disease_care", "vitals", "wearable", "history", "cycle",
        "hormone_twin", "fertility", "trends", "recovery", "daily_log", "nutrition",
        "sleep", "meds", "goals", "reports", "doctor_share", "clinics", "community",
        "settings", "privacy", "self_learning", "timeline_10d", "info",
    ]
    assert (ICONS_DIR / "logo_endo_twin_nexus.svg").exists()
    logo_pm = load_svg_pixmap("logo", size=36)
    assert not logo_pm.isNull() and logo_pm.width() == 36

    for name in expected_icons:
        assert (ICONS_DIR / f"icon_{name}.svg").exists(), f"Missing icon_{name}.svg"
        ic = load_svg_icon(name, color="#0F766E", size=20)
        assert not ic.isNull()


def test_display_preferences_default_normal_and_persistence(tmp_path: Path):
    cfg = tmp_path / "ui_prefs.json"
    mgr = DisplayPreferencesManager(config_path=cfg)
    assert mgr.prefs.display_mode == "normal"
    assert mgr.prefs.theme_mode == "light"
    assert mgr.prefs.height_unit == "ft_in"

    # Invalid display mode is safely ignored
    mgr.update(display_mode="invalid_mode")
    assert mgr.prefs.display_mode == "normal"

    # Valid update persists across reload
    mgr.update(display_mode="informed", temp_unit="f", weight_unit="lb")
    mgr2 = DisplayPreferencesManager(config_path=cfg)
    assert mgr2.prefs.display_mode == "informed"
    assert mgr2.prefs.temp_unit == "f"
    assert mgr2.prefs.weight_unit == "lb"


def test_lossless_unit_conversions():
    # Height: 5 ft 4 in <-> 162.6 cm
    assert ft_in_to_cm(5, 4) == pytest.approx(162.6, abs=0.1)
    ft, inch = cm_to_ft_in(162.6)
    assert ft == 5 and inch == pytest.approx(4.0, abs=0.1)
    assert "5 ft 4 in" in format_height_dual(162.6, "ft_in")
    assert "162.6 cm" in format_height_dual(162.6, "cm")

    # Weight: 62 kg <-> 136.7 lb
    assert kg_to_lb(62.0) == pytest.approx(136.7, abs=0.1)
    assert lb_to_kg(136.7) == pytest.approx(62.0, abs=0.1)

    # Temp: 36.5 C <-> 97.7 F
    assert c_to_f(36.5) == pytest.approx(97.7, abs=0.05)
    assert f_to_c(97.7) == pytest.approx(36.5, abs=0.05)

    # Glucose: 90 mg/dL <-> 5.0 mmol/L
    assert mgdl_to_mmoll(90.0) == pytest.approx(5.0, abs=0.05)
    assert mmoll_to_mgdl(5.0) == pytest.approx(90.1, abs=0.2)


def test_convertible_unit_input_widget_and_validation(qapp):
    w = ConvertibleUnitInput("height", initial_base_value=162.6, initial_unit="ft_in")
    assert w.is_valid()
    assert w.spin_ft.value() == 5
    assert w.spin_in.value() == pytest.approx(4.0, abs=0.1)
    assert "Example:" in w.helper_lbl.text()

    # Toggle to cm and back to ft & in without drift
    w.set_unit_mode(False)
    assert w.spin_single.value() == pytest.approx(162.6, abs=0.1)
    w.set_unit_mode(True)
    assert w.spin_ft.value() == 5

    # Out-of-bounds negative test triggers validation error
    w.set_base_value(50.0)
    assert not w.is_valid()
    assert "Check input" in w.helper_lbl.text()


def test_info_popover_and_normal_view_formatting(qapp):
    btn = InfoPopoverButton(
        title="Height & BMI Impact",
        what_it_is="Body height in ft/in or cm.",
        what_it_changes="Updates BMI and insulin resistance prior.",
        how_calculated="Shifts PCOD metabolic risk weight by +/-8%.",
    )
    txt = btn.build_popover_text()
    assert "What it is:" in txt
    assert "What it changes:" in txt
    assert "How it is used:" in txt

    lbl, val, status = format_metric_for_mode("hrv", 48.0, display_mode="normal")
    assert lbl == "Stress & Recovery"
    assert "Calm" in val
    assert status == "Good Balance"


def test_smart_widgets_and_theme_rendering(qapp):
    assert "#F8FAFC" in APP_QSS
    assert "#0F172A" in get_app_qss("light", is_doctor=True)
    assert strip_emojis("🩸  Cycle & Symptoms ✨") == "Cycle & Symptoms"

    card = MetricCardWidget("♥", "🩸 Heart Rate", "72 bpm", "bpm", "Healthy", "normal")
    assert "🩸" not in card.title_lbl.text()
    assert card.info_btn is not None
    assert card.range_bar is not None

    ring = RingProgressWidget(percent=85.0, title="85%", subtitle="Baseline")
    ring.repaint()

    bar = HealthyRangeBarWidget(value_ratio=0.55)
    bar.repaint()

    banner = AccuracyTimingBanner("10-Day PCOD Window", "14/10 days met", 100.0, False)
    assert "100%" in banner.pct_lbl.text()

    chart = ComparativeTrendChart("Test Trend", healthy_band=(70, 90, "Healthy"), threshold_index=9)
    chart.set_data([f"D{i}" for i in range(1, 15)], [("You", "#0D9488", False, list(range(70, 84)))])
    chart.repaint()
