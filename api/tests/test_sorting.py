"""Column sorting of paginated lists and per-request session writes, on fictitious PostgreSQL."""

from datetime import datetime, timedelta, timezone

import pytest
from test_quotes import get_json, quoter  # noqa: F401 - fixture reused by this module
from test_v4 import declaration
from test_v7 import response

from database import execute, one
from services import workflow as w
from test_workflow import identity, invoke
from validation import Action, RequestCreate

REQUEST_KEYS = ("code", "requester", "state", "notes", "progress", "pending", "created", "target")
WORK_KEYS = ("sample", "requester", "status", "technician", "planned", "actual")


@pytest.fixture(autouse=True)
def fresh_api_quota(users):
    # These tests send many list requests; release the shared per-user quota for later modules.
    yield
    from database import limiter_engine
    from security import digest

    with limiter_engine().begin() as conn:
        execute(
            conn,
            "DELETE FROM limites_intentos WHERE clave_limite=ANY(:keys)",
            keys=[digest("api:" + str(u["id"])) for u in users.values()],
        )


def submitted_requests(db, users, count=3):
    created = []
    for i in range(count):
        payload = declaration(notes=f"Indicación {i}", target_date=f"2027-0{i + 1}-15")
        rid = w.create_request(db, users["cliente"], RequestCreate(**payload))["id"]
        w.action(db, users["cliente"], rid, Action(version=1, action="submit"))
        created.append(rid)
    return created


def ids(data):
    return [item["id"] for item in data["items"]]


def test_request_sorts_keep_scope_and_order_both_ways(db, users):
    submitted_requests(db, users)
    for user in (users["jefe"], users["cliente"], users["tecnico"]):
        default = response(db, user, limit=100)
        for key in REQUEST_KEYS:
            for direction in ("asc", "desc"):
                sorted_page = response(db, user, limit=100, sort=key, dir=direction)
                assert sorted_page["total"] == default["total"]
                assert sorted(ids(sorted_page), key=str) == sorted(ids(default), key=str)
    for user in (users["jefe"], users["tecnico"]):
        reception = response(db, user, limit=100, view="reception")
        for direction in ("asc", "desc"):
            page = response(db, user, limit=100, view="reception", sort="pending", dir=direction)
            assert sorted(ids(page), key=str) == sorted(ids(reception), key=str)
            pending = [item["pending_samples"] for item in page["items"]]
            assert pending == sorted(pending, reverse=direction == "desc")
    codes = [r["code"] for r in response(db, users["jefe"], limit=100, sort="code", dir="asc")["items"]]
    assert codes == sorted(codes)
    descending = [r["code"] for r in response(db, users["jefe"], limit=100, sort="code", dir="desc")["items"]]
    assert descending == codes[::-1]
    targets = [
        r["target_date"]
        for r in response(db, users["jefe"], limit=100, sort="target", dir="desc")["items"]
        if r["target_date"]
    ]
    assert targets == sorted(targets, reverse=True)
    created = [r["created_at"] for r in response(db, users["jefe"], limit=100)["items"]]
    assert created == sorted(created, reverse=True)


def test_sorted_pages_do_not_overlap(db, users):
    submitted_requests(db, users, 4)
    first = response(db, users["jefe"], limit=2, page=1, sort="code", dir="asc")
    second = response(db, users["jefe"], limit=2, page=2, sort="code", dir="asc")
    assert not set(ids(first)) & set(ids(second))
    assert [r["code"] for r in first["items"]][-1] < [r["code"] for r in second["items"]][0]


@pytest.mark.parametrize(
    "route,params",
    [
        ("requests", {"sort": "unknown"}),
        ("requests", {"sort": "code", "dir": "up"}),
        ("requests", {"sort": "r.codigo; DROP TABLE solicitudes"}),
        ("work", {"sort": "code"}),
        ("reports", {"sort": "total"}),
    ],
)
def test_invalid_sort_is_rejected(db, users, route, params):
    result = invoke(route, headers=identity(db, users["jefe"]), params=params)
    assert result.status_code == 400
    assert "Orden inválido" in result.get_body().decode()


def test_work_and_report_sorts(db, users):
    submitted_requests(db, users)
    for user in (users["jefe"], users["tecnico"]):
        default = response(db, user, "work", limit=100)
        for key in WORK_KEYS:
            for direction in ("asc", "desc"):
                page = response(db, user, "work", limit=100, sort=key, dir=direction)
                assert page["total"] == default["total"]
                assert sorted(map(str, ids(page))) == sorted(map(str, ids(default)))
        for key in ("name", "request", "requester", "uploaded"):
            assert response(db, user, "reports", sort=key, dir="desc")["total"] >= 0
    statuses = [
        t["assay_status"] for t in response(db, users["jefe"], "work", limit=100, sort="status")["items"]
    ]
    order = ["PENDING_REVIEW", "PENDING_EXECUTION", "RUNNING", "WAITING_ASSAYS", "REJECTED", "COMPLETED"]
    ranks = [order.index(s) if s in order else len(order) for s in statuses]
    assert ranks == sorted(ranks)


def test_quote_history_sorts(db, quoter):  # noqa: F811
    for key in ("request", "code", "customer", "creator", "status", "issued", "valid_until", "total"):
        for direction in ("asc", "desc"):
            assert (
                get_json(invoke("quote_history", headers=quoter, params={"sort": key, "dir": direction}))[
                    "total"
                ]
                >= 0
            )
    get_json(invoke("quote_history", headers=quoter, params={"sort": "creado_en"}), 400)


def test_session_activity_is_written_at_most_once_a_minute(db, users):
    headers = identity(db, users["cliente"])
    marked = datetime.now(timezone.utc) - timedelta(seconds=20)
    execute(
        db, "UPDATE sesiones SET ultimo_acceso=:at WHERE usuario_id=:id", at=marked, id=users["cliente"]["id"]
    )
    assert invoke("current_session", headers=headers).status_code == 200
    kept = one(db, "SELECT ultimo_acceso FROM sesiones WHERE usuario_id=:id", id=users["cliente"]["id"])
    assert kept["last_seen"] == marked
    stale = datetime.now(timezone.utc) - timedelta(minutes=5)
    execute(
        db, "UPDATE sesiones SET ultimo_acceso=:at WHERE usuario_id=:id", at=stale, id=users["cliente"]["id"]
    )
    assert invoke("current_session", headers=headers).status_code == 200
    refreshed = one(db, "SELECT ultimo_acceso FROM sesiones WHERE usuario_id=:id", id=users["cliente"]["id"])
    assert refreshed["last_seen"] > stale
