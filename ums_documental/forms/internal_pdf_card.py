from datetime import date
from pathlib import Path

from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import QDateEdit, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class InternalPdfCard(QFrame):
    def __init__(self, file, on_save_expiry, on_open, on_delete, parent=None):
        super().__init__(parent)
        self.file = file
        self.setStyleSheet("QFrame { background: #fffdf8; border: 1px solid #e2e8f0; border-left: 5px solid #7c8da5; border-radius: 9px; }")
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(9)

        top = QHBoxLayout()
        filename = QLabel(file.get("name") or Path(file.get("path", "")).name)
        filename.setWordWrap(True)
        filename.setStyleSheet("font-weight: 700; color: #0f172a; border: none;")
        self.status = QLabel()
        self.status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(filename, 1)
        top.addWidget(self.status)
        root.addLayout(top)

        controls = QHBoxLayout()
        uploaded = QLabel(f"Cargado: {file.get('uploaded_at', '').replace('T', ' ')}")
        uploaded.setStyleSheet("color: #64748b; font-size: 11px; border: none;")
        controls.addWidget(uploaded, 1)
        controls.addWidget(QLabel("Vencimiento"))
        self.expiry = QDateEdit()
        self.expiry.setCalendarPopup(True)
        self.expiry.setDisplayFormat("dd/MM/yyyy")
        expiry_date = QDate.fromString(file.get("expires_on", ""), "yyyy-MM-dd")
        self.expiry.setDate(expiry_date if expiry_date.isValid() else QDate.currentDate())
        controls.addWidget(self.expiry)
        save = QPushButton("Guardar fecha")
        save.setCursor(Qt.CursorShape.PointingHandCursor)
        save.setStyleSheet("QPushButton { background: #eaf2ff; color: #1d4ed8; border: none; border-radius: 7px; padding: 7px 10px; font-weight: 700; } QPushButton:hover { background: #dbeafe; }")
        save.clicked.connect(lambda: on_save_expiry(file["id"], self.expiry.date().toString("yyyy-MM-dd")))
        controls.addWidget(save)
        root.addLayout(controls)

        actions = QHBoxLayout()
        open_button = QPushButton("Abrir PDF")
        open_button.clicked.connect(lambda: on_open(file["id"]))
        remove_button = QPushButton("Quitar")
        remove_button.setStyleSheet("QPushButton { background: transparent; color: #b91c1c; border: none; padding: 6px 8px; font-weight: 700; } QPushButton:hover { background: #fef2f2; }")
        remove_button.clicked.connect(lambda: on_delete(file["id"]))
        actions.addWidget(open_button)
        actions.addWidget(remove_button)
        actions.addStretch()
        root.addLayout(actions)
        self.set_expiry_status()

    def set_expiry_status(self):
        raw = self.file.get("expires_on", "")
        if not raw:
            text, foreground, background = "Fecha pendiente", "#b45309", "#fff7ed"
        else:
            try:
                due = date.fromisoformat(raw)
            except ValueError:
                text, foreground, background = "Fecha no válida", "#b91c1c", "#fef2f2"
            else:
                days = (due - date.today()).days
                if days < 0:
                    text, foreground, background = f"Venció hace {abs(days)} días", "#b91c1c", "#fef2f2"
                elif days == 0:
                    text, foreground, background = "Vence hoy", "#b45309", "#fff7ed"
                elif days <= 30:
                    text, foreground, background = f"Vence en {days} días", "#b45309", "#fff7ed"
                else:
                    text, foreground, background = f"Vence el {due.strftime('%d/%m/%Y')}", "#15803d", "#f0fdf4"
        self.status.setText(text)
        self.status.setStyleSheet(f"background: {background}; color: {foreground}; border: none; border-radius: 9px; padding: 4px 9px; font-size: 11px; font-weight: 700;")
