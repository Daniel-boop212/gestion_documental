INTERNAL_DOCUMENT_TITLES = [
    "Capacidad Instalada",
    "Análisis de suficiencia del talento humano",
    "Plan de mantenimiento de equipos biomédicos",
    "Plan de mantenimiento de equipos de cómputo",
    "Plan de mantenimiento de equipos de refrigeración",
    "Plan de mantenimiento de la infraestructura",
    "Plan de mantenimiento de tanques de almacenamiento",
    "Plan de mantenimiento de equipos de comunicaciones",
    "Licencia de funcionamiento del equipo de rayos X",
    "Licencia de funcionamiento del equipo de rayos X odontológico",
    "Concepto sanitario",
    "Análisis de suficiencia de equipos biomédicos",
    "Certificado de ingenieros del software",
    "Resolución de medicamentos de control especial",
    "Programa de seguridad del paciente",
    "Convenios de interdependencia",
    "Contratos con EAPB",
    "Acta de adopción de prácticas seguras",
    "Acta de adopción de guías de práctica clínica",
    "Políticas institucionales",
    "Actas de conformación de comités institucionales",
    "Inscripción en el RELAB",
    "Licencia de construcción y planos",
    "Certificado de bomberos",
    "Certificado del mantenimiento de la red de gases",
    "Certificado del mantenimiento del ascensor",
    "Certificado de habilitación",
    "Portafolio de servicios",
    "Distintivos de habilitación",
    "Estudio de suelo",
    "Documentos financieros",
]


def default_internal_documents():
    return [
        {"key": f"INT-{index:02d}", "title": title, "files": []}
        for index, title in enumerate(INTERNAL_DOCUMENT_TITLES, start=1)
    ]
