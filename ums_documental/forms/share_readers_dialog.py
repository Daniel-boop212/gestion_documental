from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QDialog, QLabel, QVBoxLayout, QHBoxLayout, QPushButton, QWidget

from ..catalogs import service_label
from ..ui.styles import ghost_button_style
from ..ui.widgets import action_button, field_label, section_label


class ShareReadersDialog(QDialog):
    """Selecciona lectores individuales adicionales a todo el servicio propietario."""

    def __init__(self, parent, store, document):
        super().__init__(parent)
        self.store = store
        self.document = document
        self.selected_user_ids = []
        self.checkboxes = {}
        self.setWindowTitle("Elegir lectores")
        self.resize(520, 600)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(12)
        root.addWidget(section_label("Lectores adicionales"))
        hint = QLabel("Todas las personas del servicio propietario ya tienen acceso. Marca aquí personas de otros servicios que también deban leer este documento.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #64748b;")
        root.addWidget(hint)

        list_widget = QWidget()
        list_widget.setStyleSheet("background: white; border: 1px solid #e2e8f0; border-radius: 10px;")
        list_layout = QVBoxLayout(list_widget)
        list_layout.setContentsMargins(12, 12, 12, 12)
        existing = set(document.get("shared_user_ids") or [])
        service_map = {item["code"]: item for item in store.all_services()}
        candidates = [user for user in store.all_users(active_only=True) if user.get("service_code") != document.get("service_code")]
        if not candidates:
            empty = QLabel("No hay usuarios activos de otros servicios para compartir con ellos.")
            empty.setWordWrap(True)
            empty.setStyleSheet("color: #64748b;")
            list_layout.addWidget(empty)
        for user in candidates:
            service = service_map.get(user.get("service_code"))
            service_text = service_label(service) if service else user.get("service_code", "")
            checkbox = QCheckBox(f"{user.get('name', '')} · {user.get('username', '')}\n{service_text}")
            checkbox.setChecked(user["id"] in existing)
            checkbox.setProperty("user_id", user["id"])
            self.checkboxes[user["id"]] = checkbox
            list_layout.addWidget(checkbox)
        list_layout.addStretch()
        root.addWidget(list_widget, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setStyleSheet(ghost_button_style())
        cancel.clicked.connect(self.reject)
        save = action_button("Guardar lectores", "blue")
        save.clicked.connect(self.save)
        actions.addWidget(cancel)
        actions.addWidget(save)
        root.addLayout(actions)

    def save(self):
        self.selected_user_ids = [user_id for user_id, checkbox in self.checkboxes.items() if checkbox.isChecked()]
        self.accept()
