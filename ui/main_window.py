from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QStackedWidget, QFrame
from PySide6.QtCore import Qt
from ui.pages.home_page import HomePage
from ui.pages.search_page import SearchPage
from ui.pages.market_page import MarketSearchPage
from ui.pages.comps_page import CompsAnalysisPage

class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ClearStructure Ltd - Valuation Platform")
        self.resize(1150, 780)
        self.init_ui()

    def init_ui(self):
        # Base container widget
        base_widget = QWidget()
        self.setCentralWidget(base_widget)

        # Main horizontal layout dividing sidebar and content
        main_layout = QHBoxLayout(base_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Left Sidebar Frame
        sidebar = QFrame()
        sidebar.setObjectName("SidebarFrame")
        sidebar.setFixedWidth(240)
        sidebar_layout = QVBoxLayout(sidebar)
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
        sidebar_layout.addWidget(self.btn_comps)

        main_layout.addWidget(sidebar)

        # Right Content Area Stack
        self.content_stack = QStackedWidget()
        self.content_stack.setObjectName("ContentFrame")

        # Instantiate Pages
        self.home_page = HomePage()
        self.search_page = SearchPage()
        self.market_page = MarketSearchPage()
        self.comps_page = CompsAnalysisPage()

        # Connect Home page signal to trigger switch to Search page
        self.home_page.navigate_to_search.connect(lambda: self.switch_page(1))

        self.content_stack.addWidget(self.home_page)
        self.content_stack.addWidget(self.search_page)
        self.content_stack.addWidget(self.market_page)
        self.content_stack.addWidget(self.comps_page)

        main_layout.addWidget(self.content_stack)

    def switch_page(self, index):
        self.content_stack.setCurrentIndex(index)
        
        # Update sidebar button active states
        self.btn_home.setProperty("active", "true" if index == 0 else "false")
        self.btn_search.setProperty("active", "true" if index == 1 else "false")
        self.btn_market.setProperty("active", "true" if index == 2 else "false")
        self.btn_comps.setProperty("active", "true" if index == 3 else "false")
        
        # Polish/unpolish to trigger styling updates
        for btn in [self.btn_home, self.btn_search, self.btn_market, self.btn_comps]:
            btn.style().unpolish(btn)
            btn.style().polish(btn)
