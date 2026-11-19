import json
import os
from html import escape
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QScrollArea, QFileDialog, QMessageBox,
    QTextEdit, QSizePolicy, QGridLayout
)
from PySide6.QtCore import Qt, Signal, QThread
from ui.report_export import write_report_pdf
from services.gemini_service import MARKET_JSON_TEMPLATE, analyze_market, normalize_market_analysis
from ui.pages.search_page import DataCardWidget

TRANSLATIONS = {
    "English": {
        "title": "Market Research Analysis",
        "subtitle": "Perform market size, growth, trends, and comparable public company research.",
        "placeholder": "e.g. Gaming market in Germany, Cloud Infrastructure...",
        "search": "Search Market",
        "upload_json": "Open JSON File",
        "upload_hint": "Open a saved market report or use a company profile for a new search.",
        "invalid_json": "Choose a saved market research report or a company profile with at least one product or service.",
        "load_error": "Could not open the JSON file.",
        "company_context": "Company Context Active: {} (Main Product: {})",
        "clear_context": "Clear Context",
        "error": "Failed to generate market analysis. Please try again later or check your API key.",
        "download": "Save JSON to File",
        "save_html": "Save HTML Report",
        "save_pdf": "Save PDF Report",
        "targetAnalysis": "Market Research Analysis",
        "size": "Market Size",
        "hist_growth": "Historical Growth Rate",
        "proj_growth": "Projected Growth Rate",
        "key_players": "Key Players",
        "trends": "Market Trends",
        "regulation": "Regulation & Legal Aspects",
        "environment": "Overall Market Environment",
        "comparables": "Eligible Comparable Public Companies",
        "comparables_subtitle": "Analysis Comparables",
        "raw_json": "View Raw JSON",
        "view_analysis": "View Analysis",
        "searching": "Analyzing market data via Gemini... Please wait.",
        "success_save": "Successfully saved to {}",
        "ticker": "Ticker",
        "exchange": "Exchange",
        "reason": "Eligibility Reason"
    },
    "Hebrew": {
        "title": "ניתוח מחקר שוק",
        "subtitle": "בצע מחקר לגבי גודל השוק, צמיחה, מגמות וחברות ציבוריות ברות-השוואה.",
        "placeholder": "למשל שוק הגיימינג בגרמניה, תשתיות ענן...",
        "search": "חפש שוק",
        "upload_json": "פתח קובץ JSON",
        "upload_hint": "פתח דוח שוק שמור או השתמש בפרופיל חברה לחיפוש חדש.",
        "invalid_json": "יש לבחור דוח מחקר שוק שמור או פרופיל חברה עם מוצר או שירות אחד לפחות.",
        "load_error": "לא ניתן לפתוח את קובץ ה-JSON.",
        "company_context": "הקשר חברה פעיל: {} (מוצר עיקרי: {})",
        "clear_context": "נקה הקשר",
        "error": "אירעה שגיאה ביצירת ניתוח השוק. אנא נסה שוב מאוחר יותר או בדוק את הגדרות ה-API שלך.",
        "download": "שמור JSON לקובץ",
        "save_html": "שמור דוח HTML",
        "save_pdf": "שמור דוח PDF",
        "targetAnalysis": "ניתוח מחקר שוק",
        "size": "גודל השוק",
        "hist_growth": "קצב צמיחה היסטורי",
        "proj_growth": "קצב צמיחה חזוי",
        "key_players": "שחקנים מרכזיים",
        "trends": "מגמות שוק",
        "regulation": "רגולציה והיבטים משפטיים",
        "environment": "סביבת שוק כללית",
        "comparables": "חברות ציבוריות ציבוריות להשוואה",
        "comparables_subtitle": "חברות להשוואה",
        "raw_json": "הצג JSON גולמי",
        "view_analysis": "הצג ניתוח",
        "searching": "מנתח נתוני שוק בעזרת Gemini... אנא המתן.",
        "success_save": "נשמר בהצלחה בנתיב {}",
        "ticker": "טיקר",
        "exchange": "בורסה",
        "reason": "סיבת התאמה"
    }
}

class MarketAnalysisWorker(QThread):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, query, language):
        super().__init__()
        self.query = query
        self.language = language

    def run(self):
        try:
            result = analyze_market(self.query, self.language)
            self.finished.emit(result)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.error.emit(str(e))

class MarketSearchPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.language = "English"
        self.analysis_data = None
        self.result_title = ""
        self.show_json = False
        self.company_context_str = None
        self.company_name = None
        self.main_product_name = None
        self.init_ui()

    def init_ui(self):
        # Main layout
        page_layout = QHBoxLayout(self)
        page_layout.setContentsMargins(24, 28, 24, 24)
        content = QWidget()
        content.setObjectName("ResearchWorkspace")
        content.setMaximumWidth(2200)
        page_layout.addWidget(content, 1)
        page_layout.addStretch()
        self.main_layout = QVBoxLayout(content)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(14)

        # Header with Language Switcher
        header_bar = QHBoxLayout()
        self.lang_btn = QPushButton("עברית")
        self.lang_btn.setObjectName("LangBtn")
        self.lang_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lang_btn.clicked.connect(self.toggle_language)
        header_bar.addStretch()
        header_bar.addWidget(self.lang_btn)
        self.main_layout.addLayout(header_bar)

        # Title & Subtitle
        self.title_lbl = QLabel()
        self.title_lbl.setObjectName("PageTitle")
        self.main_layout.addWidget(self.title_lbl)

        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setObjectName("PageSubtitle")
        self.subtitle_lbl.setWordWrap(True)
        self.main_layout.addWidget(self.subtitle_lbl)

        # Context Indicator Panel (Initially hidden)
        self.context_frame = QFrame()
        self.context_frame.setObjectName("MarketContext")
        self.context_frame.setStyleSheet(
            "#MarketContext { background-color: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px; }"
        )
        self.context_frame.setVisible(False)
        context_layout = QHBoxLayout(self.context_frame)
        context_layout.setContentsMargins(16, 10, 16, 10)
        
        self.context_lbl = QLabel("")
        self.context_lbl.setWordWrap(True)
        self.context_lbl.setStyleSheet("color: #166534; font-weight: 500;")
        context_layout.addWidget(self.context_lbl, 1)
        
        self.btn_clear_context = QPushButton("")
        self.btn_clear_context.setObjectName("ActionBtn")
        self.btn_clear_context.setStyleSheet("background-color: #ffffff; color: #dc2626; border-color: #fecaca;")
        self.btn_clear_context.clicked.connect(self.clear_company_context)
        context_layout.addWidget(self.btn_clear_context)
        self.main_layout.addWidget(self.context_frame)

        # Search Bar layout
        search_layout = QHBoxLayout()
        search_layout.setSpacing(10)
        
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.returnPressed.connect(self.start_analysis)
        search_layout.addWidget(self.search_input, 1)

        self.search_btn = QPushButton()
        self.search_btn.setObjectName("SearchButton")
        self.search_btn.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_btn.clicked.connect(self.start_analysis)
        search_layout.addWidget(self.search_btn)

        self.upload_btn = QPushButton()
        self.upload_btn.setObjectName("ActionBtn")
        self.upload_btn.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.upload_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.upload_btn.clicked.connect(self.upload_json_file)
        search_layout.addWidget(self.upload_btn)

        self.main_layout.addLayout(search_layout)

        # Loading / Error indicator
        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setObjectName("PageSubtitle")
        self.status_lbl.setStyleSheet("font-weight: 600; color: #2563eb;")
        self.status_lbl.setVisible(False)
        self.main_layout.addWidget(self.status_lbl)

        # Scroll Area for results
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVisible(False)
        self.main_layout.addWidget(self.scroll_area, 1)
        self.main_layout.addStretch()

        # Container for Scroll contents
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setSpacing(24)
        self.results_layout.setContentsMargins(0, 0, 10, 0)
        self.scroll_area.setWidget(self.results_container)

        self.update_translations()

    def update_translations(self):
        t = TRANSLATIONS[self.language]
        
        # Adjust UI layout directions for LTR/RTL
        layout_dir = Qt.LayoutDirection.RightToLeft if self.language == "Hebrew" else Qt.LayoutDirection.LeftToRight
        self.main_layout.parentWidget().setLayoutDirection(layout_dir)

        self.title_lbl.setText(t["title"])
        self.subtitle_lbl.setText(t["subtitle"])
        self.search_input.setPlaceholderText(t["placeholder"])
        self.search_btn.setText(t["search"])
        self.upload_btn.setText(t["upload_json"])
        self.upload_btn.setToolTip(t["upload_hint"])
        self.btn_clear_context.setText(t["clear_context"])
        self.lang_btn.setText("English" if self.language == "Hebrew" else "עברית")

        if self.company_name and self.main_product_name:
            self.context_lbl.setText(t["company_context"].format(self.company_name, self.main_product_name))

        if self.analysis_data:
            self.render_results()

    def toggle_language(self):
        self.language = "Hebrew" if self.language == "English" else "English"
        self.update_translations()

    def upload_json_file(self):
        t = TRANSLATIONS[self.language]
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t["upload_json"],
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                if not isinstance(data, dict):
                    raise ValueError(t["invalid_json"])

                if MARKET_JSON_TEMPLATE.keys() <= data.keys():
                    report = normalize_market_analysis(data)
                    title = data.get("market_title")
                    if not isinstance(title, str) or not title.strip():
                        title = Path(file_path).stem.removesuffix("_market_research").replace("_", " ").strip()
                    self.clear_company_context()
                    self.result_title = title or t["targetAnalysis"]
                    self.on_analysis_success(report)
                    return
                
                products = data.get("products_and_services")
                if not isinstance(products, list) or not products or not isinstance(products[0], dict):
                    raise ValueError(t["invalid_json"])

                self.company_name = data.get("company_name") or "Unknown Company"
                
                # Extract first (main) product details
                main_product = products[0]
                self.main_product_name = main_product.get("name") or "Unnamed Product"
                
                p_desc = "unspecified"
                raw_desc = main_product.get("description")
                if isinstance(raw_desc, list) and len(raw_desc) > 0:
                    p_desc = raw_desc[0]
                elif isinstance(raw_desc, str):
                    p_desc = raw_desc

                p_market = "unspecified"
                raw_market = main_product.get("target_market")
                if isinstance(raw_market, list) and len(raw_market) > 0:
                    p_market = raw_market[0]
                elif isinstance(raw_market, str):
                    p_market = raw_market

                # Construct company context query
                self.company_context_str = (
                    f"Market research for target company '{self.company_name}', whose main product/service is "
                    f"'{self.main_product_name}' (described as: {p_desc}) active in the target market segment: {p_market}."
                )

                # Update context bar widget
                self.context_lbl.setText(t["company_context"].format(self.company_name, self.main_product_name))
                self.context_frame.setVisible(True)
                self.search_input.setText(f"{self.main_product_name} target market")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"{t['load_error']}\n{e}")

    def clear_company_context(self):
        self.company_context_str = None
        self.company_name = None
        self.main_product_name = None
        self.context_frame.setVisible(False)
        self.search_input.clear()

    def start_analysis(self):
        # Determine query context
        query = self.company_context_str if self.company_context_str else self.search_input.text().strip()
        if not query:
            return
        self.result_title = self.company_name or query

        # UI Updates for loading state
        self.search_input.setDisabled(True)
        self.search_btn.setDisabled(True)
        self.upload_btn.setDisabled(True)
        self.status_lbl.setText(TRANSLATIONS[self.language]["searching"])
        self.status_lbl.setStyleSheet("font-weight: 600; color: #2563eb;")
        self.status_lbl.setVisible(True)
        self.scroll_area.setVisible(False)
        self.analysis_data = None

        # Threaded background call
        self.worker = MarketAnalysisWorker(query, self.language)
        self.worker.finished.connect(self.on_analysis_success)
        self.worker.error.connect(self.on_analysis_error)
        self.worker.start()

    def on_analysis_success(self, data):
        self.analysis_data = data
        self.search_input.setDisabled(False)
        self.search_btn.setDisabled(False)
        self.upload_btn.setDisabled(False)
        self.status_lbl.setVisible(False)
        self.render_results()
        self.scroll_area.setVisible(True)

    def on_analysis_error(self, err_msg):
        self.search_input.setDisabled(False)
        self.search_btn.setDisabled(False)
        self.upload_btn.setDisabled(False)
        t = TRANSLATIONS[self.language]
        self.status_lbl.setText(f"{t['error']}\nDetail: {err_msg}")
        self.status_lbl.setStyleSheet("font-weight: 600; color: #dc2626;")
        self.status_lbl.setVisible(True)
        self.scroll_area.setVisible(False)

    def clear_layout(self, layout):
        if layout is not None:
            while layout.count():
                child = layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

    def render_results(self):
        self.show_json = False
        t = TRANSLATIONS[self.language]
        self.clear_layout(self.results_layout)

        # Header Info Card
        header_card = QFrame()
        header_card.setObjectName("ResultHeaderCard")
        h_layout = QVBoxLayout(header_card)
        h_layout.setSpacing(16)

        # Top line: Title & Action buttons
        display_query = self.result_title
        name_lbl = QLabel(display_query)
        name_lbl.setStyleSheet("font-size: 28px; font-weight: bold; color: #0f172a;")
        name_lbl.setWordWrap(True)
        h_layout.addWidget(name_lbl)

        # Action Buttons Layout (Save JSON, Save HTML, View JSON)
        actions_bar = QGridLayout()
        actions_bar.setSpacing(8)
        actions_bar.setColumnStretch(2, 1)

        self.btn_view_json = QPushButton(t["raw_json"])
        self.btn_view_json.setObjectName("ActionBtn")
        self.btn_view_json.clicked.connect(self.toggle_json_view)
        actions_bar.addWidget(self.btn_view_json, 0, 0)

        btn_save_html = QPushButton(t["save_html"])
        btn_save_html.setObjectName("ActionBtn")
        btn_save_html.clicked.connect(self.save_html_report)
        actions_bar.addWidget(btn_save_html, 1, 0)

        btn_save_pdf = QPushButton(t["save_pdf"])
        btn_save_pdf.setObjectName("ActionBtn")
        btn_save_pdf.clicked.connect(self.save_pdf_report)
        actions_bar.addWidget(btn_save_pdf, 0, 1)

        btn_save_json = QPushButton(t["download"])
        btn_save_json.setObjectName("ActionBtn")
        btn_save_json.clicked.connect(self.save_json_file)
        actions_bar.addWidget(btn_save_json, 1, 1)

        h_layout.addLayout(actions_bar)

        # Main Info area
        self.info_stack = QWidget()
        self.info_layout = QVBoxLayout(self.info_stack)
        self.info_layout.setContentsMargins(0, 0, 0, 0)
        self.info_layout.setSpacing(16)

        is_rtl = (self.language == "Hebrew")
        align_plain = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute if is_rtl else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute

        # 1. Market Size & Historical/Projected Growth rates in QHBoxLayout grids
        grid_layout1 = QHBoxLayout()
        grid_layout1.setSpacing(16)
        grid_layout1.addWidget(DataCardWidget(t["size"], self.analysis_data["market_size"], is_rtl=is_rtl))
        grid_layout1.addWidget(DataCardWidget(t["hist_growth"], self.analysis_data["historical_growth_rate"], is_rtl=is_rtl))
        grid_layout1.addWidget(DataCardWidget(t["proj_growth"], self.analysis_data["projected_growth_rate"], is_rtl=is_rtl))
        self.info_layout.addLayout(grid_layout1)

        # 2. Key Players, Trends, Regulations
        grid_layout2 = QHBoxLayout()
        grid_layout2.setSpacing(16)
        grid_layout2.addWidget(DataCardWidget(t["key_players"], self.analysis_data["key_players"], is_rtl=is_rtl))
        grid_layout2.addWidget(DataCardWidget(t["trends"], self.analysis_data["market_trends"], is_rtl=is_rtl))
        self.info_layout.addLayout(grid_layout2)

        grid_layout3 = QHBoxLayout()
        grid_layout3.setSpacing(16)
        grid_layout3.addWidget(DataCardWidget(t["regulation"], self.analysis_data["regulation_and_legal_aspects"], is_rtl=is_rtl))
        grid_layout3.addWidget(DataCardWidget(t["environment"], self.analysis_data["overall_market_environment"], is_rtl=is_rtl))
        self.info_layout.addLayout(grid_layout3)

        # 3. Eligible Comparable Public Companies Section
        comp_section_title = QLabel(t["comparables"])
        comp_section_title.setObjectName("SectionHeader")
        comp_section_title.setWordWrap(True)
        comp_section_title.setAlignment(align_plain)
        self.info_layout.addWidget(comp_section_title)

        summary_str, companies_list = self.analysis_data["eligible_comparable_public_companies"]

        # Render comparables summary description box
        dir_attr = "rtl" if is_rtl else "ltr"
        align_css = "right" if is_rtl else "left"
        paragraphs = summary_str.split('\n')
        html_paragraphs = [f'<p align="{align_css}" dir="{dir_attr}" style="margin: 0 0 10px 0; line-height: 1.6;">{escape(p.strip())}</p>' for p in paragraphs if p.strip()]
        summary_html = f'<div align="{align_css}" dir="{dir_attr}">{"".join(html_paragraphs)}</div>'

        comp_desc_lbl = QLabel(summary_html)
        comp_desc_lbl.setObjectName("CompanyDescriptionBox")
        comp_desc_lbl.setWordWrap(True)
        comp_desc_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        comp_desc_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop if is_rtl else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop)
        self.info_layout.addWidget(comp_desc_lbl)

        # Render comparable companies as detailed grids/cards
        for c in companies_list:
            c_card = QFrame()
            c_card.setObjectName("ProductCard")
            cc_layout = QVBoxLayout(c_card)
            cc_layout.setContentsMargins(0, 0, 0, 0)
            cc_layout.setSpacing(0)

            # Card Header (Name, Ticker, Exchange)
            cc_header = QFrame()
            cc_header.setObjectName("ProductCardHeader")
            cch_layout = QHBoxLayout(cc_header)
            cch_layout.setContentsMargins(16, 10, 16, 10)
            
            header_text = f"<b>{escape(c[0])}</b> | {t['ticker']}: <b>{escape(c[1])}</b> | {t['exchange']}: <b>{escape(c[2])}</b>"
            c_title = QLabel(header_text)
            c_title.setObjectName("ProductCardTitle")
            c_title.setWordWrap(True)
            c_title.setAlignment(align_plain)
            cch_layout.addWidget(c_title)
            cc_layout.addWidget(cc_header)

            # Card Body (Eligibility Reason)
            cc_body = QWidget()
            cc_body.setObjectName("ProductCardBody")
            ccb_layout = QVBoxLayout(cc_body)
            ccb_layout.setContentsMargins(16, 16, 16, 16)
            
            c_reason = QLabel(c[3])
            c_reason.setWordWrap(True)
            c_reason.setAlignment(align_plain)
            c_reason.setStyleSheet("color: #475569; font-size: 18px;")
            ccb_layout.addWidget(c_reason)
            cc_layout.addWidget(cc_body)

            self.info_layout.addWidget(c_card)

        h_layout.addWidget(self.info_stack)

        # TextEdit view for Raw JSON (initially hidden)
        self.json_viewer = QTextEdit()
        self.json_viewer.setObjectName("SearchInput")
        self.json_viewer.setStyleSheet("font-family: 'Consolas', 'Courier New', monospace; font-size: 16px; color: #10b981; background-color: #0f172a;")
        self.json_viewer.setReadOnly(True)
        self.json_viewer.setText(json.dumps(self.analysis_data, indent=2, ensure_ascii=False))
        self.json_viewer.setVisible(False)
        h_layout.addWidget(self.json_viewer)

        self.results_layout.addWidget(header_card)

    def toggle_json_view(self):
        t = TRANSLATIONS[self.language]
        self.show_json = not self.show_json
        self.info_stack.setVisible(not self.show_json)
        self.json_viewer.setVisible(self.show_json)
        self.btn_view_json.setText(t["view_analysis"] if self.show_json else t["raw_json"])

    def save_json_file(self):
        if not self.analysis_data:
            return
        t = TRANSLATIONS[self.language]
        
        display_query = self.result_title
        safe_name = "".join(c if c.isalnum() else "_" for c in display_query).lower()
        default_name = f"{safe_name}_market_research.json"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            t["download"],
            default_name,
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump({**self.analysis_data, "market_title": self.result_title}, f, indent=2, ensure_ascii=False)
                QMessageBox.information(self, "Success", t["success_save"].format(os.path.basename(file_path)))
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not save JSON file.\n{str(e)}")

    def save_html_report(self):
        self.save_report("html")

    def save_pdf_report(self):
        self.save_report("pdf")

    def save_report(self, file_format):
        if not self.analysis_data:
            return
        t = TRANSLATIONS[self.language]

        display_query = self.result_title
        safe_name = "".join(c if c.isalnum() else "_" for c in display_query).lower()
        default_name = f"{safe_name}_market_report.{file_format}"
        is_pdf = file_format == "pdf"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            t[f"save_{file_format}"],
            default_name,
            "PDF Files (*.pdf)" if is_pdf else "HTML Files (*.html);;All Files (*)"
        )

        if not file_path:
            return

        if is_pdf and not file_path.lower().endswith(".pdf"):
            file_path += ".pdf"

        try:
            html_content = self.build_report_html()
            if is_pdf:
                write_report_pdf(file_path, html_content)
            else:
                with open(file_path, "w", encoding="utf-8") as report_file:
                    report_file.write(html_content)
            QMessageBox.information(self, "Success", t["success_save"].format(os.path.basename(file_path)))
        except Exception as error:
            QMessageBox.critical(self, "Error", f"Could not save {file_format.upper()} report.\n{error}")

    def build_report_html(self):
        t = TRANSLATIONS[self.language]
        display_query = escape(self.result_title)

        dir_attr = "rtl" if self.language == "Hebrew" else "ltr"
        def render_fact_html(ext_data):
            content, sources = ext_data
            sources_html = " ".join(
                f'<a href="{escape(url)}" class="source" target="_blank">[{escape(name)}]</a>'
                for name, url in sources
            )
            return f"{escape(content)} {sources_html}"

        summary_str, companies_list = self.analysis_data["eligible_comparable_public_companies"]
        comparables_summary_html = "".join(
            f"<p>{escape(line.strip())}</p>" for line in summary_str.splitlines() if line.strip()
        )

        companies_html = ""
        for c in companies_list:
            companies_html += f"""
            <div class="card">
                <h3>{escape(c[0])}</h3>
                <p><strong>{t['ticker']}:</strong> {escape(c[1])} &nbsp;|&nbsp; <strong>{t['exchange']}:</strong> {escape(c[2])}</p>
                <p><strong>{t['reason']}:</strong> {escape(c[3])}</p>
            </div>
            """

        return f"""<!DOCTYPE html>
<html dir="{dir_attr}">
<head>
    <meta charset="UTF-8">
    <title>{display_query} - {t['targetAnalysis']}</title>
    <style>
        body {{
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            margin: 40px;
            background: #f8fafc;
            color: #0f172a;
            line-height: 1.6;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: #ffffff;
            padding: 30px;
            border-radius: 16px;
            border: 1px solid #e2e8f0;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);
        }}
        h1 {{ font-size: 28px; margin-bottom: 5px; color: #0f172a; }}
        .subtitle {{ font-size: 14px; color: #64748b; margin-bottom: 25px; }}
        h2 {{ font-size: 20px; border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; margin-top: 30px; color: #0f172a; }}
        h3 {{ font-size: 16px; margin: 0 0 10px 0; color: #1e293b; }}
        .desc-box {{ background: #f8fafc; border-radius: 12px; padding: 20px; border: 1px solid #f1f5f9; margin-bottom: 20px; }}
        .grid {{ display: flex; gap: 20px; margin-bottom: 25px; }}
        .grid-card {{ flex: 1; background: #ffffff; border: 1px solid #e2e8f0; padding: 15px; border-radius: 12px; }}
        .grid-card-title {{ font-size: 11px; font-weight: bold; text-transform: uppercase; color: #64748b; margin: 0 0 5px; padding: 0; border: none; }}
        .card {{ background: #ffffff; border: 1px solid #e2e8f0; padding: 15px; border-radius: 12px; margin-bottom: 15px; }}
        .source {{ font-size: 11px; color: #2563eb; text-decoration: underline; margin-left: 5px; }}
        [dir="rtl"] .source {{ margin-left: 0; margin-right: 5px; }}
        strong {{ color: #334155; }}
    </style>
</head>
<body dir="{dir_attr}">
    <div class="container">
        <h1>{display_query}</h1>
        <div class="subtitle">{t['targetAnalysis']}</div>
        
        <div class="grid">
            <div class="grid-card">
                <h2 class="grid-card-title">{t['size']}</h2>
                <div>{render_fact_html(self.analysis_data['market_size'])}</div>
            </div>
            <div class="grid-card">
                <h2 class="grid-card-title">{t['hist_growth']}</h2>
                <div>{render_fact_html(self.analysis_data['historical_growth_rate'])}</div>
            </div>
            <div class="grid-card">
                <h2 class="grid-card-title">{t['proj_growth']}</h2>
                <div>{render_fact_html(self.analysis_data['projected_growth_rate'])}</div>
            </div>
        </div>

        <div class="grid">
            <div class="grid-card">
                <h2 class="grid-card-title">{t['key_players']}</h2>
                <div>{render_fact_html(self.analysis_data['key_players'])}</div>
            </div>
            <div class="grid-card">
                <h2 class="grid-card-title">{t['trends']}</h2>
                <div>{render_fact_html(self.analysis_data['market_trends'])}</div>
            </div>
        </div>

        <div class="grid">
            <div class="grid-card">
                <h2 class="grid-card-title">{t['regulation']}</h2>
                <div>{render_fact_html(self.analysis_data['regulation_and_legal_aspects'])}</div>
            </div>
            <div class="grid-card">
                <h2 class="grid-card-title">{t['environment']}</h2>
                <div>{render_fact_html(self.analysis_data['overall_market_environment'])}</div>
            </div>
        </div>

        <h2>{t['comparables']}</h2>
        <div class="desc-box">
            {comparables_summary_html}
        </div>
        {companies_html}
    </div>
</body>
</html>
"""
