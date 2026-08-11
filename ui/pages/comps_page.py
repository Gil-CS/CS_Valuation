import io
import os
import json
import pandas as pd
import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QScrollArea, QFileDialog, QMessageBox,
    QTabWidget, QComboBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QRadioButton, QButtonGroup, QHeaderView, QDateEdit, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QThread, QDate
from PySide6.QtGui import QPixmap, QImage

class ResizableImageLabel(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.original_pixmap = None
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )
        
    def setPixmap(self, pixmap):
        self.original_pixmap = pixmap
        self.update_pixmap()
        
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_pixmap()
        
    def update_pixmap(self):
        if self.original_pixmap and not self.original_pixmap.isNull():
            w = self.width()
            h = self.height()
            w = max(50, w - 24)
            h = max(50, h - 24)
            scaled = self.original_pixmap.scaled(
                w, h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            super().setPixmap(scaled)

from CSCORE.Comps.comps import CompsAnalysis, Company, CompsStatistic

TRANSLATIONS = {
    "English": {
        "title": "Comps Analysis & Statistics",
        "subtitle": "Calculate and estimate volatility, beta, leverage, and multiples offline.",
        "val_date": "Valuation Date",
        "comp_name": "Company Name",
        "symbol": "Symbol",
        "data_src": "Data Source Selection",
        "src_excel": "Upload Excel File",
        "src_yahoo": "Fetch from Yahoo Finance",
        "select_file": "Select Comps Excel File",
        "file_selected": "Selected: {}",
        "tickers_label": "Enter Tickers (space separated)",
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
        "hist_chart_title": "Historical Volatility/Beta Chart",
        "success_save": "Workbook successfully saved to {}",
        "ticker_col": "Ticker",
        "src_json": "Load from Saved JSON",
        "select_json": "Select Comps JSON File",
        "save_json": "Save Analysis to JSON",
        "success_save_json": "Analysis successfully saved to JSON at {}"
    },
    "Hebrew": {
        "title": "ניתוח והערכת חברות השוואה",
        "subtitle": "חשב והערך תנודתיות, בטא, מינוף ומכפילים בצורה לא מקוונת.",
        "val_date": "תאריך הערכת שווי",
        "comp_name": "שם החברה",
        "symbol": "סימול",
        "data_src": "בחירת מקור נתונים",
        "src_excel": "טען קובץ אקסל",
        "src_yahoo": "משוך מ-Yahoo Finance",
        "select_file": "בחר קובץ אקסל להשוואה",
        "file_selected": "נבחר: {}",
        "tickers_label": "הזן טיקרים (מופרדים ברווח)",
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
        "hist_chart_title": "תרשים היסטוריית תנודתיות/בטא",
        "success_save": "קובץ הדוח נשמר בהצלחה בנתיב {}",
        "ticker_col": "טיקר",
        "src_json": "טען מתוך קובץ JSON שמור",
        "select_json": "בחר קובץ JSON להשוואה",
        "save_json": "שמור ניתוח כקובץ JSON",
        "success_save_json": "קובץ הניתוח נשמר בהצלחה כקובץ JSON ב-{}"
    }
}

class CompsAnalysisWorker(QThread):
    finished = Signal(CompsAnalysis)
    error = Signal(str)

    def __init__(self, main_company, symbol, valuation_date, file_bytes=None, tickers_list=None, json_content=None):
        super().__init__()
        self.main_company = main_company
        self.symbol = symbol
        self.valuation_date = valuation_date
        self.file_bytes = file_bytes
        self.tickers_list = tickers_list
        self.json_content = json_content

    def run(self):
        try:
            if self.json_content:
                # Load from saved JSON
                comps_analysis_object = CompsAnalysis.from_json(self.json_content)
            elif self.file_bytes:
                # Initialize using local Excel file
                comps_analysis_object = CompsAnalysis(
                    main_company=self.main_company,
                    symbol=self.symbol,
                    comps_file=self.file_bytes,
                    comps_sheet="Historical_prices",
                    analysis_date=self.valuation_date,
                    period={"vol": "3 Years", "beta": "3 Years"}
                )
            else:
                # Initialize fetching from Yahoo Finance
                comps_analysis_object = CompsAnalysis(
                    main_company=self.main_company,
                    symbol=self.symbol,
                    tickers_list=self.tickers_list,
                    from_yahoo=True,
                    analysis_date=self.valuation_date,
                    period={"vol": "3 Years", "beta": "3 Years"}
                )
            self.finished.emit(comps_analysis_object)
        except Exception as e:
            self.error.emit(str(e))

class CompsAnalysisPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.language = "English"
        self.comps_analysis_object = None
        self.excel_file_bytes = None
        self.excel_filename = None
        self.excel_json_content = None
        self.excel_json_filename = None
        self.updating_params = False
        self.init_ui()

    def init_ui(self):
        # Master horizontal layout splitting sidebar (left) and results (right)
        self.master_layout = QHBoxLayout(self)
        self.master_layout.setContentsMargins(0, 0, 0, 0)
        self.master_layout.setSpacing(0)

        # ----------------------------------------------------
        # LEFT PANEL: INPUT SIDEBAR
        # ----------------------------------------------------
        self.sidebar_frame = QFrame()
        self.sidebar_frame.setObjectName("SidebarFrame")
        self.sidebar_frame.setStyleSheet("background-color: #ffffff; border-right: 1px solid #e2e8f0; max-width: 320px;")
        
        self.sidebar_layout = QVBoxLayout(self.sidebar_frame)
        self.sidebar_layout.setContentsMargins(20, 30, 20, 30)
        self.sidebar_layout.setSpacing(16)

        # Language Switch Button
        self.lang_btn = QPushButton("עברית")
        self.lang_btn.setObjectName("LangBtn")
        self.lang_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lang_btn.clicked.connect(self.toggle_language)
        self.sidebar_layout.addWidget(self.lang_btn)

        # Date input
        self.date_lbl = QLabel()
        self.date_lbl.setObjectName("SidebarTitle")
        self.date_lbl.setStyleSheet("font-size: 13px; color: #475569; margin-bottom: -5px;")
        self.sidebar_layout.addWidget(self.date_lbl)
        
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(QDate.currentDate())
        self.date_input.setObjectName("SearchInput")
        self.sidebar_layout.addWidget(self.date_input)

        # Company input
        self.comp_name_lbl = QLabel()
        self.comp_name_lbl.setObjectName("SidebarTitle")
        self.comp_name_lbl.setStyleSheet("font-size: 13px; color: #475569; margin-bottom: -5px;")
        self.sidebar_layout.addWidget(self.comp_name_lbl)
        
        self.comp_name_input = QLineEdit("ClearStructure")
        self.comp_name_input.setObjectName("SearchInput")
        self.sidebar_layout.addWidget(self.comp_name_input)

        # Symbol input
        self.symbol_lbl = QLabel()
        self.symbol_lbl.setObjectName("SidebarTitle")
        self.symbol_lbl.setStyleSheet("font-size: 13px; color: #475569; margin-bottom: -5px;")
        self.sidebar_layout.addWidget(self.symbol_lbl)
        
        self.symbol_input = QLineEdit("CS")
        self.symbol_input.setObjectName("SearchInput")
        self.sidebar_layout.addWidget(self.symbol_input)

        # Data Source Selection (Radio Buttons Group)
        self.source_group_box = QFrame()
        self.source_group_box.setStyleSheet("border: 1px solid #f1f5f9; border-radius: 8px; padding: 10px; background-color: #f8fafc;")
        source_layout = QVBoxLayout(self.source_group_box)
        source_layout.setSpacing(10)
        
        self.source_title = QLabel()
        self.source_title.setStyleSheet("font-weight: bold; color: #334155; margin-bottom: 5px;")
        source_layout.addWidget(self.source_title)

        self.radio_excel = QRadioButton()
        self.radio_excel.setChecked(True)
        self.radio_excel.toggled.connect(self.toggle_source_view)
        source_layout.addWidget(self.radio_excel)

        self.radio_yahoo = QRadioButton()
        self.radio_yahoo.toggled.connect(self.toggle_source_view)
        source_layout.addWidget(self.radio_yahoo)

        self.radio_json = QRadioButton()
        self.radio_json.toggled.connect(self.toggle_source_view)
        source_layout.addWidget(self.radio_json)
        self.sidebar_layout.addWidget(self.source_group_box)

        # Local Excel Upload Subpanel
        self.excel_panel = QWidget()
        excel_layout = QVBoxLayout(self.excel_panel)
        excel_layout.setContentsMargins(0, 0, 0, 0)
        excel_layout.setSpacing(8)
        
        self.btn_select_file = QPushButton()
        self.btn_select_file.setObjectName("ActionBtn")
        self.btn_select_file.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_file.clicked.connect(self.upload_excel_file)
        excel_layout.addWidget(self.btn_select_file)
        
        self.lbl_file_path = QLabel("")
        self.lbl_file_path.setStyleSheet("color: #64748b; font-size: 11px;")
        self.lbl_file_path.setWordWrap(True)
        excel_layout.addWidget(self.lbl_file_path)
        self.sidebar_layout.addWidget(self.excel_panel)

        # Yahoo Tickers Subpanel (Initially hidden)
        self.yahoo_panel = QWidget()
        self.yahoo_panel.setVisible(False)
        yahoo_layout = QVBoxLayout(self.yahoo_panel)
        yahoo_layout.setContentsMargins(0, 0, 0, 0)
        yahoo_layout.setSpacing(6)
        
        self.lbl_tickers = QLabel()
        self.lbl_tickers.setStyleSheet("font-size: 12px; color: #475569;")
        yahoo_layout.addWidget(self.lbl_tickers)
        
        self.tickers_input = QLineEdit("AAPL MSFT GOOG AMZN TSLA")
        self.tickers_input.setObjectName("SearchInput")
        yahoo_layout.addWidget(self.tickers_input)
        self.sidebar_layout.addWidget(self.yahoo_panel)

        # JSON Upload Subpanel (Initially hidden)
        self.json_panel = QWidget()
        self.json_panel.setVisible(False)
        json_layout = QVBoxLayout(self.json_panel)
        json_layout.setContentsMargins(0, 0, 0, 0)
        json_layout.setSpacing(8)
        
        self.btn_select_json = QPushButton()
        self.btn_select_json.setObjectName("ActionBtn")
        self.btn_select_json.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_json.clicked.connect(self.upload_json_file)
        json_layout.addWidget(self.btn_select_json)
        
        self.lbl_json_path = QLabel("")
        self.lbl_json_path.setStyleSheet("color: #64748b; font-size: 11px;")
        self.lbl_json_path.setWordWrap(True)
        json_layout.addWidget(self.lbl_json_path)
        self.sidebar_layout.addWidget(self.json_panel)

        # Run Button
        self.btn_run = QPushButton()
        self.btn_run.setObjectName("SearchButton")
        self.btn_run.setStyleSheet("background-color: #2563eb; color: #ffffff; min-height: 40px; font-weight: bold;")
        self.btn_run.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_run.clicked.connect(self.start_analysis)
        self.sidebar_layout.addWidget(self.btn_run)

        self.sidebar_layout.addStretch()
        self.master_layout.addWidget(self.sidebar_frame)

        # ----------------------------------------------------
        # RIGHT PANEL: SCROLLABLE MAIN RESULTS AREA
        # ----------------------------------------------------
        self.results_scroll = QScrollArea()
        self.results_scroll.setWidgetResizable(True)
        self.results_scroll.setStyleSheet("background-color: #f8fafc; border: none;")
        
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setContentsMargins(30, 30, 30, 30)
        self.results_layout.setSpacing(24)

        # Title
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PageTitle")
        self.results_layout.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setObjectName("PageSubtitle")
        self.results_layout.addWidget(self.subtitle_lbl)

        # Loading / Status label
        self.status_lbl = QLabel("")
        self.status_lbl.setObjectName("PageSubtitle")
        self.status_lbl.setStyleSheet("font-weight: 600; color: #2563eb;")
        self.status_lbl.setVisible(False)
        self.results_layout.addWidget(self.status_lbl)

        # Tab widget for comps analysis and comparable companies details
        self.results_tabs = QTabWidget()
        self.results_tabs.setObjectName("StackedWidget")
        self.results_tabs.setVisible(False)
        self.results_layout.addWidget(self.results_tabs)

        self.results_scroll.setWidget(self.results_container)
        self.master_layout.addWidget(self.results_scroll)

        self.update_translations()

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
        self.date_lbl.setText(t["val_date"])
        self.comp_name_lbl.setText(t["comp_name"])
        self.symbol_lbl.setText(t["symbol"])
        self.source_title.setText(t["data_src"])
        self.radio_excel.setText(t["src_excel"])
        self.radio_yahoo.setText(t["src_yahoo"])
        self.radio_json.setText(t["src_json"])
        self.btn_select_file.setText(t["select_file"])
        self.btn_select_json.setText(t["select_json"])
        self.lbl_tickers.setText(t["tickers_label"])
        self.btn_run.setText(t["run_btn"])
        self.lang_btn.setText("English" if is_rtl else "עברית")

        if self.excel_filename:
            self.lbl_file_path.setText(t["file_selected"].format(self.excel_filename))
        if self.excel_json_filename:
            self.lbl_json_path.setText(t["file_selected"].format(self.excel_json_filename))

        # Re-render active tabs to refresh labels
        if self.comps_analysis_object:
            self.render_all_tabs()

    def toggle_source_view(self):
        is_excel = self.radio_excel.isChecked()
        is_yahoo = self.radio_yahoo.isChecked()
        is_json = self.radio_json.isChecked()
        self.excel_panel.setVisible(is_excel)
        self.yahoo_panel.setVisible(is_yahoo)
        self.json_panel.setVisible(is_json)

    def upload_excel_file(self):
        t = TRANSLATIONS[self.language]
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t["select_file"],
            "",
            "Excel Files (*.xlsx *.xls);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'rb') as f:
                    self.excel_file_bytes = io.BytesIO(f.read())
                self.excel_filename = os.path.basename(file_path)
                self.lbl_file_path.setText(t["file_selected"].format(self.excel_filename))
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
                    self.excel_json_content = f.read()
                self.excel_json_filename = os.path.basename(file_path)
                self.lbl_json_path.setText(t["file_selected"].format(self.excel_json_filename))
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
        main_comp = self.comp_name_input.text().strip()
        sym = self.symbol_input.text().strip()
        q_date = self.date_input.date()
        val_date = pd.Timestamp(q_date.year(), q_date.month(), q_date.day())

        is_excel = self.radio_excel.isChecked()
        is_yahoo = self.radio_yahoo.isChecked()
        is_json = self.radio_json.isChecked()
        
        file_bytes = self.excel_file_bytes if is_excel else None
        tickers = self.tickers_input.text().strip().split() if is_yahoo else None
        json_content = self.excel_json_content if is_json else None

        if is_excel and not file_bytes:
            QMessageBox.warning(self, "Warning", "Please select a comps Excel file first.")
            return
        if is_yahoo and not tickers:
            QMessageBox.warning(self, "Warning", "Please enter at least one ticker symbol.")
            return
        if is_json and not json_content:
            QMessageBox.warning(self, "Warning", "Please select a comps JSON file first.")
            return

        # UI Updates for loading state
        self.btn_run.setDisabled(True)
        self.status_lbl.setText(TRANSLATIONS[self.language]["run_msg"])
        self.status_lbl.setStyleSheet("font-weight: 600; color: #2563eb;")
        self.status_lbl.setVisible(True)
        self.results_tabs.setVisible(False)
        self.comps_analysis_object = None

        # Threaded background calculations
        self.worker = CompsAnalysisWorker(
            main_company=main_comp,
            symbol=sym,
            valuation_date=val_date,
            file_bytes=file_bytes,
            tickers_list=tickers,
            json_content=json_content
        )
        self.worker.finished.connect(self.on_analysis_success)
        self.worker.error.connect(self.on_analysis_error)
        self.worker.start()

    def on_analysis_success(self, comps_obj):
        self.comps_analysis_object = comps_obj
        self.btn_run.setDisabled(False)
        self.status_lbl.setVisible(False)
        self.render_all_tabs()
        self.results_tabs.setVisible(True)

    def on_analysis_error(self, err_msg):
        self.btn_run.setDisabled(False)
        t = TRANSLATIONS[self.language]
        self.status_lbl.setText(t["error_run"].format(err_msg))
        self.status_lbl.setStyleSheet("font-weight: 600; color: #dc2626;")
        self.status_lbl.setVisible(True)
        self.results_tabs.setVisible(False)

    def render_all_tabs(self):
        if not self.comps_analysis_object:
            return

        t = TRANSLATIONS[self.language]
        current_index = max(0, self.results_tabs.currentIndex())
        self.results_tabs.clear()

        # Tab 1: Comps Analysis Workspace
        comps_tab = QWidget()
        self.render_comps_tab(comps_tab)
        self.results_tabs.addTab(comps_tab, "Comps Analysis" if self.language == "English" else "ניתוח השוואתי")

        # Tab 2 to N: Comparable company details
        for company in self.comps_analysis_object.Comps_list:
            company_tab = QWidget()
            self.render_company_details_tab(company_tab, company)
            self.results_tabs.addTab(company_tab, f"{company.Symbol}")

        self.results_tabs.setCurrentIndex(min(current_index, self.results_tabs.count() - 1))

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
        is_rtl = (self.language == "Hebrew")
        
        # Initialize default settings in session state if needed
        # We read/write settings from the PySide window controls directly.
        # Check which statistic is active. Let's store current parameters on the class.
        if not hasattr(self, "selected_stat"):
            self.selected_stat = "vol"
            self.param_outliers = {
                "vol": "3 Std Dev Outliers",
                "beta": "3 Std Dev Outliers"
            }
            self.param_period = {
                "vol": "3 Years",
                "beta": "3 Years"
            }
            self.param_freq = {
                "vol": "Daily",
                "beta": "Daily"
            }
            self.param_conv = {
                "vol": self.comps_analysis_object.Drop_outliers_until_convergence["vol"],
                "beta": self.comps_analysis_object.Drop_outliers_until_convergence["beta"]
            }
            self.param_unlevered = {
                "vol": self.comps_analysis_object.Unlevered["vol"],
                "beta": self.comps_analysis_object.Unlevered["beta"]
            }

        layout = QVBoxLayout(tab)
        layout.setSpacing(20)

        # Recalculate parameters to match current selection
        stat_obj = (self.comps_analysis_object.Comps_volatility 
                    if self.selected_stat == "vol" 
                    else self.comps_analysis_object.Comps_beta)

        # 1. PARAMETERS CONTROLS FRAME
        param_frame = QFrame()
        param_frame.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px;")
        param_layout = QVBoxLayout(param_frame)
        param_layout.setSpacing(10)

        param_title = QLabel(t["param_box"])
        param_title.setStyleSheet("font-weight: bold; font-size: 14px; color: #1e293b;")
        param_layout.addWidget(param_title)

        grid_layout = QHBoxLayout()
        grid_layout.setSpacing(12)

        # Combo Statistic
        vbox_stat = QVBoxLayout()
        vbox_stat.addWidget(QLabel(t["stat_lbl"]))
        cb_stat = QComboBox()
        cb_stat.addItems(["vol", "beta"])
        cb_stat.setCurrentText(self.selected_stat)
        cb_stat.currentTextChanged.connect(self.on_stat_changed)
        vbox_stat.addWidget(cb_stat)
        grid_layout.addLayout(vbox_stat)

        # Combo Outliers
        vbox_out = QVBoxLayout()
        vbox_out.addWidget(QLabel(t["outliers_lbl"]))
        cb_out = QComboBox()
        cb_out.addItems(["3 Std Dev Outliers", "2.5 Std Dev Outliers", "2 Std Dev Outliers", "1.5 Std Dev Outliers", "No Outliers"])
        cb_out.setCurrentText(self.param_outliers[self.selected_stat])
        cb_out.currentTextChanged.connect(lambda txt: self.on_param_changed("outliers", txt))
        vbox_out.addWidget(cb_out)
        grid_layout.addLayout(vbox_out)

        # Combo Period
        vbox_per = QVBoxLayout()
        vbox_per.addWidget(QLabel(t["period_lbl"]))
        cb_per = QComboBox()
        cb_per.addItems(["1 Years", "2 Years", "3 Years", "4 Years", "5 Years"])
        cb_per.setCurrentText(self.param_period[self.selected_stat])
        cb_per.currentTextChanged.connect(lambda txt: self.on_param_changed("period", txt))
        vbox_per.addWidget(cb_per)
        grid_layout.addLayout(vbox_per)

        # Combo Freq
        vbox_fr = QVBoxLayout()
        vbox_fr.addWidget(QLabel(t["freq_lbl"]))
        cb_fr = QComboBox()
        cb_fr.addItems(["Daily", "Weekly", "Monthly"])
        cb_fr.setCurrentText(self.param_freq[self.selected_stat])
        cb_fr.currentTextChanged.connect(lambda txt: self.on_param_changed("frequency", txt))
        vbox_fr.addWidget(cb_fr)
        grid_layout.addLayout(vbox_fr)

        # Checkbox drop convergence
        chk_conv = QCheckBox(t["drop_conv_lbl"])
        chk_conv.setChecked(self.param_conv[self.selected_stat])
        chk_conv.toggled.connect(lambda checked: self.on_param_changed("conv", checked))
        grid_layout.addWidget(chk_conv, alignment=Qt.AlignmentFlag.AlignBottom)

        # Checkbox unlevered
        chk_unlev = QCheckBox(t["unlevered_lbl"])
        chk_unlev.setChecked(self.param_unlevered[self.selected_stat])
        chk_unlev.toggled.connect(lambda checked: self.on_param_changed("unlevered", checked))
        grid_layout.addWidget(chk_unlev, alignment=Qt.AlignmentFlag.AlignBottom)

        param_layout.addLayout(grid_layout)
        layout.addWidget(param_frame)

        # 2. COMPARABLE COMPANIES SELECTION GRID (Meta_df + Stat_df)
        grid_title = QLabel(t["comps_list_title"])
        grid_title.setStyleSheet("font-weight: bold; font-size: 14px; color: #1e293b; margin-top: 10px;")
        layout.addWidget(grid_title)

        combined_df = pd.concat([stat_obj.Meta_df, stat_obj.Stat_df], axis=1)

        self.comps_table = QTableWidget()
        self.comps_table.setRowCount(combined_df.shape[0])
        self.comps_table.setColumnCount(combined_df.shape[1] + 1) # +1 for Checkbox column at index 0

        # Define headers
        headers = ["Comparable" if self.language == "English" else "השוואתי"] + list(combined_df.columns)
        self.comps_table.setHorizontalHeaderLabels(headers)

        for r_idx, ticker in enumerate(combined_df.index):
            # Checkbox column
            chk = QCheckBox()
            chk.setChecked(bool(combined_df.loc[ticker, "Comperable"]))
            # We connect toggled signal using lambda with symbol
            chk.toggled.connect(lambda state, sym=ticker: self.on_comp_toggled(sym, state))
            
            cell_widget = QWidget()
            ch_lay = QHBoxLayout(cell_widget)
            ch_lay.addWidget(chk)
            ch_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ch_lay.setContentsMargins(0, 0, 0, 0)
            self.comps_table.setCellWidget(r_idx, 0, cell_widget)

            # Rest of details
            for c_idx, col_name in enumerate(combined_df.columns):
                val = combined_df.loc[ticker, col_name]
                if pd.isna(val):
                    text = ""
                elif isinstance(val, (int, float)):
                    if col_name in ["EV", "Net_debt"]:
                        text = f"{val:,.0f}"
                    elif col_name in ["Leverage", "Tax"]:
                        text = f"{val:.2f}"
                    else:
                        text = f"{val:.4f}"
                else:
                    text = str(val)
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.comps_table.setItem(r_idx, c_idx + 1, item)

        self.comps_table.verticalHeader().setVisible(True)
        self.comps_table.setVerticalHeaderLabels(list(combined_df.index))
        self.comps_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.comps_table.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;")
        self.comps_table.setMaximumHeight(200)
        layout.addWidget(self.comps_table)

        # 3. SPLIT RESULTS SECTION (Tables left, Chart right)
        split_layout = QHBoxLayout()
        split_layout.setSpacing(20)

        # Left split: Summary and Analysis tables
        tables_lay = QVBoxLayout()
        tables_lay.setSpacing(16)

        sum_title = QLabel(t["summary_tbl_title"])
        sum_title.setStyleSheet("font-weight: bold; color: #334155;")
        tables_lay.addWidget(sum_title)
        
        self.summary_table = QTableWidget()
        self.summary_table.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;")
        self.populate_table_widget(self.summary_table, stat_obj.Summary_df, hide_index=False)
        self.summary_table.setMaximumHeight(150)
        tables_lay.addWidget(self.summary_table)

        an_title = QLabel(t["analysis_tbl_title"])
        an_title.setStyleSheet("font-weight: bold; color: #334155;")
        tables_lay.addWidget(an_title)
        
        self.analysis_table = QTableWidget()
        self.analysis_table.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;")
        self.populate_table_widget(self.analysis_table, stat_obj.Analysis_df, hide_index=False)
        self.analysis_table.setMaximumHeight(180)
        tables_lay.addWidget(self.analysis_table)
        
        split_layout.addLayout(tables_lay, 2)

        # Right split: Dynamic Bar Chart
        chart_lay = QVBoxLayout()
        chart_lay.setSpacing(8)
        
        chart_title = QLabel(t["chart_title"])
        chart_title.setStyleSheet("font-weight: bold; color: #334155;")
        chart_lay.addWidget(chart_title)

        self.chart_lbl = ResizableImageLabel()
        self.chart_lbl.setStyleSheet("border: 1px solid #e2e8f0; border-radius: 12px; background-color: #ffffff; padding: 10px;")
        self.chart_lbl.setMinimumSize(600, 450)
        self.refresh_chart(stat_obj)
        chart_lay.addWidget(self.chart_lbl)

        split_layout.addLayout(chart_lay, 3)
        layout.addLayout(split_layout)

        # 4. ACTION BUTTONS ROW (Download Excel / Save JSON)
        actions_lay = QHBoxLayout()
        actions_lay.setSpacing(16)

        btn_download = QPushButton(t["download_xlsx"])
        btn_download.setObjectName("ActionBtn")
        btn_download.setStyleSheet("background-color: #10b981; color: #ffffff; font-weight: bold; min-height: 38px; border-color: #059669;")
        btn_download.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_download.clicked.connect(self.save_excel_file)
        actions_lay.addWidget(btn_download)

        btn_save_json = QPushButton(t["save_json"])
        btn_save_json.setObjectName("ActionBtn")
        btn_save_json.setStyleSheet("background-color: #4f46e5; color: #ffffff; font-weight: bold; min-height: 38px; border-color: #4338ca;")
        btn_save_json.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save_json.clicked.connect(self.save_json_file)
        actions_lay.addWidget(btn_save_json)

        layout.addLayout(actions_lay)

    def refresh_chart(self, stat_obj):
        try:
            # We call plot_flag_comps_chart(return_buffer=True)
            img_buf = stat_obj.plot_flag_comps_chart(return_buffer=True, res_increase=2.5, height=7)
            if img_buf:
                img_data = img_buf.getvalue()
                qimg = QImage.fromData(img_data)
                pixmap = QPixmap.fromImage(qimg)
                self.chart_lbl.setPixmap(pixmap)
        except Exception as e:
            self.chart_lbl.setText(f"Error rendering chart: {str(e)}")

    def on_stat_changed(self, text):
        self.selected_stat = text
        self.recalculate_statistic()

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
            self.populate_table_widget(self.summary_table, stat_obj.Summary_df, hide_index=False)
            self.populate_table_widget(self.analysis_table, stat_obj.Analysis_df, hide_index=False)
            self.refresh_chart(stat_obj)
        finally:
            self.updating_params = False

    def render_company_details_tab(self, tab, company: Company):
        t = TRANSLATIONS[self.language]
        is_rtl = (self.language == "Hebrew")
        align_plain = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute if is_rtl else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute

        layout = QVBoxLayout(tab)
        layout.setSpacing(16)

        # Company Title header
        header = QLabel(f"<b>{company.Name}</b> &nbsp;({company.Symbol})")
        header.setStyleSheet("font-size: 20px; color: #0f172a;")
        header.setAlignment(align_plain)
        layout.addWidget(header)

        # Description text wrapped in RTL/LTR paragraphs
        dir_attr = "rtl" if is_rtl else "ltr"
        align_css = "right" if is_rtl else "left"
        desc_text = company.Description or "No description available."
        html_paragraphs = [f'<p align="{align_css}" dir="{dir_attr}" style="margin: 0 0 10px 0; line-height: 1.5;">{p.strip()}</p>' for p in desc_text.split('\n') if p.strip()]
        desc_html = f'<div align="{align_css}" dir="{dir_attr}">{"".join(html_paragraphs)}</div>'

        desc_box = QLabel(desc_html)
        desc_box.setObjectName("CompanyDescriptionBox")
        desc_box.setWordWrap(True)
        desc_box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        desc_box.setAlignment(Qt.AlignmentFlag.AlignTop | (Qt.AlignmentFlag.AlignRight if is_rtl else Qt.AlignmentFlag.AlignLeft))
        layout.addWidget(desc_box)

        # Website
        web_lbl = QLabel(f"<b>{t['website']}:</b> <a href='{company.Website}'>{company.Website}</a>" if company.Website else "")
        web_lbl.setOpenExternalLinks(True)
        web_lbl.setAlignment(align_plain)
        layout.addWidget(web_lbl)

        # Profile grid info card
        profile_layout = QHBoxLayout()
        profile_layout.setSpacing(12)

        # Helper to create mini card widget
        def create_mini_card(title, value):
            card = QFrame()
            card.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px;")
            cl = QVBoxLayout(card)
            cl.setSpacing(4)
            t_lbl = QLabel(title)
            t_lbl.setStyleSheet("font-size: 11px; font-weight: bold; color: #64748b; text-transform: uppercase;")
            t_lbl.setAlignment(align_plain)
            v_lbl = QLabel(value)
            v_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #0f172a;")
            v_lbl.setAlignment(align_plain)
            cl.addWidget(t_lbl)
            cl.addWidget(v_lbl)
            return card

        profile_layout.addWidget(create_mini_card(t["industry"], str(company.Industry)))
        profile_layout.addWidget(create_mini_card(t["tax_rate"], f"{company.Tax_rate * 100:.2f}%" if company.Tax_rate else "0.00%"))
        profile_layout.addWidget(create_mini_card(t["exchange"], str(company.Exchange)))
        profile_layout.addWidget(create_mini_card(t["country"], str(company.Country)))
        profile_layout.addWidget(create_mini_card(t["currency"], str(company.Currency)))
        profile_layout.addWidget(create_mini_card(t["leverage"], f"{company.Leverage:.2f}" if company.Leverage else "0.00"))
        layout.addLayout(profile_layout)

        # Split Balance Sheet / Income Statement and Plot
        split_lay = QHBoxLayout()
        split_lay.setSpacing(20)

        # Left split: Tables
        tables_lay = QVBoxLayout()
        tables_lay.setSpacing(12)

        bs_title = QLabel(t["balance_sheet"])
        bs_title.setStyleSheet("font-weight: bold; color: #334155;")
        tables_lay.addWidget(bs_title)
        
        bs_table = QTableWidget()
        bs_table.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;")
        self.populate_table_widget(bs_table, company.Balance_sheet, hide_index=False)
        tables_lay.addWidget(bs_table)

        is_title = QLabel(t["income_statement"])
        is_title.setStyleSheet("font-weight: bold; color: #334155;")
        tables_lay.addWidget(is_title)
        
        is_table = QTableWidget()
        is_table.setStyleSheet("background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px;")
        self.populate_table_widget(is_table, company.Income_statement, hide_index=False)
        tables_lay.addWidget(is_table)

        split_lay.addLayout(tables_lay, 2)

        # Right split: Historical stat chart
        chart_lay = QVBoxLayout()
        chart_lay.setSpacing(8)
        
        chart_title = QLabel(t["hist_chart_title"])
        chart_title.setStyleSheet("font-weight: bold; color: #334155;")
        chart_lay.addWidget(chart_title)

        hist_chart_lbl = ResizableImageLabel()
        hist_chart_lbl.setStyleSheet("border: 1px solid #e2e8f0; border-radius: 12px; background-color: #ffffff; padding: 10px;")
        hist_chart_lbl.setMinimumSize(600, 500)
        
        try:
            # We fetch using plot_stat_df(return_buffer=True)
            stat_obj = company.Historical_volatility if self.selected_stat == "vol" else company.Historical_beta
            img_buf = stat_obj.plot_stat_df(
                return_buffer=True,
                return_fig=False,
                show_fig=False,
                outliers_removal=self.param_outliers[self.selected_stat],
                height=900,
                width=1500
            )
            if img_buf:
                img_data = img_buf.getvalue()
                qimg = QImage.fromData(img_data)
                pixmap = QPixmap.fromImage(qimg)
                hist_chart_lbl.setPixmap(pixmap)
        except Exception as e:
            hist_chart_lbl.setText(f"Error rendering historical chart: {str(e)}")

        chart_lay.addWidget(hist_chart_lbl)
        split_lay.addLayout(chart_lay, 3)

        layout.addLayout(split_lay)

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
