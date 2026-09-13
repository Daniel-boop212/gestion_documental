import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from . import auth
from .catalogs import SERVICES, service_label
from .security import verify_login
from .ui_theme import BG, BLUE, LINE, MUTED, PANEL, TEXT


def render_login(app):
    app.clear()
    wrapper = ctk.CTkFrame(app, fg_color=BG, corner_radius=0)
    wrapper.pack(fill="both", expand=True, padx=22, pady=22)
    wrapper.grid_columnconfigure(0, weight=0)
    wrapper.grid_columnconfigure(1, weight=1)
    wrapper.grid_rowconfigure(0, weight=1)

    hero = ctk.CTkFrame(wrapper, width=390, fg_color=PANEL, corner_radius=22, border_width=1, border_color=LINE)
    hero.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
    hero.grid_propagate(False)
    logo = ctk.CTkFrame(hero, fg_color="#f8fbff", corner_radius=18, border_width=1, border_color=LINE)
    logo.pack(fill="x", padx=22, pady=(22, 16))
    ctk.CTkLabel(logo, text="UMS", text_color="#3730a3", font=("Segoe UI", 44, "bold")).pack(pady=(18, 0))
    ctk.CTkLabel(logo, text="CLINICA SANTANA", text_color=MUTED, font=("Segoe UI", 13, "bold")).pack(pady=(0, 18))
    side_panel = ctk.CTkFrame(hero, fg_color="#fbfdff", corner_radius=16, border_width=1, border_color=LINE)
    side_panel.pack(fill="both", expand=True, padx=22, pady=(0, 16))
    ctk.CTkLabel(side_panel, text="Gestión documental por procesos", text_color=TEXT, wraplength=285, justify="left", font=("Segoe UI", 20, "bold")).pack(anchor="nw", padx=20, pady=(22, 8))
    ctk.CTkLabel(side_panel, text="Acceso local con permisos por administrador o servicio.", text_color=MUTED, wraplength=300, justify="left", font=("Segoe UI", 13)).pack(anchor="nw", padx=20)

    card = ctk.CTkFrame(wrapper, fg_color=PANEL, corner_radius=22, border_width=1, border_color=LINE)
    card.grid(row=0, column=1, sticky="nsew")
    card.grid_columnconfigure(0, weight=1)
    card.grid_rowconfigure(0, weight=1)

    form = ctk.CTkFrame(card, fg_color="transparent")
    form.grid(row=0, column=0, sticky="", padx=70, pady=50)
    form.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(form, text="Iniciar sesión", text_color=TEXT, font=("Segoe UI", 30, "bold")).grid(row=0, column=0, sticky="w")
    ctk.CTkLabel(form, text="El administrador ve todo; los servicios solo consultan documentos propios.", text_color=MUTED, wraplength=520, justify="left", font=("Segoe UI", 14)).grid(row=1, column=0, sticky="w", pady=(6, 24))

    role_var = tk.StringVar(value="admin")
    service_var = tk.StringVar(value=service_label(SERVICES[0]))
    password_var = tk.StringVar()
    role_segment = ctk.CTkSegmentedButton(form, values=["Administrador", "Servicio"], height=40, corner_radius=12)
    role_segment.grid(row=2, column=0, sticky="ew", pady=(0, 18))

    service_frame = ctk.CTkFrame(form, fg_color="transparent")
    service_frame.grid_columnconfigure(0, weight=1)
    ctk.CTkLabel(service_frame, text="Servicio", text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 6))
    ctk.CTkComboBox(service_frame, variable=service_var, values=[service_label(service) for service in SERVICES], height=42, corner_radius=12, border_color=LINE, fg_color=PANEL, dropdown_fg_color=PANEL, text_color=TEXT).grid(row=1, column=0, sticky="ew")

    ctk.CTkLabel(form, text="Contraseña", text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=4, column=0, sticky="w", pady=(0, 6))
    ctk.CTkEntry(form, textvariable=password_var, show="*", height=42, corner_radius=12, border_color=LINE).grid(row=5, column=0, sticky="ew")

    def set_role(value):
        role = "admin" if value == "Administrador" else "service"
        role_var.set(role)
        if role == "service":
            service_frame.grid(row=3, column=0, sticky="ew", pady=(0, 18))
        else:
            service_frame.grid_remove()

    def submit():
        role = role_var.get()
        service_code = service_var.get().split(" - ", 1)[0] if role == "service" else None
        if not verify_login(role, password_var.get(), service_code):
            messagebox.showerror("Acceso denegado", "La contraseña no corresponde al perfil seleccionado.")
            return
        app.session = auth.admin_session() if role == "admin" else auth.service_session(service_code)
        app.active_view = "documents"
        app.selected_document_id = None
        app.show_main()

    role_segment.configure(command=set_role)
    role_segment.set("Administrador")
    set_role("Administrador")
    ctk.CTkButton(form, text="Entrar", height=44, corner_radius=12, fg_color=BLUE, hover_color="#1d4ed8", command=submit).grid(row=6, column=0, sticky="ew", pady=(26, 0))
