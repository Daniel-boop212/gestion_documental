import json
import shutil
import sys
import uuid
import zipfile
from datetime import date, datetime
from pathlib import Path

from .actas import ACTA_APPROVAL, ACTA_LABELS, empty_acta
from .catalogs import SERVICES as DEFAULT_SERVICES, service_label
from .code_generator import build_document_code, max_document_sequence, next_sequence
from .pdf_exporter import export_acta_pdf
from .internal_catalog import default_internal_documents


def app_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = app_base_dir()
DATA_DIR = BASE_DIR / "data"
PDF_DIR = DATA_DIR / "pdfs"
WORD_DIR = DATA_DIR / "words"
IMAGE_DIR = DATA_DIR / "images"
ACTA_DIR = DATA_DIR / "actas"
INTERNAL_DOCS_DIR = DATA_DIR / "internal_docs"
INTERNAL_DOCUMENTS_FILE = DATA_DIR / "internal_documents.json"
DOCUMENTS_FILE = DATA_DIR / "documents.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
CONTACTS_FILE = DATA_DIR / "contacts.json"
USERS_FILE = DATA_DIR / "users.json"
SERVICES_FILE = DATA_DIR / "services.json"
READINGS_FILE = DATA_DIR / "readings.json"
DEFAULT_ORGANIZATION_NAME = "Clinica"
DEFAULT_LOGO_PATH = IMAGE_DIR / "logo_clinica.png"


def default_settings():
    return {
        "last_sequence": 0,
        "organization": {
            "name": DEFAULT_ORGANIZATION_NAME,
            "logo_path": str(DEFAULT_LOGO_PATH),
            "logo_name": DEFAULT_LOGO_PATH.name,
        },
    }


class DocumentStore:
    def __init__(self):
        DATA_DIR.mkdir(exist_ok=True)
        PDF_DIR.mkdir(exist_ok=True)
        WORD_DIR.mkdir(exist_ok=True)
        IMAGE_DIR.mkdir(exist_ok=True)
        ACTA_DIR.mkdir(exist_ok=True)
        INTERNAL_DOCS_DIR.mkdir(exist_ok=True)
        self.documents = self._read_json(DOCUMENTS_FILE, [])
        self.settings = self._read_json(SETTINGS_FILE, default_settings())
        self.contacts = self._read_json(CONTACTS_FILE, [])
        self.services = self._read_json(SERVICES_FILE, DEFAULT_SERVICES)
        self.users = self._read_json(USERS_FILE, [])
        self.readings = self._read_json(READINGS_FILE, [])
        self.internal_documents = self._load_internal_documents()
        if not SERVICES_FILE.exists():
            self._write_json(SERVICES_FILE, self.services)
        if self._ensure_settings_defaults():
            self._write_json(SETTINGS_FILE, self.settings)
        self._repair_internal_paths()
        self._repair_sequence_counter()

    def all_documents(self):
        return list(self.documents)

    def all_internal_documents(self):
        return [dict(item, files=[dict(file) for file in item.get("files", [])]) for item in self.internal_documents]

    def add_internal_pdfs(self, key, sources):
        item = next((entry for entry in self.internal_documents if entry.get("key") == key), None)
        if not item:
            raise ValueError("La categoría de documentación interna no existe.")
        sources = [Path(source) for source in sources]
        if not sources:
            return []
        invalid = [source.name for source in sources if source.suffix.lower() != ".pdf"]
        if invalid:
            raise ValueError("Solo se pueden agregar archivos PDF.")
        saved = []
        for source in sources:
            if not source.is_file():
                continue
            file_id = uuid.uuid4().hex
            filename = self._safe_filename(f"{key} - {file_id[:8]} - {source.name}")
            destination = INTERNAL_DOCS_DIR / filename
            shutil.copy2(source, destination)
            saved.append({"id": file_id, "name": source.name, "path": str(destination), "uploaded_at": datetime.now().isoformat(timespec="seconds")})
        item.setdefault("files", []).extend(saved)
        self._write_json(INTERNAL_DOCUMENTS_FILE, self.internal_documents)
        return saved

    def delete_internal_pdf(self, key, file_id):
        item = next((entry for entry in self.internal_documents if entry.get("key") == key), None)
        if not item:
            return
        file = next((entry for entry in item.get("files", []) if entry.get("id") == file_id), None)
        if not file:
            return
        self._delete_internal_file(file.get("path", ""), INTERNAL_DOCS_DIR)
        item["files"] = [entry for entry in item.get("files", []) if entry.get("id") != file_id]
        self._write_json(INTERNAL_DOCUMENTS_FILE, self.internal_documents)

    def set_internal_pdf_expiry(self, key, file_id, expires_on):
        item = next((entry for entry in self.internal_documents if entry.get("key") == key), None)
        file = next((entry for entry in item.get("files", []) if entry.get("id") == file_id), None) if item else None
        if not file:
            raise ValueError("No se encontró el PDF de documentación interna.")
        try:
            date.fromisoformat(expires_on)
        except (TypeError, ValueError) as error:
            raise ValueError("Selecciona una fecha de vencimiento válida.") from error
        file["expires_on"] = expires_on
        self._write_json(INTERNAL_DOCUMENTS_FILE, self.internal_documents)
        return dict(file)

    def internal_pdf_expiry_alerts(self, window_days=30):
        today = date.today()
        alerts = []
        for category in self.internal_documents:
            for file in category.get("files", []):
                raw_due = file.get("expires_on", "")
                try:
                    due = date.fromisoformat(raw_due)
                except (TypeError, ValueError):
                    alerts.append({"category_key": category["key"], "category_title": category["title"], "file": dict(file), "due_date": None, "days_left": None, "status": "missing"})
                    continue
                days_left = (due - today).days
                if days_left <= window_days:
                    status = "expired" if days_left < 0 else "today" if days_left == 0 else "upcoming"
                    alerts.append({"category_key": category["key"], "category_title": category["title"], "file": dict(file), "due_date": due, "days_left": days_left, "status": status})
        priority = {"missing": 0, "expired": 1, "today": 2, "upcoming": 3}
        return sorted(alerts, key=lambda alert: (priority[alert["status"]], alert["days_left"] if alert["days_left"] is not None else 0, alert["category_title"].casefold(), alert["file"].get("name", "").casefold()))

    def _load_internal_documents(self):
        saved = self._read_json(INTERNAL_DOCUMENTS_FILE, [])
        defaults = default_internal_documents()
        by_key = {item.get("key"): item for item in saved if isinstance(item, dict)}
        result = []
        for default in defaults:
            item = by_key.get(default["key"], default)
            result.append({"key": default["key"], "title": default["title"], "files": item.get("files", [])})
        self._write_json(INTERNAL_DOCUMENTS_FILE, result)
        return result

    def get_document(self, document_id):
        return next((item for item in self.documents if item.get("id") == document_id), None)

    def all_contacts(self, active_only=False):
        contacts = [dict(contact) for contact in self.contacts]
        if active_only:
            contacts = [contact for contact in contacts if contact.get("active", True)]
        return sorted(contacts, key=lambda contact: contact.get("name", "").lower())

    def all_services(self):
        return sorted((dict(item) for item in self.services), key=lambda item: item.get("name", "").lower())

    def save_service(self, code, name):
        code, name = code.strip().upper(), name.strip()
        if len(code) < 2 or not code.isalnum() or not name:
            raise ValueError("Indica un código de servicio válido y un nombre.")
        existing = next((item for item in self.services if item.get("code") == code), None)
        if existing:
            existing["name"] = name
        else:
            self.services.append({"code": code, "name": name})
        self._write_json(SERVICES_FILE, self.services)

    def delete_service(self, code):
        if any(user.get("service_code") == code for user in self.users) or any(doc.get("service_code") == code for doc in self.documents):
            raise ValueError("No se puede quitar un servicio con usuarios o documentos asignados.")
        self.services = [item for item in self.services if item.get("code") != code]
        self._write_json(SERVICES_FILE, self.services)

    def all_users(self, active_only=False):
        users = [dict(item) for item in self.users]
        if active_only:
            users = [item for item in users if item.get("active", True)]
        return sorted(users, key=lambda item: item.get("name", "").lower())

    def get_user_by_username(self, username):
        username = username.strip().lower()
        return next((item for item in self.users if item.get("username", "").lower() == username and item.get("active", True)), None)

    def save_user(self, payload):
        from .security import password_hash, validate_password
        user_id = payload.get("id", "")
        existing = next((item for item in self.users if item.get("id") == user_id), None) if user_id else None
        username, name = payload.get("username", "").strip().lower(), payload.get("name", "").strip()
        service_code, password = payload.get("service_code", ""), payload.get("password", "")
        if not username or not username.replace(".", "").replace("_", "").isalnum() or not name:
            raise ValueError("Indica un usuario válido y el nombre de la persona.")
        if any(item.get("username", "").lower() == username and item.get("id") != user_id for item in self.users):
            raise ValueError("Ese nombre de usuario ya existe.")
        if not any(item.get("code") == service_code for item in self.services):
            raise ValueError("Selecciona un servicio válido.")
        if not existing or password:
            validate_password(password)
        user = {"id": existing.get("id") if existing else str(uuid.uuid4()), "username": username, "name": name,
                "service_code": service_code, "password_hash": password_hash(password) if password else existing["password_hash"],
                "active": bool(payload.get("active", True)), "created_at": existing.get("created_at") if existing else datetime.now().isoformat(timespec="seconds")}
        self.users = [user if item.get("id") == user["id"] else item for item in self.users] if existing else self.users + [user]
        self._write_json(USERS_FILE, self.users)
        return dict(user)

    def delete_user(self, user_id):
        # Desactivar conserva la identidad ligada al historial de lecturas y evita
        # dejar referencias huérfanas en documentos compartidos con una persona.
        user = next((item for item in self.users if item.get("id") == user_id), None)
        if not user:
            return
        user["active"] = False
        user["deactivated_at"] = datetime.now().isoformat(timespec="seconds")
        self._write_json(USERS_FILE, self.users)

    def record_reading(self, document_id, user, accepted, reason=""):
        document = self.get_document(document_id)
        if not document:
            raise ValueError("No se encontró el documento.")
        record = {"id": str(uuid.uuid4()), "document_id": document_id, "document_code": document.get("code", ""),
                  "document_name": document.get("name", ""), "user_id": user.get("id", ""),
                  "username": user.get("username", ""), "person": user.get("name", ""),
                  "service_code": user.get("service_code", ""), "accepted": bool(accepted),
                  "reason": reason.strip(), "closed_at": datetime.now().isoformat(timespec="seconds")}
        # Preserve newest-first order when several responses share the same second.
        self.readings.insert(0, record)
        self._write_json(READINGS_FILE, self.readings)
        return record

    def all_readings(self):
        return sorted((dict(item) for item in self.readings), key=lambda item: item.get("closed_at", ""), reverse=True)

    def set_document_readers(self, document_id, user_ids):
        document = self.get_document(document_id)
        if not document:
            raise ValueError("No se encontró el documento.")
        active_ids = {user.get("id") for user in self.all_users(active_only=True)}
        requested = set(user_ids)
        if not requested.issubset(active_ids):
            raise ValueError("La selección contiene usuarios inexistentes o inactivos.")
        document["shared_user_ids"] = sorted(requested)
        document["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._persist()
        return document

    def document_reading_summary(self, document):
        active_users = {user["id"]: user for user in self.all_users(active_only=True)}
        audience = {
            user_id for user_id, user in active_users.items()
            if user.get("service_code") == document.get("service_code")
        }
        audience.update(user_id for user_id in (document.get("shared_user_ids") or []) if user_id in active_users)
        latest = {}
        for reading in self.all_readings():
            user_id = reading.get("user_id")
            if reading.get("document_id") == document.get("id") and user_id in audience and user_id not in latest:
                latest[user_id] = reading
        result = {"accepted": [], "rejected": [], "pending": []}
        for user_id in audience:
            user = active_users[user_id]
            entry = {"id": user_id, "name": user.get("name", ""), "username": user.get("username", ""), "service_code": user.get("service_code", "")}
            reading = latest.get(user_id)
            if not reading:
                result["pending"].append(entry)
            elif reading.get("accepted"):
                result["accepted"].append(entry)
            else:
                entry["reason"] = reading.get("reason", "")
                entry["closed_at"] = reading.get("closed_at", "")
                result["rejected"].append(entry)
        for entries in result.values():
            entries.sort(key=lambda item: item["name"].lower())
        return result

    def get_contact(self, contact_id):
        return next((item for item in self.contacts if item.get("id") == contact_id), None)

    def save_contact(self, payload):
        contact_id = payload.get("id", "")
        existing = self.get_contact(contact_id) if contact_id else None
        name = payload.get("name", "").strip()
        email = payload.get("email", "").strip().lower()
        if not name or not email or "@" not in email:
            raise ValueError("Debes indicar un nombre y un correo electrónico válido.")
        contact = {
            "id": existing["id"] if existing else str(uuid.uuid4()),
            "name": name,
            "email": email,
            "role": payload.get("role", "").strip(),
            "active": bool(payload.get("active", True)),
            "created_at": existing.get("created_at") if existing else datetime.now().isoformat(timespec="seconds"),
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
        if existing:
            self.contacts = [contact if item["id"] == existing["id"] else item for item in self.contacts]
        else:
            self.contacts.append(contact)
        self._persist_contacts()
        return contact

    def delete_contact(self, contact_id):
        self.contacts = [item for item in self.contacts if item.get("id") != contact_id]
        self._persist_contacts()

    def record_socialization(self, document_id, payload):
        document = self.get_document(document_id)
        if not document:
            raise ValueError("No se encontró el documento.")
        records = list(document.get("socializations") or [])
        records.append({
            "id": str(uuid.uuid4()),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "recipients": payload.get("recipients", []),
            "subject": payload.get("subject", ""),
            "note": payload.get("note", ""),
            "evaluation_link": payload.get("evaluation_link", ""),
            "attachment_name": payload.get("attachment_name", ""),
        })
        document["socializations"] = records
        document["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._persist()
        return document

    def preview_code(self, service_code, document_type_code, editing_document=None):
        if editing_document:
            sequence = editing_document["sequence"]
        else:
            sequence = next_sequence(self.documents, self.settings.get("last_sequence", 0))
        return build_document_code(service_code, document_type_code, sequence)

    def save_document(self, payload, word_source=None, pdf_source=None):
        existing = self.get_document(payload.get("id")) if payload.get("id") else None
        sequence = existing["sequence"] if existing else next_sequence(
            self.documents,
            self.settings.get("last_sequence", 0),
        )
        code = build_document_code(payload["service_code"], payload["document_type_code"], sequence)
        now = datetime.now().isoformat(timespec="seconds")

        word_path = existing.get("word_path", "") if existing else ""
        word_name = existing.get("word_name", "") if existing else ""
        if word_source:
            word_path = self._copy_word(word_source, code)
            word_name = Path(word_source).name
            if existing and existing.get("word_path") and existing["word_path"] != word_path:
                self._delete_word_file(existing["word_path"])
        pdf_path = existing.get("pdf_path", "") if existing else ""
        pdf_name = existing.get("pdf_name", "") if existing else ""
        if pdf_source:
            pdf_path = self._copy_pdf(pdf_source, code)
            pdf_name = Path(pdf_source).name
            if existing and existing.get("pdf_path") and existing["pdf_path"] != pdf_path:
                self._delete_pdf_file(existing["pdf_path"])

        document = {
            "id": existing["id"] if existing else str(uuid.uuid4()),
            "sequence": sequence,
            "code": code,
            "service_code": payload["service_code"],
            "shared_user_ids": list(existing.get("shared_user_ids", [])) if existing else [],
            "document_type_code": payload["document_type_code"],
            "name": payload["name"],
            "elaboration_date": payload.get("elaboration_date", ""),
            "review_date": payload.get("review_date", ""),
            "approval_date": payload.get("approval_date", ""),
            "approval_minutes": payload.get("approval_minutes", existing.get("approval_minutes", "") if existing else ""),
            "approved": "Sí" if existing and ACTA_APPROVAL in (existing.get("actas") or {}) else "No",
            # Se conservan estos datos heredados al editar registros anteriores.
            "adopted": payload.get("adopted", existing.get("adopted", "No") if existing else "No"),
            "effective_date": payload.get("effective_date", existing.get("effective_date", "") if existing else ""),
            "responsible": payload.get("responsible", ""),
            "next_update_date": payload.get("next_update_date", ""),
            "socialization_minutes": payload.get("socialization_minutes", existing.get("socialization_minutes", "") if existing else ""),
            "actas": existing.get("actas", {}) if existing else {},
            "word_path": word_path,
            "word_name": word_name,
            # Los PDF antiguos se mantienen para no perder documentos ya cargados.
            "pdf_path": pdf_path,
            "pdf_name": pdf_name,
            "created_at": existing.get("created_at") if existing else now,
            "updated_at": now,
        }

        if existing:
            self.documents = [
                document if item["id"] == existing["id"] else item
                for item in self.documents
            ]
        else:
            self.documents.append(document)

        self.settings["last_sequence"] = max_document_sequence(self.documents)
        self._persist()
        return document

    def save_acta(self, document_id, kind, payload, signature_source=None):
        document = self.get_document(document_id)
        if not document:
            raise ValueError("No se encontró el documento.")

        actas = dict(document.get("actas") or {})
        previous = dict(actas.get(kind) or empty_acta())
        signature_path = previous.get("signature_path", "")
        signature_name = previous.get("signature_name", "")

        if signature_source:
            signature_path = self._copy_image(signature_source, document["code"], kind)
            signature_name = Path(signature_source).name
            if previous.get("signature_path") and previous["signature_path"] != signature_path:
                self._delete_internal_file(previous["signature_path"], IMAGE_DIR)

        acta = empty_acta()
        acta.update({
            "date": payload.get("date", ""),
            "approval_responsible": payload.get("approval_responsible", ""),
            "implementation_responsible": payload.get("implementation_responsible", ""),
            "observations": payload.get("observations", ""),
            "signature_path": signature_path,
            "signature_name": signature_name,
            "pdf_path": previous.get("pdf_path", ""),
            "pdf_name": previous.get("pdf_name", ""),
        })
        actas[kind] = acta
        document["actas"] = actas

        if kind == "approval":
            document["approval_minutes"] = acta["observations"]
            document["approved"] = "Sí"
        elif kind == "socialization":
            document["socialization_minutes"] = acta["observations"]

        document["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._persist()
        return document

    def export_acta(self, document_id, kind):
        document = self.get_document(document_id)
        if not document:
            raise ValueError("No se encontró el documento.")
        filename = self._safe_filename(f"{document['code']} - {ACTA_LABELS[kind]}.pdf")
        destination = ACTA_DIR / filename
        export_acta_pdf(document, kind, destination, self.organization_settings())

        actas = dict(document.get("actas") or {})
        acta = empty_acta()
        acta.update(actas.get(kind) or {})
        acta["pdf_path"] = str(destination)
        acta["pdf_name"] = filename
        actas[kind] = acta
        document["actas"] = actas
        document["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._persist()
        return str(destination)

    def export_data_archive(self, destination):
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        self._persist()
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in DATA_DIR.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(DATA_DIR.parent))
        return str(destination)

    def export_documents_excel(self, destination, service_code=""):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Alignment, Font, PatternFill
        except ImportError as error:
            raise RuntimeError("Para exportar Excel instala openpyxl con: python -m pip install openpyxl") from error

        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Documentos"
        headers = [
            "Servicio",
            "Código del documento",
            "Fecha de elaboración",
            "Nombre del documento",
            "Fecha de última actualización",
            "Responsable de implementación",
            "Fecha de próxima actualización",
        ]
        sheet.append(headers)

        documents = sorted(self.documents, key=lambda item: item.get("sequence", 0))
        if service_code:
            documents = [item for item in documents if item.get("service_code") == service_code]

        for document in documents:
            service = next((item for item in self.services if item.get("code") == document.get("service_code")), None)
            sheet.append([
                service_label(service) if service else document.get("service_code", ""),
                document.get("code", ""),
                document.get("elaboration_date", ""),
                document.get("name", ""),
                document.get("approval_date", ""),
                document.get("responsible", ""),
                document.get("next_update_date", ""),
            ])

        header_fill = PatternFill(fill_type="solid", fgColor="EAF2FF")
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="0B2E7A")
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")

        widths = [34, 22, 20, 44, 26, 34, 28]
        for index, width in enumerate(widths, start=1):
            column = sheet.cell(row=1, column=index).column_letter
            sheet.column_dimensions[column].width = width

        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        workbook.save(destination)
        return str(destination)

    def import_data_archive(self, source):
        source = Path(source)
        if source.suffix.lower() != ".zip":
            raise ValueError("El archivo de importación debe ser un ZIP.")

        backup_dir = BASE_DIR / "backups" / f"data-backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        if DATA_DIR.exists():
            backup_dir.parent.mkdir(exist_ok=True)
            shutil.copytree(DATA_DIR, backup_dir)

        temp_dir = BASE_DIR / "_import_tmp"
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
        temp_dir.mkdir()

        try:
            with zipfile.ZipFile(source, "r") as archive:
                for member in archive.infolist():
                    target = temp_dir / member.filename
                    resolved = target.resolve()
                    if temp_dir.resolve() not in resolved.parents and resolved != temp_dir.resolve():
                        raise ValueError("El ZIP contiene rutas no permitidas.")
                    archive.extract(member, temp_dir)

            imported_data = temp_dir / "data"
            if not imported_data.exists() or not (imported_data / "documents.json").exists():
                raise ValueError("El ZIP no contiene una carpeta data válida.")

            if DATA_DIR.exists():
                shutil.rmtree(DATA_DIR)
            shutil.move(str(imported_data), str(DATA_DIR))
        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir)

        PDF_DIR.mkdir(parents=True, exist_ok=True)
        WORD_DIR.mkdir(parents=True, exist_ok=True)
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        ACTA_DIR.mkdir(parents=True, exist_ok=True)
        INTERNAL_DOCS_DIR.mkdir(parents=True, exist_ok=True)
        self.documents = self._read_json(DOCUMENTS_FILE, [])
        self.settings = self._read_json(SETTINGS_FILE, default_settings())
        self.contacts = self._read_json(CONTACTS_FILE, [])
        self.services = self._read_json(SERVICES_FILE, DEFAULT_SERVICES)
        self.users = self._read_json(USERS_FILE, [])
        self.readings = self._read_json(READINGS_FILE, [])
        self.internal_documents = self._load_internal_documents()
        if self._ensure_settings_defaults():
            self._write_json(SETTINGS_FILE, self.settings)
        self._repair_internal_paths()
        self._repair_sequence_counter()
        self._persist()
        return str(backup_dir) if backup_dir.exists() else ""

    def organization_settings(self):
        self._ensure_settings_defaults()
        return dict(self.settings.get("organization", {}))

    def save_organization_settings(self, name, logo_source=None):
        self._ensure_settings_defaults()
        organization = dict(self.settings.get("organization", {}))
        organization["name"] = name.strip() or DEFAULT_ORGANIZATION_NAME

        if logo_source:
            logo_path = self._copy_organization_logo(logo_source)
            organization["logo_path"] = logo_path
            organization["logo_name"] = Path(logo_path).name
        elif not organization.get("logo_path"):
            organization["logo_path"] = str(DEFAULT_LOGO_PATH)
            organization["logo_name"] = DEFAULT_LOGO_PATH.name

        self.settings["organization"] = organization
        self._persist()
        return organization

    def delete_document(self, document_id):
        document = self.get_document(document_id)
        if not document:
            return
        self._delete_word_file(document.get("word_path", ""))
        self._delete_pdf_file(document.get("pdf_path", ""))
        for acta in (document.get("actas") or {}).values():
            self._delete_internal_file(acta.get("signature_path", ""), IMAGE_DIR)
            self._delete_internal_file(acta.get("pdf_path", ""), ACTA_DIR)
        self.documents = [item for item in self.documents if item.get("id") != document_id]
        self._persist()

    def _repair_sequence_counter(self):
        current = int(self.settings.get("last_sequence", 0) or 0)
        repaired = max_document_sequence(self.documents)
        if repaired != current:
            self.settings["last_sequence"] = repaired
            self._write_json(SETTINGS_FILE, self.settings)

    def _ensure_settings_defaults(self):
        changed = False
        defaults = default_settings()
        if "last_sequence" not in self.settings:
            self.settings["last_sequence"] = defaults["last_sequence"]
            changed = True
        if "organization" not in self.settings:
            self.settings["organization"] = {}
            changed = True
        organization = self.settings["organization"]
        if "name" not in organization:
            organization["name"] = defaults["organization"]["name"]
            changed = True
        if "logo_path" not in organization:
            organization["logo_path"] = defaults["organization"]["logo_path"]
            changed = True
        if "logo_name" not in organization:
            organization["logo_name"] = Path(organization.get("logo_path") or DEFAULT_LOGO_PATH).name
            changed = True
        return changed

    def _repair_internal_paths(self):
        changed = False
        internal_changed = False
        for document in self.documents:
            if self._repair_path(document, "word_path", WORD_DIR):
                changed = True
            if self._repair_path(document, "pdf_path", PDF_DIR):
                changed = True
            actas = document.get("actas") or {}
            for acta in actas.values():
                if self._repair_path(acta, "signature_path", IMAGE_DIR):
                    changed = True
                if self._repair_path(acta, "pdf_path", ACTA_DIR):
                    changed = True
        organization = self.settings.get("organization", {})
        if self._repair_path(organization, "logo_path", IMAGE_DIR):
            organization["logo_name"] = Path(organization["logo_path"]).name
            changed = True
        for category in self.internal_documents:
            for internal_file in category.get("files", []):
                if self._repair_path(internal_file, "path", INTERNAL_DOCS_DIR):
                    internal_changed = True
        if changed:
            self._write_json(DOCUMENTS_FILE, self.documents)
            self._write_json(SETTINGS_FILE, self.settings)
        if internal_changed:
            self._write_json(INTERNAL_DOCUMENTS_FILE, self.internal_documents)

    def _repair_path(self, container, key, parent):
        value = container.get(key)
        if not value:
            return False
        path = Path(value)
        if path.exists():
            return False
        candidate = parent / path.name
        if candidate.exists():
            container[key] = str(candidate)
            return True
        return False

    def _copy_pdf(self, source, code):
        source_path = Path(source)
        if source_path.suffix.lower() != ".pdf":
            raise ValueError("El archivo debe estar en formato PDF.")
        filename = self._safe_filename(f"{code} - {source_path.stem}.pdf")
        destination = PDF_DIR / filename
        counter = 2
        while destination.exists() and source_path.resolve() != destination.resolve():
            destination = PDF_DIR / self._safe_filename(f"{code} - {source_path.stem} ({counter}).pdf")
            counter += 1
        if source_path.resolve() != destination.resolve():
            shutil.copy2(source_path, destination)
        return str(destination)

    def _copy_word(self, source, code):
        source_path = Path(source)
        if source_path.suffix.lower() not in {".doc", ".docx"}:
            raise ValueError("El archivo debe estar en formato Word (.doc o .docx).")
        filename = self._safe_filename(f"{code} - {source_path.stem}{source_path.suffix.lower()}")
        destination = WORD_DIR / filename
        counter = 2
        while destination.exists() and source_path.resolve() != destination.resolve():
            destination = WORD_DIR / self._safe_filename(
                f"{code} - {source_path.stem} ({counter}){source_path.suffix.lower()}"
            )
            counter += 1
        if source_path.resolve() != destination.resolve():
            shutil.copy2(source_path, destination)
        return str(destination)

    def _copy_image(self, source, code, kind):
        source_path = Path(source)
        if source_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            raise ValueError("La firma debe ser una imagen PNG, JPG o JPEG.")
        filename = self._safe_filename(f"{code} - firma {kind}{source_path.suffix.lower()}")
        destination = IMAGE_DIR / filename
        counter = 2
        while destination.exists() and source_path.resolve() != destination.resolve():
            destination = IMAGE_DIR / self._safe_filename(
                f"{code} - firma {kind} ({counter}){source_path.suffix.lower()}"
            )
            counter += 1
        if source_path.resolve() != destination.resolve():
            shutil.copy2(source_path, destination)
        return str(destination)

    def _copy_organization_logo(self, source):
        source_path = Path(source)
        if source_path.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            raise ValueError("El logo debe ser una imagen PNG, JPG o JPEG.")
        filename = self._safe_filename(f"logo_clinica{source_path.suffix.lower()}")
        destination = IMAGE_DIR / filename
        if source_path.resolve() != destination.resolve():
            shutil.copy2(source_path, destination)
        return str(destination)

    def _delete_pdf_file(self, path):
        self._delete_internal_file(path, PDF_DIR)

    def _delete_word_file(self, path):
        self._delete_internal_file(path, WORD_DIR)

    @staticmethod
    def document_file_path(document):
        return document.get("pdf_path") or document.get("word_path", "")

    @staticmethod
    def document_file_name(document):
        return document.get("pdf_name") or document.get("word_name", "")

    def _delete_internal_file(self, path, expected_parent):
        if not path:
            return
        file_path = Path(path)
        try:
            if file_path.exists() and file_path.is_file() and expected_parent in file_path.resolve().parents:
                file_path.unlink()
        except OSError:
            pass

    def _persist(self):
        self._write_json(DOCUMENTS_FILE, self.documents)
        self._write_json(SETTINGS_FILE, self.settings)

    def _persist_contacts(self):
        self._write_json(CONTACTS_FILE, self.contacts)

    @staticmethod
    def _read_json(path, fallback):
        if not path.exists():
            return fallback
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return fallback

    @staticmethod
    def _write_json(path, data):
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def _safe_filename(value):
        forbidden = '<>:"/\\|?*'
        clean = "".join("-" if char in forbidden else char for char in value)
        return " ".join(clean.split())
