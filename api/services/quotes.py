import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal
from uuid import uuid4

from pydantic import TypeAdapter, ValidationError

from database import execute, one, rows
from errors import AppError
from quote_validation import QuoteBank, QuoteInput, QuoteRules
from services import projects, storage
from services.common import audit
from services.post_commit import after_commit
from services.quote_pdf import render

ELIGIBLE = """r.estado_general='CREATED' AND r.estado_solicitud<>'DRAFT'
AND EXISTS(SELECT 1 FROM muestras s JOIN ensayos_muestra a ON a.muestra_id=s.id
 WHERE s.solicitud_id=r.id AND a.estado_revision='APPROVED' AND a.estado_ensayo<>'CANCELLED')"""
TASKS = """SELECT a.id,s.id sample_id,s.codigo_cliente sample_code,s.calicata_sondaje sample_borehole,c.id catalog_id,c.codigo,c.nombre,
 c.metodo,c.precio,c.precio_piso,c.dias_maximos,c.masa_referencia_kg,c.codigo_servicio
 FROM muestras s JOIN ensayos_muestra a ON a.muestra_id=s.id
 JOIN catalogo_ensayos c ON c.id=a.ensayo_id
 WHERE s.solicitud_id=:rid AND a.estado_revision='APPROVED' AND a.estado_ensayo<>'CANCELLED'
 ORDER BY c.codigo,s.codigo_cliente,a.id"""
RULE_FIELDS = tuple(k for k in QuoteRules.model_fields if k != "version")
COMMERCIAL_RULES = tuple(k for k in RULE_FIELDS if k != "ultimo_correlativo")
BANKS = TypeAdapter(list[QuoteBank])
LIMA = timezone(timedelta(hours=-5), "America/Lima")


def money(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def ceil_decimal(value):
    return int(Decimal(value).to_integral_value(rounding=ROUND_CEILING))


def hash_json(data):
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":")).encode()
    ).hexdigest()


def banks(required=False):
    raw = os.getenv("QUOTE_BANK_ACCOUNTS_JSON", "")
    try:
        entries = BANKS.validate_json(raw) if len(raw) <= 10000 else []
    except ValidationError:
        entries = []
    if not 1 <= len(entries) <= 6:
        if required:
            raise AppError(503, "Falta configurar las cuentas bancarias de cotizaciones en el servidor.")
        return []
    return [b.model_dump() for b in entries]


def get_rules(db, lock=False):
    return one(db, "SELECT * FROM reglas_cotizacion WHERE id" + (" FOR UPDATE" if lock else ""))


def save_rules(db, user, data):
    previous = get_rules(db, lock=True)
    if previous["version"] != data.version:
        raise AppError(409, "Las reglas cambiaron. Recarga antes de guardar.")
    historical = one(
        db, "SELECT max(correlativo) highest FROM cotizaciones WHERE prefijo=:prefix", prefix=data.prefijo
    )
    # Only numbers already issued with the prefix block a lower value; the next code must stay unused.
    minimum = historical["highest"] or 0
    if data.ultimo_correlativo < minimum:
        raise AppError(
            409, f"Con ese prefijo ya se emitió el correlativo {minimum}; indica ese número o uno mayor."
        )
    values = data.model_dump(exclude={"version"})
    result = one(
        db,
        "UPDATE reglas_cotizacion SET "
        + ",".join(f"{key}=:{key}" for key in RULE_FIELDS)
        + ",version=version+1,actualizado_por=:actor,actualizado_en=now() WHERE id RETURNING *",
        actor=user["id"],
        **values,
    )
    audit(
        db,
        user,
        "QUOTE_RULES_UPDATED",
        detail={
            "version": result["version"],
            "changed": [key for key in RULE_FIELDS if result[key] != previous[key]],
        },
    )
    return result


def request_source(db, rid, lock=False):
    if lock:
        # Laboratory operations also lock the request before altering tasks.
        one(db, "SELECT id FROM solicitudes WHERE id=:rid FOR SHARE", rid=rid)
    request = one(
        db,
        """SELECT r.id,r.codigo,r.proyecto_id,o.nombre customer,
        o.identificacion_tributaria ruc,o.es_interna,u.nombre contact,u.cargo,u.correo
        FROM solicitudes r JOIN empresas o ON o.id=r.empresa_id
        JOIN usuarios u ON u.id=r.creado_por WHERE r.id=:rid AND """
        + ELIGIBLE,
        rid=rid,
    )
    if not request:
        raise AppError(404, "Solicitud abierta con ensayos aprobados no encontrada.")
    return request, rows(db, TASKS + (" FOR SHARE OF c" if lock else ""), rid=rid)


def initial(db, user, rid=None):
    header = {
        "customer": "",
        "tax_id": "",
        "contact": "",
        "job_title": "",
        "email": "",
        "reference": "",
        "customer_request": "Directo",
        "prepared_by": user["name"],
        "approved_by": "Michel BARBE / Gerente del Laboratorio",
        "issue_date": datetime.now(LIMA).date().isoformat(),
        "sample_count": None,
        "mass_per_sample": None,
        "declared_days": None,
    }
    result = {
        "request_id": rid,
        "quote_id": None,
        "previous_revision": 0,
        "validity_days": get_rules(db)["vigencia_dias"],
        "header": header,
        "lines": [],
        "approved_groups": [],
    }
    if rid is None:
        return result
    request, choices = request_source(db, rid)
    groups = {}
    for task in choices:
        cid = task["catalog_id"]
        group = groups.setdefault(
            cid,
            {
                "catalog_id": cid,
                "name": task["name"],
                "code": task["service_code"] or task["code"],
                "tasks": [],
            },
        )
        group["tasks"].append({k: task[k] for k in ("id", "sample_id", "sample_code", "sample_borehole")})
    header.update(
        customer=request["customer"],
        tax_id=request["ruc"] or "",
        contact=request["contact"],
        job_title=request["job_title"] or "",
        email=request["email"],
    )
    if request["is_internal"] and request["project_id"] not in (None, "EXTERNO"):
        code = request["project_id"]
        header["reference"] = code
        try:
            items = projects.catalog(code=code)["items"]
            if items and items[0]["name"] != code:
                header["reference"] = f"{code} · {items[0]['name']}"[:250]
        except AppError:
            pass
    result["approved_groups"] = list(groups.values())
    result["request_code"] = request["code"]
    result["lines"] = [
        {
            "source": "APPROVED",
            "catalog_id": cid,
            "task_ids": [t["id"] for t in group["tasks"]],
            "discount": "0",
        }
        for cid, group in groups.items()
    ]
    existing = quote_series(db, rid=rid)
    if existing:
        result.update(
            quote_id=existing["id"],
            previous_revision=existing["latest_revision"],
            quote_code=existing["code"],
        )
    return result


def quote_series(db, qid=None, rid=None):
    if qid is None and rid is None:
        return None
    return one(
        db,
        """SELECT q.*,(SELECT coalesce(max(v.revision),0) FROM revisiones_cotizacion v
        WHERE v.cotizacion_id=q.id) latest_revision FROM cotizaciones q
        WHERE """
        + ("q.id=:qid" if qid is not None else "q.solicitud_id=:rid"),
        qid=qid,
        rid=rid,
    )


def catalog_data(db, ids, lock=False):
    return (
        {
            item["id"]: item
            for item in rows(
                db,
                """SELECT id,codigo,nombre,metodo,categoria,precio,activo,
        dias_maximos,masa_referencia_kg,precio_piso,codigo_servicio
        FROM catalogo_ensayos WHERE id=ANY(:ids)"""
                + (" FOR SHARE" if lock else ""),
                ids=list(ids),
            )
        }
        if ids
        else {}
    )


def calculate(db, data, rules=None, locking=False):
    rules = rules if rules is not None else get_rules(db)
    request, approved = request_source(db, data.request_id, lock=locking) if data.request_id else (None, [])
    series = quote_series(db, data.quote_id, data.request_id)
    if data.quote_id and (not series or series["request_id"] != data.request_id):
        raise AppError(404, "Cotización no encontrada.")
    if (series["latest_revision"] if series else 0) != data.previous_revision:
        raise AppError(
            409, "Ya existe una revisión más reciente. Vuelve al historial y recarga la cotización."
        )
    by_id = {t["id"]: t for t in approved}
    catalog = catalog_data(db, {p.catalog_id for p in data.lines if p.source == "CATALOG"}, locking)
    lines, used_tasks, selected_samples, approved_catalog_ids, extra_catalog_ids = (
        [],
        set(),
        set(),
        set(),
        set(),
    )
    for line in data.lines:
        if line.source == "APPROVED":
            if not request or line.catalog_id in approved_catalog_ids:
                raise AppError(400, "Usa una sola partida por tipo de ensayo aprobado.")
            selected = [by_id.get(tid) for tid in line.task_ids]
            if any(t is None or t["catalog_id"] != line.catalog_id for t in selected):
                raise AppError(409, "La selección cambió. Recarga los ensayos aprobados de la solicitud.")
            if used_tasks.intersection(line.task_ids):
                raise AppError(400, "Hay ensayos repetidos en las partidas.")
            used_tasks.update(line.task_ids)
            selected_samples.update(t["sample_id"] for t in selected)
            approved_catalog_ids.add(line.catalog_id)
            entry, qty = selected[0], len(selected)
        elif line.source == "CATALOG":
            entry, qty = catalog.get(line.catalog_id), line.quantity
            if not entry or not entry["active"] or (request and not entry["service_code"]):
                raise AppError(
                    400, "Selecciona una partida habilitada. En solicitudes solo puedes añadir servicios."
                )
            if line.catalog_id in extra_catalog_ids:
                raise AppError(400, "No repitas una partida del tarifario. Ajusta su cantidad.")
            extra_catalog_ids.add(line.catalog_id)
        else:
            if request:
                raise AppError(400, "Las partidas EXT manuales están disponibles para cotizaciones directas.")
            entry, qty = None, line.quantity or 0
        if entry:
            price = entry["price"]
            code, description, method = entry["service_code"] or entry["code"], entry["name"], entry["method"]
            is_service = bool(entry["service_code"])
            duration, mass, floor = entry["max_days"], entry["reference_mass_kg"], entry["floor_price"]
        else:
            cost = line.supplier_cost if line.supplier_cost is not None else Decimal(0)
            price = money(cost * (1 + rules["margen_externo"]))
            code, description, method = "EXT", line.description, line.method
            is_service, duration, mass, floor = False, line.max_days, None, None
        unit_price = money(price * (1 - line.discount))
        warnings = []
        if floor is not None and unit_price < floor:
            warnings.append("BAJO PISO")
        if line.discount > rules["descuento_maximo"]:
            warnings.append("APROBACIÓN")
        lines.append(
            {
                "code": code,
                "description": description,
                "method": method,
                "kind": "SERVICE" if is_service else "ASSAY",
                "unit": "servicio" if is_service else "ensayo",
                "quantity": line.quantity if line.source == "EXT" else qty,
                "list_price": price,
                "discount": line.discount,
                "unit_price": unit_price,
                "amount": money(unit_price * qty),
                "warnings": warnings,
                "max_days": duration,
                "reference_mass_kg": mass,
                "floor_price": floor,
            }
        )

    assays = sum((x["amount"] for x in lines if x["kind"] == "ASSAY"), Decimal(0))
    services = sum((x["amount"] for x in lines if x["kind"] == "SERVICE"), Decimal(0))
    subtotal = money(assays + services)
    tax = money(subtotal * rules["igv"])
    header = data.header.model_dump()
    sample_count = header["sample_count"] or len(selected_samples) or None
    longest = max((x["max_days"] or Decimal(0) for x in lines), default=Decimal(0))
    estimated = (
        ceil_decimal(longest + max(0, (sample_count or 1) - 1) * rules["dias_muestra_adicional"])
        if longest
        else None
    )
    header["sample_count"] = sample_count
    header["declared_days"] = header["declared_days"] or estimated
    mass_per_sample = header["mass_per_sample"]
    masses = [x["reference_mass_kg"] for x in lines if x["kind"] == "ASSAY" and x["reference_mass_kg"]]
    essentials = []
    for key, label in (
        ("customer", "Cliente"),
        ("sample_count", "N° de muestras"),
        ("declared_days", "Plazo declarado"),
        ("mass_per_sample", "Masa mínima seca por muestra"),
    ):
        if not header[key]:
            essentials.append(label)
    if not lines:
        essentials.append("Al menos una partida")
    if request and not used_tasks:
        essentials.append("Al menos un ensayo aprobado de la solicitud")
    view = {
        "header": header,
        "lines": lines,
        "subtotal_assays": money(assays),
        "subtotal_services": money(services),
        "subtotal": subtotal,
        "tax": tax,
        "total": subtotal + tax,
        "valid_until": header.get("valid_until")
        or header["issue_date"] + timedelta(days=rules["vigencia_dias"]),
        "estimated_days": estimated,
        "selected_samples": len(selected_samples),
        "reference_mass_sum": sum(masses) if masses else None,
        "reference_mass_max": max(masses, default=None),
        "total_mass": (sample_count * mass_per_sample).quantize(Decimal("0.1"))
        if sample_count and mass_per_sample
        else None,
        "service_suggestions": {
            "SER-002": ceil_decimal(Decimal(sample_count) / rules["muestras_preparacion"])
            if sample_count
            else None,
            "SER-004": ceil_decimal(Decimal(sample_count) / rules["muestras_eliminacion"])
            if sample_count
            else None,
        },
        "needs_exception": any(x["warnings"] for x in lines),
        "missing": essentials,
        "quote_code": series["code"] if series else None,
        # Editing the latest revision keeps its number; otherwise this is the next one.
        "revision": data.previous_revision + (0 if data.replace_sha256 else 1),
    }
    view["calculation_token"] = hash_json(
        {
            "input": data.model_dump(mode="json"),
            "view": view,
            "version": rules["version"],
            "rules": {key: rules[key] for key in COMMERCIAL_RULES},
            "banks": banks(),
        }
    )
    return view, series


def prepare_emission(db, data, rules):
    """Recalculate under lock and confirm the form still matches before generating a PDF."""
    inp = QuoteInput.model_validate(data.model_dump(include=set(QuoteInput.model_fields)))
    view, series = calculate(db, inp, rules, locking=True)
    if data.calculation_token != view["calculation_token"]:
        raise AppError(
            409, "Cambió el cálculo o los datos del formulario. Vuelve a calcular antes de emitir."
        )
    if view["missing"]:
        raise AppError(400, "Completa: " + ", ".join(view["missing"]) + ".")
    if view["needs_exception"] and (not data.exception_confirmed or not data.exception_reason):
        raise AppError(400, "Confirma la excepción de precio indicando el motivo.")
    return inp, view, series, banks(required=True)


def render_pdf(view, rules, payment_accounts):
    applied_rules = {key: rules[key] for key in COMMERCIAL_RULES}
    applied_rules["version"] = rules["version"]
    pdf = render(view, applied_rules, payment_accounts)
    if not 1 <= len(pdf) <= 5 * 1024 * 1024:
        raise AppError(413, "La cotización generada supera 5 MB.")
    return pdf, applied_rules


def snapshot_json(inp, view, applied_rules, data, **names):
    return json.dumps(
        {
            "input": inp.model_dump(mode="json"),
            "calculation": view,
            "rules": applied_rules,
            "exception_reason": data.exception_reason if view["needs_exception"] else "",
            **names,
        },
        default=str,
        ensure_ascii=False,
    )


def issue(db, user, data):
    if data.replace_sha256:
        raise AppError(400, "Para modificar una revisión emitida usa la edición desde el historial.")
    rules = get_rules(db, lock=True)
    if not rules:
        raise AppError(503, "Configura las reglas de cotización.")
    fingerprint = hash_json(data.model_dump(mode="json", exclude={"idempotency_key"}))
    existing = one(
        db,
        """SELECT v.id,v.revision,v.huella_peticion,q.id quote_id,q.codigo FROM revisiones_cotizacion v
        JOIN cotizaciones q ON v.cotizacion_id=q.id WHERE v.clave_idempotencia=:key""",
        key=data.idempotency_key,
    )
    if existing:
        if existing.pop("huella_peticion") != fingerprint:
            raise AppError(409, "La clave de emisión ya se usó con otros datos.")
        return existing
    inp, view, series, payment_accounts = prepare_emission(db, data, rules)
    if series is None:
        seq = rules["ultimo_correlativo"] + 1
        if seq > 999999999:
            raise AppError(409, "El correlativo se agotó. Configura otro prefijo.")
        code = f"{rules['prefijo']}{seq:03d}"
        if one(db, "SELECT 1 FROM cotizaciones WHERE codigo=:code", code=code):
            raise AppError(409, "El código ya existe. Revisa el prefijo y el último correlativo.")
        series = one(
            db,
            """INSERT INTO cotizaciones(solicitud_id,codigo,prefijo,correlativo,creado_por)
            VALUES(:rid,:code,:prefix,:seq,:actor) RETURNING *""",
            rid=data.request_id,
            code=code,
            prefix=rules["prefijo"],
            seq=seq,
            actor=user["id"],
        )
        execute(db, "UPDATE reglas_cotizacion SET ultimo_correlativo=:seq WHERE id", seq=seq)
    view["quote_code"] = series["code"]
    revision = view["revision"]
    pdf, applied_rules = render_pdf(view, rules, payment_accounts)
    doc_id = uuid4()
    storage_key = f"cotizaciones/{series['id']}/{doc_id}.pdf"
    # Use a new, private key on retries after a rolled-back transaction.
    # Insert metadata and audit first; a failed upload rolls those writes back.
    execute(
        db,
        """INSERT INTO revisiones_cotizacion
        (id,cotizacion_id,revision,clave_idempotencia,huella_peticion,datos,clave_archivo,sha256,tamano_bytes,emitido_por)
        VALUES(:id,:qid,:rev,:key,:fingerprint,CAST(:data AS jsonb),:storage,:sha,:size,:actor)""",
        id=doc_id,
        qid=series["id"],
        rev=revision,
        key=data.idempotency_key,
        fingerprint=fingerprint,
        data=snapshot_json(inp, view, applied_rules, data, issuer_name=user["name"]),
        storage=storage_key,
        sha=hashlib.sha256(pdf).hexdigest(),
        size=len(pdf),
        actor=user["id"],
    )
    audit(db, user, "QUOTE_ISSUED", detail={"quote_id": series["id"], "revision": revision})
    storage.put(storage_key, pdf)
    return {"id": doc_id, "quote_id": series["id"], "code": series["code"], "revision": revision}


def replace(db, user, qid, did, data):
    """Edit the latest revision in place: same number, new data and a PDF that replaces the old one."""
    if data.quote_id != qid or not data.replace_sha256:
        raise AppError(400, "Los datos no corresponden a la revisión que se edita.")
    rules = get_rules(db, lock=True)
    if not rules:
        raise AppError(503, "Configura las reglas de cotización.")
    fingerprint = hash_json(data.model_dump(mode="json", exclude={"idempotency_key"}))
    existing = one(
        db,
        """SELECT v.id,v.revision,v.huella_peticion,q.id quote_id,q.codigo FROM revisiones_cotizacion v
        JOIN cotizaciones q ON v.cotizacion_id=q.id WHERE v.clave_idempotencia=:key""",
        key=data.idempotency_key,
    )
    if existing:
        if existing.pop("huella_peticion") != fingerprint or existing["id"] != did:
            raise AppError(409, "La clave de emisión ya se usó con otros datos.")
        return existing
    current = one(
        db,
        """SELECT id,revision,sha256,clave_archivo,datos->>'issuer_name' issuer_name
        FROM revisiones_cotizacion WHERE id=:did AND cotizacion_id=:qid FOR UPDATE""",
        did=did,
        qid=qid,
    )
    if not current:
        raise AppError(404, "Revisión no encontrada.")
    latest = one(
        db, "SELECT max(revision) revision FROM revisiones_cotizacion WHERE cotizacion_id=:qid", qid=qid
    )["revision"]
    if current["revision"] != latest or data.previous_revision != current["revision"]:
        raise AppError(
            409, "Solo se puede editar la última revisión. Vuelve al historial y recarga la cotización."
        )
    if current["sha256"] != data.replace_sha256:
        raise AppError(409, "La revisión cambió mientras la editabas. Vuelve a cargarla desde el historial.")
    inp, view, series, payment_accounts = prepare_emission(db, data, rules)
    view["quote_code"] = series["code"]
    pdf, applied_rules = render_pdf(view, rules, payment_accounts)
    storage_key = f"cotizaciones/{qid}/{uuid4()}.pdf"
    execute(
        db,
        """UPDATE revisiones_cotizacion SET datos=CAST(:data AS jsonb),clave_idempotencia=:key,
        huella_peticion=:fingerprint,clave_archivo=:storage,sha256=:sha,tamano_bytes=:size WHERE id=:id""",
        id=did,
        key=data.idempotency_key,
        fingerprint=fingerprint,
        data=snapshot_json(
            inp,
            view,
            applied_rules,
            data,
            issuer_name=current["issuer_name"],
            edited_by_name=user["name"],
            edited_at=datetime.now(timezone.utc).isoformat(),
        ),
        storage=storage_key,
        sha=hashlib.sha256(pdf).hexdigest(),
        size=len(pdf),
    )
    audit(db, user, "QUOTE_REVISION_REPLACED", detail={"quote_id": qid, "revision": current["revision"]})
    storage.put(storage_key, pdf)
    previous_key = current["storage_key"]
    # The old PDF is removed only once the new revision data is committed.
    after_commit(lambda: storage.delete(previous_key))
    return {"id": did, "quote_id": qid, "code": series["code"], "revision": current["revision"]}


def detail(db, qid):
    series = quote_series(db, qid=qid)
    if not series:
        raise AppError(404, "Cotización no encontrada.")
    versions = rows(
        db,
        """SELECT v.id,v.revision,v.creado_en,v.datos->'calculation'->>'total' total,
        v.datos->>'issuer_name' issuer_name,v.sha256,
        v.datos->>'edited_by_name' edited_by_name,v.datos->>'edited_at' edited_at,
        v.datos->'calculation'->'header'->>'customer' customer,
        v.datos->'calculation'->'header'->>'issue_date' issue_date
        FROM revisiones_cotizacion v WHERE v.cotizacion_id=:id ORDER BY v.revision DESC""",
        id=qid,
    )
    latest = one(
        db,
        """SELECT datos FROM revisiones_cotizacion WHERE cotizacion_id=:id
        ORDER BY revision DESC LIMIT 1""",
        id=qid,
    )
    can_revise = (
        series["request_id"] is None
        or one(
            db,
            "SELECT 1 FROM solicitudes r WHERE r.id=:id AND " + ELIGIBLE,
            id=series["request_id"],
        )
        is not None
    )
    return {
        **series,
        "revisions": versions,
        "latest": latest["datos"] if latest else None,
        "can_revise": can_revise,
    }
