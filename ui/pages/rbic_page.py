from zipfile import BadZipFile

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSplitter,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget, QHeaderView, QSizePolicy,
)

from CSCORE.Comps.rbic import load_rbic_tree
from services.rbic_matching import describe_company, suggest_rbic_match


class RBICMatchWorker(QThread):
    matched = Signal(object, str)
    failed = Signal(str)

    def __init__(self, description, branches, parent):
        super().__init__(parent)
        self.description = description
        self.branches = branches

    def run(self):
        try:
            path, reason = suggest_rbic_match(self.description, self.branches)
            self.matched.emit(path, reason)
        except Exception as error:
            self.failed.emit(str(error))


class RBICPage(QWidget):
    match_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.items_by_path = {}
        self.loaded = False
        self.match_worker = None
        self.recommendation = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 28, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Comps Lookup")
        title.setObjectName("PageTitle")
        layout.addWidget(title)
        subtitle = QLabel("Browse FactSet industry groups to identify a category for comparable-company research.")
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)
        self.match_button = QPushButton("Suggest RBIC Match")
        self.match_button.setObjectName("SearchButton")
        self.match_button.setEnabled(False)
        self.match_button.clicked.connect(self.match_requested)
        self.match_status = QLabel()
        self.match_status.setTextFormat(Qt.TextFormat.PlainText)
        self.match_status.setObjectName("PageSubtitle")
        self.match_status.setWordWrap(True)
        self.match_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.match_status.hide()
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        layout.addWidget(splitter, 1)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(1)
        self.tree.setHeaderLabel("Industry group")
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.setAlternatingRowColors(True)
        self.tree.setMinimumWidth(250)
        self.tree.setStyleSheet("QTreeWidget { background: white; font-size: 15px; } QTreeWidget::item { min-height: 28px; }")
        self.tree.currentItemChanged.connect(self.update_description)
        splitter.addWidget(self.tree)

        right_column = QWidget()
        right_layout = QVBoxLayout(right_column)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(14)

        panel = QFrame()
        panel.setObjectName("RBICDetails")
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        panel.setStyleSheet("#RBICDetails { background: white; border: 1px solid #dbe4ef; border-radius: 12px; }")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(22, 20, 22, 20)
        panel_layout.setSpacing(12)
        heading = QHBoxLayout()
        self.group_name = QLabel()
        self.group_name.setTextFormat(Qt.TextFormat.PlainText)
        self.group_name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.group_name.setObjectName("SectionHeader")
        self.group_name.setWordWrap(True)
        heading.addWidget(self.group_name, 1)
        reset = QPushButton("Reset Selection")
        reset.setObjectName("ActionBtn")
        reset.clicked.connect(lambda: self.select_path([]))
        heading.addWidget(reset)
        panel_layout.addLayout(heading)
        self.path_label = QLabel()
        self.path_label.setTextFormat(Qt.TextFormat.PlainText)
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        panel_layout.addWidget(self.path_label)
        self.description = QPlainTextEdit()
        self.description.setReadOnly(True)
        self.description.setFixedHeight(150)
        self.description.setAccessibleName("Industry group description")
        self.description.setStyleSheet("QPlainTextEdit { border: none; color: #243952; font-size: 18px; }")
        panel_layout.addWidget(self.description)
        right_layout.addWidget(panel)

        ai_panel = QFrame()
        ai_panel.setObjectName("RBICMatching")
        ai_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        ai_panel.setStyleSheet("#RBICMatching { background: white; border: 1px solid #dbe4ef; border-radius: 12px; }")
        ai_layout = QVBoxLayout(ai_panel)
        ai_layout.setContentsMargins(22, 20, 22, 20)
        ai_layout.setSpacing(12)
        ai_heading = QHBoxLayout()
        ai_title = QLabel("Let AI find a matching sector")
        ai_title.setObjectName("SectionHeader")
        ai_title.setWordWrap(True)
        ai_heading.addWidget(ai_title, 1)
        ai_heading.addWidget(self.match_button)
        ai_layout.addLayout(ai_heading)
        ai_layout.addWidget(self.match_status)

        self.recommendation_panel = QFrame()
        self.recommendation_panel.setObjectName("RBICRecommendation")
        self.recommendation_panel.setStyleSheet(
            "#RBICRecommendation { background: #f1f6ff; border: 1px solid #c7d8ee; border-radius: 10px; }"
        )
        recommendation_layout = QVBoxLayout(self.recommendation_panel)
        recommendation_layout.setContentsMargins(14, 12, 14, 12)
        recommendation_layout.setSpacing(8)
        recommendation_heading = QHBoxLayout()
        title = QLabel("Suggested match")
        title.setObjectName("SectionHeader")
        recommendation_heading.addWidget(title, 1)
        self.show_recommendation_button = QPushButton("Show in Tree")
        self.show_recommendation_button.setObjectName("ActionBtn")
        self.show_recommendation_button.clicked.connect(self.show_recommendation_in_tree)
        recommendation_heading.addWidget(self.show_recommendation_button)
        recommendation_layout.addLayout(recommendation_heading)
        self.recommendation_name = QLabel()
        self.recommendation_name.setTextFormat(Qt.TextFormat.PlainText)
        self.recommendation_name.setWordWrap(True)
        self.recommendation_name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.recommendation_name.setStyleSheet("font-size: 17px; font-weight: 700; color: #142642;")
        recommendation_layout.addWidget(self.recommendation_name)
        self.recommendation_reason = QPlainTextEdit()
        self.recommendation_reason.setReadOnly(True)
        self.recommendation_reason.setAccessibleName("Suggested match rationale")
        self.recommendation_reason.setFixedHeight(120)
        self.recommendation_reason.setStyleSheet(
            "QPlainTextEdit { background: transparent; border: none; color: #243952; font-size: 16px; }"
        )
        recommendation_layout.addWidget(self.recommendation_reason, 1)
        self.recommendation_panel.hide()
        ai_layout.addWidget(self.recommendation_panel)
        right_layout.addWidget(ai_panel)
        right_layout.addStretch(1)
        splitter.addWidget(right_column)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        self.update_description(None)

    def showEvent(self, event):
        super().showEvent(event)
        self.ensure_loaded()

    def ensure_loaded(self):
        if self.loaded:
            return
        try:
            branches = load_rbic_tree()
        except (OSError, ValueError, BadZipFile) as error:
            self.error_label.setText(f"Could not load the RBIC workbook. {error}")
            self.error_label.show()
            return
        self.error_label.hide()
        for parent, children in branches.items():
            branch = self.items_by_path[parent] if parent else self.tree.invisibleRootItem()
            for group in sorted(children.values(), key=lambda item: (item.name.casefold(), item.code)):
                path = (*parent, group.code)
                node = QTreeWidgetItem(branch, [group.name])
                node.setData(0, Qt.ItemDataRole.UserRole, path)
                node.setData(0, Qt.ItemDataRole.UserRole + 1, group.descriptions)
                node.setToolTip(0, group.name)
                self.items_by_path[path] = node
        self.loaded = True
        self.branches = branches
        self.match_button.setEnabled(True)

    def request_match(self, profile, target_company):
        dialog = QDialog(self)
        dialog.setWindowTitle("Suggest RBIC Match")
        dialog.resize(680, 420)
        layout = QVBoxLayout(dialog)
        instruction = QLabel(
            "Review or enter the company's main business activities, products, and revenue mix. "
            "The text you provide will be sent to Gemini."
        )
        instruction.setWordWrap(True)
        layout.addWidget(instruction)
        text = QPlainTextEdit(describe_company(profile, target_company))
        text.setAccessibleName("Company information")
        layout.addWidget(text, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        submit = buttons.addButton("Suggest Match", QDialogButtonBox.ButtonRole.AcceptRole)
        submit.setEnabled(bool(text.toPlainText().strip()))
        text.textChanged.connect(lambda: submit.setEnabled(bool(text.toPlainText().strip())))
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.match_button.setEnabled(False)
        self.match_status.setText("Comparing company activities with the RBIC taxonomy…")
        self.match_status.show()
        self.match_worker = RBICMatchWorker(text.toPlainText().strip(), self.branches, self)
        self.match_worker.matched.connect(self.show_suggestion)
        self.match_worker.failed.connect(self.show_match_error)
        self.match_worker.finished.connect(self.finish_match)
        self.match_worker.start()

    def finish_match(self):
        worker = self.match_worker
        self.match_worker = None
        worker.deleteLater()
        self.match_button.setEnabled(True)

    def show_suggestion(self, path, reason):
        if path:
            self.select_path(path)
            self.set_recommendation({
                "path": list(path), "name": self.group_name.text(), "reason": reason,
            })
            self.match_status.hide()
        else:
            self.match_status.setText(f"No group suggested. {reason}")
            self.match_status.show()

    def set_recommendation(self, recommendation):
        self.recommendation = recommendation
        self.match_status.hide()
        self.recommendation_name.setText(recommendation["name"] if recommendation else "")
        self.recommendation_reason.setPlainText(recommendation["reason"] if recommendation else "")
        self.recommendation_panel.setVisible(recommendation is not None)

    def show_recommendation_in_tree(self):
        if self.recommendation is None:
            return
        self.ensure_loaded()
        path = self.recommendation["path"]
        if tuple(path) in self.items_by_path:
            self.select_path(path)
            self.match_status.hide()
        else:
            self.match_status.setText("The saved recommendation is unavailable in the current RBIC workbook.")
            self.match_status.show()

    def show_match_error(self, message):
        self.match_status.setText(f"Could not suggest an RBIC match. {message}")
        self.match_status.show()

    def selected_path(self):
        item = self.tree.currentItem()
        return list(item.data(0, Qt.ItemDataRole.UserRole)) if item else []

    def select_path(self, path):
        if path:
            self.ensure_loaded()
        item = self.items_by_path.get(tuple(path))
        self.tree.setCurrentItem(item)
        if item:
            ancestor = item.parent()
            while ancestor is not None:
                ancestor.setExpanded(True)
                ancestor = ancestor.parent()
            self.tree.scrollToItem(item)
        else:
            self.tree.clearSelection()
            self.tree.collapseAll()

    def update_description(self, item, previous=None):
        if item is None:
            self.group_name.setText("Select an industry group")
            self.path_label.clear()
            self.description.setPlainText("Expand a sector and select any group to read its description.")
            return
        self.group_name.setText(item.text(0))
        names = []
        branch = item
        while branch is not None:
            names.append(branch.text(0))
            branch = branch.parent()
        self.path_label.setText(" / ".join(reversed(names)))
        descriptions = item.data(0, Qt.ItemDataRole.UserRole + 1)
        self.description.setPlainText("\n\n".join(descriptions) or "No description is available for this group.")
