from pathlib import Path

from PyQt6.QtCore import QSize, QTimer, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import auth
from ..actas import ACTA_APPROVAL, acta_from_document
from ..catalogs import DOCUMENT_TYPES, document_type_label, service_label
from ..forms.acta_dialog import ActaDialog
from ..forms.document_dialog import DocumentDialog
from ..forms.pdf_reader import PDFReader
from ..forms.share_readers_dialog import ShareReadersDialog
from ..ui.dialogs import confirm
from ..ui.popup import DetailPopup
from ..ui.widgets import action_button, open_external, page_header, panel


class DocumentsView(QWidget):
    """Listado documental con ficha emergente para consultar documento y acta."""

    def __init__(self, parent, store, session):
        super().__init__(parent)
        self.setObjectName("DocumentsPage")
        self.setStyleSheet("QWidget#DocumentsPage { background: #f8fafc; }")
        self.store = store
        self.session = session
        self.can_edit = auth.can_edit(session)
        self.selected_id = None
        self._action_rows = {}
        self._build()
        self.refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)
        root.addWidget(page_header("Gestión documental", "Documentos compartidos por servicio y seguimiento individual de lectura."))

        toolbar = QHBoxLayout()
        if self.can_edit:
            add = action_button("Agregar", "blue")
            add.clicked.connect(self.add_document)
            toolbar.addWidget(add)

        filters = panel()
        filters_layout = QHBoxLayout(filters)
        filters_layout.setContentsMargins(14, 14, 14, 14)
        self.service_filter = QComboBox()
        self.service_filter.addItem("Todos")
        self.service_filter.addItems([service_label(service) for service in self.store.all_services()])
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos")
        self.type_filter.addItems([document_type_label(item) for item in DOCUMENT_TYPES])
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por código, nombre o responsable...")
        if not self.can_edit:
            service = next((item for item in self.store.all_services() if item["code"] == self.session["service_code"]), None)
            self.service_filter.setCurrentText(service_label(service))
            self.service_filter.setDisabled(True)
        filters_layout.addWidget(self.service_filter, 2)
        filters_layout.addWidget(self.search, 3)
        filters_layout.addWidget(self.type_filter, 2)
        toolbar.addWidget(filters, 1)
        root.addLayout(toolbar)

        frame = panel()
        table_layout = QVBoxLayout(frame)
        table_layout.setContentsMargins(8, 8, 8, 8)
        self.empty_state = QWidget()
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setContentsMargins(24, 30, 24, 30)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_message = QLabel()
        self.empty_message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_message.setStyleSheet("font-size: 16px; font-weight: 700; color: #475569;")
        self.empty_action = action_button("Agregar primer documento", "blue")
        self.empty_action.clicked.connect(self.add_document)
        empty_layout.addWidget(self.empty_message)
        empty_layout.addWidget(self.empty_action, alignment=Qt.AlignmentFlag.AlignCenter)
        table_layout.addWidget(self.empty_state)
        reading_column = "Personas que lo vieron" if self.can_edit else "Tu lectura"
        columns = ["Código", "Documento", "Servicio", "Tipo", reading_column, "Estado"]
        if self.can_edit:
            columns.append("Acciones")
        self.table = QTableWidget(0, len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setToolTip("Doble clic en un documento para ver su ficha y acta de aprobación.")
        self.table.setStyleSheet(
            "QTableWidget { alternate-background-color: #f8fbff; } "
            "QTableWidget::item:selected, QTableWidget::item:selected:!active { "
            "background: #dbeafe; color: #0f172a; border-top: 1px solid #93c5fd; border-bottom: 1px solid #93c5fd; }"
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(39)
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 175)
        self.table.setColumnWidth(2, 118)
        self.table.setColumnWidth(3, 90)
        self.table.setColumnWidth(4, 150)
        self.table.setColumnWidth(5, 210)
        if self.can_edit:
            self.table.setColumnWidth(6, 180)
        self.table.itemSelectionChanged.connect(self._selected)
        self.table.itemDoubleClicked.connect(self._open_selected_file)
        table_layout.addWidget(self.table)
        root.addWidget(frame, 1)

        self.service_filter.currentIndexChanged.connect(self.refresh)
        self.type_filter.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)

    def filtered_documents(self):
        service = self._code(self.service_filter.currentText())
        doc_type = self._code(self.type_filter.currentText())
        query = self.search.text().strip().lower()
        documents = []
        for document in self.store.all_documents():
            if not auth.can_view_document(self.session, document):
                continue
            if service and document.get("service_code") != service:
                user_id = self.session.get("user", {}).get("id")
                if self.can_edit or user_id not in (document.get("shared_user_ids") or []):
                    continue
            if doc_type and document.get("document_type_code") != doc_type:
                continue
            haystack = " ".join(str(document.get(key, "")) for key in ("code", "name", "responsible", "service_code", "document_type_code")).lower()
            if not query or query in haystack:
                documents.append(document)
        return sorted(documents, key=lambda item: int(item.get("sequence", 0)), reverse=True)

    def refresh(self, *_args):
        documents = self.filtered_documents()
        self.reading_counts = {}
        self.user_readings = {}
        current_user_id = self.session.get("user", {}).get("id")
        for reading in self.store.all_readings():
            self.reading_counts.setdefault(reading.get("document_id"), set()).add(reading.get("user_id"))
            if not self.can_edit and reading.get("user_id") == current_user_id:
                self.user_readings.setdefault(reading.get("document_id"), reading)
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self._action_rows = {}
        for document in documents:
            self._add_document_row(document)
        self.table.blockSignals(False)
        all_documents = self.store.all_documents()
        if documents:
            self.empty_state.hide()
            self.table.show()
        else:
            self.table.hide()
            self.empty_state.show()
            if not all_documents:
                self.empty_message.setText("Aún no hay documentos en Gestión documental.")
                self.empty_action.setVisible(self.can_edit)
            elif self.can_edit:
                self.empty_message.setText("No hay documentos que coincidan con estos filtros.")
                self.empty_action.hide()
            else:
                self.empty_message.setText("Aún no hay documentos disponibles para tu servicio.")
                self.empty_action.hide()
        visible_ids = {document["id"] for document in documents}
        self.selected_id = self.selected_id if self.selected_id in visible_ids else (next(iter(visible_ids), None))
        if self.selected_id:
            self._select_document_row(self.selected_id)
        self._update_document_actions()

    def _add_document_row(self, document):
        row = self.table.rowCount()
        self.table.insertRow(row)
        if self.can_edit:
            reading_status = str(len(self.reading_counts.get(document["id"], set())))
        else:
            reading = self.user_readings.get(document["id"])
            if not reading:
                reading_status = "Pendiente"
            elif reading.get("accepted"):
                reading_status = "Visto · Aceptaste"
            else:
                reading_status = "Visto · No aceptaste"
        values = [
            document.get("code", ""),
            document.get("name", ""),
            next((service_label(item) for item in self.store.all_services() if item.get("code") == document.get("service_code")), document.get("service_code", "")),
            document.get("document_type_code", ""),
            reading_status,
            self._document_status(document),
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setData(Qt.ItemDataRole.UserRole, document["id"])
            if column == 4 and not self.can_edit:
                reading = self.user_readings.get(document["id"])
                if not reading:
                    item.setForeground(QColor("#b45309"))
                    item.setToolTip("Aún no has abierto este documento.")
                else:
                    item.setForeground(QColor("#15803d" if reading.get("accepted") else "#b91c1c"))
                    tooltip = f"Última lectura: {reading.get('closed_at', '').replace('T', ' ')}"
                    if reading.get("reason"):
                        tooltip += f"\nMotivo: {reading['reason']}"
                    item.setToolTip(tooltip)
            self.table.setItem(row, column, item)
        if self.can_edit:
            action_cell = self._document_action_cell(document["id"])
            self.table.setCellWidget(row, 6, action_cell)
            self._action_rows[document["id"]] = action_cell

    def _document_status(self, document):
        if not document.get("pdf_path"):
            return "PDF pendiente de migración" if document.get("word_path") else "Sin archivo PDF"
        approval_exists = ACTA_APPROVAL in (document.get("actas") or {})
        if not approval_exists:
            status = "Pendiente de aprobación"
        elif acta_from_document(document, ACTA_APPROVAL).get("pdf_path"):
            status = "Aprobado · PDF generado"
        else:
            status = "Aprobado"
        return status

    def _document_action_cell(self, document_id):
        cell = QWidget(self.table)
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for action, tooltip, color in (("edit", "Editar este documento", "#2563eb"), ("delete", "Eliminar este documento", "#dc2626")):
            button = QToolButton(cell)
            button.setToolTip(tooltip)
            button.setAccessibleName(tooltip)
            button.setIcon(self._action_icon(action, color))
            button.setIconSize(QSize(13, 13))
            button.setFixedSize(27, 27)
            hover = "#dbeafe" if action == "edit" else "#fee2e2"
            button.setStyleSheet(f"QToolButton {{ background: transparent; border: none; border-radius: 6px; padding: 0; }} QToolButton:hover {{ background: {hover}; }}")
            if action == "edit":
                button.clicked.connect(lambda _checked=False, item_id=document_id: self.edit_document(item_id))
            else:
                button.clicked.connect(lambda _checked=False, item_id=document_id: self.delete_document(item_id))
            layout.addWidget(button)
        return cell

    def _selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            self.selected_id = self.table.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
        QTimer.singleShot(0, self._update_document_actions)

    def _select_document_row(self, document_id):
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == document_id:
                self.table.selectRow(row)
                return

    def _update_document_actions(self):
        for document_id, action_cell in self._action_rows.items():
            action_cell.setVisible(document_id == self.selected_id)

    def _open_selected_file(self, item):
        first_cell = self.table.item(item.row(), 0)
        document_id = first_cell.data(Qt.ItemDataRole.UserRole)
        self.show_document_details(document_id)

    def show_document_details(self, document_id):
        document = self.store.get_document(document_id)
        if not document:
            return
        service = next((item for item in self.store.all_services() if item.get("code") == document.get("service_code")), None)
        acta_exists = ACTA_APPROVAL in (document.get("actas") or {})
        acta = acta_from_document(document, ACTA_APPROVAL)
        approval_status = "PDF generado" if acta.get("pdf_path") else ("Diligenciada" if acta_exists else "Pendiente")
        subtitle = " · ".join(part for part in (document.get("code", ""), service_label(service) if service else document.get("service_code", ""), document.get("document_type_code", "")) if part)
        popup = DetailPopup(self, document.get("name", "Documento"), subtitle)
        popup.setMinimumWidth(820)
        popup.resize(840, 590)
        summary = self.store.document_reading_summary(document) if self.can_edit else None
        if summary:
            popup.add_stat_cards([
                ("Aceptaron", len(summary["accepted"]), "#15803d", "#f0fdf4"),
                ("No aceptaron", len(summary["rejected"]), "#b91c1c", "#fef2f2"),
                ("Pendientes", len(summary["pending"]), "#b45309", "#fffbeb"),
            ])
        popup.add_section_grid([
            ("Documento", [
            ("Servicio", service_label(service) if service else document.get("service_code", "")),
            ("Tipo", document.get("document_type_code", "")),
            ("Fecha de elaboración", document.get("elaboration_date", "")),
            ("Última revisión", document.get("review_date", "")),
            ("Última actualización", document.get("approval_date", "")),
            ("Próxima actualización", document.get("next_update_date", "")),
            ("Responsable", document.get("responsible", "")),
            ]),
            ("Acta de aprobación", [
            ("Estado", approval_status),
            ("Fecha", acta.get("date", "")),
            ("Responsable de aprobación", acta.get("approval_responsible", "")),
            ("Responsable de implementación", acta.get("implementation_responsible", "")),
            ("Observaciones", self._short_text(acta.get("observations", ""))),
            ]),
        ])
        pdf_path = document.get("pdf_path", "")
        acta_pdf = acta.get("pdf_path", "")
        if self.can_edit:
            popup.add_action("Ver seguimiento", lambda: self.show_reading_status(document_id), group="secondary")
            popup.add_action("Elegir lectores", lambda: self._manage_readers_from_popup(popup, document_id), group="secondary")
            acta_action = "Editar acta de aprobación" if acta_exists else "Crear acta de aprobación"
            popup.add_action(acta_action, lambda: self._edit_acta_from_popup(popup, document_id), primary=not acta_exists, group="secondary")
        popup.add_action("Abrir documento", lambda: self._open_document_from_popup(document_id), primary=True, enabled=bool(pdf_path and Path(pdf_path).exists()))
        popup.add_action("Abrir acta", lambda: self._open_acta_from_popup(acta_pdf), enabled=bool(acta_pdf and Path(acta_pdf).exists()))
        popup.add_close()
        popup.exec()

    @staticmethod
    def _short_text(value, limit=180):
        value = (value or "").strip()
        return value if len(value) <= limit else value[:limit].rstrip() + "…"

    def show_reading_status(self, document_id):
        document = self.store.get_document(document_id)
        if not document:
            return
        summary = self.store.document_reading_summary(document)
        popup = DetailPopup(self, "Seguimiento de lectura", f"{document.get('code', '')} · {document.get('name', '')}")
        popup.add_stat_cards([
            ("Aceptaron", len(summary["accepted"]), "#15803d", "#f0fdf4"),
            ("No aceptaron", len(summary["rejected"]), "#b91c1c", "#fef2f2"),
            ("Pendientes", len(summary["pending"]), "#b45309", "#fffbeb"),
        ])
        accepted_fields = [("Persona", person["name"]) for person in summary["accepted"]] or [("", "Nadie ha aceptado todavía.")]
        rejected_fields = [(person["name"], person.get("reason") or "Sin motivo indicado") for person in summary["rejected"]] or [("", "No hay rechazos.")]
        pending_fields = [("Persona", person["name"]) for person in summary["pending"]] or [("", "No hay personas pendientes.")]
        popup.add_section_grid([("Aceptaron", accepted_fields), ("No aceptaron · motivo", rejected_fields)])
        popup.add_section("Pendientes de lectura y aceptación", pending_fields)
        popup.add_close()
        popup.exec()

    def _manage_readers_from_popup(self, popup, document_id):
        document = self.store.get_document(document_id)
        if not document:
            return
        dialog = ShareReadersDialog(self, self.store, document)
        if dialog.exec():
            try:
                self.store.set_document_readers(document_id, dialog.selected_user_ids)
            except ValueError as error:
                from ..ui.dialogs import error as show_error
                show_error(self, "No se pudo guardar", str(error))
                return
            self.refresh()
            popup.accept()
            QTimer.singleShot(0, lambda: self.show_document_details(document_id))

    def _edit_acta_from_popup(self, popup, document_id):
        document = self.store.get_document(document_id)
        if not document:
            return
        dialog = ActaDialog(self, self.store, document, ACTA_APPROVAL)
        if dialog.exec():
            self.selected_id = document_id
            self.refresh()
            popup.accept()
            QTimer.singleShot(0, lambda: self.show_document_details(document_id))

    def _open_document_from_popup(self, document_id):
        document = self.store.get_document(document_id)
        path = document.get("pdf_path", "") if document else ""
        if not path or not Path(path).exists():
            return
        PDFReader(self, path, document, self.store, self.session.get("user") if not self.can_edit else None).exec()
        self.refresh()

    @staticmethod
    def _open_acta_from_popup(path):
        if path and Path(path).exists():
            open_external(path)

    def add_document(self):
        dialog = DocumentDialog(self, self.store)
        if dialog.exec():
            self.selected_id = dialog.saved_document["id"]
            self.refresh()

    def edit_document(self, document_id=None):
        document = self.store.get_document(document_id or self.selected_id)
        if not document:
            return
        dialog = DocumentDialog(self, self.store, document)
        if dialog.exec():
            self.selected_id = dialog.saved_document["id"]
            self.refresh()

    def delete_document(self, document_id=None):
        document = self.store.get_document(document_id or self.selected_id)
        if document and confirm(self, "Eliminar documento", f"Eliminar {document['code']}? También se eliminarán sus actas y archivos internos.", "Eliminar"):
            self.store.delete_document(document["id"])
            self.selected_id = None
            self.refresh()

    @staticmethod
    def _action_icon(action, color):
        pixmap = QPixmap(18, 18)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(color), 2.1, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        if action == "delete":
            painter.drawLine(5, 5, 13, 13)
            painter.drawLine(13, 5, 5, 13)
        else:
            painter.drawLine(4, 14, 13, 5)
            painter.drawLine(5, 15, 4, 14)
            painter.drawLine(13, 5, 14, 6)
        painter.end()
        return QIcon(pixmap)

    @staticmethod
    def _code(value):
        return "" if not value or value == "Todos" else value.split(" - ", 1)[0]
