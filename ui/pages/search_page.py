import json
import os
from html import escape
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QScrollArea, QFileDialog, QMessageBox,
    QTextEdit, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QThread
from ui.report_export import write_report_pdf
from services.gemini_service import analyze_company

TRANSLATIONS = {
    "English": {
        "title": "Company Valuation Analysis",
        "subtitle": "Enter a target company name to receive a comprehensive AI-powered analysis with citations.",
        "placeholder": "e.g. Apple Inc, Tesla, StartupName...",
        "error": "Failed to generate analysis. Please try again later or check your API key config.",
        "download": "Save JSON to File",
        "save_html": "Save HTML Report",
        "save_pdf": "Save PDF Report",
        "targetAnalysis": "Valuation Target Analysis",
        "country": "Country & Incorporation",
        "employees": "Number of Employees",
        "products": "Products & Services",
        "description": "Description",
        "businessModel": "Business Model",
        "targetMarket": "Target Market",
        "regulation": "Regulation",
        "competitors": "Main Competitors",
        "customers": "Main Customers",
        "brands": "Main Brands",
        "estimatedRevenues": "Estimated Revenues",
        "marketShare": "Market Share",
        "transactions": "Key Transactions",
        "transaction": "Transaction",
        "noTransactions": "No major recent transactions found.",
        "controversies": "Controversies & Risks",
        "item": "Item",
        "noControversies": "No significant controversies found.",
        "search": "Search",
        "searching": "Analyzing company details via Gemini... Please wait.",
        "raw_json": "View Raw JSON",
        "view_analysis": "View Analysis",
        "status_bar": "Ready",
        "success_save": "Successfully saved to {}",
        "upload": "Upload JSON File"
    },
    "Hebrew": {
        "title": "ניתוח שווי חברה",
        "subtitle": "הזן שם של חברת יעד לקבלת ניתוח מבוסס AI עם מקורות.",
        "placeholder": "למשל Apple Inc, Tesla, שם חברה...",
        "error": "אירעה שגיאה ביצירת הניתוח. אנא נסה שוב מאוחר יותר או בדוק את הגדרות ה-API שלך.",
        "download": "שמור JSON לקובץ",
        "save_html": "שמור דוח HTML",
        "save_pdf": "שמור דוח PDF",
        "targetAnalysis": "ניתוח חברת יעד",
        "country": "מדינה והתאגדות",
        "employees": "מספר עובדים",
        "products": "מוצרים ושירותים",
        "description": "תיאור",
        "businessModel": "מודל עסקי",
        "targetMarket": "שוק יעד",
        "regulation": "רגולציה",
        "competitors": "מתחרים עיקריים",
        "customers": "לקוחות עיקריים",
        "brands": "מותגים עיקריים",
        "estimatedRevenues": "הכנסות משוערות",
        "marketShare": "נתח שוק",
        "transactions": "עסקאות מרכזיות",
        "transaction": "עסקה",
        "noTransactions": "לא נמצאו עסקאות גדולות לאחרונה.",
        "controversies": "מחלוקות וסיכונים",
        "item": "פריט",
        "noControversies": "לא נמצאו מחלוקות משמעותיות.",
        "search": "חיפוש",
        "searching": "מנתח נתוני חברה בעזרת Gemini... אנא המתן.",
        "raw_json": "הצג JSON גולמי",
        "view_analysis": "הצג ניתוח",
        "status_bar": "מוכן",
        "success_save": "נשמר בהצלחה בנתיב {}",
        "upload": "טען קובץ JSON"
    }
}

class AnalysisWorker(QThread):
    finished = Signal(dict)
    error = Signal(str)

    def __init__(self, company_name, language):
        super().__init__()
        self.company_name = company_name
        self.language = language

    def run(self):
        try:
            result = analyze_company(self.company_name, self.language)
            self.finished.emit(result)
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.error.emit(str(e))

class DataCardWidget(QFrame):
    def __init__(self, title, ext_data, is_rtl=False, parent=None):
        super().__init__(parent)
        self.setObjectName("DataCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(4)
        
        # Text alignment inside labels, avoiding layout restriction. Use AlignAbsolute to bypass layout direction mirroring.
        align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter if is_rtl else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignVCenter
        
        title_lbl = QLabel(title)
        title_lbl.setObjectName("DataCardLabel")
        title_lbl.setWordWrap(True)
        title_lbl.setAlignment(align)
        layout.addWidget(title_lbl)
        
        content, sources = ext_data
        sources_html = " ".join(
            f'<a href="{escape(url)}" style="color: #2563eb; text-decoration: underline;">[{escape(name)}]</a>'
            for name, url in sources
        )
        text = f"{escape(content).replace(chr(10), '<br>')} {sources_html}"
        
        content_lbl = QLabel(text)
        content_lbl.setObjectName("DataCardContent")
        content_lbl.setWordWrap(True)
        content_policy = content_lbl.sizePolicy()
        content_policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
        content_lbl.setSizePolicy(content_policy)
        content_lbl.setOpenExternalLinks(True)
        content_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        content_lbl.setAlignment(align)
        layout.addWidget(content_lbl)

class SearchPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.language = "English"
        self.analysis_data = None
        self.show_json = False
        self.init_ui()

    def init_ui(self):
        # Main layout
        page_layout = QHBoxLayout(self)
        page_layout.setContentsMargins(24, 28, 24, 24)
        content = QWidget()
        content.setObjectName("ResearchWorkspace")
        content.setMaximumWidth(1600)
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
        self.upload_btn.setText(t["upload"])
        self.lang_btn.setText("English" if self.language == "Hebrew" else "עברית")

        if self.analysis_data:
            self.render_results()

    def toggle_language(self):
        self.language = "Hebrew" if self.language == "English" else "English"
        self.update_translations()

    def start_analysis(self):
        query = self.search_input.text().strip()
        if not query:
            return

        # UI Updates for loading state
        self.search_input.setDisabled(True)
        self.search_btn.setDisabled(True)
        self.status_lbl.setText(TRANSLATIONS[self.language]["searching"])
        self.status_lbl.setStyleSheet("font-weight: 600; color: #2563eb;")
        self.status_lbl.setVisible(True)
        self.scroll_area.setVisible(False)
        self.analysis_data = None

        # Threaded background call
        self.worker = AnalysisWorker(query, self.language)
        self.worker.finished.connect(self.on_analysis_success)
        self.worker.error.connect(self.on_analysis_error)
        self.worker.start()

    def on_analysis_success(self, data):
        self.analysis_data = data
        self.search_input.setDisabled(False)
        self.search_btn.setDisabled(False)
        self.status_lbl.setVisible(False)
        self.render_results()
        self.scroll_area.setVisible(True)

    def on_analysis_error(self, err_msg):
        self.search_input.setDisabled(False)
        self.search_btn.setDisabled(False)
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
        t = TRANSLATIONS[self.language]
        self.clear_layout(self.results_layout)

        # Header Info Card
        header_card = QFrame()
        header_card.setObjectName("ResultHeaderCard")
        h_layout = QVBoxLayout(header_card)
        h_layout.setSpacing(16)

        # Top line: Title & Action buttons
        name_lbl = QLabel(self.analysis_data["company_name"])
        name_lbl.setStyleSheet("font-size: 28px; font-weight: bold; color: #0f172a;")
        name_lbl.setWordWrap(True)
        h_layout.addWidget(name_lbl)

        # Action Buttons Layout (Save JSON, Save HTML, View JSON)
        actions_bar = QHBoxLayout()
        actions_bar.setSpacing(8)

        self.btn_view_json = QPushButton(t["raw_json"])
        self.btn_view_json.setObjectName("ActionBtn")
        self.btn_view_json.clicked.connect(self.toggle_json_view)
        actions_bar.addWidget(self.btn_view_json)

        btn_save_html = QPushButton(t["save_html"])
        btn_save_html.setObjectName("ActionBtn")
        btn_save_html.clicked.connect(self.save_html_report)
        actions_bar.addWidget(btn_save_html)

        btn_save_pdf = QPushButton(t["save_pdf"])
        btn_save_pdf.setObjectName("ActionBtn")
        btn_save_pdf.clicked.connect(self.save_pdf_report)
        actions_bar.addWidget(btn_save_pdf)

        btn_save_json = QPushButton(t["download"])
        btn_save_json.setObjectName("ActionBtn")
        btn_save_json.clicked.connect(self.save_json_file)
        actions_bar.addWidget(btn_save_json)

        actions_bar.addStretch()
        h_layout.addLayout(actions_bar)

        # Main Info area
        self.info_stack = QWidget()
        self.info_layout = QVBoxLayout(self.info_stack)
        self.info_layout.setContentsMargins(0, 0, 0, 0)
        self.info_layout.setSpacing(16)

        # 1. Company Description
        is_rtl = (self.language == "Hebrew")
        align = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop if is_rtl else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignTop
        align_plain = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute if is_rtl else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignAbsolute
        
        # Wrap description paragraphs in HTML to ensure perfect rich text multi-line alignment
        # Use HTML align and dir attributes for correct layout alignment and RTL BiDi word order flow.
        dir_attr = "rtl" if is_rtl else "ltr"
        align_attr = "right" if is_rtl else "left"
        paragraphs = self.analysis_data["company_description"].split('\n')
        html_paragraphs = [f'<p align="{align_attr}" dir="{dir_attr}" style="margin: 0 0 10px 0; line-height: 1.6;">{p.strip()}</p>' for p in paragraphs if p.strip()]
        desc_html = f'<div align="{align_attr}" dir="{dir_attr}">{"".join(html_paragraphs)}</div>'
        
        desc_lbl = QLabel(desc_html)
        desc_lbl.setObjectName("CompanyDescriptionBox")
        desc_lbl.setWordWrap(True)
        desc_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        desc_lbl.setAlignment(align)
        self.info_layout.addWidget(desc_lbl)

        # 2. General Info Grid (Incorporation & Employees)
        grid_layout = QHBoxLayout()
        grid_layout.setSpacing(16)
        
        inc_card = DataCardWidget(t["country"], self.analysis_data["country_and_incorporation"], is_rtl=is_rtl)
        emp_card = DataCardWidget(t["employees"], self.analysis_data["number_of_employees"], is_rtl=is_rtl)
        
        grid_layout.addWidget(inc_card)
        grid_layout.addWidget(emp_card)
        self.info_layout.addLayout(grid_layout)

        # 3. Products and Services Section
        p_section_title = QLabel(t["products"])
        p_section_title.setObjectName("SectionHeader")
        p_section_title.setAlignment(align_plain)
        self.info_layout.addWidget(p_section_title)

        for p in self.analysis_data["products_and_services"]:
            p_card = QFrame()
            p_card.setObjectName("ProductCard")
            pc_layout = QVBoxLayout(p_card)
            pc_layout.setContentsMargins(0, 0, 0, 0)
            pc_layout.setSpacing(0)

            # Header bar of product card
            pc_header = QFrame()
            pc_header.setObjectName("ProductCardHeader")
            pch_layout = QHBoxLayout(pc_header)
            pch_layout.setContentsMargins(16, 10, 16, 10)
            
            p_title = QLabel(p["name"])
            p_title.setObjectName("ProductCardTitle")
            p_title.setAlignment(align_plain)
            pch_layout.addWidget(p_title)
            pc_layout.addWidget(pc_header)

            # Body Grid of product card
            pc_body = QWidget()
            pc_body.setObjectName("ProductCardBody")
            pcb_layout = QVBoxLayout(pc_body)
            pcb_layout.setSpacing(12)

            # Description (full width inside product body)
            p_desc = DataCardWidget(t["description"], p["description"], is_rtl=is_rtl)
            pcb_layout.addWidget(p_desc)

            # Details grid
            p_grid1 = QHBoxLayout()
            p_grid1.setSpacing(10)
            p_grid1.addWidget(DataCardWidget(t["businessModel"], p["business_model"], is_rtl=is_rtl))
            p_grid1.addWidget(DataCardWidget(t["targetMarket"], p["target_market"], is_rtl=is_rtl))
            pcb_layout.addLayout(p_grid1)

            p_grid2 = QHBoxLayout()
            p_grid2.setSpacing(10)
            p_grid2.addWidget(DataCardWidget(t["regulation"], p["regulation"], is_rtl=is_rtl))
            p_grid2.addWidget(DataCardWidget(t["marketShare"], p["market_share"], is_rtl=is_rtl))
            pcb_layout.addLayout(p_grid2)

            p_grid3 = QHBoxLayout()
            p_grid3.setSpacing(10)
            p_grid3.addWidget(DataCardWidget(t["competitors"], p["main_competitors"], is_rtl=is_rtl))
            p_grid3.addWidget(DataCardWidget(t["customers"], p["main_customers"], is_rtl=is_rtl))
            pcb_layout.addLayout(p_grid3)

            p_grid4 = QHBoxLayout()
            p_grid4.setSpacing(10)
            p_grid4.addWidget(DataCardWidget(t["brands"], p["main_brands"], is_rtl=is_rtl))
            p_grid4.addWidget(DataCardWidget(t["estimatedRevenues"], p["estimated_revenues"], is_rtl=is_rtl))
            pcb_layout.addLayout(p_grid4)

            pc_layout.addWidget(pc_body)
            self.info_layout.addWidget(p_card)

        # 4. Key Transactions
        tx_title = QLabel(t["transactions"])
        tx_title.setObjectName("SectionHeader")
        tx_title.setAlignment(align_plain)
        self.info_layout.addWidget(tx_title)

        if self.analysis_data["transactions"]:
            for idx, tx in enumerate(self.analysis_data["transactions"]):
                tx_card = DataCardWidget(f"{t['transaction']} {idx+1}", tx, is_rtl=is_rtl)
                self.info_layout.addWidget(tx_card)
        else:
            no_tx_lbl = QLabel(t["noTransactions"])
            no_tx_lbl.setStyleSheet("color: #64748b; font-style: italic;")
            no_tx_lbl.setAlignment(align_plain)
            self.info_layout.addWidget(no_tx_lbl)

        # 5. Controversies
        ct_title = QLabel(t["controversies"])
        ct_title.setObjectName("SectionHeader")
        ct_title.setAlignment(align_plain)
        self.info_layout.addWidget(ct_title)

        if self.analysis_data["controversies"]:
            for idx, ct in enumerate(self.analysis_data["controversies"]):
                ct_card = DataCardWidget(f"{t['item']} {idx+1}", ct, is_rtl=is_rtl)
                ct_card.setStyleSheet("#DataCard { border-color: #fef08a; background-color: #fefce8; }")
                self.info_layout.addWidget(ct_card)
        else:
            no_ct_lbl = QLabel(t["noControversies"])
            no_ct_lbl.setStyleSheet("color: #64748b; font-style: italic;")
            no_ct_lbl.setAlignment(align_plain)
            self.info_layout.addWidget(no_ct_lbl)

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
        
        # Clean company name for default filename
        safe_name = "".join(c if c.isalnum() else "_" for c in self.analysis_data["company_name"]).lower()
        default_name = f"{safe_name}_analysis.json"

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            t["download"],
            default_name,
            "JSON Files (*.json);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.analysis_data, f, indent=2, ensure_ascii=False)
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

        safe_name = "".join(c if c.isalnum() else "_" for c in self.analysis_data["company_name"]).lower()
        default_name = f"{safe_name}_report.{file_format}"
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
        company_name = escape(self.analysis_data["company_name"])
        description_html = "".join(
            f"<p>{escape(line.strip())}</p>"
            for line in self.analysis_data["company_description"].splitlines()
            if line.strip()
        )

        # Construct beautiful HTML report mapping the styles
        dir_attr = "rtl" if self.language == "Hebrew" else "ltr"
        
        def render_fact_html(ext_data):
            content, sources = ext_data
            sources_html = " ".join(
                f'<a href="{escape(url)}" class="source" target="_blank">[{escape(name)}]</a>'
                for name, url in sources
            )
            return f"{escape(content)} {sources_html}"

        products_html = ""
        for p in self.analysis_data["products_and_services"]:
            products_html += f"""
            <div class="card">
                <h3>{escape(p['name'])}</h3>
                <p><strong>{t['description']}:</strong> {render_fact_html(p['description'])}</p>
                <p><strong>{t['businessModel']}:</strong> {render_fact_html(p['business_model'])}</p>
                <p><strong>{t['targetMarket']}:</strong> {render_fact_html(p['target_market'])}</p>
                <p><strong>{t['regulation']}:</strong> {render_fact_html(p['regulation'])}</p>
                <p><strong>{t['competitors']}:</strong> {render_fact_html(p['main_competitors'])}</p>
                <p><strong>{t['customers']}:</strong> {render_fact_html(p['main_customers'])}</p>
                <p><strong>{t['brands']}:</strong> {render_fact_html(p['main_brands'])}</p>
                <p><strong>{t['estimatedRevenues']}:</strong> {render_fact_html(p['estimated_revenues'])}</p>
                <p><strong>{t['marketShare']}:</strong> {render_fact_html(p['market_share'])}</p>
            </div>
            """

        tx_html = ""
        if self.analysis_data["transactions"]:
            for idx, tx in enumerate(self.analysis_data["transactions"]):
                tx_html += f'<div class="card"><h3>{t["transaction"]} {idx+1}</h3><p>{render_fact_html(tx)}</p></div>'
        else:
            tx_html = f"<p>{t['noTransactions']}</p>"

        ct_html = ""
        if self.analysis_data["controversies"]:
            for idx, ct in enumerate(self.analysis_data["controversies"]):
                ct_html += f'<div class="card bg-warning"><h3>{t["item"]} {idx+1}</h3><p>{render_fact_html(ct)}</p></div>'
        else:
            ct_html = f"<p>{t['noControversies']}</p>"

        return f"""<!DOCTYPE html>
<html dir="{dir_attr}">
<head>
    <meta charset="UTF-8">
    <title>{company_name} - {t['targetAnalysis']}</title>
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
        .bg-warning {{ border-color: #fef08a; background: #fefce8; }}
        .source {{ font-size: 11px; color: #2563eb; text-decoration: underline; margin-left: 5px; }}
        [dir="rtl"] .source {{ margin-left: 0; margin-right: 5px; }}
        strong {{ color: #334155; }}
    </style>
</head>
<body dir="{dir_attr}">
    <div class="container">
        <h1>{company_name}</h1>
        <div class="subtitle">{t['targetAnalysis']}</div>
        
        <div class="desc-box">
            {description_html}
        </div>

        <div class="grid">
            <div class="grid-card">
                <h2 class="grid-card-title">{t['country']}</h2>
                <div>{render_fact_html(self.analysis_data['country_and_incorporation'])}</div>
            </div>
            <div class="grid-card">
                <h2 class="grid-card-title">{t['employees']}</h2>
                <div>{render_fact_html(self.analysis_data['number_of_employees'])}</div>
            </div>
        </div>

        <h2>{t['products']}</h2>
        {products_html}

        <h2>{t['transactions']}</h2>
        {tx_html}

        <h2>{t['controversies']}</h2>
        {ct_html}
    </div>
</body>
</html>
"""

    def upload_json_file(self):
        t = TRANSLATIONS[self.language]
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t["upload"],
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    raw_data = json.load(f)
                
                # Normalize using our service normalization logic to ensure schema safety
                from services.gemini_service import normalize_analysis
                normalized_data = normalize_analysis(raw_data)
                
                self.analysis_data = normalized_data
                self.status_lbl.setVisible(False)
                self.render_results()
                self.scroll_area.setVisible(True)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not load or parse the JSON file.\n{str(e)}")
