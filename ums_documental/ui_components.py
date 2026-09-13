import customtkinter as ctk

from .ui_theme import BLUE, LINE, MUTED, PANEL, TEXT, darken
from .widgets import CalendarPopup, TkCalendar, TkCalendarPopup


class ModernDateField(ctk.CTkFrame):
    def __init__(self, parent, variable, enabled=True):
        super().__init__(parent, fg_color="transparent")
        self.variable = variable
        self.enabled = enabled
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(
            self,
            textvariable=variable,
            height=38,
            corner_radius=10,
            border_color=LINE,
            fg_color="#eef2f7",
            state="disabled",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        state = "normal" if enabled else "disabled"
        ctk.CTkButton(
            self,
            text="Elegir",
            width=80,
            height=38,
            corner_radius=10,
            fg_color=BLUE,
            state=state,
            command=self.open_calendar,
        ).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(
            self,
            text="Limpiar",
            width=80,
            height=38,
            corner_radius=10,
            fg_color="#e2e8f0",
            text_color=TEXT,
            hover_color="#cbd5e1",
            state=state,
            command=self.clear,
        ).grid(row=0, column=2)

    def open_calendar(self):
        if self.enabled:
            TkCalendarPopup(self, self.variable) if TkCalendar else CalendarPopup(self, self.variable)

    def clear(self):
        if self.enabled:
            self.variable.set("")


def page_header(parent, title, subtitle):
    top = ctk.CTkFrame(parent, fg_color="transparent")
    top.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 12))
    ctk.CTkLabel(top, text=title, text_color=TEXT, font=("Segoe UI", 26, "bold")).pack(anchor="w")
    ctk.CTkLabel(top, text=subtitle, text_color=MUTED, font=("Segoe UI", 13)).pack(anchor="w", pady=(2, 0))


def action_button(parent, text, color, command, width=132):
    return ctk.CTkButton(
        parent,
        text=text,
        width=width,
        height=40,
        corner_radius=10,
        fg_color=color,
        hover_color=darken(color),
        command=command,
    )


def field_label(parent, text):
    return ctk.CTkLabel(parent, text=text, text_color=TEXT, font=("Segoe UI", 13, "bold"))


def entry(parent, variable, enabled=True, height=38):
    return ctk.CTkEntry(
        parent,
        textvariable=variable,
        height=height,
        corner_radius=10,
        border_color=LINE,
        fg_color="#fbfdff" if enabled else "#eef2f7",
        text_color=TEXT,
        state="normal" if enabled else "disabled",
    )


def stat_card(parent, label, value, color, column):
    card = ctk.CTkFrame(parent, height=92, fg_color=PANEL, corner_radius=16, border_width=2, border_color=color)
    card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 10, 0))
    parent.grid_columnconfigure(column, weight=1)
    ctk.CTkLabel(card, text=label, text_color=MUTED, font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=18, pady=(14, 0))
    ctk.CTkLabel(card, text=str(value), text_color=color, font=("Segoe UI", 28, "bold")).pack(anchor="w", padx=18, pady=(4, 10))
    return card
