import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import auth
from .catalogs import SERVICES, service_label
from .security import password_rows, update_passwords, verify_master_password
from .ui_components import page_header
from .ui_theme import BLUE, GREEN, LINE, MUTED, PANEL, SLATE, TEXT, darken


class DataView:
    def __init__(self, app):
        self.app = app
        self.excel_service_var = tk.StringVar(value="Todos")
        self.master_password_var = tk.StringVar()
        organization = self.app.store.organization_settings()
        self.organization_name_var = tk.StringVar(value=organization.get("name", "Clinica"))
        self.logo_name_var = tk.StringVar(value=organization.get("logo_name", "logo_clinica.png"))
        self.logo_source = ""

    def render(self):
        page_header(self.app.content, "Datos", "Importa datos, exporta Excel y administra contraseñas.")
        body = ctk.CTkScrollableFrame(self.app.content, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=24, pady=(0, 24))
        body.grid_columnconfigure((0, 1), weight=1)

        if not auth.can_edit(self.app.session):
            card = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
            card.grid(row=0, column=0, sticky="nsew")
            ctk.CTkLabel(card, text="Acceso restringido", text_color=TEXT, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(18, 8))
            ctk.CTkLabel(card, text="Solo el administrador puede importar datos, exportar Excel y administrar contraseñas.", text_color=MUTED, wraplength=420, justify="left", font=("Segoe UI", 13)).pack(anchor="w", padx=18, pady=(0, 18))
            return

        self._data_card(body, "Exportar datos", "Crea un ZIP con documentos, PDFs, firmas, actas, consecutivo global y contraseñas.", "Exportar ZIP", BLUE, self.export_data).grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 14))
        self._data_card(body, "Importar datos", "Carga un ZIP exportado por la app. Antes de reemplazar datos actuales crea una copia de seguridad.", "Importar ZIP", GREEN, self.import_data).grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=(0, 14))
        self._excel_card(body).grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=(0, 14))
        self._organization_card(body).grid(row=1, column=1, sticky="nsew", padx=(10, 0), pady=(0, 14))
        self._password_card(body).grid(row=2, column=0, columnspan=2, sticky="ew")

    def _data_card(self, parent, title, text, button_text, color, command):
        card = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        ctk.CTkLabel(card, text=title, text_color=TEXT, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(18, 8))
        ctk.CTkLabel(card, text=text, text_color=MUTED, wraplength=520, justify="left", font=("Segoe UI", 13)).pack(anchor="w", padx=18)
        ctk.CTkButton(card, text=button_text, height=40, corner_radius=12, fg_color=color, hover_color=darken(color), command=command).pack(anchor="w", padx=18, pady=(18, 18))
        return card

    def _excel_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        ctk.CTkLabel(card, text="Exportar Excel", text_color=TEXT, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(18, 8))
        ctk.CTkLabel(card, text="Genera un .xlsx con los campos principales. Puedes exportar todos los servicios o solo uno.", text_color=MUTED, wraplength=520, justify="left", font=("Segoe UI", 13)).pack(anchor="w", padx=18)
        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=18, pady=(16, 0))
        form.grid_columnconfigure(0, weight=1)
        ctk.CTkComboBox(
            form,
            variable=self.excel_service_var,
            values=["Todos"] + [service_label(service) for service in SERVICES],
            height=40,
            corner_radius=12,
            border_color=LINE,
        ).grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(form, text="Exportar Excel", height=40, corner_radius=12, fg_color=GREEN, hover_color=darken(GREEN), command=self.export_excel).grid(row=0, column=1)
        return card

    def _organization_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        ctk.CTkLabel(card, text="Datos institucionales", text_color=TEXT, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(18, 8))
        ctk.CTkLabel(card, text="Estos datos se usan en los PDF de actas. El logo se copia a la carpeta interna de la app.", text_color=MUTED, wraplength=520, justify="left", font=("Segoe UI", 13)).pack(anchor="w", padx=18)

        form = ctk.CTkFrame(card, fg_color="transparent")
        form.pack(fill="x", padx=18, pady=(16, 0))
        form.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(form, text="Nombre", text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 10), pady=6)
        ctk.CTkEntry(form, textvariable=self.organization_name_var, height=38, corner_radius=10, border_color=LINE).grid(row=0, column=1, columnspan=2, sticky="ew", pady=6)

        ctk.CTkLabel(form, text="Logo", text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=1, column=0, sticky="w", padx=(0, 10), pady=6)
        ctk.CTkEntry(form, textvariable=self.logo_name_var, height=38, corner_radius=10, border_color=LINE, fg_color="#eef2f7", state="disabled").grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=6)
        ctk.CTkButton(form, text="Elegir", width=88, height=38, corner_radius=10, fg_color=SLATE, hover_color=darken(SLATE), command=self.pick_logo).grid(row=1, column=2, pady=6)
        ctk.CTkButton(card, text="Guardar datos", height=40, corner_radius=12, fg_color=BLUE, hover_color=darken(BLUE), command=self.save_organization).pack(anchor="w", padx=18, pady=(18, 18))
        return card

    def _password_card(self, parent):
        card = ctk.CTkFrame(parent, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        ctk.CTkLabel(card, text="Seguridad", text_color=TEXT, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(18, 8))
        ctk.CTkLabel(card, text="La clave maestra no se modifica desde la app. Sirve para consultar y cambiar las contraseñas de acceso.", text_color=MUTED, wraplength=850, justify="left", font=("Segoe UI", 13)).pack(anchor="w", padx=18)

        unlock = ctk.CTkFrame(card, fg_color="transparent")
        unlock.pack(fill="x", padx=18, pady=(16, 10))
        unlock.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(unlock, textvariable=self.master_password_var, show="*", placeholder_text="Contraseña maestra", height=40, corner_radius=12, border_color=LINE).grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkButton(unlock, text="Mostrar contraseñas", height=40, corner_radius=12, fg_color=BLUE, hover_color=darken(BLUE), command=self.unlock_passwords).grid(row=0, column=1)

        self.password_area = ctk.CTkFrame(card, fg_color="transparent")
        self.password_area.pack(fill="x", padx=18, pady=(0, 18))
        self.render_password_area()
        return card

    def render_password_area(self):
        for widget in self.password_area.winfo_children():
            widget.destroy()
        if not getattr(self.app, "passwords_unlocked", False):
            return

        table = ctk.CTkScrollableFrame(self.password_area, fg_color="#f8fbff", corner_radius=12, border_width=1, border_color=LINE, height=210)
        table.pack(fill="x", pady=(4, 12))
        table.grid_columnconfigure(0, weight=1)
        table.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(table, text="Usuario", text_color=TEXT, font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", padx=12, pady=(10, 6))
        ctk.CTkLabel(table, text="Contraseña", text_color=TEXT, font=("Segoe UI", 12, "bold")).grid(row=0, column=1, sticky="w", padx=12, pady=(10, 6))
        for row_index, (_key, label, password) in enumerate(password_rows(), start=1):
            ctk.CTkLabel(table, text=label, text_color=TEXT, font=("Segoe UI", 12), anchor="w").grid(row=row_index, column=0, sticky="ew", padx=12, pady=4)
            ctk.CTkLabel(table, text=password, text_color=TEXT, font=("Segoe UI", 12, "bold"), anchor="w").grid(row=row_index, column=1, sticky="ew", padx=12, pady=4)
        ctk.CTkButton(self.password_area, text="Modificar contraseñas", height=40, corner_radius=12, fg_color=SLATE, hover_color=darken(SLATE), command=self.open_password_editor).pack(anchor="w")

    def unlock_passwords(self):
        if not verify_master_password(self.master_password_var.get()):
            messagebox.showerror("Acceso denegado", "La contraseña maestra no es correcta.")
            return
        self.app.passwords_unlocked = True
        self.render_password_area()

    def open_password_editor(self):
        PasswordEditor(self.app, self.render_password_area)

    def pick_logo(self):
        path = filedialog.askopenfilename(title="Seleccionar logo", filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if path:
            self.logo_source = path
            self.logo_name_var.set(Path(path).name)

    def save_organization(self):
        try:
            organization = self.app.store.save_organization_settings(self.organization_name_var.get(), self.logo_source or None)
        except Exception as error:
            messagebox.showerror("No se pudo guardar", str(error))
            return
        self.logo_source = ""
        self.organization_name_var.set(organization.get("name", "Clinica"))
        self.logo_name_var.set(organization.get("logo_name", "logo_clinica.png"))
        messagebox.showinfo("Datos guardados", "Los PDF de actas usarán estos datos al exportarse.")

    def export_data(self):
        destination = filedialog.asksaveasfilename(title="Exportar datos", defaultextension=".zip", filetypes=[("Archivo ZIP", "*.zip")], initialfile="gestion-documental-data.zip")
        if not destination:
            return
        try:
            path = self.app.store.export_data_archive(destination)
        except Exception as error:
            messagebox.showerror("No se pudo exportar", str(error))
            return
        messagebox.showinfo("Datos exportados", f"El ZIP quedó guardado en:\n{path}")

    def import_data(self):
        source = filedialog.askopenfilename(title="Importar datos", filetypes=[("Archivo ZIP", "*.zip")])
        if not source:
            return
        if not messagebox.askyesno("Importar datos", "Esto reemplazará los datos actuales. Se creará una copia de seguridad antes de importar. ¿Continuar?"):
            return
        try:
            backup = self.app.store.import_data_archive(source)
        except Exception as error:
            messagebox.showerror("No se pudo importar", str(error))
            return
        self.app.selected_document_id = None
        self.app.query_var.set("")
        self.app.service_filter_var.set("Todos")
        self.app.type_filter_var.set("Todos")
        message = "Datos importados correctamente."
        if backup:
            message += f"\nCopia de seguridad:\n{backup}"
        messagebox.showinfo("Importación completa", message)
        self.app.render_active_view()

    def export_excel(self):
        selected = self.excel_service_var.get()
        service_code = "" if selected == "Todos" else selected.split(" - ", 1)[0]
        destination = filedialog.asksaveasfilename(title="Exportar Excel", defaultextension=".xlsx", filetypes=[("Archivo Excel", "*.xlsx")], initialfile="documentos.xlsx")
        if not destination:
            return
        try:
            path = self.app.store.export_documents_excel(destination, service_code)
        except Exception as error:
            messagebox.showerror("No se pudo exportar Excel", str(error))
            return
        messagebox.showinfo("Excel exportado", f"El archivo quedó guardado en:\n{path}")

class PasswordEditor(ctk.CTkToplevel):
    def __init__(self, parent, on_save):
        super().__init__(parent)
        self.on_save = on_save
        self.admin_var = tk.StringVar()
        self.service_vars = {}
        self.title("Modificar contraseñas")
        self.geometry("700x620")
        self.minsize(640, 520)
        self.configure(fg_color="#f3f6fb")
        self.transient(parent)
        self.grab_set()
        self.build()

    def build(self):
        panel = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=18, border_width=1, border_color=LINE)
        panel.pack(fill="both", expand=True, padx=18, pady=18)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="Modificar contraseñas", text_color=TEXT, font=("Segoe UI", 22, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(header, text="Cerrar", width=90, fg_color="#e2e8f0", text_color=TEXT, hover_color="#cbd5e1", command=self.destroy).grid(row=0, column=1)

        scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        scroll.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 12))
        scroll.grid_columnconfigure(1, weight=1)

        for row_index, (key, label, password) in enumerate(password_rows()):
            ctk.CTkLabel(scroll, text=label, text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=row_index, column=0, sticky="w", padx=(0, 12), pady=7)
            variable = tk.StringVar(value=password)
            if key == "admin":
                self.admin_var = variable
            else:
                self.service_vars[key] = variable
            ctk.CTkEntry(scroll, textvariable=variable, height=38, corner_radius=10, border_color=LINE).grid(row=row_index, column=1, sticky="ew", pady=7)

        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="e", padx=18, pady=(0, 18))
        ctk.CTkButton(actions, text="Guardar", height=40, corner_radius=12, fg_color=BLUE, hover_color=darken(BLUE), command=self.save).pack(side="right")

    def save(self):
        admin_password = self.admin_var.get().strip()
        service_passwords = {code: variable.get().strip() for code, variable in self.service_vars.items()}
        if not admin_password or any(not password for password in service_passwords.values()):
            messagebox.showerror("Dato obligatorio", "Ninguna contraseña puede quedar vacía.")
            return
        update_passwords(admin_password, service_passwords)
        self.on_save()
        messagebox.showinfo("Contraseñas actualizadas", "Las contraseñas se guardaron correctamente.")
        self.destroy()
