"""Schema 16: commercial role, client approval of quotes, yearly codes and temporary passwords."""

import json
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

import azure.functions as func
import pytest
from sqlalchemy.exc import DBAPIError
from test_quotes import get_json, issue_payload, post, prepared, quoter  # noqa: F401 - shared fixture
from test_quotes import payload as quote_payload
from test_schema11 import picture
from test_schema15 import attach
from test_schema15 import payload as declaration

from database import execute, one, rows
from security import hasher
from services import workflow as w
from test_workflow import FUNCTIONS, ORIGIN, RID, identity, invoke, pdf
from validation import TaskUpdate


@pytest.fixture(autouse=True)
def unlimited_quota(monkeypatch):
    # Limits commit outside the test transaction and have their own tests.
    for module in ("security", *(f"blueprints.{n}" for n in ("quotes", "documents", "auth"))):
        monkeypatch.setattr(f"{module}.rate_limit", lambda *args, **kwargs: None)


def catalog_ids(db, count):
    query = "SELECT id FROM catalogo_ensayos WHERE activo ORDER BY codigo LIMIT :n"
    return [str(a["id"]) for a in rows(db, query, n=count)]


def sent_request(db, users, assays=2):
    owner = identity(db, users["cliente"])
    data = declaration()
    data["samples"][0]["assay_ids"] = catalog_ids(db, assays)
    draft = get_json(invoke("requests", "POST", data, headers=owner))
    return owner, get_json(
        invoke(
            "actions", "POST", {"version": 1, "action": "submit"}, route={"rid": draft["id"]}, headers=owner
        )
    )


def review(headers, request, *decisions):
    return invoke(
        "review_assays",
        "POST",
        {"version": request["version"], "decisions": list(decisions)},
        route={"rid": request["id"]},
        headers=headers,
    )


def approve_all(headers, request):
    pending = [{"task_id": t["id"], "decision": "APPROVED"} for t in request["tasks"] if t["can_review"]]
    return get_json(
        review(
            headers,
            request,
            *(
                pending
                or [
                    {"task_id": t["id"], "decision": "APPROVED"}
                    for t in request["tasks"]
                    if not t["approved"]
                ]
            ),
        )
    )


def emit(quoter, rid, keep=None):  # noqa: F811
    data = quote_payload(prepared(quoter, rid))
    data["header"].update(mass_per_sample="5")
    if keep is not None:
        data["lines"] = [line for line in data["lines"] if keep(line)]
    view = get_json(post(quoter, "calculate_quote", data))
    issued = post(quoter, "issue_quote", issue_payload(data, view))
    return get_json(issued)


def read(headers, rid):
    return get_json(invoke("request_detail", route={"rid": rid}, headers=headers))


def decide(headers, rid, item, decision="APPROVED", **extra):
    return invoke(
        "decide_quote",
        "POST",
        {"sha256": item["sha256"], "decision": decision, **extra},
        route={"rid": rid, "did": item["id"]},
        headers=headers,
    )


def record(headers, qid, item, content, mime="application/pdf"):
    return FUNCTIONS["record_quote_approval"](
        func.HttpRequest(
            method="PUT",
            url="http://localhost/api/test",
            headers={**headers, "origin": ORIGIN, "Content-Type": mime, "X-Quote-Sha256": item["sha256"]},
            route_params={"qid": qid, "did": item["id"]},
            params={},
            body=content,
        )
    )


def test_codes_are_consecutive_and_restart_each_lima_year(db):
    execute(db, "DELETE FROM numeracion_solicitudes")

    def code(moment):
        return one(db, "SELECT siguiente_codigo_solicitud(CAST(:m AS timestamptz)) codigo", m=moment)["code"]

    assert [code("2026-12-31 12:00-05"), code("2027-01-01 04:59:59+00")] == [
        "SOL-26-00000001",
        "SOL-26-00000002",
    ]
    assert code("2027-01-01 05:00:00+00") == "SOL-27-00000001"
    savepoint = db.begin_nested()
    assert code("2027-06-01 12:00-05") == "SOL-27-00000002"
    savepoint.rollback()
    assert code("2027-06-01 12:00-05") == "SOL-27-00000002"


def test_applicant_comes_from_the_account(db, users):
    execute(
        db,
        "UPDATE usuarios SET cargo='Geotecnia',num_telefono=NULL WHERE id=:id",
        id=users["cliente"]["id"],
    )
    owner = identity(db, users["cliente"])
    forged = {**declaration(), "applicant_company": "Otra", "applicant_email": "otra@example.com"}
    draft = get_json(invoke("requests", "POST", forged, headers=owner))
    assert draft["applicant_company"] == "Lara Consulting · demostración"
    assert draft["applicant_email"] == "cliente@example.com" and draft["applicant_phone"] is None
    execute(db, "UPDATE usuarios SET cargo='Jefatura' WHERE id=:id", id=users["cliente"]["id"])
    route = {"rid": draft["id"]}
    sent = get_json(invoke("actions", "POST", {"version": 1, "action": "submit"}, route=route, headers=owner))
    assert sent["applicant_position"] == "Jefatura"
    execute(db, "UPDATE usuarios SET cargo='Otro' WHERE id=:id", id=users["cliente"]["id"])
    data = {**forged, "version": sent["version"], "applicant_position": "Falso"}
    data["samples"] = [{**data["samples"][0], "id": sent["samples"][0]["id"]}]
    edited = get_json(invoke("request_detail", "PUT", data, route=route, headers=owner))
    assert edited["applicant_position"] == "Jefatura"


def test_author_edits_everything_but_approved_assays(db, users):
    owner, request = sent_request(db, users)
    commercial = identity(db, users["comercial"])
    first, second = request["tasks"]
    request = get_json(
        review(
            commercial,
            request,
            {"task_id": first["id"], "decision": "APPROVED"},
            {"task_id": second["id"], "decision": "REJECTED", "reason": "Método por confirmar"},
        )
    )
    rid, route = request["id"], {"rid": request["id"]}
    request = read(owner, rid)
    assert request["status"] == "APPROVED" and request["can_edit"]
    extra = catalog_ids(db, 3)[2]
    sample = {**declaration()["samples"][0], "id": request["samples"][0]["id"]}

    def edit(samples):
        data = {**declaration(), "version": read(owner, rid)["version"], "samples": samples}
        return invoke("request_detail", "PUT", data, route=route, headers=owner)

    assert edit([{**sample, "assay_ids": [second["assay_id"]]}]).status_code == 409
    assert edit([{**sample, "client_code": "M9", "borehole": "C9"}]).status_code == 409
    changed = {**sample, "depth_to": "3.25", "easting": "300000", "northing": "8650000"}
    added = {"client_code": "M2", "borehole": "C1", "material": "Suelo", "assay_ids": [extra]}
    result = get_json(edit([{**changed, "assay_ids": [first["assay_id"], extra]}, added]))
    assert float(result["samples"][0]["depth_to"]) == 3.25 and len(result["tasks"]) == 3
    # A sample with nothing approved can leave; the approved one cannot.
    kept = {**changed, "assay_ids": [first["assay_id"]]}
    other = {**added, "id": result["samples"][1]["id"]}
    assert edit([other]).status_code == 409
    result = get_json(edit([kept]))
    assert len(result["samples"]) == 1 and [t["id"] for t in result["tasks"]] == [first["id"]]
    assert get_json(attach(owner, rid, result["version"], pdf()))["custody_file"]
    execute(db, "UPDATE solicitudes SET estado_general='CLOSED' WHERE id=:rid", rid=rid)
    assert not read(owner, rid)["can_edit"] and edit([kept]).status_code == 409


def test_commercial_role_reads_reviews_and_cancels(db, users):
    owner, request = sent_request(db, users)
    commercial, head = identity(db, users["comercial"]), identity(db, users["jefe"])
    rid, route = request["id"], {"rid": request["id"]}
    decision = {"task_id": request["tasks"][0]["id"], "decision": "APPROVED"}
    assert review(head, request, decision).status_code == 403
    cancel = {"version": request["version"], "action": "cancel", "reason": "Sin presupuesto"}
    observe = {**cancel, "action": "observe"}
    for payload in (cancel, observe):
        assert invoke("actions", "POST", payload, route=route, headers=head).status_code == 403
    assert not read(head, rid)["can_cancel"] and read(commercial, rid)["can_cancel"]
    listed = get_json(invoke("requests", headers=commercial, params={"q": request["code"]}))
    assert listed["total"] == 1
    draft = get_json(invoke("requests", "POST", {}, headers=owner))
    assert invoke("request_detail", route={"rid": draft["id"]}, headers=commercial).status_code == 404
    for name in ("work", "dashboard"):
        assert invoke(name, headers=commercial).status_code == 403
    execute(
        db,
        "INSERT INTO actividad(solicitud_id,autor_id,tipo,mensaje,interno) VALUES(:r,:u,'COMMENT','Reservado',true)",
        r=rid,
        u=users["jefe"]["id"],
    )
    assert "Reservado" not in json.dumps(read(commercial, rid)["activity"])
    assert invoke(
        "actions", "POST", {**cancel, "reason": ""}, route=route, headers=commercial
    ).status_code in (
        400,
        409,
    )
    result = get_json(invoke("actions", "POST", cancel, route=route, headers=commercial))
    assert result["request_status"] == "CANCELLED"


def test_technician_scope_does_not_grow_with_commercial(db, users):
    params = {"limit": "100"}
    plain = get_json(invoke("work", headers=identity(db, users["tecnico"]), params=params))
    execute(db, "UPDATE usuarios SET roles=ARRAY['TECH','QUOTER'] WHERE id=:id", id=users["tecnico"]["id"])
    both = identity(db, users["tecnico"])
    sent_request(db, users)
    assert get_json(invoke("work", headers=both, params=params))["total"] == plain["total"]


def test_start_waits_for_the_client_quote(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)
    head, tech = identity(db, users["jefe"]), identity(db, users["tecnico"])
    request = approve_all(quoter, request)
    rid = request["id"]
    execute(
        db,
        "UPDATE muestras SET recibido_en=now(),recibido_por=:u,condicion='OK',codigo_recepcion='R16',"
        "codigo_laboratorio=upper('L16-'||id) WHERE solicitud_id=:rid",
        u=users["jefe"]["id"],
        rid=rid,
    )
    execute(db, "UPDATE solicitudes SET codigo_ot='OT-16' WHERE id=:rid", rid=rid)
    tasks = [t["id"] for t in request["tasks"]]

    def update(headers, action, **extra):
        payload = {
            "version": read(head, rid)["version"],
            "task_ids": tasks,
            "action": action,
            **extra,
        }
        user = users["jefe"] if headers is head else users["tecnico"]
        with db.begin_nested():
            w.update_tasks(db, user, rid, TaskUpdate(**payload))

    update(head, "assign", technician_id=str(users["tecnico"]["id"]))
    with pytest.raises(Exception, match="aún no aprobó la cotización"):
        update(tech, "start")
    assert not any("start" in t["allowed_actions"] for t in read(tech, rid)["tasks"])
    issued = emit(quoter, rid)
    summary = read(owner, rid)["quote"]
    assert summary["can_decide"] and summary["waiting_assays"] == 2
    listed = get_json(invoke("requests", headers=owner, params={"q": request["code"]}))["items"][0]
    assert listed["quote_pending"]
    # The laboratory only learns the state.
    assert set(read(head, rid)["quote"]) == {
        "status",
        "revision",
        "decided_at",
        "waiting_assays",
        "can_decide",
    }
    assert "quote" not in read(tech, rid)
    route = {"rid": rid, "did": issued["id"]}
    assert invoke("download_request_quote", route=route, headers=head).status_code == 404
    assert invoke("download_request_quote", route=route, headers=tech).status_code == 404
    stranger = identity(db, users["externo"])
    assert invoke("download_request_quote", route=route, headers=stranger).status_code == 404
    assert invoke("download_request_quote", route={**route, "rid": RID}, headers=owner).status_code == 404
    assert invoke("download_request_quote", route=route, headers=owner).get_body().startswith(b"%PDF")
    item = summary["revisions"][0]
    assert not {"datos", "input", "storage_key", "exception_reason", "issuer_name"} & set(item)
    assert decide(stranger, rid, item).status_code == 404
    assert decide(head, rid, item).status_code == 404
    assert decide(quoter, rid, item).status_code == 403
    assert decide(owner, rid, {**item, "sha256": "0" * 64}).status_code == 409
    assert decide(owner, rid, item, "REJECTED").status_code == 400
    approved = get_json(decide(owner, rid, item))
    assert approved["quote"]["status"] == "APPROVED" and approved["quote"]["waiting_assays"] == 0
    get_json(decide(owner, rid, item))  # A repeated click changes nothing.
    assert decide(owner, rid, item, "REJECTED", reason="Tarde").status_code == 409
    update(tech, "start")
    assert {t["state"] for t in read(tech, rid)["tasks"]} == {"RUNNING"}


def test_rejected_quote_and_latest_revision_only(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)
    rid = approve_all(quoter, request)["id"]
    first = emit(quoter, rid)
    old = read(owner, rid)["quote"]["revisions"][0]
    second = emit(quoter, rid)
    assert second["quote_id"] == first["quote_id"] and second["revision"] == 2
    assert decide(owner, rid, old).status_code == 409
    current = read(owner, rid)["quote"]["revisions"]
    assert [r["approval_status"] for r in current] == ["PENDING", "SUPERSEDED"]
    rejected = get_json(decide(owner, rid, current[0], "REJECTED", reason="Ajustar el precio"))
    assert rejected["quote"]["status"] == "REJECTED"
    assert rejected["quote"]["revisions"][0]["decision_reason"] == "Ajustar el precio"
    assert not any(t["quote_ready"] for t in rejected["tasks"])
    detail = get_json(invoke("quote_detail", route={"qid": first["quote_id"]}, headers=quoter))
    assert not detail["can_edit"] and detail["can_revise"]
    with pytest.raises(DBAPIError, match="historial es inmutable"), db.begin_nested():
        execute(db, "DELETE FROM decisiones_cotizacion WHERE revision_id=:id", id=second["id"])
    with pytest.raises(DBAPIError, match="ya tiene una decisión"), db.begin_nested():
        execute(db, "UPDATE revisiones_cotizacion SET tamano_bytes=1 WHERE id=:id", id=second["id"])


def test_commercial_records_approval_with_evidence(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)
    rid = approve_all(quoter, request)["id"]
    issued = emit(quoter, rid)
    qid = issued["quote_id"]
    item = read(quoter, rid)["quote"]["revisions"][0]
    assert record(owner, qid, item, pdf()).status_code == 403
    assert record(identity(db, users["jefe"]), qid, item, pdf()).status_code == 403
    assert record(quoter, qid, item, b"%PDF-roto").status_code == 400
    assert record(quoter, qid, item, b"texto", "text/plain").status_code == 415
    assert record(quoter, qid, item, picture(), "image/jpeg").status_code == 415
    result = get_json(record(quoter, qid, item, picture(), "image/png"))
    assert result["revisions"][0]["approval_status"] == "APPROVED"
    assert result["revisions"][0]["decision_origin"] == "COMMERCIAL"
    route = {"rid": rid, "did": issued["id"]}
    for headers in (owner, quoter):
        assert invoke("download_quote_evidence", route=route, headers=headers).get_body() == picture()
    assert (
        invoke("download_quote_evidence", route=route, headers=identity(db, users["jefe"])).status_code == 404
    )
    assert all(t["quote_ready"] for t in read(owner, rid)["tasks"])


def test_accepted_assays_stay_in_later_revisions(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)
    rid = approve_all(quoter, request)["id"]
    emit(quoter, rid)
    get_json(decide(owner, rid, read(owner, rid)["quote"]["revisions"][0]))
    request = read(owner, rid)
    extra = catalog_ids(db, 3)
    data = {**declaration(), "version": request["version"]}
    data["samples"] = [{**data["samples"][0], "id": request["samples"][0]["id"], "assay_ids": extra}]
    request = get_json(invoke("request_detail", "PUT", data, route={"rid": rid}, headers=owner))
    listed = get_json(invoke("quote_history", headers=quoter, params={"q": request["code"]}))["items"][0]
    assert listed["approval_status"] == "APPROVED" and listed["review_count"] == 1
    approve_all(quoter, request)
    listed = get_json(
        invoke("quote_history", headers=quoter, params={"q": request["code"], "approval_status": "TO_QUOTE"})
    )["items"][0]
    assert listed["unquoted_count"] == 1
    base = prepared(quoter, rid)
    accepted = [t["client_approved"] for group in base["approved_groups"] for t in group["tasks"]]
    assert sorted(accepted) == [False, True, True]
    data = quote_payload(base)
    data["header"]["mass_per_sample"] = "5"
    data["lines"] = data["lines"][1:]
    refused = post(quoter, "calculate_quote", data)
    assert refused.status_code == 400 and "ya aprobó" in refused.get_body().decode()
    # Only a cancellation by the laboratory head releases it.
    accepted = one(
        db,
        "SELECT a.id FROM ensayos_muestra a JOIN muestras s ON s.id=a.muestra_id"
        " WHERE s.solicitud_id=:rid AND a.ensayo_id=:aid",
        rid=rid,
        aid=extra[0],
    )["id"]
    w.update_tasks(
        db,
        users["jefe"],
        rid,
        TaskUpdate(
            version=read(owner, rid)["version"], task_ids=[accepted], action="cancel", reason="Equipo dañado"
        ),
    )
    emit(quoter, rid)
    revision = read(owner, rid)["quote"]
    assert revision["status"] == "PENDING" and revision["revisions"][0]["assay_count"] == 2
    ready = {t["assay_id"]: t["quote_ready"] for t in read(owner, rid)["tasks"]}
    assert ready[extra[1]] and not ready[extra[2]]


def test_quote_list_shows_requests_without_quote(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)

    def row(**params):
        query = {"q": request["code"], **params}
        return get_json(invoke("quote_history", headers=quoter, params=query))["items"]

    pending = row()[0]
    assert pending["approval_status"] == "TO_REVIEW" and pending["review_count"] == 2
    assert pending["code"] is None and pending["request_code"] == request["code"]
    approve_all(quoter, request)
    assert row()[0]["approval_status"] == "TO_QUOTE" and row(approval_status="PENDING") == []
    emit(quoter, request["id"])
    assert [r["approval_status"] for r in row()] == ["PENDING"]
    assert row(approval_status="PENDING,REJECTED")[0]["code"].startswith("COT-")
    get_json(decide(owner, request["id"], read(owner, request["id"])["quote"]["revisions"][0]))
    assert row(approval_status="APPROVED")[0]["request_id"] == request["id"]
    bad = invoke("quote_history", headers=quoter, params={"approval_status": "OTRO"})
    assert bad.status_code == 400
    assert invoke("quote_history", headers=identity(db, users["jefe"])).status_code == 403


def test_temporary_password_must_be_replaced(db, users):
    temporary, chosen = "Temporal-Ficticia-2026", "Elegida-Ficticia-2026"
    admin = identity(db, users["admin"])
    changed = invoke(
        "reset_password",
        "POST",
        {"password": temporary},
        route={"id": str(users["cliente"]["id"])},
        headers=admin,
    )
    assert changed.status_code == 200
    login = invoke("login", "POST", {"email": "cliente@example.com", "password": temporary})
    assert get_json(login)["user"]["must_change_password"]
    headers = {
        "cookie": login.headers["Set-Cookie"].split(";")[0],
        "x-csrf-token": get_json(login)["csrf"],
    }
    assert invoke("requests", headers=headers).status_code == 403
    assert get_json(invoke("current_session", headers=headers))["user"]["must_change_password"]
    for weak in ("Corta-2026", "sin-mayusculas-2026", "SIN-MINUSCULAS-2026", "Sin-Numeros-Aqui", temporary):
        assert invoke("choose_password", "POST", {"password": weak}, headers=headers).status_code == 400
    result = get_json(invoke("choose_password", "POST", {"password": chosen}, headers=headers))
    assert not result["user"]["must_change_password"]
    assert invoke("requests", headers=headers).status_code == 200
    assert invoke("choose_password", "POST", {"password": chosen + "x"}, headers=headers).status_code == 409
    stored = one(db, "SELECT hash_contrasena FROM usuarios WHERE id=:id", id=users["cliente"]["id"])
    assert hasher.verify(stored["password_hash"], chosen)
    log = json.dumps(rows(db, "SELECT mensaje,detalle FROM actividad"), default=str)
    assert temporary not in log and chosen not in log


def test_laboratory_head_maintains_only_the_catalog(db, users):
    head = identity(db, users["jefe"])
    data = get_json(invoke("admin_data", headers=head))
    assert set(data) == {"catalog"} and data["catalog"]
    item = {
        "code": "LC-990",
        "name": "Ensayo ficticio",
        "method": "ASTM ficticia",
        "category": "Suelos",
        "price": "25.50",
    }
    created = invoke("admin_catalog", "POST", item, headers=head)
    assert created.status_code in (200, 201), created.get_body().decode()
    assay = get_json(created, created.status_code)
    updated = invoke("edit_catalog", "PUT", {**item, "price": "30"}, route={"id": assay["id"]}, headers=head)
    assert updated.status_code == 200, updated.get_body().decode()
    for role in ("tecnico", "cliente", "comercial"):
        assert invoke("admin_data", headers=identity(db, users[role])).status_code == 403
        assert invoke("admin_catalog", "POST", item, headers=identity(db, users[role])).status_code == 403


def test_saved_matrix_matches_the_client_export(db, users):
    owner, request = sent_request(db, users)

    def cells(response):
        assert response.status_code == 200, response.get_body().decode()
        with ZipFile(BytesIO(response.get_body())) as doc:
            sheet = ElementTree.fromstring(doc.read("xl/worksheets/sheet1.xml"))
        texts = [["".join(cell.itertext()) for cell in row] for row in sheet.findall(".//{*}row")]
        return [row for row in texts if not any("Generado" in text for text in row)]

    sample = request["samples"][0]
    fields = ("client_code", "borehole", "material", "description", "notes")
    form = {
        key: request[key]
        for key in (*[k for k in declaration() if k.startswith(("sender", "custody", "dispatch"))],)
    }
    form.update({k: request[k] for k in request if k.startswith("applicant_") and request[k]})
    form.update(
        code=request["code"],
        project=f"{request['project_id']} - {request['project_name']}",
        district=request["district"],
        province=request["province"],
        department=request["department"],
        assay_columns=request["assay_columns"],
        samples=[{**{k: sample[k] for k in fields}, "assay_ids": sample["assay_ids"]}],
    )
    client = cells(invoke("export_sample_matrix", "POST", form, headers=owner, route={"format": "xlsx"}))
    for role in ("cliente", "jefe", "admin", "comercial"):
        route = {"rid": request["id"]}
        assert cells(invoke("request_matrix", route=route, headers=identity(db, users[role]))) == client
    for role in ("tecnico", "externo"):
        denied = invoke("request_matrix", route={"rid": request["id"]}, headers=identity(db, users[role]))
        assert denied.status_code in (403, 404)


def test_closing_names_only_what_is_missing(db, users):
    _, request = sent_request(db, users)
    rid = request["id"]
    commercial, manager = identity(db, users["comercial"]), identity(db, users["jefe"])
    version = approve_all(commercial, request)["version"]

    def close():
        body = {"version": version, "action": "close"}
        return invoke("actions", "POST", body, route={"rid": rid}, headers=manager)

    def missing():
        response = close()
        assert response.status_code == 409
        message = json.loads(response.get_body())["error"]
        return message.removeprefix("Para cerrar el servicio falta: ").removesuffix(".").split("; ")

    def finish(count):
        execute(
            db,
            "UPDATE ensayos_muestra SET estado_ensayo='COMPLETED',tecnico_id=:u,iniciado_en=now(),"
            "completado_en=now() WHERE id IN (SELECT a.id FROM ensayos_muestra a JOIN muestras s"
            " ON s.id=a.muestra_id WHERE s.solicitud_id=:r AND a.estado_ensayo='PENDING' LIMIT :n)",
            u=users["tecnico"]["id"],
            r=rid,
            n=count,
        )

    report, assay = "cargar al menos un informe PDF en Documentos", "completar al menos un ensayo"
    assert missing() == [report, assay, "resolver 2 ensayos sin terminar"]
    finish(1)
    assert missing() == [report, "resolver 1 ensayo sin terminar"]
    finish(1)
    assert missing() == [report]
    extra = one(
        db,
        "INSERT INTO muestras(solicitud_id,codigo_cliente,material) VALUES(:r,'M-EXTRA','Suelo') RETURNING id",
        r=rid,
    )["id"]
    assert missing() == [report, "definir los ensayos de 1 muestra"]
    execute(db, "DELETE FROM muestras WHERE id=:id", id=extra)
    execute(
        db,
        "INSERT INTO informes(solicitud_id,version,nombre,clave_archivo,sha256,tamano_bytes,subido_por)"
        " VALUES(:r,1,'Ficticio.pdf',:key,'demo',100,:u)",
        r=rid,
        key=f"{rid}/ficticio.pdf",
        u=users["jefe"]["id"],
    )
    assert get_json(close())["request_status"] == "CLOSED"


def cancel(headers, rid, reason):
    body = {"version": read(headers, rid)["version"], "action": "cancel", "reason": reason}
    return invoke("actions", "POST", body, route={"rid": rid}, headers=headers)


def test_author_cancels_only_before_the_quote_is_approved(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)
    rid = approve_all(quoter, request)["id"]
    emit(quoter, rid)
    pending = read(owner, rid)
    assert pending["can_cancel"] and not pending["cancel_blocked"] and "cancellation" not in pending
    assert [cancel(owner, rid, reason).status_code for reason in ("", "   ")] == [400, 400]
    savepoint = db.begin_nested()
    assert get_json(cancel(owner, rid, "Cambio de alcance"))["request_status"] == "CANCELLED"
    savepoint.rollback()
    get_json(decide(owner, rid, pending["quote"]["revisions"][0]))

    def blocked():
        seen = read(owner, rid)
        response = cancel(owner, rid, "Ya no lo necesito")
        assert response.status_code == 409 and "Comercial" in json.loads(response.get_body())["error"].title()
        return seen["cancel_blocked"] and not seen["can_cancel"]

    assert blocked()
    # A later revision, still pending or rejected, does not give the option back.
    data = quote_payload(prepared(quoter, rid))
    series = read(quoter, rid)["quote"]
    data.update(quote_id=series["id"], previous_revision=1)
    data["header"].update(mass_per_sample="5")
    view = get_json(post(quoter, "calculate_quote", data))
    get_json(post(quoter, "issue_quote", issue_payload(data, view)))
    latest = read(owner, rid)["quote"]["revisions"][0]
    assert latest["revision"] == 2 and latest["approval_status"] == "PENDING" and blocked()
    get_json(decide(owner, rid, latest, "REJECTED", reason="Precio"))
    assert blocked()
    # Comercial keeps the option, always with its reason.
    commercial = read(quoter, rid)
    assert commercial["can_cancel"] and not commercial["cancel_blocked"]
    assert cancel(quoter, rid, " ").status_code == 400
    get_json(cancel(quoter, rid, "Desistimiento acordado: ver correo"))
    seen = read(owner, rid)["cancellation"]
    assert seen["reason"] == "Desistimiento acordado: ver correo"
    assert seen["author"] == "Cotizador de prueba" and seen["at"]


def test_commercial_evidence_also_blocks_the_author(db, users, quoter):  # noqa: F811
    owner, request = sent_request(db, users)
    rid = approve_all(quoter, request)["id"]
    issued = emit(quoter, rid)
    item = read(quoter, rid)["quote"]["revisions"][0]
    get_json(record(quoter, issued["quote_id"], item, pdf()))
    assert read(owner, rid)["cancel_blocked"]
    assert cancel(owner, rid, "Ya no lo necesito").status_code == 409


def test_edits_count_only_the_author_after_sending(db, users, quoter):  # noqa: F811
    owner = identity(db, users["cliente"])
    data = declaration()
    data["samples"][0]["assay_ids"] = catalog_ids(db, 2)
    request = get_json(invoke("requests", "POST", data, headers=owner))
    rid = request["id"]

    def later():
        # The whole test shares one transaction timestamp: move what is saved into the past.
        execute(db, "ALTER TABLE actividad DISABLE TRIGGER actividad_inmutable")
        execute(
            db,
            "UPDATE actividad SET creado_en=creado_en-interval '1 minute' WHERE solicitud_id=:id",
            id=rid,
        )
        execute(db, "ALTER TABLE actividad ENABLE TRIGGER actividad_inmutable")

    def save(**changes):
        later()
        current = read(owner, rid)
        body = {**data, **changes, "version": current["version"]}
        body.setdefault("samples", data["samples"])
        body["samples"] = [
            {**row, **({"id": current["samples"][i]["id"]} if i < len(current["samples"]) else {})}
            for i, row in enumerate(body["samples"])
        ]
        return get_json(invoke("request_detail", "PUT", body, route={"rid": rid}, headers=owner))

    assert request["edits"] is None and save(notes="Autoguardado")["edits"] is None
    later()
    action = {"version": read(owner, rid)["version"], "action": "submit"}
    sent = get_json(invoke("actions", "POST", action, route={"rid": rid}, headers=owner))
    assert sent["edits"] == {"count": 0, "last_at": None}

    # One save counts once, although it adds a sample and withdraws an assay.
    first, second = data["samples"][0], {**data["samples"][0], "client_code": "M-EXTRA"}
    data["samples"] = [{**first, "assay_ids": first["assay_ids"][:1]}, second]
    edited = save()
    assert edited["edits"]["count"] == 1 and edited["edits"]["last_at"]

    later()
    commercial = identity(db, users["comercial"])
    pending = [t for t in read(commercial, rid)["tasks"] if t["can_review"]]
    decisions = [
        {"task_id": t["id"], "decision": "REJECTED" if i else "APPROVED", "reason": "Dato" if i else ""}
        for i, t in enumerate(pending)
    ]
    reviewed = get_json(review(commercial, edited, *decisions))
    later()
    comment = {"version": reviewed["version"], "body": "Recibido", "internal": False}
    reviewed = get_json(invoke("comments", "POST", comment, route={"rid": rid}, headers=owner))
    assert reviewed["edits"]["count"] == 1

    later()
    rejected = [d["task_id"] for d in decisions if d["decision"] == "REJECTED"]
    assert len(rejected) == 2
    again = {"version": reviewed["version"], "task_ids": rejected}
    get_json(invoke("resubmit_assays", "POST", again, route={"rid": rid}, headers=owner))
    assert read(owner, rid)["edits"]["count"] == 2
    later()
    version = {"version": read(owner, rid)["version"]}
    route = {"rid": rid, "tid": rejected[0]}
    get_json(invoke("withdraw_assay", "POST", version, route=route, headers=owner))
    assert read(commercial, rid)["edits"]["count"] == 3


def test_request_search_matches_only_the_code(db, users):
    _, request = sent_request(db, users)
    manager = identity(db, users["jefe"])

    def found(q, **params):
        listed = get_json(invoke("requests", headers=manager, params={"q": q, **params}))
        return request["id"] in {r["id"] for r in listed["items"]}

    assert found(request["code"]) and found(request["code"], view="reception")
    assert not found(request["project_id"]) and not found(request["project_id"], view="reception")
