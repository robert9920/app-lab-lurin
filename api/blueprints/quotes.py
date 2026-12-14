import hashlib

import azure.functions as func

from blueprints.documents import pdf_response
from blueprints.laboratory import page_result
from database import one, rows
from errors import AppError
from http_helpers import body, endpoint, uid
from quote_validation import QuoteInput, QuoteIssue, QuoteRules
from security import rate_limit, require_role, session
from services import quotes as service
from services import storage
from services.filters import date_filters, sort_order

bp = func.Blueprint()


def quoter(db, req):
    user = session(db, req)
    require_role(user, "QUOTER")
    return user


QUOTE_NAMES = {key: f"btrim(v.datos->'calculation'->'header'->>'{key}')" for key in ("customer", "contact")}

QUOTE_SORTS = {
    "code": "q.codigo",
    "customer": "lower(" + QUOTE_NAMES["customer"] + ")",
    "creator": "lower(u.nombre)",
    "origin": "r.codigo",
    "issued": "v.datos->'calculation'->'header'->>'issue_date'",
    "valid_until": "v.datos->'calculation'->>'valid_until'",
    "total": "(v.datos->'calculation'->>'total')::numeric",
}


def quote_name_id(name):
    return f"md5(lower({name}))"


@bp.route(route="quotes", methods=["GET"])
@endpoint
def quote_history(db, req):
    quoter(db, req)
    filters = [
        "(q.codigo ILIKE :q OR r.codigo ILIKE :q OR "
        + QUOTE_NAMES["customer"]
        + " ILIKE :q OR "
        + QUOTE_NAMES["contact"]
        + " ILIKE :q)"
    ]
    params = {"q": "%" + req.params.get("q", "").strip()[:150] + "%"}
    for key, field in QUOTE_NAMES.items():
        if req.params.get(key):
            params[key] = req.params[key]
            filters.append(quote_name_id(field) + "=:" + key)
    date_filters(req, "v.creado_en", filters, params)
    return page_result(
        db,
        req,
        """SELECT q.id,q.codigo,q.solicitud_id,r.codigo request_code,v.id document_id,v.revision,
        v.creado_en,v.datos->'calculation'->'header'->>'customer' customer,
        v.datos->'calculation'->'header'->>'contact' contact,
        v.datos->'calculation'->'header'->>'issue_date' issue_date,
        v.datos->'calculation'->>'valid_until' valid_until,
        v.datos->'calculation'->>'total' total,v.datos->>'issuer_name' issuer_name,
        u.nombre creator_name""",
        """FROM cotizaciones q JOIN usuarios u ON u.id=q.creado_por
        LEFT JOIN solicitudes r ON r.id=q.solicitud_id
        JOIN LATERAL (SELECT v.* FROM revisiones_cotizacion v WHERE v.cotizacion_id=q.id AND """
        + " AND ".join(filters)
        + " ORDER BY v.revision DESC LIMIT 1) v ON true",
        "true",
        params,
        sort_order(req, QUOTE_SORTS, "v.creado_en DESC,q.id"),
    )


@bp.route(route="quotes/filter-options", methods=["GET"])
@endpoint
def quote_filter_options(db, req):
    quoter(db, req)
    field = QUOTE_NAMES.get(req.params.get("kind"))
    if field is None:
        raise AppError(400, "Selecciona Cliente o Persona de contacto.")
    key = quote_name_id(field)
    return page_result(
        db,
        req,
        "SELECT id,name",
        f"""FROM (
          SELECT {key} id,min({field}) name FROM revisiones_cotizacion v
          WHERE {field} <> '' AND {field} ILIKE :q
          GROUP BY {key}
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
    content = storage.get(document["storage_key"])
    if hashlib.sha256(content).hexdigest() != document["sha256"]:
        raise AppError(503, "El archivo no está disponible en este momento.")
    return pdf_response(content, f"{document['code']}-R{document['revision']}.pdf")
