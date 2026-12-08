import json
from io import BytesIO
from uuid import uuid4

import azure.functions as func
import pytest
from PIL import Image
from pydantic import ValidationError

from database import execute, one
from quote_validation import QuoteHeader
from test_workflow import FUNCTIONS, ORIGIN, RID, identity, invoke


def body(response):
    assert response.status_code == 200, response.get_body()
    return json.loads(response.get_body())


def upload(headers, rid, photo_id, image, **params):
    return FUNCTIONS["photos"](
        func.HttpRequest(
            method="POST",
            url="http://localhost/api/test",
            headers={**headers, "origin": ORIGIN, "content-type": "image/png"},
            route_params={"rid": str(rid)},
            params={"id": str(photo_id), **params},
            body=image,
        )
    )


def picture():
    stream = BytesIO()
    Image.new("RGB", (2, 2), "red").save(stream, format="PNG")
    return stream.getvalue()


def test_order_sample_time_autosave_and_draft_photos(db, users):
    headers = identity(db, users["cliente"])
    aids = [
        str(one(db, "SELECT id FROM catalogo_ensayos WHERE codigo=:code", code=code)["id"])
        for code in ("LC-002", "LC-001")
    ]
    long_code = "M" + "αβ" * 6000
    samples = [
        {
            "row_key": str(uuid4()),
            "client_code": code,
            "material": "Relave",
            "sampled_date": "2026-12-04",
            "sampled_time": ("00:00" if i == 0 else None),
            "assay_ids": aids[:1],
        }
        for i, code in enumerate(("M1", "M10", "M2", long_code))
    ]
    payload = {"draft_key": str(uuid4()), "assay_columns": aids, "samples": samples}
    created = body(invoke("requests", "POST", payload, headers=headers))
    route = {"rid": created["id"]}
    assert body(invoke("requests", "POST", payload, headers=headers))["creation_replayed"]
    assert [s["client_code"] for s in created["samples"]] == ["M1", "M10", "M2", long_code]
    assert [s["sampled_time"] for s in created["samples"]][:2] == ["00:00:00", None]
    assert created["assay_columns"] == aids
    edit = {
        **payload,
        "version": created["version"],
        "samples": [{**s, "id": s["row_key"]} for s in reversed(samples)],
    }
    changed = body(invoke("request_detail", "PUT", edit, route=route, headers=headers))
    assert changed["samples"][0]["client_code"] == long_code
    assert invoke("request_detail", "PUT", edit, route=route, headers=headers).status_code == 409
    fid = uuid4()
    assert upload(headers, route["rid"], fid, b"broken").status_code in (400, 415)
    assert body(upload(headers, route["rid"], fid, picture()))["id"] == str(fid)
    assert body(upload(headers, route["rid"], fid, picture()))["id"] == str(fid)
    assert len(body(invoke("photos", route=route, headers=headers))) == 1
    assert (
        invoke("photo", route={**route, "fid": str(fid)}, headers=identity(db, users["jefe"])).status_code
        == 404
    )
    assert invoke("photo", route={**route, "fid": str(fid)}, headers=headers).get_body() == picture()
    sid = samples[0]["row_key"]
    target = str(uuid4())
    assert upload(headers, route["rid"], target, b"bad", sample=sid, change_mode="true").status_code == 400
    assert body(invoke("photos", route=route, headers=headers))[0]["id"] == str(fid)
    assert upload(headers, route["rid"], target, picture(), sample=sid, change_mode="true").status_code == 200
    assert body(invoke("photos", route=route, headers=headers))[0]["sample_id"] == sid
    outsider = identity(db, users["externo"])
    assert invoke("photo", route={**route, "fid": target}, headers=outsider).status_code == 404
    assert (
        invoke("requests", "POST", {"samples": [{"material": "Grava"}]}, headers=headers).status_code == 400
    )
    assert (
        invoke("requests", "POST", {"samples": [{"sampled_time": "00:00"}]}, headers=headers).status_code
        == 400
    )


def test_separate_receptions_visibility_retry(db, users):
    manager = identity(db, users["jefe"])
    client = identity(db, users["cliente"])
    tech = identity(db, users["tecnico"])
    req = body(invoke("request_detail", route={"rid": RID}, headers=manager))
    samples = req["samples"][:2]
    execute(db, "UPDATE ensayos_muestra SET tecnico_id=NULL WHERE muestra_id=:id", id=samples[1]["id"])
    execute(
        db,
        "UPDATE ensayos_muestra SET tecnico_id=:u WHERE muestra_id=:id",
        u=users["tecnico"]["id"],
        id=samples[0]["id"],
    )
    for batch, chosen in enumerate((samples, samples[:1])):
        op = str(uuid4())
        payload = {
            "operation_id": op,
            "reason": "Verificación",
            "received_at": "2026-12-04T12:30:00-05:00",
            "version": req["version"],
            "samples": [
                {
                    "sample_id": s["id"],
                    "condition": "OK",
                    "codigo_recepcion": "REC-11",
                    "codigo_laboratorio": "LAB-" + s["id"][:12] + str(i),
                }
                for i, s in enumerate(chosen)
            ],
        }
        req = body(invoke("receptions", "POST", payload, route={"rid": RID}, headers=manager))
        assert (
            body(invoke("receptions", "POST", payload, route={"rid": RID}, headers=manager))["version"]
            == req["version"]
        )
        fid = str(uuid4())
        body(upload(manager, RID, fid, picture(), operation=op))
        assert invoke("photo", route={"rid": RID, "fid": fid}, headers=client).status_code == 200
        assert invoke("photo", route={"rid": RID, "fid": fid}, headers=tech).status_code == (
            404 if batch == 0 else 200
        )
    assert len(body(invoke("photos", route={"rid": RID}, headers=client))) == 2
    assert len(body(invoke("photos", route={"rid": RID}, headers=tech))) == 1


def test_validity_range():
    assert (
        QuoteHeader(issue_date="2026-12-04", valid_until="2026-12-04").valid_until.isoformat() == "2026-12-04"
    )
    with pytest.raises(ValidationError):
        QuoteHeader(issue_date="2026-12-04", valid_until="2026-12-03")


@pytest.mark.parametrize(
    ("kind", "mime"), [("JPEG", "image/jpeg"), ("PNG", "image/png"), ("WEBP", "image/webp")]
)
def test_private_image_formats(kind, mime):
    from blueprints.photos import read_image

    stream = BytesIO()
    Image.new("RGB", (20, 10), "green").save(stream, format=kind)
    req = func.HttpRequest(
        method="POST", url="http://localhost/test", headers={"content-type": mime}, body=stream.getvalue()
    )
    assert read_image(req) == (stream.getvalue(), mime)
