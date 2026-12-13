SECTION_HEADERS = {
    "income statement": "income_statement",
    "margins": "margins",
    "costs to revenues ratios": "cost_ratios",
    "working capital": "working_capital",
    "multiples": "multiples",
}


def split_income_statement(statement):
    """Expose workbook sections without changing the underlying financial data."""
    if statement is None:
        return {}
    positions = {}
    section = "income_statement"
    for position, label in enumerate(statement.index):
        header = str(label).strip().rstrip(":").strip().casefold()
        if header in SECTION_HEADERS:
            section = SECTION_HEADERS[header]
        else:
            positions.setdefault(section, []).append(position)
    return {key: statement.iloc[rows] for key, rows in positions.items()}
