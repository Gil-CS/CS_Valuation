import re

from PySide6.QtCore import QMarginsF, QSaveFile
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument


PRINT_STYLES = """
    body { font-family: 'Segoe UI'; font-size: 11pt; color: #0f172a; }
    h1 { font-size: 24pt; color: #142642; }
    h2 { font-size: 16pt; color: #142642; }
    h3 { font-size: 13pt; color: #1e293b; }
    p { margin-bottom: 7pt; }
    .subtitle { color: #475569; margin-bottom: 14pt; }
    .source { color: #174699; font-size: 10pt; }
"""


def write_report_pdf(file_path, report_html):
    """Print a text-based, paginated report to an A4 PDF."""
    output = QSaveFile(str(file_path))
    if not output.open(QSaveFile.OpenModeFlag.WriteOnly):
        raise OSError(output.errorString())

    writer = QPdfWriter(output)
    writer.setResolution(96)
    writer.setPageLayout(QPageLayout(
        QPageSize(QPageSize.PageSizeId.A4),
        QPageLayout.Orientation.Portrait,
        QMarginsF(17, 17, 17, 17),
    ))
    document = QTextDocument()
    document.setHtml(re.sub(
        r"<style>.*?</style>", f"<style>{PRINT_STYLES}</style>",
        report_html, count=1, flags=re.DOTALL,
    ))
    writer.setTitle(document.metaInformation(QTextDocument.MetaInformation.DocumentTitle))
    document.print_(writer)
    del writer
    if not output.commit():
        raise OSError(output.errorString())
