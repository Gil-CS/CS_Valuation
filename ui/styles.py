GLOBAL_STYLESHEET = """
* {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
}

/* Sidebar styling */
#SidebarFrame {
    background-color: #0f172a; /* Slate 900 */
    border: none;
}

#SidebarTitle {
    color: #ffffff;
    font-size: 18px;
    font-weight: bold;
    margin-bottom: 20px;
}

#SidebarButton {
    background-color: transparent;
    color: #94a3b8; /* Slate 400 */
    border: none;
    border-radius: 8px;
    padding: 12px 16px;
    font-size: 14px;
    text-align: left;
    font-weight: 500;
}

#SidebarButton:hover {
    background-color: #1e293b; /* Slate 800 */
    color: #f8fafc;
}

#SidebarButton[active="true"] {
    background-color: #2563eb; /* Blue 600 */
    color: #ffffff;
    font-weight: 600;
}

/* Central Content Styling */
#ContentFrame {
    background-color: #f8fafc; /* Slate 50 */
    border: none;
}

#PageTitle {
    color: #0f172a; /* Slate 900 */
    font-size: 26px;
    font-weight: 800;
}

#PageSubtitle {
    color: #64748b; /* Slate 500 */
    font-size: 14px;
}

/* Search input & buttons */
#SearchInput {
    background-color: #ffffff;
    border: 2px solid #e2e8f0;
    border-radius: 10px;
    padding: 10px 16px;
    font-size: 15px;
    color: #0f172a;
}

#SearchInput:focus {
    border-color: #2563eb;
}

#SearchInput:disabled {
    background-color: #f1f5f9;
    color: #94a3b8;
}

#SearchButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 10px 24px;
    font-size: 15px;
    font-weight: 600;
}

#SearchButton:hover {
    background-color: #1d4ed8;
}

#SearchButton:disabled {
    background-color: #cbd5e1;
    color: #94a3b8;
}

#ActionBtn {
    background-color: #f1f5f9;
    color: #475569;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
}

#ActionBtn:hover {
    background-color: #e2e8f0;
    color: #0f172a;
}

#LangBtn {
    background-color: #ffffff;
    color: #475569;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 13px;
    font-weight: 500;
}

#LangBtn:hover {
    border-color: #cbd5e1;
    color: #2563eb;
}

/* Cards & Layout */
#ResultHeaderCard {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 16px;
    padding: 24px;
}

#CompanyDescriptionBox {
    background-color: #f8fafc;
    border: 1px solid #f1f5f9;
    border-radius: 12px;
    padding: 16px;
    color: #334155;
    font-size: 14px;
    line-height: 1.6;
}

#DataCard {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px;
}

#DataCardLabel {
    color: #64748b;
    font-size: 11px;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 4px;
}

#DataCardContent {
    color: #1e293b;
    font-size: 14px;
    font-weight: 500;
    line-height: 1.5;
}

/* Source links */
#SourceLink {
    color: #2563eb;
    font-size: 11px;
    font-weight: 500;
    text-decoration: underline;
}

#SourceLink:hover {
    color: #1d4ed8;
}

/* Product Card Grid */
#ProductCard {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
}

#ProductCardHeader {
    background-color: #f8fafc;
    border-bottom: 1px solid #e2e8f0;
    border-top-left-radius: 14px;
    border-top-right-radius: 14px;
    padding: 12px 16px;
}

#ProductCardTitle {
    color: #0f172a;
    font-size: 16px;
    font-weight: bold;
}

#ProductCardBody {
    padding: 16px;
}

#ProductSubCard {
    background-color: #f8fafc;
    border: 1px solid #f1f5f9;
    border-radius: 8px;
    padding: 10px;
}

/* Section Header styling */
#SectionHeader {
    font-size: 18px;
    font-weight: 700;
    color: #0f172a;
}

/* Scroll area clean styling */
QScrollArea {
    border: none;
    background-color: transparent;
}

QScrollBar:vertical {
    background-color: transparent;
    width: 8px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background-color: #cbd5e1;
    min-height: 20px;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover {
    background-color: #94a3b8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    background: none;
    border: none;
}

#ResearchWorkspace #PageTitle { font-size: 32px; }
#ResearchWorkspace #PageSubtitle,
#ResearchWorkspace #CompanyDescriptionBox,
#ResearchWorkspace #DataCardContent,
#ResearchWorkspace #MarketContext QLabel { font-size: 18px; }
#ResearchWorkspace QLineEdit#SearchInput { font-size: 17px; }
#ResearchWorkspace #SearchButton,
#ResearchWorkspace #ActionBtn,
#ResearchWorkspace #LangBtn,
#ResearchWorkspace #DataCardLabel { font-size: 15px; }
#ResearchWorkspace #ProductCardTitle { font-size: 19px; }
#ResearchWorkspace #SectionHeader { font-size: 22px; }
"""
