"""Exporta contratos, diccionario y ERD desde el esquema 16 instalado (solo lectura)."""

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
local = ROOT / "api/local.settings.json"
if local.exists():
    for key, value in json.loads(local.read_text(encoding="utf-8-sig"))[
        "Values"
    ].items():
        os.environ.setdefault(key, value)
# La configuración y la ruta de la API deben cargarse antes de sus módulos.
import validation as v  # noqa: E402
from database import engine, rows  # noqa: E402
from function_app import app  # noqa: E402
from quote_validation import QuoteInput, QuoteIssue, QuoteRules  # noqa: E402
from schema_names import FIELD_NAMES, TABLE_NAMES  # noqa: E402
from blueprints.documents import REPORT_SORTS  # noqa: E402
from blueprints.laboratory import REQUEST_SORTS, WORK_SORTS  # noqa: E402
from blueprints.quotes import QUOTE_SORTS  # noqa: E402

SORTS = {
    "requests": REQUEST_SORTS,
    "work": WORK_SORTS,
    "reports": REPORT_SORTS,
    "quotes": QUOTE_SORTS,
}

PURPOSE = {
    "organizations": "Empresas propietarias de los proyectos.",
    "users": "Identidad y acceso. Los roles se acumulan; la empresa no sustituye la asignación a proyectos.",
    "projects": "Proyectos de ingeniería que agrupan las solicitudes.",
    "project_members": "Acceso explícito de cada cliente a proyectos de su empresa.",
    "assay_catalog": "Tipos de ensayo y referencias de método editables.",
    "requests": "Solicitud y estado general; unidad de bloqueo y control de concurrencia.",
    "samples": "Una identidad de muestra desde la declaración hasta la recepción. Conserva la última recepción; activity conserva las correcciones.",
    "sample_assays": "Una fila por pareja muestra–tipo de ensayo. Es la unidad contada en el dashboard.",
    "reports": "Versiones inmutables de los PDF. Cada fila conserva un archivo distinto, visible inmediatamente.",
    "activity": "Historial inmutable y comentarios. Los eventos de cuenta pueden no pertenecer a una solicitud.",
    "sessions": "Sesiones opacas revocables. El token original solo vive en la cookie del navegador.",
    "rate_limits": "Contador compartido entre instancias para los intentos de acceso.",
    "schema_migrations": "Versiones del esquema instaladas. Esta base nueva comienza en la versión 2.",
}
MEANINGS = {
    "id": "Identificador interno del registro; no acredita acceso.",
    "name": "Nombre visible.",
    "tax_id": "Identificación tributaria; única si se informa.",
    "active": "Registro habilitado. En usuarios, false impide el acceso.",
    "organization_id": "Empresa a la que pertenece el registro.",
    "email": "Correo de acceso, único y guardado en minúsculas; no se utiliza para enviar mensajes.",
    "password_hash": "Hash Argon2id con salt y parámetros incluidos. No contiene contraseña recuperable y nunca se devuelve al navegador.",
    "roles": "Roles acumulables ADMIN, MANAGER, TECH y CLIENT. Debe existir al menos uno.",
    "created_at": "Instante de creación, almacenado con zona horaria.",
    "code": "Código visible único.",
    "location": "Ubicación del proyecto.",
    "user_id": "Usuario al que pertenece el acceso o la sesión.",
    "project_id": "Proyecto propietario o asignado.",
    "method": "Referencia del método, pendiente de validación por el laboratorio antes de usarla.",
    "category": "Grupo del ensayo para organizar el catálogo.",
    "created_by": "Usuario que creó la solicitud.",
    "title": "Nombre o propósito del servicio solicitado.",
    "status": "Estado general: DRAFT, SUBMITTED, OBSERVED, APPROVED, REJECTED o CLOSED.",
    "notes": "Observaciones del registro.",
    "target_date": "Fecha objetivo solicitada; no sustituye el fin previsto de cada ensayo.",
    "version": "Número de versión.",
    "updated_at": "Instante del último cambio de la solicitud o cualquiera de sus elementos.",
    "request_id": "Solicitud propietaria; determina el proyecto autorizado.",
    "client_code": "Código declarado por el cliente, único dentro de la solicitud y la calicata o sondaje.",
    "borehole": "Calicata, sondaje o punto de extracción.",
    "material": "Descripción del material, por ejemplo suelo, relave o mezcla.",
    "depth_from": "Profundidad inicial en metros; puede desconocerse.",
    "depth_to": "Profundidad final en metros; no menor que la inicial.",
    "quantity": "Cantidad declarada, positiva; NULL significa desconocida.",
    "unit": "Unidad común para cantidad declarada y cantidad recibida.",
    "received_at": "Fecha y hora efectivas de la última recepción; NULL si no llegó.",
    "received_by": "Persona del laboratorio que registró la recepción actual.",
    "transport": "Transporte, vehículo o persona que entregó la muestra.",
    "received_quantity": "Cantidad recibida en la unidad de la muestra. Es un valor actual, no se suma automáticamente al corregir.",
    "condition": "NOT_RECEIVED, OK, OBSERVED, DAMAGED o INSUFFICIENT. Solo OK permite iniciar, retomar y completar ensayos.",
    "reception_notes": "Observación visible de recepción; obligatoria si la condición recibida no es OK.",
    "sample_id": "Muestra sobre la que se solicita y ejecuta el ensayo.",
    "review_status": "PENDING, APPROVED o REJECTED. Decisión de revisión separada de la ejecución; nuevos ensayos comienzan PENDING. Motivo, fecha y responsable se conservan en actividad.",
    "assay_id": "Tipo de ensayo del catálogo; no se repite para la misma muestra.",
    "technician_id": "Responsable asignado; usuario activo TECH o MANAGER al asignar.",
    "state": "PENDING, RUNNING, OBSERVED, COMPLETED o CANCELLED.",
    "planned_start": "Fecha prevista de inicio, opcional.",
    "planned_end": "Fecha prevista final, opcional; determina si el ensayo abierto está vencido.",
    "started_at": "Primer inicio real; se conserva al retomar un ensayo observado.",
    "completed_at": "Instante de finalización real.",
    "storage_key": "Clave privada del archivo en Blob o en UPLOAD_DIR; nunca es una URL pública.",
    "sha256": "Resumen SHA-256 del contenido para comprobación de integridad.",
    "bytes": "Tamaño del PDF en bytes, entre 1 y 20 MiB.",
    "uploaded_by": "Usuario del laboratorio que subió el informe.",
    "actor_id": "Usuario responsable del evento; puede ser NULL en un evento del sistema.",
    "kind": "EVENT para cambios y COMMENT para comentarios.",
    "message": "Descripción del cambio, motivo o texto del comentario.",
    "detail": "Datos estructurados del cambio, por ejemplo valores anteriores y posteriores; solo se muestran al personal interno.",
    "internal": "true restringe el evento al personal interno. false permite verlo a los clientes del proyecto.",
    "token_hash": "SHA-256 del token opaco de sesión; clave primaria, no utilizable como cookie.",
    "last_seen": "Último acceso autenticado; se actualiza como máximo una vez por minuto y renueva la sesión.",
    "expires_at": "Límite técnico de 400 días que se renueva con la actividad; la sesión termina al cerrar sesión o al revocarse.",
    "key": "SHA-256 de la clave del límite (actualmente correo normalizado para login); no guarda la contraseña.",
    "count": "Intentos consumidos en la ventana vigente.",
    "window_start": "Inicio de la ventana del límite; se renueva al vencer.",
    "applied_at": "Instante de instalación de la versión del esquema.",
}
OVERRIDES = {
    (
        "requests",
        "version",
    ): "Contador de concurrencia del agregado: aumenta con cambios de muestras, ensayos, comentarios, informes o estado.",
    (
        "reports",
        "version",
    ): "Correlativo de carga dentro de la solicitud; se obtiene con la solicitud bloqueada y no sobrescribe versiones anteriores.",
    (
        "schema_migrations",
        "version",
    ): "Versión instalada del esquema; clave primaria. La instalación actual inserta 2.",
    (
        "activity",
        "id",
    ): "Identidad bigint generada por PostgreSQL; orden estable del historial.",
    (
        "sample_assays",
        "notes",
    ): "Último motivo o nota técnica interna. El historial conserva los cambios anteriores.",
    (
        "samples",
        "notes",
    ): "Observaciones declaradas por el cliente; describe aquí los componentes de una mezcla.",
    (
        "requests",
        "code",
    ): "Correlativo visible SOL-26-00000001, consecutivo dentro de cada año de Lima. Los códigos anteriores a la versión 16 se conservan.",
    ("reports", "name"): "Nombre seguro generado por el servidor, Informe-N.pdf.",
}


PURPOSE = {
    TABLE_NAMES.get(k, k): value.replace("activity", "actividad").replace(
        "versión 2", "versión 3"
    )
    for k, value in PURPOSE.items()
}
MEANINGS = {FIELD_NAMES.get(k, k): value for k, value in MEANINGS.items()}
MEANINGS.update(
    {
        "codigo_recepcion": "Código manual normalizado en mayúsculas, compartido por muestras recibidas juntas; obligatorio al recibir.",
        "codigo_laboratorio": "Código manual normalizado en mayúsculas y único en el laboratorio; obligatorio al recibir.",
        "detalle": "Auditoría estructurada inmutable. No se devuelve el JSON al navegador; se proyectan descripciones legibles y autorizadas.",
    }
)
OVERRIDES = {
    (TABLE_NAMES.get(t, t), FIELD_NAMES.get(c, c)): value.replace(
        "inserta 2", "inserta 3"
    ).replace("request_number", "numero_solicitud")
    for (t, c), value in OVERRIDES.items()
}


# Esquema 6; diccionario físico en español, sin asignaciones a proyectos.
for obsolete in ("projects", "project_members", "proyectos", "miembros_proyecto"):
    PURPOSE.pop(obsolete, None)
PURPOSE.update(
    {
        "empresas": "Empresas de los solicitantes; como máximo una es interna.",
        "usuarios": "Identidad, contacto, empresa y roles de acceso; no existen asignaciones a proyectos.",
        "solicitudes": "Solicitud del autor; empresa conservada y código externo de proyecto sin FK entre bases.",
        "migraciones_esquema": "Versiones instaladas, independientes del nombre de la base. El esquema actual es 16.",
        "reglas_cotizacion": "Configuración comercial y último correlativo de las cotizaciones.",
        "cotizaciones": "Serie numerada, directa o vinculada a una solicitud, con revisiones correlativas.",
        "revisiones_cotizacion": "Emisiones con cálculo, condiciones y referencia al PDF privado. No se eliminan; solo la última revisión de cada cotización puede editarse, y su PDF se reemplaza.",
        "catalogo_ensayos": "Catálogo editable; precio vigente en USD para estimaciones económicas, sin registrar pagos.",
    }
)
MEANINGS.update(
    {
        "es_interna": "Designa la única empresa interna; sus clientes seleccionan proyectos de AppControlHH.",
        "num_telefono": "Teléfono opcional como texto, permite prefijo internacional.",
        "cargo": "Cargo opcional del usuario para completar la cabecera de cotizaciones vinculadas.",
        "dias_minimos": "Plazo mínimo de referencia del tarifario, en días hábiles.",
        "dias_maximos": "Plazo máximo hábil del tarifario. Participa en el plazo sugerido.",
        "masa_referencia_kg": "Masa orientativa del ensayo en kg para material menor de 1 pulgada.",
        "precio_piso": "Umbral opcional en USD para solicitar confirmación y motivo.",
        "codigo_servicio": "Código SER opcional para clasificar comercialmente un servicio existente.",
        "igv": "Tasa de IGV como fracción del subtotal sin impuesto.",
        "vigencia_dias": "Días calendario que se suman a la fecha de emisión.",
        "anticipo": "Anticipo como fracción del importe pactado.",
        "pago_dias": "Días calendario para pagar el saldo.",
        "custodia_dias": "Días calendario de custodia desde el informe.",
        "descuento_maximo": "Fracción máxima de descuento sin confirmación excepcional.",
        "dias_muestra_adicional": "Días hábiles que se suman por muestra posterior a la primera.",
        "margen_externo": "Recargo sobre el costo del proveedor de una partida EXT.",
        "muestras_preparacion": "Muestras por unidad de preparación para sugerir cantidad de SER-002.",
        "muestras_eliminacion": "Muestras por unidad de eliminación para sugerir cantidad de SER-004.",
        "prefijo": "Prefijo del número comercial.",
        "ultimo_correlativo": "Último número emitido con el prefijo seleccionado; se protege con bloqueo.",
        "numeracion_confirmada": "Sin uso: la emisión ya no exige confirmar la numeración. Se conserva por compatibilidad del esquema 13.",
        "version_tarifario": "Referencia editable a la versión comercial del tarifario.",
        "actualizado_por": "Usuario que guardó la configuración.",
        "correlativo": "Número consecutivo al emitir la primera revisión.",
        "cotizacion_id": "Serie a la que pertenece esta emisión.",
        "revision": "Número de revisión emitida dentro de la serie.",
        "clave_idempotencia": "Identificador único para recuperar una emisión ya registrada tras un reintento.",
        "huella_peticion": "Huella del contenido para impedir reutilizar una clave con otros datos.",
        "datos": "Cabecera, partidas, cálculo, reglas aplicadas, emisor y excepción en la fecha de emisión.",
        "emitido_por": "Cuenta autenticada responsable de la emisión.",
        "proyecto_id": "Código de AppControlHH para solicitudes internas; EXTERNO para nuevas solicitudes externas. No es UUID ni FK.",
        "distrito": "Distrito de procedencia. Obligatorio en API al crear/editar; NULL permitido en registros históricos migrados.",
        "provincia": "Provincia de procedencia. Obligatoria en API al crear/editar; NULL permitido en históricos.",
        "departamento": "Departamento de procedencia. Obligatorio en API al crear/editar; NULL permitido en históricos.",
        "coordenada_este": "Coordenada este opcional. NULL si se desconoce; no se convierte ni se presume sistema de referencia.",
        "coordenada_norte": "Coordenada norte opcional. NULL si se desconoce; no se convierte ni se presume sistema de referencia.",
        "codigo_ot": "OT manual normalizada en mayúsculas. Jefatura requiere al menos una muestra recibida para registrarla; correcciones con motivo.",
        "cantidad": "Cantidad declarada de recipientes enteros positivos; NULL significa desconocida.",
        "cantidad_recibida": "Cantidad actual de recipientes recibidos, enteros positivos y opcionales; no se acumula al corregir.",
        "peso": "Peso declarado en kg, positivo, finito, opcional y con máximo un decimal; se rechaza precisión incompatible sin redondear.",
        "peso_recibido": "Peso real recibido en kg, positivo, finito, opcional y con máximo un decimal; separado del declarado.",
        "precio": "Precio vigente del ensayo en USD, obligatorio, finito, positivo y con máximo dos decimales; no es un precio histórico ni un pago.",
        "fecha_estimada_arribo": "Fecha estimada de llegada de las muestras; opcional e independiente de la fecha objetivo de resultados.",
        "fecha_objetivo": "Fecha objetivo de entrega de resultados, opcional; no sustituye el fin previsto de cada ensayo.",
        "profundidad_inicial": "Profundidad inicial en metros, opcional, no negativa; precisión almacenada conservada, visualización con dos decimales.",
        "profundidad_final": "Profundidad final en metros, opcional y no menor que la inicial; precisión almacenada conservada, visualización con dos decimales.",
        "estado_solicitud": "DRAFT, WAITING_ASSAYS, SUBMITTED, OBSERVED, APPROVED, REJECTED o CLOSED.",
        "interno": "true restringe el evento al personal autorizado; false permite verlo al autor de la solicitud.",
    }
)
OVERRIDES[("solicitudes", "empresa_id")] = (
    "Empresa conservada al crear la solicitud, independiente de cambios posteriores en el usuario. FK empresas.id."
)
OVERRIDES[("migraciones_esquema", "version")] = (
    "Versión instalada, PK. Instalación limpia: 16. Las migraciones conservan también las versiones previas."
)
OVERRIDES[("reglas_cotizacion", "id")] = (
    "Clave booleana verdadera que garantiza una sola fila de reglas."
)
OVERRIDES[("cotizaciones", "solicitud_id")] = (
    "Solicitud de origen, única por serie. NULL si es directa."
)
OVERRIDES[("cotizaciones", "codigo")] = (
    "Número comercial único formado por el prefijo y el correlativo."
)


MEANINGS["estado_general"] = (
    "Estado general físico CREATED/CANCELLED/CLOSED. Si estado_solicitud=DRAFT, la interfaz y el filtro muestran Borrador; no se almacena un estado duplicado."
)
OVERRIDES[("solicitudes", "estado_solicitud")] = (
    "Etapa interna de envío/revisión que conserva privacidad de borradores y permisos. No es el filtro visible Estado Solicitud."
)
OVERRIDES[("solicitudes", "proyecto_id")] = (
    "Código AppControlHH o EXTERNO; NULL solo para borrador interno aún sin proyecto. Obligatorio al enviar una solicitud interna. Sin FK."
)
OVERRIDES[("muestras", "codigo_cliente")] = (
    "Código declarado por el cliente, único por solicitud y calicata o sondaje cuando está informado. NULL admite filas parciales de borrador; obligatorio antes del envío."
)
OVERRIDES[("muestras", "material")] = (
    "Tipo de muestra declarado. NULL solo en borradores incompletos; obligatorio antes del envío. El formulario no inventa un tipo."
)
OVERRIDES[("ensayos_muestra", "observaciones")] = (
    "Último motivo o nota operativa. La API proyecta solo motivos de observar/cancelar al cliente desde actividad; otras notas internas siguen restringidas."
)


PURPOSE["conexiones_usuarios"] = "Última conexión persistente por usuario, visible en Administración."
PURPOSE["borradores_eliminados"] = "Registro mínimo del retiro y estado de limpieza de fotos."
OVERRIDES.update({
    ("conexiones_usuarios", "usuario_id"): "Cuenta a la que pertenece el dato de conexión.",
    ("conexiones_usuarios", "ultima_conexion_en"): "Instante de la última consulta, acción o autenticación completada.",
    ("borradores_eliminados", "id"): "UUID retirado que se conserva para impedir la recreación del borrador.",
    ("borradores_eliminados", "autor_id"): "Autor que podía retirar el borrador.",
    ("borradores_eliminados", "eliminado_en"): "Fecha de eliminación del borrador en PostgreSQL.",
    ("borradores_eliminados", "fotos_pendientes"): "La carpeta de fotos todavía debe limpiarse.",
    ("borradores_eliminados", "ultimo_intento_en"): "Fecha del último intento de limpieza. NULL indica un retiro aún sin procesar.",
})
PURPOSE["fotos"]="Fotografías privadas de una solicitud o una operación de recepción."
MEANINGS.update({"fecha_muestreo":"Fecha local de muestreo en Lima.", "hora_muestreo":"Hora local opcional, requiere fecha.",
    "posicion":"Orden de declaración de la muestra.", "columnas_ensayos":"UUID de ensayos en el orden de columnas elegido, incluso sin marcas.",
    "operacion":"UUID del registro de recepción. NULL para la declaración.", "alcance":"Muestras representadas por la foto.",
    "formato":"Tipo MIME verificado de la imagen."})

PURPOSE["cadenas_custodia"] = "Respaldo opcional de la cadena declarada, separado de las fotos del material."
MEANINGS.update({
    "empresa_solicitante": "Razón social declarada para el servicio. No cambia la empresa vinculada.",
    "ruc_solicitante": "RUC declarado en la cadena de custodia.",
    "contactos_solicitante": "Persona o personas de contacto declaradas.",
    "cargo_solicitante": "Cargo opcional de contacto.",
    "correo_solicitante": "Correo de contacto del servicio.",
    "telefono_solicitante": "Teléfono o teléfonos de contacto.",
    "referencia_cadena": "Número del cliente, independiente del correlativo SOL.",
    "fecha_envio": "Fecha de despacho declarada por el cliente, distinta del envío digital y del arribo.",
    "responsable_envio": "Persona responsable del despacho.",
    "telefono_envio": "Teléfono del responsable del despacho.",
    "correo_envio": "Correo opcional del responsable del despacho.",
    "medio_envio": "Medio de envío o guía opcional.",
    "nombre_proyecto": "Nombre de AppControlHH al seleccionar el código. Puede faltar en datos anteriores.",
    "descripcion_muestra": "Descripción física declarada de la muestra."
})
OVERRIDES.update({
    ("cadenas_custodia","solicitud_id"):"Una cadena vigente por solicitud. Se elimina junto con el borrador.",
    ("cadenas_custodia","id"):"Identificador único del archivo privado. Cambia con cada reemplazo.",
    ("cadenas_custodia","formato"):"Tipo validado del archivo (PDF, JPEG, PNG o WebP).",
    ("cadenas_custodia","autor_id"):"Cuenta autenticada que adjuntó el archivo.",
    ("cadenas_custodia","creado_en"):"Instante de carga de la copia actual.",
    ("muestras","observaciones"):"Observaciones de campo del cliente. Conserva los comentarios anteriores.",
})


PURPOSE["numeracion_solicitudes"] = "Último número de solicitud usado en cada año. siguiente_codigo_solicitud lo incrementa."
PURPOSE["decisiones_cotizacion"] = "Respuesta del cliente a una revisión vinculada a una solicitud. Una por revisión, inmutable."
MEANINGS.update({
    "cambiar_contrasena": "true mientras la contraseña sea la temporal que asignó el administrador. Solo permite elegir una propia.",
    "revision_aprobada_id": "Revisión de cotización que el cliente aprobó con este ensayo. Habilita su inicio.",
    "cotizacion_exenta": "true solo en ensayos aprobados antes de la versión 16, que se inician sin cotización.",
})
OVERRIDES.update({
    ("numeracion_solicitudes", "anio"): "Año en America/Lima.",
    ("numeracion_solicitudes", "ultimo"): "Último número asignado en ese año. El siguiente año empieza en 1.",
    ("decisiones_cotizacion", "revision_id"): "Revisión decidida. Desde ese momento ya no se puede editar.",
    ("decisiones_cotizacion", "decision"): "APPROVED o REJECTED.",
    ("decisiones_cotizacion", "origen"): "CLIENT si decidió el autor de la solicitud. COMMERCIAL si Comercial registró su aprobación con evidencia.",
    ("decisiones_cotizacion", "motivo"): "Motivo indicado por el cliente. Obligatorio al rechazar.",
    ("decisiones_cotizacion", "autor_id"): "Cuenta autenticada que registró la decisión.",
    ("decisiones_cotizacion", "clave_evidencia"): "Clave privada del archivo de evidencia. Obligatoria si el origen es COMMERCIAL. No se devuelve al navegador.",
    ("decisiones_cotizacion", "formato_evidencia"): "Tipo validado de la evidencia (PDF, JPEG, PNG o WebP).",
    ("decisiones_cotizacion", "sha256_evidencia"): "Huella para comprobar la evidencia al descargarla.",
    ("decisiones_cotizacion", "creado_en"): "Instante de la decisión.",
})


def inspect_schema():
    with engine().connect() as db:
        if (
            rows(db, "SELECT max(version) version FROM migraciones_esquema")[0][
                "version"
            ]
            != 16
        ):
            raise RuntimeError(
                "El exportador requiere esquema 16 instalado en una base ficticia."
            )
        columns = rows(
            db,
            """SELECT table_name,column_name,data_type,is_nullable,column_default,is_identity
            FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position""",
        )
        foreign = rows(
            db,
            """SELECT tc.table_name,ccu.table_name parent,kcu.column_name,ccu.column_name parent_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu ON kcu.constraint_name=tc.constraint_name AND kcu.constraint_schema=tc.constraint_schema
            JOIN information_schema.constraint_column_usage ccu ON ccu.constraint_name=tc.constraint_name AND ccu.constraint_schema=tc.constraint_schema
            WHERE tc.constraint_type='FOREIGN KEY' AND tc.table_schema='public' ORDER BY tc.table_name,kcu.column_name""",
        )
        primary = rows(
            db,
            """SELECT k.table_name,k.column_name FROM information_schema.table_constraints c
            JOIN information_schema.key_column_usage k USING(constraint_catalog,constraint_schema,constraint_name)
            WHERE c.table_schema='public' AND c.constraint_type='PRIMARY KEY'""",
        )
    if {c["table_name"] for c in columns} != set(PURPOSE):
        raise RuntimeError(
            "El exportador requiere exclusivamente las 20 tablas del esquema 16"
        )
    return columns, foreign, primary


def export_erd(columns, foreign, primary):
    lines = [
        "---",
        "title: Laboratorio Lara Consulting · PostgreSQL v16",
        "config:",
        "  theme: neutral",
        "---",
        "erDiagram",
    ]
    pk = {(p["table_name"], p["column_name"]) for p in primary}
    fk = {(f["table_name"], f["column_name"]): f for f in foreign}
    dictionary = [
        "<!-- BEGIN FIELD DICTIONARY -->",
        "## Diccionario completo de la base de datos",
        "",
        "Generado desde PostgreSQL con `python scripts/export_contracts.py`. NULL representa un dato desconocido; no es cero. Fechas y horas se presentan en Lima. `text` se limita en la API mediante Pydantic. FK indica relación; PK identifica la fila.",
        "",
    ]
    for table in PURPOSE:
        lines.append(f"    {table} {{")
        dictionary += [
            f"### {table}",
            "",
            PURPOSE[table],
            "",
            "| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |",
            "|---|---|---|---|---|---|",
        ]
        for col in (c for c in columns if c["table_name"] == table):
            name = col["column_name"]
            key = (table, name)
            dtype = {
                "timestamp with time zone": "timestamptz",
                "ARRAY": "text_array",
            }.get(col["data_type"], col["data_type"].replace(" ", "_"))
            if name in ("columnas_ensayos","alcance"): dtype="uuid_array"
            relation = fk.get(key)
            tags = (["PK"] if key in pk else []) + (["FK"] if relation else [])
            lines.append(
                f"        {dtype} {name}" + (" " + ",".join(tags) if tags else "")
            )
            default = col["column_default"] or (
                "IDENTITY"
                if col["is_identity"] == "YES"
                else (
                    "NULL"
                    if col["is_nullable"] == "YES"
                    else "Sin valor; debe suministrarse"
                )
            )
            description = OVERRIDES.get(key, MEANINGS.get(name))
            if not description:
                raise RuntimeError(f"Falta descripción de {key}")
            link = (
                (relation["parent"] + "." + relation["parent_column"])
                if relation
                else "—"
            )
            if key in pk:
                link = "PK; " + link if relation else "PK"
            dictionary.append(
                f"| `{name}` | `{dtype}` | {'Sí' if col['is_nullable'] == 'NO' else 'No'} | `{default}` | {link} | {description} |"
            )
        lines.append("    }")
        dictionary.append("")
    for f in foreign:
        nullable = (
            next(
                c
                for c in columns
                if c["table_name"] == f["table_name"]
                and c["column_name"] == f["column_name"]
            )["is_nullable"]
            == "YES"
        )
        # A foreign key that is itself the primary key allows only one child.
        child = "o|" if (f["table_name"], f["column_name"]) in pk else "o{"
        lines.append(
            f'    {f["parent"]} {"|o" if nullable else "||"}--{child} {f["table_name"]} : "{f["column_name"]}"'
        )
    (ROOT / "docs/database.mmd").write_text("\n".join(lines) + "\n", encoding="utf-8")
    dictionary.append("<!-- END FIELD DICTIONARY -->")
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    text = re.sub(
        r"\n?<!-- BEGIN FIELD DICTIONARY -->[\s\S]*?<!-- END FIELD DICTIONARY -->\n?",
        "",
        text,
    )
    readme.write_text(
        text.rstrip() + "\n\n" + "\n".join(dictionary) + "\n", encoding="utf-8"
    )
    (ROOT / "docs/schema-columns.json").write_text(
        json.dumps(columns, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def export_openapi():
    from services.statuses import ASSAY_STATUSES

    models = {
        "auth/login": v.Login,
        "auth/password": v.OwnPassword,
        "requests/{rid}/quotes/{did}/decision": v.QuoteDecision,
        "requests": v.DraftCreate,
        "requests/{rid}": v.DraftEdit,
        "requests/{rid}/actions": v.Action,
        "requests/{rid}/assays": v.AssaysEdit,
        "requests/{rid}/assays/review": v.AssaysReview,
        "requests/{rid}/assays/resubmit": v.AssaysResubmit,
        "requests/{rid}/assays/{tid}/withdraw": v.Version,
        "requests/{rid}/receptions": v.Reception,
        "requests/{rid}/tasks": v.TaskUpdate,
        "requests/{rid}/comments": v.Comment,
        "work": v.WorkUpdate,
        "management/organizations": v.Organization,
        "management/organizations/{id}": v.OrganizationEdit,
        "requests/{rid}/work-order": v.WorkOrder,
        "management/users": v.UserCreate,
        "management/users/{id}": v.UserEdit,
        "management/users/{id}/password": v.Password,
        "management/catalog": v.Catalog,
        "management/catalog/{id}": v.Catalog,
        "quotes/rules": QuoteRules,
        "quotes/calculate": QuoteInput,
        "quotes/issue": QuoteIssue,
        "quotes/{qid}/revisions/{did}": QuoteIssue,
        "sample-matrix/{format}": v.SampleMatrixExport,
    }
    strict_edit = v.RequestEdit.model_json_schema(
        ref_template="#/components/schemas/{model}"
    )
    spec = {
        "openapi": "3.1.0",
        "info": {
            "title": "Laboratorio Lara Consulting",
            "version": "16.0.0",
            "description": "Sesión opaca en cookie lab_session. Escrituras requieren Origin exacto y X-CSRF-Token de GET /session. "
            "ADMIN administra; MANAGER dirige el laboratorio y cierra; QUOTER (Comercial) revisa ensayos, cotiza y cancela solicitudes; TECH solo consulta sus solicitudes, muestras y ensayos asignados; CLIENT accede solo a sus propias solicitudes. Borradores exclusivos de su autor. "
            "En Azure, la clave de Functions se agrega exclusivamente en el proxy. version identifica la revisión de la solicitud. "
            "Los lotes de /work son transaccionales. Cada informe se hace visible al confirmar la carga.",
        },
        "servers": [{"url": "/api"}],
        "paths": {},
        "components": {
            "securitySchemes": {
                "session": {"type": "apiKey", "in": "cookie", "name": "lab_session"}
            },
            "schemas": {},
        },
        "security": [{"session": []}],
    }
    queries = {
        "projects": ["scope", "q", "page", "limit"],
        "requests": [
            "q",
            "status",
            "request_status",
            "assay_status",
            "project",
            "view",
            "condition",
            "requester",
            "organization",
            "created_from",
            "created_to",
            "pending_assays",
            "sort",
            "dir",
            "page",
            "limit",
        ],
        "filter-options": ["kind", "view", "q", "selected", "page", "limit"],
        "work": [
            "project",
            "request_q",
            "requester",
            "organization",
            "request",
            "technician",
            "assay",
            "state",
            "request_status",
            "assay_status",
            "metric",
            "sort",
            "dir",
            "page",
            "limit",
        ],
        "reports": [
            "q",
            "project",
            "request",
            "requester",
            "organization",
            "sort",
            "dir",
            "page",
            "limit",
        ],
        "requests/{rid}/print/{kind}": ["sample_ids"],
        "quotes": [
            "q",
            "customer",
            "contact",
            "approval_status",
            "created_from",
            "created_to",
            "sort",
            "dir",
            "page",
            "limit",
        ],
        "quotes/filter-options": ["kind", "q", "selected", "page", "limit"],
        "quotes/requests": ["q", "selected", "page", "limit"],
        "quotes/prepare": ["request_id"],
    }
    spec["components"]["schemas"]["SessionView"] = {
        "type": "object",
        "properties": {
            "csrf": {"type": "string"},
            "user": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "format": "uuid"},
                    "name": {"type": "string"},
                    "organization_name": {"type": ["string", "null"]},
                    "tax_id": {"type": ["string", "null"]},
                    "job_title": {"type": ["string", "null"]},
                    "organization_id": {"type": ["string", "null"]},
                    "roles": {"type": "array", "items": {"type": "string"}},
                    "must_change_password": {
                        "type": "boolean",
                        "description": "true con contraseña temporal: hasta usar POST /auth/password, las demás rutas responden 403.",
                    },
                },
            },
        },
    }
    spec["components"]["schemas"].update(
        {
            "WorkTask": {
                "type": "object",
                "properties": {
                    "id": {"type": ["string", "null"], "format": "uuid"},
                    "row_kind": {"enum": ["assay", "sample_without_assays"]},
                    "sample_id": {"type": "string", "format": "uuid"},
                    "assay_status": {"enum": list(ASSAY_STATUSES)},
                    "request_status": {"enum": ["CREATED", "CANCELLED", "CLOSED"]},
                    "workflow_status": {
                        "type": "string",
                        "description": "Etapa interna de envío/revisión.",
                    },
                    "state": {
                        "enum": [
                            "PENDING",
                            "RUNNING",
                            "OBSERVED",
                            "COMPLETED",
                            "CANCELLED",
                            None,
                        ]
                    },
                    "technician_id": {"type": ["string", "null"]},
                    "codigo_ot": {
                        "type": ["string", "null"],
                        "description": "OT manual por solicitud; requisito de assign/start/resume, junto con aprobación y material cuando corresponda.",
                    },
                    "approved": {
                        "type": ["boolean", "null"],
                        "description": "Calculado desde review_status=APPROVED; no es una columna física.",
                    },
                    "review_status": {
                        "type": ["string", "null"],
                        "enum": ["PENDING", "APPROVED", "REJECTED", None],
                    },
                    "review_reason": {
                        "type": "string",
                        "description": "Motivo público de la última decisión; historial de revisiones preservado.",
                    },
                    "state_reason": {
                        "type": "string",
                        "description": "Motivo público de observación/cancelación actual; proyectado de actividad, incluidos eventos anteriores internos.",
                    },
                    "state_reason_author": {"type": ["string", "null"]},
                    "state_reason_at": {
                        "type": ["string", "null"],
                        "format": "date-time",
                    },
                    "can_review": {"type": "boolean"},
                    "can_resubmit": {"type": "boolean"},
                    "can_withdraw": {"type": "boolean"},
                    "sample_borehole": {"type": "string"},
                    "requester_name": {"type": "string"},
                    "organization_name": {"type": "string"},
                    "assigned": {
                        "type": "boolean",
                        "description": "Derivado de tecnico_id; no es un estado ni columna duplicada.",
                    },
                    "allowed_actions": {
                        "type": "array",
                        "items": {
                            "enum": [
                                "assign",
                                "start",
                                "observe",
                                "complete",
                                "resume",
                                "cancel",
                            ]
                        },
                        "description": "Acciones autorizadas por rol, asignación, OT, material y estado. assign/start/resume necesitan APPROVED y OT; RUNNING histórico admite observe/complete sin OT. La API valida de nuevo al ejecutar.",
                    },
                },
            },
            "HistoryEntry": {
                "type": "object",
                "properties": {
                    "message": {"type": "string"},
                    "actor_name": {"type": ["string", "null"]},
                    "created_at": {"type": "string", "format": "date-time"},
                    "internal": {"type": "boolean"},
                    "description_lines": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Descripción legible; nunca JSON de auditoría crudo.",
                    },
                },
            },
            "ReceivedSampleView": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "format": "uuid"},
                    "codigo_recepcion": {"type": ["string", "null"], "maxLength": 60},
                    "codigo_laboratorio": {"type": ["string", "null"], "maxLength": 60},
                    "quantity": {
                        "type": ["string", "number", "null"],
                        "description": "Recipientes declarados, entero positivo o desconocido.",
                    },
                    "weight": {
                        "type": ["string", "number", "null"],
                        "description": "Peso declarado en kg, positivo, máximo un decimal, o desconocido; independiente de recipientes.",
                    },
                    "received_quantity": {"type": ["string", "number", "null"]},
                    "received_weight": {
                        "type": ["string", "number", "null"],
                        "description": "Peso recibido en kg, positivo y máximo un decimal, o desconocido.",
                    },
                    "can_receive": {
                        "type": "boolean",
                        "description": "Permiso operativo sobre la muestra; recibir requiere además solicitud enviada; TECH requiere aprobación y asignación.",
                    },
                    "can_print": {
                        "type": "boolean",
                        "description": "Permiso para imprimir muestras autorizadas, también en solicitudes canceladas o cerradas. No habilita escrituras.",
                    },
                },
            },
        }
    )
    spec["components"]["schemas"].update(strict_edit.pop("$defs", {}))
    spec["components"]["schemas"]["RequestEdit"] = strict_edit
    for fn in app.get_functions():
        trigger = next(
            (b for b in json.loads(fn.get_function_json())["bindings"] if b["type"] == "httpTrigger"),
            None,
        )
        if trigger is None:
            continue
        route = re.sub(r"{(\w+):\w+}", r"{\1}", trigger["route"])
        for method in trigger["methods"]:
            method = method.lower()
            op = {
                "operationId": fn.get_function_name() + "_" + method,
                "summary": fn.get_function_name().replace("_", " "),
                "responses": {
                    str(code): {"description": desc}
                    for code, desc in [
                        (200, "Operación completada"),
                        (400, "Validación"),
                        (401, "Sesión inválida"),
                        (403, "Permiso insuficiente, origen o CSRF"),
                        (404, "Recurso fuera del ámbito autorizado o inexistente"),
                        (409, "Conflicto de versión, duplicado o estado"),
                        (413, "Tamaño máximo excedido"),
                        (415, "Tipo de contenido incorrecto"),
                        (429, "Límite de solicitudes excedido"),
                        (500, "Error interno sin detalles sensibles"),
                        (503, "Dependencia o configuración no disponible"),
                    ]
                },
                "parameters": [],
            }
            op["responses"]["429"]["headers"] = {
                "Retry-After": {
                    "description": "Segundos hasta el fin de la ventana",
                    "schema": {"type": "integer"},
                }
            }
            if route.startswith("quotes"):
                op["tags"] = ["Cotizaciones"]
                op["description"] = "Requiere QUOTER, incluso con ADMIN o MANAGER."
                if route == "quotes/issue":
                    op["description"] += (
                        " Valida de nuevo alcance, reglas y cálculo. Reintentar con la misma clave recupera la misma emisión."
                    )
                if route == "quotes/{qid}/revisions/{did}" and method == "put":
                    op["description"] += (
                        " Edita la última revisión sin cambiar su número: exige replace_sha256 igual al PDF vigente,"
                        " vuelve a calcular y reemplaza el PDF; el anterior se elimina tras confirmar la transacción."
                        " Comparte el límite de 6 emisiones por minuto."
                    )
                if route == "quotes":
                    op["description"] += (
                        " Cada fila incluye creator_name, el nombre de quien emitió la primera revisión; sort=creator ordena por él."
                    )
                if route == "quotes/prepare":
                    op["description"] += (
                        " request_id omitido prepara una cotización directa."
                    )
                if route == "quotes/rules" and method == "put":
                    op["description"] += (
                        " Control de versión y correlativo monotónico por prefijo."
                    )
            for name in re.findall(r"\{(\w+)\}", route):
                op["parameters"].append(
                    {
                        "name": name,
                        "in": "path",
                        "required": True,
                        "schema": {
                            "type": "string",
                            **(
                                {"enum": ["receipt", "labels"]}
                                if name == "kind"
                                else {"format": "uuid"}
                            ),
                        },
                    }
                )
            if method not in ("get", "head"):
                for name in (
                    ["Origin"] if route == "auth/login" else ["Origin", "X-CSRF-Token"]
                ):
                    op["parameters"].append(
                        {
                            "name": name,
                            "in": "header",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    )
                model = v.Version if (route, method) == ("requests/{rid}", "delete") else models.get(route)
                if model:
                    schema = model.model_json_schema(
                        ref_template="#/components/schemas/{model}"
                    )
                    spec["components"]["schemas"].update(schema.pop("$defs", {}))
                    for key, minimum, maximum in (
                        ("easting", 100000, 1000000),
                        ("northing", 1000000, 10000000),
                    ):
                        if key in schema.get("properties", {}):
                            schema["properties"][key]["description"] = (
                                f"Opcional. Valor finito entre {minimum} inclusive y {maximum} exclusivo; decimales admitidos. En edición, históricos sin cambios se conservan."
                            )
                    spec["components"]["schemas"][model.__name__] = schema
                    op["requestBody"] = {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "$ref": "#/components/schemas/" + model.__name__
                                }
                            }
                        },
                    }
                if route.endswith("/reports"):
                    op["parameters"].append(
                        {
                            "name": "X-Request-Version",
                            "in": "header",
                            "required": True,
                            "schema": {"type": "integer", "minimum": 1},
                        }
                    )
                    op["requestBody"] = {
                        "required": True,
                        "content": {
                            "application/pdf": {
                                "schema": {
                                    "type": "string",
                                    "format": "binary",
                                    "description": "PDF estructuralmente válido, sin cifrado ni contenido activo; máximo 20 MiB y 500 páginas.",
                                }
                            }
                        },
                    }
            if route == "requests/{rid}/assays/review":
                op["description"] = (
                    "MANAGER: decisiones individuales, motivo obligatorio al rechazar; versión y transacción atómica. Primera aprobación habilita solicitud; todos rechazados sin aprobaciones previas produce OBSERVED."
                )
            if route == "requests/{rid}/assays/resubmit":
                op["description"] = (
                    "Autor CLIENT: vuelve a solicitar ensayos rechazados conservando ID e historial. Revisión PENDING; requiere otra aprobación."
                )
            if route == "requests/{rid}/actions":
                op["description"] = (
                    "Las acciones legacy approve y reject devuelven 409. Usar /assays/review o cancel con motivo. submit exige declaración completa (incluidas muestras), admitiendo muestras sin ensayos. Un DRAFT no puede cancelarse. Cancelación por el autor CLIENT, hasta que se aprueba alguna revisión de su cotización (después 409), o por QUOTER: versión, motivo, transacción, conserva completados/rechazados e informes. close exige MANAGER, al menos un completado, muestras definidas, trabajo resuelto e informe. Canceladas/cerradas sin escrituras."
                )
            if route == "requests" and method == "post":
                op["description"] = (
                    "CLIENT crea un borrador privado parcial. Solo se omiten filas totalmente vacías; se validan valores informados y códigos repetidos. Para enviar usar actions submit con declaración completa."
                )
            if route == "requests/{rid}" and method == "put":
                op["description"] = (
                    "DRAFT usa DraftEdit parcial; las solicitudes enviadas exigen RequestEdit completo. La API decide desde el estado almacenado y comprueba versión/autor; no hay bandera de relajación elegible por cliente."
                )
                op["requestBody"]["content"]["application/json"]["schema"] = {
                    "anyOf": [
                        {"$ref": "#/components/schemas/DraftEdit"},
                        {"$ref": "#/components/schemas/RequestEdit"},
                    ]
                }
            if route == "auth/login":
                op["security"] = []
            if route in ("auth/login", "session"):
                op["responses"]["200"]["content"] = {
                    "application/json": {
                        "schema": {"$ref": "#/components/schemas/SessionView"}
                    }
                }
            if method == "get":
                for name in queries.get(route, []):
                    schema = (
                        {
                            "type": "integer",
                            "minimum": 1,
                            **(
                                {"maximum": 100, "default": 30}
                                if name == "limit"
                                else {"default": 1}
                            ),
                        }
                        if name in ("page", "limit")
                        else {"type": "string"}
                    )
                    op["parameters"].append(
                        {"name": name, "in": "query", "schema": schema}
                    )
                    if name in ("status", "state"):
                        op["parameters"][-1]["description"] = (
                            "Uno o varios códigos separados por comas; OR. En requests, SUBMITTED busca revisión pendiente en solicitudes enviadas/abiertas, incluidas APPROVED. WAITING_ASSAYS busca muestras sin ensayos en solicitudes enviadas/abiertas, incluidas APPROVED/OBSERVED. Otros códigos filtran el estado principal. En work, state filtra la ejecución."
                        )
                    if name == "assay_status":
                        op["parameters"][-1]["description"] = (
                            "CSV OR: "
                            + ", ".join(ASSAY_STATUSES)
                            + ". Clasificación exclusiva: CANCELLED > revisión REJECTED > revisión PENDING > ejecución aprobada. WAITING_ASSAYS cuenta muestras sin ensayos de solicitudes CREATED; work devuelve filas informativas sin id ni acciones. Otros filtros AND."
                        )
                    if name == "request_status":
                        op["parameters"][-1]["description"] = (
                            "CSV OR: DRAFT, CREATED, CANCELLED, CLOSED. DRAFT deriva de estado_solicitud y solo es accesible por su autor; CREATED excluye borradores. El JSON request_status conserva el valor físico CREATED/CANCELLED/CLOSED. Otros filtros AND."
                        )
                    if name in ("requester", "organization", "selected"):
                        op["parameters"][-1]["description"] = (
                            "UUID; filtra únicamente dentro del alcance autorizado. selected obtiene la etiqueta de una opción al recargar."
                        )
                    if name in ("created_from", "created_to"):
                        schema["format"] = "date"
                        op["parameters"][-1]["description"] = (
                            "Fecha de emisión de la cotización (issue_date); ambos extremos inclusivos."
                            if route == "quotes"
                            else "Fecha de creación de solicitud; ambos extremos inclusivos en America/Lima."
                        )
                    if name == "pending_assays":
                        schema["enum"] = ["true", "false"]
                        op["parameters"][-1]["description"] = (
                            "Compatibilidad con enlaces anteriores: existencia de muestras autorizadas sin ningún ensayo. Independiente del estado; AND. La interfaz utiliza status=WAITING_ASSAYS."
                        )
                    if name == "scope":
                        schema["enum"] = ["requests", "catalog"]
                        op["parameters"][-1]["description"] = (
                            "requests: códigos de solicitudes autorizadas; catalog: AppControlHH, solo CLIENT de empresa interna, respuesta paginada."
                        )
                    if name == "condition":
                        schema["enum"] = ["", "NOT_RECEIVED", "issues", "NO_OT"]
                        op["parameters"][-1]["description"] = (
                            "En view=reception, NOT_RECEIVED exige al menos una muestra sin recibir; issues material observado/dañado/insuficiente; NO_OT carece de OT. Incluye solicitudes enviadas sin ensayos; TECH solo aprobadas asignadas."
                        )
                    if route == "reports" and name == "q":
                        op["parameters"][-1]["description"] = (
                            "Coincidencia parcial sin distinguir mayúsculas únicamente en código de solicitud. "
                            "No busca proyecto ni nombre de archivo; project es un filtro independiente combinado con AND."
                        )
                    if name == "sort":
                        schema["enum"] = list(SORTS[route])
                        op["parameters"][-1]["description"] = (
                            "Columna de orden de una lista permitida en el servidor; otro valor devuelve 400. "
                            "Sin sort se conserva el orden predeterminado, que también desempata. Vacíos al final."
                        )
                    if name == "dir":
                        schema["enum"] = ["asc", "desc"]
                        schema["default"] = "asc"
                        op["parameters"][-1]["description"] = (
                            "Sentido del orden indicado en sort: asc (menor a mayor, A–Z) o desc."
                        )
                    if name == "sample_ids":
                        op["parameters"][-1]["description"] = (
                            "Obligatorio para labels: 1 a 200 UUID separados por comas, sin duplicados, recibidos y autorizados. PDF A4 2x4, etiquetas 95x68 mm."
                        )
                if route in ("requests", "work", "reports", "filter-options"):
                    properties = {
                        "id": {"type": "string", "format": "uuid"},
                        "requester_name": {
                            "type": "string",
                            "description": "Nombre del autor de la solicitud.",
                        },
                        "organization_name": {
                            "type": "string",
                            "description": "Empresa guardada en la solicitud; no depende de cambios posteriores del usuario.",
                        },
                    }
                    if route == "requests":
                        properties.update(
                            {
                                "request_status": {
                                    "enum": ["CREATED", "CANCELLED", "CLOSED"]
                                },
                                "reception_counts": {
                                    "type": "object",
                                    "properties": {
                                        k: {"type": "integer", "minimum": 0}
                                        for k in (
                                            "NOT_RECEIVED",
                                            "OBSERVED",
                                            "DAMAGED",
                                            "INSUFFICIENT",
                                        )
                                    },
                                    "description": "Solo con view=reception: muestras por condición, calculadas en PostgreSQL sobre el alcance autorizado; cada muestra cuenta una vez. TECH solo asignadas. Sin OT se deriva de codigo_ot=null, independientemente de estos conteos.",
                                },
                                "codigo_ot": {"type": ["string", "null"]},
                                "assay_counts": {
                                    "type": "object",
                                    "properties": {
                                        k: {"type": "integer", "minimum": 0}
                                        for k in ASSAY_STATUSES
                                    },
                                    "description": "Una categoría por ensayo. WAITING_ASSAYS cuenta muestras, solo en CREATED. Alcance autorizado, cálculo SQL completo.",
                                },
                                "pending_assays": {
                                    "type": "boolean",
                                    "description": "Al menos una muestra accesible sin ensayos definidos.",
                                },
                                "unapproved_count": {
                                    "type": "integer",
                                    "description": "Ensayos accesibles que necesitan la revisión de Comercial.",
                                },
                            }
                        )
                    if route == "filter-options":
                        properties = {
                            "id": {"type": "string", "format": "uuid"},
                            "name": {"type": "string"},
                        }
                    op["responses"]["200"]["content"] = {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "items": {
                                        "type": "array",
                                        "items": (
                                            {"$ref": "#/components/schemas/WorkTask"}
                                            if route == "work"
                                            else {
                                                "type": "object",
                                                "properties": properties,
                                            }
                                        ),
                                    },
                                    "total": {"type": "integer"},
                                    "page": {"type": "integer"},
                                    "limit": {"type": "integer"},
                                },
                            }
                        }
                    }
                if route == "work":
                    op["responses"]["200"]["content"] = {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "items": {
                                        "type": "array",
                                        "items": {
                                            "$ref": "#/components/schemas/WorkTask"
                                        },
                                    },
                                    "total": {"type": "integer"},
                                    "page": {"type": "integer"},
                                    "limit": {"type": "integer"},
                                },
                            }
                        }
                    }
                if route == "requests/{rid}":
                    op["responses"]["200"]["content"] = {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "project_id": {
                                        "type": ["string", "null"],
                                        "description": "Código de catálogo o EXTERNO; no UUID/FK. NULL solo en borrador interno incompleto.",
                                    },
                                    "status": {
                                        "enum": [
                                            "DRAFT",
                                            "WAITING_ASSAYS",
                                            "SUBMITTED",
                                            "OBSERVED",
                                            "APPROVED",
                                            "REJECTED",
                                            "CLOSED",
                                        ]
                                    },
                                    "can_edit_assays": {
                                        "type": "boolean",
                                        "description": "Compatibilidad con la interfaz anterior. La actual edita todo desde PUT /requests/{rid}.",
                                    },
                                    "undefined_samples": {"type": "integer"},
                                    "unapproved_count": {"type": "integer"},
                                    "can_delete_draft": {"type": "boolean"},
                                    "can_edit": {
                                        "type": "boolean",
                                        "description": "Autor CLIENT mientras la solicitud esté abierta. Ensayos aprobados, sus muestras y la declaración recibida quedan protegidos.",
                                    },
                                    "is_internal": {"type": "boolean"},
                                    "district": {"type": ["string", "null"]},
                                    "province": {"type": ["string", "null"]},
                                    "department": {"type": ["string", "null"]},
                                    "target_date": {
                                        "type": ["string", "null"],
                                        "format": "date",
                                        "description": "Fecha objetivo entrega resultados.",
                                    },
                                    "estimated_arrival_date": {
                                        "type": ["string", "null"],
                                        "format": "date",
                                        "description": "Fecha estimada arribo muestra.",
                                    },
                                    "codigo_ot": {"type": ["string", "null"]},
                                    "request_status": {
                                        "enum": ["CREATED", "CANCELLED", "CLOSED"]
                                    },
                                    "can_cancel": {"type": "boolean"},
                                    "edits": {
                                        "type": ["object", "null"],
                                        "description": "Guardados del autor desde el primer envío, retiros y nuevas solicitudes de ensayos; null en borradores.",
                                        "properties": {
                                            "count": {"type": "integer"},
                                            "last_at": {
                                                "type": ["string", "null"],
                                                "format": "date-time",
                                            },
                                        },
                                    },
                                    "cancel_blocked": {
                                        "type": "boolean",
                                        "description": "El autor ya no puede cancelar porque su cotización fue aprobada. Comercial conserva la opción.",
                                    },
                                    "cancellation": {
                                        "type": ["object", "null"],
                                        "description": "Solo en solicitudes canceladas: último motivo registrado en el historial.",
                                        "properties": {
                                            "reason": {"type": "string"},
                                            "author": {"type": ["string", "null"]},
                                            "at": {"type": "string", "format": "date-time"},
                                        },
                                    },
                                    "assay_counts": {
                                        "type": "object",
                                        "properties": {
                                            k: {"type": "integer", "minimum": 0}
                                            for k in ASSAY_STATUSES
                                        },
                                    },
                                    "tasks": {
                                        "type": "array",
                                        "items": {
                                            "$ref": "#/components/schemas/WorkTask"
                                        },
                                    },
                                    "samples": {
                                        "type": "array",
                                        "items": {
                                            "$ref": "#/components/schemas/ReceivedSampleView"
                                        },
                                    },
                                    "activity": {
                                        "type": "array",
                                        "items": {
                                            "$ref": "#/components/schemas/HistoryEntry"
                                        },
                                    },
                                },
                            }
                        }
                    }
                if "/download" in route or "/print/" in route:
                    op["responses"]["200"]["content"] = {
                        "application/pdf": {
                            "schema": {"type": "string", "format": "binary"}
                        }
                    }
            if route == "sample-matrix/{format}":
                op["description"] = (
                    "CLIENT: exporta la matriz de muestras y ensayos del formulario, guardada o no, en PDF (format=pdf) o Excel (format=xlsx). "
                    "Los nombres y métodos de los ensayos se toman del catálogo."
                )
                op["responses"]["200"]["content"] = {
                    media: {"schema": {"type": "string", "format": "binary"}}
                    for media in (
                        "application/pdf",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                }
            spec["paths"].setdefault("/" + route, {})[method] = op
    schemas = spec["components"]["schemas"]
    for name in ("Sample", "SampleEdit", "ReceivedSampleView"):
        if name not in schemas:
            continue
        for key, lo, hi in (
            ("easting", 100000, 1000000),
            ("northing", 1000000, 10000000),
        ):
            schemas[name]["properties"][key] = {
                "type": ["string", "number", "null"],
                "description": f"Coordenada de esta muestra, opcional e independiente. Finita entre {lo} inclusive y {hi} exclusivo, decimales admitidos. Validación de formato, no de ubicación.",
            }
        for key in ("depth_from", "depth_to"):
            schemas[name]["properties"].setdefault(
                key, {"type": ["string", "number", "null"]}
            )[
                "description"
            ] = "Metros; presentación con dos decimales sin modificar la precisión almacenada."
    for name in ("Sample", "SampleEdit", "ReceivedSample", "ReceivedSampleView"):
        if name in schemas:
            for key in ("weight", "received_weight"):
                if key in schemas[name]["properties"]:
                    schemas[name]["properties"][key]["description"] = (
                        "Kilogramos opcionales, positivos y finitos, máximo un decimal. Se rechaza precisión incompatible sin redondeo."
                    )
    schemas["Catalog"]["properties"]["price"]["description"] = (
        "Precio vigente en USD, obligatorio, positivo, finito y máximo dos decimales."
    )
    catalog_properties = {
        k: schemas["Catalog"]["properties"][k]
        for k in ("code", "name", "method", "category", "active", "price")
    }
    catalog_properties["id"] = {"type": "string", "format": "uuid"}
    spec["paths"]["/catalog"]["get"].update(
        {
            "description": "Metadatos de todos los ensayos autorizados. Selección solo de activos; los deshabilitados permiten mostrar selecciones históricas. price se devuelve únicamente a ADMIN/MANAGER.",
            "responses": {
                **spec["paths"]["/catalog"]["get"]["responses"],
                "200": {
                    "description": "Catálogo; precio solo para ADMIN/MANAGER",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": catalog_properties,
                                },
                            }
                        }
                    },
                },
            },
        }
    )
    spec["paths"]["/management/catalog/{id}"]["put"]["description"] = (
        "ADMIN edita por UUID código, nombre, método, categoría, precio USD y disponibilidad. Cambiar el código conserva ID y relaciones; un código duplicado devuelve409."
    )
    amount = {
        "type": ["string", "number"],
        "description": "Importe exacto en USD, serializado como decimal.",
    }
    schemas["EconomicSummary"] = {
        "type": "object",
        "properties": {
            "currency": {"const": "USD"},
            "price_basis": {"const": "current_catalog"},
            "totals": {
                "type": "object",
                "properties": {
                    k: amount
                    for k in ("completed_total", "completed_month", "projected_total")
                },
            },
            "monthly": {
                "type": "array",
                "minItems": 12,
                "maxItems": 12,
                "items": {
                    "type": "object",
                    "properties": {
                        "month": {"type": "string", "format": "date"},
                        "amount": amount,
                    },
                },
            },
            **{
                k: {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string", "format": "uuid"},
                            "name": {"type": "string"},
                            "amount": amount,
                        },
                    },
                }
                for k in ("by_type", "by_organization")
            },
        },
    }
    spec["paths"]["/dashboard"]["get"]["description"] = (
        "Agregaciones PostgreSQL completas por alcance. economics exclusivamente ADMIN/MANAGER: valor estimado de completados (incluso con solicitud cancelada) y proyección aprobada abierta. Precio vigente, una valoración por muestra–ensayo, fechas de Lima; no pagos ni utilidad neta. TECH conserva únicamente carga propia."
    )
    spec["paths"]["/dashboard"]["get"]["responses"]["200"]["content"] = {
        "application/json": {
            "schema": {
                "type": "object",
                "properties": {
                    "totals": {"type": "object"},
                    "economics": {"$ref": "#/components/schemas/EconomicSummary"},
                },
                "description": "economics se omite para TECH.",
            }
        }
    }
    for route, key, description in (
        (
            "requests",
            "q",
            "Código de solicitud o proyecto; coincidencia parcial sin distinguir mayúsculas. No existe título de solicitud.",
        ),
        (
            "work",
            "request_q",
            "Código de solicitud; coincidencia parcial sin distinguir mayúsculas.",
        ),
    ):
        next(
            p
            for p in spec["paths"]["/" + route]["get"]["parameters"]
            if p["name"] == key
        )["description"] = description
    for key in ("target_date", "estimated_arrival_date"):
        spec["paths"]["/requests"]["get"]["responses"]["200"]["content"][
            "application/json"
        ]["schema"]["properties"]["items"]["items"]["properties"][key] = {
            "type": ["string", "null"],
            "format": "date",
        }
    draft_delete = spec["paths"]["/requests/{rid}"]["delete"]
    draft_delete["description"] = (
        "El autor elimina definitivamente un borrador con su versión actual. "
        "Un reintento del autor devuelve el mismo resultado. La limpieza de fotos se procesa por separado."
    )
    draft_delete["responses"]["200"]["content"] = {"application/json": {"schema": {
        "type": "object", "required": ["deleted"], "properties": {"deleted": {"const": True}}
    }}}
    admin_data = spec["paths"]["/management/data"]["get"]
    admin_data["description"] = "ADMIN recibe todo. MANAGER sin ADMIN recibe solo catalog. Última autenticación, consulta o acción completada por usuario."
    admin_data["responses"]["200"]["content"] = {"application/json": {"schema": {
        "type": "object", "properties": {
            "users": {"type": "array", "items": {"type": "object", "properties": {
                "id": {"type": "string", "format": "uuid"},
                "last_connected_at": {"type": ["string", "null"], "format": "date-time"}
            }}},
            "organizations": {"type": "array", "items": {"type": "object"}},
            "catalog": {"type": "array", "items": {"type": "object"}}
        }
    }}}
    quote_history = spec["paths"]["/quotes"]["get"]
    quote_history["description"] = (
        "Una fila por cotización, con la última revisión que cumple los filtros. "
        "q busca solo en los códigos de cotización y solicitud. created_from y created_to filtran por issue_date, con ambos días incluidos. "
        "Cada fila devuelve issue_date y valid_until de la revisión guardada. "
        "Incluye las solicitudes abiertas sin cotización, con los datos de cotización en null. "
        "approval_status filtra por TO_REVIEW, TO_QUOTE, PENDING, APPROVED, REJECTED, DIRECT o NONE."
    )
    options = spec["paths"]["/quotes/filter-options"]["get"]
    options["description"] = "Nombres de Cliente y Atención de todas las revisiones emitidas. El id devuelto se usa en el filtro correspondiente."
    for param in options["parameters"]:
        if param["name"] == "kind":
            param["required"] = True
            param["schema"] = {"type": "string", "enum": ["customer", "contact"]}
    photo_routes=spec["paths"]["/requests/{rid}/photos"]
    photo_routes["get"]["responses"]["200"]["content"]={"application/json":{"schema":{"type":"array","items":{
        "type":"object","properties":{"id":{"type":"string","format":"uuid"},"sample_id":{"type":["string","null"],"format":"uuid"},
        "operacion":{"type":["string","null"],"format":"uuid"},"created_at":{"type":"string","format":"date-time"}}}}}}
    upload = photo_routes["post"]
    upload.setdefault("parameters", []).extend({"in":"query","name":key,"required":key=="id","schema":{"type":"string","format":"uuid"}}
                                for key in ("id","sample","operation","replace"))
    images={mime:{"schema":{"type":"string","format":"binary"}} for mime in ("image/jpeg","image/png","image/webp")}
    upload["requestBody"]={"required":True,"description":"Una foto de hasta 10 MiB. operation identifica una recepción registrada por el usuario.","content":images}
    upload["parameters"].append({"name":"change_mode","in":"query","schema":{"type":"boolean"},"description":"Reemplazar el modo de fotografías declaradas al subir una imagen válida."})
    spec["paths"]["/requests/{rid}/photos/{fid}"]["get"]["responses"]["200"]["content"]=images
    spec["components"]["schemas"]["ReceivedSampleView"]["properties"]["description"] = {"type":"string","description":"Descripción de la muestra. notes conserva las observaciones de campo."}
    spec["components"]["schemas"]["CustodyFile"] = {
        "type":["object","null"],"properties":{
            "id":{"type":"string","format":"uuid"},"mime":{"type":"string"},
            "created_at":{"type":"string","format":"date-time"}
        }
    }
    request_ops = spec["paths"]["/requests/{rid}"]
    detail = request_ops["get"]["responses"]["200"]["content"]
    detail["application/json"]["schema"]["properties"].update({
        **v.CustodyFields.model_json_schema()["properties"],
        "project_name":{"type":["string","null"]},
        "custody_file":{"$ref":"#/components/schemas/CustodyFile"}
    })
    spec["components"]["schemas"]["RequestDetail"] = detail["application/json"]["schema"]
    for op in (request_ops["get"], request_ops["put"],spec["paths"]["/requests"]["post"],spec["paths"]["/requests/{rid}/actions"]["post"]):
        op["responses"]["200"]["content"] = {"application/json":{"schema":{"$ref":"#/components/schemas/RequestDetail"}}}
    required = ", ".join(v.REQUIRED_CUSTODY)
    for op in (request_ops["put"],spec["paths"]["/requests/{rid}/actions"]["post"]):
        op["description"] = op.get("description","") + " Al enviar y editar enviadas son obligatorios " + required + "."
    spec["paths"]["/projects"]["get"]["description"] = "scope=catalog solo CLIENT interno. origin sugiere distrito, provincia y departamento si existe una procedencia inequívoca de envíos propios para esa empresa y proyecto."
    chain = spec["paths"]["/requests/{rid}/custody"]
    formats = {**images, "application/pdf":{"schema":{"type":"string","format":"binary"}}}
    chain["get"]["description"] = "Descarga privada para autor CLIENT o ADMIN/MANAGER/QUOTER con acceso. En borrador solo el autor."
    chain["get"]["parameters"].append({"in":"query","name":"id","schema":{"type":"string","format":"uuid"},"description":"Verifica la copia vigente."})
    chain["get"]["responses"]["200"]["content"] = formats
    for method in ("put","delete"):
        op=chain[method]
        op.pop("requestBody",None)
        op["description"]="Solo CLIENT autor durante edición general. Actualiza la versión. PUT adjunta o reemplaza. DELETE retira la cadena."
        op["parameters"].append({"in":"header","name":"X-Request-Version","required":True,"schema":{"type":"integer","minimum":1}})
        op["responses"]["200"]["content"]={"application/json":{"schema":{"type":"object","properties":{
            "version":{"type":"integer"},"custody_file":{"$ref":"#/components/schemas/CustodyFile"}}}}}
    chain["put"]["requestBody"]={"required":True,"description":"PDF de hasta 20 MiB o imagen fija de hasta 10 MiB y 32 MP.","content":formats}
    pdf = {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}
    paths = spec["paths"]
    paths["/auth/password"]["post"]["description"] = (
        "Sustituye la contraseña temporal: 15 a 128 caracteres con mayúscula, minúscula y número, distinta de la temporal. "
        "Cierra las demás sesiones de la cuenta. 409 si la contraseña ya es propia."
    )
    paths["/management/users/{id}/password"]["post"]["description"] = (
        "Requiere ADMIN. Asigna una contraseña temporal y revoca las sesiones de la cuenta."
    )
    for route in ("/management/catalog", "/management/catalog/{id}"):
        for op in paths[route].values():
            op["description"] = "Requiere ADMIN o MANAGER."
    paths["/requests/{rid}/assays/review"]["post"]["description"] = "Requiere QUOTER (Comercial)."
    matrix = paths["/requests/{rid}/matrix"]["get"]
    matrix["description"] = "Excel de la cadena con los datos guardados, en el formato de sample-matrix/xlsx. Autor CLIENT, ADMIN, MANAGER o QUOTER."
    matrix["responses"]["200"]["content"] = {
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {"schema": {"type": "string", "format": "binary"}}
    }
    detail["application/json"]["schema"]["properties"]["can_export"] = {"type": "boolean"}
    detail["application/json"]["schema"]["properties"]["can_observe"] = {"type": "boolean"}
    detail["application/json"]["schema"]["properties"]["quote"] = {
        "type": "object",
        "description": "Estado de la cotización. id, code y revisions, con importes, solo para el autor y QUOTER. Ausente en borradores y para TECH.",
        "properties": {
            "status": {"enum": ["PENDING", "APPROVED", "REJECTED", None]},
            "revision": {"type": ["integer", "null"]},
            "waiting_assays": {"type": "integer", "description": "Ensayos aprobados que esperan una cotización aceptada."},
            "can_decide": {"type": "boolean"},
            "revisions": {"type": "array", "items": {"type": "object"}},
        },
    }
    base = "/requests/{rid}/quotes/{did}"
    paths[base + "/download"]["get"]["description"] = "PDF de una revisión para el autor CLIENT o QUOTER. inline=true lo muestra en el navegador."
    paths[base + "/download"]["get"]["parameters"].append({"in": "query", "name": "inline", "schema": {"type": "boolean"}})
    paths[base + "/download"]["get"]["responses"]["200"]["content"] = pdf
    paths[base + "/evidence"]["get"]["description"] = "Evidencia que registró Comercial. Autor CLIENT o QUOTER."
    paths[base + "/evidence"]["get"]["responses"]["200"]["content"] = formats
    paths[base + "/decision"]["post"]["description"] = (
        "Solo el autor CLIENT, sobre la última revisión pendiente. sha256 es el del PDF mostrado: 409 si cambió. Rechazar exige motivo."
    )
    approval = paths["/quotes/{qid}/revisions/{did}/approval"]["put"]
    approval["description"] = "Requiere QUOTER. Registra la aprobación del cliente con evidencia obligatoria. No admite cotizaciones directas."
    approval["parameters"].append({"in": "header", "name": "X-Quote-SHA256", "required": True, "schema": {"type": "string"}, "description": "Huella del PDF vigente de la revisión."})
    approval["requestBody"] = {"required": True, "description": "PDF de hasta 20 MiB o imagen fija de hasta 10 MiB.", "content": formats}
    (ROOT / "docs/openapi.json").write_text(
        json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    export_erd(*inspect_schema())
    export_openapi()
    print("README: diccionario; docs: Mermaid, columnas y OpenAPI actualizados.")
