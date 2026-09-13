from pathlib import Path
from tkinter import messagebox, ttk

import customtkinter as ctk

from . import auth
from .acta_view import ActaTabs
from .catalogs import DOCUMENT_TYPES, SERVICES, document_type_label, find_service, service_label
from .document_form import DocumentForm
from .ui_components import action_button, page_header
from .ui_theme import CYAN, GREEN, LINE, ORANGE, PANEL, PURPLE, RED, SLATE, TEXT, open_file


class DocumentsView:
    def __init__(self, app):
        self.app = app
        self.acta_tabs = None

    def render(self):
        page_header(self.app.content, "Gestión documental", "Consulta, crea y administra documentos sin sobrecargar la vista con métricas.")
        body = ctk.CTkFrame(self.app.content, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 24))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        self._build_filters(body)
        self._build_tabs(body)
        self.refresh_document_list()

    def _build_filters(self, parent):
        bar = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        bar.grid_columnconfigure(2, weight=1)
        ctk.CTkLabel(bar, text="Servicio", text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=0, column=0, sticky="w", padx=(16, 8), pady=14)
        if not auth.can_edit(self.app.session):
            service = find_service(self.app.session["service_code"])
            self.app.service_filter_var.set(service_label(service))
        ctk.CTkComboBox(bar, variable=self.app.service_filter_var, values=["Todos"] + [service_label(service) for service in SERVICES], state="normal" if auth.can_edit(self.app.session) else "disabled", width=280, height=40, corner_radius=12, command=lambda _value: self.refresh_document_list()).grid(row=0, column=1, sticky="w", padx=(0, 12), pady=14)
        ctk.CTkEntry(bar, textvariable=self.app.query_var, placeholder_text="Buscar por código, nombre o responsable...", height=40, corner_radius=12, border_color=LINE).grid(row=0, column=2, sticky="ew", padx=(0, 12), pady=14)
        self.app.query_var.trace_add("write", lambda *_: self.refresh_document_list())
        ctk.CTkComboBox(bar, variable=self.app.type_filter_var, values=["Todos"] + [document_type_label(item) for item in DOCUMENT_TYPES], width=240, height=40, corner_radius=12, command=lambda _value: self.refresh_document_list()).grid(row=0, column=3, sticky="e", padx=(0, 16), pady=14)

    def _build_tabs(self, parent):
        self.app.tabs = ctk.CTkTabview(parent, corner_radius=16, fg_color=PANEL, segmented_button_fg_color="#e2e8f0")
        self.app.tabs.grid(row=1, column=0, sticky="nsew")
        self.app.documents_tab = self.app.tabs.add("Documentos")
        self.app.approval_tab = self.app.tabs.add("Acta aprobación")
        self.app.socialization_tab = self.app.tabs.add("Acta socialización")
        self.acta_tabs = ActaTabs(self.app)
        self._build_documents_tab()

    def _build_documents_tab(self):
        tab = self.app.documents_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)
        actions = ctk.CTkFrame(tab, fg_color="transparent")
        actions.grid(row=0, column=0, sticky="ew", pady=(12, 14))
        if auth.can_edit(self.app.session):
            action_button(actions, "Agregar", GREEN, self.open_document_form).pack(side="left", padx=(0, 8))
            action_button(actions, "Editar", ORANGE, self.edit_selected_document).pack(side="left", padx=(0, 8))
            action_button(actions, "Acta aprobación", PURPLE, lambda: self.app.tabs.set("Acta aprobación")).pack(side="left", padx=(0, 8))
            action_button(actions, "Acta socialización", CYAN, lambda: self.app.tabs.set("Acta socialización")).pack(side="left", padx=(0, 8))
            action_button(actions, "Borrar", RED, self.delete_selected_document).pack(side="left", padx=(0, 8))
        action_button(actions, "Abrir PDF", SLATE, self.open_selected_pdf).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(tab, text="Documentos registrados", text_color=TEXT, font=("Segoe UI", 15, "bold")).grid(row=1, column=0, sticky="w", pady=(0, 8))

        table_frame = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        columns = ("code", "name", "service", "type", "approved")
        self.app.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse", style="Modern.Treeview")
        headings = {"code": "Código", "name": "Nombre del documento", "service": "Servicio", "type": "Tipo", "approved": "Estado"}
        widths = {"code": 155, "name": 440, "service": 110, "type": 110, "approved": 110}
        for column in columns:
            self.app.tree.heading(column, text=headings[column])
            self.app.tree.column(column, width=widths[column], anchor="w")
        self.app.tree.tag_configure("odd", background="#f8fbff")
        self.app.tree.tag_configure("even", background=PANEL)
        self.app.tree.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        scroll = ttk.Scrollbar(table_frame, command=self.app.tree.yview)
        scroll.grid(row=0, column=1, sticky="ns", pady=8)
        self.app.tree.configure(yscrollcommand=scroll.set)
        self.app.tree.bind("<<TreeviewSelect>>", self.on_document_selected)

    def refresh_document_list(self):
        if not hasattr(self.app, "tree"):
            return
        for item in self.app.tree.get_children():
            self.app.tree.delete(item)
        documents = self.filtered_documents()
        for index, document in enumerate(documents):
            self.app.tree.insert("", "end", iid=document["id"], values=(document["code"], document["name"], document["service_code"], document["document_type_code"], "Aprobado" if document.get("approved") == "Sí" else "Sin aprobar"), tags=("even" if index % 2 == 0 else "odd",))
        if documents:
            ids = [item["id"] for item in documents]
            next_id = self.app.selected_document_id if self.app.selected_document_id in ids else documents[0]["id"]
            self.app.tree.selection_set(next_id)
            self.app.tree.focus(next_id)
            self.app.selected_document_id = next_id
            self.acta_tabs.render_selected()
        else:
            self.app.selected_document_id = None
            self.acta_tabs.render_empty()

    def filtered_documents(self):
        query = self.app.query_var.get().strip().lower()
        service_filter = combo_code(self.app.service_filter_var.get())
        type_filter = combo_code(self.app.type_filter_var.get())
        output = []
        for document in self.app.store.all_documents():
            if not auth.can_view_document(self.app.session, document):
                continue
            if service_filter and document["service_code"] != service_filter:
                continue
            if type_filter and document["document_type_code"] != type_filter:
                continue
            search_text = " ".join([document.get("code", ""), document.get("name", ""), document.get("responsible", ""), document.get("service_code", ""), document.get("document_type_code", "")]).lower()
            if not query or query in search_text:
                output.append(document)
        return sorted(output, key=lambda item: int(item.get("sequence", 0)), reverse=True)

    def on_document_selected(self, _event):
        selected = self.app.tree.selection()
        if selected:
            self.app.selected_document_id = selected[0]
            self.acta_tabs.render_selected()

    def open_document_form(self):
        if auth.can_edit(self.app.session):
            DocumentForm(self.app, self.app.store, None, self.app.on_document_saved)

    def edit_selected_document(self):
        if not auth.can_edit(self.app.session):
            return
        document = self.app.store.get_document(self.app.selected_document_id)
        if document:
            DocumentForm(self.app, self.app.store, document, self.app.on_document_saved)

    def delete_selected_document(self):
        if not auth.can_edit(self.app.session):
            return
        document = self.app.store.get_document(self.app.selected_document_id)
        if document and messagebox.askyesno("Eliminar documento", f"¿Eliminar {document['code']}?"):
            self.app.store.delete_document(document["id"])
            self.app.selected_document_id = None
            self.refresh_document_list()

    def open_selected_pdf(self):
        document = self.app.store.get_document(self.app.selected_document_id)
        if document and document.get("pdf_path") and Path(document["pdf_path"]).exists():
            open_file(document["pdf_path"])


def combo_code(value):
    if not value or value == "Todos":
        return ""
    return value.split(" - ", 1)[0]
