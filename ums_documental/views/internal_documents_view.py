from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget

from ..forms.internal_files_dialog import InternalFilesDialog
from ..ui.widgets import configure_scroll_area, page_header, panel


SECTIONS = [
    ("Planeación y recursos", "#eaf2ff", "#2563eb", {"INT-01", "INT-02", "INT-31"}),
    ("Equipos biomédicos y tecnología", "#e8f5f2", "#0f766e", {"INT-03", "INT-04", "INT-05", "INT-08", "INT-12", "INT-13"}),
    ("Infraestructura y mantenimiento", "#fff5e6", "#b45309", {"INT-06", "INT-07", "INT-23", "INT-24", "INT-25", "INT-26", "INT-30"}),
    ("Licencias y habilitación", "#f0edff", "#6d4ac4", {"INT-09", "INT-10", "INT-11", "INT-22", "INT-27", "INT-28", "INT-29"}),
    ("Gestión clínica y seguridad", "#fceef1", "#be526b", {"INT-14", "INT-15", "INT-18", "INT-19", "INT-20", "INT-21"}),
    ("Convenios institucionales", "#eef3e8", "#58743b", {"INT-16", "INT-17"}),
]


class InternalDocumentsView(QWidget):
    """Catálogo visual fijo de documentos internos, visible solo para admin."""

    def __init__(self, parent, store):
        super().__init__(parent)
        self.store = store
        self.documents = []
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)
        root.addWidget(page_header("Documentación interna", "Un espacio privado para consultar y organizar los documentos institucionales."))

        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar una categoría...")
        self.search.setMaximumWidth(420)
        self.search.textChanged.connect(self._render_cards)
        toolbar.addWidget(self.search)
        toolbar.addStretch()
        self.summary = QLabel()
        self.summary.setStyleSheet("color: #64748b; font-weight: 700; padding-right: 4px;")
        toolbar.addWidget(self.summary)
        root.addLayout(toolbar)

        self.empty_banner = panel()
        empty_layout = QHBoxLayout(self.empty_banner)
        empty_layout.setContentsMargins(18, 14, 18, 14)
        mark = QLabel("i")
        mark.setFixedSize(30, 30)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setStyleSheet("background: #dbeafe; color: #1d4ed8; border-radius: 15px; font-weight: 800;")
        message = QLabel("Aún no hay archivos cargados. Elige una categoría y agrega uno o varios PDF para empezar.")
        message.setWordWrap(True)
        message.setStyleSheet("color: #334155; font-weight: 600;")
        empty_layout.addWidget(mark)
        empty_layout.addWidget(message, 1)
        root.addWidget(self.empty_banner)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        self.sections_layout = QVBoxLayout(content)
        self.sections_layout.setContentsMargins(2, 2, 8, 2)
        self.sections_layout.setSpacing(14)
        self.scroll_content = content
        configure_scroll_area(scroll, content)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)
        self.refresh()

    def refresh(self):
        self.documents = self.store.all_internal_documents()
        total_files = sum(len(item.get("files", [])) for item in self.documents)
        populated = sum(bool(item.get("files")) for item in self.documents)
        self.summary.setText(f"{populated} de {len(self.documents)} categorías · {total_files} archivos")
        self.empty_banner.setVisible(total_files == 0)
        self._render_cards()

    def _render_cards(self, *_args):
        while self.sections_layout.count():
            item = self.sections_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        query = self.search.text().strip().casefold()
        by_key = {item["key"]: item for item in self.documents}
        visible_count = 0
        for title, background, accent, keys in SECTIONS:
            documents = [by_key[key] for key in sorted(keys) if key in by_key and query in by_key[key]["title"].casefold()]
            if not documents:
                continue
            self.sections_layout.addWidget(self._section_panel(title, documents, background, accent))
            visible_count += len(documents)
        if query and not visible_count:
            empty = QLabel("No hay categorías que coincidan con la búsqueda.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("color: #64748b; padding: 32px;")
            self.sections_layout.addWidget(empty)
        self.sections_layout.addStretch(1)

    def _section_panel(self, title, documents, background, accent):
        section = QFrame()
        section.setObjectName("InternalDocumentSection")
        section.setStyleSheet(
            f"QFrame#InternalDocumentSection {{ background: {background}; border: 1px solid #ffffff; "
            f"border-left: 4px solid {accent}; border-radius: 14px; }}"
        )
        section_layout = QVBoxLayout(section)
        section_layout.setContentsMargins(16, 13, 16, 16)
        section_layout.setSpacing(12)
        heading = QHBoxLayout()
        label = QLabel(title)
        label.setStyleSheet(f"color: {accent}; font-size: 15px; font-weight: 800; background: transparent; border: none;")
        amount = QLabel(f"{len(documents)} {'documento' if len(documents) == 1 else 'documentos'}")
        amount.setStyleSheet(f"color: {accent}; font-size: 11px; font-weight: 700; background: transparent; border: none;")
        heading.addWidget(label)
        heading.addStretch()
        heading.addWidget(amount)
        section_layout.addLayout(heading)

        books = QGridLayout()
        books.setHorizontalSpacing(12)
        books.setVerticalSpacing(12)
        for index, document in enumerate(documents):
            books.addWidget(self._category_card(document, background, accent), index // 3, index % 3)
        section_layout.addLayout(books)
        return section

    def _category_card(self, document, tint, accent):
        card = QFrame()
        card.setObjectName("InternalBookCard")
        card.setMinimumHeight(150)
        card.setStyleSheet(
            f"QFrame#InternalBookCard {{ background: #fffdf8; border: 1px solid #e4e1d8; "
            f"border-left: 7px solid {accent}; border-bottom: 4px solid #e4e1d8; border-radius: 8px; }} "
            f"QFrame#InternalBookCard:hover {{ background: #ffffff; border: 1px solid {accent}; "
            f"border-left: 7px solid {accent}; border-bottom: 4px solid {accent}; }}"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        top = QHBoxLayout()
        number = QLabel(document["key"].replace("INT-", ""))
        number.setFixedSize(30, 30)
        number.setAlignment(Qt.AlignmentFlag.AlignCenter)
        number.setStyleSheet(f"background: {tint}; color: {accent}; border: none; border-radius: 6px; font-weight: 800;")
        files = document.get("files", [])
        count = QLabel(f"{len(files)} PDF" if len(files) == 1 else f"{len(files)} PDFs")
        count.setAlignment(Qt.AlignmentFlag.AlignCenter)
        count.setStyleSheet("background: #f1f5f9; color: #475569; border: none; border-radius: 10px; padding: 4px 9px; font-size: 11px; font-weight: 700;")
        top.addWidget(number)
        top.addStretch()
        top.addWidget(count)
        layout.addLayout(top)
        title = QLabel(document["title"])
        title.setWordWrap(True)
        title.setMinimumHeight(38)
        title.setStyleSheet("font-size: 13px; font-weight: 700; color: #0f172a; border: none;")
        layout.addWidget(title, 1)
        button = QPushButton("Ver archivos" if files else "Agregar PDF")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setMinimumHeight(34)
        button.setStyleSheet(
            f"QPushButton {{ background: {tint}; color: {accent}; border: none; border-radius: 7px; padding: 7px 10px; font-weight: 700; text-align: left; }} QPushButton:hover {{ background: {tint}; }}"
        )
        button.clicked.connect(lambda _checked=False, key=document["key"], add=not files: self._manage(key, add=add))
        layout.addWidget(button)
        return card

    def _manage(self, key, add=False):
        dialog = InternalFilesDialog(self, self.store, key, add_on_open=add)
        dialog.exec()
        self.refresh()
