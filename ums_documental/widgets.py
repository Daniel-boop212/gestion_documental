import calendar
from datetime import date, datetime
import tkinter as tk
from tkinter import ttk

try:
    from tkcalendar import Calendar as TkCalendar
except ImportError:
    TkCalendar = None


DATE_FORMAT = "%Y-%m-%d"


class DateField(ttk.Frame):
    def __init__(self, parent, textvariable, enabled=True):
        super().__init__(parent, style="Panel.TFrame")
        self.variable = textvariable
        self.enabled = enabled
        self.columnconfigure(0, weight=1)
        state = "readonly"
        self.entry = ttk.Entry(self, textvariable=self.variable, state=state)
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        button_state = "normal" if enabled else "disabled"
        ttk.Button(self, text="Elegir", command=self.open_calendar, state=button_state).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(self, text="Limpiar", command=self.clear, state=button_state).grid(row=0, column=2)

    def open_calendar(self):
        if not self.enabled:
            return
        if TkCalendar:
            TkCalendarPopup(self, self.variable)
        else:
            CalendarPopup(self, self.variable)

    def clear(self):
        if self.enabled:
            self.variable.set("")


class TkCalendarPopup(tk.Toplevel):
    def __init__(self, parent, variable):
        super().__init__(parent)
        self.variable = variable
        self.title("Seleccionar fecha")
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        selected = parse_date(variable.get()) or date.today()
        self.calendar = TkCalendar(
            self,
            selectmode="day",
            year=selected.year,
            month=selected.month,
            day=selected.day,
            date_pattern="yyyy-mm-dd",
        )
        self.calendar.pack(padx=12, pady=12)
        actions = ttk.Frame(self)
        actions.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(actions, text="Cancelar", command=self.destroy).pack(side="right")
        ttk.Button(actions, text="Aceptar", command=self.accept).pack(side="right", padx=(0, 8))
        center_popup(self, parent)

    def accept(self):
        self.variable.set(self.calendar.get_date())
        self.destroy()


class CalendarPopup(tk.Toplevel):
    MONTHS = [
        "Enero",
        "Febrero",
        "Marzo",
        "Abril",
        "Mayo",
        "Junio",
        "Julio",
        "Agosto",
        "Septiembre",
        "Octubre",
        "Noviembre",
        "Diciembre",
    ]
    WEEKDAYS = ["L", "M", "M", "J", "V", "S", "D"]

    def __init__(self, parent, variable):
        super().__init__(parent)
        self.variable = variable
        selected = parse_date(variable.get()) or date.today()
        self.year = selected.year
        self.month = selected.month
        self.title("Seleccionar fecha")
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())
        self.grab_set()
        self.container = ttk.Frame(self, padding=12)
        self.container.pack(fill="both", expand=True)
        center_popup(self, parent)
        self.render()

    def render(self):
        for widget in self.container.winfo_children():
            widget.destroy()

        header = ttk.Frame(self.container)
        header.grid(row=0, column=0, columnspan=7, sticky="ew", pady=(0, 8))
        header.columnconfigure(1, weight=1)
        ttk.Button(header, text="<", width=3, command=self.previous_month).grid(row=0, column=0)
        ttk.Label(
            header,
            text=f"{self.MONTHS[self.month - 1]} {self.year}",
            font=("Segoe UI", 11, "bold"),
            anchor="center",
        ).grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Button(header, text=">", width=3, command=self.next_month).grid(row=0, column=2)

        for column, weekday in enumerate(self.WEEKDAYS):
            ttk.Label(
                self.container,
                text=weekday,
                anchor="center",
                font=("Segoe UI", 9, "bold"),
            ).grid(row=1, column=column, sticky="ew", padx=2, pady=2)

        month = calendar.Calendar(firstweekday=0).monthdayscalendar(self.year, self.month)
        for row_index, week in enumerate(month, start=2):
            for column, day in enumerate(week):
                if day == 0:
                    ttk.Label(self.container, text="", width=4).grid(row=row_index, column=column, padx=2, pady=2)
                    continue
                ttk.Button(
                    self.container,
                    text=str(day),
                    width=4,
                    command=lambda value=day: self.select_day(value),
                ).grid(row=row_index, column=column, padx=2, pady=2)

        actions_row = len(month) + 2
        actions = ttk.Frame(self.container)
        actions.grid(row=actions_row, column=0, columnspan=7, sticky="e", pady=(10, 0))
        ttk.Button(actions, text="Hoy", command=self.select_today).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Cancelar", command=self.destroy).pack(side="left")

    def previous_month(self):
        self.month -= 1
        if self.month == 0:
            self.month = 12
            self.year -= 1
        self.render()

    def next_month(self):
        self.month += 1
        if self.month == 13:
            self.month = 1
            self.year += 1
        self.render()

    def select_today(self):
        today = date.today()
        self.variable.set(today.strftime(DATE_FORMAT))
        self.destroy()

    def select_day(self, day):
        self.variable.set(date(self.year, self.month, day).strftime(DATE_FORMAT))
        self.destroy()


def parse_date(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT).date()
    except ValueError:
        return None


def center_popup(window, parent):
    window.update_idletasks()
    parent_root_x = parent.winfo_rootx()
    parent_root_y = parent.winfo_rooty()
    parent_width = parent.winfo_width()
    parent_height = parent.winfo_height()
    width = window.winfo_width()
    height = window.winfo_height()
    x = parent_root_x + max((parent_width - width) // 2, 0)
    y = parent_root_y + max((parent_height - height) // 2, 0)
    window.geometry(f"+{x}+{y}")
