from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..catalogs import DOCUMENT_TYPES, document_type_label, service_label
from ..ui.date_widgets import OptionalDateField
from ..ui.styles import COLORS, button_style, ghost_button_style
from ..ui.widgets import configure_scroll_area, field_label, section_label


class DocumentDialog(QDialog):
    def __init__(self, parent, store, document=None):
        super().__init__(parent)
        self.store = store
        self.document = document or {}
        self.pdf_source = ""
        self.saved_document = None
        self.setWindowTitle("Editar documento" if document else "Nuevo documento")
        self.resize(780, 720)
        self.setMinimumSize(690, 580)
        self.setStyleSheet("QDialog { background: #f8fafc; }")
        self._build()
        self._refresh_code()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = section_label("Editar documento" if self.document else "Nuevo documento")
        title.setStyleSheet("font-size: 23px; font-weight: 700;")
        root.addWidget(title)

        scroll = QScrollArea(self)
        content = QWidget()
        configure_scroll_area(scroll, content)
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 4, 12, 4)
        layout.setSpacing(14)
        root.addWidget(scroll, 1)

        layout.addWidget(section_label("Identificacion"))
        identification = QFormLayout()
        identification.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        identification.setHorizontalSpacing(18)
        identification.setVerticalSpacing(10)
        self.service_combo = QComboBox()
        services = self.store.all_services()
        self.service_combo.addItems([service_label(service) for service in services])
        self.type_combo = QComboBox()
        self.type_combo.addItems([document_type_label(item) for item in DOCUMENT_TYPES])
        self.code_edit = QLineEdit()
        self.code_edit.setReadOnly(True)
        self.name_edit = QLineEdit(self.document.get("name", ""))
        self.pdf_edit = QLineEdit(self.store.document_file_name(self.document))
        self.pdf_edit.setReadOnly(True)
        pdf_row = QWidget()
        pdf_layout = QHBoxLayout(pdf_row)
        pdf_layout.setContentsMargins(0, 0, 0, 0)
        pdf_layout.setSpacing(8)
        pdf_layout.addWidget(self.pdf_edit, 1)
        pick_pdf = QPushButton("Buscar PDF")
        pick_pdf.setStyleSheet(button_style(COLORS["slate"], "#475569"))
        pick_pdf.clicked.connect(self._pick_pdf)
        pdf_layout.addWidget(pick_pdf)
        identification.addRow(field_label("Servicio"), self.service_combo)
        identification.addRow(field_label("Tipo de documento"), self.type_combo)
        identification.addRow(field_label("Codigo del documento"), self.code_edit)
        identification.addRow(field_label("Nombre del documento"), self.name_edit)
        identification.addRow(field_label("Adjuntar PDF"), pdf_row)
        layout.addLayout(identification)

        layout.addWidget(section_label("Fechas de control"))
        dates = QFormLayout()
        dates.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        dates.setHorizontalSpacing(18)
        dates.setVerticalSpacing(10)
        self.date_fields = {}
        for key, label in [
            ("elaboration_date", "Fecha de elaboración"),
            ("review_date", "Fecha de última revisión"),
            ("approval_date", "Fecha de última actualización"),
            ("next_update_date", "Fecha de próxima actualización"),
        ]:
            field = OptionalDateField()
            field.set_date_text(self.document.get(key, ""))
            self.date_fields[key] = field
            dates.addRow(field_label(label), field)
        layout.addLayout(dates)

        layout.addWidget(section_label("Implementacion"))
        status = QFormLayout()
        status.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        status.setHorizontalSpacing(18)
        status.setVerticalSpacing(10)
        self.responsible_edit = QLineEdit(self.document.get("responsible", ""))
        status.addRow(field_label("Responsable de implementacion"), self.responsible_edit)
        layout.addLayout(status)

        self.service_combo.currentIndexChanged.connect(self._refresh_code)
        self.type_combo.currentIndexChanged.connect(self._refresh_code)
        self._set_combo_value(self.service_combo, self.document.get("service_code", services[0]["code"] if services else ""))
        self._set_combo_value(self.type_combo, self.document.get("document_type_code", DOCUMENT_TYPES[0]["code"]))

        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setStyleSheet(ghost_button_style())
        cancel.clicked.connect(self.reject)
        save = QPushButton("Guardar")
        save.setStyleSheet(button_style(COLORS["blue"]))
        save.clicked.connect(self._save)
        actions.addWidget(cancel)
        actions.addWidget(save)
        root.addLayout(actions)

    def _set_combo_value(self, combo, code):
        for index in range(combo.count()):
            if combo.itemText(index).split(" - ", 1)[0] == code:
                combo.setCurrentIndex(index)
                return

    def _pick_pdf(self):
        source, _ = QFileDialog.getOpenFileName(self, "Seleccionar PDF", "", "Archivos PDF (*.pdf)")
        if source:
            self.pdf_source = source
            self.pdf_edit.setText(Path(source).name)

    def _refresh_code(self):
        service_code = self.service_combo.currentText().split(" - ", 1)[0]
        type_code = self.type_combo.currentText().split(" - ", 1)[0]
        self.code_edit.setText(self.store.preview_code(service_code, type_code, self.document or None))

    def _save(self):
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "Dato obligatorio", "El nombre del documento es obligatorio.")
            return
        if not self.document and not self.pdf_source:
            QMessageBox.warning(self, "PDF obligatorio", "Debes adjuntar un archivo PDF para crear el documento.")
            return
        payload = {
            "id": self.document.get("id", ""),
            "service_code": self.service_combo.currentText().split(" - ", 1)[0],
            "document_type_code": self.type_combo.currentText().split(" - ", 1)[0],
            "name": name,
            "elaboration_date": self.date_fields["elaboration_date"].date_text(),
            "review_date": self.date_fields["review_date"].date_text(),
            "approval_date": self.date_fields["approval_date"].date_text(),
            "responsible": self.responsible_edit.text().strip(),
            "next_update_date": self.date_fields["next_update_date"].date_text(),
        }
        try:
            self.saved_document = self.store.save_document(payload, pdf_source=self.pdf_source or None)
        except ValueError as error:
            QMessageBox.critical(self, "No se pudo guardar", str(error))
            return
        self.accept()
