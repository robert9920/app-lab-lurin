import pytest
from sqlalchemy.exc import IntegrityError
from test_quotes import get_json

from database import execute, one
from test_workflow import RID, identity, invoke


def test_sample_id_unique_per_borehole(db, users):
    author = identity(db, users["cliente"])
    long_code = "M-" + "á" * 7000
    entries = [
        {"client_code": long_code, "borehole": point, "material": "Suelo"} for point in ("", "P-01", "P-02")
    ]
    request = get_json(invoke("requests", "POST", {"samples": entries}, headers=author))
    route = {"rid": request["id"]}
    swapped = [
        {**entry, "id": row["id"]} for entry, row in zip(reversed(entries), request["samples"], strict=True)
    ]
    updated = get_json(
        invoke(
            "request_detail",
            "PUT",
            {"version": request["version"], "samples": swapped},
            route=route,
            headers=author,
        )
    )
    assert [sample["borehole"] for sample in updated["samples"]] == ["P-02", "P-01", ""]
    for point in ("", "P-02"):
        duplicate = {"samples": [{"client_code": "M1", "borehole": point} for _ in range(2)]}
        assert invoke("requests", "POST", duplicate, headers=author).status_code == 400
    with pytest.raises(IntegrityError), db.begin_nested():
        execute(
            db,
            "INSERT INTO muestras(solicitud_id,codigo_cliente,calicata_sondaje) VALUES (:rid,:code,'P-02')",
            rid=request["id"],
            code=long_code,
        )


def test_withdraw_rejected_or_pending_and_preserve_audit(db, users):
    author, manager, outsider = [identity(db, users[role]) for role in ("cliente", "jefe", "externo")]
    task = one(
        db,
        """SELECT a.id,c.nombre,m.codigo_cliente,m.id sample_id FROM ensayos_muestra a
        JOIN muestras m ON m.id=a.muestra_id JOIN catalogo_ensayos c ON c.id=a.ensayo_id
        WHERE m.solicitud_id=:rid AND a.tecnico_id IS NULL AND a.estado_ensayo='PENDING' LIMIT 1""",
        rid=RID,
    )
    detail = get_json(invoke("request_detail", route={"rid": RID}, headers=author))
    route = {"rid": RID, "tid": str(task["id"])}
    assert (
        invoke(
            "withdraw_assay", "POST", {"version": detail["version"]}, route=route, headers=author
        ).status_code
        == 409
    )
    execute(db, "UPDATE ensayos_muestra SET estado_revision='PENDING' WHERE id=:id", id=task["id"])
    reviewed = get_json(
        invoke(
            "review_assays",
            "POST",
            {
                "version": detail["version"],
                "decisions": [
                    {"task_id": str(task["id"]), "decision": "REJECTED", "reason": "Motivo ficticio"}
                ],
            },
            route={"rid": RID},
            headers=identity(db, users["comercial"]),
        )
    )
    version = {"version": reviewed["version"]}
    assert invoke("withdraw_assay", "POST", version, route=route, headers=manager).status_code == 403
    assert invoke("withdraw_assay", "POST", version, route=route, headers=outsider).status_code == 404
    assert (
        invoke(
            "withdraw_assay", "POST", {"version": detail["version"]}, route=route, headers=author
        ).status_code
        == 409
    )
    result = get_json(invoke("withdraw_assay", "POST", version, route=route, headers=author))
    assert str(task["id"]) not in {x["id"] for x in result["tasks"]}
    assert result["assay_counts"]["REJECTED"] == 0
    assert any(
        task["name"] in " ".join(event["description_lines"])
        and "Motivo ficticio" in " ".join(event["description_lines"])
        for event in result["activity"]
    )
    pending = one(
        db,
        """INSERT INTO ensayos_muestra(muestra_id,ensayo_id)
      SELECT :sid,c.id FROM catalogo_ensayos c WHERE NOT EXISTS
      (SELECT FROM ensayos_muestra a WHERE a.muestra_id=:sid AND a.ensayo_id=c.id) LIMIT 1 RETURNING id""",
        sid=task["sample_id"],
    )
    pending_route = {"rid": RID, "tid": str(pending["id"])}
    execute(db, "UPDATE solicitudes SET estado_general='CANCELLED' WHERE id=:rid", rid=RID)
    assert (
        invoke(
            "withdraw_assay", "POST", {"version": result["version"]}, route=pending_route, headers=author
        ).status_code
        == 409
    )
    execute(db, "UPDATE solicitudes SET estado_general='CREATED' WHERE id=:rid", rid=RID)
    get_json(
        invoke("withdraw_assay", "POST", {"version": result["version"]}, route=pending_route, headers=author)
    )
