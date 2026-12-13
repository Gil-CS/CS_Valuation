import csv
import pandas as pd
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QGridLayout, QHeaderView, QLabel, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QToolTip, QVBoxLayout, QWidget,
)

from CSCORE.Comps.ratio_analysis import (
    collect_metrics, observations_in_window, summarize_group, summarize_peer,
)


SECTION_LABELS = {
    "margins": "Margins", "cost_ratios": "Costs to revenue ratios",
    "multiples": "Multiples", "working_capital": "Working capital",
}


class PeerDotPlot(QWidget):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.quartiles = (None, None, None)
        self.format_value = str
        self.use_latest = False
        self.targets = []
        self.setMouseTracking(True)

    def set_data(self, rows, quartiles, format_value, use_latest):
        self.rows = rows
        self.quartiles = quartiles
        self.format_value = format_value
        self.use_latest = use_latest
        self.setFixedHeight(max(90, 44 + 29 * len(rows)))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        self.targets = []
        values = [point.value for _, points, _, _ in self.rows for point in points if point.status == "Usable"]
        if not values:
            painter.setPen(QColor("#475569"))
            painter.drawText(16, 32, "No usable observations in this view.")
            painter.end()
            return
        left = min(190, int(self.width() * .32))
        right = max(left + 1, self.width() - 35)
        low, high = min(values), max(values)
        padding = (high - low) * .08 or max(abs(low) * .08, .01)
        low, high = low - padding, high + padding
        position = lambda value: left + (value - low) / (high - low) * (right - left)
        q1, center, q3 = self.quartiles
        if center is not None:
            painter.fillRect(QRectF(position(q1), 7, position(q3) - position(q1), self.height() - 38), QColor("#e8f0fc"))
            painter.setPen(QPen(QColor("#365b8c"), 1, Qt.PenStyle.DashLine))
            painter.drawLine(QPointF(position(center), 7), QPointF(position(center), self.height() - 31))

        def mark(value, y, color, radius, tooltip):
            point = QPointF(position(value), y)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawEllipse(point, radius, radius)
            self.targets.append((point, tooltip))

        for index, (name, points, typical, latest) in enumerate(self.rows):
            y = 20 + index * 29
            painter.setPen(QColor("#e2e8f0"))
            painter.drawLine(QPointF(left, y), QPointF(right, y))
            painter.setPen(QColor("#243952"))
            painter.drawText(8, y + 5, painter.fontMetrics().elidedText(name, Qt.TextElideMode.ElideRight, left - 15))
            for point_index, point in enumerate(points):
                if point.status == "Usable":
                    mark(point.value, y + (point_index % 3 - 1) * 4, "#91a7c4", 3, f"{name}\n{point.period} · {self.format_value(point.value)}")
            if typical is not None:
                mark(typical, y - 4, "#1d4ed8", 4 if self.use_latest else 6, f"{name}\nMedian · {self.format_value(typical)}")
            if latest is not None and latest.status == "Usable":
                mark(latest.value, y + 4, "#0f766e", 6 if self.use_latest else 4, f"{name}\nLatest · {latest.period} · {self.format_value(latest.value)}")
        painter.setPen(QColor("#475569"))
        for value in (low, (low + high) / 2, high):
            text = self.format_value(value)
            painter.drawText(int(position(value) - painter.fontMetrics().horizontalAdvance(text) / 2), self.height() - 8, text)
        painter.end()

    def mouseMoveEvent(self, event):
        nearby = [
            ((point - event.position()).manhattanLength(), tip) for point, tip in self.targets
        ]
        nearest = min(nearby, default=(float("inf"), ""))
        if nearest[0] <= 10:
            QToolTip.showText(event.globalPosition().toPoint(), nearest[1], self)
        else:
            QToolTip.hideText()


class RatioDashboard(QWidget):
    def __init__(self, analysis, state=None):
        super().__init__()
        self.metrics = collect_metrics(analysis.Comps_list)
        self.names = {str(company.Symbol): str(company.Name or company.Symbol) for company in analysis.Comps_list}
        self.as_of = pd.Timestamp(analysis.Analysis_date)
        state = state or {}
        self.excluded = set(state.get("excluded", ()))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(12)
        heading = QLabel("Ratio & Multiple Analysis")
        heading.setObjectName("PageTitle")
        layout.addWidget(heading)
        controls = QGridLayout()
        self.metric_selector = QComboBox()
        self.metric_selector.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.metric_selector.setMinimumContentsLength(18)
        for section, label in self.metrics:
            controls_label = "Working capital to sales" if label.casefold() == "wc_to_sales" else label
            self.metric_selector.addItem(f"{SECTION_LABELS[section]} · {controls_label}", [section, label])
        self.window_selector = QComboBox()
        for label, value in (("All reported dates", None), ("Last year", 1), ("Last 3 years", 3), ("Last 5 years", 5)):
            self.window_selector.addItem(label, value)
        self.mode_selector = QComboBox()
        self.mode_selector.addItems(["Median per peer", "Latest reported period"])
        self.export = QPushButton("Export Observations CSV")
        self.export.setObjectName("ActionBtn")
        self.export.clicked.connect(self.export_csv)
        for column, (label, control) in enumerate((
            ("Metric", self.metric_selector), ("Reporting window", self.window_selector), ("Comparison", self.mode_selector),
        )):
            controls.addWidget(QLabel(label), 0, column)
            controls.addWidget(control, 1, column)
        controls.setColumnStretch(0, 1)
        controls.addWidget(self.export, 1, 3)
        layout.addLayout(controls)
        self.summary = QLabel()
        self.summary.setObjectName("SectionHeader")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        legend = QLabel("Small dots: reported observations  ·  Blue: peer median  ·  Green: latest  ·  Dashed line and band: group median and middle 50%")
        legend.setWordWrap(True)
        layout.addWidget(legend)
        self.chart = PeerDotPlot()
        layout.addWidget(self.chart)
        note = QLabel(
            "Periods are shown as supplied by the workbook. Confirm a consistent reporting basis before comparing peers. "
            "Non-positive multiples are shown as not meaningful and excluded from summaries. "
            "Undated values are included only in the full-history median view."
        )
        note.setObjectName("PageSubtitle")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemChanged.connect(self.change_peer)
        layout.addWidget(self.table)
        layout.addStretch()
        for control, key in ((self.metric_selector, "metric"), (self.window_selector, "years")):
            index = control.findData(state.get(key))
            if index >= 0:
                control.setCurrentIndex(index)
        self.mode_selector.setCurrentIndex(int(bool(state.get("latest"))))
        for control in (self.metric_selector, self.window_selector, self.mode_selector):
            control.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def snapshot(self):
        return {
            "metric": self.metric_selector.currentData(), "years": self.window_selector.currentData(),
            "latest": self.mode_selector.currentIndex() == 1, "excluded": sorted(self.excluded),
        }

    def format_value(self, value):
        if value is None:
            return "—"
        return f"{value:.2f}×" if self.metric_selector.currentData()[0] == "multiples" else f"{value:.1%}"

    def display_point(self, point):
        if point is None:
            return "—"
        value = self.format_value(point.value)
        return f"{value} (NM)" if point.status == "Not meaningful" else value

    def refresh(self):
        self.rows = []
        self.table.blockSignals(True)
        try:
            metric = self.metric_selector.currentData()
            self.export.setEnabled(metric is not None)
            if metric is None:
                self.table.setRowCount(0)
                self.summary.setText("No ratio or multiple rows were found in the uploaded statements.")
                self.chart.set_data([], (None, None, None), self.format_value, False)
                return
            metric_data = self.metrics[tuple(metric)]
            use_latest = self.mode_selector.currentIndex() == 1
            years = self.window_selector.currentData()
            periods = {}
            for ticker, name in self.names.items():
                points = observations_in_window(metric_data.get(ticker, ()), self.as_of, years)
                if use_latest:
                    points = [point for point in points if point.date is not None]
                points.sort(key=lambda point: (point.date is None, point.date or pd.Timestamp.min, point.period))
                for point in points:
                    periods[point.period] = point.date
                self.rows.append((ticker, name, points, summarize_peer(points, use_latest)))
            self.rows.sort(key=lambda row: (row[0] in self.excluded, row[3][0] is None, -(row[3][0] or 0), row[1]))
            self.refresh_summary()
            period_keys = sorted(periods, key=lambda key: (periods[key] is None, periods[key] or pd.Timestamp.min, key))
            labels = [periods[key].strftime("%Y-%m-%d") if periods[key] is not None else key for key in period_keys]
            headers = ["Include", "Peer", "Median", "Latest", "Latest period", "Usable periods", "Range", *labels]
            self.table.setColumnCount(len(headers))
            self.table.setHorizontalHeaderLabels(headers)
            self.table.setRowCount(len(self.rows))
            for row, (ticker, name, points, (_, typical, latest, count)) in enumerate(self.rows):
                check = QTableWidgetItem()
                check.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
                check.setData(Qt.ItemDataRole.UserRole, ticker)
                check.setCheckState(Qt.CheckState.Unchecked if ticker in self.excluded else Qt.CheckState.Checked)
                self.table.setItem(row, 0, check)
                lookup = {point.period: point for point in points}
                usable = [point.value for point in points if point.status == "Usable"]
                spread = f"{self.format_value(min(usable))} to {self.format_value(max(usable))}" if usable else "—"
                cells = [f"{name} ({ticker})", self.format_value(typical), self.display_point(latest),
                         latest.date.strftime("%Y-%m-%d") if latest else "—", str(count), spread]
                cells += [self.display_point(lookup.get(period)) for period in period_keys]
                for column, text in enumerate(cells, 1):
                    item = QTableWidgetItem(text)
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    self.table.setItem(row, column, item)
            self.table.setFixedHeight(44 + self.table.verticalHeader().defaultSectionSize() * min(len(self.rows), 12))
        finally:
            self.table.blockSignals(False)

    def refresh_summary(self):
        included = [row for row in self.rows if row[0] not in self.excluded]
        values = [row[3][0] for row in included if row[3][0] is not None]
        quartiles = summarize_group(values)
        low, center, high = map(self.format_value, quartiles)
        self.summary.setText(f"Peer median  {center}    |    Middle 50%  {low} to {high}    |    {len(values)} of {len(included)} included peers with usable values")
        self.chart.set_data(
            [(name, points, stats[1], stats[2]) for _, name, points, stats in included],
            quartiles, self.format_value, self.mode_selector.currentIndex() == 1,
        )

    def change_peer(self, item):
        if item.column() != 0:
            return
        ticker = item.data(Qt.ItemDataRole.UserRole)
        if item.checkState() == Qt.CheckState.Checked:
            self.excluded.discard(ticker)
        else:
            self.excluded.add(ticker)
        self.refresh_summary()

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export Observations", "peer_ratio_observations.csv", "CSV (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["Ticker", "Company", "Section", "Metric", "Period", "Raw value", "Status", "Included"])
                section, metric = self.metric_selector.currentData()
                for ticker, name, points, _ in self.rows:
                    if not points:
                        writer.writerow([ticker, name, section, metric, "", "", "No observations", ticker not in self.excluded])
                    for point in points:
                        writer.writerow([ticker, name, section, metric, point.period, point.value, point.status, ticker not in self.excluded])
        except OSError as error:
            QMessageBox.critical(self, "Export Observations", str(error))
