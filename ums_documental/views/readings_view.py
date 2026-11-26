from collections import defaultdict

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QComboBox, QHeaderView, QHBoxLayout, QLabel, QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from ..catalogs import service_label
from ..ui.popup import DetailPopup
from ..ui.widgets import action_button, page_header, panel, stat_card


class ReadingsView(QWidget):
    """Resumen por documento y persona, con el historial completo en el detalle."""

    def __init__(self, parent, store):
        super().__init__(parent)
        self.store = store
        self.groups = []
        self._build()
        self.refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)
        root.addWidget(page_header("Registro de lectura", "Una fila por persona y documento. Abre el detalle para consultar cada lectura."))

        self.stats_layout = QHBoxLayout()
        self.stats_layout.setSpacing(10)
        root.addLayout(self.stats_layout)

        filters = panel()
        filter_layout = QVBoxLayout(filters)
        filter_layout.setContentsMargins(14, 12, 14, 12)
        filter_layout.setSpacing(8)
        document_person_row = QHBoxLayout()
        document_person_row.setSpacing(8)
        state_date_row = QHBoxLayout()
        state_date_row.setSpacing(8)
        self.document_filter = QLineEdit()
        self.document_filter.setPlaceholderText("Documento")
        self.document_filter.setMinimumWidth(180)
        self.person_filter = QLineEdit()
        self.person_filter.setPlaceholderText("Persona o usuario")
        self.person_filter.setMinimumWidth(170)
        self.service_filter = QComboBox()
        self.service_filter.addItem("Todos los servicios")
        self.service_filter.addItems([service_label(item) for item in self.store.all_services()])
        self.state_filter = QComboBox()
        self.state_filter.addItems(["Todos los resultados", "Aceptó", "No aceptó", "Pendientes"])
        self.date_filter = QLineEdit()
        self.date_filter.setPlaceholderText("Fecha de lectura · AAAA-MM-DD")
        self.date_filter.setMinimumWidth(170)
        reload_button = action_button("Actualizar", "slate")
        reload_button.setFixedWidth(105)
        reload_button.clicked.connect(self.refresh)
        self.service_filter.setMinimumWidth(190)
        self.state_filter.setMinimumWidth(145)
        document_person_row.addWidget(self.document_filter, 1)
        document_person_row.addWidget(self.person_filter, 1)
        state_date_row.addWidget(self.service_filter, 2)
        state_date_row.addWidget(self.state_filter, 1)
        state_date_row.addWidget(self.date_filter, 1)
        state_date_row.addStretch(1)
        state_date_row.addWidget(reload_button)
        filter_layout.addLayout(document_person_row)
        filter_layout.addLayout(state_date_row)
        root.addWidget(filters)

        table_panel = panel()
        table_layout = QVBoxLayout(table_panel)
        table_layout.setContentsMargins(8, 8, 8, 8)
        self.empty_label = QLabel("No hay personas o documentos que coincidan con los filtros.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color: #64748b; padding: 8px;")
        table_layout.addWidget(self.empty_label)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Documento", "Persona", "Servicio", "Estado actual", "Vistas", "Última lectura"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)
        self.table.setColumnWidth(2, 160)
        self.table.setColumnWidth(3, 125)
        self.table.setColumnWidth(4, 70)
        self.table.setColumnWidth(5, 155)
        self.table.itemDoubleClicked.connect(self.show_reading_details)
        self.table.setToolTip("Doble clic en una fila para ver todas sus lecturas y respuestas.")
        table_layout.addWidget(self.table)
        root.addWidget(table_panel, 1)

        self.document_filter.textChanged.connect(self.refresh)
        self.person_filter.textChanged.connect(self.refresh)
        self.service_filter.currentIndexChanged.connect(self.refresh)
        self.state_filter.currentIndexChanged.connect(self.refresh)
        self.date_filter.textChanged.connect(self.refresh)

    def _build_groups(self):
        users = self.store.all_users(active_only=True)
        users_by_id = {user["id"]: user for user in users}
        users_by_service = defaultdict(list)
        for user in users:
            users_by_service[user.get("service_code", "")].append(user)

        documents = self.store.all_documents()
        documents_by_id = {item.get("id"): item for item in documents}
        history = defaultdict(list)
        for reading in self.store.all_readings():
            history[(reading.get("document_id", ""), reading.get("user_id", ""))].append(reading)

        groups = {}
        for key, events in history.items():
            latest = events[0]
            document = documents_by_id.get(key[0], {})
            user = users_by_id.get(key[1], {})
            groups[key] = self._group_record(document, user, events, latest)

        for document in documents:
            audience = {user["id"]: user for user in users_by_service.get(document.get("service_code", ""), [])}
            for user_id in document.get("shared_user_ids") or []:
                if user_id in users_by_id:
                    audience[user_id] = users_by_id[user_id]
            for user_id, user in audience.items():
                key = (document.get("id", ""), user_id)
                if key not in groups:
                    groups[key] = self._group_record(document, user, [], None)
        return list(groups.values())

    @staticmethod
    def _group_record(document, user, events, latest):
        ordered_events = sorted(events, key=lambda event: event.get("closed_at", ""), reverse=True)
        if latest is None and ordered_events:
            latest = ordered_events[0]
        accepted = latest.get("accepted") if latest else None
        if accepted is True:
            state = "accepted"
        elif accepted is False:
            state = "rejected"
        else:
            state = "pending"
        dates = [event.get("closed_at", "") for event in ordered_events if event.get("closed_at")]
        return {
            "document_id": document.get("id", "") or (ordered_events[0].get("document_id", "") if ordered_events else ""),
            "document_code": document.get("code", "") or (ordered_events[0].get("document_code", "") if ordered_events else ""),
            "document_name": document.get("name", "") or (ordered_events[0].get("document_name", "") if ordered_events else ""),
            "user_id": user.get("id", "") or (ordered_events[0].get("user_id", "") if ordered_events else ""),
            "person": user.get("name", "") or (ordered_events[0].get("person", "") if ordered_events else ""),
            "username": user.get("username", "") or (ordered_events[0].get("username", "") if ordered_events else ""),
            "service_code": user.get("service_code", "") or (ordered_events[0].get("service_code", "") if ordered_events else ""),
            "state": state,
            "views": len(ordered_events),
            "first_read": min(dates) if dates else "",
            "last_read": max(dates) if dates else "",
            "events": ordered_events,
        }

    def _filtered_groups(self):
        document_query = self.document_filter.text().strip().lower()
        person_query = self.person_filter.text().strip().lower()
        service = self.service_filter.currentText().split(" - ", 1)[0] if self.service_filter.currentIndex() else ""
        state = {"Aceptó": "accepted", "No aceptó": "rejected", "Pendientes": "pending"}.get(self.state_filter.currentText(), "")
        date = self.date_filter.text().strip()
        records = []
        for group in self.groups:
            events = group["events"]
            document_text = f"{group.get('document_code', '')} {group.get('document_name', '')}".lower()
            person_text = f"{group.get('person', '')} {group.get('username', '')}".lower()
            if document_query and document_query not in document_text:
                continue
            if person_query and person_query not in person_text:
                continue
            if service and group.get("service_code") != service:
                continue
            if state and group.get("state") != state:
                continue
            if date and not any(event.get("closed_at", "").startswith(date) for event in events):
                continue
            records.append(group)
        return sorted(records, key=lambda group: (group.get("last_read", ""), group.get("document_code", "")), reverse=True)

    def refresh(self, *_args):
        self.groups = self._build_groups()
        records = self._filtered_groups()
        self._refresh_stats(records)
        service_names = {item["code"]: service_label(item) for item in self.store.all_services()}
        self.table.setRowCount(0)
        for row, group in enumerate(records):
            self.table.insertRow(row)
            latest_text = {
                "accepted": "Aceptó",
                "rejected": "No aceptó",
                "pending": "Pendiente",
            }[group["state"]]
            values = [
                f"{group.get('document_code', '')} · {group.get('document_name', '')}",
                f"{group.get('person', '')} ({group.get('username', '')})" if group.get("username") else group.get("person", ""),
                service_names.get(group.get("service_code"), group.get("service_code", "")),
                latest_text,
                str(group["views"]),
                self._format_time(group.get("last_read", "")),
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column == 0:
                    cell.setData(Qt.ItemDataRole.UserRole, (group["document_id"], group["user_id"]))
                elif column == 3:
                    status_colors = {"accepted": "#15803d", "rejected": "#b91c1c", "pending": "#b45309"}
                    cell.setForeground(QColor(status_colors[group["state"]]))
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                elif column == 4:
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, column, cell)
        self.empty_label.setVisible(not records)

    def _refresh_stats(self, groups):
        while self.stats_layout.count():
            item = self.stats_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        totals = {
            "Vistas registradas": sum(group["views"] for group in groups),
            "Aceptaron": sum(group["state"] == "accepted" for group in groups),
            "No aceptaron": sum(group["state"] == "rejected" for group in groups),
            "Pendientes": sum(group["state"] == "pending" for group in groups),
        }
        for label, value, color in [
            ("Vistas registradas", totals["Vistas registradas"], "blue"),
            ("Aceptaron", totals["Aceptaron"], "green"),
            ("No aceptaron", totals["No aceptaron"], "red"),
            ("Pendientes", totals["Pendientes"], "orange"),
        ]:
            self.stats_layout.addWidget(stat_card(label, value, color))

    def show_reading_details(self, item):
        document_id, user_id = self.table.item(item.row(), 0).data(Qt.ItemDataRole.UserRole)
        group = next((entry for entry in self.groups if entry.get("document_id") == document_id and entry.get("user_id") == user_id), None)
        if not group:
            return
        service = next((entry for entry in self.store.all_services() if entry.get("code") == group.get("service_code")), None)
        service_name = service_label(service) if service else group.get("service_code", "")
        status = {"accepted": "Aceptó", "rejected": "No aceptó", "pending": "Pendiente"}[group["state"]]
        popup = DetailPopup(self, "Historial de lectura", f"{group.get('document_code', '')} · {group.get('document_name', '')}")
        popup.add_stat_cards([
            ("Vistas", group["views"], "#2563eb", "#eff6ff"),
            ("Estado actual", status, "#15803d" if group["state"] == "accepted" else "#b91c1c" if group["state"] == "rejected" else "#b45309", "#f8fafc"),
        ])
        popup.add_section("Persona", [
            ("Nombre", group.get("person")),
            ("Usuario", group.get("username")),
            ("Servicio", service_name),
            ("Primera lectura", self._format_time(group.get("first_read", ""))),
            ("Última lectura", self._format_time(group.get("last_read", ""))),
        ])
        timeline = []
        for event in group["events"]:
            result = "Aceptó" if event.get("accepted") else "No aceptó"
            if event.get("reason"):
                result += f" · Motivo: {event['reason']}"
            timeline.append((self._format_time(event.get("closed_at", "")), result))
        popup.add_section("Fechas y respuestas", timeline or [("Historial", "Aún no registra lecturas.")])
        popup.add_close()
        popup.exec()

    @staticmethod
    def _format_time(value):
        return value.replace("T", " ") if value else "—"
