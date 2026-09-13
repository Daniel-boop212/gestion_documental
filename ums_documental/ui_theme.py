import os
import platform
import subprocess
from tkinter import ttk

import customtkinter as ctk


BLUE = "#2563eb"
GREEN = "#16a34a"
ORANGE = "#f59e0b"
RED = "#dc2626"
PURPLE = "#7c3aed"
CYAN = "#0ea5e9"
SLATE = "#64748b"
TEXT = "#0f172a"
MUTED = "#64748b"
LINE = "#dbe4ee"
BG = "#f3f6fb"
PANEL = "#ffffff"


CHART_COLORS = [BLUE, GREEN, ORANGE, RED, PURPLE, CYAN, "#14b8a6", "#84cc16", "#ec4899", SLATE]


def configure_app_theme(root):
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    root.configure(fg_color=BG)


def configure_tree_style(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Modern.Treeview",
        background=PANEL,
        fieldbackground=PANEL,
        foreground=TEXT,
        rowheight=38,
        borderwidth=0,
        font=("Segoe UI", 10),
    )
    style.configure(
        "Modern.Treeview.Heading",
        background="#eaf2ff",
        foreground="#0b2e7a",
        relief="flat",
        padding=(12, 12),
        font=("Segoe UI", 10, "bold"),
    )
    style.map("Modern.Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", TEXT)])


def darken(hex_color, amount=25):
    value = hex_color.lstrip("#")
    red = max(int(value[0:2], 16) - amount, 0)
    green = max(int(value[2:4], 16) - amount, 0)
    blue = max(int(value[4:6], 16) - amount, 0)
    return f"#{red:02x}{green:02x}{blue:02x}"


def open_file(path):
    if platform.system() == "Windows":
        os.startfile(path)
    elif platform.system() == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])
