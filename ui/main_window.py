from pathlib import Path

from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox, QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QStackedWidget, QFrame
from PySide6.QtCore import QStandardPaths, QTimer, Qt
from ui.engagement import EngagementDetails, EngagementDialog
from ui.workspace import open_workspace, save_workspace
from ui.pages.home_page import HomePage
from ui.pages.search_page import SearchPage
from ui.pages.market_page import MarketSearchPage
from ui.pages.comps_page import CompsAnalysisPage
from ui.pages.rbic_page import RBICPage

class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ClearStructure Ltd - Valuation Platform")
        self.resize(1150, 780)
        self.engagement = EngagementDetails()
        self.init_ui()
        local_data = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
        self.recovery_path = Path(local_data) / "ClearStructure" / "ValuationAssistant" / "recovery.csw"
        self.recovery_timer = QTimer(self)
        self.recovery_timer.timeout.connect(self.save_recovery)
        self.recovery_timer.start(120_000)

    def init_ui(self):
        # Base container widget
        base_widget = QWidget()
        self.setCentralWidget(base_widget)

        # Main horizontal layout dividing sidebar and content
        main_layout = QHBoxLayout(base_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Sidebar Frame
        self.sidebar = QFrame()
        self.sidebar.setObjectName("SidebarFrame")
        self.sidebar.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(20, 30, 20, 30)
        sidebar_layout.setSpacing(10)
        sidebar_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Sidebar Title
        title_lbl = QLabel("VALUATION HELPER")
        title_lbl.setObjectName("SidebarTitle")
        sidebar_layout.addWidget(title_lbl)

        # Sidebar Divider
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #1e293b; max-height: 1px; border: none; margin-bottom: 15px;")
        sidebar_layout.addWidget(line)

        # Sidebar Buttons
        self.btn_home = QPushButton("  Home")
        self.btn_home.setObjectName("SidebarButton")
        self.btn_home.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_home.setProperty("active", "true")
        self.btn_home.clicked.connect(lambda: self.switch_page(0))
        sidebar_layout.addWidget(self.btn_home)

        self.btn_search = QPushButton("  Company Search")
        self.btn_search.setObjectName("SidebarButton")
        self.btn_search.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_search.setProperty("active", "false")
        self.btn_search.clicked.connect(lambda: self.switch_page(1))
        sidebar_layout.addWidget(self.btn_search)

        self.btn_market = QPushButton("  Market Search")
        self.btn_market.setObjectName("SidebarButton")
        self.btn_market.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_market.setProperty("active", "false")
        self.btn_market.clicked.connect(lambda: self.switch_page(2))
        sidebar_layout.addWidget(self.btn_market)

        self.btn_comps = QPushButton("  Comps Analysis")
        self.btn_comps.setObjectName("SidebarButton")
        self.btn_comps.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_comps.setProperty("active", "false")
        self.btn_comps.clicked.connect(lambda: self.switch_page(3))
        self.btn_rbic = QPushButton("  Comps Lookup")
        self.btn_rbic.setObjectName("SidebarButton")
        self.btn_rbic.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_rbic.setProperty("active", "false")
        self.btn_rbic.clicked.connect(lambda: self.switch_page(4))
        sidebar_layout.addWidget(self.btn_rbic)
        sidebar_layout.addWidget(self.btn_comps)

        main_layout.addWidget(self.sidebar)

        # Right Content Area Stack
        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("ContentFrame")

        # Instantiate Pages
        self.home_page = HomePage()
        self.search_page = SearchPage()
        self.market_page = MarketSearchPage()
        self.comps_page = CompsAnalysisPage()
        self.rbic_page = RBICPage()
        self.rbic_page.match_requested.connect(self.suggest_rbic_match)
        self.comps_page.engagement = self.engagement
        self.comps_page.valuation_date_requested.connect(lambda: self.edit_engagement(focus_date=True))

        # Connect Home launch cards to the same pages as the sidebar.
        self.home_page.navigate_to_search.connect(lambda: self.switch_page(1))
        self.home_page.navigate_to_market.connect(lambda: self.switch_page(2))
        self.home_page.navigate_to_comps.connect(lambda: self.switch_page(3))

        self.content_stack.addWidget(self.home_page)
        self.content_stack.addWidget(self.search_page)
        self.content_stack.addWidget(self.market_page)
        self.content_stack.addWidget(self.comps_page)
        self.content_stack.addWidget(self.rbic_page)

        # Right Container with Top Bar and Content Stack
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Top Bar
        top_bar = QWidget()
        top_bar.setObjectName("TopBar")
        top_bar.setStyleSheet("#TopBar { background-color: #ffffff; border-bottom: 1px solid #e2e8f0; max-height: 48px; }")
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(15, 6, 15, 6)
        top_bar_layout.setSpacing(10)
        top_bar_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.btn_toggle_sidebar = QPushButton("☰")
        self.btn_toggle_sidebar.setObjectName("LangBtn")
        self.btn_toggle_sidebar.setStyleSheet("font-size: 16px; font-weight: bold; padding: 4px 10px;")
        self.btn_toggle_sidebar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_toggle_sidebar.clicked.connect(self.toggle_sidebar)
        top_bar_layout.addWidget(self.btn_toggle_sidebar)

        self.top_bar_title = QLabel("ClearStructure Valuation Platform")
        self.top_bar_title.setStyleSheet("font-size: 13px; font-weight: 600; color: #475569; margin-left: 5px;")
        top_bar_layout.addWidget(self.top_bar_title)
        top_bar_layout.addStretch()
        self.btn_engagement = QPushButton("Engagement Details")
        self.btn_engagement.setObjectName("LangBtn")
        self.btn_engagement.setAccessibleName("Engagement Details")
        self.btn_engagement.clicked.connect(lambda: self.edit_engagement())
        top_bar_layout.addWidget(self.btn_engagement)
        for title, callback in (("Open Workspace", self.choose_workspace), ("Save Workspace", self.choose_workspace_save)):
            button = QPushButton(title)
            button.setObjectName("LangBtn")
            button.clicked.connect(callback)
            top_bar_layout.addWidget(button)

        right_layout.addWidget(top_bar)
        right_layout.addWidget(self.content_stack)

        main_layout.addWidget(right_container)

    def edit_engagement(self, focus_date=False):
        dialog = EngagementDialog(self.engagement, self, focus_date=focus_date)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.set_engagement(dialog.details())

    def set_engagement(self, details, prefill=True):
        previous_target = self.engagement.target_company
        self.engagement = details
        self.comps_page.engagement = self.engagement
        date = self.engagement.valuation_date
        summary = " · ".join(filter(None, (
            self.engagement.target_company,
            date.strftime("%d %b %Y") if date else "",
        )))
        self.btn_engagement.setText(self.btn_engagement.fontMetrics().elidedText(
            summary or "Engagement Details", Qt.TextElideMode.ElideRight, 300,
        ))
        self.btn_engagement.setToolTip(summary or "Edit engagement details")
        search = self.search_page.search_input
        if prefill and search.isEnabled() and (not search.text().strip() or (
            not self.search_page.analysis_data and search.text() == previous_target
        )):
            search.setText(self.engagement.target_company)

    def suggest_rbic_match(self):
        self.rbic_page.request_match(self.search_page.analysis_data, self.engagement.target_company)

    def workspace_busy(self):
        return any(not button.isEnabled() for button in (
            self.search_page.search_btn, self.market_page.search_btn, self.comps_page.btn_run,
        )) or self.rbic_page.match_worker is not None

    def choose_workspace_save(self):
        if self.workspace_busy():
            QMessageBox.information(self, "Workspace", "Wait for the current search or analysis to finish.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Workspace", "engagement.csw", "ClearStructure Workspace (*.csw)")
        if path:
            if not path.lower().endswith(".csw"):
                path += ".csw"
            try:
                save_workspace(path, self)
            except Exception as error:
                QMessageBox.critical(self, "Workspace", f"Could not save the workspace.\n{error}")

    def choose_workspace(self):
        if self.workspace_busy():
            QMessageBox.information(self, "Workspace", "Wait for the current search or analysis to finish.")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open Workspace", "", "ClearStructure Workspace (*.csw)")
        if not path:
            return
        answer = QMessageBox.question(
            self, "Open Workspace", "Replace the current workspace with the selected file?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            open_workspace(path, self)
        except Exception as error:
            QMessageBox.critical(self, "Workspace", f"Could not open the workspace.\n{error}")

    def restore_recovery(self):
        if not self.recovery_path.is_file():
            return
        prompt = QMessageBox(self)
        prompt.setWindowTitle("Start Valuation Assistant")
        prompt.setText("Resume your last workspace?")
        prompt.setInformativeText("You can also start fresh and open a saved workspace later.")
        resume = prompt.addButton("Resume Last Workspace", QMessageBox.ButtonRole.AcceptRole)
        fresh = prompt.addButton("Start Fresh", QMessageBox.ButtonRole.RejectRole)
        prompt.setDefaultButton(resume)
        prompt.setEscapeButton(fresh)
        prompt.exec()
        if prompt.clickedButton() is not resume:
            return
        try:
            open_workspace(self.recovery_path, self)
        except Exception as error:
            QMessageBox.warning(self, "Workspace", f"Could not restore the recovery workspace.\n{error}")

    def save_recovery(self):
        if not self.workspace_busy():
            try:
                self.recovery_path.parent.mkdir(parents=True, exist_ok=True)
                save_workspace(self.recovery_path, self)
            except Exception as error:
                print(f"Could not save workspace recovery: {error}")

    def closeEvent(self, event):
        if self.workspace_busy():
            QMessageBox.information(self, "Workspace", "Wait for the current search or analysis to finish before closing.")
            event.ignore()
            return
        self.save_recovery()
        super().closeEvent(event)

    def switch_page(self, index):
        self.content_stack.setCurrentIndex(index)
        
        # Update sidebar button active states
        self.btn_home.setProperty("active", "true" if index == 0 else "false")
        self.btn_search.setProperty("active", "true" if index == 1 else "false")
        self.btn_market.setProperty("active", "true" if index == 2 else "false")
        self.btn_comps.setProperty("active", "true" if index == 3 else "false")
        self.btn_rbic.setProperty("active", "true" if index == 4 else "false")
        
        # Polish/unpolish to trigger styling updates
        for btn in [self.btn_home, self.btn_search, self.btn_market, self.btn_comps, self.btn_rbic]:
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def toggle_sidebar(self):
        self.sidebar.setVisible(not self.sidebar.isVisible())
