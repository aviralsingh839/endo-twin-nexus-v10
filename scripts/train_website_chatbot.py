#!/usr/bin/env python3
"""
Train a TF-IDF + Logistic Regression intent classifier on the 10,000-row
ENDO-TWIN NEXUS Q&A dataset and export lightweight browser-ready weights to
`showcase/chatbot_model.js` (zero external runtime dependencies, works over file://).
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "data" / "chatbot_qa" / "endo_twin_qa_10k.jsonl"
MODEL_OUT = ROOT / "models" / "trained" / "chatbot_intent_model.joblib"
EVAL_OUT = ROOT / "models" / "trained" / "chatbot_eval.json"
JS_OUT = ROOT / "showcase" / "chatbot_model.js"

INTENT_ROUTES = {
    "pcos_basics_and_rotterdam": "#branches",
    "irregular_cycles_symptoms": "#trust-game",
    "lean_pcos_and_weight_myths": "#myth-flash",
    "hyperandrogenism_skin_hair": "#branches",
    "endometriosis_pain_and_flares": "#branches",
    "thyroid_fatigue_and_bbt": "#branches",
    "diabetes_insulin_resistance": "#branches",
    "autonomic_pots_dizziness": "#branches",
    "comparisons_and_differences": "#trust-game",
    "model_accuracy_and_honest_eval": "#twin",
    "xai_and_uncertainty_gate": "#pipeline",
    "wearable_hardware_and_sensors": "#hardware",
    "privacy_security_and_fhir": "#twin",
    "website_interactive_features": "#lab-sim",
    "lifestyle_stress_and_doctor_prep": "#lab-sim",
    "safety_boundaries_and_refusals": None,
    "greetings_and_platform_apps": None,
}

INTENT_FOLLOWUPS = {
    "pcos_basics_and_rotterdam": ["Can lean women get PCOS?", "How accurate is the AI model?"],
    "irregular_cycles_symptoms": ["Play the Trust Challenge Game", "Can exam stress delay my period?"],
    "lean_pcos_and_weight_myths": ["Show me the Myth Flashmenu", "What is insulin resistance?"],
    "hyperandrogenism_skin_hair": ["What are the Rotterdam 2023 criteria?", "What labs should I ask my doctor for?"],
    "endometriosis_pain_and_flares": ["Difference between PCOS and Endometriosis", "How private is my data?"],
    "thyroid_fatigue_and_bbt": ["What sensors are in the wearable?", "What labs should I ask my doctor for?"],
    "diabetes_insulin_resistance": ["Can lean girls have insulin resistance?", "Try the Live Simulator"],
    "autonomic_pots_dizziness": ["How does the ESP32-S3 wearable work?", "How does the Uncertainty Gate work?"],
    "comparisons_and_differences": ["Play the Trust Challenge Game", "What are the V10.0 honest eval scores?"],
    "model_accuracy_and_honest_eval": ["How does SHAP explainability work?", "What happens if my sensor is loose?"],
    "xai_and_uncertainty_gate": ["What are the V10.0 honest eval scores?", "Does it fake data if unplugged?"],
    "wearable_hardware_and_sensors": ["Is my cycle data kept private?", "Try the Live Simulator"],
    "privacy_security_and_fhir": ["Can I export reports for my doctor?", "What apps are included?"],
    "website_interactive_features": ["Play the Trust Challenge Game", "Show me the Myth Flashmenu"],
    "lifestyle_stress_and_doctor_prep": ["Can ENDO-TWIN diagnose me?", "How does the Uncertainty Gate work?"],
    "safety_boundaries_and_refusals": ["How can I prepare for my OB-GYN visit?", "How private is my data?"],
    "greetings_and_platform_apps": ["What is PCOS?", "How accurate is ENDO-TWIN?", "Bust common hormone myths"],
}


def main() -> None:
    rows = [json.loads(line) for line in DATASET_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    questions = [r["question"] for r in rows]
    intents = [r["intent"] for r in rows]

    # Collect unique answers per intent
    answers_by_intent: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        if r["answer"] not in answers_by_intent[r["intent"]]:
            answers_by_intent[r["intent"]].append(r["answer"])

    X_train, X_test, y_train, y_test = train_test_split(
        questions, intents, test_size=0.20, random_state=42, stratify=intents
    )

    pipe = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=900,
                sublinear_tf=True,
                lowercase=True,
                token_pattern=r"(?u)\b[a-z0-9]+\b",
            ),
        ),
        ("clf", LogisticRegression(max_iter=1000, C=4.0, random_state=42)),
    ])
    pipe.fit(X_train, y_train)

    y_pred = pipe.predict(X_test)
    acc = float(accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro"))

    MODEL_OUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, MODEL_OUT)

    eval_report = {
        "dataset": str(DATASET_PATH.relative_to(ROOT)),
        "total_rows": len(rows),
        "train_rows": len(X_train),
        "holdout_test_rows": len(X_test),
        "num_intents": len(pipe.named_steps["clf"].classes_),
        "vocab_size": len(pipe.named_steps["tfidf"].vocabulary_),
        "holdout_accuracy": round(acc, 4),
        "holdout_macro_f1": round(macro_f1, 4),
        "note": "Trained on synthetic_qa_for_chatbot_training for website chatbot intent routing.",
    }
    EVAL_OUT.write_text(json.dumps(eval_report, indent=2), encoding="utf-8")

    # Export compact browser-ready weights (exact match to sklearn TfidfVectorizer + LogisticRegression)
    vec: TfidfVectorizer = pipe.named_steps["tfidf"]
    clf: LogisticRegression = pipe.named_steps["clf"]

    vocab = {term: int(idx) for term, idx in sorted(vec.vocabulary_.items(), key=lambda kv: kv[1])}
    idf = [round(float(x), 4) for x in vec.idf_]
    classes = [str(c) for c in clf.classes_]
    coef = [[round(float(w), 4) for w in row] for row in clf.coef_]
    intercept = [round(float(b), 4) for b in clf.intercept_]

    payload = {
        "version": "10.0-qa10k",
        "trained_rows": len(X_train),
        "total_dataset_rows": len(rows),
        "holdout_accuracy": round(acc, 4),
        "holdout_macro_f1": round(macro_f1, 4),
        "vocab": vocab,
        "idf": idf,
        "classes": classes,
        "coef": coef,
        "intercept": intercept,
        "responses": {c: answers_by_intent[c] for c in classes},
        "routes": {c: INTENT_ROUTES.get(c) for c in classes},
        "followups": {c: INTENT_FOLLOWUPS.get(c, []) for c in classes},
    }

    js_content = (
        "/* Auto-generated by scripts/train_website_chatbot.py — DO NOT EDIT MANUALLY */\n"
        f"window.ENDO_TWIN_CHAT_MODEL = {json.dumps(payload, separators=(',', ':'), ensure_ascii=False)};\n"
    )
    JS_OUT.write_text(js_content, encoding="utf-8")

    print(json.dumps(eval_report, indent=2))
    print(f"Exported browser model -> {JS_OUT.relative_to(ROOT)} ({JS_OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
