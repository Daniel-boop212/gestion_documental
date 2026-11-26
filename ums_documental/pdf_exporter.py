from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .actas import ACTA_LABELS, acta_from_document
from .catalogs import find_document_type, find_service


def export_acta_pdf(document, kind, destination, organization=None):
    destination = Path(destination)
    organization = organization or {}
    organization_name = organization.get("name") or "Clinica"
    logo_value = organization.get("logo_path") or ""
    logo_path = Path(logo_value) if logo_value else None
    acta = acta_from_document(document, kind)
    service = find_service(document.get("service_code"))
    document_type = find_document_type(document.get("document_type_code"))
    styles = getSampleStyleSheet()
    normal = styles["BodyText"]
    title = styles["Title"]
    heading = styles["Heading2"]

    doc = SimpleDocTemplate(
        str(destination),
        pagesize=letter,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    header_cells = []
    if logo_path and logo_path.exists():
        try:
            logo = Image(str(logo_path))
            logo._restrictSize(3.4 * cm, 2.0 * cm)
            header_cells.append(logo)
        except Exception:
            header_cells.append(Paragraph("", normal))
    else:
        header_cells.append(Paragraph("", normal))

    header_cells.append(Paragraph(f"<b>{organization_name}</b><br/>{ACTA_LABELS[kind]}", title))
    header = Table([header_cells], colWidths=[4.0 * cm, 12.0 * cm])
    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))

    story = [header, Spacer(1, 0.2 * cm)]

    responsible_label = "Responsable" if kind == "socialization" else "Responsable de aprobación"
    rows = [
        ("Código del documento", document.get("code", "")),
        ("Nombre del documento", document.get("name", "")),
        ("Servicio", service["name"] if service else document.get("service_code", "")),
        ("Tipo documental", document_type["name"] if document_type else document.get("document_type_code", "")),
        ("Fecha del acta", acta.get("date", "")),
        (responsible_label, acta.get("approval_responsible", "")),
        ("Responsable de implementación", acta.get("implementation_responsible", "")),
    ]
    table = Table(
        [[Paragraph(f"<b>{label}</b>", normal), Paragraph(value or "Sin registrar", normal)] for label, value in rows],
        colWidths=[6.2 * cm, 9.8 * cm],
    )
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cfd8dc")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#edf3f6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.extend([table, Spacer(1, 0.55 * cm), Paragraph("Observaciones", heading)])
    story.append(Paragraph((acta.get("observations") or "Sin observaciones").replace("\n", "<br/>"), normal))

    signature_path = acta.get("signature_path")
    if signature_path and Path(signature_path).exists():
        signature_label = "Firma del responsable" if kind == "socialization" else "Firma del responsable de aprobación"
        story.extend([Spacer(1, 0.7 * cm), Paragraph(signature_label, heading)])
        signature = Image(signature_path)
        signature._restrictSize(8 * cm, 3.5 * cm)
        story.append(signature)

    story.extend([
        Spacer(1, 0.8 * cm),
        Paragraph(f"Documento generado por la aplicación local de Gestión Documental {organization_name}.", styles["Italic"]),
    ])
    doc.build(story)
    return str(destination)
