#!/usr/bin/env python3
"""ENDO-TWIN NEXUS — Standalone AI Model Training & Diagnostic Accuracy Studio (V9.0).

Dedicated standalone research and engineering tool for:
1. Ingesting clinical training datasets (JSON files, REST APIs, Kaggle/online cohorts).
2. Training multi-domain condition detection and 5 complication models.
3. Rigorously auditing accuracy, ROC-AUC, confusion matrices, and domain metrics.
4. Interactive multi-record live holdout testing with cumulative verification history.
5. Exporting model artifacts (.joblib, .json) and clinical audit reports.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QStatusBar
)

from desktop.model_trainer_widget import ModelTrainingWidget
from desktop.workstation_runtime import bring_window_to_front
from desktop.workstation_theme import get_app_qss
APP_QSS = get_app_qss("dark")


class ModelTrainerAppWindow(QMainWindow):
    """Standalone window housing the complete AI Model Training Studio."""

    def __init__(self, root_dir: Path | None = None):
        super().__init__()
        self.root_dir = root_dir or ROOT
        self.setWindowTitle("ENDO-TWIN NEXUS — AI Model Training & Accuracy Studio")
        self.resize(1500, 920)
        self.setMinimumSize(1100, 720)
        self.setStyleSheet(APP_QSS)

        self.trainer_widget = ModelTrainingWidget(self.root_dir, parent=self)
        self.setCentralWidget(self.trainer_widget)

        status = QStatusBar(self)
        status.setStyleSheet("background:#080e1c;color:#94a3b8;font-size:11px;border-top:1px solid #162033;padding:4px 10px;")
        status.showMessage("AI Model Training Studio Ready • Independent Engineering & Validation Environment")
        self.setStatusBar(status)


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    win = ModelTrainerAppWindow(ROOT)
    bring_window_to_front(win, "AI Model Training Studio")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
