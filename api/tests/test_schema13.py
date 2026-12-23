from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy.exc import DBAPIError
from test_quotes import get_json
from test_schema11 import picture, upload

from database import execute, one
from security import hasher
from services import draft_cleanup, storage
from services.connection_history import connected_user, record_connection
from test_workflow import CUSTODY, RID, identity, invoke


def test_delete_draft_cascades_and_retries_photos(db, users, monkeypatch):
    owner = identity(db, users["cliente"])
    outsider = identity(db, users["externo"])
    manager = identity(db, users["jefe"])
    assay = one(db, "SELECT id FROM catalogo_ensayos WHERE codigo='LC-002'")["id"]
    payload = {
        "draft_key": str(uuid4()),
        "samples": [{"client_code": "PRUEBA", "material": "Suelo", "assay_ids": [str(assay)]}],
    }
    draft = get_json(invoke("requests", "POST", payload, headers=owner))
    rid = draft["id"]
    route = {"rid": rid}
    version = {"version": draft["version"]}
    assert draft["can_delete_draft"]
    get_json(upload(owner, rid, uuid4(), picture()))
    key = one(db, "SELECT clave_archivo FROM fotos WHERE solicitud_id=:id", id=rid)["storage_key"]
    old_key = f"fotos/solicitud/{rid}/{uuid4()}"
    unrelated = f"fotos/solicitud/{uuid4()}/{uuid4()}"
    storage.put(old_key, b"foto reemplazada")
    storage.put(unrelated, b"otro borrador")
    sid = draft["samples"][0]["id"]
    assert invoke("request_detail", "DELETE", version, route=route, headers=outsider).status_code == 404
    assert invoke("request_detail", "DELETE", version, route=route, headers=manager).status_code == 403
    assert (
        invoke(
            "request_detail", "DELETE", version, route=route, headers={"cookie": owner["cookie"]}
        ).status_code
        == 403
    )
    assert invoke("request_detail", "DELETE", {"version": 999}, route=route, headers=owner).status_code == 409
    with pytest.raises(DBAPIError, match="El historial es inmutable"), db.begin_nested():
        execute(db, "DELETE FROM actividad WHERE solicitud_id=:id", id=rid)
    assert get_json(invoke("request_detail", "DELETE", version, route=route, headers=owner)) == {
        "deleted": True
    }
    assert get_json(invoke("request_detail", "DELETE", version, route=route, headers=owner)) == {
        "deleted": True
    }
    assert invoke("requests", "POST", payload, headers=owner).status_code == 409
    assert (
        invoke("request_detail", "PUT", {**version, "samples": []}, route=route, headers=owner).status_code
        == 404
    )
    assert invoke("photos", route=route, headers=owner).status_code == 404
    for table in ("muestras", "fotos", "actividad"):
        assert one(db, f"SELECT count(*) n FROM {table} WHERE solicitud_id=:id", id=rid)["n"] == 0
    assert not one(db, "SELECT id FROM ensayos_muestra WHERE muestra_id=:sid", sid=sid)
    assert one(db, "SELECT fotos_pendientes FROM borradores_eliminados WHERE id=:id", id=rid)[
        "fotos_pendientes"
    ]

    def temporarily_unavailable(_):
        raise OSError("falla ficticia")

    with monkeypatch.context() as ctx:
        ctx.setattr(draft_cleanup, "delete_draft_photos", temporarily_unavailable)
        draft_cleanup.clean_deleted_drafts(db)
    assert one(db, "SELECT fotos_pendientes FROM borradores_eliminados WHERE id=:id", id=rid)[
        "fotos_pendientes"
    ]
    assert storage.local_path(key).is_file()
    draft_cleanup.clean_deleted_drafts(db)
    assert not one(db, "SELECT fotos_pendientes FROM borradores_eliminados WHERE id=:id", id=rid)[
        "fotos_pendientes"
    ]
    assert not storage.local_path(key).exists()
    assert not storage.local_path(old_key).exists()
    assert storage.local_path(unrelated).is_file()


def test_submitted_request_protected_even_with_current_version(db, users):
    owner = identity(db, users["cliente"])
    draft = get_json(
        invoke(
            "requests",
            "POST",
            {
                **CUSTODY,
                "project_id": "DEMO-001",
                "district": "Lurín",
                "province": "Lima",
                "department": "Lima",
                "samples": [{"client_code": "M1", "material": "Suelo"}],
            },
            headers=owner,
        )
    )
    route = {"rid": draft["id"]}
    sent = get_json(
        invoke(
            "actions", "POST", {"action": "submit", "version": draft["version"]}, route=route, headers=owner
        )
    )
    assert not sent["can_delete_draft"]
    assert (
        invoke(
            "request_detail", "DELETE", {"version": sent["version"]}, route=route, headers=owner
        ).status_code
        == 409
    )
    with pytest.raises(DBAPIError, match="Solo se pueden eliminar"), db.begin_nested():
        execute(db, "DELETE FROM solicitudes WHERE id=:id", id=draft["id"])


def test_connection_follows_successful_actions_and_survives_logout(db, users):
    account = users["cliente"]
    author = identity(db, account)
    admin = identity(db, users["admin"])
    subject = {"uid": account["id"]}

    def last():
        value = one(db, "SELECT ultima_conexion_en FROM conexiones_usuarios WHERE usuario_id=:uid", **subject)
        return value["ultima_conexion_en"] if value else None

    assert get_json(invoke("current_session", headers=author))["user"]["id"] == str(account["id"])
    assert last() is None
    assert invoke("admin_data", headers=author).status_code == 403
    assert last() is None
    initial = datetime(2026, 1, 1, 1, tzinfo=timezone.utc)
    execute(db, "INSERT INTO conexiones_usuarios VALUES(:uid,:at)", **subject, at=initial)
    get_json(invoke("request_detail", route={"rid": RID}, headers=author))
    assert last() > initial
    read_at = last()
    assert invoke("requests", "POST", {"unexpected": 1}, headers=author).status_code == 400
    assert last() == read_at
    get_json(invoke("requests", "POST", {"notes": "Actividad de prueba"}, headers=author))
    active_at = last()
    assert active_at >= read_at
    assert get_json(invoke("logout", "POST", headers=author)) == {"ok": True}
    assert last() == active_at
    rows = get_json(invoke("admin_data", headers=admin))["users"]
    assert (
        next(row["last_connected_at"] for row in rows if row["id"] == str(account["id"]))
        == active_at.isoformat()
    )

    future = datetime(2099, 1, 1, tzinfo=timezone.utc)
    execute(
        db,
        "UPDATE conexiones_usuarios SET ultima_conexion_en=:at WHERE usuario_id=:uid",
        **subject,
        at=future,
    )
    token = connected_user.set(account["id"])
    try:
        record_connection(db)
    finally:
        connected_user.reset(token)
    assert last() == future


def test_login_records_connection(db, users):
    account = users["cliente"]
    execute(
        db,
        "UPDATE usuarios SET hash_contrasena=:hash WHERE id=:id",
        id=account["id"],
        hash=hasher.hash("ficticio para test de conexion"),
    )
    get_json(
        invoke("login", "POST", {"email": account["email"], "password": "ficticio para test de conexion"})
    )
    assert one(
        db,
        """SELECT c.ultima_conexion_en >= a.creado_en registered
        FROM conexiones_usuarios c JOIN actividad a ON a.autor_id=c.usuario_id
        WHERE c.usuario_id=:id AND a.mensaje='Inicio de sesión'""",
        id=account["id"],
    )["registered"]
