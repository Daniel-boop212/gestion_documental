from pathlib import Path

from PyQt6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import auth
from ..actas import ACTA_APPROVAL, ACTA_LABELS, ACTA_SOCIALIZATION, acta_from_document
from ..ui.date_widgets import OptionalDateField
from ..ui.styles import COLORS, button_style, ghost_button_style, panel_style
from ..ui.widgets import field_label, open_external


class ActaTabs(QTabWidget):
    def __init__(self, parent, store, session):
        super().__init__(parent)
        self.store = store
        self.session = session
        self.document = None
        self.forms = {}
        self.addTab(self._build_form(ACTA_APPROVAL), "Acta aprobacion")
        self.addTab(self._build_form(ACTA_SOCIALIZATION), "Acta socializacion")
        self.set_document(None)

    def _build_form(self, kind):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        heading = QLabel()
        heading.setStyleSheet("font-size: 18px; font-weight: 700;")
        subtitle = QLabel()
        subtitle.setStyleSheet("color: #64748b;")
        layout.addWidget(heading)
        layout.addWidget(subtitle)
        panel = QWidget()
        panel.setStyleSheet(panel_style())
        form = QFormLayout(panel)
        form.setContentsMargins(18, 18, 18, 18)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)
        date = OptionalDateField()
        approval = QLineEdit()
        implementation = QLineEdit()
        signature_name = QLineEdit()
        signature_name.setReadOnly(True)
        signature_row = QWidget()
        signature_layout = QHBoxLayout(signature_row)
        signature_layout.setContentsMargins(0, 0, 0, 0)
        signature_layout.addWidget(signature_name, 1)
        choose_signature = QPushButton("Buscar imagen")
        choose_signature.setStyleSheet(button_style(COLORS["slate"], "#475569"))
        signature_layout.addWidget(choose_signature)
        observations = QTextEdit()
        observations.setMinimumHeight(130)
        pdf_name = QLineEdit()
        pdf_name.setReadOnly(True)
        pdf_row = QWidget()
        pdf_layout = QHBoxLayout(pdf_row)
        pdf_layout.setContentsMargins(0, 0, 0, 0)
        pdf_layout.addWidget(pdf_name, 1)
        open_pdf = QPushButton("Abrir")
        open_pdf.setStyleSheet(ghost_button_style())
        pdf_layout.addWidget(open_pdf)
        form.addRow(field_label("Fecha"), date)
        responsible_label = "Responsable" if kind == ACTA_SOCIALIZATION else "Responsable de aprobación"
        form.addRow(field_label(responsible_label), approval)
        form.addRow(field_label("Responsable de implementacion"), implementation)
        form.addRow(field_label("Firma del responsable"), signature_row)
        form.addRow(field_label("Observaciones"), observations)
        form.addRow(field_label("PDF exportado"), pdf_row)
        layout.addWidget(panel)
        actions = QHBoxLayout()
        actions.addStretch()
        export = QPushButton("Exportar PDF")
        export.setStyleSheet(button_style(COLORS["green"], "#15803d"))
        save = QPushButton("Guardar acta")
        save.setStyleSheet(button_style(COLORS["blue"]))
        actions.addWidget(export)
        actions.addWidget(save)
        layout.addLayout(actions)
        self.forms[kind] = {
            "page": page, "heading": heading, "subtitle": subtitle, "date": date,
            "approval": approval, "implementation": implementation, "signature": signature_name,
            "observations": observations, "pdf_name": pdf_name, "signature_source": "",
            "choose": choose_signature, "open": open_pdf, "save": save, "export": export,
        }
        choose_signature.clicked.connect(lambda: self._pick_signature(kind))
        save.clicked.connect(lambda: self._save(kind, True))
        export.clicked.connect(lambda: self._export(kind))
        open_pdf.clicked.connect(lambda: self._open_pdf(kind))
        save.setToolTip("Conserva los campos y la firma dentro de la aplicación. No genera un PDF ni envía correos.")
        export.setToolTip("Guarda los cambios y genera o actualiza el PDF oficial del acta.")
        return page

    def set_document(self, document):
        self.document = document
        for kind, controls in self.forms.items():
            can_edit = bool(document and auth.can_edit(self.session))
            if not document:
                controls["heading"].setText("Selecciona un documento")
                controls["subtitle"].setText("Selecciona un documento desde la pestaña Documentos.")
                controls["date"].set_date_text("")
                for key in ("approval", "implementation", "signature", "pdf_name"):
                    controls[key].setText("")
                controls["observations"].setPlainText("")
            else:
                acta = acta_from_document(document, kind)
                controls["heading"].setText(f"{ACTA_LABELS[kind]} - {document['code']}")
                controls["subtitle"].setText(document.get("name", ""))
                controls["date"].set_date_text(acta.get("date", ""))
                controls["approval"].setText(acta.get("approval_responsible", ""))
                controls["implementation"].setText(acta.get("implementation_responsible", "") or document.get("responsible", ""))
                controls["signature"].setText(acta.get("signature_name", ""))
                controls["pdf_name"].setText(acta.get("pdf_name", ""))
                controls["observations"].setPlainText(acta.get("observations", ""))
                controls["signature_source"] = ""
            for key in ("approval", "implementation", "observations"):
                controls[key].setReadOnly(not can_edit)
            controls["date"].setReadOnly(not can_edit)
            controls["choose"].setEnabled(can_edit)
            controls["save"].setEnabled(can_edit)
            controls["export"].setEnabled(can_edit)
            existing = acta_from_document(document, kind).get("pdf_path", "") if document else ""
            controls["open"].setEnabled(bool(existing and Path(existing).exists()))

    def _pick_signature(self, kind):
        source, _ = QFileDialog.getOpenFileName(self, "Seleccionar firma", "", "Imagenes (*.png *.jpg *.jpeg)")
        if source:
            self.forms[kind]["signature_source"] = source
            self.forms[kind]["signature"].setText(Path(source).name)

    def _payload(self, kind):
        controls = self.forms[kind]
        return {
            "date": controls["date"].date_text(),
            "approval_responsible": controls["approval"].text().strip(),
            "implementation_responsible": controls["implementation"].text().strip(),
            "observations": controls["observations"].toPlainText().strip(),
        }

    def _save(self, kind, notify):
        if not self.document:
            return None
        try:
            saved = self.store.save_acta(self.document["id"], kind, self._payload(kind), self.forms[kind]["signature_source"] or None)
        except ValueError as error:
            QMessageBox.critical(self, "No se pudo guardar", str(error))
            return None
        self.set_document(saved)
        if notify:
            QMessageBox.information(self, "Acta guardada", f"{ACTA_LABELS[kind]} guardada correctamente.")
        return saved

    def _export(self, kind):
        saved = self._save(kind, False)
        if not saved:
            return
        try:
            path = self.store.export_acta(saved["id"], kind)
        except Exception as error:
            QMessageBox.critical(self, "No se pudo exportar", str(error))
            return
        self.set_document(self.store.get_document(saved["id"]))
        QMessageBox.information(self, "PDF exportado", f"El PDF quedo guardado en:\n{path}")

    def _open_pdf(self, kind):
        if not self.document:
            return
        acta = acta_from_document(self.document, kind)
        path = acta.get("pdf_path", "")
        if path and Path(path).exists():
            open_external(path)
