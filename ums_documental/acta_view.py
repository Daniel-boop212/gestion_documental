from pathlib import Path
from tkinter import filedialog, messagebox
import tkinter as tk

import customtkinter as ctk

from . import auth
from .actas import ACTA_APPROVAL, ACTA_LABELS, ACTA_SOCIALIZATION, acta_from_document
from .ui_components import ModernDateField, entry, field_label
from .ui_theme import BLUE, GREEN, LINE, MUTED, PANEL, SLATE, TEXT, open_file


class ActaTabs:
    def __init__(self, app):
        self.app = app

    def render_empty(self):
        for tab in (self.app.approval_tab, self.app.socialization_tab):
            for widget in tab.winfo_children():
                widget.destroy()
            ctk.CTkLabel(tab, text="Selecciona un documento para diligenciar esta acta.", text_color=MUTED).pack(anchor="w", padx=14, pady=18)

    def render_selected(self):
        document = self.app.store.get_document(self.app.selected_document_id)
        if not document:
            self.render_empty()
            return
        self._render_tab(self.app.approval_tab, document, ACTA_APPROVAL)
        self._render_tab(self.app.socialization_tab, document, ACTA_SOCIALIZATION)

    def _render_tab(self, tab, document, kind):
        for widget in tab.winfo_children():
            widget.destroy()
        can_edit = auth.can_edit(self.app.session)
        acta = acta_from_document(document, kind)
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(tab, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=10, pady=(12, 8))
        ctk.CTkLabel(head, text=f"{ACTA_LABELS[kind]} - {document['code']}", text_color=TEXT, font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ctk.CTkLabel(head, text=document["name"], text_color=MUTED, font=("Segoe UI", 13)).pack(anchor="w")

        panel = ctk.CTkFrame(tab, fg_color=PANEL, corner_radius=16, border_width=1, border_color=LINE)
        panel.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        panel.grid_columnconfigure(1, weight=1)
        panel.grid_rowconfigure(4, weight=1)

        variables = {
            "date": tk.StringVar(value=acta.get("date", "")),
            "approval_responsible": tk.StringVar(value=acta.get("approval_responsible", "")),
            "implementation_responsible": tk.StringVar(value=acta.get("implementation_responsible", "") or document.get("responsible", "")),
            "signature_name": tk.StringVar(value=acta.get("signature_name", "")),
            "pdf_name": tk.StringVar(value=acta.get("pdf_name", "")),
        }
        self.app.acta_vars[kind] = variables

        field_label(panel, "Fecha").grid(row=0, column=0, sticky="w", padx=18, pady=(18, 8))
        ModernDateField(panel, variables["date"], enabled=can_edit).grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=(18, 8))
        field_label(panel, "Responsable de la aprobación").grid(row=1, column=0, sticky="w", padx=18, pady=8)
        entry(panel, variables["approval_responsible"], enabled=can_edit).grid(row=1, column=1, sticky="ew", padx=(0, 18), pady=8)
        field_label(panel, "Responsable de la implementación").grid(row=2, column=0, sticky="w", padx=18, pady=8)
        entry(panel, variables["implementation_responsible"], enabled=can_edit).grid(row=2, column=1, sticky="ew", padx=(0, 18), pady=8)
        field_label(panel, "Firma del responsable").grid(row=3, column=0, sticky="w", padx=18, pady=8)

        file_row = ctk.CTkFrame(panel, fg_color="transparent")
        file_row.grid(row=3, column=1, sticky="ew", padx=(0, 18), pady=8)
        file_row.grid_columnconfigure(0, weight=1)
        entry(file_row, variables["signature_name"], enabled=False).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        if can_edit:
            ctk.CTkButton(file_row, text="Buscar imagen", width=130, height=38, corner_radius=10, fg_color=SLATE, command=lambda: self.pick_signature(kind)).grid(row=0, column=1)

        field_label(panel, "Observaciones").grid(row=4, column=0, sticky="nw", padx=18, pady=8)
        observations = ctk.CTkTextbox(panel, height=150, corner_radius=12, border_width=1, border_color=LINE, fg_color="#fbfdff")
        observations.insert("1.0", acta.get("observations", ""))
        if not can_edit:
            observations.configure(state="disabled")
        observations.grid(row=4, column=1, sticky="nsew", padx=(0, 18), pady=8)
        self.app.acta_texts[kind] = observations

        field_label(panel, "PDF exportado").grid(row=5, column=0, sticky="w", padx=18, pady=(8, 18))
        pdf_row = ctk.CTkFrame(panel, fg_color="transparent")
        pdf_row.grid(row=5, column=1, sticky="ew", padx=(0, 18), pady=(8, 18))
        pdf_row.grid_columnconfigure(0, weight=1)
        entry(pdf_row, variables["pdf_name"], enabled=False).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        pdf_exists = acta.get("pdf_path") and Path(acta["pdf_path"]).exists()
        ctk.CTkButton(pdf_row, text="Abrir", width=90, height=38, corner_radius=10, fg_color=SLATE if pdf_exists else "#cbd5e1", state="normal" if pdf_exists else "disabled", command=lambda: self.open_pdf(kind)).grid(row=0, column=1)

        actions = ctk.CTkFrame(tab, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="e", padx=10, pady=(0, 8))
        if can_edit:
            ctk.CTkButton(actions, text="Guardar acta", width=130, height=40, corner_radius=12, fg_color=BLUE, command=lambda: self.save(kind)).pack(side="right", padx=(8, 0))
            ctk.CTkButton(actions, text="Exportar PDF", width=130, height=40, corner_radius=12, fg_color=GREEN, command=lambda: self.export(kind)).pack(side="right")

    def pick_signature(self, kind):
        path = filedialog.askopenfilename(title="Seleccionar firma", filetypes=[("Imágenes", "*.png *.jpg *.jpeg"), ("PNG", "*.png"), ("JPG", "*.jpg *.jpeg")])
        if path:
            self.app.acta_signature_sources[kind] = path
            self.app.acta_vars[kind]["signature_name"].set(Path(path).name)

    def save(self, kind, notify=True):
        document = self.app.store.get_document(self.app.selected_document_id)
        if not document:
            return None
        try:
            saved = self.app.store.save_acta(document["id"], kind, self._payload(kind), self.app.acta_signature_sources.get(kind))
        except ValueError as error:
            messagebox.showerror("No se pudo guardar el acta", str(error))
            return None
        self.app.selected_document_id = saved["id"]
        self.render_selected()
        if notify:
            messagebox.showinfo("Acta guardada", f"{ACTA_LABELS[kind]} guardada correctamente.")
        return saved

    def export(self, kind):
        saved = self.save(kind, notify=False)
        if not saved:
            return
        try:
            path = self.app.store.export_acta(saved["id"], kind)
        except Exception as error:
            messagebox.showerror("No se pudo exportar", str(error))
            return
        self.render_selected()
        messagebox.showinfo("PDF exportado", f"El PDF quedó guardado en:\n{path}")

    def open_pdf(self, kind):
        document = self.app.store.get_document(self.app.selected_document_id)
        if document:
            acta = acta_from_document(document, kind)
            if acta.get("pdf_path") and Path(acta["pdf_path"]).exists():
                open_file(acta["pdf_path"])

    def _payload(self, kind):
        variables = self.app.acta_vars[kind]
        return {
            "date": variables["date"].get().strip(),
            "approval_responsible": variables["approval_responsible"].get().strip(),
            "implementation_responsible": variables["implementation_responsible"].get().strip(),
            "observations": self.app.acta_texts[kind].get("1.0", "end").strip(),
        }
