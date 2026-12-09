from contextvars import ContextVar

from database import execute

connected_user = ContextVar("connected_user", default=None)


def record_connection(db):
    user_id = connected_user.get()
    if user_id is None:
        return
    execute(
        db,
        """INSERT INTO conexiones_usuarios(usuario_id,ultima_conexion_en)
        VALUES(:id,clock_timestamp())
        ON CONFLICT(usuario_id) DO UPDATE
        SET ultima_conexion_en=greatest(conexiones_usuarios.ultima_conexion_en,excluded.ultima_conexion_en)""",
        id=user_id,
    )
