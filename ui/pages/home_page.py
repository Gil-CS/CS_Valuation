from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)


class HomePage(QWidget):
    navigate_to_search = Signal()
    navigate_to_market = Signal()
    navigate_to_comps = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ValuationHome")
        self.setStyleSheet("""
            #ValuationHome, #HomeScroll, #HomeCanvas { background: #f1f5f9; border: none; }
            #HomeHero { background: #142642; border-radius: 18px; }
            #HomeBrand { color: #a9caff; font-size: 14px; font-weight: 700; }
            #HomeTitle { color: white; font-size: 36px; font-weight: 700; }
            #HomeIntro { color: #d4e2f5; font-size: 16px; }
            #HomeCard { background: white; border: 1px solid #dbe4ef; border-radius: 14px; }
            #HomeCardTitle { color: #142642; font-size: 21px; font-weight: 700; }
            #HomeCardDescription { color: #475569; font-size: 15px; }
            #HomeLaunch {
                background: #eaf1ff; color: #174699; border: 2px solid transparent;
                border-radius: 8px; padding: 9px 12px; font-size: 14px; font-weight: 700;
            }
            #HomeLaunch:hover { background: #dbe9ff; }
            #HomeLaunch[primary="true"] { background: #1d4ed8; color: white; }
            #HomeLaunch[primary="true"]:hover { background: #1e40af; }
            #HomeLaunch:focus { border-color: #334155; }
        """)

        scroll = QScrollArea()
        scroll.setObjectName("HomeScroll")
        scroll.setWidgetResizable(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

        canvas = QWidget()
        canvas.setObjectName("HomeCanvas")
        scroll.setWidget(canvas)
        canvas_layout = QVBoxLayout(canvas)
        canvas_layout.setContentsMargins(24, 36, 24, 36)

        content = QWidget()
        content.setMaximumWidth(1100)
        canvas_layout.addWidget(content)
        canvas_layout.setAlignment(content, Qt.AlignmentFlag.AlignHCenter)
        canvas_layout.addStretch()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(22)

        hero = QFrame()
        hero.setObjectName("HomeHero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(32, 30, 32, 32)
        hero_layout.setSpacing(10)
        hero_layout.addWidget(self.label("ClearStructure Ltd", "HomeBrand"))
        hero_layout.addWidget(self.label("Valuation Assistant", "HomeTitle"))
        hero_layout.addWidget(self.label(
            "Research companies and markets, then estimate beta and volatility from public peers.",
            "HomeIntro",
        ))
        content_layout.addWidget(hero)

        self.tools_layout = QGridLayout()
        self.tools_layout.setSpacing(16)
        content_layout.addLayout(self.tools_layout)
        self.cards = [
            self.tool_card(
                "Company Search",
                "Build a sourced profile of a company, its products, and recent activity.",
                "Open Company Search", self.navigate_to_search, primary=True,
            ),
            self.tool_card(
                "Market Search",
                "Research market size, growth, and trends, and identify potential public peers.",
                "Open Market Search", self.navigate_to_market,
            ),
            self.tool_card(
                "Comps Analysis",
                "Compare public peers and export historical beta or volatility to Excel.",
                "Open Comps Analysis", self.navigate_to_comps,
            ),
        ]
        self.columns = 0
        self.arrange_cards()

    @staticmethod
    def label(text, object_name):
        label = QLabel(text)
        label.setObjectName(object_name)
        label.setWordWrap(True)
        return label

    def tool_card(self, title, description, action, signal, primary=False):
        card = QFrame()
        card.setObjectName("HomeCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(12)
        layout.addWidget(self.label(title, "HomeCardTitle"))
        layout.addWidget(self.label(description, "HomeCardDescription"))
        layout.addStretch()
        button = QPushButton(action)
        button.setObjectName("HomeLaunch")
        button.setProperty("primary", primary)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(signal.emit)
        layout.addWidget(button)
        return card

    def arrange_cards(self):
        columns = 3 if self.width() >= 820 else 1
        if columns == self.columns:
            return
        for index, card in enumerate(self.cards):
            self.tools_layout.removeWidget(card)
            self.tools_layout.addWidget(card, index // columns, index % columns)
        for column in range(len(self.cards)):
            self.tools_layout.setColumnStretch(column, int(column < columns))
        self.columns = columns

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange_cards()
