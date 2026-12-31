import hashlib
from uuid import uuid4

import azure.functions as func

from blueprints.laboratory import SCOPE, page_result
from blueprints.photos import read_image
from database import execute, one, rows
from errors import AppError
from http_helpers import body, endpoint, uid
from security import (
    client_request,
    global_reader,
    laboratory_access,
    rate_limit,
    request_access,
    require_role,
    scope_params,
    session,
)
from services import documents as d
from services import post_commit, sample_export, storage
from services.common import audit, touch
from services.filters import request_filters, sort_order
from services.workflow import EDITABLE_STAGES, detail, require_approved
from validation import SampleMatrixExport

bp = func.Blueprint()
REPORT_SORTS = {
    "name": "lower(d.nombre)",
    "request": "r.codigo",
    "requester": "lower(author.nombre)",
    "uploaded": "d.creado_en",
}


def pdf_response(content, name, inline=False):
    return func.HttpResponse(
        content,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'{"inline" if inline else "attachment"}; filename="{name}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


def xlsx_response(content, name):
    return func.HttpResponse(
        content,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


@bp.route(route="requests/{rid}/reports", methods=["POST"])
@endpoint
def upload(db, req):
    u, rid = session(db, req), uid(req.route_params["rid"])
    require_role(u, "MANAGER", "TECH")
    rate_limit(f"pdf-upload:{u['id']}", maximum=10, minutes=15)
    try:
        version = int(req.headers.get("x-request-version", ""))
        if version < 1:
            raise ValueError()
    except ValueError:
        raise AppError(400, "Falta la versión de la solicitud.") from None
    require_approved(laboratory_access(db, u, rid, version))
    if req.headers.get("content-type", "").split(";")[0] != "application/pdf":
        raise AppError(415, "Se requiere application/pdf.")
    content = req.get_body()
    d.validate_pdf(content)
    report_version = one(
        db, "SELECT coalesce(max(version),0)+1 v FROM informes WHERE solicitud_id=:id", id=rid
    )["v"]
    did = uuid4()
    key = f"{rid}/{did}.pdf"
    name = f"Informe-{report_version}.pdf"
    storage.put(key, content)
    report = one(
        db,
        "INSERT INTO informes(id,solicitud_id,version,nombre,clave_archivo,sha256,tamano_bytes,subido_por)\n        VALUES(:id,:rid,:version,:name,:key,:sha,:bytes,:uid) RETURNING id,version,nombre",
        id=did,
        rid=rid,
        version=report_version,
        name=name,
        key=key,
        sha=hashlib.sha256(content).hexdigest(),
        bytes=len(content),
        uid=u["id"],
    )
    audit(db, u, "Informe disponible", rid, {"report_id": did, "version": report_version}, internal=False)
    touch(db, rid)
    return report


@bp.route(route="reports", methods=["GET"])
@endpoint
def reports(db, req):
    u = session(db, req)
    where = (
        SCOPE
        + " AND (:project='' OR r.proyecto_id::text=:project) AND (:request='' OR r.id::text=:request) AND r.codigo ILIKE :q"
    )
    params = {
        **scope_params(u),
        "project": req.params.get("project", ""),
        "request": req.params.get("request", ""),
        "q": "%" + req.params.get("q", "")[:150] + "%",
    }
    extra = []
    request_filters(req, extra, params)
    if extra:
        where += " AND " + " AND ".join(extra)
    return page_result(
        db,
        req,
        "SELECT d.id,d.solicitud_id,d.version,d.nombre,d.tamano_bytes,d.creado_en,r.codigo request_code,r.proyecto_id project_code,u.nombre uploaded_by_name,author.nombre requester_name,org.nombre organization_name",
        "FROM informes d JOIN solicitudes r ON r.id=d.solicitud_id JOIN usuarios u ON u.id=d.subido_por JOIN usuarios author ON author.id=r.creado_por JOIN empresas org ON org.id=r.empresa_id",
        where,
        params,
        sort_order(req, REPORT_SORTS, "d.creado_en DESC,d.id"),
    )


@bp.route(route="reports/{did}/download", methods=["GET"])
@endpoint
def download(db, req):
    u = session(db, req)
    rate_limit(f"pdf-read:{u['id']}", maximum=30, minutes=1)
    doc = one(db, "SELECT * FROM informes WHERE id=:id", id=uid(req.route_params["did"]))
    if not doc:
        raise AppError(404, "Informe no encontrado.")
    request_access(db, u, doc["request_id"])
    content = storage.get(doc["storage_key"])
    audit(db, u, "Informe consultado", doc["request_id"], {"report_id": doc["id"]})
    return pdf_response(content, doc["name"], req.params.get("inline") == "true")


@bp.route(route="sample-matrix/{format}", methods=["POST"])
@endpoint
def export_sample_matrix(db, req):
    u = session(db, req)
    require_role(u, "CLIENT")
    rate_limit(f"pdf-read:{u['id']}", maximum=30, minutes=1)
    kind = req.route_params["format"]
    if kind not in ("pdf", "xlsx"):
        raise AppError(404, "Formato no disponible.")
    data = body(req, SampleMatrixExport)
    ids = list(dict.fromkeys(data.assay_columns))
    found = {
        a["id"]: a
        for a in rows(db, "SELECT id,codigo,nombre,metodo FROM catalogo_ensayos WHERE id=ANY(:ids)", ids=ids)
    }
    if len(found) != len(ids):
        raise AppError(404, "Ensayo no encontrado.")
    assays = [found[i] for i in ids]
    if kind == "pdf":
        return pdf_response(sample_export.render_pdf(data, assays), "muestras.pdf")
    return xlsx_response(sample_export.render_xlsx(data, assays), "muestras.xlsx")


@bp.route(route="requests/{rid}/matrix", methods=["GET"])
@endpoint
def request_matrix(db, req):
    """The client's chain spreadsheet built from the saved request, for whoever reviews it."""
    user = session(db, req)
    request = detail(db, user, uid(req.route_params["rid"]))
    if not request["can_export"]:
        raise AppError(403, "No tienes permiso para esta operación.")
    rate_limit(f"pdf-read:{user['id']}", maximum=30, minutes=1)
    assays = {
        a["id"]: a
        for a in rows(
            db,
            "SELECT id,codigo,nombre,metodo FROM catalogo_ensayos WHERE id=ANY(:ids)",
            ids=request["assay_columns"],
        )
    }
    content = sample_export.render_xlsx(
        sample_export.stored_matrix(request), [assays[i] for i in request["assay_columns"]]
    )
    return xlsx_response(content, f"muestras-{request['code']}.xlsx")


@bp.route(route="requests/{rid}/print/{kind}", methods=["GET"])
@endpoint
def print_document(db, req):
    u = session(db, req)
    require_role(u, "MANAGER", "TECH")
    rate_limit(f"pdf-read:{u['id']}", maximum=30, minutes=1)
    kind = req.route_params["kind"]
    if kind not in ("receipt", "labels"):
        raise AppError(404, "Documento no disponible.")
    data = detail(db, u, uid(req.route_params["rid"]))
    laboratory_access(db, u, data["id"])
    data["samples"] = [s for s in data["samples"] if s["can_print"]]
    if kind == "labels":
        ids = req.params.get("sample_ids", "").split(",")
        if not ids or not all(ids) or len(ids) > 200:
            raise AppError(400, "Selecciona entre 1 y 200 muestras recibidas.")
        selected = {uid(i) for i in ids}
        if len(selected) != len(ids):
            raise AppError(400, "Muestra duplicada.")
        samples = {s["id"]: s for s in data["samples"]}
        if not selected.issubset(samples):
            raise AppError(404, "Muestra no encontrada.")
        data["samples"] = [samples[uid(i)] for i in ids]
        if any(
            not s["received_at"] or not s["codigo_recepcion"] or not s["codigo_laboratorio"]
            for s in data["samples"]
        ):
            raise AppError(409, "Confirma la recepción y los códigos antes de imprimir.")
    return pdf_response(d.render(data, kind), kind + ".pdf")


def custody_key(rid, file_id):
    # Reuse the existing deletion worker, including abandoned uploads from drafts.
    return f"fotos/solicitud/{rid}/cadena-{file_id}"


@bp.route(route="requests/{rid}/custody", methods=["GET", "PUT", "DELETE"])
@endpoint
def custody(db, req):
    user, rid = session(db, req), uid(req.route_params["rid"])
    version = None
    if req.method != "GET":
        try:
            version = int(req.headers.get("x-request-version", ""))
            if version < 1:
                raise ValueError()
        except ValueError:
            raise AppError(400, "Falta la versión de la solicitud.") from None
    request = request_access(db, user, rid, version)
    owner = client_request(user, request)
    if req.method == "GET":
        if not (owner or global_reader(user)):
            raise AppError(404, "Cadena de custodia no disponible.")
    elif not owner or request["status"] not in EDITABLE_STAGES:
        raise AppError(403, "Solo el autor puede modificar la cadena durante la edición.")

    current = one(db, "SELECT id,formato FROM cadenas_custodia WHERE solicitud_id=:rid", rid=rid)
    if req.method == "GET":
        if not current or (req.params.get("id") and uid(req.params["id"]) != current["id"]):
            raise AppError(404, "Cadena de custodia no disponible.")
        rate_limit(f"pdf-read:{user['id']}", maximum=30, minutes=1)
        mime = current["formato"]
        ext = mime.split("/")[1]
        return func.HttpResponse(
            storage.get(custody_key(rid, current["id"])),
            mimetype=mime,
            headers={
                "Content-Disposition": f'attachment; filename="cadena-custodia.{ext}"',
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "sandbox",
            },
        )
    if req.method == "PUT":
        mime = req.headers.get("content-type", "").split(";")[0].lower()
        if mime == "application/pdf":
            content = req.get_body()
            d.validate_pdf(content)
        elif mime in ("image/jpeg", "image/png", "image/webp"):
            content, mime = read_image(req)
        else:
            raise AppError(415, "Adjunta la cadena en PDF, JPEG, PNG o WebP.")
    elif not current:
        raise AppError(404, "Cadena de custodia no disponible.")

    if current:
        execute(db, "DELETE FROM cadenas_custodia WHERE solicitud_id=:rid", rid=rid)
        old_key = custody_key(rid, current["id"])
        post_commit.after_commit(lambda: storage.delete(old_key))
    saved = None
    if req.method == "PUT":
        saved = one(
            db,
            """INSERT INTO cadenas_custodia(solicitud_id,formato,autor_id)
            VALUES(:rid,:mime,:uid) RETURNING id,formato AS mime,creado_en""",
            rid=rid,
            mime=mime,
            uid=user["id"],
        )
    touch(db, rid)
    action = ("reemplazada" if current else "adjuntada") if saved else "retirada"
    audit(db, user, f"Cadena de custodia {action}", rid, {"version": version + 1}, internal=False)
    if saved:
        storage.put(custody_key(rid, saved["id"]), content, mime)
    return {"version": version + 1, "custody_file": saved}
