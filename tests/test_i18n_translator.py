"""Tests for Global i18n & Regional Benchmark Engine."""

from core.i18n.translator import GlobalTranslator


def test_translation():
    t_es = GlobalTranslator(default_lang="es")
    assert t_es.translate("pcos_risk") == "Riesgo Asociado a SOP"
    assert t_es.translate("low_risk") == "Riesgo Bajo"

    t_hi = GlobalTranslator(default_lang="hi")
    assert "जोखिम" in t_hi.translate("pcos_risk")


def test_who_regional_bmi_benchmarks():
    # Global benchmark (BMI 24.0 -> Normal)
    g_global = GlobalTranslator(region="global")
    eval_global = g_global.evaluate_bmi_category(24.0)
    assert eval_global["category"] == "Normal"

    # Asia-Pacific benchmark (BMI 24.0 -> Overweight)
    g_asia = GlobalTranslator(region="south_asia")
    eval_asia = g_asia.evaluate_bmi_category(24.0)
    assert eval_asia["category"] == "Overweight (WHO Asia-Pacific)"
