from dataclasses import dataclass
from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)


@dataclass(frozen=True)
class EngagementDetails:
    target_company: str = ""
    valuation_date: date | None = None
    reference: str = ""
    client: str = ""
    analyst: str = ""
    notes: str = ""


class EngagementDialog(QDialog):
    def __init__(self, details: EngagementDetails, parent=None, focus_date=False):
        super().__init__(parent)
        self.setWindowTitle("Engagement Details")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        if focus_date:
            message = QLabel("Set a valuation date before running Comps Analysis.")
            message.setWordWrap(True)
            layout.addWidget(message)
        form = QFormLayout()
        layout.addLayout(form)

        self.company = QLineEdit(details.target_company)
        form.addRow("&Target company", self.company)
        self.date_enabled = QCheckBox("Set date")
        self.date_enabled.setChecked(details.valuation_date is not None)
        value = details.valuation_date
        self.date = QDateEdit(QDate(value.year, value.month, value.day) if value else QDate.currentDate())
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat("dd MMM yyyy")
        self.date.setEnabled(self.date_enabled.isChecked())
        self.date_enabled.toggled.connect(self.date.setEnabled)
        date_row = QHBoxLayout()
        date_row.addWidget(self.date_enabled)
        date_row.addWidget(self.date, 1)
        form.addRow("Valuation date", date_row)

        more = QPushButton("More details")
        more.setCheckable(True)
        layout.addWidget(more)
        extra_panel = QWidget()
        extra_form = QFormLayout(extra_panel)
        extra_form.setContentsMargins(0, 0, 0, 0)
        self.reference = QLineEdit(details.reference)
        self.client = QLineEdit(details.client)
        self.analyst = QLineEdit(details.analyst)
        self.notes = QPlainTextEdit(details.notes)
        extra_form.addRow("&Engagement reference", self.reference)
        extra_form.addRow("C&lient", self.client)
        extra_form.addRow("&Analyst", self.analyst)
        extra_form.addRow("&Notes", self.notes)
        extra_panel.hide()
        more.toggled.connect(extra_panel.setVisible)
        layout.addWidget(extra_panel)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        if focus_date:
            self.date_enabled.setFocus()
        else:
            self.company.setFocus()

    def details(self):
        return EngagementDetails(
            target_company=self.company.text().strip(),
            valuation_date=self.date.date().toPython() if self.date_enabled.isChecked() else None,
            reference=self.reference.text().strip(),
            client=self.client.text().strip(),
            analyst=self.analyst.text().strip(),
            notes=self.notes.toPlainText().strip(),
        )
