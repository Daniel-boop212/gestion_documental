import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from . import auth
from .catalogs import find_service, service_label
from .instance_guard import InstanceGuard
from .security import initial_setup_required
from .storage import BASE_DIR, DocumentStore
from .ui.styles import COLORS, apply_theme, button_style, ghost_button_style, panel_style
from .views.dashboard_view import DashboardView
from .views.data_view import DataView
from .views.documents_view import DocumentsView
from .views.first_run_setup_dialog import FirstRunSetupDialog
from .views.internal_documents_view import InternalDocumentsView
from .views.login_dialog import LoginDialog
from .views.readings_view import ReadingsView


def asset_path(filename):
    runtime_root = Path(getattr(sys, "_MEIPASS", BASE_DIR))
    return runtime_root / "assets" / filename


def set_windows_taskbar_identity():
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("UMS.GestionDocumental")
    except (AttributeError, OSError):
        pass


class DocumentManagementWindow(QMainWindow):
    def __init__(self, store, session):
        super().__init__()
        self.store = store
        self.session = session
        self.nav_buttons = {}
        self.view_indexes = {}
        self.setWindowTitle("UMS - Gestion Documental")
        self.setWindowIcon(QIcon(str(asset_path("gestion_documental_taskbar.ico"))))
        self.resize(1360, 820)
        self.setMinimumSize(1120, 680)
        self._build_shell()

    def _build_shell(self):
        # Shell rebuilds (logout and data import) replace every sidebar button.
        self.nav_buttons = {}
        self.view_indexes = {}
        previous = self.centralWidget()
        if previous:
            previous.deleteLater()
        shell = QWidget()
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(10, 10, 10, 10)
        shell_layout.setSpacing(10)
        sidebar = self._build_sidebar()
        shell_layout.addWidget(sidebar)
        self.stack = QStackedWidget()
        self.documents_view = DocumentsView(self.stack, self.store, self.session)
        self.dashboard_view = DashboardView(self.stack, self.store, self.session)
        self.readings_view = None
        self.view_indexes["documents"] = self.stack.addWidget(self.documents_view)
        self.view_indexes["dashboard"] = self.stack.addWidget(self.dashboard_view)
        self.internal_documents_view = None
        if auth.can_edit(self.session):
            self.readings_view = ReadingsView(self.stack, self.store)
            self.view_indexes["readings"] = self.stack.addWidget(self.readings_view)
            self.data_view = DataView(
                self.stack,
                self.store,
                self.session,
                self.rebuild_views,
                self.update_organization_branding,
            )
            self.view_indexes["data"] = self.stack.addWidget(self.data_view)
            self.internal_documents_view = InternalDocumentsView(self.stack, self.store)
            self.view_indexes["internal_documents"] = self.stack.addWidget(self.internal_documents_view)
        shell_layout.addWidget(self.stack, 1)
        self.setCentralWidget(shell)
        self.set_view("documents")

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setFixedWidth(255)
        sidebar.setStyleSheet("background: #f8fbff; border: 1px solid #e2e8f0; border-radius: 14px;")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)
        organization = self.store.organization_settings()
        logo = QFrame()
        logo.setStyleSheet("background: transparent; border: none;")
        logo_layout = QVBoxLayout(logo)
        logo_layout.setContentsMargins(16, 16, 16, 16)
        brand = QLabel()
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name = QLabel(organization.get("name", "Clinica"))
        name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name.setWordWrap(True)
        name.setStyleSheet("color: #64748b; font-weight: 700;")
        self.brand_label = brand
        self.organization_label = name
        self.update_organization_branding(organization)
        logo_layout.addWidget(brand)
        logo_layout.addWidget(name)
        layout.addWidget(logo)
        session = QLabel(self.session_label())
        session.setWordWrap(True)
        session.setStyleSheet("font-weight: 700; padding: 6px 4px;")
        layout.addWidget(session)
        layout.addSpacing(8)
        navigation = [("Dashboard", "dashboard")]
        if auth.can_edit(self.session):
            navigation.append(("Registro de lectura", "readings"))
        navigation.append(("Gestión documental", "documents"))
        if auth.can_edit(self.session):
            navigation.append(("Datos", "data"))
            navigation.append(("Documentación interna", "internal_documents"))
        for label, key in navigation:
            button = QPushButton(label)
            button.setCheckable(True)
            button.setMinimumHeight(42)
            button.clicked.connect(lambda _checked, view=key: self.set_view(view))
            self.nav_buttons[key] = button
            layout.addWidget(button)
        layout.addStretch()
        logout = QPushButton("Cerrar sesion")
        logout.setMinimumHeight(42)
        logout.setStyleSheet(ghost_button_style())
        logout.clicked.connect(self.logout)
        layout.addWidget(logout)
        return sidebar

    def update_organization_branding(self, organization):
        if not hasattr(self, "brand_label"):
            return
        logo_path = Path(organization.get("logo_path", "")) if organization.get("logo_path") else None
        brand_pixmap = QPixmap(str(logo_path)) if logo_path else QPixmap()
        if brand_pixmap.isNull():
            brand_pixmap = QPixmap(str(asset_path("gestion_documental_taskbar.png")))
        if brand_pixmap.isNull():
            self.brand_label.setPixmap(QPixmap())
            self.brand_label.setText("UMS")
            self.brand_label.setStyleSheet("font-size: 34px; font-weight: 800; color: #3730a3;")
        else:
            self.brand_label.setText("")
            self.brand_label.setStyleSheet("background: transparent; border: none;")
            self.brand_label.setPixmap(
                brand_pixmap.scaled(
                    132,
                    112,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        self.organization_label.setText(organization.get("name", "Clinica"))

    def set_view(self, view):
        if view not in self.view_indexes:
            return
        self.stack.setCurrentIndex(self.view_indexes[view])
        for key, button in self.nav_buttons.items():
            selected = key == view
            button.setChecked(selected)
            if selected:
                button.setStyleSheet(button_style(COLORS["blue"]))
            else:
                button.setStyleSheet("QPushButton { background: #edf4ff; color: #334155; border: none; border-radius: 8px; padding: 9px 12px; font-weight: 700; text-align: left; } QPushButton:hover { background: #dbeafe; color: #1d4ed8; }")
        if view == "dashboard":
            self.dashboard_view.refresh()
        elif view == "readings" and self.readings_view:
            self.readings_view.refresh()
        elif view == "internal_documents" and self.internal_documents_view:
            self.internal_documents_view.refresh()

    def add_document(self):
        self.set_view("documents")
        self.documents_view.add_document()

    def rebuild_views(self):
        self._build_shell()

    def logout(self):
        self.hide()
        dialog = LoginDialog(None, self.store.organization_settings().get("name", "Clinica"), self.store)
        if dialog.exec():
            self.session = dialog.session
            self._build_shell()
            self.show()
        else:
            self.close()

    def session_label(self):
        if auth.can_edit(self.session):
            return "Administrador"
        user = self.session.get("user", {})
        if user:
            return f"{user.get('name', '')} · {user.get('service_code', '')}"
        service = find_service(self.session.get("service_code"))
        return service_label(service) if service else "Servicio"


def run_application():
    set_windows_taskbar_identity()
    app = QApplication(sys.argv)
    app.setApplicationName("UMS - Gestión Documental")
    app.setWindowIcon(QIcon(str(asset_path("gestion_documental_taskbar.ico"))))
    apply_theme(app)
    guard = InstanceGuard(BASE_DIR / ".gestion_documental.lock")
    if not guard.acquire():
        info = guard.active_info
        if info:
            owner = f"Equipo: {info.get('computer', 'desconocido')}\nCuenta de Windows: {info.get('windows_user', 'desconocida')}\nInicio: {info.get('started_at', 'desconocido')}"
            message = f"Ya hay una instancia de Gestión Documental activa.\n\n{owner}\n\nCierra esa instancia antes de abrir otra."
        else:
            message = "No se pudo reservar el acceso a los datos compartidos. Comprueba que la carpeta esté disponible y que otra instancia no esté abierta."
        QMessageBox.warning(None, "Aplicación en uso", message)
        return 1
    try:
        store = DocumentStore()
        organization_name = store.organization_settings().get("name", "Clinica")
        if initial_setup_required():
            setup = FirstRunSetupDialog(None, organization_name, store)
            result = setup.exec()
            if result == FirstRunSetupDialog.DialogCode.Accepted:
                session = auth.admin_session()
            elif result == FirstRunSetupDialog.IMPORT_DATA_RESULT:
                if initial_setup_required():
                    # Older archives may not include an administrator password file.
                    setup = FirstRunSetupDialog(
                        None,
                        store.organization_settings().get("name", "Clinica"),
                        store,
                        allow_import=False,
                    )
                    if setup.exec() != FirstRunSetupDialog.DialogCode.Accepted:
                        return 0
                    session = auth.admin_session()
                else:
                    login = LoginDialog(None, store.organization_settings().get("name", "Clinica"), store)
                    if login.exec() != LoginDialog.DialogCode.Accepted:
                        return 0
                    session = login.session
            else:
                return 0
        else:
            login = LoginDialog(None, organization_name, store)
            if login.exec() != LoginDialog.DialogCode.Accepted:
                return 0
            session = login.session
        window = DocumentManagementWindow(store, session)
        window.show()
        return app.exec()
    finally:
        guard.release()
