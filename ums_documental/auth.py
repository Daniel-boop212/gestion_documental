def admin_session():
    return {"role": "admin", "service_code": None}


def service_session(service_code):
    return {"role": "service", "service_code": service_code}


def can_edit(session):
    return session and session.get("role") == "admin"


def can_view_document(session, document):
    if not session or not document:
        return False
    if session.get("role") == "admin":
        return True
    return document.get("service_code") == session.get("service_code")
