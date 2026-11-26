from pathlib import Path

from PyQt6.QtWidgets import (
    QFileDialog,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..actas import ACTA_APPROVAL, ACTA_LABELS, ACTA_SOCIALIZATION, acta_from_document
from ..ui.date_widgets import OptionalDateField
from ..ui.styles import COLORS, button_style, ghost_button_style, panel_style
from ..ui.widgets import field_label, section_label


class ActaDialog(QDialog):
    """Editor de una sola acta, siempre vinculada a un documento existente."""

    def __init__(self, parent, store, document, kind):
        super().__init__(parent)
        self.store = store
        self.document = document
        self.kind = kind
        self.acta = acta_from_document(document, kind)
        self.signature_source = ""
        self.saved_document = None
        exists = kind in (document.get("actas") or {})
        self.setWindowTitle(f"{'Editar' if exists else 'Crear'} {ACTA_LABELS[kind]}")
        self.resize(680, 570)
        self.setMinimumSize(600, 500)
        self._build(exists)

    def _build(self, exists):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)
        layout.addWidget(section_label(f"{'Editar' if exists else 'Crear'} {ACTA_LABELS[self.kind]}"))

        subtitle = QLineEdit(f"{self.document.get('code', '')} — {self.document.get('name', '')}")
        subtitle.setReadOnly(True)
        layout.addWidget(subtitle)

        card = QWidget()
        card.setStyleSheet(panel_style())
        form = QFormLayout(card)
        form.setContentsMargins(18, 18, 18, 18)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(11)

        self.date = OptionalDateField()
        self.date.set_date_text(self.acta.get("date", ""))
        self.responsible = QLineEdit(self.acta.get("approval_responsible", ""))
        self.implementation = QLineEdit(
            self.acta.get("implementation_responsible", "") or self.document.get("responsible", "")
        )
        self.signature = QLineEdit(self.acta.get("signature_name", ""))
        self.signature.setReadOnly(True)
        signature_row = QWidget()
        signature_layout = QHBoxLayout(signature_row)
        signature_layout.setContentsMargins(0, 0, 0, 0)
        signature_layout.setSpacing(8)
        signature_layout.addWidget(self.signature, 1)
        choose = QPushButton("Buscar imagen")
        choose.setStyleSheet(button_style(COLORS["slate"], "#475569"))
        choose.clicked.connect(self._pick_signature)
        signature_layout.addWidget(choose)
        self.observations = QTextEdit(self.acta.get("observations", ""))
        self.observations.setMinimumHeight(140)

        responsible_label = "Responsable" if self.kind == ACTA_SOCIALIZATION else "Responsable de aprobación"
        form.addRow(field_label("Fecha"), self.date)
        form.addRow(field_label(responsible_label), self.responsible)
        form.addRow(field_label("Responsable de implementación"), self.implementation)
        form.addRow(field_label("Firma del responsable"), signature_row)
        form.addRow(field_label("Observaciones"), self.observations)
        layout.addWidget(card, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setStyleSheet(ghost_button_style())
        cancel.clicked.connect(self.reject)
        save = QPushButton("Guardar y generar PDF")
        save.setStyleSheet(button_style(COLORS["blue"]))
        save.setToolTip("Guarda el acta en el documento y genera o actualiza automáticamente su PDF.")
        save.clicked.connect(self._save)
        actions.addWidget(cancel)
        actions.addWidget(save)
        layout.addLayout(actions)

    def _pick_signature(self):
        source, _ = QFileDialog.getOpenFileName(self, "Seleccionar firma", "", "Imágenes (*.png *.jpg *.jpeg)")
        if source:
            self.signature_source = source
            self.signature.setText(Path(source).name)

    def _save(self):
        payload = {
            "date": self.date.date_text(),
            "approval_responsible": self.responsible.text().strip(),
            "implementation_responsible": self.implementation.text().strip(),
            "observations": self.observations.toPlainText().strip(),
        }
        try:
            saved = self.store.save_acta(self.document["id"], self.kind, payload, self.signature_source or None)
            self.store.export_acta(saved["id"], self.kind)
            self.saved_document = self.store.get_document(saved["id"])
        except Exception as error:
            QMessageBox.critical(self, "No se pudo guardar el acta", str(error))
            return
        self.accept()
