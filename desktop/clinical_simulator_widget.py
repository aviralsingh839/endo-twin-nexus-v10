"""Interactive Clinical Simulator & Explainable AI Widget for ENDO-TWIN NEXUS.

Provides live interactive parameter tuning (sliders & checkboxes), instant multi-model
ensemble prediction, live Rotterdam 2023 guideline categorization, 5-domain complication
risk meters, XAI biomarker attribution waterfall, Ultrasound CV integration, and one-click
tamper-evident PDF clinical dossier generation.
"""
from __future__ import annotations

import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.disease_modules.cycle_forecaster import CycleForecaster
from src.disease_modules.pcos_ai_inference import BENCHMARK_SUBJECTS, PCOSAIPredictor
from src.disease_modules.ultrasound_cv_ai import UltrasoundFollicleAnalyzer
from src.utils.pdf_clinical_dossier import ClinicalDossierPDFGenerator


class ClinicalSimulatorWidget(QWidget):
    """Desktop workstation tab providing real-time clinical simulation and diagnostics."""

    def __init__(self, root_dir: Path, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.root_dir = Path(root_dir)
        self.predictor = PCOSAIPredictor()


        self.pdf_generator = ClinicalDossierPDFGenerator()
        self.ultrasound_analyzer = UltrasoundFollicleAnalyzer()
        self.cycle_forecaster = CycleForecaster()

        self._updating = False
        self._init_ui()

        # Debounce timer for smooth slider responsiveness
        self.recalc_timer = QTimer(self)
        self.recalc_timer.setSingleShot(True)
        self.recalc_timer.setInterval(60)
        self.recalc_timer.timeout.connect(self._run_live_prediction)

        # Trigger initial run
        self._load_preset(0)

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 16)
        main_layout.setSpacing(12)

        # Header Title
        head = QHBoxLayout()
        title_box = QVBoxLayout()
        t = QLabel("🔬 Clinical Test Subject Simulator & Explainable AI")
        t.setObjectName("title")
        t.setStyleSheet("font-size: 20px; font-weight: 900; color: #F2EDF8;")
        st = QLabel(
            "Interactive in-silico physiological modeling conforming to the 2003 Rotterdam Consensus & 2023 International PCOS Guidelines."
        )
        st.setStyleSheet("font-size: 11px; color: #A49BB8;")
        title_box.addWidget(t)
        title_box.addWidget(st)
        head.addLayout(title_box)
        head.addStretch()

        # Preset Selector
        preset_lbl = QLabel("Clinical Preset:")
        preset_lbl.setStyleSheet("font-size: 11px; font-weight: bold; color: #F2EDF8;")
        head.addWidget(preset_lbl)

        self.preset_combo = QComboBox()
        self.preset_combo.setStyleSheet("""
            QComboBox {
                background: #282039; color: #F2EDF8; border: 1px solid #B8A1F5;
                border-radius: 6px; padding: 6px 12px; font-size: 11px; font-weight: bold; min-width: 260px;
            }
            QComboBox QAbstractItemView {
                background: #1C182B; color: #F2EDF8; selection-background-color: #B8A1F5;
            }
        """)
        self.preset_combo.addItems([
            "Phenotype A: Classic Severe PCOS (High Risk)",
            "Phenotype B: Non-PCOM Hyperandrogenic PCOS",
            "Phenotype C: Ovulatory Mild PCOS",
            "Metabolic Insulin-Resistant PCOS",
            "Normal Physiological Control (Healthy)",
        ])
        self.preset_combo.currentIndexChanged.connect(self._load_preset)
        head.addWidget(self.preset_combo)

        main_layout.addLayout(head)

        # Splitter Layout (Left: Parameter Sliders, Right: AI Diagnostics & XAI)
        splitter = QSplitter(Qt.Horizontal)

        # Left: Parameter Tuning Panel
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(4, 4, 10, 4)
        left_layout.setSpacing(10)

        # Biometric Sliders Box
        bio_box = QFrame()
        bio_box.setObjectName("card")
        bio_box.setStyleSheet("background: #1C182B; border: 1px solid #30283F; border-radius: 10px; padding: 10px;")
        bio_v = QVBoxLayout(bio_box)
        b_title = QLabel("Physiological Biomarkers")
        b_title.setStyleSheet("font-size: 12px; font-weight: bold; color: #B8A1F5; margin-bottom: 4px;")
        bio_v.addWidget(b_title)

        # Sliders
        self.age_slider, self.age_lbl = self._create_slider(bio_v, "Age", 18, 50, 24, "yrs")
        self.bmi_slider, self.bmi_lbl = self._create_slider(bio_v, "Body Mass Index (BMI)", 160, 450, 284, "kg/m²", scale=10.0)
        self.cycle_slider, self.cycle_lbl = self._create_slider(bio_v, "Menstrual Cycle Length", 21, 90, 48, "days")
        self.follicles_slider, self.follicles_lbl = self._create_slider(bio_v, "Antral Follicles (per ovary)", 2, 35, 15, "follicles")
        self.glucose_slider, self.glucose_lbl = self._create_slider(bio_v, "Fasting Blood Glucose", 70, 200, 116, "mg/dL")
        self.amh_slider, self.amh_lbl = self._create_slider(bio_v, "Anti-Müllerian Hormone (AMH)", 5, 180, 78, "ng/mL", scale=10.0)
        self.sbp_slider, self.sbp_lbl = self._create_slider(bio_v, "Systolic Blood Pressure", 90, 180, 128, "mmHg")
        self.dbp_slider, self.dbp_lbl = self._create_slider(bio_v, "Diastolic Blood Pressure", 60, 115, 84, "mmHg")
        self.pulse_slider, self.pulse_lbl = self._create_slider(bio_v, "Resting Heart Rate", 50, 115, 82, "bpm")

        left_layout.addWidget(bio_box)

        # Clinical Signs & Symptoms Checkboxes
        signs_box = QFrame()
        signs_box.setObjectName("card")
        signs_box.setStyleSheet("background: #1C182B; border: 1px solid #30283F; border-radius: 10px; padding: 10px;")
        signs_v = QVBoxLayout(signs_box)
        s_title = QLabel("Clinical Phenotypic Markers")
        s_title.setStyleSheet("font-size: 12px; font-weight: bold; color: #9675DC; margin-bottom: 4px;")
        signs_v.addWidget(s_title)

        self.cb_irregular = self._create_checkbox(signs_v, "Irregular / Oligomenorrheic Cycles", True)
        self.cb_hirsutism = self._create_checkbox(signs_v, "Clinical Hirsutism (Excess Terminal Hair)", True)
        self.cb_acne = self._create_checkbox(signs_v, "Persistent / Adult Acne Vulgaris", True)
        self.cb_darkening = self._create_checkbox(signs_v, "Acanthosis Nigricans (Insulin Hyperpigmentation)", True)
        self.cb_weight_gain = self._create_checkbox(signs_v, "Rapid / Central Weight Gain", True)

        left_layout.addWidget(signs_box)
        left_layout.addStretch()

        left_scroll.setWidget(left_widget)
        splitter.addWidget(left_scroll)

        # Right: Real-Time Diagnostic Dashboard & XAI Readouts
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(10, 4, 4, 4)
        right_layout.setSpacing(12)

        # 1. Primary Condition Verdict Banner
        self.banner_frame = QFrame()
        self.banner_frame.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1C182B, stop:0.6 #EF737F, stop:1 #30283F);
                border: 2px solid #B8A1F5; border-radius: 12px; padding: 14px;
            }
        """)
        banner_v = QVBoxLayout(self.banner_frame)

        self.verdict_title = QLabel("POSITIVE — PCOD / PCOS PATTERN DETECTED")
        self.verdict_title.setStyleSheet("font-size: 18px; font-weight: 900; color: #EF737F;")
        banner_v.addWidget(self.verdict_title)

        banner_metrics = QHBoxLayout()
        self.prob_label = QLabel("Probability: 76.2%")
        self.prob_label.setStyleSheet("font-size: 13px; font-weight: 800; color: #F2EDF8;")
        self.conf_label = QLabel("Confidence: 76.2%")
        self.conf_label.setStyleSheet("font-size: 13px; font-weight: 700; color: #F2EDF8;")
        self.tier_label = QLabel("Risk Tier: MODERATE")
        self.tier_label.setStyleSheet("font-size: 13px; font-weight: 800; color: #EF737F;")

        banner_metrics.addWidget(self.prob_label)
        banner_metrics.addWidget(self.conf_label)
        banner_metrics.addWidget(self.tier_label)
        banner_metrics.addStretch()
        banner_v.addLayout(banner_metrics)

        self.risk_bar = QProgressBar()
        self.risk_bar.setRange(0, 100)
        self.risk_bar.setValue(76)
        self.risk_bar.setTextVisible(False)
        self.risk_bar.setStyleSheet("""
            QProgressBar {
                background: #282039; border: 1px solid #30283F; border-radius: 5px; height: 10px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #B8A1F5, stop:0.5 #F2C078, stop:1 #EF737F);
                border-radius: 4px;
            }
        """)
        banner_v.addWidget(self.risk_bar)
        right_layout.addWidget(self.banner_frame)

        # 2. Rotterdam 2023 Guideline Checklist Frame
        rot_frame = QFrame()
        rot_frame.setStyleSheet("background: #1C182B; border: 1px solid #30283F; border-radius: 10px; padding: 12px;")
        rot_v = QVBoxLayout(rot_frame)

        rot_head = QHBoxLayout()
        rot_t = QLabel("Rotterdam Consensus Guideline Evaluation")
        rot_t.setStyleSheet("font-size: 13px; font-weight: bold; color: #B8A1F5;")
        self.rot_badge = QLabel("Phenotype A (Classic / Full)")
        self.rot_badge.setStyleSheet("""
            background: #30283F; color: #9675DC; border: 1px solid #B8A1F5;
            border-radius: 6px; padding: 3px 8px; font-weight: bold; font-size: 11px;
        """)
        rot_head.addWidget(rot_t)
        rot_head.addStretch()
        rot_head.addWidget(self.rot_badge)
        rot_v.addLayout(rot_head)

        self.rot_desc = QLabel("Features all 3 cardinal criteria: Ovulatory Dysfunction, Hyperandrogenism, and Polycystic Morphology.")
        self.rot_desc.setStyleSheet("font-size: 10.5px; color: #A49BB8; margin-bottom: 6px;")
        rot_v.addWidget(self.rot_desc)

        # 3 Criteria Badges
        crit_grid = QGridLayout()
        self.c1_badge = QLabel("• Ovulatory Dysfunction: [✓] MET")
        self.c1_badge.setStyleSheet("color: #6DD6A0; font-weight: bold; font-size: 11px;")
        self.c2_badge = QLabel("• Hyperandrogenism: [✓] MET")
        self.c2_badge.setStyleSheet("color: #6DD6A0; font-weight: bold; font-size: 11px;")
        self.c3_badge = QLabel("• Polycystic Ovary Morphology: [✓] MET")
        self.c3_badge.setStyleSheet("color: #6DD6A0; font-weight: bold; font-size: 11px;")

        crit_grid.addWidget(self.c1_badge, 0, 0)
        crit_grid.addWidget(self.c2_badge, 0, 1)
        crit_grid.addWidget(self.c3_badge, 1, 0, 1, 2)
        rot_v.addLayout(crit_grid)
        right_layout.addWidget(rot_frame)

        # 3. 5-Domain Multi-System Complication Risk Card
        comp_frame = QFrame()
        comp_frame.setStyleSheet("background: #1C182B; border: 1px solid #30283F; border-radius: 10px; padding: 12px;")
        comp_v = QVBoxLayout(comp_frame)
        comp_t = QLabel("Five-Domain Multi-Organ Complication Risk")
        comp_t.setStyleSheet("font-size: 13px; font-weight: bold; color: #F2C078;")
        comp_v.addWidget(comp_t)

        self.comp_meters = {}
        for cid, cname in [
            ("glycemic", "Glycemic & Insulin Resistance Risk"),
            ("cardiovascular", "Cardiovascular & Hypertension Risk"),
            ("metabolic", "Metabolic Adiposity & Weight Risk"),
            ("cycle", "Endometrial & Menstrual Dysfunction"),
            ("autonomic", "Autonomic & Sympathetic Strain"),
        ]:
            row = QHBoxLayout()
            nl = QLabel(cname)
            nl.setStyleSheet("font-size: 10.5px; color: #F2EDF8; font-weight: 600; min-width: 210px;")
            pbar = QProgressBar()
            pbar.setRange(0, 100)
            pbar.setValue(50)
            pbar.setFixedHeight(8)
            pbar.setTextVisible(False)
            pbar.setStyleSheet("""
                QProgressBar { background: #282039; border-radius: 4px; }
                QProgressBar::chunk { background: #B8A1F5; border-radius: 3px; }
            """)
            vl = QLabel("50.0%")
            vl.setStyleSheet("font-size: 10.5px; font-weight: bold; color: #F2EDF8; min-width: 45px;")
            row.addWidget(nl)
            row.addWidget(pbar, 1)
            row.addWidget(vl)
            comp_v.addLayout(row)
            self.comp_meters[cid] = (pbar, vl)

        right_layout.addWidget(comp_frame)

        # 4. Explainable AI (XAI) Biomarker Attribution Frame
        xai_frame = QFrame()
        xai_frame.setStyleSheet("background: #1C182B; border: 1px solid #30283F; border-radius: 10px; padding: 12px;")
        xai_v = QVBoxLayout(xai_frame)
        xai_t = QLabel("Explainable AI (XAI) Biomarker Attribution")
        xai_t.setStyleSheet("font-size: 13px; font-weight: bold; color: #6DD6A0;")
        xai_v.addWidget(xai_t)

        self.xai_narrative = QLabel("Computing transparent biomarker attribution...")
        self.xai_narrative.setStyleSheet("font-size: 10.5px; color: #F2EDF8;")
        self.xai_narrative.setWordWrap(True)
        xai_v.addWidget(self.xai_narrative)

        self.xai_drivers_lbl = QLabel("")
        self.xai_drivers_lbl.setStyleSheet("font-size: 10px; color: #A49BB8; font-family: monospace;")
        self.xai_drivers_lbl.setWordWrap(True)
        xai_v.addWidget(self.xai_drivers_lbl)
        right_layout.addWidget(xai_frame)

        # Action Buttons
        btn_row = QHBoxLayout()

        self.pdf_btn = QPushButton("📄 Export Clinical Dossier (PDF)")
        self.pdf_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #B8A1F5, stop:1 #B8A1F5);
                color: #F2EDF8; font-weight: bold; font-size: 11px; padding: 8px 14px;
                border-radius: 6px; border: none;
            }
            QPushButton:hover { background: #B8A1F5; }
        """)
        self.pdf_btn.clicked.connect(self._export_pdf)
        btn_row.addWidget(self.pdf_btn)

        self.cv_btn = QPushButton("📷 Ultrasound CV Analysis")
        self.cv_btn.setStyleSheet("""
            QPushButton {
                background: #282039; color: #B8A1F5; font-weight: bold; font-size: 11px;
                padding: 8px 14px; border-radius: 6px; border: 1px solid #B8A1F5;
            }
            QPushButton:hover { background: #30283F; }
        """)
        self.cv_btn.clicked.connect(self._run_ultrasound_simulation)
        btn_row.addWidget(self.cv_btn)

        self.ov_btn = QPushButton("📅 Ovulation Forecasting")
        self.ov_btn.setStyleSheet("""
            QPushButton {
                background: #282039; color: #9675DC; font-weight: bold; font-size: 11px;
                padding: 8px 14px; border-radius: 6px; border: 1px solid #B8A1F5;
            }
            QPushButton:hover { background: #30283F; }
        """)
        self.ov_btn.clicked.connect(self._run_ovulation_forecast)
        btn_row.addWidget(self.ov_btn)

        right_layout.addLayout(btn_row)
        right_layout.addStretch()

        right_scroll.setWidget(right_widget)
        splitter.addWidget(right_scroll)

        # Set Splitter ratio 40% / 60%
        splitter.setSizes([380, 560])
        main_layout.addWidget(splitter, 1)

    def _create_slider(
        self, parent_layout: QVBoxLayout, label: str, min_val: int, max_val: int, default_val: int, unit: str, scale: float = 1.0
    ) -> tuple[QSlider, QLabel]:
        row = QHBoxLayout()
        name_l = QLabel(label)
        name_l.setStyleSheet("font-size: 11px; color: #F2EDF8; font-weight: 600;")
        val_l = QLabel(f"{default_val / scale:.1f} {unit}" if scale > 1.0 else f"{default_val} {unit}")
        val_l.setStyleSheet("font-size: 11px; font-weight: bold; color: #B8A1F5;")
        row.addWidget(name_l)
        row.addStretch()
        row.addWidget(val_l)
        parent_layout.addLayout(row)

        s = QSlider(Qt.Horizontal)
        s.setRange(min_val, max_val)
        s.setValue(default_val)
        s.setStyleSheet("""
            QSlider::groove:horizontal { height: 4px; background: #30283F; border-radius: 2px; }
            QSlider::sub-page:horizontal { background: #B8A1F5; border-radius: 2px; }
            QSlider::handle:horizontal {
                background: #B8A1F5; border: 1px solid #B8A1F5; width: 14px; margin: -5px 0; border-radius: 7px;
            }
        """)

        def _on_change(val: int):
            disp = f"{val / scale:.1f} {unit}" if scale > 1.0 else f"{val} {unit}"
            val_l.setText(disp)
            if not self._updating:
                self.recalc_timer.start()

        s.valueChanged.connect(_on_change)
        parent_layout.addWidget(s)
        return s, val_l

    def _create_checkbox(self, parent_layout: QVBoxLayout, label: str, default_val: bool) -> QCheckBox:
        cb = QCheckBox(label)
        cb.setChecked(default_val)
        cb.setStyleSheet("""
            QCheckBox { font-size: 11px; color: #F2EDF8; font-weight: 500; spacing: 8px; }
            QCheckBox::indicator { width: 15px; height: 15px; border-radius: 3px; border: 1px solid #30283F; background: #282039; }
            QCheckBox::indicator:checked { background: #B8A1F5; border: 1px solid #B8A1F5; }
        """)
        cb.toggled.connect(lambda _: self.recalc_timer.start() if not self._updating else None)
        parent_layout.addWidget(cb)
        return cb

    def _load_preset(self, index: int):
        self._updating = True
        if index == 0:  # Severe Classic PCOS Phenotype A
            self.age_slider.setValue(24)
            self.bmi_slider.setValue(284)
            self.cycle_slider.setValue(48)
            self.follicles_slider.setValue(16)
            self.glucose_slider.setValue(116)
            self.amh_slider.setValue(78)
            self.sbp_slider.setValue(128)
            self.dbp_slider.setValue(84)
            self.pulse_slider.setValue(82)
            self.cb_irregular.setChecked(True)
            self.cb_hirsutism.setChecked(True)
            self.cb_acne.setChecked(True)
            self.cb_darkening.setChecked(True)
            self.cb_weight_gain.setChecked(True)
        elif index == 1:  # Non-PCOM Hyperandrogenic Phenotype B
            self.age_slider.setValue(26)
            self.bmi_slider.setValue(265)
            self.cycle_slider.setValue(44)
            self.follicles_slider.setValue(7)  # Normal follicles
            self.glucose_slider.setValue(108)
            self.amh_slider.setValue(32)  # Normal AMH
            self.sbp_slider.setValue(124)
            self.dbp_slider.setValue(80)
            self.pulse_slider.setValue(76)
            self.cb_irregular.setChecked(True)
            self.cb_hirsutism.setChecked(True)
            self.cb_acne.setChecked(True)
            self.cb_darkening.setChecked(False)
            self.cb_weight_gain.setChecked(True)
        elif index == 2:  # Ovulatory Mild Phenotype C
            self.age_slider.setValue(22)
            self.bmi_slider.setValue(224)
            self.cycle_slider.setValue(29)  # Regular cycle
            self.follicles_slider.setValue(14)
            self.glucose_slider.setValue(92)
            self.amh_slider.setValue(65)
            self.sbp_slider.setValue(114)
            self.dbp_slider.setValue(74)
            self.pulse_slider.setValue(70)
            self.cb_irregular.setChecked(False)
            self.cb_hirsutism.setChecked(True)
            self.cb_acne.setChecked(True)
            self.cb_darkening.setChecked(False)
            self.cb_weight_gain.setChecked(False)
        elif index == 3:  # Metabolic Insulin Resistant
            self.age_slider.setValue(27)
            self.bmi_slider.setValue(312)
            self.cycle_slider.setValue(58)
            self.follicles_slider.setValue(14)
            self.glucose_slider.setValue(128)
            self.amh_slider.setValue(59)
            self.sbp_slider.setValue(132)
            self.dbp_slider.setValue(86)
            self.pulse_slider.setValue(86)
            self.cb_irregular.setChecked(True)
            self.cb_hirsutism.setChecked(True)
            self.cb_acne.setChecked(False)
            self.cb_darkening.setChecked(True)
            self.cb_weight_gain.setChecked(True)
        else:  # Normal Healthy Control
            self.age_slider.setValue(25)
            self.bmi_slider.setValue(215)
            self.cycle_slider.setValue(28)
            self.follicles_slider.setValue(5)
            self.glucose_slider.setValue(86)
            self.amh_slider.setValue(24)
            self.sbp_slider.setValue(112)
            self.dbp_slider.setValue(72)
            self.pulse_slider.setValue(68)
            self.cb_irregular.setChecked(False)
            self.cb_hirsutism.setChecked(False)
            self.cb_acne.setChecked(False)
            self.cb_darkening.setChecked(False)
            self.cb_weight_gain.setChecked(False)

        self._updating = False
        self._run_live_prediction()

    def _collect_current_subject(self) -> Dict[str, Any]:
        return {
            "age": self.age_slider.value(),
            "bmi": self.bmi_slider.value() / 10.0,
            "cycle_length": self.cycle_slider.value(),
            "cycle_irregular": self.cb_irregular.isChecked(),
            "follicles": self.follicles_slider.value(),
            "glucose": self.glucose_slider.value(),
            "amh": self.amh_slider.value() / 10.0,
            "sbp": self.sbp_slider.value(),
            "dbp": self.dbp_slider.value(),
            "pulse": self.pulse_slider.value(),
            "hirsutism": self.cb_hirsutism.isChecked(),
            "acne": self.cb_acne.isChecked(),
            "skin_darkening": self.cb_darkening.isChecked(),
            "weight_gain": self.cb_weight_gain.isChecked(),
        }

    def _run_live_prediction(self):
        subj = self._collect_current_subject()
        res = self.predictor.predict(subj)
        pcos = res["pcos_detection"]
        rot = res["rotterdam_guideline_evaluation"]
        comp = res["complication_detection"]
        xai = res.get("xai_attribution")

        # 1. Update Condition Banner
        prob = pcos["probability_pct"]
        has_pcod = pcos["has_pcod"]
        inf_ms = pcos.get("inference_time_ms", 0.0)
        time_str = f" • ⏱️ Calculated in {inf_ms:.1f} ms" if inf_ms > 0 else ""
        self.risk_bar.setValue(int(prob))
        self.prob_label.setText(f"Probability: {prob:.1f}%{time_str}")
        self.conf_label.setText(f"Confidence: {pcos['confidence_pct']:.1f}%")
        self.tier_label.setText(f"Risk Tier: {pcos['risk_tier']}")

        if has_pcod:
            self.verdict_title.setText(f"POSITIVE — {pcos['status_label']}{time_str}")
            self.banner_frame.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1C182B, stop:0.6 #EF737F, stop:1 #30283F);
                    border: 2px solid #B8A1F5; border-radius: 12px; padding: 14px;
                }
            """)
            self.verdict_title.setStyleSheet("font-size: 16px; font-weight: 900; color: #EF737F;")
        else:
            self.verdict_title.setText("NEGATIVE — NORMAL PHYSIOLOGICAL PATTERN")
            self.banner_frame.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1C182B, stop:0.6 #30283F, stop:1 #1C182B);
                    border: 2px solid #B8A1F5; border-radius: 12px; padding: 14px;
                }
            """)
            self.verdict_title.setStyleSheet("font-size: 16px; font-weight: 900; color: #6DD6A0;")

        # 2. Update Rotterdam Badges
        self.rot_badge.setText(rot["phenotype"])
        self.rot_desc.setText(rot["phenotype_description"])

        crit_break = rot["criteria_breakdown"]
        c1 = crit_break.get("ovulatory_dysfunction", {})
        c2 = crit_break.get("hyperandrogenism", {})
        c3 = crit_break.get("polycystic_ovary_morphology", {})

        self.c1_badge.setText(f"• Ovulatory Dysfunction: {'[✓] MET' if c1.get('met') else '[✗] NOT MET'}")
        self.c1_badge.setStyleSheet(f"color: {'#6DD6A0' if c1.get('met') else '#A49BB8'}; font-weight: bold; font-size: 11px;")

        self.c2_badge.setText(f"• Hyperandrogenism: {'[✓] MET' if c2.get('met') else '[✗] NOT MET'}")
        self.c2_badge.setStyleSheet(f"color: {'#6DD6A0' if c2.get('met') else '#A49BB8'}; font-weight: bold; font-size: 11px;")

        self.c3_badge.setText(f"• Polycystic Morphology: {'[✓] MET' if c3.get('met') else '[✗] NOT MET'}")
        self.c3_badge.setStyleSheet(f"color: {'#6DD6A0' if c3.get('met') else '#A49BB8'}; font-weight: bold; font-size: 11px;")

        # 3. Update Complication Meters
        domains = comp["domains"]
        mapping = {
            "glycemic": "glycemic_complication",
            "cardiovascular": "cardiovascular_complication",
            "metabolic": "metabolic_complication",
            "cycle": "cycle_complication",
            "autonomic": "autonomic_complication",
        }
        for short_id, full_id in mapping.items():
            cdat = domains.get(full_id, {})
            cprob = cdat.get("probability_pct")
            pbar, vlbl = self.comp_meters[short_id]
            if cprob is None:
                pbar.setValue(0)
                vlbl.setText("Data Needed")
                pbar.setStyleSheet("""
                    QProgressBar { background: #282039; border-radius: 4px; }
                    QProgressBar::chunk { background: #5A5270; border-radius: 3px; }
                """)
                vlbl.setStyleSheet("font-size: 10.5px; font-weight: bold; color: #A49BB8;")
                continue
            cprob = float(cprob)
            pbar.setValue(int(cprob))
            vlbl.setText(f"{cprob:.1f}%")
            if cprob >= 80.0:
                pbar.setStyleSheet("""
                    QProgressBar { background: #282039; border-radius: 4px; }
                    QProgressBar::chunk { background: #EF737F; border-radius: 3px; }
                """)
                vlbl.setStyleSheet("font-size: 10.5px; font-weight: bold; color: #EF737F;")
            elif cprob >= 50.0:
                pbar.setStyleSheet("""
                    QProgressBar { background: #282039; border-radius: 4px; }
                    QProgressBar::chunk { background: #F2C078; border-radius: 3px; }
                """)
                vlbl.setStyleSheet("font-size: 10.5px; font-weight: bold; color: #F2C078;")
            else:
                pbar.setStyleSheet("""
                    QProgressBar { background: #282039; border-radius: 4px; }
                    QProgressBar::chunk { background: #6DD6A0; border-radius: 3px; }
                """)
                vlbl.setStyleSheet("font-size: 10.5px; font-weight: bold; color: #6DD6A0;")

        # 4. Update XAI Attribution
        if xai:
            self.xai_narrative.setText(xai.get("narrative_explanation", ""))
            drivers_txt = ""
            for d in xai.get("top_risk_drivers", [])[:3]:
                drivers_txt += f"▲ {d['feature']}: {d['value']} (+{d['attribution']*100:.1f}%)\n"
            for p in xai.get("top_protective_factors", [])[:2]:
                drivers_txt += f"▼ {p['feature']}: {p['value']} ({p['attribution']*100:.1f}%)\n"
            self.xai_drivers_lbl.setText(drivers_txt.strip())

    def _export_pdf(self):
        subj = self._collect_current_subject()
        res = self.predictor.predict(subj)

        now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        preset_idx = self.preset_combo.currentIndex()
        preset_name = ["phenotype_a", "phenotype_b", "phenotype_c", "metabolic_pcos", "healthy_control"][preset_idx]
        default_filename = f"clinical_dossier_{preset_name}_{now}.pdf"

        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Publication Clinical Dossier PDF",
            str(self.root_dir / "exports" / default_filename),
            "PDF Files (*.pdf)",
        )
        if not out_path:
            return

        patient_meta = {
            "name": f"Clinical Simulator Subject ({self.preset_combo.currentText()[:20]})",
            "id": f"SIM-{preset_idx+1:02d}-{now[:8]}",
            "age": subj["age"],
            "bmi": subj["bmi"],
            "cycle_length": subj["cycle_length"],
            "glucose": subj["glucose"],
        }

        try:
            saved_p = self.pdf_generator.generate_dossier(patient_meta, res, out_path)
            QMessageBox.information(
                self,
                "Clinical Dossier Generated",
                f"Multi-page publication-grade PDF generated successfully!\n\nLocation: {saved_p}\nSHA-256 integrity seal embedded.",
            )
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to generate PDF dossier:\n{e}")

    def _run_ultrasound_simulation(self):
        follicles = self.follicles_slider.value()
        is_pcos = follicles >= 12
        img = self.ultrasound_analyzer.generate_synthetic_ultrasound(
            is_pcos=is_pcos, follicle_count=follicles, seed=42
        )
        us_res = self.ultrasound_analyzer.analyze_image(img)

        msg = (
            f"Classical Morphological Ultrasound Prototype (Unvalidated):\n\n"
            f"• Antral Follicles Detected: {us_res.total_follicles_detected}\n"
            f"• 2-9 mm Antral Pool: {us_res.follicles_2_to_9mm_count}\n"
            f"• Mean Follicle Diameter: {us_res.mean_follicle_diameter_mm:.1f} mm\n"
            f"• 3D Ovarian Volume: {us_res.ovary_volume_cm3:.1f} cm³\n"
            f"• Follicle Distribution: {us_res.follicle_distribution_pattern}\n"
            f"• PCOM Classification: {'POSITIVE' if us_res.is_pcom else 'NEGATIVE'}\n\n"
            f"Clinical Evidence:\n" + "\n".join(f" - {ev}" for ev in us_res.pcom_evidence)
        )
        QMessageBox.information(self, "Classical Morphological Ultrasound Prototype (Unvalidated)", msg)

    def _run_ovulation_forecast(self):
        cycle_len = self.cycle_slider.value()
        is_irregular = self.cb_irregular.isChecked()
        cycle_type = "pcos_anovulatory" if is_irregular and cycle_len > 35 else "ovulatory_healthy"
        temps, hrs = self.cycle_forecaster.generate_synthetic_biometric_series(cycle_type, n_days=min(cycle_len, 28))
        f_res = self.cycle_forecaster.forecast_from_timeseries(temps, hrs, patient_history_cycle_length=cycle_len)

        msg = (
            f"Longitudinal Ovulation & Cycle Forecast:\n\n"
            f"• Current Physiological Phase: {f_res.current_phase}\n"
            f"• Current Cycle Day: Day {f_res.current_cycle_day}\n"
            f"• Biphasic Shift: {'DETECTED (+0.3°C)' if f_res.biphasic_shift_detected else 'ABSENT (Monophasic)'}\n"
            f"• Estimated Ovulation Day: {'Day ' + str(f_res.estimated_ovulation_day) if f_res.estimated_ovulation_day else 'Uncertain / Absent'}\n"
            f"• Forecasted Next Period: {f_res.predicted_next_period_date} (Day {f_res.predicted_next_period_start_day})\n"
            f"• Fertility Status: {f_res.fertility_status} (Confidence: {f_res.confidence_score*100:.0f}%)\n"
        )
        if f_res.clinical_flags:
            msg += "\nClinical Alerts:\n" + "\n".join(f" - {fl}" for fl in f_res.clinical_flags)

        QMessageBox.information(self, "Cycle & Ovulation Forecaster", msg)

