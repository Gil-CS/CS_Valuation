from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

class HomePage(QWidget):
    # Custom signal to trigger page transition in the main window
    navigate_to_search = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        # Set up page layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(24)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Header section
        header_layout = QVBoxLayout()
        header_layout.setSpacing(8)

        welcome_lbl = QLabel("ClearStructure Ltd")
        welcome_lbl.setObjectName("PageSubtitle")
        welcome_lbl.setStyleSheet("text-transform: uppercase; letter-spacing: 1.5px; font-weight: bold; color: #2563eb;")
        header_layout.addWidget(welcome_lbl)

        title_lbl = QLabel("Valuation Assistant Platform")
        title_lbl.setObjectName("PageTitle")
        title_lbl.setStyleSheet("font-size: 32px; font-weight: 800; color: #0f172a;")
        header_layout.addWidget(title_lbl)

        desc_lbl = QLabel("Internal workflow tool for desktop automated research, valuation support, and data aggregation.")
        desc_lbl.setObjectName("PageSubtitle")
        desc_lbl.setWordWrap(True)
        header_layout.addWidget(desc_lbl)

        layout.addLayout(header_layout)

        # Spacer line
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("background-color: #e2e8f0; max-height: 1px; border: none;")
        layout.addWidget(line)

        # Main Info Cards (Workflow layout)
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)

        # Card 1: Company Search
        card1 = QFrame()
        card1.setObjectName("ResultHeaderCard")
        card1_layout = QVBoxLayout(card1)
        card1_layout.setSpacing(12)
        card1_layout.setContentsMargins(20, 20, 20, 20)

        num1_lbl = QLabel("01")
        num1_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #2563eb;")
        card1_layout.addWidget(num1_lbl)

        c1_title = QLabel("Company Deep Search")
        c1_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #0f172a;")
        card1_layout.addWidget(c1_title)

        c1_desc = QLabel("Retrieve a company's legal details, employee metrics, core products & services, recent transactions, and public controversies in English or Hebrew using Gemini Pro grounding search.")
        c1_desc.setObjectName("PageSubtitle")
        c1_desc.setWordWrap(True)
        card1_layout.addWidget(c1_desc)
        cards_layout.addWidget(card1)

        # Card 2: Valuation Models
        card2 = QFrame()
        card2.setObjectName("ResultHeaderCard")
        card2_layout = QVBoxLayout(card2)
        card2_layout.setSpacing(12)
        card2_layout.setContentsMargins(20, 20, 20, 20)

        num2_lbl = QLabel("02")
        num2_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #64748b;")
        card2_layout.addWidget(num2_lbl)

        c2_title = QLabel("Valuation & Modelling")
        c2_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #0f172a;")
        card2_layout.addWidget(c2_title)

        c2_desc = QLabel("Workflow stage to load JSON metadata into valuation calculators, configure discount rates, and generate Excel DCF schedules. (Upcoming desktop modules).")
        c2_desc.setObjectName("PageSubtitle")
        c2_desc.setWordWrap(True)
        card2_layout.addWidget(c2_desc)
        cards_layout.addWidget(card2)

        layout.addLayout(cards_layout)

        # Call to Action Section
        cta_frame = QFrame()
        cta_frame.setObjectName("ResultHeaderCard")
        cta_frame.setStyleSheet("background-color: #eff6ff; border: 1px solid #bfdbfe;")
        cta_layout = QVBoxLayout(cta_frame)
        cta_layout.setSpacing(16)
        cta_layout.setContentsMargins(24, 24, 24, 24)

        cta_title = QLabel("Ready to start a valuation workflow?")
        cta_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #1e3a8a;")
        cta_layout.addWidget(cta_title)

        cta_desc = QLabel("Initiate deep semantic search to extract structural JSON files directly into your workspace. Work fully offline with local file exports.")
        cta_desc.setStyleSheet("color: #1e40af; font-size: 14px;")
        cta_desc.setWordWrap(True)
        cta_layout.addWidget(cta_desc)

        btn_layout = QHBoxLayout()
        btn_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        start_btn = QPushButton("Open Company Deep Search")
        start_btn.setObjectName("SearchButton")
        start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        start_btn.clicked.connect(self.navigate_to_search.emit)
        btn_layout.addWidget(start_btn)
        
        cta_layout.addLayout(btn_layout)
        layout.addWidget(cta_frame)
