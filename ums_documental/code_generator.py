def pad_sequence(sequence):
    return str(sequence).zfill(3)


def build_document_code(service_code, document_type_code, sequence):
    return f"UMS-{service_code}-{document_type_code}-{pad_sequence(sequence)}"


def max_document_sequence(documents):
    values = []
    for document in documents:
        try:
            values.append(int(document.get("sequence", 0)))
        except (TypeError, ValueError):
            values.append(0)
    return max(values, default=0)


def next_sequence(documents, committed_sequence=None):
    used = set()
    for document in documents:
        try:
            sequence = int(document.get("sequence", 0))
        except (TypeError, ValueError):
            continue
        if sequence > 0:
            used.add(sequence)

    sequence = 1
    while sequence in used:
        sequence += 1
    return sequence
