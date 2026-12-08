"""Private photographic evidence of a declaration or a single reception."""

from io import BytesIO
from uuid import uuid4

import azure.functions as func
from PIL import Image, UnidentifiedImageError

from database import execute, one, rows
from errors import AppError
from http_helpers import endpoint, uid
from security import client_request, request_access, require_role, session, technical_only
from services import storage

bp = func.Blueprint()
MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def accessible(db, user, request):
    if not technical_only(user) or client_request(user, request):
        return None
    return {
        s["id"]
        for s in rows(
            db,
            """SELECT DISTINCT m.id FROM muestras m JOIN ensayos_muestra a
        ON a.muestra_id=m.id WHERE m.solicitud_id=:rid AND a.tecnico_id=:u""",
            rid=request["id"],
            u=user["id"],
        )
    }


def photo_visible(row, allowed, current):
    if allowed is None:
        return True
    scope = set(row["alcance"]) if row["operacion"] or row["sample_id"] else current | set(row["alcance"])
    return bool(scope) and scope <= allowed


def read_image(req):
    data = req.get_body()
    if len(data) > 10 * 1024 * 1024:
        raise AppError(413, "Cada foto admite hasta 10 MB.")
    try:
        with Image.open(BytesIO(data)) as img:
            mime = MIME.get(img.format)
            if not mime or mime != req.headers.get("content-type", "").split(";")[0].lower():
                raise AppError(415, "Selecciona una imagen JPEG, PNG o WebP.")
            if img.width * img.height > 32_000_000 or getattr(img, "n_frames", 1) != 1:
                raise AppError(400, "Utiliza una foto fija de hasta 32 megapíxeles.")
            img.verify()
        with Image.open(BytesIO(data)) as img:
            img.load()
    except (ValueError, OSError, UnidentifiedImageError, SyntaxError, Image.DecompressionBombError):
        raise AppError(400, "La imagen está dañada o es demasiado grande.") from None
    return data, mime


@bp.route(route="requests/{rid}/photos", methods=["GET", "POST"])
@endpoint
def photos(db, req):
    user, rid = session(db, req), uid(req.route_params["rid"])
    if req.method == "POST":
        request_access(db, user, rid)
        execute(db, "SELECT id FROM solicitudes WHERE id=:rid FOR UPDATE", rid=rid)
    request = request_access(db, user, rid)
    current = {r["id"] for r in rows(db, "SELECT id FROM muestras WHERE solicitud_id=:rid", rid=rid)}
    allowed = accessible(db, user, request)
    if req.method == "GET":
        found = rows(
            db,
            "SELECT id,muestra_id,operacion,alcance,creado_en FROM fotos WHERE solicitud_id=:rid ORDER BY creado_en,id",
            rid=rid,
        )
        return [
            {k: v for k, v in f.items() if k != "alcance"}
            for f in found
            if photo_visible(f, allowed, current)
        ]
    if request["request_status"] != "CREATED":
        raise AppError(409, "La solicitud ya no admite cambios.")
    op = uid(req.params["operation"]) if req.params.get("operation") else None
    sid = uid(req.params["sample"]) if req.params.get("sample") else None
    fid = uid(req.params.get("id"))
    scope = current
    if op:
        require_role(user, "MANAGER", "TECH")
        event = one(
            db,
            "SELECT detalle FROM actividad WHERE solicitud_id=:rid AND autor_id=:u AND detalle->>'operation_id'=:op",
            rid=rid,
            u=user["id"],
            op=str(op),
        )
        if not event:
            raise AppError(404, "Recepción no encontrada.")
        scope = {uid(x["sample_id"]) for x in event["detail"]["samples"]}
    elif not client_request(user, request) or request["status"] not in (
        "DRAFT",
        "WAITING_ASSAYS",
        "SUBMITTED",
        "OBSERVED",
    ):
        raise AppError(403, "Solo el autor puede adjuntar fotos al editar la declaración.")
    if sid and sid not in scope or allowed is not None and not ({sid} if sid else scope) <= allowed:
        raise AppError(404, "Muestra no disponible.")
    prior = rows(
        db,
        "SELECT id,muestra_id FROM fotos WHERE solicitud_id=:rid AND operacion IS NOT DISTINCT FROM CAST(:op AS uuid)",
        rid=rid,
        op=op,
    )
    if any(f["id"] == fid and f["sample_id"] == sid for f in prior):
        return {"id": fid}
    replacing = uid(req.params["replace"]) if req.params.get("replace") else None
    if replacing:
        if op or not any(f["id"] == replacing and f["sample_id"] == sid for f in prior):
            raise AppError(409, "La foto cambió. Actualiza la selección.")
        prior = [f for f in prior if f["id"] != replacing]
    opposite = {f["id"] for f in prior if bool(f["sample_id"]) != bool(sid)}
    switching = not op and req.params.get("change_mode") == "true"
    if switching:
        prior = [f for f in prior if f["id"] not in opposite]
    if any(not sid or not f["sample_id"] or sid == f["sample_id"] for f in prior):
        raise AppError(409, "Ya existe una foto para esta selección.")
    data, mime = read_image(req)
    if switching and opposite:
        execute(db, "DELETE FROM fotos WHERE solicitud_id=:rid AND id=ANY(:ids)", rid=rid, ids=list(opposite))
    if replacing:
        execute(db, "DELETE FROM fotos WHERE id=:id", id=replacing)
    folder = "recepcion" if op else "solicitud"
    key = f"fotos/{folder}/{rid}/{uuid4()}"
    execute(
        db,
        """INSERT INTO fotos(id,solicitud_id,muestra_id,operacion,alcance,clave_archivo,formato,autor_id)
            VALUES(:id,:rid,:sid,:op,:scope,:key,:mime,:u)""",
        id=fid,
        rid=rid,
        sid=sid,
        op=op,
        scope=[sid] if sid else list(scope),
        key=key,
        mime=mime,
        u=user["id"],
    )
    storage.put(key, data, mime)
    return {"id": fid}


@bp.route(route="requests/{rid}/photos/{fid}", methods=["GET", "DELETE"])
@endpoint
def photo(db, req):
    user, rid, fid = session(db, req), uid(req.route_params["rid"]), uid(req.route_params["fid"])
    request = request_access(db, user, rid)
    if req.method == "DELETE":
        execute(db, "SELECT id FROM solicitudes WHERE id=:rid FOR UPDATE", rid=rid)
        request = request_access(db, user, rid)
    row = one(db, "SELECT * FROM fotos WHERE solicitud_id=:rid AND id=:fid", rid=rid, fid=fid)
    allowed = accessible(db, user, request)
    current = (
        {x["id"] for x in rows(db, "SELECT id FROM muestras WHERE solicitud_id=:rid", rid=rid)}
        if allowed is not None
        else set()
    )
    if not row or not photo_visible(row, allowed, current):
        raise AppError(404, "Foto no encontrada.")
    if req.method == "DELETE":
        if (
            row["operacion"]
            or not client_request(user, request)
            or request["request_status"] != "CREATED"
            or request["status"] not in ("DRAFT", "WAITING_ASSAYS", "SUBMITTED", "OBSERVED")
        ):
            raise AppError(403, "No se puede retirar esta foto.")
        execute(db, "DELETE FROM fotos WHERE id=:id", id=fid)
        return {"ok": True}
    return func.HttpResponse(
        storage.get(row["storage_key"]),
        mimetype=row["formato"],
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )
