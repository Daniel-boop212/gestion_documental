from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout

from ..catalogs import service_label
from ..ui.dialogs import confirm, error
from ..ui.styles import ghost_button_style
from ..ui.widgets import action_button, field_label, panel, section_label


class UsersPanel(QDialog):
    """Administra las personas y los servicios disponibles en la institución."""

    def __init__(self, parent, store):
        super().__init__(parent)
        self.store = store
        self.setWindowTitle("Usuarios y servicios")
        self.resize(880, 680)
        root = QVBoxLayout(self)
        root.addWidget(self._services_card())
        root.addWidget(self._users_card(), 1)
        self.refresh()

    def _services_card(self):
        card = panel()
        layout = QVBoxLayout(card)
        layout.addWidget(section_label("Servicios"))
        actions = QHBoxLayout()
        add = action_button("Agregar servicio", "blue")
        edit = action_button("Editar", "slate")
        delete = action_button("Quitar", "slate")
        add.clicked.connect(self.add_service)
        edit.clicked.connect(self.edit_service)
        delete.clicked.connect(self.delete_service)
        for button in (add, edit, delete): actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        self.services_table = QTableWidget(0, 2)
        self.services_table.setHorizontalHeaderLabels(["Código", "Servicio"])
        self.services_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.services_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.services_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.services_table)
        return card

    def _users_card(self):
        card = panel()
        layout = QVBoxLayout(card)
        layout.addWidget(section_label("Usuarios por servicio"))
        actions = QHBoxLayout()
        add = action_button("Agregar usuario", "blue")
        edit = action_button("Editar usuario", "slate")
        delete = action_button("Quitar usuario", "slate")
        add.clicked.connect(self.add_user)
        edit.clicked.connect(self.edit_user)
        delete.clicked.connect(self.delete_user)
        for button in (add, edit, delete): actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        self.users_table = QTableWidget(0, 4)
        self.users_table.setHorizontalHeaderLabels(["Nombre", "Usuario", "Servicio", "Estado"])
        self.users_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.users_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.users_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.users_table)
        return card

    def refresh(self):
        self.services_table.setRowCount(0)
        for row, service in enumerate(self.store.all_services()):
            self.services_table.insertRow(row)
            for column, key in enumerate(("code", "name")):
                self.services_table.setItem(row, column, QTableWidgetItem(service.get(key, "")))
        self.users_table.setRowCount(0)
        labels = {item["code"]: service_label(item) for item in self.store.all_services()}
        for row, user in enumerate(self.store.all_users()):
            self.users_table.insertRow(row)
            values = [user.get("name", ""), user.get("username", ""), labels.get(user.get("service_code"), user.get("service_code", "")), "Activo" if user.get("active", True) else "Inactivo"]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0: item.setData(Qt.ItemDataRole.UserRole, user["id"])
                self.users_table.setItem(row, column, item)

    def _selected_service(self):
        rows = self.services_table.selectionModel().selectedRows()
        return self.services_table.item(rows[0].row(), 0).text() if rows else ""

    def _selected_user(self):
        rows = self.users_table.selectionModel().selectedRows()
        if not rows: return None
        user_id = self.users_table.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
        return next((item for item in self.store.all_users() if item.get("id") == user_id), None)

    def add_service(self): self._service_dialog()
    def edit_service(self):
        code = self._selected_service()
        service = next((item for item in self.store.all_services() if item["code"] == code), None)
        if service: self._service_dialog(service)

    def _service_dialog(self, service=None):
        dialog = QDialog(self)
        dialog.setWindowTitle("Servicio")
        form = QFormLayout(dialog)
        code = QLineEdit((service or {}).get("code", ""))
        name = QLineEdit((service or {}).get("name", ""))
        if service: code.setReadOnly(True)
        form.addRow(field_label("Código"), code)
        form.addRow(field_label("Nombre"), name)
        save = action_button("Guardar", "blue")
        save.clicked.connect(lambda: self._save_service(dialog, code.text(), name.text()))
        form.addRow(save)
        if dialog.exec(): self.refresh()

    def _save_service(self, dialog, code, name):
        try: self.store.save_service(code, name)
        except ValueError as exc: error(self, "No se pudo guardar", str(exc)); return
        dialog.accept()

    def delete_service(self):
        code = self._selected_service()
        if code and confirm(self, "Quitar servicio", f"¿Quitar el servicio {code}?", "Quitar"):
            try: self.store.delete_service(code)
            except ValueError as exc: error(self, "No se puede quitar", str(exc)); return
            self.refresh()

    def add_user(self): self._user_dialog()
    def edit_user(self):
        user = self._selected_user()
        if user: self._user_dialog(user)

    def _user_dialog(self, user=None):
        if not self.store.all_services():
            error(self, "Sin servicios", "Agrega un servicio antes de crear usuarios.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Editar usuario" if user else "Agregar usuario")
        dialog.resize(480, 320)
        form = QFormLayout(dialog)
        name, username, password = QLineEdit((user or {}).get("name", "")), QLineEdit((user or {}).get("username", "")), QLineEdit()
        password.setEchoMode(QLineEdit.EchoMode.Password)
        password.setPlaceholderText("Mínimo 8 caracteres, una letra y un número" if not user else "Deja vacío para conservar")
        services = QComboBox()
        for service in self.store.all_services(): services.addItem(service_label(service), service["code"])
        if user: services.setCurrentIndex(max(0, services.findData(user.get("service_code"))))
        active = QCheckBox("Usuario activo")
        active.setChecked((user or {}).get("active", True))
        form.addRow(field_label("Nombre de la persona"), name)
        form.addRow(field_label("Usuario de acceso"), username)
        form.addRow(field_label("Contraseña"), password)
        form.addRow(field_label("Servicio"), services)
        form.addRow("", active)
        save = action_button("Guardar", "blue")
        save.clicked.connect(lambda: self._save_user(dialog, user, name.text(), username.text(), password.text(), services.currentData(), active.isChecked()))
        form.addRow(save)
        if dialog.exec(): self.refresh()

    def _save_user(self, dialog, user, name, username, password, service_code, active):
        try: self.store.save_user({"id": (user or {}).get("id", ""), "name": name, "username": username, "password": password, "service_code": service_code, "active": active})
        except ValueError as exc: error(self, "No se pudo guardar", str(exc)); return
        dialog.accept()

    def delete_user(self):
        user = self._selected_user()
        message = (
            f"Se desactivará el acceso de {user['name']}. Su ficha se conservará para identificar "
            "sus lecturas anteriores y podrá reactivarse editando el usuario. ¿Continuar?"
        ) if user else ""
        if user and confirm(self, "Desactivar usuario", message, "Desactivar"):
            self.store.delete_user(user["id"])
            self.refresh()
