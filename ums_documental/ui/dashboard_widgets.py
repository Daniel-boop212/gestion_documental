from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget


class ChartCard(QWidget):
    def __init__(self, title, empty_text="Sin datos", parent=None):
        super().__init__(parent)
        self.title = title
        self.empty_text = empty_text
        self.data = {}
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_data(self, data):
        self.data = {key: value for key, value in data.items() if value}
        self.update()

    def _card(self, painter):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0.5, 0.5, self.width() - 1, self.height() - 1, 12, 12)
        painter.fillPath(path, QColor("#ffffff"))
        painter.setPen(QPen(QColor("#e2e8f0"), 1))
        painter.drawPath(path)
        painter.setPen(QColor("#0f172a"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(18, 32, self.title)

    def _empty(self, painter):
        painter.setPen(QColor("#94a3b8"))
        painter.setFont(QFont("Segoe UI", 10))
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.empty_text)


class BarChartCard(ChartCard):
    COLORS = ["#2563eb", "#16a34a", "#d97706", "#dc2626", "#7c3aed", "#0ea5e9", "#64748b"]

    def __init__(self, title, empty_text="Sin datos", parent=None):
        super().__init__(title, empty_text, parent)
        self.setMinimumHeight(300)

    def paintEvent(self, _event):
        painter = QPainter(self)
        self._card(painter)
        if not self.data:
            self._empty(painter)
            return
        items = sorted(self.data.items(), key=lambda item: item[1], reverse=True)
        max_value = max(value for _, value in items) or 1
        label_width, left, right, top = 230, 18, self.width() - 56, 58
        row_height = max(30, min(40, (self.height() - 68) // len(items)))
        label_font = QFont("Segoe UI", 9)
        value_font = QFont("Segoe UI", 9, QFont.Weight.Bold)
        for index, (label, value) in enumerate(items):
            y = top + index * row_height
            painter.setFont(label_font)
            painter.setPen(QColor("#334155"))
            visible = QFontMetrics(label_font).elidedText(str(label), Qt.TextElideMode.ElideRight, label_width - 8)
            painter.drawText(left, y + 16, visible)
            chart_left = left + label_width
            width = max(8, int((right - chart_left) * value / max_value))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#f1f5f9"))
            painter.drawRoundedRect(chart_left, y + 4, right - chart_left, 14, 7, 7)
            painter.setBrush(QColor(self.COLORS[index % len(self.COLORS)]))
            painter.drawRoundedRect(chart_left, y + 4, width, 14, 7, 7)
            painter.setPen(QColor("#0f172a"))
            painter.setFont(value_font)
            painter.drawText(right + 8, y + 16, str(value))


class PieChartCard(ChartCard):
    COLORS = ["#2563eb", "#16a34a", "#d97706", "#dc2626", "#7c3aed", "#0ea5e9", "#14b8a6", "#ec4899"]

    def __init__(self, title, empty_text="Sin datos", parent=None):
        super().__init__(title, empty_text, parent)
        self.setMinimumHeight(320)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._card(painter)
        if not self.data:
            self._empty(painter)
            return
        items = sorted(self.data.items(), key=lambda item: item[1], reverse=True)
        total = sum(value for _, value in items)
        size = min(230, self.height() - 74, int(self.width() * 0.34))
        x, y = 24, max(52, (self.height() - size) // 2)
        start = 90 * 16
        for index, (_label, value) in enumerate(items):
            span = int(-360 * 16 * value / total)
            painter.setPen(QPen(QColor("#ffffff"), 1))
            painter.setBrush(QColor(self.COLORS[index % len(self.COLORS)]))
            painter.drawPie(x, y, size, size, start, span)
            start += span
        painter.setFont(QFont("Segoe UI", 9))
        legend_x = x + size + 30
        for index, (label, value) in enumerate(items):
            row_y = 62 + index * 27
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(self.COLORS[index % len(self.COLORS)]))
            painter.drawRoundedRect(legend_x, row_y, 13, 13, 3, 3)
            painter.setPen(QColor("#334155"))
            painter.drawText(legend_x + 22, row_y + 11, f"{label}  ·  {value}")
