from pathlib import Path

import pymupdf as fitz
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QDialog, QHBoxLayout, QLabel, QMessageBox, QScrollArea, QTextEdit, QVBoxLayout, QWidget, QPushButton

from ..ui.styles import button_style, COLORS


class PDFReader(QDialog):
    """Visor integrado; registra la respuesta cuando la persona cierra el PDF."""

    def __init__(self, parent, path, document, store, user):
        super().__init__(parent)
        self.path, self.document, self.store, self.user = path, document, store, user
        self.setWindowTitle(f"{document.get('code', '')} · {document.get('name', '')}")
        self.resize(1050, 780)
        root = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: #475569; border: none;")
        pages = QWidget()
        layout = QVBoxLayout(pages)
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.setSpacing(12)
        with fitz.open(path) as pdf:
            for number, page in enumerate(pdf, start=1):
                image = page.get_pixmap(matrix=fitz.Matrix(1.25, 1.25), alpha=False)
                pixmap = QPixmap()
                pixmap.loadFromData(image.tobytes("png"))
                label = QLabel()
                label.setPixmap(pixmap)
                label.setToolTip(f"Página {number}")
                layout.addWidget(label, alignment=Qt.AlignmentFlag.AlignHCenter)
        scroll.setWidget(pages)
        root.addWidget(scroll, 1)

    def closeEvent(self, event):
        if not self.user:
            event.accept()
            return
        event.ignore()
        prompt = QDialog(self)
        prompt.setWindowTitle("Confirmación de lectura")
        layout = QVBoxLayout(prompt)
        layout.addWidget(QLabel("¿Acepto que he leído el documento?"))
        reason = QTextEdit()
        reason.setPlaceholderText("Si respondes No, explica el motivo.")
        reason.setMaximumHeight(100)
        layout.addWidget(reason)
        actions = QHBoxLayout()
        yes = QPushButton("Sí, acepto")
        yes.setStyleSheet(button_style(COLORS["green"]))
        no = QPushButton("No")
        no.setStyleSheet(button_style(COLORS["slate"]))
        actions.addStretch()
        actions.addWidget(no)
        actions.addWidget(yes)
        layout.addLayout(actions)
        result = {"accepted": None}
        yes.clicked.connect(lambda: (result.update(accepted=True), prompt.accept()))
        no.clicked.connect(lambda: self._reject_reading(reason, prompt, result))
        if prompt.exec() and result["accepted"] is not None:
            self.store.record_reading(self.document["id"], self.user, result["accepted"], reason.toPlainText())
            self.accept()

    @staticmethod
    def _reject_reading(reason, prompt, result):
        if not reason.toPlainText().strip():
            QMessageBox.warning(prompt, "Motivo obligatorio", "Escribe por qué no aceptas la lectura.")
            return
        result["accepted"] = False
        prompt.accept()
