import functools
import json
import logging
from datetime import date, time
from decimal import Decimal
from time import perf_counter
from uuid import UUID

import azure.functions as func
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from database import db_elapsed, engine
from errors import AppError
from services import post_commit
from services.connection_history import connected_user, record_connection


def encode(value):
    if isinstance(value, (UUID, date, time, Decimal)):
        return str(value) if not isinstance(value, (date, time)) else value.isoformat()
    raise TypeError(type(value).__name__)


def json_response(data, status=200, headers=None):
    return func.HttpResponse(
        json.dumps(data, default=encode, ensure_ascii=False),
        status_code=status,
        mimetype="application/json",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", **(headers or {})},
    )


def body(req, model):
    if req.headers.get("content-type", "").split(";")[0] != "application/json":
        raise AppError(415, "Se requiere application/json.")
    if len(req.get_body()) > 262144:
        raise AppError(413, "Formulario demasiado grande.")
    try:
        return model.model_validate_json(req.get_body())
    except ValidationError as error:
        labels = {
            "name": "Nombre",
            "organization_id": "Empresa",
            "code": "Código",
            "location": "Ubicación",
            "description": "Descripción de la muestra",
            "applicant_company": "Empresa solicitante",
            "applicant_tax_id": "RUC",
            "applicant_contacts": "Contacto(s)",
            "applicant_position": "Cargo",
            "applicant_email": "Correo electrónico",
            "applicant_phone": "Teléfono",
            "custody_reference": "N.º de solicitud o cadena de custodia del cliente",
            "dispatch_date": "Fecha de envío",
            "sender_name": "Personal responsable del envío",
            "sender_phone": "Teléfono del responsable",
            "sender_email": "Correo del responsable",
            "shipping_method": "Medio de envío o guía",
            "email": "Correo",
            "password": "Contraseña",
            "roles": "Roles",
            "project_id": "Proyecto",
            "phone": "Teléfono",
            "district": "Distrito",
            "province": "Provincia",
            "department": "Departamento",
            "easting": "Coordenadas Este",
            "northing": "Coordenadas Norte",
            "weight": "Peso (máximo un decimal)",
            "received_weight": "Peso recibido (máximo un decimal)",
            "price": "Precio USD (máximo dos decimales)",
            "job_title": "Cargo",
            "min_days": "Plazo mínimo",
            "max_days": "Plazo máximo",
            "reference_mass_kg": "Masa de referencia",
            "floor_price": "Precio piso",
            "service_code": "Código de servicio",
            "prefijo": "Prefijo del correlativo",
            "ultimo_correlativo": "Último correlativo",
            "issue_date": "Fecha de emisión",
            "mass_per_sample": "Masa mínima seca por muestra",
            "sample_count": "N° de muestras",
            "declared_days": "Plazo declarado",
            "discount": "Descuento",
            "supplier_cost": "Costo del proveedor",
            "quantity": "Cantidad",
            "lines": "Partidas",
            "samples": "Muestras y ensayos",
            "codigo_ot": "OT",
        }
        messages = []
        for issue in error.errors(include_input=False, include_context=False, include_url=False):
            key = issue["loc"][-1] if issue["loc"] else None
            label = labels.get(key, "Formulario")
            if (
                issue["loc"]
                and issue["loc"][0] == "samples"
                and len(issue["loc"]) > 1
                and isinstance(issue["loc"][1], int)
            ):
                label = f"Muestra {issue['loc'][1] + 1} · {label}"
            if issue["type"] == "extra_forbidden":
                message = "Formulario: contiene campos no permitidos; recarga la página."
            else:
                message = f"{label}: revisa el valor y los requisitos del campo."
            if message not in messages:
                messages.append(message)
        raise AppError(400, " ".join(messages)) from None
    except ValueError:
        raise AppError(400, "Revisa los campos: valores inválidos, faltantes o inesperados.") from None


def uid(value):
    try:
        return UUID(value)
    except (ValueError, TypeError):
        raise AppError(400, "Identificador inválido.") from None


def endpoint(fn):
    @functools.wraps(fn)
    def wrapped(req):
        started = perf_counter()
        measure = fn.__name__ == "requests" and req.method == "GET"
        token = db_elapsed.set(0.0) if measure else None
        connection_token = connected_user.set(None)
        pending_token = post_commit.begin()
        committed = False
        try:
            with engine().begin() as db:
                result = fn(db, req)
                response = result if isinstance(result, func.HttpResponse) else json_response(result)
                if 200 <= response.status_code < 300:
                    record_connection(db)
            committed = True
            if measure:
                response.headers["Server-Timing"] = (
                    f"sql;dur={db_elapsed.get() * 1000:.1f}, function;dur={(perf_counter() - started) * 1000:.1f}"
                )
            return response
        except AppError as e:
            return json_response({"error": e.message}, e.status, e.headers)
        except IntegrityError:
            return json_response({"error": "Conflicto de datos. Revisa duplicados y relaciones."}, 409)
        except Exception as error:
            logging.getLogger(__name__).error("Unhandled request failure: %s", type(error).__name__)
            return json_response({"error": "No se pudo completar la operación."}, 500)

        finally:
            post_commit.finish(pending_token, committed)
            connected_user.reset(connection_token)
            if token is not None:
                db_elapsed.reset(token)

    # functools.wraps sets __wrapped__, which inspect.signature() follows by
    # default. The Azure Functions worker uses inspect.signature() to index
    # bindings, so without this it would see fn's (db, req) signature instead
    # of wrapped's actual (req) signature and reject the extra "db" param.
    del wrapped.__wrapped__
    return wrapped
