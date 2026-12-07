"""Legacy stub — filling lives in ``document_filler.services.filler``."""


def project_status() -> dict[str, object]:
    return {
        "implemented": True,
        "message": "PV template fill and Word export are available from the main window.",
        "planned_exports": ["pdf", "print"],
    }