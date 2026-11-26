from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QTextEdit, QVBoxLayout, QWidget

from ..integrations.outlook import create_socialization_draft
from ..ui.dialogs import error, info
from ..ui.styles import ghost_button_style
from ..ui.widgets import action_button, configure_scroll_area, field_label, section_label


class SocializationDialog(QDialog):
    def __init__(self, parent, store, document):
        super().__init__(parent)
        self.store = store
        self.document = document
        self.contact_checks = {}
        self.setWindowTitle("Socializar documento")
        self.resize(700, 650)
        self.setMinimumSize(620, 520)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(10)
        layout.addWidget(section_label("Socializar documento"))
        document_label = QLabel(f"{self.document.get('code', '')}  |  {self.document.get('name', '')}")
        document_label.setStyleSheet("color: #64748b;")
        document_label.setWordWrap(True)
        layout.addWidget(document_label)

        self.subject = QLineEdit(f"Socialización documental - {self.document.get('code', '')}")
        self.note = QTextEdit()
        self.note.setPlaceholderText("Escribe la nota que recibirán los destinatarios.")
        self.note.setPlainText("Por favor lea el documento adjunto.")
        self.link = QLineEdit()
        self.link.setPlaceholderText("https://... (opcional)")
        layout.addWidget(field_label("Asunto"))
        layout.addWidget(self.subject)
        layout.addWidget(field_label("Nota"))
        layout.addWidget(self.note)
        layout.addWidget(field_label("Enlace de evaluación"))
        layout.addWidget(self.link)

        attachment = self.store.document_file_path(self.document)
        attachment_name = self.store.document_file_name(self.document)
        attachment_label = QLabel(f"Adjunto interno: {attachment_name or 'Sin archivo adjunto'}")
        attachment_label.setStyleSheet("color: #64748b;")
        attachment_label.setWordWrap(True)
        layout.addWidget(attachment_label)

        layout.addWidget(field_label("Destinatarios"))
        scroll = QScrollArea()
        content = QWidget()
        configure_scroll_area(scroll, content)
        scroll.setWidget(content)
        contacts_layout = QVBoxLayout(content)
        contacts_layout.setContentsMargins(8, 8, 8, 8)
        contacts = self.store.all_contacts(active_only=True)
        if contacts:
            for contact in contacts:
                label = f"{contact['name']} <{contact['email']}>"
                if contact.get("role"):
                    label += f" · {contact['role']}"
                check = QCheckBox(label)
                self.contact_checks[contact["id"]] = check
                contacts_layout.addWidget(check)
        else:
            empty = QLabel("No hay contactos activos. Agrégalos primero en Datos.")
            empty.setStyleSheet("color: #64748b;")
            contacts_layout.addWidget(empty)
        contacts_layout.addStretch()
        layout.addWidget(scroll, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setStyleSheet(ghost_button_style())
        cancel.clicked.connect(self.reject)
        prepare = action_button("Abrir en Outlook", "blue")
        prepare.clicked.connect(self.prepare_outlook)
        actions.addWidget(cancel)
        actions.addWidget(prepare)
        layout.addLayout(actions)

    def prepare_outlook(self):
        selected_ids = [contact_id for contact_id, checkbox in self.contact_checks.items() if checkbox.isChecked()]
        contacts = [self.store.get_contact(contact_id) for contact_id in selected_ids]
        recipients = [contact["email"] for contact in contacts if contact]
        if not recipients:
            error(self, "Destinatarios requeridos", "Selecciona al menos un contacto activo.")
            return
        attachment = self.store.document_file_path(self.document)
        try:
            create_socialization_draft(
                recipients,
                self.subject.text().strip(),
                self.note.toPlainText().strip(),
                self.link.text().strip(),
                attachment,
            )
            self.store.record_socialization(self.document["id"], {
                "recipients": [{"id": contact["id"], "name": contact["name"], "email": contact["email"]} for contact in contacts if contact],
                "subject": self.subject.text().strip(),
                "note": self.note.toPlainText().strip(),
                "evaluation_link": self.link.text().strip(),
                "attachment_name": Path(attachment).name if attachment else "",
            })
        except (ValueError, RuntimeError) as exception:
            error(self, "No se pudo preparar Outlook", str(exception))
            return
        info(self, "Correo preparado", "Outlook clásico abrió el correo con los destinatarios, nota, enlace y adjunto. Revísalo y pulsa Enviar desde Outlook.")
        self.accept()
