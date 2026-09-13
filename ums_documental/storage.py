import json
import shutil
import sys
import uuid
import zipfile
from datetime import datetime
from pathlib import Path

from .actas import ACTA_LABELS, empty_acta
from .catalogs import find_service, service_label
from .code_generator import build_document_code, max_document_sequence, next_sequence
from .pdf_exporter import export_acta_pdf


def app_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = app_base_dir()
DATA_DIR = BASE_DIR / "data"
PDF_DIR = DATA_DIR / "pdfs"
IMAGE_DIR = DATA_DIR / "images"
ACTA_DIR = DATA_DIR / "actas"
DOCUMENTS_FILE = DATA_DIR / "documents.json"
SETTINGS_FILE = DATA_DIR / "settings.json"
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
        IMAGE_DIR.mkdir(exist_ok=True)
        ACTA_DIR.mkdir(exist_ok=True)
        self.documents = self._read_json(DOCUMENTS_FILE, [])
        self.settings = self._read_json(SETTINGS_FILE, default_settings())
        if self._ensure_settings_defaults():
            self._write_json(SETTINGS_FILE, self.settings)
        self._repair_internal_paths()
        self._repair_sequence_counter()

    def all_documents(self):
        return list(self.documents)

    def get_document(self, document_id):
        return next((item for item in self.documents if item.get("id") == document_id), None)

    def preview_code(self, service_code, document_type_code, editing_document=None):
        if editing_document:
            sequence = editing_document["sequence"]
        else:
            sequence = next_sequence(self.documents, self.settings.get("last_sequence", 0))
        return build_document_code(service_code, document_type_code, sequence)

    def save_document(self, payload, pdf_source=None):
        existing = self.get_document(payload.get("id")) if payload.get("id") else None
        sequence = existing["sequence"] if existing else next_sequence(
            self.documents,
            self.settings.get("last_sequence", 0),
        )
        code = build_document_code(payload["service_code"], payload["document_type_code"], sequence)
        now = datetime.now().isoformat(timespec="seconds")

        pdf_path = existing.get("pdf_path") if existing else ""
        pdf_name = existing.get("pdf_name") if existing else ""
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
            "document_type_code": payload["document_type_code"],
            "name": payload["name"],
            "elaboration_date": payload.get("elaboration_date", ""),
            "review_date": payload.get("review_date", ""),
            "approval_date": payload.get("approval_date", ""),
            "approval_minutes": payload.get("approval_minutes", existing.get("approval_minutes", "") if existing else ""),
            "approved": payload.get("approved", "No"),
            "adopted": payload.get("adopted", "No"),
            "effective_date": payload.get("effective_date", ""),
            "responsible": payload.get("responsible", ""),
            "next_update_date": payload.get("next_update_date", ""),
            "socialization_minutes": payload.get("socialization_minutes", existing.get("socialization_minutes", "") if existing else ""),
            "actas": existing.get("actas", {}) if existing else {},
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
            "Fecha de entrada en vigencia",
            "Responsable de implementación",
            "Fecha de próxima actualización",
        ]
        sheet.append(headers)

        documents = sorted(self.documents, key=lambda item: item.get("sequence", 0))
        if service_code:
            documents = [item for item in documents if item.get("service_code") == service_code]

        for document in documents:
            service = find_service(document.get("service_code", ""))
            sheet.append([
                service_label(service) if service else document.get("service_code", ""),
                document.get("code", ""),
                document.get("elaboration_date", ""),
                document.get("name", ""),
                document.get("effective_date", ""),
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
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)
        ACTA_DIR.mkdir(parents=True, exist_ok=True)
        self.documents = self._read_json(DOCUMENTS_FILE, [])
        self.settings = self._read_json(SETTINGS_FILE, default_settings())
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
        organization = self.settings.setdefault("organization", {})
        if "organization" not in self.settings:
            changed = True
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
        for document in self.documents:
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
        if changed:
            self._write_json(DOCUMENTS_FILE, self.documents)
            self._write_json(SETTINGS_FILE, self.settings)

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
