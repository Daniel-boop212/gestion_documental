from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import auth
from ..security import verify_admin, verify_user_password
from ..ui.dialogs import error
from ..ui.styles import COLORS, button_style, panel_style
from ..ui.widgets import SegmentedControl


class LoginDialog(QDialog):
    def __init__(self, parent=None, organization_name="Clinica", store=None):
        super().__init__(parent)
        self.session = None
        self.active_role = "admin"
        self.organization_name = organization_name
        self.store = store
        self.setWindowTitle("Gestion Documental")
        self.resize(880, 520)
        self.setMinimumSize(760, 480)
        self._build()

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 22)
        root.setSpacing(18)

        hero = QFrame()
        hero.setMinimumWidth(320)
        hero.setStyleSheet(panel_style())
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(28, 28, 28, 28)
        hero_layout.setSpacing(12)
        brand = QLabel("UMS")
        brand.setStyleSheet("font-size: 46px; color: #3730a3; font-weight: 800;")
        clinic = QLabel(self.organization_name.upper())
        clinic.setStyleSheet("color: #64748b; font-weight: 700;")
        hero_layout.addWidget(brand)
        hero_layout.addWidget(clinic)
        hero_layout.addStretch()
        heading = QLabel("Gestion documental por procesos")
        heading.setWordWrap(True)
        heading.setStyleSheet("font-size: 21px; font-weight: 700;")
        hint = QLabel("Cada persona ingresa con su usuario y accede a los documentos de su servicio.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #64748b; line-height: 1.4;")
        hero_layout.addWidget(heading)
        hero_layout.addWidget(hint)
        root.addWidget(hero, 2)

        card = QFrame()
        card.setStyleSheet(panel_style())
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(48, 48, 48, 48)
        card_layout.setSpacing(12)
        title = QLabel("Iniciar sesión")
        title.setStyleSheet("font-size: 28px; font-weight: 700;")
        subtitle = QLabel("El administrador puede gestionar todos los documentos.")
        subtitle.setStyleSheet("color: #64748b;")
        card_layout.addWidget(title)
        card_layout.addWidget(subtitle)
        card_layout.addSpacing(12)

        self.role_selector = SegmentedControl([
            ("admin", "Administrador"),
            ("service", "Persona"),
        ])
        self.role_selector.currentChanged.connect(self._set_role)
        card_layout.addWidget(self.role_selector)

        self.user_label = QLabel("Usuario")
        self.username = QLineEdit()
        self.username.setPlaceholderText("Usuario asignado por el administrador")
        card_layout.addWidget(self.user_label)
        card_layout.addWidget(self.username)

        password_label = QLabel("Contraseña")
        password_label.setStyleSheet("font-weight: 700;")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.username.returnPressed.connect(self.submit)
        self.password.returnPressed.connect(self.submit)
        card_layout.addWidget(password_label)
        card_layout.addWidget(self.password)
        card_layout.addSpacing(12)
        enter = QPushButton("Entrar")
        enter.setMinimumHeight(42)
        enter.setStyleSheet(button_style(COLORS["blue"]))
        enter.clicked.connect(self.submit)
        card_layout.addWidget(enter)
        card_layout.addStretch()
        self._set_role("admin")
        root.addWidget(card, 3)

    def _set_role(self, role):
        self.active_role = role
        is_admin = role == "admin"
        if self.role_selector.current() != role:
            self.role_selector.set_current(role, emit=False)
        self.user_label.setVisible(not is_admin)
        self.username.setVisible(not is_admin)

    def submit(self):
        role = self.active_role
        user = self.store.get_user_by_username(self.username.text()) if role == "service" and self.store else None
        valid = verify_admin(self.password.text()) if role == "admin" else bool(user and verify_user_password(user, self.password.text()))
        if not valid:
            error(self, "Acceso denegado", "La contraseña no corresponde al perfil seleccionado.")
            return
        self.session = auth.admin_session() if role == "admin" else auth.service_session(user)
        self.accept()
