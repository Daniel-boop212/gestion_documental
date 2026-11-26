from PyQt6.QtWidgets import QApplication


COLORS = {
    "blue": "#2563eb",
    "blue_dark": "#1d4ed8",
    "green": "#16a34a",
    "orange": "#d97706",
    "red": "#dc2626",
    "purple": "#7c3aed",
    "slate": "#64748b",
    "text": "#0f172a",
    "muted": "#64748b",
    "line": "#e2e8f0",
    "page": "#f8fafc",
    "panel": "#ffffff",
}


APP_STYLE = """
QMainWindow, QDialog, QStackedWidget { background: #f8fafc; }
QWidget { color: #0f172a; font-family: 'Segoe UI'; font-size: 13px; }
QLabel { color: #0f172a; }
QLineEdit, QComboBox, QDateEdit, QTextEdit, QTableWidget {
    background: #ffffff; color: #0f172a; border: 1px solid #e2e8f0;
    border-radius: 8px; padding: 8px 10px;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus {
    border: 2px solid #2563eb; padding: 7px 9px;
}
QPushButton, QToolButton {
    background: #2563eb; color: #ffffff; border: none; border-radius: 8px;
    padding: 9px 14px; font-weight: 700;
}
QPushButton:hover, QToolButton:hover { background: #1d4ed8; }
QPushButton:disabled { background: #cbd5e1; color: #64748b; }
QTableWidget { gridline-color: #f1f5f9; selection-background-color: #dbeafe; selection-color: #0f172a; }
QTableWidget::item { padding: 8px; border-bottom: 1px solid #f1f5f9; }
QTableWidget::item:selected,
QTableWidget::item:selected:!active {
    background: #dbeafe;
    color: #0f172a;
    border-top: 1px solid #93c5fd;
    border-bottom: 1px solid #93c5fd;
}
QHeaderView::section {
    background: #f8fafc; color: #64748b; border: none;
    border-bottom: 1px solid #e2e8f0; padding: 11px; font-weight: 700;
}
QTabWidget::pane { border: none; background: transparent; }
QTabBar::tab { background: transparent; color: #64748b; padding: 9px 14px; margin-right: 4px; border-radius: 8px; }
QTabBar::tab:selected { background: #dbeafe; color: #1d4ed8; font-weight: 700; }
QScrollArea { border: none; background: #f8fafc; }
QScrollArea > QWidget > QWidget { background: #f8fafc; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 4px; }
QScrollBar::handle:vertical { background: #cbd5e1; border-radius: 5px; min-height: 30px; }
QToolTip {
    background: #ffffff; color: #0f172a; border: 1px solid #94a3b8;
    border-radius: 7px; padding: 7px 10px; font-size: 12px;
}
"""

CALENDAR_STYLE = """
QCalendarWidget { background: #ffffff; color: #0f172a; border: 1px solid #e2e8f0; }
QCalendarWidget QToolButton { background: #f8fafc; color: #0f172a; border: 1px solid #e2e8f0; border-radius: 6px; padding: 5px 8px; }
QCalendarWidget QAbstractItemView { selection-background-color: #dbeafe; selection-color: #1d4ed8; }
"""


def apply_theme(app: QApplication):
    app.setStyleSheet(APP_STYLE + CALENDAR_STYLE)


def button_style(color: str, hover: str = "#1d4ed8") -> str:
    return f"""
    QPushButton {{ background: {color}; color: white; border: none; border-radius: 8px; padding: 9px 14px; font-weight: 700; }}
    QPushButton:hover {{ background: {hover}; }}
    QPushButton:disabled {{ background: #cbd5e1; color: #64748b; }}
    """


def ghost_button_style() -> str:
    return """
    QPushButton { background: #f8fafc; color: #334155; border: 1px solid #e2e8f0; border-radius: 8px; padding: 9px 12px; font-weight: 700; }
    QPushButton:hover { background: #eff6ff; color: #1d4ed8; }
    """


def danger_button_style() -> str:
    return """
    QPushButton { background: #fff7f7; color: #dc2626; border: 1px solid #fecaca; border-radius: 8px; padding: 9px 12px; font-weight: 700; }
    QPushButton:hover { background: #fee2e2; }
    """


def panel_style(border_color: str = "#e2e8f0") -> str:
    return f"""
    QFrame {{ background: #ffffff; border: 1px solid {border_color}; border-radius: 12px; }}
    QFrame QLabel {{ background: transparent; border: none; }}
    """
