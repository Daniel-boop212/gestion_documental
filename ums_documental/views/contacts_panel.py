from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from ..forms.contact_dialog import ContactDialog
from ..ui.dialogs import confirm
from ..ui.styles import danger_button_style, ghost_button_style
from ..ui.widgets import action_button, panel, section_label


class ContactsPanel(QWidget):
    def __init__(self, parent, store):
        super().__init__(parent)
        self.store = store
        self._build()
        self.refresh()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        card = panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)
        layout.addWidget(section_label("Contactos para socialización"))

        actions = QHBoxLayout()
        add = action_button("Agregar contacto", "blue")
        edit = action_button("Editar")
        edit.setStyleSheet(ghost_button_style())
        delete = action_button("Borrar")
        delete.setStyleSheet(danger_button_style())
        add.clicked.connect(self.add_contact)
        edit.clicked.connect(self.edit_contact)
        delete.clicked.connect(self.delete_contact)
        actions.addWidget(add)
        actions.addWidget(edit)
        actions.addWidget(delete)
        actions.addStretch()
        layout.addLayout(actions)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Nombre", "Correo electrónico", "Cargo o área", "Estado"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 230)
        self.table.setColumnWidth(1, 310)
        self.table.setColumnWidth(2, 240)
        layout.addWidget(self.table)
        root.addWidget(card)

    def refresh(self):
        contacts = self.store.all_contacts()
        self.table.setRowCount(0)
        for row, contact in enumerate(contacts):
            self.table.insertRow(row)
            values = [
                contact.get("name", ""),
                contact.get("email", ""),
                contact.get("role", ""),
                "Activo" if contact.get("active", True) else "Inactivo",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, contact["id"])
                self.table.setItem(row, column, item)

    def selected_contact(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        contact_id = self.table.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
        return self.store.get_contact(contact_id)

    def add_contact(self):
        dialog = ContactDialog(self, self.store)
        if dialog.exec():
            self.refresh()

    def edit_contact(self):
        contact = self.selected_contact()
        if not contact:
            return
        dialog = ContactDialog(self, self.store, contact)
        if dialog.exec():
            self.refresh()

    def delete_contact(self):
        contact = self.selected_contact()
        if contact and confirm(self, "Borrar contacto", f"¿Borrar a {contact['name']}?", "Borrar"):
            self.store.delete_contact(contact["id"])
            self.refresh()
