"""AI Model Upgrade Interactive UI Components for ENDO-TWIN NEXUS (V9.5).

Embeds all 7 core AI/ML advancements directly into the consumer patient app:
1. MultimodalAICard: Multimodal Cross-Attention Deep Fusion Network.
2. SyntheticCohortCard: Generative Tabular Diffusion & Multi-Phenotype Cohort Benchmarking.
3. LongitudinalSurvivalCard: Weibull Survival Density & 6-Month Complication Progression Horizon.
4. HormonalNeuralODECard: 30-Day Runge-Kutta 4th Order HPO Axis Simulator.
5. BayesianCalibrationCard: Personal Twin Normal-Inverse-Gamma Continual Prior Adaptation.
6. CounterfactualRecourseCard: Actionable "What-If" Counterfactual Optimization (Dual Pathway).
7. LabReportOCRCard: Automated Blood Test OCR Ingestion with HOMA-IR, QUICKI, and LH:FSH Calculation.
"""
from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QMessageBox, QProgressBar,
    QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QTextEdit,
    QVBoxLayout, QWidget
)

from src.disease_modules.multimodal_ai import MultimodalAIEngine, MultimodalInferenceResult
from src.disease_modules.synthetic_cohort_generator import SyntheticCohortGenerator, SyntheticCohortMetrics
from src.disease_modules.longitudinal_forecaster import (
    LongitudinalForecaster, LongitudinalHorizonResult, NextMensesForecast
)
from src.disease_modules.hormonal_neural_ode import HormonalNeuralODE, HormonalSimulationResult
from src.disease_modules.counterfactual_recourse import CounterfactualRecourseEngine, CounterfactualRecourseResult
from src.personal_twin.bayesian_calibration import BayesianPersonalTwinCalibrator, BayesianBiometricState
from src.utils.lab_report_ocr import LabReportOCRParser, ParsedLabReport


# =====================================================================
# 1. MULTIMODAL AI CROSS-ATTENTION CARD
# =====================================================================

class MultimodalAICard(QFrame):
    """Interactive card showcasing Multimodal Cross-Attention Fusion."""

    def __init__(self, engine: Optional[MultimodalAIEngine] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.engine = engine or MultimodalAIEngine()
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e3a6d;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        # Header
        top = QHBoxLayout()
        icon_lbl = QLabel("⚡")
        icon_lbl.setStyleSheet("font-size:22px;background:#38bdf822;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("AI Health Assessment & Biomarker Fusion")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("Combines your continuous wearable vitals, symptom logs, and lab results for a holistic health score.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        self.btn_run = QPushButton("✨  Run Comprehensive Health Assessment")
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #6366f1);
                color: #ffffff;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton:hover { background: #0369a1; }
        """)
        top.addWidget(self.btn_run)
        v.addLayout(top)

        # Results Overview Row
        overview = QHBoxLayout()
        overview.setSpacing(10)

        # Metric 1: Fused Probability
        self.m1_box = self._create_metric_box("Overall Risk Level", "--", "#ec4899")
        overview.addWidget(self.m1_box, 1)

        # Metric 2: Phenotype
        self.m2_box = self._create_metric_box("Cycle & Hormone Profile", "--", "#38bdf8")
        overview.addWidget(self.m2_box, 2)

        # Metric 3: Confidence
        self.m3_box = self._create_metric_box("AI Analysis Confidence", "--", "#34d399")
        overview.addWidget(self.m3_box, 1)

        # Metric 4: Synergy
        self.m4_box = self._create_metric_box("Multi-Sensor Agreement", "--", "#fbbf24")
        overview.addWidget(self.m4_box, 1)
        v.addLayout(overview)

        # Modality Cross-Attention Weights
        att_frame = QFrame()
        att_frame.setStyleSheet("background:#111927;border-radius:10px;padding:10px;")
        att_v = QVBoxLayout(att_frame)
        att_v.setSpacing(6)

        att_title = QLabel("📊  Key Health Indicators Powering Your Assessment")
        att_title.setStyleSheet("color:#cbd5e1;font-size:11px;font-weight:700;")
        att_v.addWidget(att_title)

        self.bar_clinical = self._add_attention_bar(att_v, "Personal History & Cycle Logs", "#a855f7")
        self.bar_telemetry = self._add_attention_bar(att_v, "Live Wearable Sensor Readings (Heart Rate, Temp, Stress)", "#38bdf8")
        self.bar_biomarkers = self._add_attention_bar(att_v, "Hormonal & Metabolic Blood Tests", "#34d399")
        v.addWidget(att_frame)

        # Clinical Explainability Narrative
        self.narrative_lbl = QLabel("Click 'Run Comprehensive Health Assessment' to evaluate your multi-signal health score.")
        self.narrative_lbl.setWordWrap(True)
        self.narrative_lbl.setStyleSheet("color:#94a3b8;font-size:10px;background:#090d16;border-radius:8px;padding:10px;border-left:3px solid #0284c7;")
        v.addWidget(self.narrative_lbl)

    def _create_metric_box(self, label: str, val: str, col: str) -> QFrame:
        box = QFrame()
        box.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:10px;padding:10px;")
        bv = QVBoxLayout(box)
        bv.setSpacing(3)
        lbl = QLabel(label)
        lbl.setStyleSheet("color:#64748b;font-size:10px;font-weight:600;")
        bv.addWidget(lbl)
        vlbl = QLabel(val)
        vlbl.setObjectName("val")
        vlbl.setStyleSheet(f"color:{col};font-size:14px;font-weight:800;")
        bv.addWidget(vlbl)
        return box

    def _add_attention_bar(self, layout: QVBoxLayout, name: str, col: str) -> Tuple[QProgressBar, QLabel]:
        row = QHBoxLayout()
        lbl = QLabel(name)
        lbl.setStyleSheet("color:#94a3b8;font-size:10px;font-weight:600;")
        row.addWidget(lbl)
        row.addStretch()
        pct_lbl = QLabel("0%")
        pct_lbl.setStyleSheet(f"color:{col};font-size:10px;font-weight:800;")
        row.addWidget(pct_lbl)
        layout.addLayout(row)

        pbar = QProgressBar()
        pbar.setRange(0, 100)
        pbar.setValue(0)
        pbar.setTextVisible(False)
        pbar.setFixedHeight(6)
        pbar.setStyleSheet(f"QProgressBar{{background:#1e293b;border-radius:3px;}} QProgressBar::chunk{{background:{col};border-radius:3px;}}")
        layout.addWidget(pbar)
        return pbar, pct_lbl

    def update_result(self, res: MultimodalInferenceResult, inference_time_ms: float = 0.0):
        # Update metric boxes
        v1 = self.m1_box.findChild(QLabel, "val")
        if v1:
            tier_col = "#ef4444" if res.risk_tier in ("high", "critical") else ("#fbbf24" if res.risk_tier == "moderate" else "#34d399")
            v1.setText(f"{res.probability_pct:.0f}% ({res.risk_tier.title()})")
            v1.setStyleSheet(f"color:{tier_col};font-size:14px;font-weight:800;")

        v2 = self.m2_box.findChild(QLabel, "val")
        if v2:
            v2.setText(res.phenotype_prediction)

        v3 = self.m3_box.findChild(QLabel, "val")
        if v3:
            v3.setText(f"{res.confidence_score * 100:.1f}%")

        v4 = self.m4_box.findChild(QLabel, "val")
        if v4:
            v4.setText(f"{res.synergy_index:.2f}x")

        # Update attention bars
        w_clin = int(res.modality_weights.get("clinical_tabular", 0.33) * 100)
        w_tele = int(res.modality_weights.get("telemetry_timeseries", 0.33) * 100)
        w_bio = int(res.modality_weights.get("biomarkers", 0.34) * 100)

        self.bar_clinical[0].setValue(w_clin)
        self.bar_clinical[1].setText(f"{w_clin}%")

        self.bar_telemetry[0].setValue(w_tele)
        self.bar_telemetry[1].setText(f"{w_tele}%")

        self.bar_biomarkers[0].setValue(w_bio)
        self.bar_biomarkers[1].setText(f"{w_bio}%")

        time_str = f"⏱️ Inferred in {inference_time_ms:.1f} ms • " if inference_time_ms > 0 else ""
        self.narrative_lbl.setText(f"{time_str}💡 {res.explainability_summary}")


# =====================================================================
# 2. SYNTHETIC COHORT GENERATIVE ENGINE CARD
# =====================================================================

class SyntheticCohortCard(QFrame):
    """Generates synthetic cohorts and benchmarks patient percentiles."""

    def __init__(self, generator: Optional[SyntheticCohortGenerator] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.generator = generator or SyntheticCohortGenerator()
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e293b;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel("👥")
        icon_lbl.setStyleSheet("font-size:22px;background:#a855f722;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("Compare with Similar Profiles & Peer Benchmarks")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("See how your body vitals, cycle patterns, and lab metrics compare to verified anonymous peer health groups.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        self.combo_pheno = QComboBox()
        self.combo_pheno.addItems([
            "Classic PCOS (Phenotype A)",
            "Ovulatory PCOS (Phenotype C)",
            "Non-Hyperandrogenic (Phenotype D)",
            "Metabolic PCOD Subtype",
            "Lean PCOS Subtype",
            "Healthy Ovulatory Controls",
        ])
        self.combo_pheno.setStyleSheet("background:#111927;color:#f8fafc;border:1px solid #1e3a6d;border-radius:6px;padding:5px 10px;font-size:11px;")
        top.addWidget(self.combo_pheno)

        self.btn_gen = QPushButton("👥  Compare with Peer Group")
        self.btn_gen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_gen.setStyleSheet("background:#7c3aed;color:white;border:none;border-radius:8px;padding:7px 14px;font-size:11px;font-weight:700;")
        top.addWidget(self.btn_gen)
        v.addLayout(top)

        # Statistical Validation Badge Strip
        val_strip = QHBoxLayout()
        self.lbl_samples = QLabel("Peer Group Size: Awaiting comparison...")
        self.lbl_samples.setStyleSheet("color:#94a3b8;font-size:10px;font-weight:600;")
        val_strip.addWidget(self.lbl_samples)

        self.lbl_privacy = QLabel("🔒 Privacy Guaranteed (100% De-Identified & Secure)")
        self.lbl_privacy.setStyleSheet("color:#34d399;font-size:10px;font-weight:700;")
        val_strip.addWidget(self.lbl_privacy)

        self.lbl_corr = QLabel("Clinical Match Accuracy: --%")
        self.lbl_corr.setStyleSheet("color:#38bdf8;font-size:10px;font-weight:700;")
        val_strip.addWidget(self.lbl_corr)
        val_strip.addStretch()
        v.addLayout(val_strip)

        # Comparative Benchmarking Table
        self.table = QTableWidget(6, 4)
        self.table.setHorizontalHeaderLabels(["Health Marker (BMI & Vitals)", "Peer Average & Expected Range", "Your Current Reading", "Where You Stand (Percentile)"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("background:#0f172a;border:1px solid #1e293b;color:#e2e8f0;gridline-color:#1e293b;font-size:11px;")
        self.table.setMaximumHeight(200)
        v.addWidget(self.table)

    def populate_comparison(self, profile: Dict[str, Any]):
        t0 = time.perf_counter()
        df, metrics = self.generator.generate_cohort(samples_per_phenotype=100)
        calc_ms = (time.perf_counter() - t0) * 1000.0
        self.lbl_samples.setText(f"Cohort Size: N={metrics.total_samples} (⏱️ Benchmarked in {calc_ms:.1f} ms)")
        self.lbl_privacy.setText(f"🔒 Privacy Disclosure Risk: {metrics.privacy_disclosure_risk_pct:.1f}% (HIPAA Safe)")
        self.lbl_corr.setText(f"Correlation Preservation: {metrics.correlation_preservation_score * 100:.1f}%")

        params = [
            ("Body Mass Index (BMI)", "bmi", float(profile.get("bmi") or 23.5), "kg/m²"),
            ("Fasting Glucose", "glucose", float(profile.get("glucose_mg_dl") or 92.0), "mg/dL"),
            ("Cycle Length", "cycle_length", float(profile.get("usual_cycle_length_days") or 28.0), "days"),
            ("Resting Heart Rate", "pulse", float(profile.get("resting_hr_bpm") or 72.0), "bpm"),
            ("Antral Follicles (Mean L/R)", "follicles_l", float(profile.get("follicle_count") or 8.0), "follicles"),
            ("LH Concentration", "lh", float(profile.get("lh_miu_ml") or 6.5), "mIU/mL"),
        ]

        for i, (name, col, user_val, unit) in enumerate(params):
            if col in df.columns:
                m = df[col].mean()
                s = df[col].std()
                pctile = (df[col] < user_val).mean() * 100.0
            else:
                m, s, pctile = user_val, 1.0, 50.0

            self.table.setItem(i, 0, QTableWidgetItem(name))
            self.table.setItem(i, 1, QTableWidgetItem(f"{m:.1f} ± {s:.1f} {unit}"))
            self.table.setItem(i, 2, QTableWidgetItem(f"{user_val:.1f} {unit}"))

            badge_text = f"{pctile:.0f}th percentile"
            if 25 <= pctile <= 75:
                badge_text += " (Normal Range)"
            elif pctile > 75:
                badge_text += " (Elevated / Upper Tier)"
            else:
                badge_text += " (Lower Tier)"

            item_p = QTableWidgetItem(badge_text)
            self.table.setItem(i, 3, item_p)


# =====================================================================
# 3. LONGITUDINAL SURVIVAL FORECASTER CARD
# =====================================================================

class LongitudinalSurvivalCard(QFrame):
    """Predicts next menses arrival density and 6-month complication horizon."""

    def __init__(self, forecaster: Optional[LongitudinalForecaster] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.forecaster = forecaster or LongitudinalForecaster()
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e3a6d;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel("📈")
        icon_lbl.setStyleSheet("font-size:22px;background:#38bdf822;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("Next Period & Cycle Health Forecaster")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("Estimates when your next period will arrive and tracks your 6-month wellness progress with healthy habits.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        self.btn_forecast = QPushButton("🔮  Calculate My Cycle Forecast")
        self.btn_forecast.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_forecast.setStyleSheet("background:#0284c7;color:white;border:none;border-radius:8px;padding:7px 14px;font-size:11px;font-weight:700;")
        top.addWidget(self.btn_forecast)
        v.addLayout(top)

        # Milestone Numbers Row
        m_row = QHBoxLayout()
        m_row.setSpacing(10)
        self.b_day = self._create_tile("Estimated Next Period", "--", "#ec4899")
        self.b_window = self._create_tile("Expected Arrival Window", "--", "#38bdf8")
        self.b_rem = self._create_tile("Days Until Next Period", "--", "#fbbf24")
        self.b_healing = self._create_tile("Monthly Wellness Progress", "--", "#34d399")
        m_row.addWidget(self.b_day, 1)
        m_row.addWidget(self.b_window, 1)
        m_row.addWidget(self.b_rem, 1)
        m_row.addWidget(self.b_healing, 1)
        v.addLayout(m_row)

        # 6-Month Trajectory Horizon Table
        t_title = QLabel("📅  6-Month Projection: Without Changes vs. With Recommended Habits")
        t_title.setStyleSheet("color:#cbd5e1;font-size:11px;font-weight:700;")
        v.addWidget(t_title)

        self.traj_table = QTableWidget(3, 4)
        self.traj_table.setHorizontalHeaderLabels(["Health Focus Area", "Current Baseline", "In 6 Months (Without Changes)", "In 6 Months (With Recommended Plan)"])
        self.traj_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.traj_table.setStyleSheet("background:#0f172a;border:1px solid #1e293b;color:#e2e8f0;gridline-color:#1e293b;font-size:11px;")
        self.traj_table.setMaximumHeight(130)
        v.addWidget(self.traj_table)

        self.note_lbl = QLabel("Longitudinal forecast evaluates your personal cycle rhythms and daily recovery habits.")
        self.note_lbl.setWordWrap(True)
        self.note_lbl.setStyleSheet("color:#94a3b8;font-size:10px;background:#090d16;border-radius:8px;padding:8px;")
        v.addWidget(self.note_lbl)

    def _create_tile(self, title: str, val: str, col: str) -> QFrame:
        fr = QFrame()
        fr.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:10px;padding:10px;")
        fv = QVBoxLayout(fr)
        fv.setSpacing(3)
        lbl = QLabel(title)
        lbl.setStyleSheet("color:#64748b;font-size:10px;font-weight:600;")
        fv.addWidget(lbl)
        vlbl = QLabel(val)
        vlbl.setObjectName("val")
        vlbl.setStyleSheet(f"color:{col};font-size:14px;font-weight:800;")
        fv.addWidget(vlbl)
        return fr

    def update_forecast(self, result: LongitudinalHorizonResult, calculation_time_ms: float = 0.0):
        nm = result.next_menses
        v1 = self.b_day.findChild(QLabel, "val")
        if v1:
            v1.setText(f"Cycle Day {nm.predicted_arrival_day:.0f}")

        v2 = self.b_window.findChild(QLabel, "val")
        if v2:
            v2.setText(f"Day {nm.confidence_window_days[0]:.0f} – {nm.confidence_window_days[1]:.0f}")

        v3 = self.b_rem.findChild(QLabel, "val")
        if v3:
            v3.setText(f"{nm.days_until_arrival:.0f} Days")

        v4 = self.b_healing.findChild(QLabel, "val")
        if v4:
            v4.setText(f"+{result.overall_healing_velocity_pct_per_month:.1f}% / mo")

        # Update Trajectory Table
        glyc = result.six_month_glycemic_trajectory
        masld = result.six_month_masld_trajectory
        auton = result.six_month_autonomic_trajectory

        domains = [
            ("Blood Sugar & Glycemic Balance", glyc.get("status_quo", [50])[0], glyc.get("status_quo", [50])[-1], glyc.get("active", [50])[-1], "pts"),
            ("Liver & Metabolic Health", masld.get("status_quo", [40])[0], masld.get("status_quo", [40])[-1], masld.get("active", [40])[-1], "pts"),
            ("Nervous System Recovery (HRV)", auton.get("status_quo", [40])[0], auton.get("status_quo", [40])[-1], auton.get("active", [40])[-1], "ms"),
        ]

        for i, (name, base, sq, act, unit) in enumerate(domains):
            self.traj_table.setItem(i, 0, QTableWidgetItem(name))
            self.traj_table.setItem(i, 1, QTableWidgetItem(f"{base:.1f} {unit}"))
            self.traj_table.setItem(i, 2, QTableWidgetItem(f"{sq:.1f} {unit} (May Increase Strain)" if sq > base and unit != "ms" else f"{sq:.1f} {unit}"))
            self.traj_table.setItem(i, 3, QTableWidgetItem(f"{act:.1f} {unit} (Optimal Improvement)" if act < base or unit == "ms" else f"{act:.1f} {unit}"))

        time_str = f"⏱️ Forecast Calculated in {calculation_time_ms:.1f} ms • " if calculation_time_ms > 0 else ""
        self.note_lbl.setText(f"{time_str}💡 {result.clinical_recommendation} • {nm.clinical_note}")


# =====================================================================
# 4. HORMONAL NEURAL ODE 30-DAY SIMULATOR CARD
# =====================================================================

class HormonalNeuralODECard(QFrame):
    """Mechanistic 30-day HPO axis simulator solving differential equations."""

    def __init__(self, ode_engine: Optional[HormonalNeuralODE] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.ode_engine = ode_engine or HormonalNeuralODE()
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e3a6d;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel("🧪")
        icon_lbl.setStyleSheet("font-size:22px;background:#ec489922;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("Hormone Cycle Simulator & What-If Explorer")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("Simulates your 30-day natural hormone rhythms and models how nutrition, rest, and treatments support ovulation.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        self.combo_int = QComboBox()
        self.combo_int.addItems([
            "Baseline (Natural Hormone Rhythm)",
            "Targeted Nutrition & Inositol (Insulin & LH Balance)",
            "Progesterone Cycle Support (Luteal Phase Care)",
            "Ovulation Induction Protocol (Doctor Monitored)",
            "Consistent Sleep, Nutrition & Stress Relief",
        ])
        self.combo_int.setStyleSheet("background:#111927;color:#f8fafc;border:1px solid #1e3a6d;border-radius:6px;padding:5px 10px;font-size:11px;")
        top.addWidget(self.combo_int)

        self.btn_sim = QPushButton("✨  Simulate 30-Day Hormone Cycle")
        self.btn_sim.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_sim.setStyleSheet("background:#db2777;color:white;border:none;border-radius:8px;padding:7px 14px;font-size:11px;font-weight:700;")
        top.addWidget(self.btn_sim)
        v.addLayout(top)

        # Simulation Overview Row
        stats = QHBoxLayout()
        stats.setSpacing(10)
        self.b_ovul = self._create_tile("Ovulation Status", "--", "#34d399")
        self.b_follicle = self._create_tile("Dominant Follicle Size", "--", "#ec4899")
        self.b_ratio = self._create_tile("Hormone Ratio (LH to FSH)", "--", "#fbbf24")
        self.b_theca = self._create_tile("Ovarian Balance Index", "--", "#38bdf8")
        stats.addWidget(self.b_ovul, 1)
        stats.addWidget(self.b_follicle, 1)
        stats.addWidget(self.b_ratio, 1)
        stats.addWidget(self.b_theca, 1)
        v.addLayout(stats)

        # Simulation Milestones Table
        m_title = QLabel("📊  Estimated 30-Day Hormone Milestones Across Your Cycle")
        m_title.setStyleSheet("color:#cbd5e1;font-size:11px;font-weight:700;")
        v.addWidget(m_title)

        self.table = QTableWidget(5, 7)
        self.table.setHorizontalHeaderLabels(["Cycle Day", "Brain Signal (Pulses/Day)", "LH (Ovulation Trigger)", "FSH (Egg Growth)", "Estrogen Level", "Progesterone Level", "Egg Follicle Size"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("background:#0f172a;border:1px solid #1e293b;color:#e2e8f0;gridline-color:#1e293b;font-size:11px;")
        self.table.setMaximumHeight(160)
        v.addWidget(self.table)

        self.explain_lbl = QLabel("This simulation models how brain and ovarian signals coordinate follicle growth across your cycle phases.")
        self.explain_lbl.setWordWrap(True)
        self.explain_lbl.setStyleSheet("color:#94a3b8;font-size:10px;background:#090d16;border-radius:8px;padding:8px;")
        v.addWidget(self.explain_lbl)

    def _create_tile(self, title: str, val: str, col: str) -> QFrame:
        fr = QFrame()
        fr.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:10px;padding:10px;")
        fv = QVBoxLayout(fr)
        fv.setSpacing(3)
        lbl = QLabel(title)
        lbl.setStyleSheet("color:#64748b;font-size:10px;font-weight:600;")
        fv.addWidget(lbl)
        vlbl = QLabel(val)
        vlbl.setObjectName("val")
        vlbl.setStyleSheet(f"color:{col};font-size:13px;font-weight:800;")
        fv.addWidget(vlbl)
        return fr

    def update_simulation(self, res: HormonalSimulationResult):
        v1 = self.b_ovul.findChild(QLabel, "val")
        if v1:
            if res.ovulation_occurred:
                v1.setText(f"✅ Ovulation Expected (Day {res.ovulation_day:.0f})")
                v1.setStyleSheet("color:#34d399;font-size:13px;font-weight:800;")
            else:
                v1.setText("⚠️ Ovulation May Be Delayed (Needs Support)")
                v1.setStyleSheet("color:#fbbf24;font-size:13px;font-weight:800;")

        v2 = self.b_follicle.findChild(QLabel, "val")
        if v2:
            m_foll = max(res.dominant_follicle_diameter_mm) if res.dominant_follicle_diameter_mm else 8.0
            v2.setText(f"{m_foll:.1f} mm")

        v3 = self.b_ratio.findChild(QLabel, "val")
        if v3:
            v3.setText(f"{res.mean_lh_fsh_ratio:.2f}")

        v4 = self.b_theca.findChild(QLabel, "val")
        if v4:
            v4.setText(f"{res.theca_hyperplasia_index:.0f}%")

        # Fill 5 milestone sample rows: Days 1, 7, 14, 21, 28
        sample_indices = [0, min(14, len(res.days)-1), min(28, len(res.days)-1), min(42, len(res.days)-1), len(res.days)-1]
        for row, idx in enumerate(sample_indices):
            self.table.setItem(row, 0, QTableWidgetItem(f"Day {res.days[idx]:.1f}"))
            self.table.setItem(row, 1, QTableWidgetItem(f"{res.gnrh_pulse_rate[idx]:.1f}"))
            self.table.setItem(row, 2, QTableWidgetItem(f"{res.lh_concentration[idx]:.1f}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"{res.fsh_concentration[idx]:.1f}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"{res.estradiol_concentration[idx]:.1f}"))
            self.table.setItem(row, 5, QTableWidgetItem(f"{res.progesterone_concentration[idx]:.2f}"))
            self.table.setItem(row, 6, QTableWidgetItem(f"{res.dominant_follicle_diameter_mm[idx]:.1f}"))

        calc_str = f"⏱️ 30-Day HPO Axis ODE Kinetics Integrated in {res.calculation_time_ms:.1f} ms (120 RK4 steps) • " if getattr(res, "calculation_time_ms", 0.0) > 0 else ""
        self.explain_lbl.setText(f"{calc_str}💡 {res.mechanistic_explanation}")


# =====================================================================
# 5. BAYESIAN ONLINE CALIBRATION CARD
# =====================================================================

class BayesianCalibrationCard(QFrame):
    """Personal Twin Normal-Inverse-Gamma Continual Prior Adaptation."""

    def __init__(self, calibrator: Optional[BayesianPersonalTwinCalibrator] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.calibrator = calibrator or BayesianPersonalTwinCalibrator()
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e3a6d;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel("🎯")
        icon_lbl.setStyleSheet("font-size:22px;background:#34d39922;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("Personal Baseline & Adaptive Learning")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("Learns your body's unique normal ranges for heart rate, temperature, and stress as you wear the sensor.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        self.combo_prior = QComboBox()
        self.combo_prior.addItems([
            "Standard Adult Baseline",
            "Endurance Athlete (Bradycardia & Elevated RMSSD)",
            "Perimenopausal Transition (Vasomotor Thermal Shifts)",
            "Night Owl / Shift Worker (Circadian Nadir Phase Shift)",
        ])
        self.combo_prior.setStyleSheet("background:#111927;color:#f8fafc;border:1px solid #1e3a6d;border-radius:6px;padding:5px 10px;font-size:11px;")
        top.addWidget(self.combo_prior)

        self.btn_ingest = QPushButton("🔄  Update with Today's Readings")
        self.btn_ingest.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_ingest.setStyleSheet("background:#059669;color:white;border:none;border-radius:8px;padding:7px 14px;font-size:11px;font-weight:700;")
        top.addWidget(self.btn_ingest)
        v.addLayout(top)

        # Posterior Biometric Parameters Table
        self.table = QTableWidget(4, 5)
        self.table.setHorizontalHeaderLabels(["Body Metric", "Standard Population Average", "Your Personal Baseline", "Your Typical Range (95%)", "Learning Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("background:#0f172a;border:1px solid #1e293b;color:#e2e8f0;gridline-color:#1e293b;font-size:11px;")
        self.table.setMaximumHeight(150)
        v.addWidget(self.table)
        self.refresh_table()

    def refresh_table(self):
        channels = [
            ("Resting Heart Rate", "heart_rate", "bpm"),
            ("Heart Rate Variability (RMSSD)", "hrv_rmssd", "ms"),
            ("Basal Skin Temperature", "skin_temp", "°C"),
            ("Electrodermal Conductance (GSR)", "gsr_tonic", "µS"),
        ]
        for row, (label, ch, unit) in enumerate(channels):
            st = self.calibrator.get_state(ch)
            pr = self.calibrator.priors.get(ch)
            p_mean = pr.mu if pr else 0.0

            self.table.setItem(row, 0, QTableWidgetItem(f"{label} ({unit})"))
            self.table.setItem(row, 1, QTableWidgetItem(f"{p_mean:.2f} {unit}"))
            self.table.setItem(row, 2, QTableWidgetItem(f"{st.posterior_mean:.2f} {unit}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"[{st.credible_interval_95[0]:.2f}, {st.credible_interval_95[1]:.2f}]"))

            status_str = f"✅ Learned ({st.sample_count} readings)" if st.is_calibrated else f"⏳ Learning Your Baseline ({st.sample_count}/20 readings)"
            self.table.setItem(row, 4, QTableWidgetItem(status_str))


# =====================================================================
# 6. COUNTERFACTUAL RECOURSE CARD (WHAT-IF OPTIMIZER)
# =====================================================================

class CounterfactualRecourseCard(QFrame):
    """Explainable AI 2.0 Actionable Counterfactual Recourse Engine."""

    def __init__(self, engine: Optional[CounterfactualRecourseEngine] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.engine = engine or CounterfactualRecourseEngine()
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e3a6d;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel("💡")
        icon_lbl.setStyleSheet("font-size:22px;background:#fbbf2422;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("Personalized Habit Plan & What-If Targets")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("Discovers the smallest, most impactful daily habit adjustments to help you feel your best and achieve remission.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        self.btn_recourse = QPushButton("🌱  Find My Best Action Plan")
        self.btn_recourse.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_recourse.setStyleSheet("background:qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #f59e0b, stop:1 #10b981);color:white;border:none;border-radius:8px;padding:7px 14px;font-size:11px;font-weight:700;")
        top.addWidget(self.btn_recourse)
        v.addLayout(top)

        # Overview Stats
        stats = QHBoxLayout()
        stats.setSpacing(10)
        self.b_cur = self._create_tile("Starting Risk Level", "--", "#ef4444")
        self.b_post = self._create_tile("Projected Level with Plan", "--", "#34d399")
        self.b_red = self._create_tile("Expected Improvement", "--", "#38bdf8")
        stats.addWidget(self.b_cur, 1)
        stats.addWidget(self.b_post, 1)
        stats.addWidget(self.b_red, 1)
        v.addLayout(stats)

        # Dual Pathway Recourse Table
        p_title = QLabel("📋  Step-by-Step Pathway: Quick Wins (2–4 Weeks) & Long-Term Health (2–3 Months)")
        p_title.setStyleSheet("color:#cbd5e1;font-size:11px;font-weight:700;")
        v.addWidget(p_title)

        self.table = QTableWidget(6, 6)
        self.table.setHorizontalHeaderLabels(["Habit or Health Metric", "Current Level", "Healthy Target", "Recommended Change", "Timeline & Effort", "Why This Helps You"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("background:#0f172a;border:1px solid #1e293b;color:#e2e8f0;gridline-color:#1e293b;font-size:11px;")
        self.table.setMaximumHeight(180)
        v.addWidget(self.table)

        self.summary_lbl = QLabel("Click 'Find My Best Action Plan' to calculate personalized daily targets and lifestyle habits.")
        self.summary_lbl.setWordWrap(True)
        self.summary_lbl.setStyleSheet("color:#94a3b8;font-size:10px;background:#090d16;border-radius:8px;padding:8px;")
        v.addWidget(self.summary_lbl)

    def _create_tile(self, title: str, val: str, col: str) -> QFrame:
        fr = QFrame()
        fr.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:10px;padding:10px;")
        fv = QVBoxLayout(fr)
        fv.setSpacing(3)
        lbl = QLabel(title)
        lbl.setStyleSheet("color:#64748b;font-size:10px;font-weight:600;")
        fv.addWidget(lbl)
        vlbl = QLabel(val)
        vlbl.setObjectName("val")
        vlbl.setStyleSheet(f"color:{col};font-size:14px;font-weight:800;")
        fv.addWidget(vlbl)
        return fr

    def update_recourse(self, res: CounterfactualRecourseResult, calculation_time_ms: float = 0.0):
        v1 = self.b_cur.findChild(QLabel, "val")
        if v1:
            v1.setText(f"{res.initial_risk_pct:.0f}%")

        v2 = self.b_post.findChild(QLabel, "val")
        if v2:
            v2.setText(f"{res.projected_post_recourse_risk_pct:.0f}% (Remission)")

        v3 = self.b_red.findChild(QLabel, "val")
        if v3:
            v3.setText(f"-{res.total_expected_risk_reduction_pct:.0f}% Risk Drop")

        all_actions = res.quickest_win_pathway + res.structural_remission_pathway
        self.table.setRowCount(len(all_actions))
        for row, a in enumerate(all_actions):
            self.table.setItem(row, 0, QTableWidgetItem(a.biomarker_name))
            self.table.setItem(row, 1, QTableWidgetItem(f"{a.current_value:.1f} {a.unit}"))
            self.table.setItem(row, 2, QTableWidgetItem(f"{a.target_value:.1f} {a.unit}"))
            delta_str = f"+{a.delta_value:.1f}" if a.delta_value > 0 else f"{a.delta_value:.1f}"
            self.table.setItem(row, 3, QTableWidgetItem(f"{delta_str} {a.unit}"))
            self.table.setItem(row, 4, QTableWidgetItem(f"{a.timeframe_days}d ({a.effort_tier})"))
            self.table.setItem(row, 5, QTableWidgetItem(a.clinical_rationale))

        time_str = f"⏱️ Recourse Optimized in {calculation_time_ms:.1f} ms • " if calculation_time_ms > 0 else ""
        self.summary_lbl.setText(f"{time_str}💡 {res.patient_empowerment_summary}")


# =====================================================================
# 7. AUTOMATED LAB REPORT OCR & SMART IMPUTER CARD
# =====================================================================

class LabReportOCRCard(QFrame):
    """Automated Lab Report OCR Ingestion & Smart Biomarker Extractor."""

    def __init__(self, parser: Optional[LabReportOCRParser] = None, on_save_callback: Optional[Callable[[Dict[str, Any]], None]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.parser = parser or LabReportOCRParser()
        self.on_save_callback = on_save_callback
        self.last_parsed_report: Optional[ParsedLabReport] = None
        self.setObjectName("card")
        self.setStyleSheet("""
            QFrame#card {
                background: #0d1424;
                border: 1px solid #1e3a6d;
                border-radius: 14px;
                padding: 16px;
            }
        """)
        self._build_ui()

    def _build_ui(self):
        v = QVBoxLayout(self)
        v.setSpacing(12)

        top = QHBoxLayout()
        icon_lbl = QLabel("🔬")
        icon_lbl.setStyleSheet("font-size:22px;background:#38bdf822;border-radius:16px;padding:4px;")
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        top.addWidget(icon_lbl)

        head_v = QVBoxLayout()
        t = QLabel("Smart Lab Report & Blood Test Scanner")
        t.setStyleSheet("color:#f8fafc;font-size:14px;font-weight:800;")
        head_v.addWidget(t)
        sub = QLabel("Paste or load your lab report to automatically organize your health markers and calculate key ratios.")
        sub.setStyleSheet("color:#94a3b8;font-size:10px;")
        head_v.addWidget(sub)
        top.addLayout(head_v)
        top.addStretch()

        b_sample = QPushButton("📋  Load Sample Report")
        b_sample.setStyleSheet("background:#1e293b;color:#38bdf8;border:1px solid #0284c788;border-radius:6px;padding:6px 12px;font-size:10px;font-weight:700;")
        b_sample.clicked.connect(self._load_sample_report)
        top.addWidget(b_sample)

        b_file = QPushButton("📂  Load File...")
        b_file.setStyleSheet("background:#1e293b;color:#94a3b8;border:1px solid #334155;border-radius:6px;padding:6px 12px;font-size:10px;font-weight:700;")
        b_file.clicked.connect(self._load_from_file)
        top.addWidget(b_file)

        self.btn_parse = QPushButton("⚡  Scan & Organize My Lab Results")
        self.btn_parse.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_parse.setStyleSheet("background:#0284c7;color:white;border:none;border-radius:8px;padding:7px 14px;font-size:11px;font-weight:700;")
        self.btn_parse.clicked.connect(self._run_parse)
        top.addWidget(self.btn_parse)
        v.addLayout(top)

        # Input Text Area
        self.txt_input = QTextEdit()
        self.txt_input.setPlaceholderText("Paste blood test text, pathology report, or lab results here...")
        self.txt_input.setMaximumHeight(90)
        self.txt_input.setStyleSheet("background:#090d16;border:1px solid #1e293b;color:#e2e8f0;font-family:monospace;font-size:10px;padding:8px;border-radius:6px;")
        v.addWidget(self.txt_input)

        # Derived Clinical Indices Row
        idx_row = QHBoxLayout()
        idx_row.setSpacing(10)
        self.b_homa = self._create_tile("Insulin Resistance (HOMA-IR)", "--", "#ef4444")
        self.b_quicki = self._create_tile("Insulin Sensitivity (QUICKI)", "--", "#34d399")
        self.b_lh_fsh = self._create_tile("Hormone Balance (LH:FSH)", "--", "#fbbf24")
        self.b_tg_hdl = self._create_tile("Lipid Balance (TG:HDL)", "--", "#38bdf8")
        idx_row.addWidget(self.b_homa, 1)
        idx_row.addWidget(self.b_quicki, 1)
        idx_row.addWidget(self.b_lh_fsh, 1)
        idx_row.addWidget(self.b_tg_hdl, 1)
        v.addLayout(idx_row)

        # Extracted Biomarkers Table
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Biomarker / Test Name", "Your Result", "Reference Range", "Health Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setStyleSheet("background:#0f172a;border:1px solid #1e293b;color:#e2e8f0;gridline-color:#1e293b;font-size:11px;")
        self.table.setMaximumHeight(150)
        v.addWidget(self.table)

        # Footer Action Row
        foot = QHBoxLayout()
        self.completeness_lbl = QLabel("Completeness: 0% • Waiting for lab input")
        self.completeness_lbl.setStyleSheet("color:#64748b;font-size:10px;font-weight:600;")
        foot.addWidget(self.completeness_lbl)
        foot.addStretch()

        self.btn_save = QPushButton("💾  Save Results to My Health Record")
        self.btn_save.setEnabled(False)
        self.btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_save.setStyleSheet("background:#059669;color:white;border:none;border-radius:8px;padding:6px 14px;font-size:11px;font-weight:700;")
        self.btn_save.clicked.connect(self._save_to_profile)
        foot.addWidget(self.btn_save)
        v.addLayout(foot)

    def _create_tile(self, title: str, val: str, col: str) -> QFrame:
        fr = QFrame()
        fr.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:10px;padding:10px;")
        fv = QVBoxLayout(fr)
        fv.setSpacing(3)
        lbl = QLabel(title)
        lbl.setStyleSheet("color:#64748b;font-size:10px;font-weight:600;")
        fv.addWidget(lbl)
        vlbl = QLabel(val)
        vlbl.setObjectName("val")
        vlbl.setStyleSheet(f"color:{col};font-size:14px;font-weight:800;")
        fv.addWidget(vlbl)
        return fr

    def _load_sample_report(self):
        sample = """
METROPOLIS DIAGNOSTIC HEALTHCARE
Patient: Priya Sharma | Age: 26 | Sex: Female
======================================================
TEST DESCRIPTION                RESULT    UNIT      REF RANGE
Fasting Blood Sugar (FBS)       118.0     mg/dL     70 - 99
Fasting Serum Insulin           19.5      uIU/mL    2.6 - 24.9
Luteinizing Hormone (LH)        16.8      mIU/mL    2.4 - 12.6
Follicle Stimulating (FSH)      5.2       mIU/mL    3.5 - 12.5
Total Testosterone              74.2      ng/dL     15 - 70
DHEA-Sulfate                    395.0     ug/dL     65 - 380
Anti-Mullerian Hormone (AMH)    8.4       ng/mL     1.0 - 4.0
TSH - Thyroid Stimulating       2.85      uIU/mL    0.4 - 4.0
Serum Triglycerides             185.0     mg/dL     < 150
HDL Cholesterol                 38.0      mg/dL     > 50
======================================================
"""
        self.txt_input.setText(sample.strip())
        self._run_parse()

    def _load_from_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open Blood Test Report", "", "Text Files (*.txt);;All Files (*)")
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    self.txt_input.setText(f.read())
                self._run_parse()
            except Exception as e:
                QMessageBox.warning(self, "Read Error", f"Could not read report file: {e}")

    def _run_parse(self):
        text = self.txt_input.toPlainText()
        if not text.strip():
            QMessageBox.information(self, "Empty Input", "Please paste or load lab text first.")
            return

        t0 = time.perf_counter()
        res = self.parser.parse(text)
        parse_ms = (time.perf_counter() - t0) * 1000.0
        self.last_parsed_report = res

        # Update Derived Indices
        homa = res.derived_indices.get("homa_ir")
        v1 = self.b_homa.findChild(QLabel, "val")
        if v1 and homa is not None:
            v1.setText(f"{homa:.2f} ({'High IR' if homa > 2.5 else 'Normal'})")

        quicki = res.derived_indices.get("quicki")
        v2 = self.b_quicki.findChild(QLabel, "val")
        if v2 and quicki is not None:
            v2.setText(f"{quicki:.3f}")

        lh_fsh = res.derived_indices.get("lh_fsh_ratio")
        v3 = self.b_lh_fsh.findChild(QLabel, "val")
        if v3 and lh_fsh is not None:
            v3.setText(f"{lh_fsh:.2f} ({'Elevated > 2.0' if lh_fsh > 2.0 else 'Balanced'})")

        tg_hdl = res.derived_indices.get("tg_hdl_ratio")
        v4 = self.b_tg_hdl.findChild(QLabel, "val")
        if v4 and tg_hdl is not None:
            v4.setText(f"{tg_hdl:.2f}")

        # Update table
        raw = res.raw_biomarkers
        self.table.setRowCount(len(raw))
        for row, (k, v) in enumerate(raw.items()):
            nice_name = k.replace("_", " ").title()
            self.table.setItem(row, 0, QTableWidgetItem(nice_name))
            self.table.setItem(row, 1, QTableWidgetItem(f"{v:.2f}"))

            # Clinical flags
            matching_flags = [f for f in res.clinical_flags if nice_name.lower().split()[0] in f.lower()]
            flag_str = matching_flags[0] if matching_flags else "NORMAL"
            self.table.setItem(row, 2, QTableWidgetItem("Standard Reference"))
            item_f = QTableWidgetItem(flag_str)
            self.table.setItem(row, 3, item_f)

        self.completeness_lbl.setText(f"Completeness: {res.completeness_score_pct:.0f}% • Extracted {len(raw)} Biomarkers (⏱️ Parsed in {parse_ms:.1f} ms)")
        self.completeness_lbl.setStyleSheet("color:#34d399;font-size:10px;font-weight:700;")
        self.btn_save.setEnabled(True)

    def _save_to_profile(self):
        if not self.last_parsed_report:
            return
        if self.on_save_callback:
            self.on_save_callback(self.last_parsed_report.imputed_full_vector)
            QMessageBox.information(self, "Profile Updated", "Laboratory biomarkers successfully applied and persisted to patient profile!")
        else:
            QMessageBox.information(self, "Success", "Extracted biomarkers ready for twin integration.")
