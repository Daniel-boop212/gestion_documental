from collections import Counter
from datetime import date
import tkinter as tk

import customtkinter as ctk

from . import auth
from .catalogs import DOCUMENT_TYPES, SERVICES, document_type_label, find_document_type, find_service, service_label
from .ui_components import page_header, stat_card
from .ui_theme import BLUE, CHART_COLORS, GREEN, LINE, MUTED, ORANGE, PANEL, PURPLE, RED, TEXT
from .widgets import parse_date


class DashboardView:
    def __init__(self, app):
        self.app = app

    def render(self):
        page_header(self.app.content, "Dashboard", "Indicadores y gráficas filtrables por uno o varios servicios.")
        body = ctk.CTkScrollableFrame(self.app.content, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 24))
        body.grid_columnconfigure(0, weight=1)
        self._build_filter_panel(body)
        self.cards_frame = ctk.CTkFrame(body, fg_color="transparent")
        self.cards_frame.grid(row=1, column=0, sticky="ew", pady=(14, 14))
        self._build_update_alerts(body)
        self._build_charts(body)
        self.app.after(100, self.refresh)

    def _build_filter_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        panel.grid(row=0, column=0, sticky="ew")
        panel.grid_columnconfigure(0, weight=1)
        top = ctk.CTkFrame(panel, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        top.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(top, text="Filtros del dashboard", text_color=TEXT, font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w")
        controls = ctk.CTkFrame(top, fg_color="transparent")
        controls.grid(row=0, column=1, sticky="e")
        if auth.can_edit(self.app.session):
            ctk.CTkButton(controls, text="Todos", width=82, height=34, fg_color=BLUE, command=lambda: self.set_all_services(True)).pack(side="left", padx=(0, 8))
            ctk.CTkButton(controls, text="Limpiar", width=82, height=34, fg_color="#e2e8f0", text_color=TEXT, hover_color="#cbd5e1", command=lambda: self.set_all_services(False)).pack(side="left")

        type_row = ctk.CTkFrame(panel, fg_color="transparent")
        type_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        ctk.CTkLabel(type_row, text="Tipo documental", text_color=MUTED, font=("Segoe UI", 12, "bold")).pack(side="left", padx=(0, 10))
        ctk.CTkComboBox(type_row, variable=self.app.dashboard_type_var, values=["Todos"] + [document_type_label(item) for item in DOCUMENT_TYPES], width=260, height=36, corner_radius=12, command=lambda _value: self.refresh()).pack(side="left")

        services = ctk.CTkScrollableFrame(panel, fg_color="#f8fbff", corner_radius=12, border_width=1, border_color=LINE, height=112)
        services.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 16))
        allowed = SERVICES if auth.can_edit(self.app.session) else [find_service(self.app.session["service_code"])]
        self.app.dashboard_service_vars = {}
        for index, service in enumerate([item for item in allowed if item]):
            variable = tk.BooleanVar(value=True)
            self.app.dashboard_service_vars[service["code"]] = variable
            chip = ctk.CTkCheckBox(
                services,
                text=f"{service['code']} {service['name'].replace('Servicio de ', '').replace('Servicio ', '')}",
                variable=variable,
                command=self.refresh,
                checkbox_width=17,
                checkbox_height=17,
                corner_radius=6,
                fg_color=BLUE,
            )
            chip.grid(row=index // 4, column=index % 4, sticky="w", padx=8, pady=6)

    def _build_charts(self, parent):
        charts = ctk.CTkFrame(parent, fg_color="transparent")
        charts.grid(row=3, column=0, sticky="nsew")
        charts.grid_columnconfigure(0, weight=1)
        self.service_chart = self._chart_card(charts, "Documentos por servicio", 0, 0)
        self.type_chart = self._chart_card(charts, "Distribución por tipo", 1, 0)

    def _build_update_alerts(self, parent):
        self.update_alerts_frame = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        self.update_alerts_frame.grid(row=2, column=0, sticky="ew", pady=(0, 14))
        self.update_alerts_frame.grid_columnconfigure(0, weight=1)

    def _chart_card(self, parent, title, row, column):
        frame = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        frame.grid(row=row, column=column, sticky="nsew", pady=(0, 14))
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text=title, text_color=TEXT, font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=16, pady=(16, 6))
        canvas = tk.Canvas(frame, height=320, background=PANEL, highlightthickness=0)
        canvas.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        return canvas

    def refresh(self):
        if not hasattr(self, "cards_frame"):
            return
        documents = self.filtered_documents()
        for widget in self.cards_frame.winfo_children():
            widget.destroy()
        approved = len([item for item in documents if item.get("approved") == "Sí"])
        adopted = len([item for item in documents if item.get("adopted") == "Sí"])
        actas = sum(1 for item in documents for acta in (item.get("actas") or {}).values() if acta.get("pdf_path"))
        for index, card in enumerate([("Documentos", len(documents), BLUE), ("Aprobados", approved, GREEN), ("Se adopta: Sí", adopted, ORANGE), ("Actas PDF", actas, PURPLE)]):
            stat_card(self.cards_frame, *card, column=index)
        self.render_update_alerts(documents)
        self.draw_bar_chart(self.service_chart, Counter(item["service_code"] for item in documents), BLUE)
        self.draw_pie_chart(self.type_chart, Counter(item["document_type_code"] for item in documents))

    def filtered_documents(self):
        selected_services = {code for code, variable in self.app.dashboard_service_vars.items() if variable.get()}
        selected_type = combo_code(self.app.dashboard_type_var.get())
        if self.app.dashboard_service_vars and not selected_services:
            return []
        output = []
        for document in self.app.store.all_documents():
            if not auth.can_view_document(self.app.session, document):
                continue
            if selected_services and document["service_code"] not in selected_services:
                continue
            if selected_type and document["document_type_code"] != selected_type:
                continue
            output.append(document)
        return output

    def set_all_services(self, checked):
        for variable in self.app.dashboard_service_vars.values():
            variable.set(checked)
        self.refresh()

    def draw_bar_chart(self, canvas, counts, color):
        canvas.delete("all")
        service_order = [service["code"] for service in SERVICES]
        items = [(code, counts[code]) for code in service_order if counts.get(code)]
        items.extend((code, value) for code, value in counts.items() if code not in service_order)
        height = max(280, 58 + len(items) * 40)
        canvas.configure(height=height)
        width = max(canvas.winfo_width(), 720)
        if not items:
            canvas.create_text(width / 2, height / 2, text="Sin datos para los filtros seleccionados", fill=MUTED, font=("Segoe UI", 12))
            return
        max_value = max(value for _, value in items) or 1
        left = 235
        top = 24
        row_height = 38
        for index, (label, value) in enumerate(items):
            y = top + index * row_height
            service = find_service(label)
            service_text = service["name"].replace("Servicio de ", "").replace("Servicio ", "") if service else label
            service_text = f"{label} · {service_text}"
            bar_width = max(12, (width - left - 70) * value / max_value)
            canvas.create_text(16, y + 12, text=service_text, fill=TEXT, anchor="w", font=("Segoe UI", 10, "bold"))
            canvas.create_rectangle(left, y, left + bar_width, y + 24, fill=color, outline="")
            canvas.create_text(left + bar_width + 8, y + 12, text=str(value), fill=TEXT, anchor="w", font=("Segoe UI", 10, "bold"))

    def draw_pie_chart(self, canvas, counts):
        canvas.delete("all")
        items = counts.most_common()
        height = max(320, 82 + len(items) * 30)
        canvas.configure(height=height)
        width = max(canvas.winfo_width(), 720)
        total = sum(value for _, value in items)
        if total == 0:
            canvas.create_text(width / 2, height / 2, text="Sin datos para los filtros seleccionados", fill=MUTED, font=("Segoe UI", 12))
            return
        size = min(width * 0.32, height * 0.72, 300)
        x0 = 28
        y0 = (height - size) / 2
        x1 = x0 + size
        y1 = y0 + size
        start = 90
        for index, (label, value) in enumerate(items):
            extent = -360 * value / total
            canvas.create_arc(x0, y0, x1, y1, start=start, extent=extent, fill=CHART_COLORS[index % len(CHART_COLORS)], outline=PANEL)
            start += extent
        legend_x = x1 + 28
        legend_y = max(28, y0)
        for index, (label, value) in enumerate(items):
            y = legend_y + index * 28
            color = CHART_COLORS[index % len(CHART_COLORS)]
            document_type = find_document_type(label)
            text = f"{label} · {value}"
            if document_type:
                text = f"{label} · {document_type['name']} · {value}"
            canvas.create_rectangle(legend_x, y, legend_x + 14, y + 14, fill=color, outline="")
            canvas.create_text(legend_x + 22, y + 7, text=text, fill=TEXT, anchor="w", font=("Segoe UI", 9))

    def render_update_alerts(self, documents):
        for widget in self.update_alerts_frame.winfo_children():
            widget.destroy()
        ctk.CTkLabel(self.update_alerts_frame, text="Próximas actualizaciones", text_color=TEXT, font=("Segoe UI", 16, "bold")).grid(row=0, column=0, sticky="w", padx=16, pady=(16, 4))
        ctk.CTkLabel(self.update_alerts_frame, text="Documentos vencidos o con actualización programada en los próximos 30 días.", text_color=MUTED, font=("Segoe UI", 12)).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 10))

        alerts = self.upcoming_updates(documents)
        if not alerts:
            ctk.CTkLabel(self.update_alerts_frame, text="No hay documentos próximos a actualización con los filtros actuales.", text_color=MUTED, font=("Segoe UI", 13)).grid(row=2, column=0, sticky="w", padx=16, pady=(0, 16))
            return

        list_frame = ctk.CTkFrame(self.update_alerts_frame, fg_color="#f8fbff", corner_radius=12, border_width=1, border_color=LINE)
        list_frame.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 16))
        list_frame.grid_columnconfigure(1, weight=1)
        for row, (document, due_date, days_left) in enumerate(alerts):
            color = RED if days_left < 0 else ORANGE if days_left <= 15 else BLUE
            status = f"Vencido hace {abs(days_left)} días" if days_left < 0 else "Vence hoy" if days_left == 0 else f"Vence en {days_left} días"
            service = find_service(document.get("service_code", ""))
            title = f"{document.get('code', '')} · {document.get('name', '')}"
            service_text = service_label(service) if service else document.get("service_code", "")
            ctk.CTkLabel(list_frame, text=status, text_color=color, font=("Segoe UI", 12, "bold")).grid(row=row, column=0, sticky="w", padx=12, pady=7)
            ctk.CTkLabel(list_frame, text=title, text_color=TEXT, font=("Segoe UI", 12), anchor="w").grid(row=row, column=1, sticky="ew", padx=12, pady=7)
            ctk.CTkLabel(list_frame, text=service_text, text_color=MUTED, font=("Segoe UI", 12), anchor="w").grid(row=row, column=2, sticky="w", padx=12, pady=7)
            ctk.CTkLabel(list_frame, text=due_date.strftime("%Y-%m-%d"), text_color=TEXT, font=("Segoe UI", 12, "bold")).grid(row=row, column=3, sticky="e", padx=12, pady=7)

    def upcoming_updates(self, documents):
        today = date.today()
        alerts = []
        for document in documents:
            due_date = parse_date(document.get("next_update_date", ""))
            if not due_date:
                continue
            days_left = (due_date - today).days
            if days_left <= 30:
                alerts.append((document, due_date, days_left))
        return sorted(alerts, key=lambda item: item[2])


def combo_code(value):
    if not value or value == "Todos":
        return ""
    return value.split(" - ", 1)[0]
