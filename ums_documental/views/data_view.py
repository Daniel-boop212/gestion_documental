from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QLabel,
    QPushButton,
)

from .. import auth
from ..catalogs import service_label
from ..security import password_rows, update_passwords, verify_master_password
from .users_panel import UsersPanel
from ..ui.dialogs import confirm, error, info, open_file, save_file
from ..ui.styles import COLORS, button_style, ghost_button_style, panel_style
from ..ui.widgets import action_button, configure_scroll_area, field_label, page_header, panel, section_label


class DataView(QWidget):
    def __init__(self, parent, store, session, on_imported=None, on_organization_saved=None):
        super().__init__(parent)
        self.setObjectName("DataPage")
        self.setStyleSheet("QWidget#DataPage { background: #f8fafc; }")
        self.store = store
        self.session = session
        self.on_imported = on_imported
        self.on_organization_saved = on_organization_saved
        self.passwords_unlocked = False
        self.logo_source = ""
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)
        root.addWidget(page_header("Datos", "Importa datos, exporta Excel y administra la configuracion local."))
        scroll = QScrollArea()
        root.addWidget(scroll, 1)
        content = QWidget()
        configure_scroll_area(scroll, content)
        scroll.setWidget(content)
        layout = QGridLayout(content)
        layout.setContentsMargins(0, 0, 10, 0)
        layout.setHorizontalSpacing(14)
        layout.setVerticalSpacing(14)
        layout.setColumnStretch(0, 1)
        if not auth.can_edit(self.session):
            restricted = panel()
            card_layout = QVBoxLayout(restricted)
            card_layout.setContentsMargins(18, 18, 18, 18)
            card_layout.addWidget(section_label("Acceso restringido"))
            text = QLabel("Solo el administrador puede importar datos, exportar Excel y administrar contraseñas.")
            text.setStyleSheet("color: #64748b;")
            text.setWordWrap(True)
            card_layout.addWidget(text)
            layout.addWidget(restricted, 0, 0)
            return
        layout.addWidget(self._simple_card("Exportar datos", "Crea un ZIP con documentos, PDFs, firmas, actas, configuración y contraseñas.", "Exportar ZIP", "blue", self.export_data), 0, 0)
        layout.addWidget(self._simple_card("Importar datos", "Carga un ZIP exportado por la app. Antes de reemplazar los datos se crea una copia de seguridad.", "Importar ZIP", "green", self.import_data), 1, 0)
        layout.addWidget(self._excel_card(), 2, 0)
        layout.addWidget(self._organization_card(), 3, 0)
        layout.addWidget(self._users_card(), 4, 0)
        self.security_card = self._security_card()
        layout.addWidget(self.security_card, 5, 0)

    def _simple_card(self, title, text, button_text, color, callback):
        card = panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)
        layout.addWidget(section_label(title))
        label = QLabel(text)
        label.setWordWrap(True)
        label.setStyleSheet("color: #64748b;")
        layout.addWidget(label)
        layout.addStretch()
        button = action_button(button_text, color)
        button.clicked.connect(callback)
        layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignLeft)
        return card

    def _excel_card(self):
        card = panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)
        layout.addWidget(section_label("Exportar Excel"))
        description = QLabel("Genera un archivo .xlsx con los campos principales de todos los servicios o de uno seleccionado.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #64748b;")
        layout.addWidget(description)
        row = QHBoxLayout()
        self.excel_service = QComboBox()
        self.excel_service.addItem("Todos")
        self.excel_service.addItems([service_label(service) for service in self.store.all_services()])
        export = action_button("Exportar Excel", "green")
        export.clicked.connect(self.export_excel)
        row.addWidget(self.excel_service, 1)
        row.addWidget(export)
        layout.addLayout(row)
        return card

    def _organization_card(self):
        organization = self.store.organization_settings()
        card = panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)
        layout.addWidget(section_label("Datos institucionales"))
        description = QLabel("Estos datos se usan en los PDF de actas. El logo se copia a la carpeta interna de la app.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #64748b;")
        layout.addWidget(description)
        form = QFormLayout()
        self.organization_name = QLineEdit(organization.get("name", "Clinica"))
        self.logo_name = QLineEdit(organization.get("logo_name", "logo_clinica.png"))
        self.logo_name.setReadOnly(True)
        choose = action_button("Elegir", "slate")
        choose.clicked.connect(self.pick_logo)
        logo_row = QWidget()
        logo_layout = QHBoxLayout(logo_row)
        logo_layout.setContentsMargins(0, 0, 0, 0)
        logo_layout.addWidget(self.logo_name, 1)
        logo_layout.addWidget(choose)
        form.addRow(field_label("Nombre"), self.organization_name)
        form.addRow(field_label("Logo"), logo_row)
        layout.addLayout(form)
        preview_row = QHBoxLayout()
        self.logo_preview = QLabel("Sin logo")
        self.logo_preview.setFixedSize(140, 92)
        self.logo_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.logo_preview.setStyleSheet("background: #f8fafc; color: #94a3b8; border: 1px dashed #cbd5e1; border-radius: 8px;")
        preview_row.addWidget(self.logo_preview)
        preview_hint = QLabel("Vista previa del logo institucional, usado al exportar actas.")
        preview_hint.setWordWrap(True)
        preview_hint.setStyleSheet("color: #64748b;")
        preview_row.addWidget(preview_hint, 1)
        layout.addLayout(preview_row)
        self._show_logo_preview(organization.get("logo_path", ""))
        save = action_button("Guardar datos", "blue")
        save.clicked.connect(self.save_organization)
        layout.addWidget(save, alignment=Qt.AlignmentFlag.AlignLeft)
        return card

    def _users_card(self):
        card = panel()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.addWidget(section_label("Usuarios y servicios"))
        description = QLabel("Crea usuarios individuales, asigna cada persona a un servicio y administra los servicios disponibles.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #64748b;")
        layout.addWidget(description)
        button = action_button("Administrar usuarios y servicios", "blue")
        button.clicked.connect(lambda: UsersPanel(self, self.store).exec())
        layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignLeft)
        return card

    def _security_card(self):
        card = panel()
        self.security_layout = QVBoxLayout(card)
        self.security_layout.setContentsMargins(18, 18, 18, 18)
        self.security_layout.setSpacing(8)
        self.security_layout.addWidget(section_label("Acceso de administrador"))
        label = QLabel("Cambia la contraseña del administrador. Las contraseñas de las personas se gestionan desde Usuarios y servicios.")
        label.setStyleSheet("color: #64748b;")
        self.security_layout.addWidget(label)
        self.master_password = QLineEdit()
        self.master_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.master_password.setPlaceholderText("Contraseña maestra")
        unlock = action_button("Mostrar contraseñas", "blue")
        unlock.clicked.connect(self.unlock_passwords)
        row = QHBoxLayout()
        row.addWidget(self.master_password, 1)
        row.addWidget(unlock)
        self.security_layout.addLayout(row)
        self.password_rows_layout = QVBoxLayout()
        self.security_layout.addLayout(self.password_rows_layout)
        return card

    def unlock_passwords(self):
        if not verify_master_password(self.master_password.text()):
            error(self, "Acceso denegado", "La contraseña maestra no es correcta.")
            return
        self.passwords_unlocked = True
        self.render_password_rows()

    def render_password_rows(self):
        while self.password_rows_layout.count():
            item = self.password_rows_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        if not self.passwords_unlocked:
            return
        box = QWidget()
        box.setStyleSheet("background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px;")
        grid = QGridLayout(box)
        grid.setContentsMargins(12, 12, 12, 12)
        grid.addWidget(field_label("Usuario"), 0, 0)
        grid.addWidget(field_label("Contraseña"), 0, 1)
        for index, (_key, label, password) in enumerate(password_rows(), start=1):
            grid.addWidget(QLabel(label), index, 0)
            value = QLabel(password)
            value.setStyleSheet("font-weight: 700;")
            grid.addWidget(value, index, 1)
        edit = action_button("Modificar contraseñas", "slate")
        edit.clicked.connect(lambda: PasswordEditor(self, self.render_password_rows).exec())
        self.password_rows_layout.addWidget(box)
        self.password_rows_layout.addWidget(edit, alignment=Qt.AlignmentFlag.AlignLeft)

    def pick_logo(self):
        source = open_file(self, "Seleccionar logo", "Imagenes (*.png *.jpg *.jpeg)")
        if source:
            self.logo_source = source
            self.logo_name.setText(Path(source).name)
            self._show_logo_preview(source)

    def _show_logo_preview(self, path):
        pixmap = QPixmap(str(path)) if path else QPixmap()
        if pixmap.isNull():
            self.logo_preview.clear()
            self.logo_preview.setText("Sin vista previa")
            return
        self.logo_preview.setPixmap(
            pixmap.scaled(
                self.logo_preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def save_organization(self):
        try:
            organization = self.store.save_organization_settings(self.organization_name.text(), self.logo_source or None)
        except Exception as exception:
            error(self, "No se pudo guardar", str(exception))
            return
        self.logo_source = ""
        self.organization_name.setText(organization.get("name", "Clinica"))
        self.logo_name.setText(organization.get("logo_name", "logo_clinica.png"))
        self._show_logo_preview(organization.get("logo_path", ""))
        if self.on_organization_saved:
            self.on_organization_saved(organization)
        info(self, "Datos guardados", "Los PDF de actas usaran estos datos al exportarse.")

    def export_data(self):
        destination = save_file(self, "Exportar datos", "gestion-documental-data.zip", "Archivo ZIP (*.zip)")
        if not destination:
            return
        try:
            path = self.store.export_data_archive(destination)
        except Exception as exception:
            error(self, "No se pudo exportar", str(exception))
            return
        info(self, "Datos exportados", f"El ZIP quedo guardado en:\n{path}")

    def import_data(self):
        source = open_file(self, "Importar datos", "Archivo ZIP (*.zip)")
        if not source or not confirm(self, "Importar datos", "Esto reemplazara los datos actuales. Se creara una copia de seguridad antes de importar.", "Importar"):
            return
        try:
            backup = self.store.import_data_archive(source)
        except Exception as exception:
            error(self, "No se pudo importar", str(exception))
            return
        message = "Datos importados correctamente."
        if backup:
            message += f"\nCopia de seguridad:\n{backup}"
        info(self, "Importacion completa", message)
        if self.on_imported:
            self.on_imported()

    def export_excel(self):
        selected = self.excel_service.currentText()
        service_code = "" if selected == "Todos" else selected.split(" - ", 1)[0]
        destination = save_file(self, "Exportar Excel", "documentos.xlsx", "Archivo Excel (*.xlsx)")
        if not destination:
            return
        try:
            path = self.store.export_documents_excel(destination, service_code)
        except Exception as exception:
            error(self, "No se pudo exportar Excel", str(exception))
            return
        info(self, "Excel exportado", f"El archivo quedo guardado en:\n{path}")


class PasswordEditor(QDialog):
    def __init__(self, parent, on_saved):
        super().__init__(parent)
        self.on_saved = on_saved
        self.fields = {}
        self.setWindowTitle("Modificar contraseñas")
        self.resize(650, 600)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addWidget(section_label("Modificar contraseñas"))
        scroll = QScrollArea()
        content = QWidget()
        configure_scroll_area(scroll, content)
        scroll.setWidget(content)
        form = QFormLayout(content)
        form.setContentsMargins(6, 6, 12, 6)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(9)
        for key, label, password in password_rows():
            field = QLineEdit(password)
            self.fields[key] = field
            form.addRow(field_label(label), field)
        layout.addWidget(scroll, 1)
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
        admin = self.fields["admin"].text().strip()
        services = {key: field.text().strip() for key, field in self.fields.items() if key != "admin"}
        if not admin or any(not password for password in services.values()):
            error(self, "Dato obligatorio", "Ninguna contraseña puede quedar vacía.")
            return
        update_passwords(admin, services)
        self.on_saved()
        info(self, "Contraseñas actualizadas", "Las contraseñas se guardaron correctamente.")
        self.accept()
