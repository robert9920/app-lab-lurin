# Guía de desarrollo · Laboratorio Lara Consulting · esquema 16

## Esquema 16 · Comercial y aprobación de cotizaciones

Estas reglas prevalecen sobre las de versiones anteriores que aparecen más abajo.

- SQL14 migra 15→16 y conserva los datos. SQL01 instala 16. Veinte tablas: se añaden numeracion_solicitudes y decisiones_cotizacion.
- `siguiente_codigo_solicitud(momento)` genera SOL-AA-00000001, por año de Lima, y sustituye a la secuencia numero_solicitud. No reescribir códigos existentes.
- QUOTER se muestra como **Comercial**. Lee todas las solicitudes enviadas y es el único que aprueba, rechaza u observa. Cancelan solicitudes QUOTER y el autor. MANAGER conserva recepción, OT, asignación, cancelar un ensayo, informes y cierre. Comercial no accede a Inicio, Recepción ni Trabajo, ni ve notas internas.
- Iniciar un ensayo exige `revision_aprobada_id` o `cotizacion_exenta` (solo aprobados antes de SQL14). Recibir, registrar OT y asignar no lo exigen.
- decisiones_cotizacion guarda una respuesta inmutable por revisión: el autor (CLIENT) o Comercial con evidencia obligatoria (COMMERCIAL). Solo se decide la última revisión, con el sha256 mostrado. Una revisión decidida no se edita: emitir otra. La nueva debe incluir los ensayos que el cliente ya aprobó, salvo los cancelados por jefatura. Las cotizaciones directas no se aprueban en la aplicación.
- El PDF y los importes de una cotización se entregan al autor y a Comercial. ADMIN y MANAGER reciben solo el estado. TECH no recibe nada. Proyectar al cliente únicamente CLIENT_FIELDS.
- El autor edita con «Editar solicitud» mientras esté abierta. Un ensayo aprobado no se retira ni se elimina su muestra. La muestra recibida conserva su declaración y admite más ensayos y fotos. `PUT /requests/{rid}/assays` se mantiene solo por compatibilidad.
- Los seis datos del solicitante salen de la cuenta, en solo lectura, y el servidor ignora los que envíe el navegador. Pueden faltar. Una solicitud enviada conserva su copia.
- `edits` (ficha) cuenta los guardados del autor después del primer envío desde actividad, con `count(DISTINCT creado_en)`. `version` es solo control de concurrencia: no mostrarla. Los mensajes EDITED_MESSAGE y ASSAYS_EDITED_MESSAGE se usan en ese conteo; no cambiarlos.
- En las listas, `q` busca solo códigos. En `/quotes`, created_from y created_to filtran por issue_date, la fecha de la columna Emisión.
- `GET /requests/{rid}/matrix` genera el Excel desde lo guardado con el mismo render que `sample-matrix/xlsx`. Mantener una sola implementación.
- La contraseña asignada por ADMIN es temporal (`cambiar_contrasena`). Hasta que el usuario elija la suya en `/auth/password`, `session()` responde 403 en las demás rutas.
- ADMIN y MANAGER editan el catálogo. `management/data` devuelve a MANAGER solo el catálogo.
- El autor cancela con motivo hasta que se aprueba alguna revisión de su cotización; después solo QUOTER (`has_approved_quote`, `cancel_blocked`). `cancellation` proyecta motivo, autor y fecha desde actividad.
- El 409 de cierre enumera solo los requisitos que faltan.
- `sql/limpieza_solicitudes.sql` conserva usuarios, empresas, catálogo, reglas y cotizaciones directas; sus PDF siguen en `cotizaciones/<id>/`.
- Pruebas en lab_lc_v16_unit_test y lab_lc_v16_migration_test.

## Esquema 15 · Fase 1, etapa 1

- SQL13 migra exclusivamente 14→15 y conserva los datos históricos. La instalación operativa es una acción manual y coordinada con la publicación de api y client.
- En Solicitud, los contactos y el despacho son copias declaradas por servicio. No alterar usuarios, empresas, código SOL, permisos ni cotizaciones a partir de estos textos. Respetar los obligatorios de REQUIRED_CUSTODY (solo datos del envío) al enviar y editar enviadas. Borradores parciales en los cuatro pasos. Conservar autor, instante y versión de cada envío en actividad.
- Código y nombre del proyecto se obtienen de AppControlHH al seleccionar. La procedencia se sugiere solo desde una ubicación inequívoca de solicitudes propias enviadas de esa empresa y proyecto. No consultar ubicaciones ajenas ni sustituir correcciones manuales.
- muestras.descripcion_muestra se protege como el resto de la declaración recibida. observaciones sigue siendo el comentario de campo. Conservar correspondencia de filas, columnas, totales y marca de borrador en PDF y Excel.
- Un respaldo privado PDF o imagen por solicitud, separado de informes y fotos del material. PUT y DELETE /requests/{rid}/custody exigen versión, CSRF, CLIENT autor y edición general permitida. GET solo autor y, después de enviar, ADMIN, MANAGER o QUOTER. El rol TECH por sí solo no accede al archivo ni al contacto. El prefijo existente de fotos de la solicitud permite al temporizador retirar también los archivos del borrador.

## Esquema 14

SQL12 actualiza 13→14 sin pérdida de datos. Solo la última revisión de una cotización puede editarse en su lugar: conserva número, código, emisor y fecha de creación, y reemplaza datos y PDF (el anterior se elimina tras confirmar la transacción). Ninguna revisión se elimina. El trigger `revisiones_cotizacion_protegidas` lo impone en PostgreSQL; `lab_runtime` solo tiene UPDATE sobre las columnas de contenido. La edición exige el sha256 vigente e idempotencia. La lista de Cotizaciones muestra el Cotizador (creado_por). Pruebas de esquema 14 en lab_lc_v14_unit_test y lab_lc_v14_migration_test.

## Esquema 13

SQL11 actualiza 12→13. Solo el autor CLIENT elimina un DRAFT abierto con versión vigente. El retiro elimina sus datos dependientes y conserva un registro mínimo para idempotencia y para reintentar la limpieza de su carpeta de fotos. Proteger solicitudes enviadas e historial de solicitudes activas también en PostgreSQL.

Registrar última conexión por cuenta después de autenticaciones, consultas y acciones completadas. Excluir comprobación de sesión y cierre de sesión. Administración es la única proyección pública de esa fecha y la muestra en America/Lima.

## Esquema 12

SQL10 actualiza 11→12 sin reinicio. La clave única de muestras incluye calicata o sondaje. El autor puede retirar pendientes o rechazados sin trabajo en solicitudes abiertas. Mantener versión y registrar el retiro y el motivo anterior en actividad. Cotizaciones toma la última revisión que cumpla los filtros. La plantilla de publicación se regenera desde el Word corregido y conserva la sanitización.

## Esquema 11 · muestras y fotografías

SQL09 actualiza 10→11 sin reiniciar datos. Las quince tablas incluyen fotos. Mantener fecha y hora de Lima separadas y el orden explícito. Nuevas declaraciones usan Suelo o Relave. Conservar los valores históricos y el código completo de la muestra. Serializar autoguardado con versión e identidad de fila estable. La vigencia manual participa en el cálculo, su confirmación y el PDF.

Autorizar fotos por solicitud, muestra y operación de recepción. Una foto global requiere acceso al conjunto representado. Usar el almacenamiento privado existente. Aislar las lecturas en memoria por sesión y limpiar tras escrituras.

## Actualización 10: cotizaciones y límites API

- SQL08 migra de 9 a 10, sin reinicio. SQL01 instala 13. Las tres tablas nuevas conservan reglas, series y revisiones inmutables. Heredar los permisos de ejecución mínimos, conservar bases lab_lc/lab_lc_v3 y publicar api y client coordinadamente desde VS Code.
- QUOTER es el único rol comercial. ADMIN asigna el permiso, sin obtener acceso al módulo. Cotizadores comparten historial y reglas. La búsqueda de origen solo devuelve enviadas abiertas con aprobados no cancelados. Mantener la privacidad de borradores, el alcance de rutas generales y flujo de laboratorio independiente.
- Calcular con Decimal y redondeo Excel. Revalidar IDs aprobados, reglas, tarifario, versión e idempotencia antes de emitir. Guardar PDF privado en cotizaciones/ y datos de cada revisión. No enviar correo, pedir aceptación ni alterar OT o ejecución.
- El PDF usa los elementos vectoriales exportados de Word en `api/data/quote-template.pdf`. `scripts/prepare_quote_template.py` prepara esa base sin marcadores ni cuentas. ReportLab rellena los campos y compone las tablas al emitir. Solo el backend lee QUOTE_BANK_ACCOUNTS_JSON. Excluir valores reales de Git, navegador, muestras y logs. Mantener el material de Extra fuera de publicación.
- Sesión opaca revocable, CSRF/origen y Function Key privada. 300 por IP/minuto por instancia del proxy, 120 por usuario/minuto compartido en PostgreSQL. Emisión 6/min, lectura e impresión de PDF 30/min, carga de informes 10/15 min. Conservar límites previos de autenticación. Devolver 429 con Retry-After. Contadores con pool separado y acotado.
- Pruebas de esquema 13 solo en bases ficticias locales lab_lc_v13_unit_test y lab_lc_v13_migration_test. Generar OpenAPI, Mermaid/SVG y diccionario desde la base ficticia.

## Antecedente 9: borradores y motivos públicos

- SQL07 migra de 8 a 9 sin eliminar datos. Solo permite NULL en solicitudes.proyecto_id, muestras.codigo_cliente y muestras.material. Los correlativos se conservan.
- DRAFT exclusivo autor. Guardado desde los cuatro pasos parcial, sin muestras obligatorias: omitir filas vacías y conservar parciales, validar valores introducidos y códigos repetidos. DTO DraftCreate/DraftEdit solo si el estado almacenado es DRAFT. Envío y edición enviada exigen declaración completa; comprobar otra vez bajo bloqueo. No inventar valores. Proyecto interno/ubicación/muestras completas obligatorios antes de enviar, ensayos opcionales.
- Estado visible Borrador derivado de status=DRAFT, no añadir estado_general=DRAFT. Filtro request_status=DRAFT privado, CREATED excluye borradores. can_cancel false y cancel409 en borradores.
- Motivos observar/cancelar visibles en Ensayos/Trabajo e Historial: state_reason/author/at proyectados desde actividad por IDs autorizados, consulta agrupada. Eventos nuevos públicos; históricos internos proyectados por lista de campos permitidos sin reescribir historial. No exponer otras notas/detalles; TECH conserva alcance propio.
- Indicaciones generales en columna Solicitudes y pie izquierdo del resumen junto a acciones; observaciones de muestra en Comentarios. React escapado, pre-wrap/overflow-wrap, sin bloques vacíos. Móvil apila acciones debajo. Solo búsquedas por nombre de Admin ignoran tildes mediante NFD/minúsculas.
- verify_schema9.py y los fixtures de esquemas 8 y 9 conservan las comprobaciones históricas. Las reglas de borradores siguen vigentes en el esquema actual.

## Alcance y trabajo

client: React JavaScript/Vite/Tailwind. api: Python 3.12/Azure Functions HTTP blueprints, SQLAlchemy y PostgreSQL. No sustituir persistencia por SQLite/memoria. No se requieren agentes adicionales. Conservar Referencia, configuraciones privadas, archivos PDF y cambios ajenos. No desplegar ni modificar bases reales sin autorización explícita; SQL de actualización se entrega para ejecución controlada.

La instrucción del usuario reemplaza Entra de la skill azure-fullstack-entra-postgres: contraseña Argon2id, sesión opaca y CSRF. No reintroducir MFA, Fernet, correo, invitaciones, activación ni JWT. Blob usa identidad administrada; autorización de usuarios sigue siendo propia.

## Datos y migraciones

Veinte tablas: empresas, usuarios, catalogo_ensayos, solicitudes, muestras, ensayos_muestra, informes, actividad, sesiones, limites_intentos, migraciones_esquema, reglas_cotizacion, cotizaciones, revisiones_cotizacion, fotos, conexiones_usuarios, borradores_eliminados, cadenas_custodia, numeracion_solicitudes y decisiones_cotizacion. Nombres físicos en español sin tildes, JSON compatible mediante schema_names.py. No traducción de SQL en runtime.

Local conserva lab_lc_v3; producción lab_lc. Esquema 16 independiente del nombre. 01 instala 16 en base vacía y 02 el catálogo oficial. 05 conserva las migraciones históricas 3→7. SQL06 es una actualización 7→8 explícita y destructiva autorizada: elimina solicitudes/muestras/ensayos/metadatos de informes/actividad asociada/catálogo; conserva empresas, usuarios, contraseñas, sesiones, límites, historial administrativo y correlativos. No elimina PDF físicos. Respaldar, exportar claves de informes, detener versiones anteriores y ejecutar como propietario con comprobación de versión/transacción; restablecer triggers antes de COMMIT. No ejecutar sobre bases reales desde pruebas. manage.py migrate NO ejecuta SQL06 ni el reinicio: solo base vacía o versión 16. SQL07 actualiza 8→9 y SQL08 actualiza 9→10 sin reiniciar datos. No ejecutar SQL05–14 después de instalación limpia. Publicación coordinada de ambos paquetes. Documentar la configuración bancaria nueva.

Catálogo oficial 58 registros con precio de ID_Ensayos A2:B59, LC-001…LC-058; excluir Trabajo de Campo/Oficina. USD positivo finito máximo2 decimales, método Por confirmar con laboratorio, activos. ADMIN y MANAGER editan todos los campos por UUID, no upsert por código. GET /catalog precio solo ADMIN/MANAGER; TECH/CLIENT reciben metadatos sin precio. Selector activo buscable por nombre/código/método y categoría, métodos visibles, selección múltiple, reutilizado en declaración/adiciones/lotes; mantener locks revisados, unicidad y límite40.

Economics dashboard solo ADMIN/MANAGER: agregación SQL completa sin límite de página; precio actual, una valoración por pareja muestra–ensayo. Completados aprobados conservan valor al cancelar solicitud; proyección solo aprobados abiertos de solicitudes APPROVED/CREATED. Mes y serie12meses en Lima, desgloses tipo/empresa snapshot. Editar precio recalcula importes históricos; no añadir precio histórico ni afirmar pagos/utilidad. TECH conserva carga propia sin economics.

solicitudes.proyecto_id es texto: código del catálogo AppControlHH.public.proyecto(id_proyecto,nombre) o EXTERNO para nuevas externas. No FK ni copia del catálogo. empresa_id es snapshot necesario; no cambiarlo al editar usuario. Retirar proyectos/miembros_proyecto y toda asignación de proyectos.

Una única empresa interna activa como máximo; ADMIN la elige. PROJECTS_DATABASE_URL exclusivamente privado del backend, permisos SELECT de dos columnas, pool y timeout acotados, transacción READ ONLY. Caída del catálogo no bloquea login ni recursos existentes. Validar código al crear/cambiar un borrador interno; no revalidar códigos históricos solo al consultar.

Distrito/provincia/departamento obligatorios al enviar y editar después del envío, opcionales al guardar DRAFT; NULL histórico permitido sin inventar ubicación. Sin titulo en solicitudes, API, búsquedas o documentos. Fecha objetivo entrega resultados y fecha_estimada_arribo opcionales. Coordenadas este y norte en muestras, siempre opcionales, números finitos opcionales; este seis y norte siete dígitos enteros, decimales admitidos. Validar coordenadas nuevas/modificadas; conservar precisión; no inventar datum/zona. No añadir datum/zona no solicitados. Recipientes entero positivo o NULL, peso kg positivo, máximo un decimal o NULL; datos recibidos separados. No reutilizar peso como cantidad ni convertir históricos automáticamente.

Una muestra mantiene identidad: no duplicarla al recibir. Declaración recibida protegida de edición/eliminación; ensayos añadibles antes de aprobación y, mediante edición específica, después de aprobar sin alterar ensayos ya aprobados ni muestras/cabecera. Mezclas en observaciones. Pareja muestra/ensayo única. historial/informes inmutables; documentos generados bajo demanda no añaden tablas.

## Reglas y permisos

- CLIENT solo redacta y accede a sus solicitudes, no a todos los clientes de su empresa ni a un proyecto entero. DRAFT exclusivo autor sin excepciones. TECH ve solicitudes con asignación, solo muestras/ensayos propios, informes de esas solicitudes. Roles acumulables conservan permisos expresos; CLIENT no amplía operaciones TECH.
- MANAGER global salvo borradores ajenos, recibe/OT/asigna/cancela ensayos/retoma/cierra. QUOTER (Comercial) revisa ensayos, cotiza y cancela solicitudes. ADMIN administra y consulta; para operar necesita rol adicional.
- Autor puede editar DRAFT/WAITING_ASSAYS/SUBMITTED/OBSERVED/APPROVED mientras esté abierta. Tras envío no cambia proyecto. Muestras recibidas conservan declaración e IDs. Edición con versión/bloqueo; lotes atómicos y bloqueos ordenados por UUID.
- Enviar sin todos los ensayos produce WAITING_ASSAYS. Completar selección pasa SUBMITTED. QUOTER revisa ensayos pendientes individualmente desde WAITING_ASSAYS/SUBMITTED/APPROVED, sin exigir ensayos en todas las muestras. Mezclar decisiones es atómico; rechazo exige motivo por ensayo. La primera aprobación lleva a APPROVED. Todos rechazados, sin aprobados ni pendientes, lleva a OBSERVED. Legacy approve devuelve409; no reintroducir aprobación global. Recepción MANAGER desde envío, TECH solo APPROVED y muestras propias. Corrección exige motivo; no invalidar material RUNNING/COMPLETED.
- codigo_ot manual por solicitud después de ≥1 muestra recibida, sin exigir recepción completa/conforme. Corrección con motivo. Cada ensayo nuevo empieza estado_revision=PENDING (APPROVED/REJECTED son decisiones). approved JSON se calcula. Solo QUOTER revisa cada ensayo, con auditoría. CLIENT autor reenvía explícitamente rechazados con versión, conservando IDs e historial; OBSERVED vuelve a envío. Mantener ensayos aprobados protegidos. Un rechazado sin trabajo se puede retirar o volver a solicitar. Motivo/fecha/actor se conservan en actividad pública sin nuevas tablas. Ninguna acción operativa en ensayos no aprobados. Asignar/start/resume requieren APPROVED+OT; start/resume además técnico y material OK, y start cotización aprobada o exenta. Observar/completar RUNNING histórico se conserva sin OT.
- Asignación independiente de estado, sin ASSIGNED/booleano persistido. allowed_actions servidor autoritativo, intersección en selección masiva. Retomar MANAGER conserva inicio. Cancelar/reanudar motivo. COMPLETED/CANCELLED terminal.
- Informes PDF privados inmediato tras carga, tamaño/estructura/contenido activo verificados; mantener límites 20 MiB/500 páginas. No revisión ni espera. Nuevas versiones inmutables, carga en APPROVED. Cierre requiere al menos un ensayo aprobado COMPLETED, muestras con ensayos definidos, sin revisiones pendientes, ensayos aceptados resueltos e informe. Rechazos resueltos no bloquean por sí solos.
- Etiquetas 95×68 mm, A4 2×4, separación 4 mm; datos declarados/recepción, código laboratorio único y recepción compartible. Solo recibidas/accesibles. Mostrar codigo_ot en esquina inferior izquierda, OT: — si falta. No añadir UR ni revisión.
- Dashboard agregación SQL completa por alcance, no resultados paginados. Recepción NOT_RECEIVED incluye enviadas pendientes de ensayos; TECH solo aprobadas propias. NO_OT independiente de material observado.

## Seguridad

Permisos de IDs en cada consulta, modificación y descarga. Perfil/roles/activo desde PostgreSQL por petición. Edición de usuario, contraseña o desactivación revoca sesiones; mantener ADMIN activo. Sesiones temporales distintas del historial.

No exponer hash_contrasena/hash_token/clave_archivo ni URL de conexiones. No logs de cookies/tokens/PDF/contraseñas. Notas internas filtradas; auditoría estructurada interna, descripción legible en UI. Validación central Pydantic extra=forbid y payloads por lista permitida.

APP_ENV=production exige HTTPS, PostgreSQL verify-full y Blob privado. Source URL verify-full en producción. Cookie Secure/HttpOnly/SameSite, Origin exacto/CSRF, límites de intentos persistidos. Sin credenciales del servidor en client, VITE_ ni almacenamiento de navegador.

## Arquitectura y comprobaciones

blueprints HTTP; services/workflow.py reglas; security.py alcance/sesión; services/projects.py origen de catálogo; storage.py archivos; documents.py PDF. Axios central, perfil/CSRF en memoria. URL conserva vista/filtros/pestaña/regreso seguro. Navegación superior, filtros sobre la tabla y acciones a la derecha; matriz horizontal editable.

Desde client: npm ci, npm run dev, npm run lint, npm test, npm run build. Desde api con entorno Anaconda Python3.12: pip install -r requirements-dev.txt, func start, pytest -q, ruff check/format acotados a código. No alterar local.settings.json privado para pruebas. TEST_DATABASE_URL solo base ficticia permitida; fixtures rollback. E2E cuenta privada ficticia. No contraseñas universales en SQL/código. Migración fixture schema_v3.sql solo pruebas.

scripts/export_contracts.py exporta desde esquema 16 instalado (solo lectura) diccionario completo README, Mermaid, schema-columns y OpenAPI. Regenerar SVG y verificar visualmente. README explica cada campo, instalación y reglas; docs/deployment.md actualización/publicación/respaldos; docs/verification.md resultados reales y pendientes.

Revisar .gitignore, .funcignore y client/.vscode/settings.json de forma independiente. Excluir entornos Windows, cachés, .local, secretos y PDF operativos. Incluir lockfiles, certificados públicos de api/certs y la base sanitizada de cotización `api/data/quote-template.pdf`. No alterar proxy/infra ya desplegada sin necesidad. Functions AuthLevel.FUNCTION; proxy privado App Service. No afirmar Azure verificado por pruebas locales.

## Presentación y contratos

Tipografía centralizada en variables --text-* de client/src/styles.css; inventario exacto de selectores en README. Usar Loading/NetworkLoading y distinguir vacío/error/carga. SearchSelect común, con teclado y opciones remotas paginadas; no extender el alcance autorizado en filtros. Cabeceras rojo claro, FilterPanel sobre la lista en todas las páginas (filas parejas según columns, plegado en móvil, filtrado automático con FilterInput y DateFilters, sin botón Buscar), sin columnas de acciones vacías ni alturas mínimas que desperdicien espacio.

Diseño homogéneo: las variables --space-card, --space-title, --space-field, --control-height, --radius-card, --muted, --line y --panel de styles.css rigen todas las tarjetas, títulos, formularios y paneles. Todo título de sección es un h2 de 20px; con dato o acciones al lado, usar .card-title, sin reglas de tamaño o margen por pantalla. Sin datos, usar siempre Empty, y mencionar filtros solo donde existan (WorkPanel distingue con bulk). Una regla por color de estado en .badge. Volver con BackLink. Texto con contraste mínimo 4,5:1.

Campos obligatorios: solo el «*» los distingue, no escribir «(opcional)» en las etiquetas. Lo pone Field cuando su control tiene required; pasar required a Field si la obligación viene de la API o de un botón desactivado. Fuera de Field, usar RequiredMark. Si la obligación depende de otro dato, la marca también. No escribir el «*» en el texto. Los filtros no lo llevan.

Miembros de personal ven autor y empresa snapshot en las cuatro listas. Estados CSV usan OR; otros filtros AND. Solicitudes: Estado Ensayo y Estado Solicitud separados; la ficha comparte conteos. Estado general persistido en estado_general, JSON request_status CREATED/CANCELLED/CLOSED; status sigue siendo etapa interna. Nunca almacenar conteos/listas de estados. ASSAY_STATUSES común en backend y frontend: PENDING_REVIEW,PENDING_EXECUTION,RUNNING,WAITING_ASSAYS,REJECTED,COMPLETED,CANCELLED,OBSERVED. Prioridad física CANCELLED, revisión REJECTED, revisión PENDING, ejecución aprobada. WAITING_ASSAYS cuenta muestras sin ensayos solo en CREATED. api/services/statuses.py centraliza CASE, conteos SQL y filtros; client/src/services/statuses.js etiquetas comunes. assay_counts calculado por alcance en SQL completo, no por página. Work incluye enviadas pendientes e historial; muestras sin ensayos son row_kind=sample_without_assays, id=null, sin selección/acciones/registro ficticio. TECH sin ampliación. Filtros nuevos assay_status/request_status; conservar legacy status/state/pending_assays y los filtros operativos de Recepción, con terminales excluidas.

Autor CLIENT (hasta que se aprueba una cotización) o QUOTER cancela solicitudes enviadas con version/reason obligatorios en actions cancel; ADMIN, MANAGER y TECH no cancelan sin ese rol. Lote atómico, preservar completados/rechazados y fechas/informes, auditar cada cancelación; no reabrir. Terminales bloqueadas en request_access para todas las escrituras; read/download/print autorizados permanecen. can_receive solo CREATED; can_print independiente del ciclo. Carga y recepción excluyen CANCELLED. Cerrar MANAGER exige al menos un completado y requisitos existentes; cierres históricos no se invalidan. Global reject legacy devuelve409, no confundir rechazo individual y cancelación de solicitud.

Fechas inclusivas Lima; Limpiar filtros, arriba a la derecha, quita todos los filtros y reinicia selectores/página; conserva vista, pestaña y orden. CLIENT externo puro no ve proyecto. Edición/revisión/reenvío de ensayos preserva las reglas v6, IDs, motivos y atomicidad. Mantener las veinte tablas del esquema 16.

Recepción usa Estado Recepción, no etiquetas de revisión/ejecución. `/requests?view=reception` añade reception_counts NOT_RECEIVED/OBSERVED/DAMAGED/INSUFFICIENT calculado en SQL con SAMPLE_SCOPE, sin joins que multipliquen muestras por ensayo. Sin OT se deriva de codigo_ot. Conservar condition NOT_RECEIVED/issues/NO_OT y los demás filtros; retirar status de URLs antiguas de /reception y reiniciar página sin cambiar permisos ni reglas de OT. La API conserva status para compatibilidad, pero la interfaz de Recepción no lo envía.

/reports es exclusivamente consulta/visualización/descarga. Carga solo desde Documentos de la ficha; mantener endpoint y permisos. q busca solo código de solicitud mediante ILIKE, nunca proyecto ni archivo; project independiente AND. No reintroducir selector de destino ni consultas para cargar desde /reports. El ajuste previo de Recepción/Informes no cambia esquema ni variables Azure; publicar ambos paquetes y probar recursos desplegados.

Cabecera nombre completo/empresa, organization_name en login/sesión; no editar nombres existentes. useErrorNotice/ErrorBox: aviso flotante en #notices, visible desde cualquier desplazamiento y sobre modales, 10s + fade500ms, botón Cerrar, reinicio en cada error repetido. Un solo ErrorBox por estado de error; inline solo para celdas. Acciones completadas: notifySuccess (services/notices.js), verde, 3s + fade500ms, solo tras la respuesta del servidor y nunca en el autoguardado. Si la pantalla queda sin contenido, dejar además un texto fijo. Estado de consulta separado del aviso; marcas inválidas hasta corregir. Coordenadas Este/Norte en mensajes y etiquetas. NumericInput recipientes increment1, peso0.1, rechazar más de un decimal sin redondear.

Pruebas v9 en bases ficticias lab_lc_v9_unit_test, lab_lc_v9_clean_test y lab_lc_v9_migration_test; Chrome sintético sin acceso a datos reales; no alterar bases operativas. Las comprobaciones históricas v8 usan su fixture dedicado.

Profundidades: mostrar dos decimales con DepthInput/formatDepth y documentos, preservar valor crudo al guardar. Enviar profundidades/pesos como cadenas decimales aceptadas por la API: no convertir el valor crudo a float JavaScript antes de validar/almacenar, ni permitir que se redondee un peso incompatible. Coordenadas opcionales e independientes por muestra; pegado admite dos columnas al final después de observaciones. Administración: búsqueda (usuarios nombre/correo, empresas nombre/RUC, catálogo nombre/código/norma) y estado, usuarios empresa/roles, catálogo categoría; pestaña/selección en URL. Regenerar diccionario, contratos, Mermaid/SVG y tipografía tras cambios.
