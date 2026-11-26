SERVICES = [
    {"code": "GR", "name": "Servicio Gerencial"},
    {"code": "FR", "name": "Servicio facturación y registro"},
    {"code": "CM", "name": "Servicio comercial"},
    {"code": "MC", "name": "Servicio de mejora continua"},
    {"code": "CE", "name": "Servicio de consulta externa"},
    {"code": "FM", "name": "Servicio de farmacia"},
    {"code": "TH", "name": "Servicio de talento humano"},
    {"code": "MN", "name": "Servicio de mantenimiento"},
    {"code": "CO", "name": "Servicio de compras"},
    {"code": "HS", "name": "Servicio de hospitalización"},
    {"code": "CX", "name": "Servicio de cirugía"},
    {"code": "GI", "name": "Servicio de ginecología"},
    {"code": "PE", "name": "Servicio de pediatría"},
    {"code": "MI", "name": "Servicio de medicina interna"},
    {"code": "OR", "name": "Servicio de ortopedia"},
    {"code": "GS", "name": "Servicio de gastroenterología"},
    {"code": "DM", "name": "Servicio de dermatología"},
    {"code": "UR", "name": "Servicio de urología"},
    {"code": "RA", "name": "Servicio de rayos X"},
    {"code": "RI", "name": "Servicio de radiología intervencionista"},
    {"code": "SP", "name": "Sala de Procedimientos"},
    {"code": "FT", "name": "Servicio de fisioterapia"},
    {"code": "FO", "name": "Servicio de fonoaudiología"},
    {"code": "AN", "name": "Servicio de anestesiología"},
    {"code": "PS", "name": "Servicio de psicología"},
    {"code": "CP", "name": "Servicio de cirugía plástica"},
    {"code": "NU", "name": "Servicio de nutrición"},
    {"code": "CF", "name": "Servicio de cuarto frío"},
    {"code": "GT", "name": "Servicio de gestión pre transfusional"},
    {"code": "LB", "name": "Servicio de laboratorio"},
    {"code": "OD", "name": "Servicio de odontología"},
    {"code": "TO", "name": "Servicio de terapia ocupacional"},
    {"code": "TM", "name": "Servicio de toma de muestras / telemedicina"},
    {"code": "OT", "name": "Servicio de otorrinolaringología"},
    {"code": "MX", "name": "Servicio de cirugía maxilofacial"},
    {"code": "ES", "name": "Servicio de esterilización"},
]

DOCUMENT_TYPES = [
    {"code": "MA", "name": "Manual"},
    {"code": "PX", "name": "Procedimientos"},
    {"code": "IN", "name": "Instructivos"},
    {"code": "IF", "name": "Informes"},
    {"code": "PT", "name": "Protocolos"},
    {"code": "GU", "name": "Guías"},
    {"code": "PL", "name": "Planes"},
    {"code": "PR", "name": "Programas"},
    {"code": "FT", "name": "Formatos"},
    {"code": "LI", "name": "Lista"},
    {"code": "MO", "name": "Modelo"},
    {"code": "CS", "name": "Consentimiento"},
    {"code": "RM", "name": "Recomendación"},
    {"code": "PO", "name": "Política"},
    {"code": "RU", "name": "Rutas"},
    {"code": "CR", "name": "Certificado"},
]


def service_label(service):
    return f"{service['code']} - {service['name']}"


def document_type_label(document_type):
    return f"{document_type['code']} - {document_type['name']}"


def find_service(code):
    return next((service for service in SERVICES if service["code"] == code), None)


def find_document_type(code):
    return next((item for item in DOCUMENT_TYPES if item["code"] == code), None)
