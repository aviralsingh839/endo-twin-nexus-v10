"""Patient/person selector shared by desktop workstations."""
from __future__ import annotations

import sys
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout

from src.personal_twin.profile_store import list_profiles, resolve_patient_name, select_participant


class ParticipantSelector(QDialog):
    def __init__(self, title="Select Patient", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumSize(700, 480)
        self.selected_id = None
        outer = QVBoxLayout(self)
        h = QLabel("Which patient is using this workstation?")
        h.setStyleSheet("font-size:24px;font-weight:900;")
        outer.addWidget(h)
        note = QLabel("Choose the local participant whose Personal Twin, clinical inputs and longitudinal observations should be opened. Each person remains isolated.")
        note.setWordWrap(True)
        outer.addWidget(note)
        self.list = QListWidget()
        outer.addWidget(self.list, 1)
        row = QHBoxLayout()
        add = QPushButton("＋ Add / Manage People")
        add.clicked.connect(self._manage)
        row.addWidget(add)
        row.addStretch()
        outer.addLayout(row)
        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Open)
        box.accepted.connect(self.accept_selected)
        box.rejected.connect(self.reject)
        outer.addWidget(box)
        self._refresh()

    def _refresh(self):
        self.list.clear()
        self.list.setStyleSheet("""
            QListWidget {
                background: #090e1a;
                border: 1px solid #1e293b;
                border-radius: 10px;
                color: #f8fafc;
                font-size: 13px;
                font-weight: 700;
                padding: 6px;
            }
            QListWidget::item {
                padding: 10px 14px;
                border-radius: 8px;
                margin-bottom: 4px;
            }
            QListWidget::item:hover {
                background: #111927;
            }
            QListWidget::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #4f46e5, stop:1 #3b82f6);
                color: #ffffff;
                font-weight: 800;
            }
        """)
        for p in list_profiles():
            pid = str(p.get("participant_id"))
            alias = str(p.get("alias") or p.get("patient_name") or p.get("display_name") or resolve_patient_name(pid, p))
            # Display real human names only, never cryptic codes
            if p.get("_active"):
                line = f"👤  {alias}   (Active Profile)"
            else:
                line = f"👤  {alias}"
            item = QListWidgetItem(line)
            item.setData(256, pid)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)

    def _manage(self):
        from src.personal_twin.onboarding import PeopleManagerDialog
        dlg = PeopleManagerDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._refresh()

    def accept_selected(self):
        item = self.list.currentItem()
        if item is None:
            QMessageBox.warning(self, "Select Patient", "Add a person first, then select the patient.")
            return
        self.selected_id = str(item.data(256))
        select_participant(self.selected_id)
        self.accept()


def choose_participant(title="Select Patient", default_id=None) -> str | None:
    import sys
    for arg in sys.argv[1:]:
        if arg.startswith("--patient="):
            return arg.split("=", 1)[1].strip()
        if arg in ("--demo", "-d", "--live", "-l", "--wifi", "-w") and "--dialog" not in sys.argv:
            from src.personal_twin.profile_store import get_latest_self_learned_participant, get_active_participant
            latest_id = get_latest_self_learned_participant() or get_active_participant()
            if latest_id:
                return latest_id
            profiles = list_profiles()
            active = [p for p in profiles if p.get("_active")]
            return str(active[0]["participant_id"]) if active else (str(profiles[0]["participant_id"]) if profiles else None)
    app = QApplication.instance() or QApplication(sys.argv)
    dlg = ParticipantSelector(title)
    return dlg.selected_id if dlg.exec() == QDialog.DialogCode.Accepted else None
