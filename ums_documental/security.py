import json
import sys
from pathlib import Path

from .catalogs import SERVICES, find_service, service_label


def app_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


BASE_DIR = app_base_dir()
DATA_DIR = BASE_DIR / "data"
PASSWORDS_FILE = DATA_DIR / "passwords.json"
MASTER_PASSWORD = "Daniel2024."


def default_passwords():
    return {
        "admin": "admin123",
        "services": {
            service["code"]: f"{service['code'].lower()}123"
            for service in SERVICES
        },
    }


def load_passwords():
    DATA_DIR.mkdir(exist_ok=True)
    defaults = default_passwords()
    data = _read_json(PASSWORDS_FILE, defaults)
    data.setdefault("admin", defaults["admin"])
    services = data.setdefault("services", {})
    for code, password in defaults["services"].items():
        services.setdefault(code, password)
    save_passwords(data)
    return data


def save_passwords(data):
    DATA_DIR.mkdir(exist_ok=True)
    PASSWORDS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def verify_master_password(password):
    return password == MASTER_PASSWORD


def verify_admin(password):
    return load_passwords().get("admin") == password


def verify_service(service_code, password):
    return load_passwords().get("services", {}).get(service_code) == password


def verify_login(role, password, service_code=None):
    if role == "admin":
        return verify_admin(password)
    if role == "service" and service_code:
        return verify_service(service_code, password)
    return False


def password_rows():
    data = load_passwords()
    rows = [("admin", "Administrador", data.get("admin", ""))]
    for service in SERVICES:
        code = service["code"]
        rows.append((code, service_label(find_service(code)), data.get("services", {}).get(code, "")))
    return rows


def update_passwords(admin_password, service_passwords):
    data = load_passwords()
    if admin_password:
        data["admin"] = admin_password
    for code, password in service_passwords.items():
        if password:
            data.setdefault("services", {})[code] = password
    save_passwords(data)


def _read_json(path, fallback):
    if not path.exists():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return fallback
