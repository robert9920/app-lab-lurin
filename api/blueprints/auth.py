import azure.functions as func

from database import execute, one
from errors import AppError
from http_helpers import body, endpoint, json_response
from security import (
    DUMMY,
    cookie_header,
    csrf_for,
    digest,
    hasher,
    maintenance,
    new_session,
    origin_check,
    public_user,
    rate_limit,
    session,
    token_from,
    verify_password,
)
from services.common import audit
from services.connection_history import connected_user
from validation import Login, OwnPassword

bp = func.Blueprint()


@bp.route(route="auth/login", methods=["POST"])
@endpoint
def login(db, req):
    origin_check(req)
    data = body(req, Login)
    rate_limit("login:" + str(data.email).lower())
    user = one(
        db,
        "SELECT u.*,o.nombre organization_name,o.identificacion_tributaria,coalesce(o.es_interna,false) es_interna FROM usuarios u LEFT JOIN empresas o ON o.id=u.empresa_id WHERE u.correo=:email FOR UPDATE OF u",
        email=str(data.email).lower(),
    )
    valid = verify_password(user["password_hash"] if user else DUMMY, data.password)
    if not user or not valid or not user["active"]:
        raise AppError(401, "Correo o contraseña incorrectos.")
    payload, cookie = new_session(db, user)
    maintenance(db)
    audit(db, user, "Inicio de sesión")
    connected_user.set(user["id"])
    return json_response(payload, headers={"Set-Cookie": cookie})


@bp.route(route="session", methods=["GET"])
@endpoint
def current_session(db, req):
    user = session(db, req, track_activity=False, allow_temporary=True)
    token = token_from(req)
    # Renew the persistent cookie each time the application loads.
    return json_response(
        {"user": public_user(user), "csrf": csrf_for(token)}, headers={"Set-Cookie": cookie_header(token)}
    )


@bp.route(route="auth/logout", methods=["POST"])
@endpoint
def logout(db, req):
    user = session(db, req, track_activity=False, allow_temporary=True)
    execute(db, "DELETE FROM sesiones WHERE hash_token=:hash", hash=digest(token_from(req)))
    audit(db, user, "Cierre de sesión")
    return json_response({"ok": True}, headers={"Set-Cookie": cookie_header("", clear=True)})


@bp.route(route="auth/password", methods=["POST"])
@endpoint
def choose_password(db, req):
    """Replace the temporary password assigned by the administrator with the user's own."""
    user = session(db, req, allow_temporary=True)
    rate_limit(f"password:{user['id']}")
    data = body(req, OwnPassword)
    current = one(db, "SELECT * FROM usuarios WHERE id=:id FOR UPDATE", id=user["id"])
    if not current["must_change_password"]:
        raise AppError(409, "Tu contraseña ya fue actualizada. Si la olvidaste, contacta al administrador.")
    if verify_password(current["password_hash"], data.password):
        raise AppError(400, "Elige una contraseña distinta de la temporal.")
    execute(
        db,
        "UPDATE usuarios SET hash_contrasena=:hash,cambiar_contrasena=false WHERE id=:id",
        hash=hasher.hash(data.password),
        id=user["id"],
    )
    token = token_from(req)
    execute(
        db,
        "DELETE FROM sesiones WHERE usuario_id=:id AND hash_token<>:hash",
        id=user["id"],
        hash=digest(token),
    )
    audit(db, user, "Contraseña elegida por el usuario")
    return {"user": public_user({**user, "must_change_password": False}), "csrf": csrf_for(token)}
