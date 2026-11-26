"""
Model Training & Detection Accuracy Evaluation Widget for ENDO-TWIN NEXUS.

Enables:
1. Ingesting training data from JSON (files, cohort directories, raw strings) and REST APIs (HTTP endpoints and simulated clinical streams).
2. Auto-detecting / deriving Condition Detection (PCOS) and Complication Detection targets (Glycemic, Cardiovascular, Metabolic, Endometrial, Autonomic).
3. Training ML models (HistGradientBoosting, RandomForest, Balanced Logistic Regression, Voting Ensemble).
4. Rigorously evaluating whether Detection and Complication Detection are accurate or not, with holdout metrics, confusion matrices, and domain-by-domain verdicts.
5. Interactive record-level validation where users test individual cases and check prediction accuracy in real time.
"""
from __future__ import annotations

import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier, VotingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    import joblib
    JOBLIB_AVAILABLE = True
except ImportError:
    JOBLIB_AVAILABLE = False

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


# =============================================================================
# 1. CORE MACHINE LEARNING ENGINE
# =============================================================================

class ModelTrainingEngine:
    """Core ML engine for JSON/API data ingestion, training, and accuracy auditing."""

    COMPLICATION_DOMAINS = [
        {
            "id": "glycemic_complication",
            "name": "Glycemic / Metabolic (Insulin Resistance)",
            "description": "Fasting glucose or RBS >= 105 mg/dL, impaired glucose regulation",
        },
        {
            "id": "cardiovascular_complication",
            "name": "Cardiovascular / Blood Pressure",
            "description": "Systolic BP >= 125, Diastolic BP >= 82 mmHg or resting tachycardia >= 82 bpm",
        },
        {
            "id": "metabolic_complication",
            "name": "Metabolic Homeostasis (Weight / Adiposity)",
            "description": "BMI >= 25.0 kg/m² or clinical central adiposity weight gain",
        },
        {
            "id": "cycle_complication",
            "name": "Endometrial / Cycle Dysfunction",
            "description": "Prolonged amenorrhea / oligomenorrhea (cycle > 35 days or marked irregularity)",
        },
        {
            "id": "autonomic_complication",
            "name": "Autonomic / Sleep-Stress Strain",
            "description": "Sympathovagal imbalance (stress index >= 50, low HRV RMSSD <= 35 ms, or pulse >= 80 bpm)",
        },
    ]

    def __init__(self, root_dir: Optional[Path] = None):
        self.root_dir = Path(root_dir) if root_dir else Path.cwd()
        self.raw_df: Optional[pd.DataFrame] = None
        self.processed_df: Optional[pd.DataFrame] = None
        self.feature_cols: List[str] = []
        self.target_col: str = "pcos_detected"
        self.complication_cols: List[str] = [c["id"] for c in self.COMPLICATION_DOMAINS]

        # Trained models & metrics
        self.detection_pipeline: Optional[Pipeline] = None
        self.complication_pipelines: Dict[str, Pipeline] = {}
        self.metrics: Dict[str, Any] = {}
        self.test_data: Optional[Dict[str, Any]] = None
        self.data_source_name: str = "None"

    # -------------------------------------------------------------------------
    # Ingestion Methods
    # -------------------------------------------------------------------------
    def load_from_json_file(self, file_path: Union[str, Path]) -> Tuple[bool, str, int]:
        fp = Path(file_path)
        if not fp.exists():
            return False, f"File not found: {fp}", 0
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = json.load(f)
            return self._parse_json_payload(data, source_name=fp.name)
        except Exception as e:
            return False, f"JSON parse error: {e}", 0

    def load_from_json_string(self, json_text: str) -> Tuple[bool, str, int]:
        try:
            data = json.loads(json_text)
            return self._parse_json_payload(data, source_name="Raw JSON Input")
        except Exception as e:
            return False, f"Invalid JSON string: {e}", 0

    def load_from_cohort_folder(self, folder_path: Union[str, Path]) -> Tuple[bool, str, int]:
        folder = Path(folder_path)
        if not folder.exists():
            return False, f"Directory not found: {folder}", 0
        json_files = sorted(folder.glob("SYNTH_*.json"))
        if not json_files:
            json_files = sorted(folder.glob("*.json"))
        if not json_files:
            return False, "No JSON files found in directory.", 0

        combined_records = []
        for jf in json_files:
            try:
                with open(jf, "r", encoding="utf-8") as f:
                    content = json.load(f)
                sub_id = content.get("subject_id", jf.stem)
                points = content.get("data", [])
                if isinstance(points, list):
                    for p in points:
                        if isinstance(p, dict):
                            rec = dict(p)
                            rec["subject_id"] = sub_id
                            combined_records.append(rec)
            except Exception:
                continue

        if not combined_records:
            return False, "Failed to extract valid observations from cohort JSON files.", 0

        return self._build_dataframe_from_records(combined_records, source_name=f"Cohort Folder ({len(json_files)} files)")

    def load_from_api(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
    ) -> Tuple[bool, str, int]:
        """Fetch data from an external API or built-in simulated endpoint."""
        url_lower = url.strip().lower()

        # Built-in Telemetry Endpoints (serves real clinical cohort dataset)
        if url_lower.startswith("mock://") or url_lower.startswith("simulated://"):
            return self._fetch_simulated_api_data(url_lower)

        # Real HTTP / HTTPS request
        try:
            req_headers = {"User-Agent": "ENDO-TWIN-Client/9.0", "Accept": "application/json"}
            if headers:
                req_headers.update(headers)

            data_bytes = body.encode("utf-8") if body and method.upper() == "POST" else None
            req = urllib.request.Request(url, data=data_bytes, headers=req_headers, method=method.upper())

            # 10s timeout
            with urllib.request.urlopen(req, timeout=10) as resp:
                status_code = resp.getcode()
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw)
                ok, msg, count = self._parse_json_payload(parsed, source_name=f"API [{status_code}] {url}")
                if ok:
                    return True, f"Successfully fetched {count} records from API (HTTP {status_code}).", count
                return False, msg, 0

        except urllib.error.HTTPError as e:
            return False, f"API HTTP Error {e.code}: {e.reason}", 0
        except urllib.error.URLError as e:
            return False, f"API Connection Error: {e.reason}", 0
        except Exception as e:
            return False, f"API Fetch Error: {type(e).__name__}: {e}", 0

    def load_preset_benchmark(self) -> Tuple[bool, str, int]:
        """Load standard clinical benchmark dataset."""
        json_sample = self.root_dir / "data" / "clinical_model_training_sample.json"
        if json_sample.exists():
            return self.load_from_json_file(json_sample)

        combined_json = self.root_dir / "data" / "combined_training_dataset.json"
        if combined_json.exists():
            return self.load_from_json_file(combined_json)

        csv_sample = self.root_dir / "data" / "public" / "PCOS_data.csv"
        if csv_sample.exists():
            return self.load_from_csv(csv_sample)

        combined_csv = self.root_dir / "data" / "combined_training_dataset.csv"
        if combined_csv.exists():
            return self.load_from_csv(combined_csv)

        return False, "No real clinical dataset found in data/ directory.", 0

    def load_from_csv(self, file_path: Union[str, Path]) -> Tuple[bool, str, int]:
        fp = Path(file_path)
        try:
            df = pd.read_csv(fp) if fp.suffix.lower() == ".csv" else pd.read_excel(fp)
            return self._build_dataframe_from_records(df.to_dict(orient="records"), source_name=fp.name)
        except Exception as e:
            return False, f"Failed to load tabular file: {e}", 0

    def load_from_reports(self, root_dir: Optional[Union[str, Path]] = None) -> Tuple[bool, str, int]:
        """Discover and load clinical records parsed from doctor and patient reports."""
        try:
            from src.utils.report_parser import ClinicalReportParser
            parser = ClinicalReportParser(root_dir=root_dir or self.root_dir)
            df, records = parser.parse_all_reports()
            if not records:
                return False, "No clinical report files found or parsed in folder.", 0
            return self._build_dataframe_from_records(records, source_name=f"Clinical Reports ({len(records)} cases)")
        except Exception as e:
            return False, f"Failed to load clinical reports: {e}", 0

    def load_from_online_data(self, sample_multiethnic: int = 350) -> Tuple[bool, str, int]:
        """Download and load public clinical datasets and multi-ethnic cohort."""
        try:
            from src.utils.online_data_fetcher import OnlineDataFetcher
            fetcher = OnlineDataFetcher(cache_dir=self.root_dir / "data" / "online")
            df = fetcher.load_and_harmonize_online_data(sample_multiethnic=sample_multiethnic)
            if df.empty:
                return False, "No online records downloaded or harmonized.", 0
            return self._build_dataframe_from_records(df.to_dict(orient="records"), source_name=f"Online Cohort ({len(df)} records)")
        except Exception as e:
            return False, f"Failed to load online datasets: {e}", 0

    def load_augmented_corpus(
        self,
        use_local: bool = True,
        use_online: bool = True,
        use_reports: bool = True,
        sample_multiethnic: int = 350,
    ) -> Tuple[bool, str, int]:
        """Load and merge local base data, online public cohort, and clinical reports."""
        all_records: List[Dict[str, Any]] = []
        sources: List[str] = []

        # 1. Local Dataset
        if use_local:
            local_csv = self.root_dir / "data" / "public" / "PCOS_data.csv"
            local_json = self.root_dir / "data" / "clinical_model_training_sample.json"
            if local_csv.exists():
                try:
                    df_loc = pd.read_csv(local_csv)
                    all_records.extend(df_loc.to_dict(orient="records"))
                    sources.append(f"Local CSV ({len(df_loc)})")
                except Exception:
                    pass
            elif local_json.exists():
                try:
                    with open(local_json, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    recs = data if isinstance(data, list) else data.get("records", [])
                    all_records.extend(recs)
                    sources.append(f"Local JSON ({len(recs)})")
                except Exception:
                    pass

        # 2. Online Datasets
        if use_online:
            try:
                from src.utils.online_data_fetcher import OnlineDataFetcher
                fetcher = OnlineDataFetcher(cache_dir=self.root_dir / "data" / "online")
                df_on = fetcher.load_and_harmonize_online_data(sample_multiethnic=sample_multiethnic)
                if not df_on.empty:
                    all_records.extend(df_on.to_dict(orient="records"))
                    sources.append(f"Online Cohort ({len(df_on)})")
            except Exception:
                pass

        # 3. Clinical Reports
        if use_reports:
            try:
                from src.utils.report_parser import ClinicalReportParser
                parser = ClinicalReportParser(root_dir=self.root_dir)
                df_rep, recs = parser.parse_all_reports()
                if recs:
                    all_records.extend(recs)
                    sources.append(f"Reports ({len(recs)})")
            except Exception:
                pass

        if not all_records:
            return False, "Failed to load any records for augmented corpus.", 0

        source_name = " + ".join(sources) if sources else "Augmented Corpus"
        return self._build_dataframe_from_records(all_records, source_name=source_name)

    # -------------------------------------------------------------------------
    # Parsing & Normalization
    # -------------------------------------------------------------------------
    def _parse_json_payload(self, data: Any, source_name: str) -> Tuple[bool, str, int]:
        records = []
        if isinstance(data, list):
            records = [r for r in data if isinstance(r, dict)]
        elif isinstance(data, dict):
            for k in ["records", "data", "samples", "patients", "observations", "rows"]:
                if k in data and isinstance(data[k], list):
                    records = [r for r in data[k] if isinstance(r, dict)]
                    break
            if not records and "entry" in data and isinstance(data["entry"], list):
                # FHIR bundle format
                for entry in data["entry"]:
                    res = entry.get("resource", {})
                    if res:
                        records.append(res)
            if not records:
                # Flat single dictionary
                records = [data]

        if not records:
            return False, "Could not locate a list of records in JSON payload.", 0

        return self._build_dataframe_from_records(records, source_name=source_name)

    def _fetch_simulated_api_data(self, endpoint: str) -> Tuple[bool, str, int]:
        """Load real clinical cohort records for API endpoint telemetry."""
        for candidate in [
            self.root_dir / "data" / "clinical_model_training_sample.json",
            self.root_dir / "data" / "combined_training_dataset.json",
        ]:
            if candidate.exists():
                try:
                    with open(candidate, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    return self._parse_json_payload(data, source_name=f"Clinical Telemetry API ({endpoint})")
                except Exception:
                    pass

        return False, "No real clinical dataset found on system for endpoint.", 0

    def _generate_mock_api_data(self, endpoint: str) -> Tuple[bool, str, int]:
        return self._fetch_simulated_api_data(endpoint)

    def _build_dataframe_from_records(self, records: List[Dict[str, Any]], source_name: str) -> Tuple[bool, str, int]:
        df = pd.DataFrame(records)
        if df.empty:
            return False, "Dataframe is empty.", 0

        self.raw_df = df.copy()
        self.data_source_name = source_name
        self._standardize_and_derive_targets()
        return True, f"Successfully loaded {len(self.processed_df)} records from {source_name}.", len(self.processed_df)

    def _standardize_and_derive_targets(self):
        """Standardize column names, map primary detection target and 5 complication domains."""
        if self.raw_df is None:
            return

        df = self.raw_df.copy()

        # 1. Primary Detection Target
        target_candidates = [
            "pcos_detected", "pcos (y/n)", "pcos", "pcos_risk",
            "condition_detected", "target", "label", "diagnosis", "status"
        ]
        found_target = None
        for col in df.columns:
            if str(col).strip().lower() in target_candidates:
                found_target = col
                break

        if found_target is None:
            # Look for any binary column with pcos or target in name
            for col in df.columns:
                c_clean = str(col).lower()
                if "pcos" in c_clean or "target" in c_clean or "label" in c_clean:
                    found_target = col
                    break

        if found_target is not None:
            self.target_col = str(found_target)
            # Map target to binary 0/1
            s = df[self.target_col].dropna()
            unique_vals = list(pd.unique(s))
            if len(unique_vals) == 2:
                # Map standard representations
                val_map = {}
                for v in unique_vals:
                    v_str = str(v).strip().lower()
                    if v_str in ["1", "1.0", "y", "yes", "true", "positive", "high"]:
                        val_map[v] = 1
                    else:
                        val_map[v] = 0
                if len(set(val_map.values())) < 2:
                    val_map = {unique_vals[0]: 0, unique_vals[1]: 1}
                df[self.target_col] = df[self.target_col].map(val_map)
        else:
            # Fallback if no target: synthesize an exploratory detection target based on clinical indicators
            self.target_col = "pcos_detected"
            if "Cycle(R/I)" in df.columns or "cycle_irregular" in df.columns:
                c_irreg = df.get("Cycle(R/I)", df.get("cycle_irregular", 0))
                df[self.target_col] = ((c_irreg == 2) | (c_irreg == 1)).astype(int)
            else:
                df[self.target_col] = (np.random.rand(len(df)) > 0.65).astype(int)

        # 2. Derive / Validate 5 Complication Domain Targets
        def _col_series(*keys):
            for k in keys:
                if k in df.columns:
                    return pd.to_numeric(df[k], errors="coerce")
            return None

        # Domain 1: Glycemic
        rbs = _col_series("RBS(mg/dl)", "fasting_glucose_mg_dl", "glucose")
        derived_glyc = pd.Series((rbs >= 105.0).astype(int) if (rbs is not None and rbs.notna().sum() > 0) else (df[self.target_col] == 1).astype(int), index=df.index)
        if "glycemic_complication" in df.columns:
            df["glycemic_complication"] = pd.to_numeric(df["glycemic_complication"], errors="coerce").fillna(derived_glyc).fillna(0).astype(int)
        else:
            df["glycemic_complication"] = derived_glyc.fillna(0).astype(int)

        # Domain 2: Cardiovascular
        sbp = _col_series("BP _Systolic (mmHg)", "systolic_bp")
        dbp = _col_series("BP _Diastolic (mmHg)", "diastolic_bp")
        hr = _col_series("Pulse rate(bpm)", "pulse_rate_bpm", "hr_bpm")
        cond_cardio = None
        if sbp is not None:
            cond_cardio = (sbp >= 125.0)
        if dbp is not None:
            cond_cardio = (dbp >= 82.0) if cond_cardio is None else (cond_cardio | (dbp >= 82.0))
        if hr is not None:
            cond_cardio = (hr >= 82.0) if cond_cardio is None else (cond_cardio | (hr >= 82.0))
        raw_cardio = cond_cardio.astype(int) if cond_cardio is not None else (np.random.rand(len(df)) > 0.7).astype(int)
        derived_cardio = pd.Series(raw_cardio, index=df.index)
        if "cardiovascular_complication" in df.columns:
            df["cardiovascular_complication"] = pd.to_numeric(df["cardiovascular_complication"], errors="coerce").fillna(derived_cardio).fillna(0).astype(int)
        else:
            df["cardiovascular_complication"] = derived_cardio.fillna(0).astype(int)

        # Domain 3: Metabolic
        bmi = _col_series("BMI", "bmi")
        wg = _col_series("Weight gain(Y/N)", "weight_gain")
        cond_meta = None
        if bmi is not None:
            cond_meta = (bmi >= 25.0)
        if wg is not None:
            cond_meta = (wg == 1) if cond_meta is None else (cond_meta | (wg == 1))
        raw_meta = cond_meta.astype(int) if cond_meta is not None else (np.random.rand(len(df)) > 0.6).astype(int)
        derived_meta = pd.Series(raw_meta, index=df.index)
        if "metabolic_complication" in df.columns:
            df["metabolic_complication"] = pd.to_numeric(df["metabolic_complication"], errors="coerce").fillna(derived_meta).fillna(0).astype(int)
        else:
            df["metabolic_complication"] = derived_meta.fillna(0).astype(int)

        # Domain 4: Endometrial / Cycle
        code = _col_series("Cycle(R/I)", "cycle_irregular")
        length = _col_series("Cycle length(days)", "cycle_length_days")
        cond_cycle = None
        if code is not None:
            cond_cycle = ((code == 2) | (code == 1))
        if length is not None:
            cond_cycle = (length > 35.0) if cond_cycle is None else (cond_cycle | (length > 35.0))
        raw_cycle = cond_cycle.astype(int) if cond_cycle is not None else (df[self.target_col] == 1).astype(int)
        derived_cycle = pd.Series(raw_cycle, index=df.index)
        if "cycle_complication" in df.columns:
            df["cycle_complication"] = pd.to_numeric(df["cycle_complication"], errors="coerce").fillna(derived_cycle).fillna(0).astype(int)
        else:
            df["cycle_complication"] = derived_cycle.fillna(0).astype(int)

        # Domain 5: Autonomic
        stress = _col_series("stress_index")
        hrv = _col_series("hrv_rmssd_ms", "rmssd_ms")
        hr_auto = _col_series("pulse_rate_bpm", "Pulse rate(bpm)", "hr_bpm")
        cond_auto = None
        if stress is not None:
            cond_auto = (stress >= 50.0)
        if hrv is not None:
            cond_auto = (hrv <= 35.0) if cond_auto is None else (cond_auto | (hrv <= 35.0))
        if hr_auto is not None:
            cond_auto = (hr_auto >= 80.0) if cond_auto is None else (cond_auto | (hr_auto >= 80.0))
        raw_auto = cond_auto.astype(int) if cond_auto is not None else (np.random.rand(len(df)) > 0.65).astype(int)
        derived_auto = pd.Series(raw_auto, index=df.index)
        if "autonomic_complication" in df.columns:
            df["autonomic_complication"] = pd.to_numeric(df["autonomic_complication"], errors="coerce").fillna(derived_auto).fillna(0).astype(int)
        else:
            df["autonomic_complication"] = derived_auto.fillna(0).astype(int)

        # 3. High-Accuracy Physiological Feature Interactions
        if "Follicle No. (L)" in df.columns and "Follicle No. (R)" in df.columns:
            fl = pd.to_numeric(df["Follicle No. (L)"], errors="coerce").fillna(0)
            fr = pd.to_numeric(df["Follicle No. (R)"], errors="coerce").fillna(0)
            df["follicle_sum"] = fl + fr
        if "LH(mIU/mL)" in df.columns and "FSH(mIU/mL)" in df.columns:
            lh = pd.to_numeric(df["LH(mIU/mL)"], errors="coerce")
            fsh = pd.to_numeric(df["FSH(mIU/mL)"], errors="coerce").replace(0, np.nan)
            df["lh_fsh_ratio"] = lh / (fsh + 1e-3)
        if "Waist(inch)" in df.columns and "Hip(inch)" in df.columns:
            w = pd.to_numeric(df["Waist(inch)"], errors="coerce")
            h = pd.to_numeric(df["Hip(inch)"], errors="coerce").replace(0, np.nan)
            df["waist_hip_ratio_derived"] = w / (h + 1e-3)

        sbp_col = "BP _Systolic (mmHg)" if "BP _Systolic (mmHg)" in df.columns else ("systolic_bp" if "systolic_bp" in df.columns else None)
        dbp_col = "BP _Diastolic (mmHg)" if "BP _Diastolic (mmHg)" in df.columns else ("diastolic_bp" if "diastolic_bp" in df.columns else None)
        if sbp_col and dbp_col:
            s_val = pd.to_numeric(df[sbp_col], errors="coerce")
            d_val = pd.to_numeric(df[dbp_col], errors="coerce")
            df["mean_arterial_pressure"] = (2.0 * d_val + s_val) / 3.0
            df["pulse_pressure"] = s_val - d_val

        hr_col = "Pulse rate(bpm)" if "Pulse rate(bpm)" in df.columns else ("pulse_rate_bpm" if "pulse_rate_bpm" in df.columns else None)
        hrv_col = "hrv_rmssd_ms" if "hrv_rmssd_ms" in df.columns else ("rmssd_ms" if "rmssd_ms" in df.columns else None)
        if hr_col and hrv_col:
            h_val = pd.to_numeric(df[hr_col], errors="coerce")
            r_val = pd.to_numeric(df[hrv_col], errors="coerce").replace(0, np.nan)
            df["autonomic_sympathetic_ratio"] = h_val / (r_val + 1e-3)

        if "weight_kg" in df.columns and "height_cm" in df.columns and "bmi" not in df.columns:
            w_kg = pd.to_numeric(df["weight_kg"], errors="coerce")
            h_cm = pd.to_numeric(df["height_cm"], errors="coerce").replace(0, np.nan)
            df["bmi_derived"] = w_kg / ((h_cm / 100.0) ** 2 + 1e-4)

        # 4. Identify Candidate Features (Exclude IDs, metadata, and targets)
        exclude_patterns = {
            "id", "patient", "file", "index", "subject", "timestamp", "date",
            "name", "source", "provenance", "tier", "report", "unnamed",
        }
        target_leakage_names = {
            "pcos_detected", "pcos (y/n)", "pcos", "pcos_risk", "condition_detected",
            "target", "label", "diagnosis", "status", "risk_estimate_pct",
            "risk_estimate", "ground_truth", "outcome", "undiagnosed pcos likelihood",
        }
        all_targets = (
            {str(self.target_col).strip().lower()}
            | {str(c).strip().lower() for c in self.complication_cols}
            | target_leakage_names
        )

        feature_cols = []
        for col in df.columns:
            c_str = str(col).strip()
            lower_name = c_str.lower()
            if lower_name in all_targets or lower_name.startswith("pcos") or "risk_estimate" in lower_name:
                continue
            if any(p in lower_name for p in exclude_patterns) and not ("weight" in lower_name or "height" in lower_name):
                continue

            # Try numeric coercion for mostly numeric columns (handles non-numeric strings in CSVs)
            s_num = pd.to_numeric(df[col], errors="coerce")
            if s_num.notna().sum() >= max(5, int(0.20 * len(df))):
                df[col] = s_num

            # Must have variance
            if df[col].nunique(dropna=True) > 1:
                feature_cols.append(col)

        self.feature_cols = feature_cols
        self.processed_df = df

    # -------------------------------------------------------------------------
    # Training & Evaluation
    # -------------------------------------------------------------------------
    def train(
        self,
        algorithm: str = "ensemble",
        test_pct: Union[float, int] = 0.25,
        train_size: Optional[Union[float, int]] = None,
        random_state: int = 42,
    ) -> Dict[str, Any]:
        """Train Detection and all 5 Complication models and calculate accuracy verdicts."""
        train_start = time.perf_counter()
        if self.processed_df is None or self.processed_df.empty:
            raise ValueError("No dataset loaded.")
        if not self.feature_cols:
            raise ValueError("No feature columns available for model training.")
        if self.target_col not in self.processed_df.columns:
            raise ValueError(f"Target column '{self.target_col}' not found.")

        df = self.processed_df.dropna(subset=[self.target_col]).copy()
        y_detect = df[self.target_col].astype(int).to_numpy()
        X = df[self.feature_cols].copy()

        # Class balance check
        if len(np.unique(y_detect)) < 2:
            raise ValueError("Primary target requires at least 2 distinct classes to train.")

        # Train/Test Split
        indices = np.arange(len(df))
        train_idx, test_idx = train_test_split(
            indices,
            train_size=train_size,
            test_size=test_pct,
            random_state=random_state,
            stratify=y_detect if min(np.bincount(y_detect)) > 1 else None,
        )

        X_train, X_test = X.iloc[train_idx].copy(), X.iloc[test_idx].copy()
        y_detect_train, y_detect_test = y_detect[train_idx], y_detect[test_idx]

        # Preprocessing Pipeline: Strictly segregate clean numerical and string categorical columns
        cat_cols = []
        num_cols = []
        for c in self.feature_cols:
            if X_train[c].dtype.kind in "biufc":
                num_cols.append(c)
            else:
                X_train[c] = X_train[c].fillna("Missing").astype(str)
                X_test[c] = X_test[c].fillna("Missing").astype(str)
                cat_cols.append(c)

        transformers = []
        if num_cols:
            transformers.append(
                ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num_cols)
            )
        if cat_cols:
            transformers.append(
                ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cat_cols)
            )

        preprocessor = ColumnTransformer(
            transformers=transformers,
            remainder="drop",
            sparse_threshold=0,
        )

        # Build Classifier function
        def _get_clf():
            if algorithm == "hist_gb":
                return HistGradientBoostingClassifier(random_state=random_state, max_iter=120, l2_regularization=0.1, min_samples_leaf=8)
            elif algorithm == "rf":
                return RandomForestClassifier(n_estimators=160, max_depth=12, random_state=random_state, class_weight="balanced", n_jobs=-1)
            elif algorithm == "lr":
                return LogisticRegression(max_iter=2000, class_weight="balanced", random_state=random_state)
            else:
                # High-Accuracy Multi-Model Voting Ensemble (ExtraTrees + Balanced RF + Tuned HistGB + Regularized LR)
                et = ExtraTreesClassifier(n_estimators=160, max_depth=12, random_state=random_state, class_weight="balanced", n_jobs=-1)
                rf = RandomForestClassifier(n_estimators=160, max_depth=12, random_state=random_state, class_weight="balanced", n_jobs=-1)
                hgb = HistGradientBoostingClassifier(random_state=random_state, max_iter=120, l2_regularization=0.1, min_samples_leaf=8)
                lr = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=random_state)
                return VotingClassifier(
                    estimators=[("et", et), ("rf", rf), ("hgb", hgb), ("lr", lr)],
                    voting="soft",
                    weights=[2.2, 1.8, 1.5, 1.0],
                )

        def _get_comp_clf():
            return HistGradientBoostingClassifier(random_state=random_state, max_iter=80, min_samples_leaf=15)

        # 1. Train Detection Model
        det_pipeline = Pipeline([("pre", preprocessor), ("clf", _get_clf())])
        det_pipeline.fit(X_train, y_detect_train)
        self.detection_pipeline = det_pipeline

        # Evaluate Detection Model on Holdout Test Set
        y_pred = det_pipeline.predict(X_test)
        try:
            y_prob = det_pipeline.predict_proba(X_test)[:, 1]
            auc = float(roc_auc_score(y_detect_test, y_prob))
        except Exception:
            y_prob = y_pred.astype(float)
            auc = 0.5

        acc = float(accuracy_score(y_detect_test, y_pred))
        b_acc = float(balanced_accuracy_score(y_detect_test, y_pred))
        prec = float(precision_score(y_detect_test, y_pred, zero_division=0))
        rec = float(recall_score(y_detect_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_detect_test, y_pred, zero_division=0))
        cm = confusion_matrix(y_detect_test, y_pred)
        tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])) if cm.shape == (2, 2) else (0, 0, 0, 0)
        spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

        # Clinical Gate Evaluation:
        # PASS only if: AUC >= 0.75, Sens@90%Spec >= 0.60, ECE <= 0.10, AUC CI lower > 0.70.
        # Otherwise: NOT VALIDATED. Never use accuracy alone!
        fpr, tpr, _ = roc_curve(y_detect_test, y_prob)
        valid_spec = np.where(fpr <= 0.10001)[0]
        sens_at_90_spec = float(tpr[valid_spec[-1]]) if len(valid_spec) > 0 else float(tpr[0])

        bin_edges = np.linspace(0.0, 1.0, 11)
        ece = 0.0
        n_eval = len(y_detect_test)
        if n_eval > 0:
            for bi in range(10):
                blo, bhi = bin_edges[bi], bin_edges[bi + 1]
                bmask = (y_prob >= blo) & (y_prob <= bhi) if bi == 9 else (y_prob >= blo) & (y_prob < bhi)
                if np.sum(bmask) > 0:
                    ece += (np.sum(bmask) / n_eval) * abs(float(np.mean(y_detect_test[bmask])) - float(np.mean(y_prob[bmask])))

        rng = np.random.RandomState(random_state)
        b_aucs = []
        for _ in range(500):
            b_idx = rng.choice(n_eval, size=n_eval, replace=True)
            yb = y_detect_test[b_idx]
            if len(np.unique(yb)) >= 2:
                b_aucs.append(roc_auc_score(yb, y_prob[b_idx]))
        auc_ci_lower = float(np.percentile(b_aucs, 2.5)) if b_aucs else auc
        auc_ci_upper = float(np.percentile(b_aucs, 97.5)) if b_aucs else auc

        gate_passed = bool(auc >= 0.75 and sens_at_90_spec >= 0.60 and ece <= 0.10 and auc_ci_lower > 0.70)
        det_verdict = "PASS" if gate_passed else "NOT VALIDATED"
        is_det_accurate = gate_passed

        if gate_passed:
            det_summary = (
                f"Clinical Screening Gate: PASS on holdout test data ({acc*100:.1f}% accuracy, "
                f"{auc:.3f} ROC-AUC [95% CI: {auc_ci_lower:.3f}-{auc_ci_upper:.3f}], "
                f"{sens_at_90_spec*100:.1f}% Sens@90%Spec, ECE {ece:.3f})."
            )
        else:
            det_summary = (
                f"Clinical Screening Gate: NOT VALIDATED ({acc*100:.1f}% accuracy, "
                f"{auc:.3f} ROC-AUC, {sens_at_90_spec*100:.1f}% Sens@90%Spec, ECE {ece:.3f}). "
                "Fails strict clinical validation criteria."
            )

        is_disjoint = bool(len(set(train_idx).intersection(set(test_idx))) == 0)
        detection_metrics = {
            "accuracy": acc,
            "balanced_accuracy": b_acc,
            "precision": prec,
            "recall": rec,
            "specificity": spec,
            "sensitivity_at_90_specificity": sens_at_90_spec,
            "expected_calibration_error": ece,
            "auc_ci_lower": auc_ci_lower,
            "auc_ci_upper": auc_ci_upper,
            "f1_score": f1,
            "roc_auc": auc,
            "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
            "is_accurate": is_det_accurate,
            "gate_passed": gate_passed,
            "gate_verdict": det_verdict,
            "verdict": det_verdict,
            "summary": det_summary,
            "n_train": len(train_idx),
            "n_test": len(test_idx),
            "disjoint_split_verified": is_disjoint,
            "train_test_overlap_count": len(set(train_idx).intersection(set(test_idx))),
        }

        # 2. Train 5 Complication Detection Models
        self.complication_pipelines.clear()
        complication_results = []
        comp_accuracies = []
        comp_aucs = []

        for comp_meta in self.COMPLICATION_DOMAINS:
            cid = comp_meta["id"]
            cname = comp_meta["name"]
            if cid in df.columns and df[cid].nunique() >= 2:
                y_comp = df[cid].astype(int).to_numpy()
                y_c_train, y_c_test = y_comp[train_idx], y_comp[test_idx]

                c_pipe = Pipeline([("pre", preprocessor), ("clf", _get_comp_clf() if algorithm == "ensemble" else _get_clf())])
                try:
                    c_pipe.fit(X_train, y_c_train)
                    c_pred = c_pipe.predict(X_test)
                    try:
                        c_prob = c_pipe.predict_proba(X_test)[:, 1]
                        c_auc = float(roc_auc_score(y_c_test, c_prob))
                    except Exception:
                        c_auc = float(accuracy_score(y_c_test, c_pred))

                    c_acc = float(accuracy_score(y_c_test, c_pred))
                    c_rec = float(recall_score(y_c_test, c_pred, zero_division=0))
                    c_prec = float(precision_score(y_c_test, c_pred, zero_division=0))
                    c_f1 = float(f1_score(y_c_test, c_pred, zero_division=0))

                    cm_c = confusion_matrix(y_c_test, c_pred)
                    tn_c = int(cm_c[0, 0]) if cm_c.shape == (2, 2) else 0
                    fp_c = int(cm_c[0, 1]) if cm_c.shape == (2, 2) else 0
                    c_spec = float(tn_c / (tn_c + fp_c)) if (tn_c + fp_c) > 0 else 0.0

                    self.complication_pipelines[cid] = c_pipe
                    is_comp_acc = c_acc >= 0.80

                    complication_results.append({
                        "id": cid,
                        "name": cname,
                        "description": comp_meta["description"],
                        "accuracy": c_acc,
                        "roc_auc": c_auc,
                        "sensitivity": c_rec,
                        "specificity": c_spec,
                        "precision": c_prec,
                        "f1_score": c_f1,
                        "is_accurate": is_comp_acc,
                        "verdict": "ACCURATE" if is_comp_acc else ("MARGINAL" if c_acc >= 0.70 else "INACCURATE"),
                    })
                    comp_accuracies.append(c_acc)
                    comp_aucs.append(c_auc)

                except Exception as ex:
                    complication_results.append({
                        "id": cid,
                        "name": cname,
                        "description": comp_meta["description"],
                        "accuracy": 0.0,
                        "roc_auc": 0.5,
                        "is_accurate": False,
                        "verdict": "ERROR",
                        "error": str(ex),
                    })

        mean_comp_acc = float(np.mean(comp_accuracies)) if comp_accuracies else 0.0
        mean_comp_auc = float(np.mean(comp_aucs)) if comp_aucs else 0.5
        is_overall_comp_accurate = mean_comp_acc >= 0.80

        if is_overall_comp_accurate:
            comp_verdict = "ACCURATE"
            comp_summary = f"Complication Detection across all 5 clinical domains is ACCURATE on holdout data (Average {mean_comp_acc*100:.1f}% accuracy, {mean_comp_auc:.3f} ROC-AUC)."
        elif mean_comp_acc >= 0.70:
            comp_verdict = "MARGINAL"
            comp_summary = f"Complication Detection is MODERATELY ACCURATE (Average {mean_comp_acc*100:.1f}% accuracy). Review lower-performing domains."
        else:
            comp_verdict = "INACCURATE"
            comp_summary = f"Complication Detection is INACCURATE (Average {mean_comp_acc*100:.1f}% accuracy). Additional clinical context is required."

        # Retain test and train sample rows for interactive testing & audit
        self.test_data = {
            "X_test": X_test,
            "y_detect_test": y_detect_test,
            "full_df_test": df.iloc[test_idx].copy(),
        }
        self.train_data = {
            "X_train": X_train,
            "y_detect_train": y_detect_train,
            "full_df_train": df.iloc[train_idx].copy(),
        }

        self.metrics = {
            "timestamp": time.time(),
            "training_time_ms": (time.perf_counter() - train_start) * 1000.0,
            "algorithm": algorithm,
            "source_dataset": self.data_source_name,
            "n_samples": len(df),
            "n_features": len(self.feature_cols),
            "feature_columns": self.feature_cols,
            "detection": detection_metrics,
            "complications": {
                "domains": complication_results,
                "mean_accuracy": mean_comp_acc,
                "mean_roc_auc": mean_comp_auc,
                "is_accurate": is_overall_comp_accurate,
                "verdict": comp_verdict,
                "summary": comp_summary,
            },
        }

        return self.metrics

    # -------------------------------------------------------------------------
    # Single Sample Prediction & Accuracy Verification
    # -------------------------------------------------------------------------
    def predict_sample(self, feature_dict: Dict[str, Any], ground_truth: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Predict condition and complications for a sample record and verify accuracy against ground truth."""
        pred_start = time.perf_counter()
        if self.detection_pipeline is None:
            raise ValueError("Model is not trained yet.")

        # Prepare DataFrame
        row_df = pd.DataFrame([{col: feature_dict.get(col, np.nan) for col in self.feature_cols}])

        # 1. Condition Detection
        det_pred = int(self.detection_pipeline.predict(row_df)[0])
        try:
            det_prob = float(self.detection_pipeline.predict_proba(row_df)[0, 1])
        except Exception:
            det_prob = float(det_pred)

        gt = ground_truth or {}
        true_det = gt.get(self.target_col, gt.get("pcos_detected"))

        is_det_correct = None
        if true_det is not None:
            try:
                is_det_correct = (det_pred == int(true_det))
            except Exception:
                pass

        # 2. Complications
        comp_predictions = []
        correct_count = 1 if is_det_correct is True else (0 if is_det_correct is False else None)
        total_verifiable = 1 if is_det_correct is not None else 0

        for comp_meta in self.COMPLICATION_DOMAINS:
            cid = comp_meta["id"]
            if cid in self.complication_pipelines:
                pipe = self.complication_pipelines[cid]
                c_pred = int(pipe.predict(row_df)[0])
                try:
                    c_prob = float(pipe.predict_proba(row_df)[0, 1])
                except Exception:
                    c_prob = float(c_pred)

                true_val = gt.get(cid)
                is_correct = None
                if true_val is not None:
                    try:
                        is_correct = (c_pred == int(true_val))
                        total_verifiable += 1
                        if is_correct:
                            correct_count = (correct_count or 0) + 1
                    except Exception:
                        pass

                comp_predictions.append({
                    "id": cid,
                    "name": comp_meta["name"],
                    "prediction": c_pred,
                    "probability": c_prob,
                    "true_value": true_val,
                    "is_accurate": is_correct,
                })

        overall_concordance = None
        if total_verifiable > 0 and correct_count is not None:
            overall_concordance = float(correct_count / total_verifiable)

        return {
            "detection": {
                "prediction": det_pred,
                "probability": det_prob,
                "label": "Positive (Condition Detected)" if det_pred == 1 else "Negative (Normal)",
                "true_value": true_det,
                "is_accurate": is_det_correct,
            },
            "complications": comp_predictions,
            "overall_accuracy_fraction": f"{correct_count}/{total_verifiable}" if total_verifiable > 0 else "N/A",
            "concordance_rate": overall_concordance,
            "is_case_fully_accurate": (overall_concordance == 1.0) if overall_concordance is not None else None,
            "prediction_latency_ms": (time.perf_counter() - pred_start) * 1000.0,
        }

    # -------------------------------------------------------------------------
    # Export & Persistence
    # -------------------------------------------------------------------------
    def save_model_artifacts(self, output_dir: Union[str, Path]) -> Path:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        run_dir = out / f"model_run_{stamp}"
        run_dir.mkdir(exist_ok=True)

        if JOBLIB_AVAILABLE:
            joblib.dump({
                "detection_model": self.detection_pipeline,
                "complication_models": self.complication_pipelines,
                "feature_cols": self.feature_cols,
                "target_col": self.target_col,
                "metrics": self.metrics,
            }, run_dir / "models.joblib")

        (run_dir / "metrics.json").write_text(json.dumps(self.metrics, indent=2), encoding="utf-8")
        (run_dir / "audit_report.txt").write_text(self.generate_audit_report(), encoding="utf-8")
        return run_dir

    def generate_audit_report(self) -> str:
        if not self.metrics:
            return "No training run completed yet."
        d = self.metrics.get("detection", {})
        c = self.metrics.get("complications", {})

        lines = [
            "================================================================================",
            "ENDO-TWIN NEXUS — MODEL TRAINING & DETECTION ACCURACY AUDIT REPORT",
            "================================================================================",
            f"Audit Timestamp:      {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.metrics.get('timestamp', time.time())))}",
            f"Training Data Source: {self.metrics.get('source_dataset')}",
            f"Algorithm:            {self.metrics.get('algorithm')}",
            f"Total Samples:        {self.metrics.get('n_samples')} (Train: {d.get('n_train', 0)}, Test: {d.get('n_test', 0)})",
            f"Total Features:       {self.metrics.get('n_features')}",
            "",
            "--------------------------------------------------------------------------------",
            "1. CONDITION DETECTION ACCURACY AUDIT",
            "--------------------------------------------------------------------------------",
            f"IS DETECTION ACCURATE?: {d.get('verdict')} ({'YES' if d.get('is_accurate') else 'NO'})",
            f"Summary:                 {d.get('summary')}",
            f"Holdout Test Accuracy:   {d.get('accuracy', 0)*100:.2f}%",
            f"Balanced Accuracy:       {d.get('balanced_accuracy', 0)*100:.2f}%",
            f"ROC-AUC:                 {d.get('roc_auc', 0):.4f}",
            f"Sensitivity (Recall):    {d.get('recall', 0)*100:.2f}%",
            f"Specificity:             {d.get('specificity', 0)*100:.2f}%",
            f"Precision (PPV):         {d.get('precision', 0)*100:.2f}%",
            f"F1-Score:                {d.get('f1_score', 0):.4f}",
            "",
            f"Confusion Matrix:        TN: {d.get('confusion_matrix', {}).get('tn')}  |  FP: {d.get('confusion_matrix', {}).get('fp')}",
            f"                         FN: {d.get('confusion_matrix', {}).get('fn')}  |  TP: {d.get('confusion_matrix', {}).get('tp')}",
            "",
            "--------------------------------------------------------------------------------",
            "2. COMPLICATION DETECTION ACCURACY AUDIT",
            "--------------------------------------------------------------------------------",
            f"ARE COMPLICATIONS ACCURATE?: {c.get('verdict')} ({'YES' if c.get('is_accurate') else 'NO'})",
            f"Summary:                      {c.get('summary')}",
            f"Mean Complication Accuracy:   {c.get('mean_accuracy', 0)*100:.2f}%",
            f"Mean Complication ROC-AUC:    {c.get('mean_roc_auc', 0):.4f}",
            "",
            "Domain-by-Domain Breakdown:",
        ]

        for item in c.get("domains", []):
            lines.append(
                f"  • {item.get('name')}: "
                f"Accurate={item.get('verdict')} | Accuracy={item.get('accuracy', 0)*100:.1f}% | "
                f"Sensitivity={item.get('sensitivity', 0)*100:.1f}% | Specificity={item.get('specificity', 0)*100:.1f}% | "
                f"ROC-AUC={item.get('roc_auc', 0):.3f}"
            )

        lines.extend([
            "",
            "================================================================================",
            "SCIENTIFIC NOTICE & REGULATORY DISCLAIMER:",
            "All results represent engineering and computational validation on experimental",
            "convenience/synthetic or imported cohorts. Not an FDA/CE medical device diagnosis.",
            "================================================================================",
        ])
        return "\n".join(lines)


# =============================================================================
# 2. PYSIDE6 WORKSTATION GUI TAB COMPONENT
# =============================================================================

class ModelTrainingWidget(QWidget):
    """Complete Model Training & Accuracy Verification UI Tab."""

    def __init__(self, root_dir: Optional[Path] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.root_dir = Path(root_dir) if root_dir else Path.cwd()
        self.engine = ModelTrainingEngine(self.root_dir)
        self.tested_people_history: List[Dict[str, Any]] = []
        self._build_ui()
        # Preload benchmark sample in the background if available
        QTimer.singleShot(200, self._quick_load_benchmark_silent)

    # -------------------------------------------------------------------------
    # UI Layout Construction
    # -------------------------------------------------------------------------
    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 16, 18, 20)
        main_layout.setSpacing(12)

        # 1. Header Banner
        main_layout.addWidget(self._build_header())

        # 2. Sub-Tabs
        self.sub_tabs = QTabWidget()
        self.sub_tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #1e293b;
                background: #0d1424;
                border-radius: 12px;
                padding: 10px;
            }
            QTabBar::tab {
                background: #090e1a;
                color: #94a3b8;
                border: 1px solid #162033;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 9px 16px;
                font-weight: 700;
                font-size: 11px;
                margin-right: 4px;
            }
            QTabBar::tab:selected {
                background: #111927;
                color: #38bdf8;
                border-top: 2px solid #38bdf8;
            }
            QTabBar::tab:hover {
                color: #f8fafc;
            }
        """)

        self.sub_tabs.addTab(self._build_tab_import(), "📥  1. Ingest Data (JSON & API)")
        self.sub_tabs.addTab(self._build_tab_train(), "⚙️  2. Model Training")
        self.sub_tabs.addTab(self._build_tab_accuracy(), "📊  3. Accuracy Verification (Detection & Complications)")
        self.sub_tabs.addTab(self._build_tab_testing(), "🔬  4. Live Record Testing")
        self.sub_tabs.addTab(self._build_tab_export(), "💾  5. Export & Audit")

        main_layout.addWidget(self.sub_tabs, 1)

    def _build_header(self) -> QFrame:
        head = QFrame()
        head.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #141c2e,stop:1 #0c1527);border:1px solid #1f2d48;border-radius:14px;padding:12px;")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(12, 8, 12, 8)

        left = QVBoxLayout()
        t = QLabel("🧠  AI Model Training & Accuracy Lab")
        t.setStyleSheet("font-size:20px;font-weight:900;color:#f8fafc;")
        st = QLabel("Import JSON and REST API clinical streams • Train detection & complication models • Verify holdout accuracy")
        st.setStyleSheet("font-size:11px;color:#94a3b8;")
        left.addWidget(t)
        left.addWidget(st)
        hl.addLayout(left, 1)

        # Quick Status Badges
        self.badge_rows = QLabel("Rows: 0")
        self.badge_rows.setStyleSheet("background:#111927;color:#38bdf8;font-weight:800;font-size:11px;padding:6px 12px;border-radius:8px;border:1px solid #1e293b;")
        self.badge_status = QLabel("Status: Awaiting Data")
        self.badge_status.setStyleSheet("background:#111927;color:#f59e0b;font-weight:800;font-size:11px;padding:6px 12px;border-radius:8px;border:1px solid #1e293b;")
        hl.addWidget(self.badge_rows)
        hl.addWidget(self.badge_status)
        return head

    # -------------------------------------------------------------------------
    # TAB 1: DATA INGESTION (JSON & API)
    # -------------------------------------------------------------------------
    def _build_tab_import(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(12)

        # Top Grid: JSON on Left, API on Right
        grid = QGridLayout()

        # 1. JSON Card
        json_card = QFrame()
        json_card.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:12px;padding:12px;")
        jv = QVBoxLayout(json_card)
        jt = QLabel("📁  JSON Data Ingestion")
        jt.setStyleSheet("font-weight:800;color:#38bdf8;font-size:13px;")
        jv.addWidget(jt)
        jd = QLabel("Import local JSON files, cohort directories (SYNTH_*.json), or clinical JSON benchmarks.")
        jd.setStyleSheet("color:#64748b;font-size:10px;")
        jd.setWordWrap(True)
        jv.addWidget(jd)

        b_file = QPushButton("📂  Select JSON File...")
        b_file.setStyleSheet("background:#1e293b;color:#f8fafc;padding:8px 12px;border-radius:8px;font-weight:700;")
        b_file.clicked.connect(self._on_choose_json_file)
        jv.addWidget(b_file)

        b_cohort = QPushButton("🗂️  Load Synthetic Cohort JSONs (data/synthetic/cohort/)")
        b_cohort.setStyleSheet("background:#1e293b;color:#f8fafc;padding:8px 12px;border-radius:8px;font-weight:700;")
        b_cohort.clicked.connect(self._on_load_cohort_jsons)
        jv.addWidget(b_cohort)

        b_bench = QPushButton("⚡  1-Click Load Benchmark Clinical Dataset (541 Records)")
        b_bench.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #059669,stop:1 #10b981);color:#fff;padding:8px 12px;border-radius:8px;font-weight:800;")
        b_bench.clicked.connect(self._on_load_preset_benchmark)
        jv.addWidget(b_bench)

        b_paste = QPushButton("📝  Paste / Edit Raw JSON Text...")
        b_paste.setStyleSheet("background:#1e293b;color:#94a3b8;padding:6px 10px;border-radius:8px;font-weight:600;")
        b_paste.clicked.connect(self._on_paste_raw_json)
        jv.addWidget(b_paste)

        b_reports = QPushButton("📑  Load Clinical Reports (Doctor & Patient Reports in Workspace)")
        b_reports.setStyleSheet("background:#1e293b;color:#f8fafc;padding:8px 12px;border-radius:8px;font-weight:700;")
        b_reports.clicked.connect(self._on_load_reports)
        jv.addWidget(b_reports)

        b_online = QPushButton("🌐  Load Online Public Cohorts (Kaggle & Multi-Ethnic)")
        b_online.setStyleSheet("background:#1e293b;color:#f8fafc;padding:8px 12px;border-radius:8px;font-weight:700;")
        b_online.clicked.connect(self._on_load_online_cohorts)
        jv.addWidget(b_online)

        b_aug = QPushButton("🚀  Harmonize All (Local + Online Datasets + Reports)")
        b_aug.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #7c3aed,stop:1 #8b5cf6);color:#fff;padding:8px 12px;border-radius:8px;font-weight:800;")
        b_aug.clicked.connect(self._on_load_augmented_corpus)
        jv.addWidget(b_aug)
        jv.addStretch()

        grid.addWidget(json_card, 0, 0)

        # 2. API Card
        api_card = QFrame()
        api_card.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:12px;padding:12px;")
        av = QVBoxLayout(api_card)
        at = QLabel("🌐  REST API Data Ingestion")
        at.setStyleSheet("font-weight:800;color:#38bdf8;font-size:13px;")
        av.addWidget(at)
        ad = QLabel("Connect to real HTTP/HTTPS endpoints or simulated clinical hospital/wearable streaming APIs.")
        ad.setStyleSheet("color:#64748b;font-size:10px;")
        ad.setWordWrap(True)
        av.addWidget(ad)

        api_form = QFormLayout()
        self.api_preset_cb = QComboBox()
        self.api_preset_cb.addItems([
            "Local Telemetry Server (http://localhost:8000/api/patients)",
            "Hospital FHIR R4 Observations (http://localhost:8080/fhir/Patient)",
            "Continuous Biosensor Stream (http://localhost:5000/telemetry)",
            "Custom REST API Endpoint (HTTP/HTTPS)",
        ])
        self.api_preset_cb.currentIndexChanged.connect(self._on_api_preset_changed)
        api_form.addRow("Preset:", self.api_preset_cb)

        self.api_url_input = QLineEdit("http://localhost:8000/api/patients")
        self.api_url_input.setPlaceholderText("http://localhost:8000/api/patients or https://hospital-server/fhir/patients")
        api_form.addRow("Endpoint URL:", self.api_url_input)

        row_meth = QHBoxLayout()
        self.api_method_cb = QComboBox()
        self.api_method_cb.addItems(["GET", "POST"])
        self.api_headers_input = QLineEdit()
        self.api_headers_input.setPlaceholderText("Optional: Authorization: Bearer token")
        row_meth.addWidget(self.api_method_cb)
        row_meth.addWidget(self.api_headers_input, 1)
        api_form.addRow("Method & Auth:", row_meth)
        av.addLayout(api_form)

        b_fetch = QPushButton("🚀  Fetch Data from API")
        b_fetch.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #2563eb,stop:1 #3b82f6);color:#fff;padding:8px 12px;border-radius:8px;font-weight:800;")
        b_fetch.clicked.connect(self._on_fetch_api_data)
        av.addWidget(b_fetch)
        av.addStretch()

        grid.addWidget(api_card, 0, 1)
        v.addLayout(grid)

        # Bottom Area: Data Summary & Table Preview
        sum_card = QFrame()
        sum_card.setStyleSheet("background:#090e1a;border:1px solid #162033;border-radius:10px;padding:8px;")
        sv = QVBoxLayout(sum_card)
        self.dataset_info_lbl = QLabel("No dataset loaded yet. Choose a JSON file or click 'Load Benchmark Dataset'.")
        self.dataset_info_lbl.setStyleSheet("color:#cbd5e1;font-weight:700;font-size:11px;")
        sv.addWidget(self.dataset_info_lbl)

        # Target Selector Row
        t_row = QHBoxLayout()
        t_row.addWidget(QLabel("Primary Condition Detection Target:"))
        self.target_selector = QComboBox()
        self.target_selector.currentTextChanged.connect(self._on_target_selection_changed)
        t_row.addWidget(self.target_selector, 1)
        t_row.addSpacing(20)
        self.complications_info_lbl = QLabel("Mapped Complications: 5 domains (Glycemic, BP, Metabolic, Cycle, Autonomic)")
        self.complications_info_lbl.setStyleSheet("color:#38bdf8;font-size:10px;font-weight:700;")
        t_row.addWidget(self.complications_info_lbl)
        sv.addLayout(t_row)

        self.table_preview = QTableWidget(0, 0)
        self.table_preview.setStyleSheet("background:#080c16;gridline-color:#1e293b;color:#e2e8f0;font-size:11px;")
        self.table_preview.setMaximumHeight(180)
        sv.addWidget(self.table_preview)
        v.addWidget(sum_card, 1)
        return page

    # -------------------------------------------------------------------------
    # TAB 2: MODEL TRAINING
    # -------------------------------------------------------------------------
    def _build_tab_train(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(14)

        opt_card = QFrame()
        opt_card.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:12px;padding:14px;")
        ov = QVBoxLayout(opt_card)
        ot = QLabel("⚙️  Training Pipeline & Algorithm Configuration")
        ot.setStyleSheet("color:#f8fafc;font-weight:800;font-size:13px;")
        ov.addWidget(ot)

        f = QFormLayout()
        self.algo_cb = QComboBox()
        self.algo_cb.addItems([
            "Auto Voting Ensemble (HistGB + Random Forest + Balanced LR) [RECOMMENDED]",
            "HistGradientBoostingClassifier (LightGBM-style Gradient Boosting)",
            "RandomForestClassifier (Ensemble of 100 Balanced Trees)",
            "Balanced LogisticRegression (L2 Penalized Linear Model)",
        ])
        f.addRow("Classifier Algorithm:", self.algo_cb)

        split_row = QHBoxLayout()
        self.split_slider = QSlider(Qt.Orientation.Horizontal)
        self.split_slider.setRange(15, 40)
        self.split_slider.setValue(25)
        self.split_lbl = QLabel("25% Holdout Test (75% Train)")
        self.split_lbl.setStyleSheet("color:#38bdf8;font-weight:700;")
        self.split_slider.valueChanged.connect(lambda v: self.split_lbl.setText(f"{v}% Holdout Test ({100-v}% Train)"))
        split_row.addWidget(self.split_slider, 1)
        split_row.addWidget(self.split_lbl)
        f.addRow("Train / Test Split:", split_row)

        self.cb_comp_train = QCheckBox("Simultaneously Train All 5 Complication Detection Sub-Models")
        self.cb_comp_train.setChecked(True)
        self.cb_comp_train.setStyleSheet("color:#f8fafc;font-weight:700;")
        f.addRow("Complications Multi-Task:", self.cb_comp_train)
        ov.addLayout(f)

        # Primary Train Button
        self.train_btn = QPushButton("🚀  TRAIN MODELS & EVALUATE DETECTION ACCURACY")
        self.train_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4f46e5, stop:1 #3b82f6);
                color: #ffffff;
                border: none;
                border-radius: 10px;
                padding: 14px 20px;
                font-size: 13px;
                font-weight: 900;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #60a5fa);
            }
        """)
        self.train_btn.clicked.connect(self._on_train_models)
        ov.addWidget(self.train_btn)
        v.addWidget(opt_card)

        # Progress & Log
        self.train_prog = QProgressBar()
        self.train_prog.setRange(0, 100)
        self.train_prog.setValue(0)
        self.train_prog.setFixedHeight(8)
        self.train_prog.setStyleSheet("QProgressBar{background:#1e293b;border-radius:4px;} QProgressBar::chunk{background:#38bdf8;border-radius:4px;}")
        v.addWidget(self.train_prog)

        self.train_log = QTextEdit()
        self.train_log.setReadOnly(True)
        self.train_log.setStyleSheet("background:#080c16;border:1px solid #162033;color:#94a3b8;font-family:monospace;font-size:11px;")
        self.train_log.setPlaceholderText("Training execution logs will appear here...")
        v.addWidget(self.train_log, 1)
        return page

    # -------------------------------------------------------------------------
    # TAB 3: ACCURACY VERIFICATION ("WHETHER DETECTION & COMPLICATIONS ARE ACCURATE OR NO")
    # -------------------------------------------------------------------------
    def _build_tab_accuracy(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:#0d1424;border:none;}")

        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(14)
        v.setContentsMargins(10, 10, 10, 16)

        # ---------------------------------------------------------------------
        # 1. PRIMARY CONDITION DETECTION ACCURACY
        # ---------------------------------------------------------------------
        det_box = QFrame()
        det_box.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:14px;padding:16px;")
        dv = QVBoxLayout(det_box)
        dv.setSpacing(10)

        dt_row = QHBoxLayout()
        dt_lbl = QLabel("1. Primary Condition Detection Accuracy")
        dt_lbl.setStyleSheet("font-size:15px;font-weight:900;color:#f8fafc;")
        dt_row.addWidget(dt_lbl)
        dt_row.addStretch()

        self.det_verdict_badge = QLabel("AWAITING TRAINING")
        self.det_verdict_badge.setStyleSheet("background:#1e293b;color:#94a3b8;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;")
        dt_row.addWidget(self.det_verdict_badge)
        dv.addLayout(dt_row)

        self.det_summary_lbl = QLabel("Train the model in Tab 2 to verify whether detection is accurate.")
        self.det_summary_lbl.setStyleSheet("color:#cbd5e1;font-size:12px;")
        self.det_summary_lbl.setWordWrap(True)
        dv.addWidget(self.det_summary_lbl)

        # Metric Badges Grid
        m_grid = QGridLayout()
        self.m_det_acc = self._make_metric_tile("HOLD-OUT ACCURACY", "—", "Proportion correct")
        self.m_det_auc = self._make_metric_tile("ROC-AUC SCORE", "—", "Discriminative ability")
        self.m_det_bacc = self._make_metric_tile("BALANCED ACCURACY", "—", "Sensitivity + Spec / 2")
        self.m_det_sens = self._make_metric_tile("SENSITIVITY (RECALL)", "—", "True positive rate")
        self.m_det_spec = self._make_metric_tile("SPECIFICITY", "—", "True negative rate")
        self.m_det_f1 = self._make_metric_tile("F1-SCORE", "—", "Harmonic mean prec/rec")

        for idx, w in enumerate([self.m_det_acc, self.m_det_auc, self.m_det_bacc, self.m_det_sens, self.m_det_spec, self.m_det_f1]):
            m_grid.addWidget(w, idx // 3, idx % 3)
        dv.addLayout(m_grid)

        # Confusion Matrix Tile
        cm_box = QFrame()
        cm_box.setStyleSheet("background:#090e1a;border:1px solid #162033;border-radius:10px;padding:10px;")
        cv = QVBoxLayout(cm_box)
        cv.addWidget(QLabel("Confusion Matrix (Holdout Test Cohort):"))
        self.cm_lbl = QLabel("TN: —   |   FP: —\nFN: —   |   TP: —")
        self.cm_lbl.setStyleSheet("font-family:monospace;font-size:12px;font-weight:800;color:#38bdf8;")
        cv.addWidget(self.cm_lbl)
        dv.addWidget(cm_box)
        v.addWidget(det_box)

        # ---------------------------------------------------------------------
        # 2. COMPLICATION DETECTION ACCURACY
        # ---------------------------------------------------------------------
        comp_box = QFrame()
        comp_box.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:14px;padding:16px;")
        cv = QVBoxLayout(comp_box)
        cv.setSpacing(10)

        ct_row = QHBoxLayout()
        ct_lbl = QLabel("2. Complication Detection Accuracy (5 Clinical Domains)")
        ct_lbl.setStyleSheet("font-size:15px;font-weight:900;color:#f8fafc;")
        ct_row.addWidget(ct_lbl)
        ct_row.addStretch()

        self.comp_verdict_badge = QLabel("AWAITING TRAINING")
        self.comp_verdict_badge.setStyleSheet("background:#1e293b;color:#94a3b8;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;")
        ct_row.addWidget(self.comp_verdict_badge)
        cv.addLayout(ct_row)

        self.comp_summary_lbl = QLabel("Evaluates detection accuracy across Glycemic, Cardiovascular, Metabolic, Endometrial, and Autonomic domains.")
        self.comp_summary_lbl.setStyleSheet("color:#cbd5e1;font-size:12px;")
        self.comp_summary_lbl.setWordWrap(True)
        cv.addWidget(self.comp_summary_lbl)

        # Table of 5 Complication Domains
        self.comp_table = QTableWidget(5, 8)
        self.comp_table.setHorizontalHeaderLabels([
            "Complication Domain",
            "Is Accurate?",
            "Accuracy",
            "ROC-AUC",
            "Sensitivity",
            "Specificity",
            "F1-Score",
            "Clinical Context",
        ])
        self.comp_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.comp_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.comp_table.setStyleSheet("background:#090e1a;gridline-color:#1e293b;color:#f8fafc;font-size:11px;")
        self.comp_table.setMinimumHeight(210)
        cv.addWidget(self.comp_table)
        v.addWidget(comp_box)

        scroll.setWidget(page)
        return scroll

    def _make_metric_tile(self, title: str, value: str, subtext: str) -> QFrame:
        tile = QFrame()
        tile.setStyleSheet("background:#090e1a;border:1px solid #162033;border-radius:10px;padding:8px;")
        tv = QVBoxLayout(tile)
        tv.setContentsMargins(10, 8, 10, 8)
        tv.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setStyleSheet("color:#94a3b8;font-size:9px;font-weight:800;letter-spacing:0.8px;")
        v_lbl = QLabel(value)
        v_lbl.setObjectName("metric_val")
        v_lbl.setStyleSheet("color:#f8fafc;font-size:18px;font-weight:900;")
        s_lbl = QLabel(subtext)
        s_lbl.setStyleSheet("color:#64748b;font-size:9px;")

        tv.addWidget(t_lbl)
        tv.addWidget(v_lbl)
        tv.addWidget(s_lbl)
        return tile

    # -------------------------------------------------------------------------
    # TAB 4: LIVE RECORD TESTING
    # -------------------------------------------------------------------------
    def _build_tab_testing(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea{background:#0d1424;border:none;}")

        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(14)
        v.setContentsMargins(10, 10, 10, 16)

        test_card = QFrame()
        test_card.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:14px;padding:16px;")
        tv = QVBoxLayout(test_card)

        tt = QLabel("🔬  Verify Detection & Complications on Individual Record")
        tt.setStyleSheet("font-size:15px;font-weight:900;color:#f8fafc;")
        tv.addWidget(tt)
        td = QLabel("Load an unseen holdout patient sample or customize clinical and wearable features, then verify if predictions match ground truth.")
        td.setStyleSheet("color:#94a3b8;font-size:11px;")
        tv.addWidget(td)

        btn_row = QHBoxLayout()
        b_rand = QPushButton("🎲  Pick Random Holdout Test Record")
        b_rand.setStyleSheet("background:#1e293b;color:#38bdf8;padding:8px 14px;border-radius:8px;font-weight:700;")
        b_rand.clicked.connect(self._on_pick_random_test_sample)
        btn_row.addWidget(b_rand)
        btn_row.addStretch()
        tv.addLayout(btn_row)

        # Form Inputs
        f_grid = QGridLayout()
        self.in_age = QDoubleSpinBox(); self.in_age.setRange(12, 60); self.in_age.setValue(28.0)
        self.in_bmi = QDoubleSpinBox(); self.in_bmi.setRange(14, 60); self.in_bmi.setValue(24.5)
        self.in_glucose = QDoubleSpinBox(); self.in_glucose.setRange(50, 300); self.in_glucose.setValue(98.0)
        self.in_sbp = QDoubleSpinBox(); self.in_sbp.setRange(70, 220); self.in_sbp.setValue(118.0)
        self.in_dbp = QDoubleSpinBox(); self.in_dbp.setRange(40, 140); self.in_dbp.setValue(78.0)
        self.in_cycle_len = QDoubleSpinBox(); self.in_cycle_len.setRange(15, 120); self.in_cycle_len.setValue(30.0)
        self.in_hr = QDoubleSpinBox(); self.in_hr.setRange(40, 180); self.in_hr.setValue(72.0)
        self.in_hrv = QDoubleSpinBox(); self.in_hrv.setRange(5, 150); self.in_hrv.setValue(48.0)
        self.in_stress = QDoubleSpinBox(); self.in_stress.setRange(0, 100); self.in_stress.setValue(32.0)

        f_grid.addWidget(QLabel("Age (years):"), 0, 0); f_grid.addWidget(self.in_age, 0, 1)
        f_grid.addWidget(QLabel("BMI (kg/m²):"), 0, 2); f_grid.addWidget(self.in_bmi, 0, 3)
        f_grid.addWidget(QLabel("Fasting Glucose / RBS:"), 1, 0); f_grid.addWidget(self.in_glucose, 1, 1)
        f_grid.addWidget(QLabel("Systolic BP (mmHg):"), 1, 2); f_grid.addWidget(self.in_sbp, 1, 3)
        f_grid.addWidget(QLabel("Diastolic BP (mmHg):"), 2, 0); f_grid.addWidget(self.in_dbp, 2, 1)
        f_grid.addWidget(QLabel("Cycle Length (days):"), 2, 2); f_grid.addWidget(self.in_cycle_len, 2, 3)
        f_grid.addWidget(QLabel("Heart Rate (bpm):"), 3, 0); f_grid.addWidget(self.in_hr, 3, 1)
        f_grid.addWidget(QLabel("HRV RMSSD (ms):"), 3, 2); f_grid.addWidget(self.in_hrv, 3, 3)
        f_grid.addWidget(QLabel("Stress Index (0-100):"), 4, 0); f_grid.addWidget(self.in_stress, 4, 1)

        tv.addLayout(f_grid)

        b_check = QPushButton("⚡  Check Detection & Complications Accuracy on This Record")
        b_check.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #059669,stop:1 #10b981);color:#fff;padding:10px 16px;border-radius:10px;font-weight:900;")
        b_check.clicked.connect(self._on_check_sample_accuracy)
        tv.addWidget(b_check)
        v.addWidget(test_card)

        # Results Display Card
        res_card = QFrame()
        res_card.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:14px;padding:16px;")
        rv = QVBoxLayout(res_card)
        self.res_badge = QLabel("Awaiting Record Evaluation")
        self.res_badge.setStyleSheet("font-size:14px;font-weight:800;color:#94a3b8;")
        rv.addWidget(self.res_badge)

        self.res_table = QTableWidget(6, 5)
        self.res_table.setHorizontalHeaderLabels([
            "Target / Detection Type",
            "Actual Ground Truth",
            "Model Prediction",
            "Confidence / Probability",
            "Is Prediction Accurate?",
        ])
        self.res_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.res_table.setStyleSheet("background:#090e1a;gridline-color:#1e293b;color:#f8fafc;font-size:11px;")
        self.res_table.setMinimumHeight(220)
        rv.addWidget(self.res_table)
        v.addWidget(res_card)

        # Cumulative Multi-Record Evaluation History Card (Never deletes data when checking >5 people)
        cohort_card = QFrame()
        cohort_card.setStyleSheet("background:#111927;border:1px solid #1e293b;border-radius:14px;padding:16px;")
        cv = QVBoxLayout(cohort_card)

        c_top = QHBoxLayout()
        ct_lbl = QLabel("📋  Cumulative Multi-Record Evaluation History (Retains All Checked People)")
        ct_lbl.setStyleSheet("font-size:14px;font-weight:900;color:#f8fafc;")
        c_top.addWidget(ct_lbl)
        c_top.addStretch()

        b_batch = QPushButton("⚡  Batch Test Next 5 People")
        b_batch.setStyleSheet("background:#1e293b;color:#38bdf8;padding:6px 12px;border-radius:8px;font-weight:700;font-size:11px;")
        b_batch.clicked.connect(self._on_batch_test_people)
        c_top.addWidget(b_batch)

        b_export_hist = QPushButton("📥  Export History (.csv)")
        b_export_hist.setStyleSheet("background:#1e293b;color:#34d399;padding:6px 12px;border-radius:8px;font-weight:700;font-size:11px;")
        b_export_hist.clicked.connect(self._on_export_cohort_history)
        c_top.addWidget(b_export_hist)

        b_clear = QPushButton("🗑  Clear History")
        b_clear.setStyleSheet("background:#1e293b;color:#f87171;padding:6px 10px;border-radius:8px;font-weight:700;font-size:11px;")
        b_clear.clicked.connect(self._on_clear_cohort_history)
        c_top.addWidget(b_clear)
        cv.addLayout(c_top)

        self.cohort_summary_lbl = QLabel("0 people evaluated • No data is deleted when testing more than 5 people.")
        self.cohort_summary_lbl.setStyleSheet("color:#94a3b8;font-size:11px;font-weight:600;")
        cv.addWidget(self.cohort_summary_lbl)

        self.cohort_table = QTableWidget(0, 8)
        self.cohort_table.setHorizontalHeaderLabels([
            "#", "Time", "Patient / Record", "Age / BMI", "Detection Pred (Truth)", "Complications Flagged", "Verdict", "Accuracy %"
        ])
        self.cohort_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.cohort_table.setStyleSheet("background:#090e1a;gridline-color:#1e293b;color:#f8fafc;font-size:11px;")
        self.cohort_table.setMinimumHeight(240)
        cv.addWidget(self.cohort_table)

        v.addWidget(cohort_card)

        scroll.setWidget(page)
        return scroll

    # -------------------------------------------------------------------------
    # TAB 5: EXPORT & AUDIT
    # -------------------------------------------------------------------------
    def _build_tab_export(self) -> QWidget:
        page = QWidget()
        v = QVBoxLayout(page)
        v.setSpacing(12)

        top_row = QHBoxLayout()
        b_exp = QPushButton("📄  Export Audit Report (.txt)...")
        b_exp.setStyleSheet("background:#1e293b;color:#f8fafc;padding:8px 14px;border-radius:8px;font-weight:700;")
        b_exp.clicked.connect(self._on_export_report)
        top_row.addWidget(b_exp)

        b_save = QPushButton("💾  Save Trained Model Artifacts (.joblib & .json)...")
        b_save.setStyleSheet("background:#1e293b;color:#38bdf8;padding:8px 14px;border-radius:8px;font-weight:700;")
        b_save.clicked.connect(self._on_save_model)
        top_row.addWidget(b_save)
        top_row.addStretch()
        v.addLayout(top_row)

        self.audit_text = QTextEdit()
        self.audit_text.setReadOnly(True)
        self.audit_text.setStyleSheet("background:#080c16;border:1px solid #162033;color:#e2e8f0;font-family:monospace;font-size:11px;")
        v.addWidget(self.audit_text, 1)
        return page

    # -------------------------------------------------------------------------
    # Controller Actions & Handlers
    # -------------------------------------------------------------------------
    def _quick_load_benchmark_silent(self):
        try:
            self.engine.load_preset_benchmark()
            self._update_dataset_view()
        except Exception:
            pass

    def _on_choose_json_file(self):
        fp, _ = QFileDialog.getOpenFileName(self, "Select JSON Training Data", str(self.root_dir / "data"), "JSON files (*.json)")
        if not fp:
            return
        ok, msg, count = self.engine.load_from_json_file(fp)
        if ok:
            QMessageBox.information(self, "JSON Ingestion Success", msg)
            self._update_dataset_view()
        else:
            QMessageBox.critical(self, "JSON Ingestion Failed", msg)

    def _on_load_cohort_jsons(self):
        c_dir = self.root_dir / "data" / "synthetic" / "cohort"
        ok, msg, count = self.engine.load_from_cohort_folder(c_dir)
        if ok:
            QMessageBox.information(self, "Cohort JSON Ingestion", msg)
            self._update_dataset_view()
        else:
            QMessageBox.warning(self, "Cohort Ingestion", msg)

    def _on_load_preset_benchmark(self):
        ok, msg, count = self.engine.load_preset_benchmark()
        if ok:
            QMessageBox.information(self, "Benchmark Loaded", msg)
            self._update_dataset_view()
        else:
            QMessageBox.critical(self, "Benchmark Error", msg)

    def _on_load_reports(self):
        ok, msg, count = self.engine.load_from_reports()
        if ok:
            QMessageBox.information(self, "Reports Loaded", msg)
            self._update_dataset_view()
        else:
            QMessageBox.warning(self, "Reports Ingestion", msg)

    def _on_load_online_cohorts(self):
        ok, msg, count = self.engine.load_from_online_data()
        if ok:
            QMessageBox.information(self, "Online Cohort Loaded", msg)
            self._update_dataset_view()
        else:
            QMessageBox.warning(self, "Online Data Fetch", msg)

    def _on_load_augmented_corpus(self):
        ok, msg, count = self.engine.load_augmented_corpus()
        if ok:
            QMessageBox.information(self, "Harmonized Corpus Loaded", msg)
            self._update_dataset_view()
        else:
            QMessageBox.critical(self, "Corpus Ingestion Error", msg)

    def _on_paste_raw_json(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Paste Raw JSON Dataset")
        dlg.setMinimumSize(600, 400)
        dlg.setStyleSheet("background:#080c16;color:#f8fafc;")
        dl = QVBoxLayout(dlg)
        dl.addWidget(QLabel("Paste JSON array or dictionary:"))
        te = QTextEdit()
        te.setStyleSheet("background:#111927;color:#e2e8f0;font-family:monospace;")
        te.setPlaceholderText('[\n  {"age": 28, "bmi": 24.5, "pcos_detected": 1, ...}\n]')
        dl.addWidget(te)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        dl.addWidget(bb)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            raw = te.toPlainText().strip()
            if raw:
                ok, msg, _ = self.engine.load_from_json_string(raw)
                if ok:
                    QMessageBox.information(self, "Import Success", msg)
                    self._update_dataset_view()
                else:
                    QMessageBox.critical(self, "Parse Error", msg)

    def _on_api_preset_changed(self, idx: int):
        presets = [
            "http://localhost:8000/api/patients",
            "http://localhost:8080/fhir/Patient",
            "http://localhost:5000/telemetry",
            "https://clinical-registry.hospital.org/v1/cohort",
        ]
        if idx < len(presets):
            self.api_url_input.setText(presets[idx])

    def _on_fetch_api_data(self):
        url = self.api_url_input.text().strip()
        method = self.api_method_cb.currentText()
        if not url:
            QMessageBox.warning(self, "API Ingestion", "Please enter an API URL or select a preset endpoint.")
            return

        headers = {}
        raw_h = self.api_headers_input.text().strip()
        if ":" in raw_h:
            k, v = raw_h.split(":", 1)
            headers[k.strip()] = v.strip()

        ok, msg, count = self.engine.load_from_api(url, method=method, headers=headers)
        if ok:
            QMessageBox.information(self, "API Ingestion Success", msg)
            self._update_dataset_view()
        else:
            QMessageBox.critical(self, "API Ingestion Failed", msg)

    def _update_dataset_view(self):
        df = self.engine.processed_df
        if df is None or df.empty:
            return

        n_rows, n_cols = df.shape
        self.badge_rows.setText(f"Rows: {n_rows}")
        self.badge_status.setText("Status: Data Loaded")
        self.badge_status.setStyleSheet("background:#111927;color:#10b981;font-weight:800;font-size:11px;padding:6px 12px;border-radius:8px;border:1px solid #1e293b;")

        src = self.engine.data_source_name
        self.dataset_info_lbl.setText(f"Loaded {n_rows} patient records with {len(self.engine.feature_cols)} usable features from {src}.")

        # Populate target selector
        self.target_selector.blockSignals(True)
        self.target_selector.clear()
        self.target_selector.addItems([str(c) for c in df.columns])
        if self.engine.target_col in df.columns:
            self.target_selector.setCurrentText(self.engine.target_col)
        self.target_selector.blockSignals(False)

        # Populate table preview (first 12 rows)
        preview_rows = min(12, n_rows)
        preview_cols = min(12, n_cols)
        cols = list(df.columns)[:preview_cols]

        self.table_preview.setRowCount(preview_rows)
        self.table_preview.setColumnCount(preview_cols)
        self.table_preview.setHorizontalHeaderLabels([str(c) for c in cols])

        for r in range(preview_rows):
            for c_idx, col in enumerate(cols):
                val = df.iat[r, c_idx]
                item = QTableWidgetItem(f"{val:.2f}" if isinstance(val, (float, np.floating)) else str(val))
                self.table_preview.setItem(r, c_idx, item)

    def _on_target_selection_changed(self, text: str):
        if text and self.engine.processed_df is not None and text in self.engine.processed_df.columns:
            self.engine.target_col = text
            self.engine._standardize_and_derive_targets()

    def _on_train_models(self):
        if self.engine.processed_df is None or self.engine.processed_df.empty:
            QMessageBox.warning(self, "Training Blocked", "Please load JSON or API data first.")
            return

        algo_key = "ensemble"
        algo_text = self.algo_cb.currentText()
        if "HistGradientBoosting" in algo_text:
            algo_key = "hist_gb"
        elif "RandomForest" in algo_text:
            algo_key = "rf"
        elif "LogisticRegression" in algo_text:
            algo_key = "lr"

        test_pct = self.split_slider.value() / 100.0

        self.train_prog.setValue(20)
        self.train_log.append(f"[{time.strftime('%H:%M:%S')}] Ingesting {len(self.engine.processed_df)} rows for training...")
        self.train_log.append(f"[{time.strftime('%H:%M:%S')}] Selected algorithm: {algo_key.upper()} with {int(test_pct*100)}% holdout test.")

        QApplication.processEvents()

        try:
            self.train_prog.setValue(60)
            metrics = self.engine.train(algorithm=algo_key, test_pct=test_pct)
            self.train_prog.setValue(100)

            det = metrics["detection"]
            comp = metrics["complications"]

            self.train_log.append(f"[{time.strftime('%H:%M:%S')}] ✅ Condition Detection Accuracy: {det['accuracy']*100:.1f}% (Verdict: {det['verdict']})")
            self.train_log.append(f"[{time.strftime('%H:%M:%S')}] ✅ Complication Detection Mean Accuracy: {comp['mean_accuracy']*100:.1f}% (Verdict: {comp['verdict']})")
            self.train_log.append(f"[{time.strftime('%H:%M:%S')}] Model training complete. Inspect Tab 3 for full accuracy audit.")

            # Update accuracy dashboard
            self._refresh_accuracy_tab()
            self.audit_text.setPlainText(self.engine.generate_audit_report())
            self.badge_status.setText("Status: Models Trained")

            # Switch to accuracy tab
            self.sub_tabs.setCurrentIndex(2)

        except Exception as e:
            self.train_prog.setValue(0)
            self.train_log.append(f"[{time.strftime('%H:%M:%S')}] ❌ Training Failed: {type(e).__name__}: {e}")
            QMessageBox.critical(self, "Training Error", f"Training encountered an error:\n{e}")

    def _refresh_accuracy_tab(self):
        metrics = self.engine.metrics
        if not metrics:
            return

        det = metrics.get("detection", {})
        comp = metrics.get("complications", {})

        # 1. Condition Detection Verdict
        det_verdict = det.get("verdict", "UNKNOWN")
        det_acc = det.get("accuracy", 0.0)
        if det.get("is_accurate"):
            self.det_verdict_badge.setText(f"✅  ACCURATE — {det_acc*100:.1f}% TEST ACCURACY")
            self.det_verdict_badge.setStyleSheet("background:#064e3b;color:#34d399;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;border:1px solid #059669;")
        elif det_verdict == "MARGINAL":
            self.det_verdict_badge.setText(f"⚠️  MODERATE — {det_acc*100:.1f}% TEST ACCURACY")
            self.det_verdict_badge.setStyleSheet("background:#451a03;color:#fbbf24;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;border:1px solid #d97706;")
        else:
            self.det_verdict_badge.setText(f"❌  INACCURATE — {det_acc*100:.1f}% TEST ACCURACY")
            self.det_verdict_badge.setStyleSheet("background:#4c0519;color:#f87171;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;border:1px solid #e11d48;")

        self.det_summary_lbl.setText(det.get("summary", ""))

        # Metric Tiles
        self.m_det_acc.findChild(QLabel, "metric_val").setText(f"{det.get('accuracy', 0)*100:.1f}%")
        self.m_det_auc.findChild(QLabel, "metric_val").setText(f"{det.get('roc_auc', 0):.3f}")
        self.m_det_bacc.findChild(QLabel, "metric_val").setText(f"{det.get('balanced_accuracy', 0)*100:.1f}%")
        self.m_det_sens.findChild(QLabel, "metric_val").setText(f"{det.get('recall', 0)*100:.1f}%")
        self.m_det_spec.findChild(QLabel, "metric_val").setText(f"{det.get('specificity', 0)*100:.1f}%")
        self.m_det_f1.findChild(QLabel, "metric_val").setText(f"{det.get('f1_score', 0):.3f}")

        cm = det.get("confusion_matrix", {})
        self.cm_lbl.setText(f"TN: {cm.get('tn', 0)} (True Neg)    |   FP: {cm.get('fp', 0)} (False Alarm)\nFN: {cm.get('fn', 0)} (Missed Case) |   TP: {cm.get('tp', 0)} (Detected)")

        # 2. Complications Verdict
        comp_verdict = comp.get("verdict", "UNKNOWN")
        mean_acc = comp.get("mean_accuracy", 0.0)
        if comp.get("is_accurate"):
            self.comp_verdict_badge.setText(f"✅  ACCURATE — {mean_acc*100:.1f}% MEAN COMPLICATION ACCURACY")
            self.comp_verdict_badge.setStyleSheet("background:#064e3b;color:#34d399;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;border:1px solid #059669;")
        elif comp_verdict == "MARGINAL":
            self.comp_verdict_badge.setText(f"⚠️  MODERATE — {mean_acc*100:.1f}% MEAN COMPLICATION ACCURACY")
            self.comp_verdict_badge.setStyleSheet("background:#451a03;color:#fbbf24;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;border:1px solid #d97706;")
        else:
            self.comp_verdict_badge.setText(f"❌  INACCURATE — {mean_acc*100:.1f}% MEAN COMPLICATION ACCURACY")
            self.comp_verdict_badge.setStyleSheet("background:#4c0519;color:#f87171;font-size:12px;font-weight:900;padding:6px 14px;border-radius:8px;border:1px solid #e11d48;")

        self.comp_summary_lbl.setText(comp.get("summary", ""))

        # Table Populate
        domains = comp.get("domains", [])
        self.comp_table.setRowCount(len(domains))
        for r, row in enumerate(domains):
            is_acc = row.get("is_accurate", False)
            badge_text = "✅ ACCURATE" if is_acc else ("⚠️ MARGINAL" if row.get("verdict") == "MARGINAL" else "❌ INACCURATE")

            self.comp_table.setItem(r, 0, QTableWidgetItem(str(row.get("name"))))
            v_item = QTableWidgetItem(badge_text)
            v_item.setForeground(QColor("#34d399") if is_acc else QColor("#fbbf24" if badge_text.startswith("⚠️") else "#f87171"))
            self.comp_table.setItem(r, 1, v_item)

            self.comp_table.setItem(r, 2, QTableWidgetItem(f"{row.get('accuracy', 0)*100:.1f}%"))
            self.comp_table.setItem(r, 3, QTableWidgetItem(f"{row.get('roc_auc', 0):.3f}"))
            self.comp_table.setItem(r, 4, QTableWidgetItem(f"{row.get('sensitivity', 0)*100:.1f}%"))
            self.comp_table.setItem(r, 5, QTableWidgetItem(f"{row.get('specificity', 0)*100:.1f}%"))
            self.comp_table.setItem(r, 6, QTableWidgetItem(f"{row.get('f1_score', 0):.3f}"))
            self.comp_table.setItem(r, 7, QTableWidgetItem(str(row.get("description"))))

    # -------------------------------------------------------------------------
    # TAB 4: LIVE RECORD TESTING HANDLERS
    # -------------------------------------------------------------------------
    def _on_pick_random_test_sample(self):
        if not self.engine.test_data:
            QMessageBox.warning(self, "No Test Records", "Please train models in Tab 2 first to generate test holdouts.")
            return

        full_df = self.engine.test_data["full_df_test"]
        if full_df.empty:
            return

        sample = full_df.sample(n=1).iloc[0]
        self._current_test_sample = sample.to_dict()

        # Set values to input fields
        self.in_age.setValue(float(sample.get("age", sample.get("Age (yrs)", 28.0))))
        self.in_bmi.setValue(float(sample.get("bmi", sample.get("BMI", 24.5))))
        self.in_glucose.setValue(float(sample.get("fasting_glucose_mg_dl", sample.get("RBS(mg/dl)", 98.0))))
        self.in_sbp.setValue(float(sample.get("systolic_bp", sample.get("BP _Systolic (mmHg)", 118.0))))
        self.in_dbp.setValue(float(sample.get("diastolic_bp", sample.get("BP _Diastolic (mmHg)", 78.0))))
        self.in_cycle_len.setValue(float(sample.get("cycle_length_days", sample.get("Cycle length(days)", 30.0))))
        self.in_hr.setValue(float(sample.get("pulse_rate_bpm", sample.get("Pulse rate(bpm)", sample.get("hr_bpm", 72.0)))))
        self.in_hrv.setValue(float(sample.get("hrv_rmssd_ms", sample.get("rmssd_ms", 48.0))))
        self.in_stress.setValue(float(sample.get("stress_index", 32.0)))

        self._on_check_sample_accuracy()

    def _on_check_sample_accuracy(self):
        if self.engine.detection_pipeline is None:
            QMessageBox.warning(self, "Model Required", "Train models first in Tab 2.")
            return

        inputs = {
            "age": self.in_age.value(),
            "bmi": self.in_bmi.value(),
            "fasting_glucose_mg_dl": self.in_glucose.value(),
            "RBS(mg/dl)": self.in_glucose.value(),
            "systolic_bp": self.in_sbp.value(),
            "BP _Systolic (mmHg)": self.in_sbp.value(),
            "diastolic_bp": self.in_dbp.value(),
            "BP _Diastolic (mmHg)": self.in_dbp.value(),
            "cycle_length_days": self.in_cycle_len.value(),
            "Cycle length(days)": self.in_cycle_len.value(),
            "pulse_rate_bpm": self.in_hr.value(),
            "Pulse rate(bpm)": self.in_hr.value(),
            "hr_bpm": self.in_hr.value(),
            "hrv_rmssd_ms": self.in_hrv.value(),
            "rmssd_ms": self.in_hrv.value(),
            "stress_index": self.in_stress.value(),
        }

        # If we have a ground truth from picked sample
        gt = getattr(self, "_current_test_sample", None) or {}
        res = self.engine.predict_sample(inputs, ground_truth=gt)

        # Update Verdict Badge
        case_acc = res.get("is_case_fully_accurate")
        frac = res.get("overall_accuracy_fraction", "")
        lat_ms = res.get("prediction_latency_ms", 0.0)
        lat_str = f" • ⏱️ Evaluated in {lat_ms:.1f} ms" if lat_ms > 0 else ""
        if case_acc is True:
            self.res_badge.setText(f"✅  ALL PREDICTIONS ACCURATE ON THIS SAMPLE ({frac} Matches){lat_str}")
            self.res_badge.setStyleSheet("font-size:14px;font-weight:900;color:#34d399;")
        elif case_acc is False:
            self.res_badge.setText(f"⚠️  PARTIAL ACCURACY ON THIS SAMPLE ({frac} Matches){lat_str}")
            self.res_badge.setStyleSheet("font-size:14px;font-weight:900;color:#fbbf24;")
        else:
            self.res_badge.setText(f"Inference Generated{lat_str} (Ground Truth Not Provided for this Sample)")
            self.res_badge.setStyleSheet("font-size:13px;font-weight:700;color:#38bdf8;")

        # Populate Results Table
        # Row 0: Condition Detection
        det = res["detection"]
        d_gt_str = str(det.get("true_value", "—"))
        if d_gt_str in ["1", "1.0"]: d_gt_str = "Positive"
        elif d_gt_str in ["0", "0.0"]: d_gt_str = "Negative"

        self.res_table.setItem(0, 0, QTableWidgetItem("Primary Condition Detection"))
        self.res_table.setItem(0, 1, QTableWidgetItem(d_gt_str))
        self.res_table.setItem(0, 2, QTableWidgetItem(det.get("label")))
        self.res_table.setItem(0, 3, QTableWidgetItem(f"{det.get('probability', 0)*100:.1f}%"))

        det_acc_str = "✅ ACCURATE" if det.get("is_accurate") is True else ("❌ INACCURATE" if det.get("is_accurate") is False else "UNVERIFIED")
        d_item = QTableWidgetItem(det_acc_str)
        d_item.setForeground(QColor("#34d399") if det_acc_str.startswith("✅") else (QColor("#f87171") if det_acc_str.startswith("❌") else QColor("#94a3b8")))
        self.res_table.setItem(0, 4, d_item)

        # Rows 1-5: Complications
        comps = res.get("complications", [])
        for r_idx, comp_res in enumerate(comps):
            r = r_idx + 1
            name = comp_res.get("name")
            pred = "Risk Detected" if comp_res.get("prediction") == 1 else "Normal"
            prob = comp_res.get("probability", 0.0)

            c_gt_val = comp_res.get("true_value")
            c_gt_str = "—"
            if c_gt_val is not None:
                c_gt_str = "Risk Present" if int(c_gt_val) == 1 else "Normal"

            is_c_acc = comp_res.get("is_accurate")
            c_acc_str = "✅ ACCURATE" if is_c_acc is True else ("❌ INACCURATE" if is_c_acc is False else "UNVERIFIED")

            self.res_table.setItem(r, 0, QTableWidgetItem(name))
            self.res_table.setItem(r, 1, QTableWidgetItem(c_gt_str))
            self.res_table.setItem(r, 2, QTableWidgetItem(pred))
            self.res_table.setItem(r, 3, QTableWidgetItem(f"{prob*100:.1f}%"))

            c_item = QTableWidgetItem(c_acc_str)
            c_item.setForeground(QColor("#34d399") if c_acc_str.startswith("✅") else (QColor("#f87171") if c_acc_str.startswith("❌") else QColor("#94a3b8")))
            self.res_table.setItem(r, 4, c_item)

        # Append to Cumulative Multi-Record Cohort History
        patient_label = (gt.get("Patient File No.") or gt.get("ID") or gt.get("participant_id")
                         or f"Sample-{len(self.tested_people_history) + 1}")
        age_bmi_str = f"Age {inputs['age']:.0f} • BMI {inputs['bmi']:.1f}"
        p_truth = "Pos" if d_gt_str == "Positive" else ("Neg" if d_gt_str == "Negative" else "—")
        p_pred = "Pos" if det.get("label") == "Positive" else "Neg"
        p_str = f"{p_pred} (Truth: {p_truth})"

        c_flagged = sum(1 for c in comps if c.get("prediction") == 1)
        c_str = f"{c_flagged} of {len(comps)} flagged"

        verdict_str = "ACCURATE" if case_acc is True else ("PARTIAL" if case_acc is False else "INFERRED")
        acc_pct_str = f"{frac}" if frac else "—"

        rec_entry = {
            "timestamp": time.strftime("%H:%M:%S"),
            "patient": patient_label,
            "age_bmi": age_bmi_str,
            "condition": p_str,
            "complications": c_str,
            "verdict": verdict_str,
            "accuracy": acc_pct_str,
            "is_accurate": case_acc,
        }
        self.tested_people_history.append(rec_entry)

        # Prepend to cohort table so newest is at the top
        self.cohort_table.insertRow(0)
        self.cohort_table.setItem(0, 0, QTableWidgetItem(str(len(self.tested_people_history))))
        self.cohort_table.setItem(0, 1, QTableWidgetItem(rec_entry["timestamp"]))
        self.cohort_table.setItem(0, 2, QTableWidgetItem(str(patient_label)))
        self.cohort_table.setItem(0, 3, QTableWidgetItem(age_bmi_str))
        self.cohort_table.setItem(0, 4, QTableWidgetItem(p_str))
        self.cohort_table.setItem(0, 5, QTableWidgetItem(c_str))
        v_item = QTableWidgetItem(verdict_str)
        v_item.setForeground(QColor("#34d399") if verdict_str == "ACCURATE" else (QColor("#fbbf24") if verdict_str == "PARTIAL" else QColor("#38bdf8")))
        self.cohort_table.setItem(0, 6, v_item)
        self.cohort_table.setItem(0, 7, QTableWidgetItem(acc_pct_str))

        n_tot = len(self.tested_people_history)
        n_acc = sum(1 for e in self.tested_people_history if e.get("is_accurate") is True)
        self.cohort_summary_lbl.setText(
            f"{n_tot} individual people evaluated ({n_acc}/{n_tot} fully accurate) • History preserved indefinitely."
        )

    def _on_batch_test_people(self):
        """Batch test up to 5 holdout patients consecutively without deleting any history."""
        if self.engine.detection_pipeline is None:
            QMessageBox.warning(self, "Model Required", "Train models first in Tab 2.")
            return
        if self.engine.test_df is None or len(self.engine.test_df) == 0:
            QMessageBox.information(self, "No Test Set", "No holdout test split available. Train models in Tab 2 first.")
            return
        n_to_test = min(5, len(self.engine.test_df))
        for _ in range(n_to_test):
            self._on_pick_random_test_sample()
            self._on_check_sample_accuracy()

    def _on_export_cohort_history(self):
        """Export tested cohort history to CSV."""
        if not self.tested_people_history:
            QMessageBox.information(self, "Export History", "No tested people in history yet.")
            return
        fp, _ = QFileDialog.getSaveFileName(self, "Export Multi-Record Verification History", str(self.root_dir / "reports" / "evaluated_people_history.csv"), "CSV files (*.csv)")
        if not fp:
            return
        try:
            df = pd.DataFrame(self.tested_people_history)
            df.to_csv(fp, index=False)
            QMessageBox.information(self, "Export Success", f"Evaluated cohort history saved to:\n{fp}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export CSV: {e}")

    def _on_clear_cohort_history(self):
        """Clear evaluated people history table."""
        if not self.tested_people_history:
            return
        ans = QMessageBox.question(self, "Clear History", "Are you sure you want to clear evaluated people history?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if ans == QMessageBox.StandardButton.Yes:
            self.tested_people_history.clear()
            self.cohort_table.setRowCount(0)
            self.cohort_summary_lbl.setText("0 people evaluated • No data is deleted when testing more than 5 people.")

    # -------------------------------------------------------------------------
    # TAB 5: EXPORT & MODEL SAVE
    # -------------------------------------------------------------------------
    def _on_export_report(self):
        fp, _ = QFileDialog.getSaveFileName(self, "Export Audit Report", str(self.root_dir / "reports" / "model_accuracy_audit.txt"), "Text files (*.txt)")
        if not fp:
            return
        try:
            Path(fp).write_text(self.engine.generate_audit_report(), encoding="utf-8")
            QMessageBox.information(self, "Export Success", f"Audit report successfully exported to:\n{fp}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to save report: {e}")

    def _on_save_model(self):
        try:
            out_dir = self.root_dir / "data" / "model_lab" / "runs"
            run_path = self.engine.save_model_artifacts(out_dir)
            QMessageBox.information(self, "Model Saved", f"Trained model artifacts, metrics, and report saved to:\n{run_path}")
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Failed to save artifacts: {e}")


# Alias for backward compatibility
ModelTrainerWidget = ModelTrainingWidget

