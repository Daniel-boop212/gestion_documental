try:
    from ums_documental.app_window import run_application
except ModuleNotFoundError as error:
    if error.name == "PyQt6":
        raise SystemExit("Falta PyQt6. Instala las dependencias con: python -m pip install -r requirements.txt") from error
    raise


if __name__ == "__main__":
    raise SystemExit(run_application())
