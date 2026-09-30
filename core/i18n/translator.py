"""
Internationalization (i18n) & Population-Adjusted Clinical Benchmark Engine.
Provides translation dictionary management across languages (en, es, hi, fr, zh, ar)
and adapts BMI and metabolic risk benchmarks according to WHO Regional standards.
"""

from __future__ import annotations

from typing import Dict, Any


TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "app_title": "ENDO-TWIN Platform",
        "subtitle": "Personalized Physiological Modelling Platform",
        "pcos_risk": "PCOS Associated Risk",
        "low_risk": "Low Risk",
        "moderate_risk": "Moderate Risk",
        "elevated_risk": "Elevated Risk",
        "high_risk": "High Risk",
        "disclaimer": "Research Prototype — Not a medical device.",
        "vital_hr": "Heart Rate",
        "vital_hrv": "Heart Rate Variability",
        "vital_temp": "Skin Temperature",
        "vital_gsr": "Galvanic Skin Response",
    },
    "es": {
        "app_title": "Plataforma ENDO-TWIN",
        "subtitle": "Plataforma de Modelado Fisiológico Personalizado",
        "pcos_risk": "Riesgo Asociado a SOP",
        "low_risk": "Riesgo Bajo",
        "moderate_risk": "Riesgo Moderado",
        "elevated_risk": "Riesgo Elevado",
        "high_risk": "Riesgo Alto",
        "disclaimer": "Prototipo de Investigación — No es un dispositivo médico.",
        "vital_hr": "Frecuencia Cardíaca",
        "vital_hrv": "Variabilidad del Ritmo Cardíaco",
        "vital_temp": "Temperatura Cutánea",
        "vital_gsr": "Respuesta Galvánica de la Piel",
    },
    "hi": {
        "app_title": "एंड़ो-ट्विन प्लेटफॉर्म",
        "subtitle": "व्यक्तिगत शारीरिक मॉडलिंग प्लेटफॉर्म",
        "pcos_risk": "पीसीओएस से जुड़ा जोखिम",
        "low_risk": "कम जोखिम",
        "moderate_risk": "मध्यम जोखिम",
        "elevated_risk": "बढ़ा हुआ जोखिम",
        "high_risk": "उच्च जोखिम",
        "disclaimer": "अनुसंधान प्रोटोटाइप - कोई चिकित्सा उपकरण नहीं।",
        "vital_hr": "हृदय गति",
        "vital_hrv": "हृदय गति परिवर्तनशीलता",
        "vital_temp": "त्वचा का तापमान",
        "vital_gsr": "त्वचा की प्रतिक्रिया",
    },
    "fr": {
        "app_title": "Plateforme ENDO-TWIN",
        "subtitle": "Plateforme de Modélisation Physiologique Personnalisée",
        "pcos_risk": "Risque Associé au SOPK",
        "low_risk": "Risque Faible",
        "moderate_risk": "Risque Modéré",
        "elevated_risk": "Risque Élevé",
        "high_risk": "Risque Très Élevé",
        "disclaimer": "Prototype de recherche — Pas un dispositif médical.",
        "vital_hr": "Fréquence Cardiaque",
        "vital_hrv": "Variabilité de la Fréquence Cardiaque",
        "vital_temp": "Température Cutanée",
        "vital_gsr": "Réponse Galvanique de la Peau",
    },
    "zh": {
        "app_title": "ENDO-TWIN 平台",
        "subtitle": "个性化生理模型平台",
        "pcos_risk": "多囊卵巢综合征相关风险",
        "low_risk": "低风险",
        "moderate_risk": "中度风险",
        "elevated_risk": "升高风险",
        "high_risk": "高风险",
        "disclaimer": "研究原型 — 非医疗设备。",
        "vital_hr": "心率",
        "vital_hrv": "心率变异性",
        "vital_temp": "皮肤温度",
        "vital_gsr": "皮肤电反应",
    },
    "ar": {
        "app_title": "منصة إندو توين",
        "subtitle": "منصة النمذجة الفسيولوجية الشخصية",
        "pcos_risk": "المخاطر المرتبطة بمتلازمة تكيس المبايض",
        "low_risk": "منخفض المخاطر",
        "moderate_risk": "متوسط المخاطر",
        "elevated_risk": "مخاطر مرتفعة",
        "high_risk": "عالي المخاطر",
        "disclaimer": "نموذج بحثي أولي - ليس جهازًا طبيًا.",
        "vital_hr": "معدل ضربات القلب",
        "vital_hrv": "تقلب معدل ضربات القلب",
        "vital_temp": "درجة حرارة الجلد",
        "vital_gsr": "الاستجابة الجلدية الجلفانية",
    },
}


class GlobalTranslator:
    """Manages translations and population-specific WHO health benchmarks."""

    def __init__(self, default_lang: str = "en", region: str = "global"):
        self.lang = default_lang if default_lang in TRANSLATIONS else "en"
        self.region = region.lower()

    def translate(self, key: str, fallback: str = "") -> str:
        """Retrieve translated string for given key."""
        lang_dict = TRANSLATIONS.get(self.lang, TRANSLATIONS["en"])
        return lang_dict.get(key, TRANSLATIONS["en"].get(key, fallback or key))

    def evaluate_bmi_category(self, bmi: float) -> Dict[str, Any]:
        """
        Evaluate BMI according to WHO Global vs WHO Asia-Pacific standards.
        WHO Asia-Pacific cut-offs: Overweight >= 23.0, Obese >= 25.0
        WHO Global cut-offs: Overweight >= 25.0, Obese >= 30.0
        """
        if self.region in ["asia", "south_asia", "east_asia"]:
            if bmi < 18.5:
                cat = "Underweight"
            elif bmi < 23.0:
                cat = "Normal"
            elif bmi < 25.0:
                cat = "Overweight (WHO Asia-Pacific)"
            else:
                cat = "Obese (WHO Asia-Pacific)"
        else:
            if bmi < 18.5:
                cat = "Underweight"
            elif bmi < 25.0:
                cat = "Normal"
            elif bmi < 30.0:
                cat = "Overweight"
            else:
                cat = "Obese"

        return {
            "bmi": round(bmi, 2),
            "category": cat,
            "region": self.region,
            "standard": "WHO Asia-Pacific" if self.region in ["asia", "south_asia", "east_asia"] else "WHO Global",
        }
