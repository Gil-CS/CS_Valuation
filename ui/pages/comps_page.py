import io
import os
from html import escape
import pandas as pd
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QFileDialog, QMessageBox,
    QTabWidget, QComboBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QGridLayout, QHeaderView, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QThread, QSignalBlocker, QRectF, QSize, QTimer
from PySide6.QtGui import QColor, QPainter, QPixmap, QImage
from ui.engagement import EngagementDetails
from CSCORE.Comps.dataset import CompsDataset
from CSCORE.Comps.statement_sections import split_income_statement
from ui.pages.ratio_dashboard import RatioDashboard


class PeerValueBar(QWidget):
    def __init__(self, value, low, high):
        super().__init__()
        self.value = value
        self.low = low
        self.high = high
        self.setMinimumHeight(32)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        track = QRectF(1, 5, max(0, self.width() - 2), self.height() - 10)
        painter.setBrush(QColor("#eaf0f8"))
        painter.drawRoundedRect(track, 4, 4)
        span = self.high - self.low
        if not span:
            return
        origin = track.left() - self.low / span * track.width()
        endpoint = origin + self.value / span * track.width()
        painter.setBrush(QColor("#2462b1" if self.value >= 0 else "#9b531e"))
        painter.drawRoundedRect(
            QRectF(min(origin, endpoint), track.top(), abs(endpoint - origin), track.height()), 4, 4
        )
        if self.low < 0:
            painter.fillRect(QRectF(origin, track.top(), 1, track.height()), QColor("#425875"))


class ResizableImageLabel(QLabel):
    resized = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.chart_pixmap = QPixmap()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def sizeHint(self):
        return QSize(480, 250)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.resized.emit()

    def showEvent(self, event):
        super().showEvent(event)
        self.resized.emit()

    def set_chart(self, pixmap):
        self.chart_pixmap = pixmap
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.chart_pixmap.isNull():
            bounds = self.contentsRect()
            size = self.chart_pixmap.size().scaled(bounds.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = QRectF(0, 0, size.width(), size.height())
            target.moveCenter(QRectF(bounds).center())
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(target, self.chart_pixmap, QRectF(self.chart_pixmap.rect()))


from CSCORE.Comps.comps import CompsAnalysis, Company, CompsStatistic

TRANSLATIONS = {
    "English": {
        "title": "Comps Analysis & Statistics",
        "subtitle": "Estimate historical beta and volatility from comparable companies.",
        "src_excel": "Upload Excel File",
        "select_file": "Select Comps Excel File",
        "file_selected": "Selected: {}",
        "run_btn": "Run Comps Analysis",
        "run_msg": "Running mathematical comps models... Please wait.",
        "error_run": "Failed to run comps analysis.\nDetail: {}",
        "download_xlsx": "Download Excel Report",
        "param_box": "Comps Parameter Selection",
        "stat_lbl": "Select Statistic",
        "outliers_lbl": "Outliers Removal",
        "period_lbl": "Historical Period",
        "freq_lbl": "Frequency",
        "drop_conv_lbl": "Drop Outliers Until Convergence",
        "unlevered_lbl": "Calculate Unlevered Statistic",
        "comps_list_title": "Comparable Companies Selection Grid",
        "summary_tbl_title": "Summary Statistics",
        "analysis_tbl_title": "Analysis Configuration Output",
        "chart_title": "Estimated Multiples & Comparable Spread Bar Chart",
        "company_details": "Company Metrics Profile",
        "description": "Description",
        "website": "Website",
        "industry": "Industry",
        "tax_rate": "Tax Rate",
        "exchange": "Exchange",
        "country": "Country",
        "currency": "Currency",
        "leverage": "Leverage",
        "balance_sheet": "Balance Sheet",
        "income_statement": "Income Statement",
        "margins": "Margins",
        "cost_ratios": "Costs to Revenue Ratios",
        "working_capital": "Working Capital",
        "multiples": "Multiples",
        "hist_chart_title": "Returns and historical estimates",
        "financial_statements": "Financial statements",
        "no_statement": "No statement data available.",
        "chart_unavailable": "Historical chart unavailable.",
        "success_save": "Workbook successfully saved to {}",
        "ticker_col": "Ticker",
        "src_json": "Upload Saved Data",
        "factset": "Get FactSet Data",
        "factset_pending": "FactSet integration is planned.",
        "select_input": "Upload an Excel workbook or saved comps analysis first.",
        "empty_saved_data": "The saved data file is empty.",
        "select_json": "Select Comps JSON File",
        "save_json": "Save Analysis to JSON",
        "success_save_json": "Analysis successfully saved to JSON at {}",
    },
    "Hebrew": {
        "title": "ניתוח והערכת חברות השוואה",
        "subtitle": "אמוד בטא ותנודתיות היסטורית מחברות השוואה.",
        "src_excel": "טען קובץ אקסל",
        "select_file": "בחר קובץ אקסל להשוואה",
        "file_selected": "נבחר: {}",
        "run_btn": "הרץ ניתוח השוואתי",
        "run_msg": "מריץ מודלים מתמטיים להשוואה... אנא המתן.",
        "error_run": "ההרצה נכשלה.\nפירוט: {}",
        "download_xlsx": "הורד דוח אקסל מעוצב",
        "param_box": "בחירת פרמטרים לניתוח",
        "stat_lbl": "בחר סטטיסטיקה",
        "outliers_lbl": "סינון חריגים",
        "period_lbl": "תקופת היסטוריה",
        "freq_lbl": "תדירות",
        "drop_conv_lbl": "הסר חריגים עד להתכנסות",
        "unlevered_lbl": "חשב סטטיסטיקה לא ממונפת",
        "comps_list_title": "רשת בחירת חברות להשוואה",
        "summary_tbl_title": "נתונים סטטיסטיים מסכמים",
        "analysis_tbl_title": "תצורת פלט הניתוח",
        "chart_title": "תרשים מכפילים ומרווחי השוואה",
        "company_details": "פרופיל מדדי החברה",
        "description": "תיאור",
        "website": "אתר אינטרנט",
        "industry": "ענף",
        "tax_rate": "שיעור מס",
        "exchange": "בורסה",
        "country": "מדינה",
        "currency": "מטבע",
        "leverage": "מינוף",
        "balance_sheet": "מאזן",
        "income_statement": "דוח רווח והפסד",
        "margins": "שיעורי רווחיות",
        "cost_ratios": "יחסי עלויות להכנסות",
        "working_capital": "הון חוזר",
        "multiples": "מכפילים",
        "hist_chart_title": "תשואות ואומדנים היסטוריים",
        "financial_statements": "דוחות כספיים",
        "no_statement": "אין נתונים זמינים לדוח זה.",
        "chart_unavailable": "התרשים ההיסטורי אינו זמין.",
        "success_save": "קובץ הדוח נשמר בהצלחה בנתיב {}",
        "ticker_col": "טיקר",
        "src_json": "העלה נתונים שמורים",
        "factset": "קבל נתוני FactSet",
        "factset_pending": "חיבור ל-FactSet מתוכנן.",
        "select_input": "יש להעלות קובץ אקסל או ניתוח חברות השוואה שמור.",
        "empty_saved_data": "קובץ הנתונים השמורים ריק.",
        "select_json": "בחר קובץ JSON להשוואה",
        "save_json": "שמור ניתוח כקובץ JSON",
        "success_save_json": "קובץ הניתוח נשמר בהצלחה כקובץ JSON ב-{}",
    }
}

class CompsAnalysisWorker(QThread):
    finished = Signal(CompsAnalysis)
    error = Signal(str)

    def __init__(self, main_company, valuation_date, dataset=None, json_content=None):
        super().__init__()
        self.main_company = main_company
        self.valuation_date = valuation_date
        self.dataset = dataset
        self.json_content = json_content

    def run(self):
        try:
            if self.json_content:
                # Load from saved JSON
                comps_analysis_object = CompsAnalysis.from_json(self.json_content)
            elif self.dataset is not None:
                comps_analysis_object = self.dataset.analyze(self.main_company, self.valuation_date)
            else:
                raise ValueError("No comps data selected.")
            self.finished.emit(comps_analysis_object)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.error.emit(str(e))

class CompsAnalysisPage(QWidget):
    valuation_date_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.language = "English"
        self.engagement = EngagementDetails()
        self.comps_analysis_object = None
        self.dataset = None
        self.chart_previews = {}
        self.excel_filename = None
        self.excel_json_content = None
        self.excel_json_filename = None
        self.updating_params = False
        self.init_ui()

    def init_ui(self):
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(24, 28, 24, 24)
        page_layout.setSpacing(16)

        header = QHBoxLayout()
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PageTitle")
        header.addWidget(self.title_lbl, 1)
        self.lang_btn = QPushButton()
        self.lang_btn.setObjectName("LangBtn")
        self.lang_btn.clicked.connect(self.toggle_language)
        header.addWidget(self.lang_btn)
        page_layout.addLayout(header)

        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setObjectName("PageSubtitle")
        self.subtitle_lbl.setWordWrap(True)
        page_layout.addWidget(self.subtitle_lbl)

        input_card = QFrame()
        input_card.setObjectName("CompsInputs")
        input_card.setStyleSheet("""
            #CompsInputs { background: white; border: 1px solid #dbe4ef; border-radius: 12px; }
            #CompsInputs QLabel { color: #334155; font-size: 14px; }
            #CompsInputs QPushButton:disabled { background: #f1f5f9; color: #64748b; border: 1px solid #e2e8f0; }
        """)
        card_layout = QVBoxLayout(input_card)
        card_layout.setContentsMargins(16, 12, 16, 12)
        card_layout.setSpacing(8)
        self.input_grid = QGridLayout()
        self.input_grid.setSpacing(8)
        card_layout.addLayout(self.input_grid)

        self.btn_select_file = QPushButton()
        self.btn_select_file.clicked.connect(self.upload_excel_file)
        self.btn_select_json = QPushButton()
        self.btn_select_json.clicked.connect(self.upload_json_file)
        self.btn_factset = QPushButton()
        self.btn_factset.setEnabled(False)
        self.btn_run = QPushButton()
        self.btn_run.setObjectName("SearchButton")
        self.btn_run.clicked.connect(self.start_analysis)

        for button in (self.btn_select_file, self.btn_select_json, self.btn_factset):
            button.setObjectName("ActionBtn")
        for control in (self.btn_select_file, self.btn_select_json, self.btn_factset, self.btn_run):
            control.setMinimumHeight(42)

        self.input_controls = [self.btn_select_file, self.btn_select_json, self.btn_factset, self.btn_run]
        self.inputs_wrapped = None
        self.input_filename = QLabel()
        self.input_filename.setWordWrap(True)
        self.input_filename.hide()
        card_layout.addWidget(self.input_filename)
        page_layout.addWidget(input_card)

        self.status_lbl = QLabel()
        self.status_lbl.setWordWrap(True)
        self.status_lbl.hide()
        page_layout.addWidget(self.status_lbl)

        exports = QHBoxLayout()
        self.btn_download = QPushButton()
        self.btn_download.clicked.connect(self.save_excel_file)
        self.btn_save_json = QPushButton()
        self.btn_save_json.clicked.connect(self.save_json_file)
        for button in (self.btn_download, self.btn_save_json):
            button.setObjectName("ActionBtn")
            button.setEnabled(False)
            exports.addWidget(button)
        exports.addStretch()
        page_layout.addLayout(exports)

        self.results_scroll = QScrollArea()
        self.results_scroll.setWidgetResizable(True)
        self.results_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.results_tabs = QTabWidget()
        self.results_tabs.setObjectName("StackedWidget")
        self.results_tabs.setStyleSheet("""
            QTabWidget::pane { border: 1px solid #dbe4ef; background: #f8fafc; }
            QTabBar::tab { padding: 9px 14px; color: #334155; background: #eaf0f8; }
            QTabBar::tab:selected { color: #163969; background: #ffffff; border-bottom: 2px solid #2462b1; }
        """)
        self.results_tabs.currentChanged.connect(self.load_company_tab)
        self.results_scroll.setWidget(self.results_tabs)
        self.results_scroll.hide()
        page_layout.addWidget(self.results_scroll, 1)
        page_layout.addStretch()
        self.update_translations()

    def arrange_inputs(self):
        required_width = sum(control.minimumSizeHint().width() for control in self.input_controls)
        wrapped = self.width() < required_width + 128
        if wrapped == self.inputs_wrapped:
            return
        for index, control in enumerate(self.input_controls):
            self.input_grid.removeWidget(control)
            row, column = divmod(index, 2 if wrapped else 4)
            self.input_grid.addWidget(control, row, column, Qt.AlignmentFlag.AlignBottom)
        self.input_grid.setColumnStretch(4, 1)
        self.inputs_wrapped = wrapped

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange_inputs()

    def toggle_language(self):
        self.language = "Hebrew" if self.language == "English" else "English"
        self.update_translations()

    def update_translations(self):
        t = TRANSLATIONS[self.language]
        
        # RTL / LTR layouts mirroring logic
        is_rtl = (self.language == "Hebrew")
        layout_dir = Qt.LayoutDirection.RightToLeft if is_rtl else Qt.LayoutDirection.LeftToRight
        self.setLayoutDirection(layout_dir)

        self.title_lbl.setText(t["title"])
        self.subtitle_lbl.setText(t["subtitle"])
        self.btn_select_file.setText(t["src_excel"])
        self.btn_select_json.setText(t["src_json"])
        self.btn_factset.setText(t["factset"])
        self.btn_factset.setToolTip(t["factset_pending"])
        self.btn_run.setText(t["run_btn"])
        self.btn_download.setText(t["download_xlsx"])
        self.btn_save_json.setText(t["save_json"])
        self.lang_btn.setText("English" if is_rtl else "עברית")
        self.arrange_inputs()
        self.update_selected_file()

        if self.comps_analysis_object:
            self.render_all_tabs()

    def update_selected_file(self):
        filename = self.excel_filename or self.excel_json_filename
        self.input_filename.setVisible(bool(filename))
        if filename:
            self.input_filename.setText(TRANSLATIONS[self.language]["file_selected"].format(filename))

    def upload_excel_file(self):
        t = TRANSLATIONS[self.language]
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t["select_file"],
            "",
            "Excel Files (*.xlsx *.xlsm);;All Files (*)"
        )
        if file_path:
            try:
                self.dataset = CompsDataset.from_excel(file_path)
                self.excel_filename = os.path.basename(file_path)
                self.excel_json_content = self.excel_json_filename = None
                self.update_selected_file()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to read file: {str(e)}")

    def upload_json_file(self):
        t = TRANSLATIONS[self.language]
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t["select_json"],
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                if not content.strip():
                    raise ValueError(t["empty_saved_data"])
                self.excel_json_content = content
                self.excel_json_filename = os.path.basename(file_path)
                self.dataset = self.excel_filename = None
                self.update_selected_file()
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to read file: {str(e)}")

    def save_json_file(self):
        if not self.comps_analysis_object:
            return
        t = TRANSLATIONS[self.language]
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            t["save_json"],
            f"{self.comps_analysis_object.Main_company}_comps_analysis.json",
            "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                json_str = self.comps_analysis_object.to_json()
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(json_str)
                QMessageBox.information(self, "Success", t["success_save_json"].format(file_path))
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save file: {str(e)}")

    def start_analysis(self):
        if self.dataset is None and not self.excel_json_content:
            QMessageBox.warning(self, "Warning", TRANSLATIONS[self.language]["select_input"])
            return

        date = self.engagement.valuation_date
        if self.dataset is not None and date is None:
            self.valuation_date_requested.emit()
            return
        val_date = pd.Timestamp(date) if date is not None else None

        # UI Updates for loading state
        self.btn_run.setDisabled(True)
        self.btn_select_file.setDisabled(True)
        self.btn_select_json.setDisabled(True)
        self.btn_download.setDisabled(True)
        self.btn_save_json.setDisabled(True)
        self.status_lbl.setText(TRANSLATIONS[self.language]["run_msg"])
        self.status_lbl.setStyleSheet("font-weight: 600; color: #2563eb;")
        self.status_lbl.setVisible(True)
        self.results_scroll.setVisible(False)
        # Threaded background calculations
        self.worker = CompsAnalysisWorker(
            main_company=self.engagement.target_company,
            valuation_date=val_date,
            dataset=self.dataset,
            json_content=self.excel_json_content
        )
        self.worker.finished.connect(self.on_analysis_success)
        self.worker.error.connect(self.on_analysis_error)
        self.worker.start()

    def on_analysis_success(self, comps_obj, statistic="vol", previews=None, tab=0, ratio_state=None):
        self.chart_previews = {} if previews is None else previews
        self.comps_analysis_object = comps_obj
        self.selected_stat = statistic
        self.param_outliers = dict(comps_obj.Outliers)
        self.param_period = dict(comps_obj.Period)
        self.param_freq = dict(comps_obj.Frequency)
        self.param_conv = dict(comps_obj.Drop_outliers_until_convergence)
        self.param_unlevered = dict(comps_obj.Unlevered)
        self.btn_run.setDisabled(False)
        self.btn_select_file.setEnabled(True)
        self.btn_select_json.setEnabled(True)
        self.btn_download.setEnabled(True)
        self.btn_save_json.setEnabled(True)
        self.status_lbl.setVisible(False)
        self.render_all_tabs(tab, ratio_state=ratio_state or {})
        self.results_scroll.setVisible(True)

    def on_analysis_error(self, err_msg):
        self.btn_run.setDisabled(False)
        self.btn_select_file.setEnabled(True)
        self.btn_select_json.setEnabled(True)
        self.btn_download.setDisabled(True)
        self.btn_save_json.setDisabled(True)
        t = TRANSLATIONS[self.language]
        self.status_lbl.setText(t["error_run"].format(err_msg))
        self.status_lbl.setStyleSheet("font-weight: 600; color: #dc2626;")
        self.status_lbl.setVisible(True)
        self.results_scroll.setVisible(False)

    def render_all_tabs(self, tab=None, ratio_state=None):
        if not self.comps_analysis_object:
            return

        current_index = max(0, self.results_tabs.currentIndex() if tab is None else tab)
        if ratio_state is None and getattr(self, "ratio_dashboard", None) is not None:
            ratio_state = self.ratio_dashboard.snapshot()
        with QSignalBlocker(self.results_tabs):
            while self.results_tabs.count():
                old_tab = self.results_tabs.widget(0)
                self.results_tabs.removeTab(0)
                old_tab.deleteLater()

            comps_tab = QWidget()
            self.render_comps_tab(comps_tab)
            self.results_tabs.addTab(comps_tab, "Dashboard" if self.language == "English" else "לוח תוצאות")
            self.ratio_dashboard = RatioDashboard(self.comps_analysis_object, ratio_state)
            self.results_tabs.addTab(self.ratio_dashboard, "Ratios & Multiples")
            for company in self.comps_analysis_object.Comps_list:
                self.results_tabs.addTab(QWidget(), str(company.Symbol))
            self.results_tabs.setCurrentIndex(min(current_index, self.results_tabs.count() - 1))
        self.load_company_tab(self.results_tabs.currentIndex())

    def load_company_tab(self, index):
        if index > 1:
            tab = self.results_tabs.widget(index)
            chart_settings = (self.selected_stat, self.param_outliers[self.selected_stat])
            if tab.layout() is not None and tab.chart_settings != chart_settings:
                label = self.results_tabs.tabText(index)
                with QSignalBlocker(self.results_tabs):
                    self.results_tabs.removeTab(index)
                    tab.deleteLater()
                    tab = QWidget()
                    self.results_tabs.insertTab(index, tab, label)
                    self.results_tabs.setCurrentIndex(index)
            if tab.layout() is None:
                self.render_company_details_tab(tab, self.comps_analysis_object.Comps_list[index - 2])
                tab.chart_settings = chart_settings

    # Helper function to populate read-only QTableWidget with Pandas DataFrame
    def populate_table_widget(self, table_widget, df, hide_index=False):
        if df is None or df.empty:
            table_widget.setRowCount(0)
            table_widget.setColumnCount(0)
            return

        table_widget.clear()
        rows = df.shape[0]
        cols = df.shape[1]
        
        table_widget.setRowCount(rows)
        table_widget.setColumnCount(cols)
        table_widget.setHorizontalHeaderLabels([str(c) for c in df.columns])
        
        if not hide_index:
            table_widget.setVerticalHeaderLabels([str(r) for r in df.index])
            table_widget.verticalHeader().setVisible(True)
        else:
            table_widget.verticalHeader().setVisible(False)

        for r in range(rows):
            for c in range(cols):
                val = df.iloc[r, c]
                if pd.isna(val):
                    text = ""
                elif isinstance(val, (int, float)):
                    if abs(val) < 0.0001:
                        text = f"{val:.6f}"
                    elif abs(val) < 1.0:
                        text = f"{val:.4f}"
                    elif abs(val) < 1000.0:
                        text = f"{val:.2f}"
                    else:
                        text = f"{val:,.2f}"
                else:
                    text = str(val)
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # readonly
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                table_widget.setItem(r, c, item)

        table_widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

    def render_comps_tab(self, tab):
        t = TRANSLATIONS[self.language]
        hebrew = self.language == "Hebrew"
        self.dashboard_labels = (
            ("ממוצע", "חציון", "חברות עם נתון", "השוואת חברות", "הגדרות חישוב",
             "תנודתיות", "בטא", "ללא מינוף", "אין נתונים זמינים לפי ההגדרות שנבחרו.")
            if hebrew else
            ("Mean", "Median", "Peers with estimates", "Peer comparison", "Calculation settings",
             "Volatility", "Beta", "Unlevered", "No estimates are available for these settings.")
        )
        mean, median, coverage, chart_title, settings_title, vol, beta, _, _ = self.dashboard_labels
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(14)

        headline = QHBoxLayout()
        self.dashboard_title = QLabel()
        self.dashboard_title.setWordWrap(True)
        self.dashboard_title.setStyleSheet("font-size: 23px; font-weight: 700; color: #142642;")
        headline.addWidget(self.dashboard_title, 1)
        statistic = QComboBox()
        statistic.addItem(vol, "vol")
        statistic.addItem(beta, "beta")
        statistic.setCurrentIndex(statistic.findData(self.selected_stat))
        statistic.currentIndexChanged.connect(lambda: self.on_stat_changed(statistic.currentData()))
        headline.addWidget(statistic)
        settings = QPushButton(settings_title)
        settings.setObjectName("ActionBtn")
        settings.setCheckable(True)
        headline.addWidget(settings)
        layout.addLayout(headline)

        self.dashboard_context = QLabel()
        self.dashboard_context.setObjectName("PageSubtitle")
        self.dashboard_context.setWordWrap(True)
        layout.addWidget(self.dashboard_context)

        param_frame = QFrame()
        param_frame.setObjectName("CompsSettings")
        param_frame.setStyleSheet(
            "#CompsSettings { background: white; border: 1px solid #dbe4ef; border-radius: 10px; }"
        )
        grid = QGridLayout(param_frame)
        grid.setContentsMargins(14, 12, 14, 12)
        self.setting_controls = {}
        for column, (key, label, options) in enumerate((
            ("outliers", "outliers_lbl", ["3 Std Dev Outliers", "2.5 Std Dev Outliers", "2 Std Dev Outliers", "1.5 Std Dev Outliers", "No Outliers"]),
            ("period", "period_lbl", [f"{years} Years" for years in range(1, 6)]),
            ("frequency", "freq_lbl", ["Daily", "Weekly", "Monthly"]),
        )):
            control = QComboBox()
            control.addItems(options)
            control.currentTextChanged.connect(lambda value, key=key: self.on_param_changed(key, value))
            grid.addWidget(QLabel(t[label]), 0, column)
            grid.addWidget(control, 1, column)
            self.setting_controls[key] = control
        for column, (key, label) in enumerate((("conv", "drop_conv_lbl"), ("unlevered", "unlevered_lbl"))):
            control = QCheckBox(t[label])
            control.toggled.connect(lambda value, key=key: self.on_param_changed(key, value))
            grid.addWidget(control, 2 + column, 0, 1, 3)
            self.setting_controls[key] = control
        param_frame.hide()
        settings.toggled.connect(param_frame.setVisible)
        layout.addWidget(param_frame)

        metrics = QHBoxLayout()
        self.metric_values = []
        for title in (mean, median, coverage):
            card = QFrame()
            card.setObjectName("CompsMetric")
            card.setStyleSheet("#CompsMetric { background: #eef4ff; border: 1px solid #dbe7fa; border-radius: 10px; }")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(16, 10, 16, 10)
            card_layout.addWidget(QLabel(title))
            value = QLabel()
            value.setStyleSheet("font-size: 29px; font-weight: 700; color: #163969;")
            card_layout.addWidget(value)
            self.metric_values.append(value)
            metrics.addWidget(card, 1)
        layout.addLayout(metrics)

        chart_heading = QLabel(chart_title)
        chart_heading.setObjectName("SectionHeader")
        layout.addWidget(chart_heading)
        self.chart_panel = QFrame()
        self.chart_panel.setObjectName("CompsChartPanel")
        self.chart_panel.setStyleSheet("#CompsChartPanel { background: white; border: 1px solid #dbe4ef; border-radius: 10px; }")
        self.chart_layout = QGridLayout(self.chart_panel)
        self.chart_layout.setContentsMargins(16, 12, 16, 12)
        self.chart_layout.setHorizontalSpacing(16)
        self.chart_layout.setVerticalSpacing(8)
        self.chart_layout.setColumnStretch(1, 1)
        layout.addWidget(self.chart_panel)

        peers_heading = QLabel(t["comps_list_title"])
        peers_heading.setObjectName("SectionHeader")
        layout.addWidget(peers_heading)
        self.comps_table = QTableWidget()
        self.comps_table.setAlternatingRowColors(True)
        self.comps_table.setStyleSheet(
            "QTableWidget { background: white; alternate-background-color: #f1f5f9; color: #142642; font-size: 14px; }"
            "QHeaderView::section { padding: 6px; background: #e8eff8; color: #142642; }"
        )
        layout.addWidget(self.comps_table)
        layout.addStretch()
        self.sync_dashboard_settings()
        self.refresh_dashboard(self.active_statistic())

    def active_statistic(self):
        analysis = self.comps_analysis_object
        return analysis.Comps_volatility if self.selected_stat == "vol" else analysis.Comps_beta

    def sync_dashboard_settings(self):
        values = {
            "outliers": self.param_outliers, "period": self.param_period, "frequency": self.param_freq,
            "conv": self.param_conv, "unlevered": self.param_unlevered,
        }
        for key, control in self.setting_controls.items():
            with QSignalBlocker(control):
                value = values[key][self.selected_stat]
                if isinstance(control, QComboBox):
                    control.setCurrentText(value)
                else:
                    control.setChecked(value)

    def refresh_dashboard(self, stat_obj):
        _, _, _, _, _, vol, beta, unlevered, empty = self.dashboard_labels
        name = "Volatility" if self.selected_stat == "vol" else "Beta"
        column = f"Unlevered {name}" if stat_obj.Unlevered else name
        display_name = vol if self.selected_stat == "vol" else beta
        if stat_obj.Unlevered:
            display_name = f"{display_name} {unlevered}" if self.language == "Hebrew" else f"{unlevered} {display_name}"
        self.dashboard_title.setText(display_name)
        self.dashboard_context.setText("  ·  ".join(filter(None, (
            stat_obj.Main_company, f"{stat_obj.Analysis_date:%d/%m/%Y}", stat_obj.Period, stat_obj.Frequency,
        ))))

        values = pd.to_numeric(stat_obj.Stat_df[column], errors="coerce").replace([float("inf"), -float("inf")], float("nan")).dropna()
        values = values.sort_values(ascending=False, kind="stable")
        value_format = "{:.1%}" if self.selected_stat == "vol" else "{:.2f}"
        included = int(stat_obj.Meta_df["Comperable"].sum())
        metrics = (
            value_format.format(values.mean()) if len(values) else "?",
            value_format.format(values.median()) if len(values) else "?",
            f"{len(values)} / {included}",
        )
        for label, value in zip(self.metric_values, metrics):
            label.setText(value)

        while self.chart_layout.count():
            self.chart_layout.takeAt(0).widget().deleteLater()
        if values.empty:
            self.chart_layout.addWidget(QLabel(empty), 0, 0, 1, 3)
        else:
            low, high = min(0, values.min()), max(0, values.max())
            for row, (ticker, value) in enumerate(values.items()):
                name_label = QLabel(str(stat_obj.Meta_df.at[ticker, "Name"]))
                name_label.setWordWrap(True)
                name_label.setMaximumWidth(320)
                name_label.setToolTip(f"{name_label.text()} ({ticker})")
                name_label.setStyleSheet("font-size: 15px; color: #243952;")
                self.chart_layout.addWidget(name_label, row, 0)
                self.chart_layout.addWidget(PeerValueBar(value, low, high), row, 1)
                label = QLabel(value_format.format(value))
                label.setStyleSheet("font-size: 15px; font-weight: 700; color: #142642;")
                self.chart_layout.addWidget(label, row, 2)

        metadata = stat_obj.Meta_df.drop(columns="Comperable").copy()
        detail = pd.concat([metadata, stat_obj.Stat_df], axis=1)
        priority = ["Name", column]
        detail = detail.reindex(columns=priority + [key for key in detail.columns if key not in priority])
        detail.insert(0, "Include" if self.language == "English" else "כלול", "")
        for key in stat_obj.Stat_df.columns:
            detail[key] = pd.to_numeric(detail[key], errors="coerce").map(
                lambda value: value_format.format(value) if pd.notna(value) else "?"
            )
        scroll_position = self.comps_table.horizontalScrollBar().value()
        self.populate_table_widget(self.comps_table, detail)
        for row, ticker in enumerate(detail.index):
            checkbox = QCheckBox()
            checkbox.setAccessibleName(str(ticker))
            checkbox.setChecked(bool(stat_obj.Meta_df.at[ticker, "Comperable"]))
            checkbox.toggled.connect(lambda checked, ticker=ticker: self.on_comp_toggled(ticker, checked))
            cell = QWidget()
            cell_layout = QHBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.addWidget(checkbox, alignment=Qt.AlignmentFlag.AlignCenter)
            self.comps_table.setCellWidget(row, 0, cell)
        header = self.comps_table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.comps_table.verticalHeader().setDefaultSectionSize(34)
        self.comps_table.setFixedHeight(42 + 34 * min(len(detail), 10))
        self.comps_table.horizontalScrollBar().setValue(scroll_position)

    def on_stat_changed(self, statistic):
        self.selected_stat = statistic
        self.sync_dashboard_settings()
        self.refresh_dashboard(self.active_statistic())

    def on_param_changed(self, param_key, value):
        if self.updating_params:
            return

        if param_key == "outliers":
            self.param_outliers[self.selected_stat] = value
        elif param_key == "period":
            self.param_period[self.selected_stat] = value
        elif param_key == "frequency":
            self.param_freq[self.selected_stat] = value
        elif param_key == "conv":
            self.param_conv[self.selected_stat] = bool(value)
        elif param_key == "unlevered":
            self.param_unlevered[self.selected_stat] = bool(value)

        self.recalculate_statistic()

    def on_comp_toggled(self, symbol, state):
        stat_obj = (self.comps_analysis_object.Comps_volatility 
                    if self.selected_stat == "vol" 
                    else self.comps_analysis_object.Comps_beta)
        
        stat_obj.update_comperable_comp(symbol=symbol, comperable=bool(state))
        
        # Trigger recalculation of statistic values
        self.recalculate_statistic()

    def recalculate_statistic(self):
        if not self.comps_analysis_object:
            return

        self.updating_params = True
        try:
            comps_obj = self.comps_analysis_object
            stat = self.selected_stat

            # Update the underlying CompsAnalysis settings
            comps_obj.Outliers[stat] = self.param_outliers[stat]
            comps_obj.Period[stat] = self.param_period[stat]
            comps_obj.Frequency[stat] = self.param_freq[stat]
            comps_obj.Unlevered[stat] = self.param_unlevered[stat]
            comps_obj.Drop_outliers_until_convergence[stat] = self.param_conv[stat]

            # Sync statistic object parameters
            stat_obj = comps_obj.Comps_volatility if stat == "vol" else comps_obj.Comps_beta
            stat_obj.Outliers = self.param_outliers[stat]
            stat_obj.Period = self.param_period[stat]
            stat_obj.Frequency = self.param_freq[stat]
            stat_obj.Unlevered = self.param_unlevered[stat]
            stat_obj.Drop_outliers_until_convergence = self.param_conv[stat]
            stat_obj.Main_company = comps_obj.Main_company

            # Trigger recalculation methods inside the CSCORE library
            stat_obj.Stat_df = stat_obj.get_comps_stat_df()
            stat_obj.Analysis_df = stat_obj.get_analysis_df()
            stat_obj.Summary_df = stat_obj.get_summary_table()

            # Refresh display widgets
            self.refresh_dashboard(stat_obj)
        finally:
            self.updating_params = False

    def render_company_details_tab(self, tab, company: Company):
        t = TRANSLATIONS[self.language]
        layout = QHBoxLayout(tab)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(16)
        left = QVBoxLayout()
        left.setSpacing(12)
        right = QVBoxLayout()
        right.setSpacing(12)
        layout.addLayout(left, 58)
        layout.addLayout(right, 42)

        profile = QFrame()
        profile.setObjectName("CompanyProfile")
        profile.setStyleSheet("""
            #CompanyProfile { background: #ffffff; border: 1px solid #dbe4ef; border-radius: 12px; }
            #CompanyProfile QLabel { color: #334155; font-size: 15px; }
        """)
        profile_layout = QVBoxLayout(profile)
        profile_layout.setContentsMargins(18, 14, 18, 14)
        profile_layout.setSpacing(8)

        title = QLabel(company.Name or str(company.Symbol))
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 26px; font-weight: 700; color: #142642;")
        profile_layout.addWidget(title)

        identity = QLabel("  |  ".join(str(value) for value in (
            company.Symbol, company.Industry, company.Exchange, company.Country, company.Currency
        ) if pd.notna(value) and value))
        identity.setTextFormat(Qt.TextFormat.PlainText)
        identity.setWordWrap(True)
        profile_layout.addWidget(identity)

        tax = f"{company.Tax_rate:.2%}" if pd.notna(company.Tax_rate) else "—"
        leverage = f"{company.Leverage:.2%}" if pd.notna(company.Leverage) else "—"
        facts = QLabel(f"{t['leverage']}  {leverage}   |   {t['tax_rate']}  {tax}")
        profile_layout.addWidget(facts)
        if isinstance(company.Website, str) and company.Website.lower().startswith(("https://", "http://")):
            website = QLabel(f'<a href="{escape(company.Website)}">{t["website"]}</a>')
            website.setOpenExternalLinks(True)
            profile_layout.addWidget(website)
        if isinstance(company.Description, str) and company.Description.strip():
            description = QLabel(company.Description)
            description.setTextFormat(Qt.TextFormat.PlainText)
            description.setWordWrap(True)
            description.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            profile_layout.addWidget(description)
        profile_layout.addStretch()
        profile_scroll = QScrollArea()
        profile_scroll.setFrameShape(QFrame.Shape.NoFrame)
        profile_scroll.setWidgetResizable(True)
        profile_scroll.setMinimumHeight(150)
        profile_scroll.setWidget(profile)
        left.addWidget(profile_scroll, 1)

        chart_panel = QWidget()
        chart_layout = QVBoxLayout(chart_panel)
        chart_layout.setContentsMargins(0, 0, 0, 0)
        chart_layout.setSpacing(8)
        heading = QLabel(t["hist_chart_title"])
        heading.setObjectName("SectionHeader")
        chart_layout.addWidget(heading)
        chart = ResizableImageLabel()
        chart.setObjectName("CompanyHistoricalChart")
        chart.setMinimumHeight(235)
        chart.setStyleSheet("#CompanyHistoricalChart { background: white; border: 1px solid #dbe4ef; border-radius: 12px; }")
        chart_layout.addWidget(chart, 1)
        left.addWidget(chart_panel, 1)

        statements_heading = QLabel(t["financial_statements"])
        statements_heading.setObjectName("SectionHeader")
        right.addWidget(statements_heading)
        statements = QTabWidget()
        statements.setUsesScrollButtons(True)
        sections = split_income_statement(company.Income_statement)
        sections["balance_sheet"] = company.Balance_sheet
        for key in ("balance_sheet", "income_statement", "margins", "cost_ratios", "working_capital", "multiples"):
            label, data = t[key], sections.get(key)
            if data is None or data.empty:
                empty = QLabel(t["no_statement"])
                empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
                statements.addTab(empty, label)
                continue
            table = QTableWidget()
            table.setAlternatingRowColors(True)
            table.setStyleSheet(
                "QTableWidget { background: white; alternate-background-color: #f1f5f9; color: #142642; font-size: 14px; }"
                "QHeaderView::section { padding: 6px; background: #e8eff8; color: #142642; }"
            )
            self.populate_table_widget(table, data)
            table.horizontalHeader().setMinimumSectionSize(100)
            table.verticalHeader().setDefaultSectionSize(30)
            statements.addTab(table, label)
        right.addWidget(statements, 1)

        stat_obj = company.Historical_volatility if self.selected_stat == "vol" else company.Historical_beta
        outliers = self.param_outliers[self.selected_stat]
        preview_key = (str(company.Symbol), self.selected_stat, outliers, "filter-title-v2")
        preview_store = self.chart_previews
        preview = preview_store.get(preview_key)
        if preview:
            chart.set_chart(QPixmap.fromImage(QImage.fromData(preview)))
        timer = QTimer(chart)
        timer.setSingleShot(True)
        timer.setInterval(180)
        rendered_size = None

        def render_chart():
            nonlocal rendered_size
            size = chart.contentsRect().size()
            if not chart.isVisible() or size.isEmpty() or size == rendered_size:
                return
            rendered_size = size
            if preview_key in preview_store and not chart.chart_pixmap.isNull():
                ratio = chart.chart_pixmap.width() / chart.chart_pixmap.height()
                if abs(ratio / (size.width() / size.height()) - 1) < .25:
                    return
            try:
                figure = stat_obj.plot_stat_df(
                    return_fig=True, show_fig=False, outliers_removal=outliers,
                    height=max(260, size.height()), width=max(360, size.width()),
                )
                if size.width() >= 850:
                    figure.update_layout(
                        xaxis_domain=[0, 0.47], xaxis2_domain=[0.56, 1],
                        yaxis_domain=[0, 1], yaxis2_domain=[0, 1],
                    )
                    for annotation, center in zip(figure.layout.annotations, (0.235, 0.78)):
                        annotation.update(x=center, y=1.02)
                figure.update_layout(
                    template="plotly_white", font=dict(size=14, color="#243952"),
                    margin=dict(l=65, r=22, t=45, b=75),
                    legend=dict(orientation="h", x=0, y=-0.18),
                )
                figure.update_annotations(font_size=15)
                png = figure.to_image(format="png", scale=1.5)
                pixmap = QPixmap.fromImage(QImage.fromData(png))
                if pixmap.isNull():
                    raise ValueError(t["chart_unavailable"])
                chart.setText("")
                chart.setToolTip("")
                chart.set_chart(pixmap)
                preview_store[preview_key] = png
            except Exception as error:
                chart.set_chart(QPixmap())
                chart.setText(t["chart_unavailable"])
                chart.setToolTip(str(error))

        chart.resized.connect(timer.start)
        timer.timeout.connect(render_chart)
        timer.start()

    def save_excel_file(self):
        if not self.comps_analysis_object:
            return
        t = TRANSLATIONS[self.language]

        # Get the workbook
        comps_obj = self.comps_analysis_object
        if self.selected_stat == "vol":
            workbook = comps_obj.Comps_volatility.to_excel(return_workbook=True, save_to_file=False)
        else:
            workbook = comps_obj.Comps_beta.to_excel(return_workbook=True, save_to_file=False)

        # Convert workbook to bytes
        excel_file = io.BytesIO()
        workbook.save(excel_file)
        excel_file.seek(0)
        file_bytes = excel_file.getvalue()

        # Open native Save File dialog
        default_name = f"{comps_obj.Main_company}_{comps_obj.Analysis_date.strftime('%Y-%m-%d')}_comps_analysis.xlsx"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            t["download_xlsx"],
            default_name,
            "Excel Files (*.xlsx);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'wb') as f:
                    f.write(file_bytes)
                QMessageBox.information(self, "Success", t["success_save"].format(os.path.basename(file_path)))
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save Excel file.\nDetail: {str(e)}")
