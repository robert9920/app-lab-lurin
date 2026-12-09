import logging

from azure.core.exceptions import AzureError

from database import execute, rows
from services.storage import delete_draft_photos

log = logging.getLogger(__name__)


def clean_deleted_drafts(db, batch_size=5):
    pending = rows(
        db,
        """SELECT id FROM borradores_eliminados WHERE fotos_pendientes
        ORDER BY ultimo_intento_en NULLS FIRST, eliminado_en, id LIMIT :limit
        FOR UPDATE SKIP LOCKED""",
        limit=batch_size,
    )
    for draft in pending:
        try:
            completed = delete_draft_photos(draft["id"])
        except (AzureError, OSError) as error:
            log.warning("Limpieza de fotos de borrador pendiente: %s", type(error).__name__)
            completed = False
        execute(
            db,
            """UPDATE borradores_eliminados
            SET fotos_pendientes=:pending,ultimo_intento_en=clock_timestamp() WHERE id=:id""",
            pending=not completed,
            id=draft["id"],
        )
