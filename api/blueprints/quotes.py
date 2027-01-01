import hashlib

import azure.functions as func

from blueprints.documents import pdf_response
from blueprints.laboratory import page_result
from blueprints.photos import read_image
from database import one, rows
from errors import AppError
from http_helpers import body, endpoint, uid
from quote_validation import QuoteInput, QuoteIssue, QuoteRules
from security import client_request, rate_limit, request_access, require_role, session
from services import documents, storage, workflow
from services import quotes as service
from services.filters import date_range, sort_order
from services.statuses import csv_values
from validation import QuoteDecision

bp = func.Blueprint()


def quoter(db, req):
    user = session(db, req)
    require_role(user, "QUOTER")
    return user


QUOTE_NAMES = {key: f"btrim(v.datos->'calculation'->'header'->>'{key}')" for key in ("customer", "contact")}
# The same two people before a quote exists, taken from the request.
REQUEST_NAMES = {"customer": "btrim(o.nombre)", "contact": "btrim(u.nombre)"}
APPROVAL_STATUSES = ("TO_REVIEW", "TO_QUOTE", "PENDING", "APPROVED", "REJECTED", "DIRECT", "NONE")

QUOTE_SORTS = {
    "request": "x.request_code",
    "code": "x.codigo",
    "customer": "lower(x.customer)",
    "creator": "lower(x.creator_name)",
    "status": "array_position(ARRAY['TO_REVIEW','TO_QUOTE','PENDING','REJECTED','APPROVED'],x.approval_status)",
    "issued": "x.issue_date",
    "valid_until": "x.valid_until",
    "total": "x.total",
}


def quote_name_id(name):
    return f"md5(lower({name}))"


@bp.route(route="quotes", methods=["GET"])
@endpoint
def quote_history(db, req):
    quoter(db, req)
    params = {"q": "%" + req.params.get("q", "").strip()[:150] + "%"}
    branches = []
    for names, codes in ((QUOTE_NAMES, ("q.codigo", "r.codigo")), (REQUEST_NAMES, ("r.codigo",))):
        filters = ["(" + " OR ".join(f"{field} ILIKE :q" for field in codes) + ")"]
        for key, field in names.items():
            if req.params.get(key):
                params[key] = req.params[key]
                filters.append(quote_name_id(field) + "=:" + key)
        branches.append(filters)
    for key, day in date_range(req).items():
        # The Emisión column of the list; only emitted quotes have it.
        params[key] = day.isoformat()
        operator = "<=" if key == "created_to" else ">="
        branches[0].append(f"v.datos->'calculation'->'header'->>'issue_date' {operator} :{key}")
        if "false" not in branches[1]:
            branches[1].append("false")
    where = "true"
    if statuses := csv_values(req, "approval_status", set(APPROVAL_STATUSES)):
        params["statuses"] = statuses
        where = (
            "(x.approval_status=ANY(:statuses) OR ('TO_REVIEW'=ANY(:statuses) AND x.review_count>0)"
            " OR ('TO_QUOTE'=ANY(:statuses) AND x.unquoted_count>0))"
        )
    return page_result(
        db,
        req,
        "SELECT x.*",
        service.history_source(*branches),
        where,
        params,
        sort_order(req, QUOTE_SORTS, "x.creado_en DESC,x.id,x.solicitud_id"),
    )


@bp.route(route="quotes/filter-options", methods=["GET"])
@endpoint
def quote_filter_options(db, req):
    quoter(db, req)
    field = QUOTE_NAMES.get(req.params.get("kind"))
    if field is None:
        raise AppError(400, "Selecciona Cliente o Persona de contacto.")
    return page_result(
        db,
        req,
        "SELECT id,name",
        f"""FROM (
          SELECT {quote_name_id("value")} id,min(value) name FROM (
            SELECT {field} FROM revisiones_cotizacion v
            UNION SELECT {REQUEST_NAMES[req.params["kind"]]} FROM solicitudes r
            JOIN empresas o ON o.id=r.empresa_id JOIN usuarios u ON u.id=r.creado_por
            WHERE {service.OPEN_REQUEST}
          ) names(value) WHERE value <> '' AND value ILIKE :q GROUP BY 1
        ) options""",
        "(:selected='' OR id=:selected)",
        {"q": "%" + req.params.get("q", "").strip()[:200] + "%", "selected": req.params.get("selected", "")},
        "lower(name),name,id",
    )


@bp.route(route="quotes/requests", methods=["GET"])
@endpoint
def quote_requests(db, req):
    quoter(db, req)
    return page_result(
        db,
        req,
        "SELECT r.id,r.codigo,o.nombre,r.proyecto_id",
        "FROM solicitudes r JOIN empresas o ON r.empresa_id=o.id",
        service.ELIGIBLE
        + """ AND (:selected='' OR r.id::text=:selected)
        AND (r.codigo ILIKE :q OR o.nombre ILIKE :q OR r.proyecto_id ILIKE :q)""",
        {"q": "%" + req.params.get("q", "").strip()[:150] + "%", "selected": req.params.get("selected", "")},
        "r.creado_en DESC,r.id",
    )


@bp.route(route="quotes/catalog", methods=["GET"])
@endpoint
def quote_catalog(db, req):
    quoter(db, req)
    return rows(
        db,
        """SELECT id,codigo,nombre,metodo,categoria,precio,dias_minimos,dias_maximos,
        masa_referencia_kg,precio_piso,codigo_servicio FROM catalogo_ensayos
        WHERE activo ORDER BY categoria,codigo""",
    )


@bp.route(route="quotes/rules", methods=["GET", "PUT"])
@endpoint
def quote_rules(db, req):
    user = quoter(db, req)
    if req.method == "PUT":
        return service.save_rules(db, user, body(req, QuoteRules))
    return service.get_rules(db)


@bp.route(route="quotes/prepare", methods=["GET"])
@endpoint
def prepare_quote(db, req):
    user = quoter(db, req)
    rid = uid(req.params["request_id"]) if req.params.get("request_id") else None
    return service.initial(db, user, rid)


@bp.route(route="quotes/calculate", methods=["POST"])
@endpoint
def calculate_quote(db, req):
    quoter(db, req)
    return service.calculate(db, body(req, QuoteInput))[0]


@bp.route(route="quotes/issue", methods=["POST"])
@endpoint
def issue_quote(db, req):
    user = quoter(db, req)
    rate_limit(f"quote-issue:{user['id']}", maximum=6, minutes=1)
    return service.issue(db, user, body(req, QuoteIssue))


@bp.route(route="quotes/{qid:guid}", methods=["GET"])
@endpoint
def quote_detail(db, req):
    quoter(db, req)
    return service.detail(db, uid(req.route_params["qid"]))


@bp.route(route="quotes/{qid:guid}/revisions/{did:guid}", methods=["PUT"])
@endpoint
def replace_quote_revision(db, req):
    user = quoter(db, req)
    rate_limit(f"quote-issue:{user['id']}", maximum=6, minutes=1)
    return service.replace(
        db, user, uid(req.route_params["qid"]), uid(req.route_params["did"]), body(req, QuoteIssue)
    )


@bp.route(route="quotes/{qid:guid}/revisions/{did:guid}/download", methods=["GET"])
@endpoint
def download_quote(db, req):
    user = quoter(db, req)
    rate_limit(f"pdf-read:{user['id']}", maximum=30, minutes=1)
    document = one(
        db,
        """SELECT v.revision,v.clave_archivo,v.sha256,q.codigo
        FROM revisiones_cotizacion v JOIN cotizaciones q ON v.cotizacion_id=q.id
        WHERE q.id=:qid AND v.id=:did""",
        qid=uid(req.route_params["qid"]),
        did=uid(req.route_params["did"]),
    )
    if not document:
        raise AppError(404, "Revisión no encontrada.")
    content = stored_file(document["storage_key"], document["sha256"])
    return pdf_response(content, f"{document['code']}-R{document['revision']}.pdf")


@bp.route(route="quotes/{qid:guid}/revisions/{did:guid}/approval", methods=["PUT"])
@endpoint
def record_quote_approval(db, req):
    """Comercial registers the client's acceptance; the evidence file is mandatory."""
    user = quoter(db, req)
    rate_limit(f"pdf-upload:{user['id']}", maximum=10, minutes=15)
    series = service.quote_series(db, qid=uid(req.route_params["qid"]))
    if not series:
        raise AppError(404, "Cotización no encontrada.")
    if not series["request_id"]:
        raise AppError(400, "Las cotizaciones directas no requieren aprobación en la aplicación.")
    mime = req.headers.get("content-type", "").split(";")[0].lower()
    if mime == "application/pdf":
        content = req.get_body()
        documents.validate_pdf(content)
    elif mime in ("image/jpeg", "image/png", "image/webp"):
        content, mime = read_image(req)
    else:
        raise AppError(415, "Adjunta la evidencia en PDF, JPEG, PNG o WebP.")
    service.record_decision(
        db,
        user,
        series["request_id"],
        uid(req.route_params["did"]),
        req.headers.get("x-quote-sha256", ""),
        "APPROVED",
        evidence=(content, mime),
    )
    return service.detail(db, series["id"])


def stored_file(key, sha256):
    content = storage.get(key)
    if hashlib.sha256(content).hexdigest() != sha256:
        raise AppError(503, "El archivo no está disponible en este momento.")
    return content


def client_quote(db, req):
    """A quote document reached from its request: only the author and Comercial."""
    user, rid = session(db, req), uid(req.route_params["rid"])
    request = request_access(db, user, rid)
    if not client_request(user, request) and "QUOTER" not in user["roles"]:
        raise AppError(404, "Cotización no encontrada.")
    return user, request, service.request_document(db, rid, uid(req.route_params["did"]))


@bp.route(route="requests/{rid}/quotes/{did}/download", methods=["GET"])
@endpoint
def download_request_quote(db, req):
    user, _, document = client_quote(db, req)
    rate_limit(f"pdf-read:{user['id']}", maximum=30, minutes=1)
    content = stored_file(document["storage_key"], document["sha256"])
    return pdf_response(
        content, f"{document['code']}-R{document['revision']}.pdf", req.params.get("inline") == "true"
    )


@bp.route(route="requests/{rid}/quotes/{did}/evidence", methods=["GET"])
@endpoint
def download_quote_evidence(db, req):
    user, _, document = client_quote(db, req)
    if not document["clave_evidencia"]:
        raise AppError(404, "Esta cotización no tiene evidencia adjunta.")
    rate_limit(f"pdf-read:{user['id']}", maximum=30, minutes=1)
    mime = document["formato_evidencia"]
    name = f"aprobacion-{document['code']}-R{document['revision']}.{mime.split('/')[1]}"
    return func.HttpResponse(
        stored_file(document["clave_evidencia"], document["sha256_evidencia"]),
        mimetype=mime,
        headers={
            "Content-Disposition": f'attachment; filename="{name}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


@bp.route(route="requests/{rid}/quotes/{did}/decision", methods=["POST"])
@endpoint
def decide_quote(db, req):
    user, request, document = client_quote(db, req)
    if not client_request(user, request):
        raise AppError(403, "Solo el autor de la solicitud puede aprobar o rechazar su cotización aquí.")
    data = body(req, QuoteDecision)
    service.record_decision(db, user, request["id"], document["id"], data.sha256, data.decision, data.reason)
    return workflow.detail(db, user, request["id"])
