import json
import hashlib
import hmac
import os
import sys
from pathlib import Path

from .catalogs import SERVICES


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
    file_exists = PASSWORDS_FILE.exists()
    data = _read_json(PASSWORDS_FILE, defaults)
    data.setdefault("admin", defaults["admin"])
    # Legacy installs already have credentials; only a genuinely fresh profile
    # should enter the one-time administrator setup flow.
    data.setdefault("setup_complete", file_exists)
    services = data.setdefault("services", {})
    for code, password in defaults["services"].items():
        services.setdefault(code, password)
    save_passwords(data)
    return data


def initial_setup_required():
    return not bool(load_passwords().get("setup_complete", True))


def complete_initial_setup(admin_password):
    if not initial_setup_required():
        raise ValueError("La configuración inicial ya se completó.")
    validate_password(admin_password)
    data = load_passwords()
    data["admin"] = admin_password
    data["setup_complete"] = True
    save_passwords(data)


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


def password_hash(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def verify_user_password(user, password):
    try:
        algorithm, salt, expected = user.get("password_hash", "").split("$", 2)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 240000).hex()
        return algorithm == "pbkdf2_sha256" and hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def validate_password(password):
    if len(password) < 8 or not any(char.isalpha() for char in password) or not any(char.isdigit() for char in password):
        raise ValueError("La contraseña debe tener al menos 8 caracteres, una letra y un número.")


def password_rows():
    data = load_passwords()
    return [("admin", "Administrador", data.get("admin", ""))]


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
