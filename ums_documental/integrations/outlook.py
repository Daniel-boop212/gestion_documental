from html import escape
from pathlib import Path


def create_socialization_draft(recipients, subject, note, evaluation_link, attachment_path=""):
    if not recipients:
        raise ValueError("Selecciona al menos un destinatario.")
    try:
        import win32com.client
    except ImportError as error:
        raise RuntimeError("Falta pywin32. Instálalo con: python -m pip install pywin32") from error

    body = [f"<p>{escape(note).replace(chr(10), '<br>')}</p>"] if note.strip() else []
    if evaluation_link.strip():
        link = escape(evaluation_link.strip(), quote=True)
        body.append(f'<p>Por favor responda la evaluación después de leer el documento: <a href="{link}">{link}</a></p>')
    if not body:
        body.append("<p>Por favor revise el documento adjunto.</p>")

    try:
        outlook = win32com.client.Dispatch("Outlook.Application")
        mail = outlook.CreateItem(0)
        mail.To = "; ".join(recipients)
        mail.Subject = subject
        mail.HTMLBody = "".join(body)
        if attachment_path:
            file_path = Path(attachment_path)
            if file_path.exists():
                mail.Attachments.Add(str(file_path))
        mail.Display()
    except Exception as error:
        raise RuntimeError(f"No se pudo abrir Outlook clásico: {error}") from error
