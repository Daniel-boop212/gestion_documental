def admin_session():
    return {"role": "admin", "service_code": None}


def service_session(user):
    return {"role": "service", "service_code": user.get("service_code"), "user": dict(user)}


def can_edit(session):
    return session and session.get("role") == "admin"


def can_view_document(session, document):
    if not session or not document:
        return False
    if session.get("role") == "admin":
        return True
    user_id = session.get("user", {}).get("id")
    return document.get("service_code") == session.get("service_code") or user_id in (document.get("shared_user_ids") or [])
