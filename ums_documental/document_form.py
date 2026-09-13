import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .catalogs import DOCUMENT_TYPES, SERVICES, document_type_label, find_document_type, find_service, service_label
from .ui_components import ModernDateField
from .ui_theme import BG, BLUE, LINE, PANEL, SLATE, TEXT


class DocumentForm(ctk.CTkToplevel):
    def __init__(self, parent, store, document, on_save):
        super().__init__(parent)
        self.store = store
        self.document = document
        self.on_save = on_save
        self.pdf_source = ""
        self.title("Editar documento" if document else "Nuevo documento")
        self.geometry("820x720")
        self.minsize(760, 620)
        self.configure(fg_color=BG)
        self.transient(parent)
        self.grab_set()
        self._build()
        self._refresh_code()

    def _build(self):
        panel = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=18, border_width=1, border_color=LINE)
        panel.pack(fill="both", expand=True, padx=18, pady=18)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="Editar documento" if self.document else "Nuevo documento", text_color=TEXT, font=("Segoe UI", 24, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkButton(header, text="Cerrar", width=90, fg_color="#e2e8f0", text_color=TEXT, hover_color="#cbd5e1", command=self.destroy).grid(row=0, column=1)

        scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        scroll.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 12))
        scroll.grid_columnconfigure(1, weight=1)

        self.service_var = tk.StringVar(value=self._initial_service())
        self.type_var = tk.StringVar(value=self._initial_type())
        self.code_var = tk.StringVar()
        self.name_var = tk.StringVar(value=self.document_value("name"))
        self.pdf_var = tk.StringVar(value=self.document_value("pdf_name"))
        self.elaboration_date_var = tk.StringVar(value=self.document_value("elaboration_date"))
        self.review_date_var = tk.StringVar(value=self.document_value("review_date"))
        self.approval_date_var = tk.StringVar(value=self.document_value("approval_date"))
        self.approved_var = tk.StringVar(value=self.document_value("approved") or "No")
        self.adopted_var = tk.StringVar(value=self.document_value("adopted") or "No")
        self.effective_date_var = tk.StringVar(value=self.document_value("effective_date"))
        self.responsible_var = tk.StringVar(value=self.document_value("responsible"))
        self.next_update_date_var = tk.StringVar(value=self.document_value("next_update_date"))

        row = self._section(scroll, 0, "Identificación")
        self._combo(scroll, row, "Servicio", self.service_var, [service_label(service) for service in SERVICES], self._refresh_code)
        self._combo(scroll, row + 1, "Tipo de documento", self.type_var, [document_type_label(item) for item in DOCUMENT_TYPES], self._refresh_code)
        self._entry(scroll, row + 2, "Código del documento", self.code_var, enabled=False)
        self._entry(scroll, row + 3, "Nombre del documento", self.name_var)
        self._pdf_picker(scroll, row + 4)

        row = self._section(scroll, row + 5, "Fechas de control")
        for label, variable in [
            ("Fecha de elaboración", self.elaboration_date_var),
            ("Fecha de revisión", self.review_date_var),
            ("Fecha de aprobación", self.approval_date_var),
            ("Fecha de entrada en vigencia", self.effective_date_var),
            ("Fecha de próxima actualización", self.next_update_date_var),
        ]:
            self._date(scroll, row, label, variable)
            row += 1

        row = self._section(scroll, row, "Aprobación y adopción")
        self._combo(scroll, row, "Se aprueba", self.approved_var, ["Sí", "No"])
        self._combo(scroll, row + 1, "Se adopta", self.adopted_var, ["Sí", "No"])
        self._entry(scroll, row + 2, "Responsable de implementación", self.responsible_var)

        actions = ctk.CTkFrame(panel, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="e", padx=22, pady=(0, 20))
        ctk.CTkButton(actions, text="Cancelar", width=110, height=40, corner_radius=12, fg_color="#e2e8f0", text_color=TEXT, hover_color="#cbd5e1", command=self.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(actions, text="Guardar", width=120, height=40, corner_radius=12, fg_color=BLUE, hover_color="#1d4ed8", command=self.save).pack(side="right")

    def _section(self, parent, row, text):
        ctk.CTkLabel(parent, text=text, text_color=TEXT, font=("Segoe UI", 16, "bold")).grid(row=row, column=0, columnspan=2, sticky="w", pady=(18, 8))
        return row + 1

    def _field_label(self, parent, row, text):
        ctk.CTkLabel(parent, text=text, text_color=TEXT, font=("Segoe UI", 13, "bold")).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=7)

    def _entry(self, parent, row, label, variable, enabled=True):
        self._field_label(parent, row, label)
        ctk.CTkEntry(parent, textvariable=variable, height=40, corner_radius=12, border_color=LINE, fg_color="#fbfdff" if enabled else "#eef2f7", state="normal" if enabled else "disabled").grid(row=row, column=1, sticky="ew", pady=7)

    def _date(self, parent, row, label, variable):
        self._field_label(parent, row, label)
        ModernDateField(parent, variable, enabled=True).grid(row=row, column=1, sticky="ew", pady=7)

    def _combo(self, parent, row, label, variable, values, callback=None):
        self._field_label(parent, row, label)
        ctk.CTkComboBox(parent, variable=variable, values=values, height=40, corner_radius=12, border_color=LINE, command=lambda _value: callback() if callback else None).grid(row=row, column=1, sticky="ew", pady=7)

    def _pdf_picker(self, parent, row):
        self._field_label(parent, row, "Cargar PDF")
        file_row = ctk.CTkFrame(parent, fg_color="transparent")
        file_row.grid(row=row, column=1, sticky="ew", pady=7)
        file_row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(file_row, textvariable=self.pdf_var, height=40, corner_radius=12, border_color=LINE, fg_color="#eef2f7", state="disabled").grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ctk.CTkButton(file_row, text="Buscar", width=95, height=40, corner_radius=12, fg_color=SLATE, command=self.pick_pdf).grid(row=0, column=1)

    def pick_pdf(self):
        path = filedialog.askopenfilename(title="Seleccionar PDF", filetypes=[("Archivos PDF", "*.pdf")])
        if path:
            self.pdf_source = path
            self.pdf_var.set(Path(path).name)

    def _refresh_code(self):
        service_code = self.service_var.get().split(" - ", 1)[0]
        type_code = self.type_var.get().split(" - ", 1)[0]
        self.code_var.set(self.store.preview_code(service_code, type_code, self.document))

    def save(self):
        if not self.name_var.get().strip():
            messagebox.showerror("Dato obligatorio", "El nombre del documento es obligatorio.")
            return
        if not self.document and not self.pdf_source:
            messagebox.showerror("PDF obligatorio", "Debes cargar un PDF para crear el documento.")
            return
        if self.pdf_source and Path(self.pdf_source).suffix.lower() != ".pdf":
            messagebox.showerror("Archivo inválido", "El archivo debe estar en formato PDF.")
            return

        payload = {
            "id": self.document.get("id") if self.document else "",
            "service_code": self.service_var.get().split(" - ", 1)[0],
            "document_type_code": self.type_var.get().split(" - ", 1)[0],
            "name": self.name_var.get().strip(),
            "elaboration_date": self.elaboration_date_var.get().strip(),
            "review_date": self.review_date_var.get().strip(),
            "approval_date": self.approval_date_var.get().strip(),
            "approved": self.approved_var.get(),
            "adopted": self.adopted_var.get(),
            "effective_date": self.effective_date_var.get().strip(),
            "responsible": self.responsible_var.get().strip(),
            "next_update_date": self.next_update_date_var.get().strip(),
        }
        try:
            saved = self.store.save_document(payload, self.pdf_source or None)
        except ValueError as error:
            messagebox.showerror("No se pudo guardar", str(error))
            return
        self.on_save(saved)
        self.destroy()

    def _initial_service(self):
        code = self.document_value("service_code") or SERVICES[0]["code"]
        return service_label(find_service(code) or SERVICES[0])

    def _initial_type(self):
        code = self.document_value("document_type_code") or DOCUMENT_TYPES[0]["code"]
        return document_type_label(find_document_type(code) or DOCUMENT_TYPES[0])

    def document_value(self, key):
        return self.document.get(key, "") if self.document else ""
