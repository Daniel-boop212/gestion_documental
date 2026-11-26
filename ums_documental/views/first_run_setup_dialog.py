from PyQt6.QtWidgets import QCheckBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from ..security import complete_initial_setup
from ..ui.dialogs import confirm, error, info
from ..ui.widgets import action_button, field_label, panel


class FirstRunSetupDialog(QDialog):
    """One-time administrator credential setup on a fresh installation."""

    IMPORT_DATA_RESULT = 2

    def __init__(self, parent=None, organization_name="Clínica", store=None, allow_import=True):
        super().__init__(parent)
        self.store = store
        self.setWindowTitle("Configuración inicial")
        self.setFixedSize(520, 410)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 22)
        card = panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(12)
        title = QLabel("Bienvenido a Gestión Documental")
        title.setStyleSheet("font-size: 22px; font-weight: 800; color: #0f172a;")
        title.setWordWrap(True)
        subtitle = QLabel(
            f"Configura por única vez la contraseña de administrador para {organization_name}. "
            "Al guardar, entrarás directamente a la aplicación."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #64748b;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        form = QFormLayout()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Mínimo 8 caracteres, una letra y un número")
        self.confirmation = QLineEdit()
        self.confirmation.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirmation.setPlaceholderText("Escribe de nuevo la contraseña")
        form.addRow(field_label("Contraseña"), self.password)
        form.addRow(field_label("Confirmar contraseña"), self.confirmation)
        layout.addLayout(form)

        show_password = QCheckBox("Mostrar contraseñas")
        show_password.toggled.connect(self._toggle_password_visibility)
        layout.addWidget(show_password)
        save = action_button("Guardar y entrar", "blue")
        save.setMinimumHeight(42)
        save.clicked.connect(self._save)
        layout.addWidget(save)
        if self.store and allow_import:
            import_row = QHBoxLayout()
            import_hint = QLabel("¿Ya tienes un respaldo?")
            import_hint.setStyleSheet("color: #64748b;")
            import_button = action_button("Importar datos", "slate")
            import_button.clicked.connect(self._import_data)
            import_row.addWidget(import_hint)
            import_row.addStretch()
            import_row.addWidget(import_button)
            layout.addLayout(import_row)
        root.addWidget(card)
        self.password.returnPressed.connect(self.confirmation.setFocus)
        self.confirmation.returnPressed.connect(self._save)

    def _toggle_password_visibility(self, visible):
        mode = QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        self.password.setEchoMode(mode)
        self.confirmation.setEchoMode(mode)

    def _save(self):
        password = self.password.text()
        if password != self.confirmation.text():
            error(self, "Las contraseñas no coinciden", "Confirma que ambas contraseñas sean iguales.")
            return
        try:
            complete_initial_setup(password)
        except ValueError as exception:
            error(self, "No se pudo completar la configuración", str(exception))
            return
        self.accept()

    def _import_data(self):
        source, _ = QFileDialog.getOpenFileName(self, "Importar respaldo", "", "Archivo ZIP (*.zip)")
        if not source:
            return
        if not confirm(
            self,
            "Importar respaldo",
            "Se reemplazarán los datos iniciales por los del respaldo. La app guardará una copia de seguridad antes de continuar.",
            "Importar",
        ):
            return
        try:
            backup = self.store.import_data_archive(source)
        except Exception as exception:
            error(self, "No se pudieron importar los datos", str(exception))
            return
        message = "Los datos se importaron correctamente. Ahora inicia sesión con las credenciales del respaldo."
        if backup:
            message += f"\n\nCopia de seguridad de los datos iniciales:\n{backup}"
        info(self, "Importación completa", message)
        self.done(self.IMPORT_DATA_RESULT)
