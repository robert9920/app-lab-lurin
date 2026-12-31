import json
from io import BytesIO
from uuid import uuid4

import pytest
from pypdf import PdfReader
from sqlalchemy.exc import DBAPIError

from database import execute, one
from quote_validation import QuoteRules
from services import storage
from test_workflow import RID, identity, invoke

BANK_FIXTURE = [
    {"bank": "BANCO FICTICIO", "account_type": "Dólares", "account": "111-222", "cci": "11122233344455566677"}
]


@pytest.fixture
def quoter(db, monkeypatch):
    monkeypatch.setenv("QUOTE_BANK_ACCOUNTS_JSON", json.dumps(BANK_FIXTURE))
    user = one(
        db,
        "INSERT INTO usuarios(nombre,correo,roles,hash_contrasena) VALUES"
        "('Cotizador de prueba',:email,ARRAY['QUOTER'],'!NOT_INITIALIZED') RETURNING *",
        email=f"{uuid4()}@example.com",
    )
    return identity(db, user)


def get_json(response, expected=200):
    assert response.status_code == expected, response.get_body().decode()
    return json.loads(response.get_body())


def prepared(quoter, rid=None):
    return get_json(invoke("prepare_quote", headers=quoter, params={"request_id": rid} if rid else {}))


def payload(initial):
    return {k: initial[k] for k in ("request_id", "quote_id", "previous_revision", "header", "lines")}


def post(quoter, name, data):
    return invoke(name, "POST", data, headers=quoter)


def issue_payload(data, view):
    return {**data, "calculation_token": view["calculation_token"], "idempotency_key": str(uuid4())}


def test_direct_calculation_and_issue(db, quoter):
    base = prepared(quoter)
    assert base["header"]["customer"] == base["header"]["reference"] == ""
    data = payload(base)
    data["header"].update(
        customer="Cliente <Ficticio>", issue_date="2026-12-02", sample_count=8, mass_per_sample="20"
    )
    assay = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-002'")["id"]
    service = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo_servicio='SER-002'")["id"]
    data["lines"] = [
        {"source": "CATALOG", "catalog_id": str(assay), "quantity": 8},
        {"source": "CATALOG", "catalog_id": str(service), "quantity": 4},
        {
            "source": "EXT",
            "description": "Nombre técnico",
            "method": "Método externo",
            "quantity": 3,
            "supplier_cost": "13.47",
            "discount": ".11",
            "max_days": "5",
        },
    ]
    view = get_json(post(quoter, "calculate_quote", data))
    assert [line["unit_price"] for line in view["lines"]] == ["27.00", "30.00", "14.99"]
    assert view["estimated_days"] == 9
    assert view["valid_until"] == "2026-12-17"
    assert view["total_mass"] == "160.0" and view["service_suggestions"]["SER-002"] == 4
    assert (view["subtotal"], view["tax"], view["total"]) == ("380.97", "68.57", "449.54")
    issue_input = issue_payload(data, view)
    assert post(quoter, "issue_quote", issue_input).status_code == 400
    issue_input.update(exception_confirmed=True, exception_reason="Autorización documentada")
    issued = get_json(post(quoter, "issue_quote", issue_input))
    assert issued["code"] == "COT-26-105" and issued["revision"] == 1
    assert get_json(post(quoter, "issue_quote", issue_input)) == issued
    assert post(quoter, "issue_quote", {**issue_input, "exception_reason": "Otro"}).status_code == 409
    result = invoke("download_quote", route={"qid": issued["quote_id"], "did": issued["id"]}, headers=quoter)
    assert result.status_code == 200 and result.headers["Cache-Control"] == "no-store"
    content = result.get_body()
    pages = PdfReader(BytesIO(content)).pages
    assert len(pages) == 3
    for index, page in enumerate(pages, 1):
        assert float(page.mediabox.width) == pytest.approx(595.32, abs=0.1)
        assert float(page.mediabox.height) == pytest.approx(841.92, abs=0.1)
        assert f"Página {index} de 3" in page.extract_text()
    text = "\n".join(page.extract_text() for page in pages)
    for phrase in ("Cliente <Ficticio>", "BANCO FICTICIO", "449.54", "Servicio tercerizado"):
        assert phrase in text
    for private in ("{{", "13.47", "Autorización documentada"):
        assert private not in text
    detail = get_json(invoke("quote_detail", route={"qid": issued["quote_id"]}, headers=quoter))
    assert detail["latest"]["issuer_name"] == "Cotizador de prueba"
    assert detail["latest"]["exception_reason"] == "Autorización documentada"
    data.update(quote_id=issued["quote_id"], previous_revision=1)
    data["header"]["valid_until"] = "2026-12-22"
    changed = get_json(post(quoter, "calculate_quote", data))
    assert changed["valid_until"] == "2026-12-22"
    next_issue = issue_payload(data, changed)
    next_issue.update(exception_confirmed=True, exception_reason="Segunda revisión")
    second = get_json(post(quoter, "issue_quote", next_issue))
    assert second["code"] == issued["code"] and second["revision"] == 2
    second_pdf = invoke(
        "download_quote", route={"qid": issued["quote_id"], "did": second["id"]}, headers=quoter
    )
    assert "20 días calendario" in PdfReader(BytesIO(second_pdf.get_body())).pages[0].extract_text()
    assert (
        invoke(
            "download_quote", route={"qid": issued["quote_id"], "did": issued["id"]}, headers=quoter
        ).get_body()
        == content
    )
    assert (
        invoke("download_quote", route={"qid": str(uuid4()), "did": issued["id"]}, headers=quoter).status_code
        == 404
    )


def test_preload_and_revalidate_linked_assays(db, quoter):
    execute(db, "UPDATE usuarios SET cargo='Geotecnia' WHERE correo='cliente@example.com'")
    available = get_json(invoke("quote_requests", headers=quoter))
    assert [row["id"] for row in available["items"]] == [RID]
    base = prepared(quoter, RID)
    assert base["header"]["tax_id"] == "DEMO-LARA"
    assert base["header"]["job_title"] == "Geotecnia"
    assert base["header"]["reference"] == "DEMO-001 · Recrecimiento demo"
    first = base["lines"][0]
    first["task_ids"] = first["task_ids"][:1]
    data = payload(base)
    data["lines"] = [first]
    data["header"]["mass_per_sample"] = "5"
    view = get_json(post(quoter, "calculate_quote", data))
    assert view["lines"][0]["quantity"] == view["selected_samples"] == view["header"]["sample_count"] == 1
    foreign = one(
        db,
        """SELECT a.id FROM ensayos_muestra a JOIN muestras m ON a.muestra_id=m.id
        WHERE m.solicitud_id<>:rid LIMIT 1""",
        rid=RID,
    )
    mixed = {**data, "lines": [{**first, "task_ids": [str(foreign["id"])]}]}
    assert post(quoter, "calculate_quote", mixed).status_code == 409
    execute(db, "UPDATE ensayos_muestra SET estado_ensayo='CANCELLED' WHERE id=:id", id=first["task_ids"][0])
    assert post(quoter, "issue_quote", issue_payload(data, view)).status_code == 409
    assert one(db, "SELECT count(*) n FROM cotizaciones")["n"] == 0
    assert (
        invoke(
            "prepare_quote",
            headers=quoter,
            params={
                "request_id": "40000000-0000-0000-0000-000000000003",
            },
        ).status_code
        == 404
    )
    execute(db, "UPDATE ensayos_muestra SET estado_ensayo='PENDING' WHERE id=:id", id=first["task_ids"][0])
    view = get_json(post(quoter, "calculate_quote", data))
    issued = get_json(post(quoter, "issue_quote", issue_payload(data, view)))
    contact = get_json(invoke("quote_filter_options", headers=quoter, params={"kind": "contact"}))["items"][0]
    listed = get_json(invoke("quote_history", headers=quoter, params={"contact": contact["id"]}))["items"]
    assert listed[0]["request_id"] == RID and listed[0]["document_id"] == issued["id"]


def test_permissions_rules_changes_and_storage_retry(db, quoter, users, monkeypatch):
    assert invoke("quote_history").status_code == 401
    for account in ("admin", "jefe", "tecnico", "cliente"):
        headers = identity(db, users[account])
        assert invoke("quote_history", headers=headers).status_code == 403
        assert (
            invoke(
                "download_quote", headers=headers, route={"qid": str(uuid4()), "did": str(uuid4())}
            ).status_code
            == 403
        )
    assert invoke("calculate_quote", "POST", {}, headers={"cookie": quoter["cookie"]}).status_code == 403
    data = payload(prepared(quoter))
    row = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-001'")
    data["lines"] = [{"source": "CATALOG", "catalog_id": str(row["id"]), "quantity": 1}]
    data["header"].update(customer="Cliente ficticio", sample_count=1, mass_per_sample="1.2")
    view = get_json(post(quoter, "calculate_quote", data))
    execute(db, "UPDATE catalogo_ensayos SET precio=15 WHERE id=:id", id=row["id"])
    assert post(quoter, "issue_quote", issue_payload(data, view)).status_code == 409
    view = get_json(post(quoter, "calculate_quote", data))
    req = issue_payload(data, view)
    with monkeypatch.context() as patch:

        def fail(_key, _data):
            raise OSError("Simulated private storage failure")

        patch.setattr(storage, "put", fail)
        assert post(quoter, "issue_quote", req).status_code == 500
    assert one(db, "SELECT count(*) n FROM cotizaciones")["n"] == 0
    issued = get_json(post(quoter, "issue_quote", req))
    assert issued["code"] == "COT-26-105"


def test_external_line_fields_are_optional(db, quoter):
    data = payload(prepared(quoter))
    data["header"].update(customer="Cliente ficticio", sample_count=1, mass_per_sample="1.2", declared_days=5)
    data["lines"] = [{"source": "EXT"}, {"source": "EXT", "quantity": 0, "supplier_cost": "10"}]
    view = get_json(post(quoter, "calculate_quote", data))
    assert [line["quantity"] for line in view["lines"]] == [None, 0]
    assert all(float(line["amount"]) == 0 for line in view["lines"])
    issued = get_json(post(quoter, "issue_quote", issue_payload(data, view)))
    document = invoke(
        "download_quote", headers=quoter, route={"qid": issued["quote_id"], "did": issued["id"]}
    )
    assert document.status_code == 200
    assert "Servicio tercerizado" in "\n".join(
        page.extract_text() for page in PdfReader(BytesIO(document.get_body())).pages
    )
    row = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-001'")
    data["lines"] = [{"source": "CATALOG", "catalog_id": str(row["id"]), "quantity": 0}]
    assert post(quoter, "calculate_quote", data).status_code == 400


def pdf_text(content):
    return "\n".join(page.extract_text() for page in PdfReader(BytesIO(content)).pages)


def test_edit_latest_revision_replaces_pdf(db, quoter, users, monkeypatch):
    import blueprints.quotes as routes

    # This flow needs more than six emissions in a minute; the emission limit is covered elsewhere.
    limit = routes.rate_limit
    monkeypatch.setattr(
        routes,
        "rate_limit",
        lambda key, *a, **k: None if key.startswith("quote-issue:") else limit(key, *a, **k),
    )
    data = payload(prepared(quoter))
    data["header"].update(customer="Cliente original", sample_count=2, mass_per_sample="3", declared_days=5)
    data["lines"] = [{"source": "EXT", "description": "Servicio A", "quantity": 1, "supplier_cost": "10"}]
    issued = get_json(
        post(quoter, "issue_quote", issue_payload(data, get_json(post(quoter, "calculate_quote", data))))
    )
    qid, did = issued["quote_id"], issued["id"]
    route = {"qid": qid, "did": did}
    old = one(db, "SELECT sha256,clave_archivo,creado_en FROM revisiones_cotizacion WHERE id=:id", id=did)
    old_pdf = storage.get(old["storage_key"])

    def put(headers, body, path=route):
        return invoke("replace_quote_revision", "PUT", body, route=path, headers=headers)

    edit = {**data, "quote_id": qid, "previous_revision": 1, "replace_sha256": old["sha256"]}
    edit["header"] = {**data["header"], "customer": "Cliente corregido"}
    lc001 = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-001'")["id"]
    edit["lines"] = [*data["lines"], {"source": "CATALOG", "catalog_id": str(lc001), "quantity": 2}]
    view = get_json(post(quoter, "calculate_quote", edit))
    assert view["revision"] == 1 and view["quote_code"] == issued["code"]
    body = issue_payload(edit, view)
    # A failed upload rolls the edit back and keeps the previous PDF.
    real_put = storage.put

    def broken_put(*args, **kwargs):
        raise OSError("almacenamiento no disponible")

    monkeypatch.setattr(storage, "put", broken_put)
    assert put(quoter, issue_payload(edit, view)).status_code == 500
    monkeypatch.setattr(storage, "put", real_put)
    assert one(db, "SELECT sha256 FROM revisiones_cotizacion WHERE id=:id", id=did)["sha256"] == old["sha256"]
    assert storage.get(old["storage_key"]) == old_pdf
    # Emission refuses an edit; the dedicated route must be used.
    assert post(quoter, "issue_quote", body).status_code == 400
    assert put(identity(db, users["jefe"]), body).status_code == 403
    assert put(quoter, body, {"qid": str(uuid4()), "did": did}).status_code == 400
    replaced = get_json(put(quoter, body))
    assert replaced == {"id": did, "quote_id": qid, "code": issued["code"], "revision": 1}
    assert get_json(put(quoter, body)) == replaced
    new = one(
        db, "SELECT sha256,clave_archivo,creado_en,revision FROM revisiones_cotizacion WHERE id=:id", id=did
    )
    assert new["revision"] == 1 and new["created_at"] == old["created_at"]
    assert new["sha256"] != old["sha256"] and new["storage_key"] != old["storage_key"]
    assert not storage.local_path(old["storage_key"]).exists()
    document = invoke("download_quote", route=route, headers=quoter)
    assert document.status_code == 200 and document.get_body() != old_pdf
    text = pdf_text(document.get_body())
    assert "Cliente corregido" in text and "Cliente original" not in text
    assert one(db, "SELECT count(*) n FROM revisiones_cotizacion WHERE cotizacion_id=:id", id=qid)["n"] == 1
    detail = get_json(invoke("quote_detail", route={"qid": qid}, headers=quoter))
    (revision,) = detail["revisions"]
    assert revision["sha256"] == new["sha256"] and revision["customer"] == "Cliente corregido"
    assert revision["issuer_name"] == revision["edited_by_name"] == "Cotizador de prueba"
    assert revision["edited_at"]
    assert (
        one(
            db,
            "SELECT count(*) n FROM actividad WHERE mensaje='QUOTE_REVISION_REPLACED' AND detalle->>'quote_id'=:id",
            id=qid,
        )["n"]
        == 1
    )

    # A stale form (old sha) is rejected instead of overwriting the newer edit.
    stale = issue_payload(edit, get_json(post(quoter, "calculate_quote", edit)))
    assert put(quoter, stale).status_code == 409

    # Once R2 exists, R1 can no longer be edited, through the API or directly in SQL.
    data.update(quote_id=qid, previous_revision=1)
    second = get_json(
        post(quoter, "issue_quote", issue_payload(data, get_json(post(quoter, "calculate_quote", data))))
    )
    late = {**edit, "replace_sha256": new["sha256"]}
    late_view = post(quoter, "calculate_quote", late)
    assert late_view.status_code == 409
    assert (
        put(quoter, {**late, "calculation_token": "0" * 64, "idempotency_key": str(uuid4())}).status_code
        == 409
    )
    with pytest.raises(DBAPIError, match="Solo se puede editar la última revisión"), db.begin_nested():
        execute(db, "UPDATE revisiones_cotizacion SET tamano_bytes=tamano_bytes WHERE id=:id", id=did)
    with pytest.raises(DBAPIError, match="Solo se puede reemplazar el contenido"), db.begin_nested():
        execute(db, "UPDATE revisiones_cotizacion SET revision=9 WHERE id=:id", id=second["id"])
    with pytest.raises(DBAPIError, match="El historial es inmutable"), db.begin_nested():
        execute(db, "DELETE FROM revisiones_cotizacion WHERE id=:id", id=second["id"])

    listing = get_json(invoke("quote_history", headers=quoter, params={"q": issued["code"]}))
    assert listing["items"][0]["creator_name"] == "Cotizador de prueba"
    assert get_json(invoke("quote_history", headers=quoter, params={"sort": "creator", "dir": "asc"}))[
        "items"
    ]


def test_numbering_starts_from_one_without_confirmation(db, quoter):
    execute(db, "UPDATE reglas_cotizacion SET numeracion_confirmada=false WHERE id")
    rules = get_json(invoke("quote_rules", headers=quoter))
    data = {key: rules[key] for key in QuoteRules.model_fields} | {"ultimo_correlativo": 0}
    saved = get_json(invoke("quote_rules", "PUT", data, headers=quoter))
    assert saved["ultimo_correlativo"] == 0
    legacy = {**data, "version": saved["version"], "numeracion_confirmada": True}
    assert invoke("quote_rules", "PUT", legacy, headers=quoter).status_code == 400
    quote = payload(prepared(quoter))
    row = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-001'")
    quote["lines"] = [{"source": "CATALOG", "catalog_id": str(row["id"]), "quantity": 1}]
    quote["header"].update(customer="Cliente ficticio", sample_count=1, mass_per_sample="1.2")
    view = get_json(post(quoter, "calculate_quote", quote))
    assert "numeration_confirmed" not in view
    assert get_json(post(quoter, "issue_quote", issue_payload(quote, view)))["code"] == "COT-26-001"
    current = get_json(invoke("quote_rules", headers=quoter))
    assert current["ultimo_correlativo"] == 1
    reused = {**data, "version": current["version"], "ultimo_correlativo": 0}
    response = invoke("quote_rules", "PUT", reused, headers=quoter)
    assert response.status_code == 409
    assert "ya se emitió el correlativo 1" in response.get_body().decode()
    other_prefix = get_json(invoke("quote_rules", "PUT", {**reused, "prefijo": "COT-27-"}, headers=quoter))
    assert other_prefix["ultimo_correlativo"] == 0


def test_shared_api_quota_includes_existing_routes(db, quoter):
    from database import limiter_engine
    from security import digest

    user = get_json(invoke("current_session", headers=quoter))["user"]
    with limiter_engine().begin() as conn:
        execute(
            conn,
            "UPDATE limites_intentos SET numero_intentos=120 WHERE clave_limite=:key",
            key=digest("api:" + user["id"]),
        )
    for route in ("dashboard", "quote_history"):
        response = invoke(route, headers=quoter)
        assert response.status_code == 429
        assert 1 <= int(response.headers["Retry-After"]) <= 60


def test_quote_history_filters_latest_matching_in_lima(db, quoter, users):
    data = payload(prepared(quoter))
    data["header"].update(
        customer="Cliente, Ejemplo",
        contact="Ana Pérez",
        issue_date="2026-12-04",
        sample_count=1,
        mass_per_sample="20",
    )
    assay = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-002'")["id"]
    data["lines"] = [{"source": "CATALOG", "catalog_id": str(assay), "quantity": 1}]
    first = get_json(
        post(quoter, "issue_quote", issue_payload(data, get_json(post(quoter, "calculate_quote", data))))
    )
    data.update(quote_id=first["quote_id"], previous_revision=1)
    data["header"].update(contact="Luis Vera", valid_until="2027-01-10")
    second = get_json(
        post(quoter, "issue_quote", issue_payload(data, get_json(post(quoter, "calculate_quote", data))))
    )

    # Seed timestamps on the two sides of Lima midnight without changing production immutability.
    execute(db, "ALTER TABLE revisiones_cotizacion DISABLE TRIGGER revisiones_cotizacion_protegidas")
    for issued, instant in ((first, "2026-12-05 04:59:59+00"), (second, "2026-12-05 05:00:00+00")):
        execute(
            db,
            "UPDATE revisiones_cotizacion SET creado_en=CAST(:at AS timestamptz) WHERE id=:id",
            at=instant,
            id=issued["id"],
        )
    execute(db, "ALTER TABLE revisiones_cotizacion ENABLE TRIGGER revisiones_cotizacion_protegidas")

    def options(kind, q=""):
        return get_json(invoke("quote_filter_options", headers=quoter, params={"kind": kind, "q": q}))

    def listing(**params):
        return get_json(invoke("quote_history", headers=quoter, params=params))["items"]

    client = options("customer", "ejemplo")["items"][0]
    ana = options("contact", "Pérez")["items"][0]
    assert client["name"] == "Cliente, Ejemplo" and ana["name"] == "Ana Pérez"
    # The unquoted demo requests also contribute their company and author.
    assert options("customer")["total"] == 2
    latest = listing(customer=client["id"])[0]
    assert latest["document_id"] == second["id"] and latest["valid_until"] == "2027-01-10"
    earlier = listing(
        customer=client["id"], contact=ana["id"], created_from="2026-12-04", created_to="2026-12-04"
    )[0]
    assert earlier["document_id"] == first["id"] and earlier["valid_until"] == "2026-12-19"
    assert listing(contact=ana["id"], created_from="2026-12-05") == []
    assert listing(created_from="2026-12-05")[0]["document_id"] == second["id"]
    assert (
        invoke(
            "quote_history", headers=quoter, params={"created_from": "2026-12-05", "created_to": "2026-12-04"}
        ).status_code
        == 400
    )
    assert (
        invoke(
            "quote_filter_options", headers=identity(db, users["cliente"]), params={"kind": "contact"}
        ).status_code
        == 403
    )
    assert (
        invoke(
            "download_quote", headers=quoter, route={"qid": first["quote_id"], "did": first["id"]}
        ).status_code
        == 200
    )
