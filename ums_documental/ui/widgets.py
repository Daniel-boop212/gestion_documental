from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .styles import COLORS, button_style, panel_style


class SegmentedControl(QFrame):
    """Control reutilizable para alternar entre dos o más vistas relacionadas."""

    currentChanged = pyqtSignal(str)

    def __init__(self, options, current=None, parent=None):
        super().__init__(parent)
        self._buttons = {}
        self._current = None
        self.setObjectName("SegmentedControl")
        self.setStyleSheet(
            "QFrame#SegmentedControl { background: #eaf2ff; border: 1px solid #cbdcf7; "
            "border-radius: 10px; padding: 3px; }"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(3)
        for key, label in options:
            button = QPushButton(label)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, option=key: self.set_current(option))
            layout.addWidget(button)
            self._buttons[key] = button
        self.set_current(current or options[0][0], emit=False)

    def set_current(self, key, emit=True):
        if key not in self._buttons:
            return
        changed = key != self._current
        self._current = key
        for option, button in self._buttons.items():
            selected = option == key
            button.setChecked(selected)
            button.setStyleSheet(
                "QPushButton { background: #2563eb; color: white; border: none; border-radius: 7px; "
                "padding: 8px 15px; font-weight: 700; }"
                if selected
                else "QPushButton { background: transparent; color: #475569; border: none; border-radius: 7px; "
                "padding: 8px 15px; font-weight: 700; } QPushButton:hover { background: #dbeafe; color: #1d4ed8; }"
            )
        if emit and changed:
            self.currentChanged.emit(key)

    def current(self):
        return self._current


def page_header(title, subtitle):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(3)
    title_label = QLabel(title)
    title_label.setStyleSheet("font-size: 26px; font-weight: 700; color: #0f172a;")
    subtitle_label = QLabel(subtitle)
    subtitle_label.setStyleSheet("color: #64748b;")
    layout.addWidget(title_label)
    layout.addWidget(subtitle_label)
    return widget


def panel(parent=None, border_color=None):
    widget = QFrame(parent)
    widget.setStyleSheet(panel_style(border_color or COLORS["line"]))
    return widget


def action_button(text, color="blue", parent=None):
    button = QPushButton(text, parent)
    button.setStyleSheet(button_style(COLORS.get(color, color)))
    return button


def stat_card(label, value, color, parent=None):
    card = panel(parent, COLORS.get(color, color))
    layout = QVBoxLayout(card)
    layout.setContentsMargins(16, 13, 16, 13)
    layout.setSpacing(4)
    label_widget = QLabel(label)
    label_widget.setStyleSheet("color: #64748b; font-weight: 700;")
    value_widget = QLabel(str(value))
    value_widget.setStyleSheet(f"color: {COLORS.get(color, color)}; font-size: 27px; font-weight: 700;")
    layout.addWidget(label_widget)
    layout.addWidget(value_widget)
    return card


def section_label(text):
    label = QLabel(text)
    label.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
    return label


def field_label(text):
    label = QLabel(text)
    label.setStyleSheet("font-weight: 700; color: #334155;")
    return label


def open_external(path):
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QDesktopServices

    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


def configure_scroll_area(scroll: QScrollArea, content: QWidget):
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setStyleSheet("QScrollArea { background: #f8fafc; border: none; } QScrollArea > QWidget > QWidget { background: #f8fafc; }")
    content.setStyleSheet("background: #f8fafc;")
