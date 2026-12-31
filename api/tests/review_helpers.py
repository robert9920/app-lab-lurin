from database import execute
from services import workflow as w
from validation import AssaysReview


def approve_defined(db, user, rid, version):
    """Comercial approves every reviewable assay; the quote gate has its own tests."""
    tasks = w.detail(db, user, rid)["tasks"]
    w.review_assays(
        db,
        user,
        rid,
        AssaysReview(
            version=version,
            decisions=[{"task_id": t["id"], "decision": "APPROVED"} for t in tasks if t["can_review"]],
        ),
    )
    execute(
        db,
        "UPDATE ensayos_muestra a SET cotizacion_exenta=true FROM muestras s"
        " WHERE s.id=a.muestra_id AND s.solicitud_id=:rid AND a.estado_revision='APPROVED'",
        rid=rid,
    )
