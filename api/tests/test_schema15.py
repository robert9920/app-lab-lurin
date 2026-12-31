"""Solicitud del cliente: declaración, documento privado y exportación."""

import json
from io import BytesIO
from xml.etree import ElementTree
from zipfile import ZipFile

import azure.functions as func
from pypdf import PdfReader
from test_schema11 import body, picture

from database import execute, one, rows
from services import draft_cleanup, storage
from test_workflow import CUSTODY, FUNCTIONS, ORIGIN, identity, invoke, pdf


def attach(owner, rid, version, content, mime="application/pdf"):
    return FUNCTIONS["custody"](
        func.HttpRequest(
            method="PUT",
            url="http://localhost/api/test",
            headers={**owner, "origin": ORIGIN, "X-Request-Version": str(version), "Content-Type": mime},
            route_params={"rid": rid},
            params={},
            body=content,
        )
    )


def payload():
    return {
        **CUSTODY,
        "project_id": "DEMO-002",
        "district": "Cieneguilla",
        "province": "Lima",
        "department": "Lima",
        "samples": [
            {
                "client_code": "M1",
                "borehole": "C1",
                "material": "Suelo",
                "description": "Arena fina",
                "notes": "Agua",
            }
        ],
    }


def test_custody_validated_at_submit_and_preserved(db, users):
    owner = identity(db, users["cliente"])
    data = payload()
    del data["sender_name"]
    draft = body(invoke("requests", "POST", data, headers=owner))
    route = {"rid": draft["id"]}
    assert draft["project_name"] == "Planta demo"
    assert draft["project"]["organization_name"] != data["applicant_company"]
    assert draft["samples"][0]["description"] == "Arena fina"
    assert draft["samples"][0]["notes"] == "Agua"
    denied = invoke("actions", "POST", {"action": "submit", "version": 1}, route=route, headers=owner)
    assert denied.status_code == 400 and "responsable" in json.loads(denied.get_body())["error"]
    row = {**data["samples"][0], "id": draft["samples"][0]["id"]}
    data.update(version=1, sender_name="Operador", samples=[row])
    assert (
        invoke("request_detail", "PUT", {**data, "sender_email": "?"}, route=route, headers=owner).status_code
        == 400
    )
    updated = body(invoke("request_detail", "PUT", data, route=route, headers=owner))
    sent = body(
        invoke(
            "actions", "POST", {"action": "submit", "version": updated["version"]}, route=route, headers=owner
        )
    )
    assert sent["status"] == "WAITING_ASSAYS"
    assert sent["sender_name"] == "Operador"
    assert (
        invoke(
            "request_detail",
            "PUT",
            {**data, "sender_phone": "", "version": sent["version"]},
            route=route,
            headers=owner,
        ).status_code
        == 400
    )
    event = one(
        db,
        "SELECT autor_id,detalle,creado_en FROM actividad WHERE solicitud_id=:rid AND mensaje='Solicitud enviada'",
        rid=draft["id"],
    )
    assert event["actor_id"] == users["cliente"]["id"] and event["created_at"]
    assert event["detail"]["submitted_version"] == sent["version"]
    found = body(invoke("projects", headers=owner, params={"scope": "catalog", "q": "DEMO-002"}))
    assert found["items"][0]["origin"] is None  # Cieneguilla y Lurín
    prior = body(invoke("projects", headers=owner, params={"scope": "catalog", "q": "DEMO-001"}))
    assert prior["items"][0]["origin"] == {"district": "Lurín", "province": "Lima", "department": "Lima"}
    assert all("applicant_email" not in item for item in body(invoke("requests", headers=owner))["items"])


def test_private_custody_upload_retry_remove_and_delete(db, users, monkeypatch):
    owner = identity(db, users["cliente"])
    draft = body(invoke("requests", "POST", {}, headers=owner))
    rid = draft["id"]
    route = {"rid": rid}
    assert attach(owner, rid, 1, b"invalid").status_code == 400
    assert attach(owner, rid, 1, picture(), "text/plain").status_code == 415
    first = body(attach(owner, rid, 1, picture(), "image/png"))
    assert first["version"] == 2
    assert not body(invoke("photos", headers=owner, route=route))
    assert attach(owner, rid, 1, pdf()).status_code == 409
    for who in ("jefe", "tecnico", "admin", "externo"):
        other = identity(db, users[who])
        assert invoke("custody", headers=other, route=route).status_code == 404

    def fail(*args):
        raise OSError("simulated")

    with monkeypatch.context() as patch:
        patch.setattr(storage, "put", fail)
        assert attach(owner, rid, 2, pdf()).status_code == 500
    assert invoke("custody", headers=owner, route=route).get_body() == picture()
    doc = pdf()
    second = body(attach(owner, rid, 2, doc))
    assert second["version"] == 3
    assert invoke("custody", headers=owner, route=route).get_body() == doc
    assert (
        invoke("custody", headers=owner, route=route, params={"id": first["custody_file"]["id"]}).status_code
        == 404
    )
    removed = body(invoke("custody", "DELETE", route=route, headers={**owner, "X-Request-Version": "3"}))
    assert removed == {"version": 4, "custody_file": None}
    assert invoke("custody", headers=owner, route=route).status_code == 404
    body(attach(owner, rid, 4, picture(), "image/png"))
    body(invoke("request_detail", "DELETE", {"version": 5}, route=route, headers=owner))
    assert not one(db, "SELECT id FROM cadenas_custodia WHERE solicitud_id=:rid", rid=rid)
    draft_cleanup.clean_deleted_drafts(db)
    assert not storage.local_path("fotos/solicitud/" + rid).exists()


def test_sent_custody_permits_review_without_delegating_edits(db, users):
    owner = identity(db, users["cliente"])
    rid = body(invoke("requests", "POST", payload(), headers=owner))["id"]
    route = {"rid": rid}
    doc = pdf()
    body(attach(owner, rid, 1, doc))
    sent = body(invoke("actions", "POST", {"version": 2, "action": "submit"}, headers=owner, route=route))
    for who in ("admin", "jefe"):
        other = identity(db, users[who])
        assert invoke("custody", headers=other, route=route).get_body() == doc
        assert attach(other, rid, sent["version"], doc).status_code in (403, 404)
    assert invoke("custody", headers=identity(db, users["externo"]), route=route).status_code == 404


def test_custody_matrix_exports(db, users):
    owner = identity(db, users["cliente"])
    ids = [str(a["id"]) for a in rows(db, "SELECT id FROM catalogo_ensayos ORDER BY codigo LIMIT 2")]
    sample = {**payload()["samples"][0], "assay_ids": ids}
    data = {
        **CUSTODY,
        "draft": True,
        "code": "SOL-TEST",
        "assay_columns": ids,
        "samples": [sample, {**sample, "borehole": "C2", "assay_ids": ids[:1]}],
    }

    def export(kind):
        result = invoke("export_sample_matrix", "POST", data, headers=owner, route={"format": kind})
        assert result.status_code == 200
        return BytesIO(result.get_body())

    text = " ".join(" ".join(p.extract_text().split()) for p in PdfReader(export("pdf")).pages)
    with ZipFile(export("xlsx")) as doc:
        sheet = ElementTree.fromstring(doc.read("xl/worksheets/sheet1.xml"))
    excel = " ".join(sheet.itertext())
    for phrase in ("BORRADOR", "CC-024", "Rosa / José", "01/12/2026", "Arena fina", "Agua", "Total: 3"):
        assert phrase in text and phrase in excel
    total = sheet.findall(".//{*}row")[-1]
    assert [n.text for n in total.findall(".//{*}v")] == ["2", "1"]


def test_assigned_technician_cannot_read_full_chain(db, users):
    owner = identity(db, users["cliente"])
    data = payload()
    data["samples"][0]["assay_ids"] = [
        str(one(db, "SELECT id FROM catalogo_ensayos WHERE activo LIMIT 1")["id"])
    ]
    draft = body(invoke("requests", "POST", data, headers=owner))
    rid = draft["id"]
    route = {"rid": rid}
    body(attach(owner, rid, 1, pdf()))
    body(invoke("actions", "POST", {"version": 2, "action": "submit"}, route=route, headers=owner))
    execute(db, "UPDATE solicitudes SET estado_solicitud='APPROVED' WHERE id=:rid", rid=rid)
    execute(
        db,
        "UPDATE ensayos_muestra SET estado_revision='APPROVED',tecnico_id=:tech WHERE muestra_id=:sid",
        tech=users["tecnico"]["id"],
        sid=draft["samples"][0]["id"],
    )
    tech = identity(db, users["tecnico"])
    scoped = body(invoke("request_detail", headers=tech, route=route))
    assert scoped["samples"][0]["description"] == "Arena fina"
    assert "custody_file" not in scoped and not set(CUSTODY).intersection(scoped)
    assert invoke("custody", headers=tech, route=route).status_code == 404
    # The author keeps replacing the chain while the request is open, also after an approval.
    assert body(attach(owner, rid, 3, pdf()))["version"] == 4
