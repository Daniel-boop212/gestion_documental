from collections import Counter
from datetime import date, datetime

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import auth
from ..actas import ACTA_APPROVAL
from ..catalogs import DOCUMENT_TYPES, document_type_label, find_document_type, find_service, service_label
from ..forms.internal_files_dialog import InternalFilesDialog
from ..ui.dashboard_widgets import BarChartCard, PieChartCard
from ..ui.styles import COLORS, button_style, ghost_button_style, panel_style
from ..ui.widgets import configure_scroll_area, page_header, panel, stat_card


class DashboardView(QWidget):
    def __init__(self, parent, store, session):
        super().__init__(parent)
        self.setObjectName("DashboardPage")
        self.setStyleSheet("QWidget#DashboardPage { background: #f8fafc; }")
        self.store = store
        self.session = session
        self.service_checks = {}
        self._build()
        self.refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)
        root.addWidget(page_header("Dashboard", "Indicadores y graficas filtrables por uno o varios servicios."))

        scroll = QScrollArea()
        root.addWidget(scroll, 1)
        content = QWidget()
        configure_scroll_area(scroll, content)
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 10, 0)
        layout.setSpacing(14)

        filters = panel()
        filter_layout = QVBoxLayout(filters)
        filter_layout.setContentsMargins(16, 14, 16, 16)
        heading = QHBoxLayout()
        title = QLabel("Filtros del dashboard")
        title.setStyleSheet("font-size: 16px; font-weight: 700;")
        heading.addWidget(title)
        heading.addStretch()
        if auth.can_edit(self.session):
            all_button = QPushButton("Todos")
            all_button.setStyleSheet(button_style(COLORS["blue"]))
            all_button.clicked.connect(lambda: self.set_all_services(True))
            clear_button = QPushButton("Limpiar")
            clear_button.setStyleSheet(ghost_button_style())
            clear_button.clicked.connect(lambda: self.set_all_services(False))
            heading.addWidget(all_button)
            heading.addWidget(clear_button)
        filter_layout.addLayout(heading)

        type_row = QHBoxLayout()
        type_label = QLabel("Tipo documental")
        type_label.setStyleSheet("font-weight: 700; color: #64748b;")
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos")
        self.type_filter.addItems([document_type_label(item) for item in DOCUMENT_TYPES])
        type_row.addWidget(type_label)
        type_row.addWidget(self.type_filter)
        type_row.addStretch()
        filter_layout.addLayout(type_row)

        services_heading = QHBoxLayout()
        service_label_widget = QLabel("Servicios incluidos")
        service_label_widget.setStyleSheet("font-weight: 700; color: #64748b;")
        self.services_toggle = QToolButton()
        self.services_toggle.setText("⌃")
        self.services_toggle.setToolTip(
            "Ocultar la lista de servicios.\n"
            "Los servicios marcados seguirán aplicándose a las gráficas."
        )
        self.services_toggle.setStyleSheet("QToolButton { color: #2563eb; font-size: 18px; border: none; padding: 2px 8px; }")
        self.services_toggle.clicked.connect(self._toggle_services)
        services_heading.addWidget(service_label_widget)
        services_heading.addStretch()
        services_heading.addWidget(self.services_toggle)
        filter_layout.addLayout(services_heading)

        self.service_wrap = QWidget()
        self.service_wrap.setStyleSheet("background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px;")
        service_layout = QGridLayout(self.service_wrap)
        service_layout.setContentsMargins(10, 10, 10, 10)
        available = self.store.all_services() if auth.can_edit(self.session) else [next((item for item in self.store.all_services() if item["code"] == self.session["service_code"]), None)]
        for index, service in enumerate(item for item in available if item):
            check = QCheckBox(f"{service['code']}  {service['name'].replace('Servicio de ', '').replace('Servicio ', '')}")
            check.setChecked(True)
            check.toggled.connect(self.refresh)
            self.service_checks[service["code"]] = check
            service_layout.addWidget(check, index // 2, index % 2)
        filter_layout.addWidget(self.service_wrap)
        layout.addWidget(filters)
        self.type_filter.currentIndexChanged.connect(self.refresh)

        self.cards_layout = QHBoxLayout()
        self.cards_layout.setSpacing(10)
        cards = QWidget()
        cards.setLayout(self.cards_layout)
        layout.addWidget(cards)

        self.alerts_panel = panel()
        alerts_layout = QVBoxLayout(self.alerts_panel)
        alerts_layout.setContentsMargins(16, 14, 16, 16)
        alert_title = QLabel("Proximas actualizaciones")
        alert_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        alert_text = QLabel("Documentos vencidos o con actualizacion programada en los proximos 30 dias.")
        alert_text.setStyleSheet("color: #64748b;")
        self.alerts_list = QVBoxLayout()
        alerts_layout.addWidget(alert_title)
        alerts_layout.addWidget(alert_text)
        alerts_layout.addLayout(self.alerts_list)
        layout.addWidget(self.alerts_panel)

        self.internal_alerts_panel = None
        if auth.can_edit(self.session):
            self.internal_alerts_panel = panel()
            internal_layout = QVBoxLayout(self.internal_alerts_panel)
            internal_layout.setContentsMargins(16, 14, 16, 16)
            internal_title = QLabel("Alarmas · Documentación interna")
            internal_title.setStyleSheet("font-size: 16px; font-weight: 700;")
            internal_hint = QLabel("PDF vencidos, próximos a vencer en 30 días o pendientes de fecha.")
            internal_hint.setStyleSheet("color: #64748b;")
            self.internal_alerts_list = QVBoxLayout()
            internal_layout.addWidget(internal_title)
            internal_layout.addWidget(internal_hint)
            internal_layout.addLayout(self.internal_alerts_list)
            layout.addWidget(self.internal_alerts_panel)

        self.service_chart = BarChartCard("Documentos por servicio")
        self.type_chart = PieChartCard("Distribucion por tipo documental")
        layout.addWidget(self.service_chart)
        layout.addWidget(self.type_chart)
        if auth.can_edit(self.session):
            self.reading_chart = BarChartCard("Seguimiento de lectura y aceptación")
            layout.addWidget(self.reading_chart)
        layout.addStretch()

    def set_all_services(self, checked):
        for checkbox in self.service_checks.values():
            checkbox.blockSignals(True)
            checkbox.setChecked(checked)
            checkbox.blockSignals(False)
        self.refresh()

    def _toggle_services(self):
        visible = not self.service_wrap.isVisible()
        self.service_wrap.setVisible(visible)
        self.services_toggle.setText("⌃" if visible else "⌄")
        self.services_toggle.setToolTip(
            "Ocultar la lista de servicios.\nLos servicios marcados seguirán aplicándose a las gráficas."
            if visible
            else "Mostrar la lista de servicios para ajustar las gráficas."
        )

    def filtered_documents(self):
        selected_services = {code for code, checkbox in self.service_checks.items() if checkbox.isChecked()}
        if not selected_services:
            return []
        selected_type = self._code(self.type_filter.currentText())
        documents = []
        for document in self.store.all_documents():
            if not auth.can_view_document(self.session, document):
                continue
            matches_service = document.get("service_code") in selected_services
            user_id = self.session.get("user", {}).get("id")
            is_directly_shared = user_id and user_id in (document.get("shared_user_ids") or [])
            if not matches_service and (auth.can_edit(self.session) or not is_directly_shared):
                continue
            if selected_type and document.get("document_type_code") != selected_type:
                continue
            documents.append(document)
        return documents

    def refresh(self, *_args):
        documents = self.filtered_documents()
        self._update_cards(documents)
        self._update_alerts(documents)
        if self.internal_alerts_panel:
            self._update_internal_alerts()
        service_counts = Counter(document.get("service_code", "") for document in documents)
        readable_services = {}
        for service in self.store.all_services():
            if service_counts.get(service["code"]):
                readable_services[f"{service['code']} - {service['name'].replace('Servicio de ', '').replace('Servicio ', '')}"] = service_counts[service["code"]]
        type_counts = Counter(document.get("document_type_code", "") for document in documents)
        readable_types = {}
        for item in DOCUMENT_TYPES:
            if type_counts.get(item["code"]):
                readable_types[f"{item['code']} - {item['name']}"] = type_counts[item["code"]]
        self.service_chart.setMinimumHeight(max(300, 82 + len(readable_services) * 38))
        self.service_chart.set_data(readable_services)
        self.type_chart.setMinimumHeight(max(320, 130 + len(readable_types) * 28))
        self.type_chart.set_data(readable_types)
        if auth.can_edit(self.session):
            readership = Counter()
            for document in documents:
                summary = self.store.document_reading_summary(document)
                readership["Aceptaron"] += len(summary["accepted"])
                readership["No aceptaron"] += len(summary["rejected"])
                readership["Pendientes"] += len(summary["pending"])
            self.reading_chart.setMinimumHeight(260)
            self.reading_chart.set_data(dict(readership))

    def _update_cards(self, documents):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        approved = sum(ACTA_APPROVAL in (item.get("actas") or {}) for item in documents)
        actas = sum(1 for item in documents for acta in (item.get("actas") or {}).values() if acta.get("pdf_path"))
        for label, value, color in [
            ("Documentos", len(documents), "blue"),
            ("Aprobados", approved, "green"),
            ("Actas PDF", actas, "purple"),
        ]:
            self.cards_layout.addWidget(stat_card(label, value, color))

    def _update_alerts(self, documents):
        while self.alerts_list.count():
            item = self.alerts_list.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        alerts = []
        today = date.today()
        for document in documents:
            raw_date = document.get("next_update_date", "")
            try:
                due = datetime.strptime(raw_date, "%Y-%m-%d").date()
            except ValueError:
                continue
            days_left = (due - today).days
            if days_left <= 30:
                alerts.append((days_left, document, due))
        if not alerts:
            empty = QLabel("No hay documentos proximos a actualizacion con los filtros actuales.")
            empty.setStyleSheet("color: #64748b; padding: 8px 0;")
            self.alerts_list.addWidget(empty)
            return
        for days_left, document, due in sorted(alerts, key=lambda item: item[0]):
            row = QWidget()
            row.setStyleSheet("background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 8, 10, 8)
            if days_left < 0:
                text, color = f"Vencido hace {abs(days_left)} dias", COLORS["red"]
            elif days_left == 0:
                text, color = "Vence hoy", COLORS["orange"]
            else:
                text, color = f"Vence en {days_left} dias", COLORS["orange"] if days_left <= 15 else COLORS["blue"]
            status = QLabel(text)
            status.setStyleSheet(f"color: {color}; font-weight: 700;")
            name = QLabel(f"{document.get('code', '')}  |  {document.get('name', '')}")
            name.setWordWrap(True)
            service = QLabel(document.get("service_code", ""))
            service.setStyleSheet("color: #64748b;")
            due_label = QLabel(due.strftime("%Y-%m-%d"))
            due_label.setStyleSheet("font-weight: 700;")
            row_layout.addWidget(status)
            row_layout.addWidget(name, 1)
            row_layout.addWidget(service)
            row_layout.addWidget(due_label)
            self.alerts_list.addWidget(row)

    def _update_internal_alerts(self):
        while self.internal_alerts_list.count():
            item = self.internal_alerts_list.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        alerts = self.store.internal_pdf_expiry_alerts(30)
        if not alerts:
            empty = QLabel("No hay PDF vencidos o próximos a vencer, ni fechas pendientes.")
            empty.setStyleSheet("color: #64748b; padding: 8px 0;")
            self.internal_alerts_list.addWidget(empty)
            return
        for alert in alerts:
            row = QWidget()
            row.setStyleSheet("background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 8, 10, 8)
            status_text, color = self._internal_alert_label(alert)
            status = QLabel(status_text)
            status.setStyleSheet(f"color: {color}; font-weight: 700;")
            name = QLabel(f"{alert['category_title']} · {alert['file'].get('name', '')}")
            name.setWordWrap(True)
            due = alert["due_date"].strftime("%Y-%m-%d") if alert["due_date"] else "Fecha pendiente"
            due_label = QLabel(due)
            due_label.setStyleSheet("color: #475569; font-weight: 700;")
            open_button = QPushButton("Ver ficha")
            open_button.setStyleSheet("QPushButton { background: #eaf2ff; color: #1d4ed8; border: none; border-radius: 7px; padding: 6px 10px; font-weight: 700; } QPushButton:hover { background: #dbeafe; }")
            open_button.clicked.connect(lambda _checked=False, key=alert["category_key"]: self._open_internal_category(key))
            row_layout.addWidget(status)
            row_layout.addWidget(name, 1)
            row_layout.addWidget(due_label)
            row_layout.addWidget(open_button)
            self.internal_alerts_list.addWidget(row)

    @staticmethod
    def _internal_alert_label(alert):
        if alert["status"] == "missing":
            return "Fecha pendiente", COLORS["orange"]
        if alert["status"] == "expired":
            return f"Vencido hace {abs(alert['days_left'])} días", COLORS["red"]
        if alert["status"] == "today":
            return "Vence hoy", COLORS["orange"]
        return f"Vence en {alert['days_left']} días", COLORS["orange"]

    def _open_internal_category(self, category_key):
        InternalFilesDialog(self, self.store, category_key).exec()
        self.refresh()

    @staticmethod
    def _code(value):
        return "" if not value or value == "Todos" else value.split(" - ", 1)[0]
