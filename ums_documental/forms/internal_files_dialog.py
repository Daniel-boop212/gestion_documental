from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QScrollArea, QVBoxLayout, QWidget

from ..forms.internal_pdf_card import InternalPdfCard
from ..forms.pdf_reader import PDFReader
from ..ui.dialogs import confirm
from ..ui.widgets import action_button


class InternalFilesDialog(QDialog):
    def __init__(self, parent, store, category_key, add_on_open=False):
        super().__init__(parent)
        self.store = store
        self.category_key = category_key
        self.category = next(item for item in store.all_internal_documents() if item["key"] == category_key)
        self.setWindowTitle(self.category["title"])
        self.resize(820, 590)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 16)
        root.setSpacing(12)

        heading = QLabel("Archivos de la categoría")
        heading.setStyleSheet("font-size: 17px; font-weight: 800; color: #0f172a;")
        hint = QLabel("Define una fecha de vencimiento para cada PDF. Se avisará desde 30 días antes.")
        hint.setStyleSheet("color: #64748b;")
        root.addWidget(heading)
        root.addWidget(hint)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        self.files_content = QWidget()
        self.files_layout = QVBoxLayout(self.files_content)
        self.files_layout.setContentsMargins(2, 2, 8, 2)
        self.files_layout.setSpacing(10)
        self.scroll.setWidget(self.files_content)
        root.addWidget(self.scroll, 1)

        actions = QHBoxLayout()
        add = action_button("Agregar PDFs", "blue")
        add.clicked.connect(self.add_files)
        actions.addWidget(add)
        actions.addStretch()
        close = action_button("Cerrar", "slate")
        close.clicked.connect(self.accept)
        actions.addWidget(close)
        root.addLayout(actions)
        self.refresh()
        if add_on_open:
            self.add_files()

    def refresh(self):
        self.category = next(item for item in self.store.all_internal_documents() if item["key"] == self.category_key)
        while self.files_layout.count():
            item = self.files_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        files = self.category.get("files", [])
        if not files:
            empty = QLabel("Aún no hay PDF en esta categoría. Agrega uno o varios para comenzar.")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #64748b; background: #f8fafc; border: 1px dashed #cbd5e1; border-radius: 10px; padding: 30px;")
            self.files_layout.addWidget(empty)
        else:
            for file in files:
                self.files_layout.addWidget(
                    InternalPdfCard(
                        file,
                        self._save_expiry,
                        self._open_file,
                        self._delete_file,
                        self.files_content,
                    )
                )
        self.files_layout.addStretch(1)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Agregar documentos PDF", "", "Archivos PDF (*.pdf)")
        if not paths:
            return
        try:
            self.store.add_internal_pdfs(self.category_key, paths)
            self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "No se pudieron agregar los archivos", str(error))

    def _save_expiry(self, file_id, expires_on):
        try:
            self.store.set_internal_pdf_expiry(self.category_key, file_id, expires_on)
            self.refresh()
        except ValueError as error:
            QMessageBox.warning(self, "Fecha no válida", str(error))

    def _file_by_id(self, file_id):
        return next((item for item in self.category.get("files", []) if item.get("id") == file_id), None)

    def _open_file(self, file_id):
        file = self._file_by_id(file_id)
        if not file:
            return
        path = Path(file.get("path", ""))
        if not path.is_file():
            QMessageBox.warning(self, "Archivo no disponible", "No se encontró el PDF en la carpeta de datos.")
            return
        document = {"code": self.category_key, "name": f"{self.category['title']} · {file.get('name', path.name)}"}
        PDFReader(self, str(path), document, self.store, None).exec()

    def _delete_file(self, file_id):
        file = self._file_by_id(file_id)
        if not file:
            return
        if not confirm(self, "Quitar PDF", f"¿Quieres quitar “{file.get('name', '')}” de esta categoría?", "Quitar"):
            return
        self.store.delete_internal_pdf(self.category_key, file_id)
        self.refresh()
