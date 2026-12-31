import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from http.cookies import SimpleCookie
from math import ceil

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from config import settings
from database import execute, limiter_engine, one
from errors import AppError
from services.connection_history import connected_user

hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=1)
DUMMY = hasher.hash(secrets.token_urlsafe(24))
# Browsers cap cookie Max-Age at 400 days; activity renews both the cookie and vence_en.
SESSION_DAYS = 400


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def csrf_for(token):
    return hmac.new(token.encode(), b"lab-lc-csrf-v3", hashlib.sha256).hexdigest()


def token_from(req):
    cookie = SimpleCookie()
    try:
        cookie.load(req.headers.get("cookie", ""))
        return cookie[settings()["cookie"]].value
    except (KeyError, ValueError):
        raise AppError(401, "Inicia sesión para continuar.") from None


def origin_check(req):
    if req.headers.get("origin") != settings()["origin"]:
        raise AppError(403, "Origen no permitido.")


def public_user(user):
    return {
        key: user.get(key)
        for key in (
            "id",
            "name",
            "email",
            "roles",
            "organization_id",
            "organization_name",
            "tax_id",
            "job_title",
            "phone",
            "is_internal",
            "must_change_password",
        )
    }


def require_role(user, *roles):
    if not set(user["roles"]).intersection(roles):
        raise AppError(403, "No tienes permiso para esta operación.")


def is_staff(user):
    """Laboratory staff, who may read internal notes. The commercial role is not part of it."""
    return bool(set(user["roles"]).intersection({"ADMIN", "MANAGER", "TECH"}))


def global_reader(user):
    return bool(set(user["roles"]).intersection({"ADMIN", "MANAGER", "QUOTER"}))


def laboratory_user(user):
    """Laboratory screens ignore the commercial role, so it never widens a technician's own scope."""
    return {**user, "roles": [role for role in user["roles"] if role != "QUOTER"]}


def technical_only(user):
    return "TECH" in user["roles"] and not global_reader(user)


# Request alias r; scope parameters are always supplied by the authenticated server.
REQUEST_SCOPE = "(r.estado_solicitud<>'DRAFT' OR r.creado_por=:u) AND\n(:global OR (:client AND r.creado_por=:u)\n OR (:tech AND EXISTS(SELECT 1 FROM muestras sx JOIN ensayos_muestra ax ON ax.muestra_id=sx.id\n WHERE sx.solicitud_id=r.id AND ax.tecnico_id=:u)))"
SAMPLE_SCOPE = (
    "(:all_samples OR EXISTS(SELECT 1 FROM ensayos_muestra ax WHERE ax.muestra_id=s.id AND ax.tecnico_id=:u))"
)


def scope_params(user):
    return {
        "u": user["id"],
        "global": global_reader(user),
        "client": "CLIENT" in user["roles"],
        "tech": "TECH" in user["roles"],
        "all_samples": not technical_only(user),
    }


def client_request(user, request):
    return "CLIENT" in user["roles"] and request["created_by"] == user["id"]


def laboratory_access(db, user, rid, version=None):
    require_role(user, "MANAGER", "TECH")
    request = request_access(db, user, rid, version)
    if "MANAGER" not in user["roles"] and not one(
        db,
        "SELECT 1 FROM ensayos_muestra a JOIN muestras s ON s.id=a.muestra_id WHERE s.solicitud_id=:r AND a.tecnico_id=:u",
        r=rid,
        u=user["id"],
    ):
        raise AppError(404, "Solicitud no encontrada.")
    return request


def session(db, req, *, track_activity=True, allow_temporary=False):
    token = token_from(req)
    user = one(
        db,
        "SELECT u.*,o.nombre organization_name,o.identificacion_tributaria,coalesce(o.es_interna,false) es_interna,s.vence_en,s.ultimo_acceso FROM sesiones s JOIN usuarios u ON u.id=s.usuario_id LEFT JOIN empresas o ON o.id=u.empresa_id\n        WHERE s.hash_token=:hash AND u.activo FOR SHARE OF u",
        hash=digest(token),
    )
    now = datetime.now(timezone.utc)
    # Sessions end only on logout or revocation; vence_en is a sliding technical limit.
    if not user or user["expires_at"] <= now:
        raise AppError(401, "La sesión ha caducado.")
    if req.method not in ("GET", "HEAD"):
        origin_check(req)
        if not hmac.compare_digest(req.headers.get("x-csrf-token", ""), csrf_for(token)):
            raise AppError(403, "Protección CSRF: recarga la página.")
    rate_limit(f"api:{user['id']}", maximum=120, minutes=1)
    if user["must_change_password"] and not allow_temporary:
        raise AppError(403, "Elige tu propia contraseña para continuar.")
    # Renewal needs minute precision only: skip the row write while the last mark is recent.
    if (now - user["last_seen"]).total_seconds() >= 60:
        execute(
            db,
            "UPDATE sesiones SET ultimo_acceso=now(),vence_en=now()+make_interval(days=>:days) WHERE hash_token=:hash",
            hash=digest(token),
            days=SESSION_DAYS,
        )
    if track_activity:
        connected_user.set(user["id"])
    return user


def request_access(db, user, rid, version=None, allow_closed=False):
    request = one(
        db, "SELECT * FROM solicitudes WHERE id=:id" + (" FOR UPDATE" if version is not None else ""), id=rid
    )
    if not request:
        raise AppError(404, "Solicitud no encontrada.")
    if version is not None:
        require_role(user, "CLIENT", "MANAGER", "TECH", "QUOTER")
    access_user = (
        {**user, "roles": [r for r in user["roles"] if r != "ADMIN"]} if version is not None else user
    )
    if not one(
        db,
        "SELECT 1 FROM solicitudes r WHERE r.id=:id AND " + REQUEST_SCOPE,
        id=rid,
        **scope_params(access_user),
    ):
        raise AppError(404, "Solicitud no encontrada.")
    if version is not None:
        if request["version"] != version:
            raise AppError(409, "La solicitud cambió. Recarga antes de guardar.")
        if request["request_status"] == "CANCELLED":
            raise AppError(409, "La solicitud está cancelada.")
        if request["request_status"] == "CLOSED" and not allow_closed:
            raise AppError(409, "La solicitud está cerrada.")
    return request


def rate_limit(key, maximum=10, minutes=15):
    # Conexión separada en autocommit: un intento fallido también consume el límite y el
    # upsert atómico de una sola sentencia evita las idas y vueltas de BEGIN/COMMIT.
    with limiter_engine().connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        hit = one(
            conn,
            """INSERT INTO limites_intentos(clave_limite) VALUES(:key)
            ON CONFLICT(clave_limite) DO UPDATE SET
            numero_intentos=CASE WHEN limites_intentos.inicio_ventana<=now()-make_interval(mins=>:mins)
                THEN 1 ELSE least(limites_intentos.numero_intentos+1,:cap) END,
            inicio_ventana=CASE WHEN limites_intentos.inicio_ventana<=now()-make_interval(mins=>:mins)
                THEN now() ELSE limites_intentos.inicio_ventana END
            RETURNING numero_intentos,
                extract(epoch FROM inicio_ventana+make_interval(mins=>:mins)-now()) retry_after""",
            key=digest(key),
            mins=minutes,
            cap=maximum + 1,
        )
    if hit["count"] > maximum:
        raise AppError(
            429,
            "Demasiadas solicitudes. Intenta nuevamente en unos momentos.",
            {"Retry-After": str(max(1, ceil(hit["retry_after"])))},
        )


def verify_password(encoded, password):
    try:
        return hasher.verify(encoded if encoded.startswith("$argon2") else DUMMY, password)
    except (VerificationError, InvalidHashError):
        return False


def cookie_header(token, clear=False):
    value = f"{settings()['cookie']}={token}; Path=/; HttpOnly; SameSite=Lax"
    value += "; Max-Age=0" if clear else f"; Max-Age={SESSION_DAYS * 86400}"
    return value + ("; Secure" if settings()["production"] else "")


def new_session(db, user):
    token = secrets.token_urlsafe(32)
    execute(
        db,
        "INSERT INTO sesiones(hash_token,usuario_id,vence_en)\n        VALUES(:hash,:uid,now()+make_interval(days=>:days))",
        hash=digest(token),
        uid=user["id"],
        days=SESSION_DAYS,
    )
    return {"user": public_user(user), "csrf": csrf_for(token)}, cookie_header(token)


def maintenance(db):
    execute(
        db,
        "DELETE FROM sesiones WHERE hash_token IN\n        (SELECT hash_token FROM sesiones WHERE vence_en<now() LIMIT 100)",
    )
    execute(
        db,
        "DELETE FROM limites_intentos WHERE clave_limite IN\n        (SELECT clave_limite FROM limites_intentos WHERE inicio_ventana<now()-interval '1 day' LIMIT 100)",
    )
