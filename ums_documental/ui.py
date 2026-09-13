import tkinter as tk

import customtkinter as ctk

from . import auth
from .catalogs import find_service, service_label
from .dashboard_view import DashboardView
from .data_view import DataView
from .documents_view import DocumentsView
from .login_view import render_login
from .storage import DocumentStore
from .ui_theme import BG, BLUE, LINE, MUTED, PANEL, TEXT, configure_app_theme, configure_tree_style


class DocumentManagementApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        configure_app_theme(self)
        self.title("UMS - Gestión Documental")
        self.geometry("1360x800")
        self.minsize(1120, 680)

        self.store = DocumentStore()
        self.session = None
        self.active_view = "documents"
        self.selected_document_id = None
        self.query_var = tk.StringVar()
        self.service_filter_var = tk.StringVar(value="Todos")
        self.type_filter_var = tk.StringVar(value="Todos")
        self.dashboard_type_var = tk.StringVar(value="Todos")
        self.dashboard_service_vars = {}
        self.acta_vars = {}
        self.acta_texts = {}
        self.acta_signature_sources = {}
        self.passwords_unlocked = False
        self.documents_view = None

        configure_tree_style(self)
        self.show_login()

    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()

    def show_login(self):
        render_login(self)

    def show_main(self):
        self.clear()
        shell = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        shell.pack(fill="both", expand=True, padx=10, pady=10)
        shell.grid_columnconfigure(1, weight=1)
        shell.grid_rowconfigure(0, weight=1)
        self._build_sidebar(shell)

        self.content = ctk.CTkFrame(shell, fg_color=PANEL, corner_radius=22, border_width=1, border_color=LINE)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)
        self.render_active_view()

    def _build_sidebar(self, parent):
        sidebar = ctk.CTkFrame(parent, width=260, fg_color="#f8fbff", corner_radius=18, border_width=1, border_color=LINE)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(3, weight=1)

        logo = ctk.CTkFrame(sidebar, fg_color=PANEL, corner_radius=14)
        logo.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 16))
        ctk.CTkLabel(logo, text="UMS", text_color="#3730a3", font=("Segoe UI", 34, "bold")).pack(pady=(14, 0))
        ctk.CTkLabel(logo, text="Gestión Documental", text_color=MUTED, font=("Segoe UI", 12, "bold")).pack(pady=(0, 14))

        ctk.CTkLabel(sidebar, text=self.session_label(), text_color=TEXT, font=("Segoe UI", 13, "bold"), wraplength=215).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 14))
        nav = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav.grid(row=2, column=0, sticky="ew", padx=12)
        self._nav_button(nav, "Gestión documental", "documents").pack(fill="x", pady=4)
        self._nav_button(nav, "Dashboard", "dashboard").pack(fill="x", pady=4)
        self._nav_button(nav, "Datos", "data").pack(fill="x", pady=4)

        bottom = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom.grid(row=4, column=0, sticky="ew", padx=12, pady=(0, 12))
        if auth.can_edit(self.session):
            ctk.CTkButton(bottom, text="Agregar documento", height=42, corner_radius=12, fg_color=BLUE, command=self.open_document_form).pack(fill="x", pady=(0, 8))
        ctk.CTkButton(bottom, text="Cerrar sesión", height=42, corner_radius=12, fg_color="#e2e8f0", text_color=TEXT, hover_color="#cbd5e1", command=self.logout).pack(fill="x")

    def _nav_button(self, parent, text, view):
        active = self.active_view == view
        return ctk.CTkButton(
            parent,
            text=text,
            anchor="w",
            height=42,
            corner_radius=12,
            fg_color=BLUE if active else "#edf4ff",
            hover_color="#1d4ed8" if active else "#dbeafe",
            text_color="#ffffff" if active else TEXT,
            command=lambda: self.set_active_view(view),
        )

    def set_active_view(self, view):
        self.active_view = view
        self.show_main()

    def render_active_view(self):
        for widget in self.content.winfo_children():
            widget.destroy()
        if self.active_view == "dashboard":
            self.documents_view = None
            DashboardView(self).render()
        elif self.active_view == "data":
            self.documents_view = None
            DataView(self).render()
        else:
            self.documents_view = DocumentsView(self)
            self.documents_view.render()

    def open_document_form(self):
        if not self.documents_view:
            self.active_view = "documents"
            self.show_main()
        self.documents_view.open_document_form()

    def on_document_saved(self, document):
        self.selected_document_id = document["id"]
        self.active_view = "documents"
        self.show_main()

    def logout(self):
        self.session = None
        self.active_view = "documents"
        self.selected_document_id = None
        self.query_var.set("")
        self.service_filter_var.set("Todos")
        self.type_filter_var.set("Todos")
        self.dashboard_type_var.set("Todos")
        self.passwords_unlocked = False
        self.show_login()

    def session_label(self):
        if auth.can_edit(self.session):
            return "Administrador"
        service = find_service(self.session["service_code"])
        return service_label(service) if service else "Servicio"
