ACTA_APPROVAL = "approval"
ACTA_SOCIALIZATION = "socialization"

ACTA_LABELS = {
    ACTA_APPROVAL: "Acta de aprobación",
    ACTA_SOCIALIZATION: "Acta de socialización",
}


def empty_acta():
    return {
        "date": "",
        "approval_responsible": "",
        "implementation_responsible": "",
        "observations": "",
        "signature_path": "",
        "signature_name": "",
        "pdf_path": "",
        "pdf_name": "",
    }


def acta_from_document(document, kind):
    actas = document.get("actas") or {}
    data = empty_acta()
    data.update(actas.get(kind) or {})

    legacy_key = "approval_minutes" if kind == ACTA_APPROVAL else "socialization_minutes"
    if not data["observations"] and document.get(legacy_key):
        data["observations"] = document.get(legacy_key, "")

    return data
