from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QDialog, QFormLayout, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout

from ..ui.dialogs import error
from ..ui.styles import ghost_button_style
from ..ui.widgets import action_button, field_label, section_label


class ContactDialog(QDialog):
    def __init__(self, parent, store, contact=None):
        super().__init__(parent)
        self.store = store
        self.contact = contact or {}
        self.saved_contact = None
        self.setWindowTitle("Editar contacto" if contact else "Agregar contacto")
        self.setMinimumWidth(480)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(12)
        layout.addWidget(section_label("Editar contacto" if self.contact else "Agregar contacto"))
        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)
        self.name = QLineEdit(self.contact.get("name", ""))
        self.email = QLineEdit(self.contact.get("email", ""))
        self.role = QLineEdit(self.contact.get("role", ""))
        self.active = QCheckBox("Contacto activo para socializaciones")
        self.active.setChecked(self.contact.get("active", True))
        form.addRow(field_label("Nombre"), self.name)
        form.addRow(field_label("Correo electrónico"), self.email)
        form.addRow(field_label("Cargo o área"), self.role)
        form.addRow("", self.active)
        layout.addLayout(form)
        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setStyleSheet(ghost_button_style())
        cancel.clicked.connect(self.reject)
        save = action_button("Guardar", "blue")
        save.clicked.connect(self.save)
        actions.addWidget(cancel)
        actions.addWidget(save)
        layout.addLayout(actions)

    def save(self):
        try:
            self.saved_contact = self.store.save_contact({
                "id": self.contact.get("id", ""),
                "name": self.name.text(),
                "email": self.email.text(),
                "role": self.role.text(),
                "active": self.active.isChecked(),
            })
        except ValueError as exception:
            error(self, "No se pudo guardar", str(exception))
            return
        self.accept()
