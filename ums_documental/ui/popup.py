from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from .styles import button_style, ghost_button_style, COLORS


class DetailPopup(QDialog):
    """Ventana compacta reutilizable para consultar fichas sin salir del listado."""

    def __init__(self, parent, title, subtitle=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(560, 420)
        self.resize(720, 560)
        self.setStyleSheet("QDialog { background: #f8fafc; }")
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(22, 20, 22, 18)
        self.root.setSpacing(12)
        heading = QLabel(title)
        heading.setWordWrap(True)
        heading.setStyleSheet("font-size: 21px; font-weight: 700; color: #0f172a;")
        self.root.addWidget(heading)
        if subtitle:
            hint = QLabel(subtitle)
            hint.setWordWrap(True)
            hint.setStyleSheet("color: #64748b;")
            self.root.addWidget(hint)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")
        content_widget = QWidget()
        self.content = QVBoxLayout(content_widget)
        self.content.setSpacing(10)
        self.content.addStretch()
        scroll.setWidget(content_widget)
        self.root.addWidget(scroll, 1)
        self.secondary_actions = QHBoxLayout()
        self.actions = QHBoxLayout()
        self.actions.addStretch()
        self.root.addLayout(self.secondary_actions)
        self.root.addLayout(self.actions)

    def add_section(self, title, fields):
        self._insert_content(self._section_card(title, fields))

    def add_section_grid(self, sections, columns=2):
        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        for column in range(columns):
            grid.setColumnStretch(column, 1)
        for index, (title, fields) in enumerate(sections):
            grid.addWidget(self._section_card(title, fields), index // columns, index % columns)
        self._insert_content(grid_widget)

    def add_stat_cards(self, stats):
        strip = QFrame()
        strip.setStyleSheet("background: transparent; border: none;")
        row = QHBoxLayout(strip)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        for label, value, color, background in stats:
            card = QFrame()
            card.setStyleSheet(f"background: {background}; border: 1px solid {color}; border-radius: 11px;")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 10, 12, 10)
            card_layout.setSpacing(2)
            amount = QLabel(str(value))
            amount.setAlignment(Qt.AlignmentFlag.AlignCenter)
            amount.setStyleSheet(f"font-size: 23px; font-weight: 800; color: {color}; border: none; background: transparent;")
            name = QLabel(label)
            name.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name.setStyleSheet("font-size: 11px; font-weight: 700; color: #475569; border: none; background: transparent;")
            card_layout.addWidget(amount)
            card_layout.addWidget(name)
            row.addWidget(card, 1)
        self._insert_content(strip)

    def _section_card(self, title, fields):
        card = QFrame()
        card.setStyleSheet("background: white; border: 1px solid #e2e8f0; border-radius: 12px;")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(8)
        heading = QLabel(title)
        heading.setStyleSheet("font-size: 14px; font-weight: 700; color: #334155; border: none; background: transparent;")
        layout.addWidget(heading)
        for label, value in fields:
            row = QWidget()
            row.setStyleSheet("background: transparent; border: none;")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(10)
            key = QLabel(label)
            key.setMinimumWidth(112)
            key.setStyleSheet("color: #64748b; font-weight: 600; border: none; background: transparent;")
            text = QLabel(str(value) if value not in (None, "") else "—")
            text.setWordWrap(True)
            text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            text.setToolTip(str(value) if value not in (None, "") else "")
            text.setStyleSheet("color: #0f172a; border: none; background: transparent;")
            row_layout.addWidget(key)
            row_layout.addWidget(text, 1)
            layout.addWidget(row)
        return card

    def _insert_content(self, widget):
        self.content.insertWidget(max(0, self.content.count() - 1), widget)

    def add_action(self, text, callback, primary=False, enabled=True, group="main"):
        button = QPushButton(text)
        button.setMinimumHeight(36)
        button.setEnabled(enabled)
        button.setStyleSheet(button_style(COLORS["blue"]) if primary else ghost_button_style())
        button.clicked.connect(callback)
        actions = self.secondary_actions if group == "secondary" else self.actions
        if group == "secondary" and actions.count() == 0:
            actions.addStretch()
        actions.insertWidget(max(0, actions.count() - 1), button)
        return button

    def add_close(self, text="Cerrar"):
        self.add_action(text, self.accept)
