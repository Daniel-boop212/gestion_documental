from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QDateEdit, QHBoxLayout, QToolButton, QWidget


NO_DATE = QDate(1900, 1, 1)
DATE_FORMAT = "yyyy-MM-dd"


class OptionalDateField(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.editor = QDateEdit(self)
        self.editor.setCalendarPopup(True)
        self.editor.setMinimumDate(NO_DATE)
        self.editor.setSpecialValueText("Sin fecha")
        self.editor.setDisplayFormat(DATE_FORMAT)
        self.editor.setDate(NO_DATE)

        self.clear_button = QToolButton(self)
        self.clear_button.setText("Limpiar")
        self.clear_button.setToolTip("Dejar la fecha vacía")
        self.clear_button.clicked.connect(lambda: self.editor.setDate(NO_DATE))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self.editor, 1)
        layout.addWidget(self.clear_button)

    def set_date_text(self, value):
        parsed = QDate.fromString(str(value or ""), DATE_FORMAT)
        self.editor.setDate(parsed if parsed.isValid() else NO_DATE)

    def date_text(self):
        return "" if self.editor.date() == NO_DATE else self.editor.date().toString(DATE_FORMAT)

    def setReadOnly(self, read_only):
        self.editor.setReadOnly(read_only)
        self.clear_button.setDisabled(read_only)
