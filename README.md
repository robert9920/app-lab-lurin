# Laboratorio Lara Consulting · esquema 16

Aplicación de solicitudes, recepción, ensayos, informes y cotizaciones. React JavaScript, Vite y Tailwind CSS en `client`. Python 3.12 y Azure Functions HTTP en `api`. PostgreSQL como persistencia real. Interfaz en español y fechas de Lima.

## Comercial y aprobación de cotizaciones · esquema 16

Desde la versión 15, aplica [SQL 14](sql/14_comercial_aprobacion_cotizaciones.sql) antes de publicar. Ver [publicación](docs/deployment.md) y [pruebas](docs/verification.md). Donde una sección posterior describa un comportamiento distinto, vale esta.

**Flujo.** El cliente envía → Comercial aprueba o rechaza los ensayos → Comercial emite la cotización → el cliente la aprueba → el laboratorio inicia los ensayos → se carga el informe PDF → jefatura cierra.

| Acción | Quién |
|---|---|
| Aprobar, rechazar u observar ensayos y solicitudes | Comercial (`QUOTER`, antes «Cotizador») |
| Cancelar una solicitud, con motivo | Su autor, hasta que se aprueba una cotización; Comercial, siempre que esté abierta |
| Recibir, registrar OT, asignar, cancelar un ensayo, cerrar | Jefatura |
| Editar el catálogo de ensayos | Administración y jefatura |

- **Rol Comercial.** Ve todas las solicitudes enviadas y el módulo Cotizaciones. No ve borradores ni notas internas, y no entra a Inicio, Recepción ni Trabajo de laboratorio. Sin una cuenta con este rol nadie puede aprobar ensayos.
- **Datos del solicitante.** Los seis campos se muestran en gris y salen de la cuenta y su empresa. Un dato que falte aparece como «Sin registrar» y no impide enviar. Los corrige el administrador. Las solicitudes enviadas conservan los datos con los que se enviaron.
- **Editar solicitud.** El autor tiene siempre este botón mientras la solicitud esté abierta. Puede agregar muestras, ensayos y fotos y corregir el resto. Los ensayos aprobados no se quitan y su muestra no se elimina. Una muestra recibida conserva sus datos declarados. «Solicitar ensayos» ya no existe.
- **Excel de la cadena.** En «Resumen y muestras», el autor, jefatura, administración y Comercial descargan con «Exportar Excel» el mismo formato que descarga el cliente. «Descargar cadena» aparece solo si el cliente adjuntó su documento.
- **Código de solicitud.** `SOL-26-00000001`, consecutivo dentro de cada año de Lima. Los códigos anteriores se conservan. El número se asigna al guardar el borrador: si se elimina, ese número no se reutiliza.
- **Aprobación.** En la pestaña «Cotizaciones» de su solicitud, el cliente ve las revisiones, abre el PDF y aprueba o rechaza (con motivo) la última. Comercial puede registrar la aprobación recibida por otro medio y adjuntar un PDF o una imagen como evidencia. Las cotizaciones directas no pasan por aprobación.
- **Inicio de ensayos.** Sin cotización aprobada, el laboratorio puede recibir, registrar la OT y asignar, pero no iniciar. Los ensayos aprobados antes de la versión 16 no la necesitan. Jefatura ve solo el estado de la cotización, sin PDF ni importes.
- **Añadir ensayos.** Una revisión con respuesta ya no se edita. «Nueva revisión» permite sumar ensayos y mantiene bloqueados los que el cliente ya aprobó, que siguen en curso. Solo salen los que jefatura canceló.
- **Lista de Cotizaciones.** La primera columna es Solicitud. Incluye las solicitudes abiertas que aún no tienen cotización. Estado se puede filtrar: Ensayos por revisar, Por cotizar, Pendiente de aprobación, Aprobada, Rechazada, No requiere aprobación (directas) y Sin decisión. «Buscar por código» busca solo en los códigos de cotización y de solicitud; «Emitida desde/hasta» usa la fecha de la columna Emisión.
- **Ediciones de la solicitud.** La ficha muestra cuántas veces la editó el cliente desde el envío y la fecha de la última. Cada guardado cuenta una vez; también cuentan retirar un ensayo y volver a solicitarlo. No cuentan los borradores ni lo que hacen Comercial o el laboratorio. `version` es un contador interno para evitar cambios simultáneos y no se muestra.
- **Filtros.** Todas las listas usan el mismo panel sobre la tabla, se actualizan al elegir y tienen un solo botón, «Limpiar filtros», que conserva el orden y la pestaña.
- **Contraseñas.** El administrador puede generar una contraseña aleatoria al crear una cuenta o al restablecerla. Es temporal: el usuario elige la suya al ingresar (15 a 128 caracteres, con mayúscula, minúscula y número, distinta de la temporal). Las cuentas existentes conservan su contraseña.

## Fase 1 · Etapa 1 — Solicitud del cliente · esquema 15

Esta entrega cubre las dos páginas de «Software - cliente.pdf». Para una base en versión 14, aplicar primero [SQL 13](sql/13_solicitud_cadena_custodia.sql). Las reglas de recepción, OT, ensayos, informes y cotizaciones siguen vigentes.

1. **Datos del solicitante y del servicio.** La cuenta aporta empresa, RUC, contactos, cargo, correo y teléfono, sin edición en la solicitud. El número de solicitud o cadena del cliente es independiente del código SOL. La fecha de envío corresponde al despacho físico. Se exigen la referencia, la fecha, el responsable y su teléfono. El correo del responsable y el medio o guía son opcionales. Sin número o sin fecha se puede guardar un borrador.
2. **Muestras y ensayos.** La descripción física de la muestra es independiente de las observaciones de campo. Los comentarios anteriores permanecen en observaciones. Se conservan el orden, las marcas, los totales y las muestras sin ensayos. El PDF y el Excel incluyen la declaración, despacho, fechas, procedencia, indicaciones, los dos textos y las selecciones de la matriz. Exportan el contenido del formulario y señalan los borradores. El PDF agrupa hasta ocho columnas de ensayos por bloque y muestra el total general.
3. **Cadena y fotografías.** Adjuntar una copia firmada cuando exista una cadena en papel. El respaldo es opcional para el envío digital. Se admite un PDF de hasta 20 MiB o una imagen fija JPEG, PNG o WebP de hasta 10 MiB y 32 MP. Las fotos del material tienen su propio selector. Se puede descargar, reemplazar o retirar la copia mientras se edita la declaración. Si falla la carga, reintentar o descartar la selección. El borrador guardado conserva su identificador.
4. **Revisar y enviar.** Comprobar contactos, procedencia, despacho, archivo, fotos, muestras y ensayos. Se permiten borradores parciales en los cuatro pasos. Antes del envío se valida en el servidor la declaración persistida y se registra la cuenta que envió, el instante y la versión. Esta constancia es interna. El envío digital no requiere un adjunto. Los datos se consultan luego en Resumen y muestras.

Para clientes internos, AppControlHH aporta código y nombre del proyecto. Si existe una única procedencia completa en solicitudes enviadas por la misma cuenta para esa empresa y proyecto, se sugiere al seleccionar el proyecto con ubicación vacía. Se excluyen borradores y canceladas. Con proyectos nuevos, discrepancias o datos insuficientes se rellena manualmente. Distrito, provincia y departamento corresponden a las muestras y son editables. Ambas fechas de servicio son opcionales. Los clientes externos mantienen el flujo sin selector de proyecto.

La migración conserva las solicitudes históricas. Pueden leerse sin completar los campos nuevos. Al editar la declaración o enviar se aplican los requisitos actuales. El adjunto y los contactos quedan restringidos al autor y, después del envío, a jefatura, administración y Comercial. El técnico con asignaciones conserva su alcance de muestras y ensayos.

## Edición de la última revisión de cotización · esquema 14

Desde la versión 13, aplica [SQL 12](sql/12_edicion_cotizaciones.sql) antes de publicar. En el historial de una cotización, la revisión más reciente tiene el botón **Editar**. Abre el mismo editor con los datos guardados de esa revisión, sin reiniciar fecha de emisión ni «Elaborado por». Se pueden cambiar los datos del cliente, añadir o quitar ensayos, servicios y partidas EXT, y recalcular.

- **Reemplazo.** «Guardar y reemplazar PDF» pide confirmación y conserva el número de revisión, el código, quién la emitió y su fecha de creación. Reemplaza los datos y el PDF; la descarga devuelve el documento nuevo y el anterior se elimina del almacenamiento privado al confirmarse la transacción.
- **Trazabilidad.** El historial muestra «Editada por … · fecha (Lima)» y la actividad interna registra `QUOTE_REVISION_REPLACED`.
- **Reglas.** Solo se edita la última revisión, y si la solicitud de origen sigue admitiendo cotización (las mismas condiciones de «Nueva revisión», que se mantiene para generar R2, R3…).
- **Concurrencia.** `PUT /quotes/{qid}/revisions/{did}` exige `replace_sha256` con el sha256 del PDF vigente; si otra persona editó la revisión o emitió una nueva, responde 409. Reintentar con la misma `idempotency_key` recupera el mismo resultado. Comparte el límite de 6 emisiones por minuto.
- **Base de datos.** El trigger `revisiones_cotizacion_protegidas` sustituye a `revisiones_cotizacion_inmutables`: impide eliminar revisiones y modificar número, cotización, emisor o fecha. Solo admite cambios de contenido en la última revisión. `lab_runtime` recibe UPDATE solo sobre esas columnas de contenido.
- **Cotizador.** La lista de Cotizaciones añade la columna ordenable **Cotizador**: el nombre de quien emitió la primera revisión (`cotizaciones.creado_por`).

## Ordenamiento, rendimiento y limpieza · esquema 13 sin cambios

**Ordenamiento.** En las tablas de consulta, un clic en el nombre de la columna ordena de menor a mayor (A–Z, fechas antiguas primero), un segundo clic invierte el orden y un tercero vuelve al orden predeterminado.
- **Listas paginadas.** Solicitudes, Recepción, Trabajo de laboratorio, Informes y el historial de Cotizaciones se ordenan en PostgreSQL mediante `sort` y `dir` en la URL, y siempre respetan el alcance autorizado.
- **Tablas ya cargadas.** Administración, las muestras y los ensayos de la ficha, y las revisiones de una cotización se ordenan en el navegador.
- **Columnas sin orden.** Las insignias con varios conteos (Estado Ensayo y Estado Recepción) no tienen orden único.
- **Tablas excluidas.** Las tablas editables (matriz de muestras, partidas, editor y revisión de ensayos) conservan el orden declarado.

**Rendimiento.** Ver [la guía de publicación](docs/deployment.md): la concurrencia HTTP de Flex se fija manualmente en 4; el proxy reutiliza conexiones y comprime; la sesión escribe el último acceso como máximo una vez por minuto.

**Limpieza.** [sql/limpieza_datos_operativos.sql](sql/limpieza_datos_operativos.sql) deja solo el catálogo, las reglas de cotización y `admin@example.com`. Es destructiva y se ejecuta solo con respaldo, Functions detenida y como propietario. Los archivos se vacían aparte en Blob. [sql/limpieza_solicitudes.sql](sql/limpieza_solicitudes.sql) conserva empresas, usuarios, catálogo, cotizaciones directas y reglas de cotización, y borra todo lo demás, incluido el historial y las sesiones. Reinicia la numeración de solicitudes (SOL-26-00000001, con el año en curso) y deja el correlativo de cotizaciones en el mayor número directo conservado. No vacíes todo el contenedor después de este script: los PDF de las cotizaciones directas siguen en uso ([guía](docs/deployment.md)). La limpieza operativa deja el correlativo en 0.

## Borradores y última conexión · esquema 13

Desde la versión 12, aplica [SQL 11](sql/11_borradores_ultima_conexion.sql). En la ficha de un borrador guardado, su autor puede eliminarlo definitivamente después de confirmar. El registro mínimo del retiro impide el regreso del borrador por un reintento. La limpieza recorre su carpeta privada de fotos cada cinco minutos mientras el backend funciona.

Administración → Usuarios muestra la última conexión en hora de Lima. Se registran autenticaciones exitosas, consultas y acciones completadas. El instante queda disponible tras cerrar sesión. Las cuentas sin evidencia previa muestran «Sin registro».

## Cotizaciones y muestras · esquema 12

Desde la versión 11 aplica [SQL 10](sql/10_mejoras_muestras.sql). Cotizaciones muestra la emisión y la vigencia de la revisión más reciente que cumple los filtros. El rango de fechas se aplica a la emisión. Usa los selectores Cliente y Persona de contacto, cuyo nombre sale del campo Atención.

El código de muestra es único dentro de una solicitud y una calicata o sondaje. Una calicata vacía cuenta como un punto distinto. El autor puede retirar un ensayo pendiente o rechazado sin trabajo registrado de una solicitud abierta. El historial conserva el motivo de rechazo si existía. Las cotizaciones nuevas usan el bloque de firmas alineado.

## Registro de muestras · esquema 11

Con la base en versión 10 aplica únicamente [SQL 09](sql/09_registro_muestras.sql). En local usa lab_lc_v3 y reinicia Functions y Vite en las dos ventanas de Anaconda.

La solicitud guarda el borrador tras dos segundos sin cambios. **Guardado** confirma la escritura. Si vence la sesión, vuelve a identificarte con la misma cuenta en la pestaña abierta para recuperar las ediciones y fotos pendientes. El envío al laboratorio sigue siendo explícito.

En **Muestras y ensayos**, añade cada ensayo una vez y marca sus muestras. La fila inferior cuenta las asignaciones. Excel admite al final la fecha de muestreo AAAA-MM-DD y la hora local opcional HH:MM. **Fotografías** permite una global o una por muestra. Recepción conserva cada llegada por separado. Se admiten fotos fijas JPEG, PNG y WebP de hasta 10 MiB y 32 megapíxeles. La ficha muestra las fotografías autorizadas.

Jefatura puede seleccionar varios ensayos y aplicar una decisión común antes de guardar. En Cotizaciones, **Vigencia hasta** permite cambiar la fecha propuesta por las reglas o volver al cálculo automático.

## Cambios y compatibilidad

Producción conserva la base **lab_lc** y local **lab_lc_v3**. El esquema **16** contiene veinte tablas. Los nombres JSON existentes se conservan mediante `api/schema_names.py`. El proyecto es un código de texto en `solicitudes.proyecto_id`, sin FK entre bases. `empresa_id` conserva la empresa de la solicitud aunque después se cambie la empresa del autor.

El acceso sigue usando contraseña Argon2id, sesiones opacas y CSRF. El administrador crea usuarios y restablece contraseñas temporales, que el usuario cambia al ingresar; no se envían correos ni enlaces. Sin MFA, invitaciones ni FERNET_KEY. Fernet cifraba secretos de funciones retiradas y nunca intervino en el hash de contraseñas. No se puede recuperar una contraseña del hash.

## Cotizaciones

1. En Administración, concede **Comercial** (`QUOTER`) a quienes usarán el módulo. ADMIN y MANAGER no tienen acceso comercial por sí solos. Configura el cargo de cada usuario y el RUC en la empresa si quieres precargar estos datos.
2. En **Cotizaciones → Reglas**, revisa el prefijo y el último correlativo. La emisión no requiere ninguna confirmación previa. Los valores iniciales son `COT-26-` y `104`; con `0`, la próxima cotización será `COT-26-001`. Las reglas son compartidas y quedan auditadas. El último correlativo puede bajar, pero no por debajo del mayor número ya emitido con ese prefijo, para no repetir códigos.
3. En **Nueva cotización**, selecciona una solicitud abierta con ensayos aprobados o inicia una directa. Para una vinculada, selecciona los ensayos por muestra y añade servicios si corresponde. Las directas permiten partidas del tarifario y tercerización EXT con costo de proveedor, método, descripción, plazo y cantidad, todos opcionales. Sin costo, el precio es 0. La cantidad admite 0 o vacía; en ese caso el importe es 0 y el PDF deja la cantidad en blanco. El costo, margen, precio piso y motivo interno no aparecen en el PDF.
4. Completa cliente, fecha, muestras, masa mínima y plazo. **Calcular** muestra el resultado en USD con IGV, vigencia, masas de referencia y sugerencias de preparación/eliminación. El plazo máximo de las partidas más los días por muestra adicional se redondea hacia arriba. Puedes ajustar el plazo declarado. Las excepciones de descuento o precio piso requieren confirmación y motivo.
5. **Emitir PDF** guarda la revisión y abre el historial compartido. Descarga el documento para enviarlo por el canal habitual. Las revisiones mantienen el número de la serie y guardan todos los valores de emisión y su PDF privado. La última revisión puede editarse desde el historial; su PDF se reemplaza (ver «Edición de la última revisión de cotización»). Cambiar precios o reglas solo afecta futuras emisiones. La aprobación del cliente habilita el inicio de los ensayos incluidos.

El PDF reutiliza el diseño exportado de Word en `api/data/quote-template.pdf` y repite el encabezado de las tablas si las partidas pasan a otra página. La base distribuida carece de marcadores y datos bancarios. Functions rellena la tabla de pago desde el ajuste privado `QUOTE_BANK_ACCOUNTS_JSON`. El formato de la variable y los pasos de publicación están en [deployment.md](docs/deployment.md).

El catálogo conserva sus códigos y precios. SQL08 aporta datos técnicos de 53 equivalencias verificadas por nombre normalizado y utiliza los cuatro registros existentes de servicios. Cinco descripciones sin equivalencia demostrada requieren revisión manual. Administración permite editar plazos mínimo/máximo, masa de referencia para material menor a 1″, piso y clasificación de servicio. El cálculo usa los datos comerciales vigentes y congela los valores al emitir.

### Autenticación y límites de la API

Credencial de sesión opaca en cookie `HttpOnly`, `SameSite=Lax` y `Secure` en Azure. PostgreSQL valida vigencia, usuario activo y rol. La sesión es persistente y no caduca por inactividad. Termina al cerrar sesión o al revocarse, es decir, al editar el usuario, cambiar su contraseña o desactivarlo. La actividad y cada carga de la aplicación renuevan la cookie y el límite técnico de 400 días, que es el máximo que admiten los navegadores. `SESSION_IDLE_MINUTES` y `SESSION_HOURS` ya no se usan. Las escrituras requieren origen exacto y `X-CSRF-Token`. App Service agrega la Function Key en el proxy, fuera del navegador. La clave de Functions protege el acceso al servicio, mientras que la sesión y los permisos protegen los datos por usuario.

| Nivel | Cupo inicial |
|---|---|
| Proxy App Service, por IP e instancia | 300 peticiones por minuto a `/api`, y 60 por 15 minutos a `/api/auth`. |
| PostgreSQL, por cuenta | 10 intentos de login por correo cada 15 minutos, y 120 peticiones autenticadas por usuario por minuto. |
| PostgreSQL, operaciones costosas por usuario | 6 emisiones por minuto, 30 descargas o impresiones por minuto en conjunto, 10 cargas de informes cada 15 minutos. |

La API devuelve `429` con `Retry-After` expresado en segundos. Los contadores de PostgreSQL se comparten entre instancias y sobreviven a fallos de las operaciones. El cupo de IP del proxy es en memoria y se reinicia por instancia. Comprobar en Azure HTTPS y acceso de red a Functions.

### Actualizar el esquema de 9 a 10

Respalda base y archivos privados. Con la API detenida y la base en versión **9**, ejecuta solo [SQL 08](sql/08_cotizaciones.sql) como propietario. La migración conserva registros y correlativos. Verifica versión **10**, configura las cuentas bancarias en el backend y publica **api** y **client** desde VS Code. Para instalaciones nuevas, SQL01 instala directamente el esquema 16. No volver a ejecutar SQL06, que reinicia datos operativos. [Guía de publicación](docs/deployment.md)

## Antecedente: actualizar esquema 8 a 9

La actualización **conserva todos los datos y correlativos**. Azure sigue usando `lab_lc`; local `lab_lc_v3`.

1. Respaldar PostgreSQL, conservar los paquetes actuales y detener el backend durante el SQL y la publicación.
2. Comprobar `SELECT current_database(); SELECT max(version) FROM migraciones_esquema;`. Con versión **8**, ejecutar **`sql/07_actualizacion_borradores.sql` completo**, como propietario, de BEGIN a COMMIT. Si falla, ejecutar ROLLBACK antes de reintentar.
3. Verificar versión **9** y publicar **api** y **client** coordinadamente. No hacen falta variables, servicios Azure ni cambios de almacenamiento nuevos.
4. Probar guardar/recuperar borradores desde los cuatro pasos y consultar motivos de observación/cancelación con cliente y personal.

**No repetir SQL06:** reinicia datos y pertenece únicamente al antecedente 7→8. No ejecutar SQL01 ni demo sobre una base existente. SQL07 solo permite NULL en proyecto aún no seleccionado y código/material de muestras incompletas; mantiene once tablas, relaciones, unicidad de códigos informados, informes y auditoría.

### Borradores y comentarios

- Guardar borrador está disponible en los cuatro pasos. Conserva datos parciales, omite filas completamente vacías y permite guardar sin muestras. Los valores introducidos siguen validándose. Al enviar se exige proyecto interno, distrito/provincia/departamento y al menos una muestra completa (Muestra/Tipo); sus ensayos siguen siendo opcionales. Las solicitudes enviadas mantienen sus requisitos actuales.
- Estado Solicitud muestra **Borrador** cuando `status=DRAFT`. Es una presentación derivada: el campo físico estado_general y JSON request_status siguen CREATED/CANCELLED/CLOSED. El filtro `request_status=DRAFT` es privado del autor y CREATED excluye borradores. No se añade otro estado físico. Un borrador no puede cancelarse, tampoco por API.
- Después de guardar se abre la ficha; Editar solicitud recupera el progreso. Versiones y permisos se validan en servidor.
- Indicaciones generales aparece en el listado Solicitudes y al pie izquierdo del resumen junto a las acciones. Las muestras tienen columna Comentarios. Los textos conservan saltos de línea, se ajustan y no se interpretan como HTML; no se crean bloques vacíos.
- Observar/cancelar un ensayo muestra motivo, responsable y fecha junto al estado y en el historial del cliente. Los campos JSON `state_reason`, `state_reason_author` y `state_reason_at` se calculan desde actividad, incluidos eventos antiguos; no hay columnas nuevas ni modificación del historial. Las otras notas internas permanecen restringidas y TECH conserva su alcance.
- Las búsquedas por nombre de Usuarios, Empresas y Catálogo ignoran tildes y mayúsculas: Lucia encuentra Lucía. No se cambian nombres guardados ni otros buscadores.

## Antecedente: actualización 7 a 8 con reinicio autorizado

**SQL06 reinicia los datos operativos, conforme a la decisión aprobada.** Borra solicitudes, muestras, ensayos, metadatos de informes y su historial asociado, además del catálogo anterior. Conserva empresas, usuarios, contraseñas, sesiones, límites de acceso, historial administrativo y correlativos. No ejecutar sobre datos que se deban conservar sin un respaldo recuperable.

1. Respaldar PostgreSQL y PDF, conservar los paquetes anteriores y detener el acceso/backend anterior durante SQL y publicación.
2. En pgAdmin comprobar `SELECT current_database(); SELECT max(version) FROM migraciones_esquema;`: Azure **lab_lc**, local **lab_lc_v3**. Si está en 3–6, aplicar primero las secciones pendientes de SQL05 hasta 7; nunca repetir una sección instalada.
3. Antes del reinicio exportar `SELECT clave_archivo FROM informes;` para identificar los PDF anteriores. Con el propietario, en versión **7**, ejecutar **sql/06_actualizacion_catalogo_muestras.sql completo**, desde BEGIN hasta COMMIT. Es una sola transacción y exige exactamente versión 7; restablece las protecciones de informes/historial antes de finalizar. Si falla, ejecutar ROLLBACK y resolver la causa antes de reintentar.
4. Comprobar versión **8**, once tablas y `SELECT count(*) FROM catalogo_ensayos;` = **58**. Solicitudes/muestras/ensayos/informes estarán vacíos. `numero_solicitud` no se reinicia: los siguientes códigos continúan el correlativo anterior.
5. Publicar **api** y **client** coordinadamente; conservar variables, origen, proxy, TLS, identidad Blob y comandos de inicio. **No se necesitan nuevas variables ni servicios Azure.** No mezclar paquetes anteriores con esquema 8. No ejecutar SQL01, demo ni SQL06 otra vez sobre esta instalación.
6. Comprobar login conservado, precios, nueva solicitud sin título, coordenadas por muestra, selección de ensayos, aprobación, recepción e informe. Para revertir, restaurar conjuntamente base y paquetes anteriores.

`python manage.py migrate` instala una base vacía o reconoce el esquema 16. Las actualizaciones de una base anterior se ejecutan explícitamente. Los PDF físicos del reinicio histórico permanecen privados en Blob/carpeta local. Después de validar el respaldo, se pueden eliminar por separado únicamente las claves exportadas y que ya no estén referenciadas. La política de retención/versionado de Blob puede conservar versiones eliminadas.

## Catálogo y estimaciones económicas

SQL02 (base vacía) y SQL06 incorporan los **58 nombres y precios de ID_Ensayos**, hoja del Excel original `Referencia/Ensayos_Laboratorio_Lurin.xlsx`, filas A2:B59. Excluyen Trabajo de Campo y Trabajo de Oficina, sin precio. Códigos LC-001 a LC-058 en el orden del Excel; método inicial «Por confirmar con laboratorio», todos activos. Las categorías organizan las familias de ensayos y son editables. No se modifica el archivo de referencia.

ADMIN y MANAGER crean/editan por UUID código, nombre, método, categoría, precio y disponibilidad. Cambiar código mantiene la identidad; códigos duplicados devuelven conflicto. Precio obligatorio, positivo, finito, máximo dos decimales, en **USD**. Catálogo muestra Precio; los encabezados de Usuarios/Empresas/Catálogo son Permisos/Tipo Empresa/Categoría. Búsqueda y estado en las tres pestañas: Usuarios por nombre o correo, Empresas por nombre o RUC y Catálogo por nombre, código o norma. Usuarios añade empresa/rol y Catálogo categoría. Selectores buscables, roles OR, otros filtros AND; se conservan en URL.

Solo ADMIN/MANAGER reciben `price` en GET /catalog y `economics` en GET /dashboard. TECH conserva su dashboard operativo; CLIENT no recibe importes. Las estimaciones se agregan en PostgreSQL sobre todos los registros, sin límite de página. No representan cobros, pagos ni utilidad neta:

| Métrica USD | Definición |
|---|---|
| Completados acumulados | Suma del precio vigente por cada ensayo aprobado COMPLETED de solicitudes enviadas; incluye completados de solicitudes posteriormente canceladas. |
| Completados del mes | Misma suma, con completado_en dentro del mes actual en America/Lima. |
| Proyección | Precio vigente de ensayos APPROVED pendientes/en ejecución/observados, de solicitudes APPROVED con estado_general CREATED. Excluye solicitudes canceladas, ensayos rechazados y cancelados. |
| Serie mensual | Doce meses hasta el mes actual, por fecha de finalización en Lima; incluye meses con cero. |
| Distribución tipo/empresa | Valor completado, una vez por ensayo–muestra; usa la empresa conservada en la solicitud. |

**Se utiliza el precio actual, por decisión del proyecto:** editarlo recalcula también importes anteriores. No se almacena precio histórico en ensayos_muestra. El dashboard permite desplegar todas las categorías de las distribuciones.

## Instalación local con dos ventanas de Anaconda

Requisitos: Anaconda/Miniconda, PostgreSQL en ejecución, Python 3.12, Node.js 24 LTS y Azure Functions Core Tools v4. No se utilizan Docker, Azurite ni buzones de correo.

### Base vacía

En pgAdmin conectado a `postgres`, ejecutar `sql/00_create_database_local.sql` fuera de transacción. Cambiar a `lab_lc_v3` y ejecutar en orden `01_schema.sql`, `02_catalog.sql` y, solo para demostración, `03_demo.sql`. 01 instala directamente esquema 16. **No ejecutar 05–14 después de 01**: son actualizaciones para bases anteriores, y 06 reinicia datos. `04_runtime_permissions.sql` concede permisos a una cuenta PostgreSQL limitada opcional, distinta de los roles de usuarios del portal; quien utilice una cuenta existente debe revisar sus permisos. En Azure, el SQL 00 oficial crea `lab_lc`.

### Ventana 1: backend

```bat
cd /d C:\Trabajo\Laboratorio\App\app-lab-lc\api
conda create -n lab-lc python=3.12 -y
conda activate lab-lc
python -m pip install -r requirements-dev.txt
```

Solo en instalación nueva, copiar `local.settings.example.json` a `local.settings.json`. **No sobrescribir el archivo privado existente**. Configuración local:

```json
{
  "IsEncrypted": false,
  "Values": {
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AzureWebJobsStorage": "",
    "APP_ENV": "development",
    "DATABASE_URL": "postgresql+psycopg://USUARIO:CLAVE@localhost:5432/lab_lc_v3",
    "PROJECTS_DATABASE_URL": "postgresql+psycopg://LECTOR:CLAVE@localhost:5432/AppControlHH",
    "APP_ORIGIN": "http://localhost:5173",
    "STORAGE_MODE": "local"
  }
}
```

Las contraseñas PostgreSQL con caracteres reservados deben codificarse como componentes URL. No son las contraseñas de cuentas del portal. Ajustar host/puerto reales. Las variables del proceso prevalecen sobre local.settings.json; cerrar una ventana que contenga ajustes de otro entorno.

```bat
python manage.py migrate
python manage.py bootstrap
func start
```

`migrate` instala una base vacía o reconoce el esquema 16. Una base anterior debe actualizarse explícitamente según su versión, con respaldo y la aplicación detenida. `bootstrap` inicializa el administrador sin contraseña incorporada. Para datos ficticios: `python manage.py demo`, después `python manage.py password --email admin@example.com` y repetir para las cuentas a usar. `demo` rechaza lab_lc para proteger producción; si se desea una prueba pública con SQL ficticio, cargarlo manualmente y establecer contraseñas desde una ventana privada. Nunca cargar demostración sobre datos reales.

### Ventana 2: frontend

```bat
cd /d C:\Trabajo\Laboratorio\App\app-lab-lc\client
npm ci
npm run dev
```

Abrir **http://localhost:5173**. Vite reenvía `/api` a 127.0.0.1:7071. El origen debe coincidir exactamente con APP_ORIGIN; CORS no sustituye la protección de origen. Reiniciar ambos servidores al cambiar configuración o esquema.

### Variables privadas del backend

| Variable | Uso / valor |
|---|---|
| DATABASE_URL | Base de laboratorio: lab_lc_v3 local; lab_lc Azure. |
| PROJECTS_DATABASE_URL | Conexión de solo lectura a AppControlHH. Necesaria para seleccionar/validar nuevos proyectos internos. |
| APP_ENV | development local; production Azure. |
| APP_ORIGIN | Origen exacto del portal, sin ruta ni barra final. |
| STORAGE_MODE | local para desarrollo; azure obligatorio en Azure. |
| UPLOAD_DIR | Solo local: api/.local/uploads por defecto, fuera del frontend. |
| STORAGE_ACCOUNT_URL | Solo Azure: https://CUENTA.blob.core.windows.net. |
| STORAGE_CONTAINER | Contenedor privado lab-informes. |
| FUNCTIONS_WORKER_RUNTIME | python, para Functions local; runtime Flex configurado en el recurso. |
| AzureWebJobsStorage | Host de Functions; vacío en desarrollo exclusivamente HTTP, configuración propia en Azure. |

## Proyectos desde AppControlHH

El backend consulta **public.proyecto(id_proyecto, nombre)** mediante una segunda conexión, sin modificar esa base ni copiar un catálogo persistente. Las solicitudes guardan solo el código seleccionado. El selector muestra `id_proyecto - nombre`, busca por ambos sin distinguir mayúsculas y pagina resultados; un proyecto seleccionado se valida otra vez en el servidor. Los filtros de listas usan códigos de solicitudes existentes, sin depender del catálogo externo. El nombre externo no se congela ni se guarda como campo adicional en la solicitud.

La cuenta de lectura necesita CONNECT en AppControlHH, USAGE en public y SELECT en esas dos columnas. Ejemplo para un rol LOGIN existente `lector_proyectos`, ejecutado por el propietario conectado a AppControlHH:

```sql
GRANT CONNECT ON DATABASE "AppControlHH" TO lector_proyectos;
GRANT USAGE ON SCHEMA public TO lector_proyectos;
GRANT SELECT (id_proyecto, nombre) ON TABLE public.proyecto TO lector_proyectos;
```

No ejecutar estos GRANT sin sustituir la cuenta real. También puede utilizarse una cuenta ya autorizada; no se crean roles automáticamente. La aplicación ejecuta transacciones READ ONLY, timeout de consulta de tres segundos y un pool acotado. Una caída del origen muestra un error recuperable en el selector interno; login, listados, recepción y documentos existentes siguen usando lab_lc. Los nuevos clientes externos no consultan el origen y reciben el código EXTERNO desde el servidor. Nunca poner PROJECTS_DATABASE_URL en client ni como VITE_.

## Solicitudes y trabajo del laboratorio

- **Datos generales:** proyecto solo para la empresa interna; distrito, provincia y departamento obligatorios. Fecha objetivo entrega resultados, fecha estimada arribo muestra e indicaciones opcionales. No existe nombre/título de solicitud; se identifica mediante su código. Las coordenadas se declaran por muestra, ambas opcionales e independientes. No se asume zona UTM ni sistema geodésico a partir de estos números.
- **Matriz de muestras:** una fila por muestra, hasta 200. Calicata/sondaje, profundidades, coordenadas, descripción y observaciones de campo opcionales; Muestra y Tipo de muestra obligatorios. Recipientes: entero positivo o desconocido; peso: kg positivo, máximo un decimal o desconocido. Añadir ensayo abre un selector por nombre/código/método y categoría, con métodos visibles, solo ensayos activos y selección múltiple. Las selecciones aprobadas siguen protegidas. Máximo 40 ensayos por muestra. Cada columna de ensayo muestra el nombre en horizontal y el método debajo, si lo tiene. El valor inicial del catálogo «Por confirmar con laboratorio» se trata como método sin definir: no se muestra en la matriz ni en las exportaciones. El ancho de cada columna se ajusta arrastrando el borde derecho de su cabecera, o con las flechas izquierda/derecha cuando el borde tiene el foco. El doble clic restablece el ancho. Las columnas fijas (Fila, Calicata/sondaje y Muestra) se recolocan según los anchos elegidos. Los anchos solo duran mientras la página sigue abierta y no se guardan. Tiene dos botones pequeños: «Asignar a todas» y «Quitar columna», que retira el ensayo de todas las muestras y no está disponible si ya hay una revisión. Se conserva la duplicación de filas y se retiró el pegado desde Excel. «Exportar PDF» y «Exportar Excel» descargan la tabla tal como está en pantalla, aunque no esté guardada, mediante `POST /sample-matrix/{pdf|xlsx}` (solo CLIENT). El servidor genera el PDF con ReportLab y el .xlsx con la biblioteca estándar de Python.
- **Envío:** se admiten muestras sin ensayos. La etapa interna es WAITING_ASSAYS si alguna muestra carece de ensayos o SUBMITTED cuando todas los tienen. Estas etapas controlan envío, privacidad y recepción; no son el Estado Solicitud visible. Los conteos muestran por separado revisiones pendientes y muestras sin ensayos.
- **Edición:** el autor CLIENT puede editar mientras la solicitud esté abierta, también después de enviar y de aprobar. Desde el envío, el proyecto no cambia. Una muestra recibida conserva su identidad y datos declarados: no se elimina ni se modifica; se pueden incorporar ensayos y fotos. Cambios concurrentes devuelven conflicto para recargar antes de reintentar.
- **Recepción:** jefatura recibe solicitudes enviadas, incluso pendientes de ensayos. TECH recibe solo muestras asignadas de solicitudes aprobadas. Recipientes y peso recibidos son datos independientes de los declarados; fecha/hora y transporte se aplican al grupo seleccionado. Recepciones parciales y correcciones mantienen historial y motivo.
- **OT:** botón Generar OT en Recepción, exclusivo jefatura; código manual normalizado. Requiere al menos una muestra recibida, aunque esté observada/dañada/insuficiente y falten otras. No habilita por sí sola material no conforme. Cambiar una OT exige motivo. Un único texto por solicitud; no se crea tabla de órdenes.
- **Revisión individual:** «Revisar ensayos», exclusivo de Comercial, permite aprobar o rechazar cada ensayo pendiente, guardar decisiones distintas juntas o revisar uno solo. Rechazar exige motivo; los no seleccionados continúan pendientes. La primera aprobación lleva la solicitud a APPROVED. Si todos se rechazan, sin ninguno aprobado ni pendiente, queda OBSERVED. Los nuevos y los rechazados no pueden asignarse ni ejecutarse; el trabajo aprobado continúa. Revisión y ejecución son campos distintos; asignación sigue derivándose de tecnico_id.
- **Estados:** pendiente ámbar, ejecución azul, observado rojo, completado verde, cancelado gris. Responsable/jefatura pueden observar/completar solamente después de iniciar. Solo jefatura cancela o retoma con motivo; retomar conserva la fecha inicial. La selección masiva muestra solo acciones válidas para todos y es atómica.
- **Informes:** PDF privado, máximo 20 MiB/500 páginas, sin cifrado ni contenido activo. Técnicos/jefatura cargan en solicitudes aprobadas; disponibilidad inmediata para usuarios autorizados. Cada carga conserva un archivo y versión. Las comprobaciones técnicas no son un escáner antimalware. Cierre separado de jefatura: al menos un ensayo aprobado completado, todas las muestras con ensayos definidos, ensayos aceptados resueltos, sin decisiones pendientes e informe disponible. Los rechazos resueltos no bloquean por sí solos el cierre.
- **Actas y etiquetas:** bajo demanda, sin almacenamiento histórico adicional. Etiquetas A4, 95×68 mm, 2×4, separación 4 mm; tamaño real/100 %, ocho por página. Código recepción compartible y código laboratorio único; ambos manuales obligatorios al recibir. Se conservan cliente, código proyecto, muestra, punto y profundidad; sin UR; la esquina inferior izquierda muestra OT: codigo_ot o OT: — si aún no existe.

### Revisar ensayos

El autor agrega o cambia ensayos con «Editar solicitud». `PUT /requests/{rid}/assays` se conserva para páginas abiertas durante la publicación.

Solo QUOTER puede usar `POST /requests/{rid}/assays/review` con `version` y `decisions: [{task_id, decision, reason}]`. `decision` admite APPROVED o REJECTED; cada rechazo requiere motivo. Se validan pertenencia, duplicados, revisión pendiente, permisos y versión antes de guardar el conjunto en una única transacción. La antigua acción global `approve` devuelve 409 e indica que se debe seleccionar cada ensayo. ADMIN y MANAGER necesitan el rol adicional Comercial para revisar.

El autor CLIENT ve decisión y motivo, también en el historial, con responsable y fecha. «Volver a solicitar» usa `POST /requests/{rid}/assays/resubmit` con `version` y `task_ids`. Reutiliza los mismos registros rechazados, conserva auditoría y vuelve su revisión a PENDING. Una solicitud OBSERVED vuelve a WAITING_ASSAYS si tiene muestras sin ensayos o a SUBMITTED en caso contrario. Cada reenvío requiere otra decisión; una solicitud con trabajo aprobado conserva APPROVED.

JSON mantiene `approved` calculado desde `review_status=APPROVED`, e incorpora `review_status`, `review_reason`, `can_review` y `can_resubmit`. `unapproved_count` cuenta solo revisiones pendientes de ensayos operativamente PENDING; un rechazo resuelto no es «por aprobar». El motivo no añade columnas: procede de eventos públicos de `actividad`. La carga del dashboard solo cuenta ensayos aprobados abiertos.

### Filtros, coordenadas y carga

Solicitudes/Recepción/Trabajo/Informes muestran solicitante y empresa a ADMIN/MANAGER/TECH, usando la empresa conservada en la solicitud. Los parámetros `requester` y `organization` son UUID; las opciones paginadas de `/filter-options?kind=requester|organization&view=requests|reception|work|reports&q=...` respetan el mismo alcance. Los filtros **Estado Ensayo** de Solicitudes y Trabajo de laboratorio comparten `assay_status` CSV: `PENDING_REVIEW` (Por aprobar), `PENDING_EXECUTION` (Pendiente Ejecución), `RUNNING` (En Ejecución), `WAITING_ASSAYS` (Pendiente Ensayos), `REJECTED`, `COMPLETED`, `CANCELLED` y `OBSERVED`. OR dentro de cada selección y AND entre filtros. La tabla Solicitudes muestra cada cantidad distinta de cero; WAITING_ASSAYS cuenta **muestras** sin ensayos solo en solicitudes CREATED, no ensayos ficticios. Una fila real cuenta una sola vez: ejecución CANCELLED tiene prioridad, luego revisión REJECTED, revisión PENDING y ejecución aprobada. No mostrar Pendiente y Rechazado simultáneamente. En Work las muestras sin ensayos son filas informativas `row_kind=sample_without_assays`, `id=null`, sin selección ni acciones; la paginación cuenta todas las filas, pero el encabezado distingue ensayos reales. Incluye trabajo enviado pendiente de revisión, aprobado e histórico; excluye borradores. TECH sigue limitado a sus asignaciones y no accede a esas muestras sin ensayos.

**Estado Solicitud** usa `request_status=CREATED,CANCELLED,CLOSED` y corresponde a `solicitudes.estado_general`: Creado, Cancelado o Cerrado. El estado no cambia al revisar o ejecutar ensayos. JSON `status` conserva la etapa interna `estado_solicitud`; `assay_counts` se calcula en SQL sobre todas las filas autorizadas, sin guardar contadores. La ficha reutiliza el resumen del listado. La API conserva `status`, `state` y `pending_assays` para consultas antiguas; Recepción conserva sus filtros operativos, excluyendo solicitudes canceladas. Los enlaces internos de carga usan el nuevo `assay_status`.

`created_from` y `created_to` incluyen los días completos en America/Lima; filtran creación de solicitud. URL conserva filtros y paginación. «Limpiar filtros» quita todos los filtros, incluido pending_assays, vuelve a página 1 y reinicia las búsquedas de selectores; conserva la sección y el orden. En Solicitudes y Recepción, `q` busca solo en el código de solicitud. Solicitudes muestra Fecha de creación en Lima y conserva Fecha objetivo entrega resultados. El cliente externo sin roles operativos no ve Proyecto.

**Recepción** muestra «Estado Recepción»: cantidades de muestras sin recibir, observadas, dañadas e insuficientes, más «Sin OT» cuando falta `codigo_ot`. Pueden coexistir varios indicadores; no representan aprobación ni ejecución de ensayos. `/requests?view=reception` devuelve `reception_counts` con `NOT_RECEIVED`, `OBSERVED`, `DAMAGED` e `INSUFFICIENT`, calculados en PostgreSQL y limitados a las muestras accesibles (TECH: asignadas). El único selector de estado en esta página es «Estado de recepción»: `condition=NOT_RECEIVED`, `issues` o `NO_OT`; los demás filtros se conservan. La interfaz retira `status` de enlaces antiguos de Recepción y reinicia su página, conservando las demás selecciones. Las reglas de recepción/OT y las exclusiones de solicitudes terminales no cambian.

**Informes** (`/reports`) sirve para consultar, visualizar y descargar versiones ya cargadas. La carga de PDF permanece en **Documentos**, dentro de la solicitud, con los permisos actuales. «Buscar por código» usa `q` para coincidencias parciales únicamente en código de solicitud sin distinguir mayúsculas; no busca proyecto ni nombre de archivo. Proyecto conserva su filtro independiente (`project`), combinado con los demás mediante AND. Estos ajustes no requieren SQL ni nuevas variables o servicios Azure; publicar API y frontend coordinadamente. El esquema actual es 8.

Coordenadas opcionales e independientes: este `100000 ≤ valor < 1000000`, norte `1000000 ≤ valor < 10000000`, números finitos con decimales permitidos. Es validación de formato, no de posición, zona ni datum. Se guardan en muestras, no en solicitudes; el reinicio autorizado no migra coordenadas antiguas. Profundidad cero sigue siendo válida y es independiente de esta regla.

`Loading` distingue carga de vacío y error; `NetworkLoading` indica consultas y descargas en curso. Los listados conservan sus datos mientras se actualizan. Los controles de envío usan `busy` para impedir envíos duplicados. Los avisos de error usan `useErrorNotice` y `ErrorBox`: flotan arriba de la ventana, sobre cabecera y modales, en cualquier posición de la página; duran 10 segundos más 500 ms de desvanecimiento y se pueden cerrar antes; un nuevo error idéntico reinicia el plazo. Solo los mensajes de celda (`inline`) permanecen junto a su campo. Las acciones completadas se confirman en el mismo lugar, en verde, durante 3 segundos (`notifySuccess`); el aviso se conserva al cambiar de pantalla y el autoguardado no lo usa. Las marcas de campos inválidos permanecen hasta corregirse. El estado de fallo de una consulta se conserva separado del aviso: desaparecer no inicia otra carga. Los selectores y consultas recuperables permiten reintentar.

### Cabecera y controles numéricos

La cabecera muestra el nombre completo registrado y la empresa debajo, sin etiquetas de rol añadidas ni truncamiento; en móvil permite varias líneas. Inicio de sesión y sesión incluyen `organization_name`. Los nombres existentes no se editan automáticamente: un texto como «cliente interno» que forme parte del nombre registrado seguirá apareciendo hasta que el administrador lo cambie.

`NumericInput` se usa en recipientes/peso de declaración y recepción. Recipientes: mínimo 1, entero e incremento 1. Peso: positivo e incremento 0.1 kg, con máximo un decimal tanto declarado como recibido; valores incompatibles se rechazan sin redondear. `DepthInput` muestra las profundidades con dos decimales al salir del campo y permite editar la precisión original al enfocarlo: 5 se ve 5.00; 5.12345 se presenta 5.12 pero se almacena sin cambiar. Resúmenes, actas y etiquetas usan dos decimales para presentación.

### Cancelar y cerrar solicitudes

El autor CLIENT o Comercial (QUOTER) puede enviar `POST /requests/{rid}/actions` con `{version, action: "cancel", reason}`. El motivo es obligatorio. Desde que se aprueba cualquier revisión de su cotización (por el cliente o por Comercial con evidencia), el autor ya no puede cancelar: recibe 409 y la ficha le indica que contacte al área comercial, aunque exista una revisión posterior pendiente o rechazada. Comercial conserva la opción. El motivo, el autor y la fecha quedan en Historial y se muestran arriba de la ficha (`cancellation`). Se bloquea la solicitud y se cancela en una transacción todo ensayo abierto no rechazado; se conservan completados, rechazos, responsables, fechas, informes e historial. Los demás roles no pueden cancelar solicitudes. DRAFT permanece exclusivo de su autor, incluso cancelado. No hay reapertura.

Cancelar impide edición, recepción, revisión, reenvío, OT, carga de nuevos PDF, comentarios y ejecución; no impide consulta autorizada ni descargas o impresión. La solicitud sale de recepción y carga operativa. La antigua acción global reject devuelve409 para indicar Cancelar solicitud o revisión individual; el rechazo de un ensayo no cancela la solicitud.

Cerrar corresponde solo a MANAGER: al menos un ensayo aprobado COMPLETED, ninguna muestra sin ensayos, ninguna revisión/trabajo aceptado pendiente e informe disponible. Rechazos resueltos y ensayos cancelados no bloquean por sí solos el cierre, pero todos cancelados sin completados no permiten cerrar. Una solicitud cerrada no se puede cancelar. Los cierres históricos se conservan.

Antecedente de migración: SQL 6→7 añade únicamente `estado_general` (text, NOT NULL, default CREATED, CHECK de tres valores). CLOSED interno se convierte en CLOSED general y REJECTED global anterior en CANCELLED; sus ensayos abiertos no rechazados se cancelan con auditoría de migración. No se modifican fechas, decisiones, archivos ni resultados completados. Los demás quedan CREATED. No se añaden tablas, servicios ni variables Azure.

## Permisos y privacidad

| Rol | Alcance |
|---|---|
| CLIENT | Redacta, consulta y descarga exclusivamente sus solicitudes; empresa interna selecciona catálogo y externa usa EXTERNO. |
| TECH | Solicitudes con ensayos asignados, solo sus muestras/ensayos, informes de esas solicitudes; dashboard personal. |
| MANAGER | Consulta global excepto borradores ajenos; recepción, OT, operaciones de laboratorio, cierre y catálogo. Estado de la cotización sin importes. |
| QUOTER (Comercial) | Solicitudes enviadas en consulta, revisión de ensayos, cancelación con motivo, cotizaciones y registro de la aprobación del cliente. |
| ADMIN | Usuarios, contraseñas, empresas, catálogo y consulta/dashboard global excepto borradores ajenos; operar requiere rol adicional. |

Los roles son acumulables: CLIENT adicional permite redactar y leer sus solicitudes, sin ampliar operaciones de TECH sobre muestras ajenas. Los borradores pertenecen exclusivamente al autor. No existe asignación por proyecto; seleccionar un código de proyecto no concede acceso a solicitudes de otra persona. Consultas, descargas y operaciones validan permisos en el servidor en cada petición. Empresa de usuario y de solicitud son entidades distintas; cambiar la cuenta no cambia registros históricos.

Administración permite editar nombre, correo, teléfono opcional, empresa, roles y cuenta habilitada. Cambios de cuenta/permisos y contraseña revocan sesiones. Empresas se editan y como máximo una activa puede ser interna. El último administrador activo no puede deshabilitarse ni perder su rol.

La interfaz mantiene filtros y pestañas en URL. Navegación superior, filtros a la derecha y acciones de ensayos junto a la tabla; en pantallas pequeñas se reorganizan. Muestras sin recibir abre Recepción con NOT_RECEIVED; NO_OT identifica solicitudes que todavía necesitan OT. Las métricas se agregan en PostgreSQL sobre todo el conjunto autorizado, sin depender de la página ni estimar horas.

## Cómo funciona sesiones

Cada login correcto inserta una credencial temporal cuyo token original solo está en una cookie HttpOnly. PostgreSQL guarda su hash; usuario_id identifica la cuenta, creado_en el login, ultimo_acceso la actividad y vence_en el límite absoluto. Cerrar sesión elimina el registro; cambio de contraseña, edición de accesos/deshabilitación y limpieza de vencidas también lo eliminan. actividad conserva el historial permanente. Diagnóstico sin hashes:

```sql
SELECT u.correo,s.creado_en,s.ultimo_acceso,s.vence_en
FROM sesiones s JOIN usuarios u ON u.id=s.usuario_id
ORDER BY s.creado_en DESC;
SELECT current_database(), inet_server_port();
```

## Verificación y documentación

```bat
cd api
python -m pytest -q
python -m ruff check blueprints services tests config.py database.py errors.py function_app.py http_helpers.py manage.py security.py validation.py
cd ..\client
npm run lint
npm test
npm run build
```

Las pruebas PostgreSQL requieren TEST_DATABASE_URL apuntando exclusivamente a una base ficticia admitida con esquema 16, por ejemplo lab_lc_v16_unit_test. E2E usa LAB_E2E_URL y LAB_E2E_PASSWORD privados y cuentas ficticias. No usar bases reales. Resultados y limitaciones: [docs/verification.md](docs/verification.md). Contrato: [docs/openapi.json](docs/openapi.json). ERD: [Mermaid](docs/database.mmd) y [SVG](docs/database.svg). Publicación y actualización de Azure: [docs/deployment.md](docs/deployment.md).

`scripts/verify_schema9.py` verifica instalación limpia y migración8→9 sin pérdida de registros usando únicamente lab_lc_v9_clean_test y lab_lc_v9_migration_test, vacías y locales. Configurar TEST_CLEAN_DATABASE_URL y TEST_MIGRATION_DATABASE_URL privados. Comprueba columnas, todos los registros, correlativos, versión y triggers, y rechaza repetir la migración.

`scripts/verify_schema8.py` conserva la comprobación histórica de instalación8 y reinicio7→8 usando su fixture de esquema8. Reproduce instalación y reinicio usando exclusivamente dos bases locales **vacías** creadas previamente: `lab_lc_v8_clean_test` y `lab_lc_v8_reset_test`. Configurar privadamente `TEST_CLEAN_DATABASE_URL` y `TEST_MIGRATION_DATABASE_URL` para esas bases y ejecutar con el entorno Python del backend. No acepta nombres operativos, servidores remotos ni bases ya pobladas; verifica cuentas, contraseñas, sesiones, correlativos, triggers y coherencia de columnas. No crea ni elimina bases. `scripts/verify_migration.py` corresponde solo al antecedente SQL05 (3→7).

Git, VS Code App Service y Functions tienen exclusiones independientes. No publicar .env, local.settings.json, .local, PDF locales, cachés, entornos ni node_modules Windows; sí lockfiles y certificados públicos. El frontend publicado requiere dist más server.mjs y sus dependencias; npm run build no crea un ZIP ni agrega el proxy. Se mantienen las configuraciones de despliegue existentes. Esta actualización 6→7 solo necesita el nuevo bloque SQL y ambos paquetes; no cambia conexiones, permisos de infraestructura ni variables Azure.

Los controles de aplicación no son una garantía absoluta de seguridad de Azure. Mantener HTTPS, verify-full, Blob privado, copias y restauración coordinada con los informes; probar la nueva entrega en los recursos reales antes de habilitar usuarios.

<!-- TYPOGRAPHY:START -->
## Dónde cambiar el tamaño de cada texto

Todos los tamaños de la web están en **client/src/styles.css**. Al principio, las variables `--text-*` definen la escala en **píxeles CSS**, independiente del zoom del navegador. Para cambiar un grupo completo, modifica su variable; para un texto concreto, modifica la regla del selector indicado abajo. Las reglas posteriores y los contextos responsive pueden prevalecer sobre las generales. Los textos sin tamaño explícito heredan el de su contenedor; la base es 15 px.

| Texto / componente | Control principal |
|---|---|
| Texto general, todas las páginas | `:root` → `--text-body` (15 px) |
| Títulos PageHead / ui.jsx | `h1`, `.page-head` y reglas responsive; 32 px general |
| Títulos de sección, todas las páginas | `h2` y `.card > h3` → `--text-heading` (20 px); subtítulos `h3` → `--text-subheading` (16 px) |
| Campos y botones / Field, Button, SearchSelect | `.field`, `.btn`, `.search-select`, `.select-popover`; controles 14 px |
| Tablas / Dashboard, WorkPanel, ReportsPage, RequestDetail, Admin | `th`, `td`, `.table-scroll`, `.table-link`; encabezados 14 px |
| Matriz / RequestForm | `.sample-matrix`; encabezados 14 px, datos según control |
| Estados / Badge, RequestBadges | `.badge`, `.status-stack` |
| Navegación y usuario / App.jsx | `.workspace-nav a`, `.user-block`, reglas móvil |
| LABORATORIO LURÍN / App.jsx | `.portal-header .brand span` → `--text-brand` (11 px) |
| Pie izquierdo y derecho / App.jsx | `.workspace-footer`, `.workspace footer` → `--text-tiny` (12 px) |
| Indicadores y gráficos / Dashboard.jsx | `.metric-value`, barras y leyendas: inventario de reglas debajo |
| Inicio de sesión / Login.jsx | selectores `.login-*` y sus excepciones responsive |
| Carga y errores / ui.jsx | `.loading-state` → 14 px; `.error-box` → 16 px |

Escala central: --text-brand = 11px; --text-tiny = 12px; --text-small = 13px; --text-control = 14px; --text-body = 15px; --text-subheading = 16px; --text-heading = 20px; --text-title-small = 27px; --text-metric = 29px; --text-title-medium = 31px; --text-title = 32px; --text-hero-small = 36px; --text-hero = 56px.

### Inventario exacto de declaraciones (en orden del archivo)

| Selector | Contexto | Variable | Tamaño | Línea CSS |
|---|---|---|---|---|
| `:root` | General | `--text-body` | 15px | [42](client/src/styles.css#L42) |
| `h1` | General | `--text-title` | 32px | [81](client/src/styles.css#L81) |
| `h2` | General | `--text-heading` | 20px | [89](client/src/styles.css#L89) |
| `h3` | General | `--text-subheading` | 16px | [99](client/src/styles.css#L99) |
| `small` | General | `--text-small` | 13px | [106](client/src/styles.css#L106) |
| `p.muted` | General | `--text-control` | 14px | [144](client/src/styles.css#L144) |
| `.eyebrow` | General | `--text-tiny` | 12px | [156](client/src/styles.css#L156) |
| `.btn` | General | `--text-control` | 14px | [173](client/src/styles.css#L173) |
| `.brand span` | General | `--text-brand` | 11px | [249](client/src/styles.css#L249) |
| `.nav-caption` | General | `--text-tiny` | 12px | [255](client/src/styles.css#L255) |
| `.sidebar nav a` | General | `--text-control` | 14px | [271](client/src/styles.css#L271) |
| `.secure-note` | General | `--text-small` | 13px | [293](client/src/styles.css#L293) |
| `.secure-note small` | General | `--text-tiny` | 12px | [297](client/src/styles.css#L297) |
| `.user-block` | General | `--text-small` | 13px | [305](client/src/styles.css#L305) |
| `.user-block small` | General | `--text-tiny` | 12px | [319](client/src/styles.css#L319) |
| `.avatar` | General | `--text-small` | 13px | [331](client/src/styles.css#L331) |
| `.topbar` | General | `--text-small` | 13px | [346](client/src/styles.css#L346) |
| `.page-head p` | General | `--text-control` | 14px | [384](client/src/styles.css#L384) |
| `.welcome-banner h2` | General | `--text-title-medium` | 31px | [402](client/src/styles.css#L402) |
| `.welcome-banner p` | General | `--text-control` | 14px | [409](client/src/styles.css#L409) |
| `.welcome-banner a` | General | `--text-small` | 13px | [417](client/src/styles.css#L417) |
| `.art-tag` | General | `--text-tiny` | 12px | [462](client/src/styles.css#L462) |
| `.stat-card strong` | General | `--text-metric` | 29px | [505](client/src/styles.css#L505) |
| `.stat-card span` | General | `--text-small` | 13px | [514](client/src/styles.css#L514) |
| `:is(.card-title, .quote-section-head) > span` | General | `--text-control` | 14px | [546](client/src/styles.css#L546) |
| `.text-link` | General | `--text-small` | 13px | [567](client/src/styles.css#L567) |
| `table` | General | `--text-small` | 13px | [580](client/src/styles.css#L580) |
| `th` | General | `--text-tiny` | 12px | [584](client/src/styles.css#L584) |
| `.table-link > b` | General | `--text-tiny` | 12px | [608](client/src/styles.css#L608) |
| `.table-link > small` | General | `--text-tiny` | 12px | [619](client/src/styles.css#L619) |
| `.badge` | General | `--text-tiny` | 12px | [635](client/src/styles.css#L635) |
| `.progress-caption` | General | `--text-tiny` | 12px | [705](client/src/styles.css#L705) |
| `.activity-item b` | General | `--text-small` | 13px | [721](client/src/styles.css#L721) |
| `.activity-item small` | General | `--text-tiny` | 12px | [727](client/src/styles.css#L727) |
| `.help-card h3` | General | `--text-control` | 14px | [748](client/src/styles.css#L748) |
| `.help-card p` | General | `--text-tiny` | 12px | [752](client/src/styles.css#L752) |
| `.help-card a` | General | `--text-tiny` | 12px | [759](client/src/styles.css#L759) |
| `.empty` | General | `--text-control` | 14px | [766](client/src/styles.css#L766) |
| `.workspace-footer` | General | `--text-tiny` | 12px | [782](client/src/styles.css#L782) |
| `.error-box` | General | `--text-subheading` | 16px | [805](client/src/styles.css#L805) |
| `.notice` | General | `--text-control` | 14px | [845](client/src/styles.css#L845) |
| `.filter-bar > select` | General | `--text-control` | 14px | [868](client/src/styles.css#L868) |
| `.pagination` | General | `--text-small` | 13px | [876](client/src/styles.css#L876) |
| `.field > span, .field-label` | General | `--text-small` | 13px | [891](client/src/styles.css#L891) |
| `.form-actions > span, .form-actions > [role="status"]` | General | `--text-control` | 14px | [927](client/src/styles.css#L927) |
| `.back-link` | General | `--text-control` | 14px | [935](client/src/styles.css#L935) |
| `.steps button` | General | `--text-control` | 14px | [952](client/src/styles.css#L952) |
| `.sample-editor header` | General | `--text-control` | 14px | [983](client/src/styles.css#L983) |
| `.assay-chips label` | General | `--text-small` | 13px | [992](client/src/styles.css#L992) |
| `.request-overview small` | General | `--text-tiny` | 12px | [1024](client/src/styles.css#L1024) |
| `.request-overview b` | General | `--text-control` | 14px | [1030](client/src/styles.css#L1030) |
| `.tabs button` | General | `--text-control` | 14px | [1050](client/src/styles.css#L1050) |
| `.detail-columns p` | General | `--text-control` | 14px | [1074](client/src/styles.css#L1074) |
| `dl` | General | `--text-control` | 14px | [1081](client/src/styles.css#L1081) |
| `.next-step p` | General | `--text-small` | 13px | [1100](client/src/styles.css#L1100) |
| `.comment` | General | `--text-small` | 13px | [1106](client/src/styles.css#L1106) |
| `.check-label` | General | `--text-control` | 14px | [1120](client/src/styles.css#L1120) |
| `.document-hero p` | General | `--text-control` | 14px | [1132](client/src/styles.css#L1132) |
| `.document-row` | General | `--text-small` | 13px | [1148](client/src/styles.css#L1148) |
| `.list-row, .issue` | General | `--text-control` | 14px | [1171](client/src/styles.css#L1171) |
| `.list-row p` | General | `--text-small` | 13px | [1176](client/src/styles.css#L1176) |
| `.timeline-item` | General | `--text-control` | 14px | [1193](client/src/styles.css#L1193) |
| `.activation h1` | General | `--text-title-small` | 27px | [1269](client/src/styles.css#L1269) |
| `.login-story h1` | General | `--text-hero` | 56px | [1307](client/src/styles.css#L1307) |
| `.login-story p` | General | `--text-body` | 15px | [1318](client/src/styles.css#L1318) |
| `.story-track` | General | `--text-tiny` | 12px | [1325](client/src/styles.css#L1325) |
| `.login-story footer` | General | `--text-small` | 13px | [1332](client/src/styles.css#L1332) |
| `.login-form h2` | General | `--text-metric` | 29px | [1340](client/src/styles.css#L1340) |
| `.login-security` | General | `--text-tiny` | 12px | [1362](client/src/styles.css#L1362) |
| `h1` | `@media (max-width: 800px)` | `--text-title-small` | 27px | [1467](client/src/styles.css#L1467) |
| `.welcome-banner h2` | `@media (max-width: 800px)` | `--text-title-small` | 27px | [1483](client/src/styles.css#L1483) |
| `.steps button` | `@media (max-width: 800px)` | `--text-tiny` | 12px | [1494](client/src/styles.css#L1494) |
| `.login-story h1` | `@media (max-width: 800px)` | `--text-hero-small` | 36px | [1526](client/src/styles.css#L1526) |
| `.chart-legend` | General | `--text-control` | 14px | [1580](client/src/styles.css#L1580) |
| `.history-entry pre` | General | `--text-control` | 14px | [1647](client/src/styles.css#L1647) |
| `.pager` | General | `--text-control` | 14px | [1722](client/src/styles.css#L1722) |
| `.portal-header .brand span` | General | `--text-brand` | 11px | [1797](client/src/styles.css#L1797) |
| `.workspace-nav a` | General | `--text-control` | 14px | [1814](client/src/styles.css#L1814) |
| `.sample-matrix th` | General | `--text-small` | 13px | [1920](client/src/styles.css#L1920) |
| `.sample-matrix textarea` | General | `--text-control` | 14px | [2001](client/src/styles.css#L2001) |
| `.assay-column .assay-name` | General | `--text-tiny` | 12px | [2025](client/src/styles.css#L2025) |
| `.assay-column .assay-method` | General | `--text-brand` | 11px | [2032](client/src/styles.css#L2032) |
| `.portal-header .user-block b` | `@media (max-width: 600px)` | `--text-small` | 13px | [2214](client/src/styles.css#L2214) |
| `.portal-header .user-block small` | `@media (max-width: 600px)` | `--text-tiny` | 12px | [2217](client/src/styles.css#L2217) |
| `.steps button` | `@media (max-width: 600px)` | `--text-small` | 13px | [2227](client/src/styles.css#L2227) |
| `.portal-header .brand span` | General | `--text-brand` | 11px | [2264](client/src/styles.css#L2264) |
| `.workspace footer` | General | `--text-tiny` | 12px | [2267](client/src/styles.css#L2267) |
| `.table-scroll thead th` | General | `--text-control` | 14px | [2393](client/src/styles.css#L2393) |
| `.external-service` | General | `--text-small` | 13px | [2429](client/src/styles.css#L2429) |
| `.loading-state` | General | `--text-control` | 14px | [2477](client/src/styles.css#L2477) |
| `.select-clear` | General | `--text-heading` | 20px | [2510](client/src/styles.css#L2510) |
| `.select-popover [role="option"]` | General | `--text-control` | 14px | [2530](client/src/styles.css#L2530) |
| `.select-popover p` | General | `--text-small` | 13px | [2546](client/src/styles.css#L2546) |
| `.work-hint` | General | `--text-control` | 14px | [2587](client/src/styles.css#L2587) |
| `.numeric-buttons button` | General | `--text-control` | 14px | [2663](client/src/styles.css#L2663) |
| `.card > h3` | General | `--text-heading` | 20px | [3020](client/src/styles.css#L3020) |
| `.income-months strong` | General | `--text-small` | 13px | [3037](client/src/styles.css#L3037) |
| `.photo-sample dt` | General | `--text-small` | 13px | [3143](client/src/styles.css#L3143) |
| `.sample-toolbar` | General | `--text-control` | 14px | [3218](client/src/styles.css#L3218) |
| `.quote-flag` | General | `--text-small` | 13px | [3320](client/src/styles.css#L3320) |
| `.password-rules li` | General | `--text-control` | 14px | [3349](client/src/styles.css#L3349) |

Regenerar este inventario después de cambiar CSS: `node scripts/export_typography.mjs` (requiere las dependencias instaladas de client). Las fuentes del PDF son independientes: `api/services/documents.py`, función `render_labels`; no se cambian con el CSS web.
<!-- TYPOGRAPHY:END -->

<!-- BEGIN FIELD DICTIONARY -->
## Diccionario completo de la base de datos

Generado desde PostgreSQL con `python scripts/export_contracts.py`. NULL representa un dato desconocido; no es cero. Fechas y horas se presentan en Lima. `text` se limita en la API mediante Pydantic. FK indica relación; PK identifica la fila.

### empresas

Empresas de los solicitantes; como máximo una es interna.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `nombre` | `text` | Sí | `Sin valor; debe suministrarse` | — | Nombre visible. |
| `identificacion_tributaria` | `text` | No | `NULL` | — | Identificación tributaria; única si se informa. |
| `activo` | `boolean` | Sí | `true` | — | Registro habilitado. En usuarios, false impide el acceso. |
| `es_interna` | `boolean` | Sí | `false` | — | Designa la única empresa interna; sus clientes seleccionan proyectos de AppControlHH. |

### usuarios

Identidad, contacto, empresa y roles de acceso; no existen asignaciones a proyectos.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `empresa_id` | `uuid` | No | `NULL` | empresas.id | Empresa a la que pertenece el registro. |
| `nombre` | `text` | Sí | `Sin valor; debe suministrarse` | — | Nombre visible. |
| `num_telefono` | `text` | No | `NULL` | — | Teléfono opcional como texto, permite prefijo internacional. |
| `correo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Correo de acceso, único y guardado en minúsculas; no se utiliza para enviar mensajes. |
| `hash_contrasena` | `text` | Sí | `Sin valor; debe suministrarse` | — | Hash Argon2id con salt y parámetros incluidos. No contiene contraseña recuperable y nunca se devuelve al navegador. |
| `roles` | `text_array` | Sí | `'{CLIENT}'::text[]` | — | Roles acumulables ADMIN, MANAGER, TECH y CLIENT. Debe existir al menos uno. |
| `activo` | `boolean` | Sí | `true` | — | Registro habilitado. En usuarios, false impide el acceso. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |
| `cargo` | `text` | No | `NULL` | — | Cargo opcional del usuario para completar la cabecera de cotizaciones vinculadas. |
| `cambiar_contrasena` | `boolean` | Sí | `false` | — | true mientras la contraseña sea la temporal que asignó el administrador. Solo permite elegir una propia. |

### catalogo_ensayos

Catálogo editable; precio vigente en USD para estimaciones económicas, sin registrar pagos.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `codigo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Código visible único. |
| `nombre` | `text` | Sí | `Sin valor; debe suministrarse` | — | Nombre visible. |
| `metodo` | `text` | Sí | `''::text` | — | Referencia del método, pendiente de validación por el laboratorio antes de usarla. |
| `categoria` | `text` | Sí | `'Geotecnia'::text` | — | Grupo del ensayo para organizar el catálogo. |
| `precio` | `numeric` | Sí | `Sin valor; debe suministrarse` | — | Precio vigente del ensayo en USD, obligatorio, finito, positivo y con máximo dos decimales; no es un precio histórico ni un pago. |
| `activo` | `boolean` | Sí | `true` | — | Registro habilitado. En usuarios, false impide el acceso. |
| `dias_minimos` | `numeric` | No | `NULL` | — | Plazo mínimo de referencia del tarifario, en días hábiles. |
| `dias_maximos` | `numeric` | No | `NULL` | — | Plazo máximo hábil del tarifario. Participa en el plazo sugerido. |
| `masa_referencia_kg` | `numeric` | No | `NULL` | — | Masa orientativa del ensayo en kg para material menor de 1 pulgada. |
| `precio_piso` | `numeric` | No | `NULL` | — | Umbral opcional en USD para solicitar confirmación y motivo. |
| `codigo_servicio` | `text` | No | `NULL` | — | Código SER opcional para clasificar comercialmente un servicio existente. |

### solicitudes

Solicitud del autor; empresa conservada y código externo de proyecto sin FK entre bases.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `codigo` | `text` | Sí | `siguiente_codigo_solicitud()` | — | Correlativo visible SOL-26-00000001, consecutivo dentro de cada año de Lima. Los códigos anteriores a la versión 16 se conservan. |
| `proyecto_id` | `text` | No | `NULL` | — | Código AppControlHH o EXTERNO; NULL solo para borrador interno aún sin proyecto. Obligatorio al enviar una solicitud interna. Sin FK. |
| `empresa_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | empresas.id | Empresa conservada al crear la solicitud, independiente de cambios posteriores en el usuario. FK empresas.id. |
| `creado_por` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Usuario que creó la solicitud. |
| `distrito` | `text` | No | `NULL` | — | Distrito de procedencia. Obligatorio en API al crear/editar; NULL permitido en registros históricos migrados. |
| `provincia` | `text` | No | `NULL` | — | Provincia de procedencia. Obligatoria en API al crear/editar; NULL permitido en históricos. |
| `departamento` | `text` | No | `NULL` | — | Departamento de procedencia. Obligatorio en API al crear/editar; NULL permitido en históricos. |
| `codigo_ot` | `text` | No | `NULL` | — | OT manual normalizada en mayúsculas. Jefatura requiere al menos una muestra recibida para registrarla; correcciones con motivo. |
| `estado_solicitud` | `text` | Sí | `'DRAFT'::text` | — | Etapa interna de envío/revisión que conserva privacidad de borradores y permisos. No es el filtro visible Estado Solicitud. |
| `estado_general` | `text` | Sí | `'CREATED'::text` | — | Estado general físico CREATED/CANCELLED/CLOSED. Si estado_solicitud=DRAFT, la interfaz y el filtro muestran Borrador; no se almacena un estado duplicado. |
| `observaciones` | `text` | Sí | `''::text` | — | Observaciones del registro. |
| `fecha_objetivo` | `date` | No | `NULL` | — | Fecha objetivo de entrega de resultados, opcional; no sustituye el fin previsto de cada ensayo. |
| `fecha_estimada_arribo` | `date` | No | `NULL` | — | Fecha estimada de llegada de las muestras; opcional e independiente de la fecha objetivo de resultados. |
| `version` | `integer` | Sí | `1` | — | Contador de concurrencia del agregado: aumenta con cambios de muestras, ensayos, comentarios, informes o estado. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |
| `actualizado_en` | `timestamptz` | Sí | `now()` | — | Instante del último cambio de la solicitud o cualquiera de sus elementos. |
| `columnas_ensayos` | `uuid_array` | Sí | `'{}'::uuid[]` | — | UUID de ensayos en el orden de columnas elegido, incluso sin marcas. |
| `nombre_proyecto` | `text` | No | `NULL` | — | Nombre de AppControlHH al seleccionar el código. Puede faltar en datos anteriores. |
| `empresa_solicitante` | `text` | No | `NULL` | — | Razón social declarada para el servicio. No cambia la empresa vinculada. |
| `ruc_solicitante` | `text` | No | `NULL` | — | RUC declarado en la cadena de custodia. |
| `contactos_solicitante` | `text` | No | `NULL` | — | Persona o personas de contacto declaradas. |
| `cargo_solicitante` | `text` | No | `NULL` | — | Cargo opcional de contacto. |
| `correo_solicitante` | `text` | No | `NULL` | — | Correo de contacto del servicio. |
| `telefono_solicitante` | `text` | No | `NULL` | — | Teléfono o teléfonos de contacto. |
| `referencia_cadena` | `text` | No | `NULL` | — | Número del cliente, independiente del correlativo SOL. |
| `fecha_envio` | `date` | No | `NULL` | — | Fecha de despacho declarada por el cliente, distinta del envío digital y del arribo. |
| `responsable_envio` | `text` | No | `NULL` | — | Persona responsable del despacho. |
| `telefono_envio` | `text` | No | `NULL` | — | Teléfono del responsable del despacho. |
| `correo_envio` | `text` | No | `NULL` | — | Correo opcional del responsable del despacho. |
| `medio_envio` | `text` | No | `NULL` | — | Medio de envío o guía opcional. |

### muestras

Una identidad de muestra desde la declaración hasta la recepción. Conserva la última recepción; actividad conserva las correcciones.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `solicitud_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | solicitudes.id | Solicitud propietaria; determina el proyecto autorizado. |
| `codigo_cliente` | `text` | No | `NULL` | — | Código declarado por el cliente, único por solicitud y calicata o sondaje cuando está informado. NULL admite filas parciales de borrador; obligatorio antes del envío. |
| `calicata_sondaje` | `text` | Sí | `''::text` | — | Calicata, sondaje o punto de extracción. |
| `material` | `text` | No | `'Suelo'::text` | — | Tipo de muestra declarado. NULL solo en borradores incompletos; obligatorio antes del envío. El formulario no inventa un tipo. |
| `coordenada_este` | `numeric` | No | `NULL` | — | Coordenada este opcional. NULL si se desconoce; no se convierte ni se presume sistema de referencia. |
| `coordenada_norte` | `numeric` | No | `NULL` | — | Coordenada norte opcional. NULL si se desconoce; no se convierte ni se presume sistema de referencia. |
| `profundidad_inicial` | `numeric` | No | `NULL` | — | Profundidad inicial en metros, opcional, no negativa; precisión almacenada conservada, visualización con dos decimales. |
| `profundidad_final` | `numeric` | No | `NULL` | — | Profundidad final en metros, opcional y no menor que la inicial; precisión almacenada conservada, visualización con dos decimales. |
| `cantidad` | `numeric` | No | `NULL` | — | Cantidad declarada de recipientes enteros positivos; NULL significa desconocida. |
| `peso` | `numeric` | No | `NULL` | — | Peso declarado en kg, positivo, finito, opcional y con máximo un decimal; se rechaza precisión incompatible sin redondear. |
| `observaciones` | `text` | Sí | `''::text` | — | Observaciones de campo del cliente. Conserva los comentarios anteriores. |
| `recibido_en` | `timestamptz` | No | `NULL` | — | Fecha y hora efectivas de la última recepción; NULL si no llegó. |
| `recibido_por` | `uuid` | No | `NULL` | usuarios.id | Persona del laboratorio que registró la recepción actual. |
| `transporte` | `text` | Sí | `''::text` | — | Transporte, vehículo o persona que entregó la muestra. |
| `cantidad_recibida` | `numeric` | No | `NULL` | — | Cantidad actual de recipientes recibidos, enteros positivos y opcionales; no se acumula al corregir. |
| `peso_recibido` | `numeric` | No | `NULL` | — | Peso real recibido en kg, positivo, finito, opcional y con máximo un decimal; separado del declarado. |
| `condicion` | `text` | Sí | `'NOT_RECEIVED'::text` | — | NOT_RECEIVED, OK, OBSERVED, DAMAGED o INSUFFICIENT. Solo OK permite iniciar, retomar y completar ensayos. |
| `observaciones_recepcion` | `text` | Sí | `''::text` | — | Observación visible de recepción; obligatoria si la condición recibida no es OK. |
| `codigo_recepcion` | `text` | No | `NULL` | — | Código manual normalizado en mayúsculas, compartido por muestras recibidas juntas; obligatorio al recibir. |
| `codigo_laboratorio` | `text` | No | `NULL` | — | Código manual normalizado en mayúsculas y único en el laboratorio; obligatorio al recibir. |
| `fecha_muestreo` | `date` | No | `NULL` | — | Fecha local de muestreo en Lima. |
| `hora_muestreo` | `time_without_time_zone` | No | `NULL` | — | Hora local opcional, requiere fecha. |
| `posicion` | `integer` | Sí | `0` | — | Orden de declaración de la muestra. |
| `descripcion_muestra` | `text` | Sí | `''::text` | — | Descripción física declarada de la muestra. |

### ensayos_muestra

Una fila por pareja muestra–tipo de ensayo. Es la unidad contada en el dashboard.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `muestra_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | muestras.id | Muestra sobre la que se solicita y ejecuta el ensayo. |
| `ensayo_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | catalogo_ensayos.id | Tipo de ensayo del catálogo; no se repite para la misma muestra. |
| `tecnico_id` | `uuid` | No | `NULL` | usuarios.id | Responsable asignado; usuario activo TECH o MANAGER al asignar. |
| `estado_revision` | `text` | Sí | `'PENDING'::text` | — | PENDING, APPROVED o REJECTED. Decisión de revisión separada de la ejecución; nuevos ensayos comienzan PENDING. Motivo, fecha y responsable se conservan en actividad. |
| `estado_ensayo` | `text` | Sí | `'PENDING'::text` | — | PENDING, RUNNING, OBSERVED, COMPLETED o CANCELLED. |
| `inicio_previsto` | `date` | No | `NULL` | — | Fecha prevista de inicio, opcional. |
| `fin_previsto` | `date` | No | `NULL` | — | Fecha prevista final, opcional; determina si el ensayo abierto está vencido. |
| `iniciado_en` | `timestamptz` | No | `NULL` | — | Primer inicio real; se conserva al retomar un ensayo observado. |
| `completado_en` | `timestamptz` | No | `NULL` | — | Instante de finalización real. |
| `observaciones` | `text` | Sí | `''::text` | — | Último motivo o nota operativa. La API proyecta solo motivos de observar/cancelar al cliente desde actividad; otras notas internas siguen restringidas. |
| `revision_aprobada_id` | `uuid` | No | `NULL` | revisiones_cotizacion.id | Revisión de cotización que el cliente aprobó con este ensayo. Habilita su inicio. |
| `cotizacion_exenta` | `boolean` | Sí | `false` | — | true solo en ensayos aprobados antes de la versión 16, que se inician sin cotización. |

### informes

Versiones inmutables de los PDF. Cada fila conserva un archivo distinto, visible inmediatamente.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `solicitud_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | solicitudes.id | Solicitud propietaria; determina el proyecto autorizado. |
| `version` | `integer` | Sí | `Sin valor; debe suministrarse` | — | Correlativo de carga dentro de la solicitud; se obtiene con la solicitud bloqueada y no sobrescribe versiones anteriores. |
| `nombre` | `text` | Sí | `Sin valor; debe suministrarse` | — | Nombre seguro generado por el servidor, Informe-N.pdf. |
| `clave_archivo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Clave privada del archivo en Blob o en UPLOAD_DIR; nunca es una URL pública. |
| `sha256` | `text` | Sí | `Sin valor; debe suministrarse` | — | Resumen SHA-256 del contenido para comprobación de integridad. |
| `tamano_bytes` | `integer` | Sí | `Sin valor; debe suministrarse` | — | Tamaño del PDF en bytes, entre 1 y 20 MiB. |
| `subido_por` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Usuario del laboratorio que subió el informe. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |

### actividad

Historial inmutable y comentarios. Los eventos de cuenta pueden no pertenecer a una solicitud.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `bigint` | Sí | `IDENTITY` | PK | Identidad bigint generada por PostgreSQL; orden estable del historial. |
| `solicitud_id` | `uuid` | No | `NULL` | solicitudes.id | Solicitud propietaria; determina el proyecto autorizado. |
| `autor_id` | `uuid` | No | `NULL` | usuarios.id | Usuario responsable del evento; puede ser NULL en un evento del sistema. |
| `tipo` | `text` | Sí | `'EVENT'::text` | — | EVENT para cambios y COMMENT para comentarios. |
| `mensaje` | `text` | Sí | `Sin valor; debe suministrarse` | — | Descripción del cambio, motivo o texto del comentario. |
| `detalle` | `jsonb` | Sí | `'{}'::jsonb` | — | Auditoría estructurada inmutable. No se devuelve el JSON al navegador; se proyectan descripciones legibles y autorizadas. |
| `interno` | `boolean` | Sí | `true` | — | true restringe el evento al personal autorizado; false permite verlo al autor de la solicitud. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |

### sesiones

Sesiones opacas revocables. El token original solo vive en la cookie del navegador.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `hash_token` | `text` | Sí | `Sin valor; debe suministrarse` | PK | SHA-256 del token opaco de sesión; clave primaria, no utilizable como cookie. |
| `usuario_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Usuario al que pertenece el acceso o la sesión. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |
| `ultimo_acceso` | `timestamptz` | Sí | `now()` | — | Último acceso autenticado; se actualiza como máximo una vez por minuto y renueva la sesión. |
| `vence_en` | `timestamptz` | Sí | `Sin valor; debe suministrarse` | — | Límite técnico de 400 días que se renueva con la actividad; la sesión termina al cerrar sesión o al revocarse. |

### limites_intentos

Contador compartido entre instancias para los intentos de acceso.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `clave_limite` | `text` | Sí | `Sin valor; debe suministrarse` | PK | SHA-256 de la clave del límite (actualmente correo normalizado para login); no guarda la contraseña. |
| `numero_intentos` | `integer` | Sí | `1` | — | Intentos consumidos en la ventana vigente. |
| `inicio_ventana` | `timestamptz` | Sí | `now()` | — | Inicio de la ventana del límite; se renueva al vencer. |

### migraciones_esquema

Versiones instaladas, independientes del nombre de la base. El esquema actual es 16.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `version` | `integer` | Sí | `Sin valor; debe suministrarse` | PK | Versión instalada, PK. Instalación limpia: 16. Las migraciones conservan también las versiones previas. |
| `aplicado_en` | `timestamptz` | Sí | `now()` | — | Instante de instalación de la versión del esquema. |

### reglas_cotizacion

Configuración comercial y último correlativo de las cotizaciones.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `boolean` | Sí | `true` | PK | Clave booleana verdadera que garantiza una sola fila de reglas. |
| `version` | `integer` | Sí | `1` | — | Número de versión. |
| `igv` | `numeric` | Sí | `0.18` | — | Tasa de IGV como fracción del subtotal sin impuesto. |
| `vigencia_dias` | `integer` | Sí | `15` | — | Días calendario que se suman a la fecha de emisión. |
| `anticipo` | `numeric` | Sí | `0.50` | — | Anticipo como fracción del importe pactado. |
| `pago_dias` | `integer` | Sí | `30` | — | Días calendario para pagar el saldo. |
| `custodia_dias` | `integer` | Sí | `30` | — | Días calendario de custodia desde el informe. |
| `descuento_maximo` | `numeric` | Sí | `0.10` | — | Fracción máxima de descuento sin confirmación excepcional. |
| `dias_muestra_adicional` | `numeric` | Sí | `0.5` | — | Días hábiles que se suman por muestra posterior a la primera. |
| `margen_externo` | `numeric` | Sí | `0.25` | — | Recargo sobre el costo del proveedor de una partida EXT. |
| `muestras_preparacion` | `integer` | Sí | `2` | — | Muestras por unidad de preparación para sugerir cantidad de SER-002. |
| `muestras_eliminacion` | `integer` | Sí | `2` | — | Muestras por unidad de eliminación para sugerir cantidad de SER-004. |
| `prefijo` | `text` | Sí | `'COT-26-'::text` | — | Prefijo del número comercial. |
| `ultimo_correlativo` | `bigint` | Sí | `104` | — | Último número emitido con el prefijo seleccionado; se protege con bloqueo. |
| `numeracion_confirmada` | `boolean` | Sí | `false` | — | Sin uso: la emisión ya no exige confirmar la numeración. Se conserva por compatibilidad del esquema 13. |
| `version_tarifario` | `text` | Sí | `'25/06/2026'::text` | — | Referencia editable a la versión comercial del tarifario. |
| `actualizado_por` | `uuid` | No | `NULL` | usuarios.id | Usuario que guardó la configuración. |
| `actualizado_en` | `timestamptz` | Sí | `now()` | — | Instante del último cambio de la solicitud o cualquiera de sus elementos. |

### cotizaciones

Serie numerada, directa o vinculada a una solicitud, con revisiones correlativas.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `solicitud_id` | `uuid` | No | `NULL` | solicitudes.id | Solicitud de origen, única por serie. NULL si es directa. |
| `codigo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Número comercial único formado por el prefijo y el correlativo. |
| `prefijo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Prefijo del número comercial. |
| `correlativo` | `bigint` | Sí | `Sin valor; debe suministrarse` | — | Número consecutivo al emitir la primera revisión. |
| `creado_por` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Usuario que creó la solicitud. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |

### revisiones_cotizacion

Emisiones con cálculo, condiciones y referencia al PDF privado. No se eliminan; solo la última revisión de cada cotización puede editarse, y su PDF se reemplaza.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `gen_random_uuid()` | PK | Identificador interno del registro; no acredita acceso. |
| `cotizacion_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | cotizaciones.id | Serie a la que pertenece esta emisión. |
| `revision` | `integer` | Sí | `Sin valor; debe suministrarse` | — | Número de revisión emitida dentro de la serie. |
| `clave_idempotencia` | `uuid` | Sí | `Sin valor; debe suministrarse` | — | Identificador único para recuperar una emisión ya registrada tras un reintento. |
| `huella_peticion` | `text` | Sí | `Sin valor; debe suministrarse` | — | Huella del contenido para impedir reutilizar una clave con otros datos. |
| `datos` | `jsonb` | Sí | `Sin valor; debe suministrarse` | — | Cabecera, partidas, cálculo, reglas aplicadas, emisor y excepción en la fecha de emisión. |
| `clave_archivo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Clave privada del archivo en Blob o en UPLOAD_DIR; nunca es una URL pública. |
| `sha256` | `text` | Sí | `Sin valor; debe suministrarse` | — | Resumen SHA-256 del contenido para comprobación de integridad. |
| `tamano_bytes` | `integer` | Sí | `Sin valor; debe suministrarse` | — | Tamaño del PDF en bytes, entre 1 y 20 MiB. |
| `emitido_por` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Cuenta autenticada responsable de la emisión. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |

### conexiones_usuarios

Última conexión persistente por usuario, visible en Administración.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `usuario_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | PK; usuarios.id | Cuenta a la que pertenece el dato de conexión. |
| `ultima_conexion_en` | `timestamptz` | Sí | `Sin valor; debe suministrarse` | — | Instante de la última consulta, acción o autenticación completada. |

### borradores_eliminados

Registro mínimo del retiro y estado de limpieza de fotos.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `Sin valor; debe suministrarse` | PK | UUID retirado que se conserva para impedir la recreación del borrador. |
| `autor_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Autor que podía retirar el borrador. |
| `eliminado_en` | `timestamptz` | Sí | `clock_timestamp()` | — | Fecha de eliminación del borrador en PostgreSQL. |
| `fotos_pendientes` | `boolean` | Sí | `true` | — | La carpeta de fotos todavía debe limpiarse. |
| `ultimo_intento_en` | `timestamptz` | No | `NULL` | — | Fecha del último intento de limpieza. NULL indica un retiro aún sin procesar. |

### fotos

Fotografías privadas de una solicitud o una operación de recepción.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `id` | `uuid` | Sí | `Sin valor; debe suministrarse` | PK | Identificador interno del registro; no acredita acceso. |
| `solicitud_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | solicitudes.id | Solicitud propietaria; determina el proyecto autorizado. |
| `muestra_id` | `uuid` | No | `NULL` | muestras.id | Muestra sobre la que se solicita y ejecuta el ensayo. |
| `operacion` | `uuid` | No | `NULL` | — | UUID del registro de recepción. NULL para la declaración. |
| `alcance` | `uuid_array` | Sí | `Sin valor; debe suministrarse` | — | Muestras representadas por la foto. |
| `clave_archivo` | `text` | Sí | `Sin valor; debe suministrarse` | — | Clave privada del archivo en Blob o en UPLOAD_DIR; nunca es una URL pública. |
| `formato` | `text` | Sí | `Sin valor; debe suministrarse` | — | Tipo MIME verificado de la imagen. |
| `autor_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Usuario responsable del evento; puede ser NULL en un evento del sistema. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de creación, almacenado con zona horaria. |

### cadenas_custodia

Respaldo opcional de la cadena declarada, separado de las fotos del material.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `solicitud_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | PK; solicitudes.id | Una cadena vigente por solicitud. Se elimina junto con el borrador. |
| `id` | `uuid` | Sí | `gen_random_uuid()` | — | Identificador único del archivo privado. Cambia con cada reemplazo. |
| `formato` | `text` | Sí | `Sin valor; debe suministrarse` | — | Tipo validado del archivo (PDF, JPEG, PNG o WebP). |
| `autor_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Cuenta autenticada que adjuntó el archivo. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de carga de la copia actual. |

### numeracion_solicitudes

Último número de solicitud usado en cada año. siguiente_codigo_solicitud lo incrementa.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `anio` | `integer` | Sí | `Sin valor; debe suministrarse` | PK | Año en America/Lima. |
| `ultimo` | `bigint` | Sí | `Sin valor; debe suministrarse` | — | Último número asignado en ese año. El siguiente año empieza en 1. |

### decisiones_cotizacion

Respuesta del cliente a una revisión vinculada a una solicitud. Una por revisión, inmutable.

| Campo | Tipo | Obligatorio (NOT NULL) | Valor predeterminado SQL | Relación / clave | Función |
|---|---|---|---|---|---|
| `revision_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | PK; revisiones_cotizacion.id | Revisión decidida. Desde ese momento ya no se puede editar. |
| `decision` | `text` | Sí | `Sin valor; debe suministrarse` | — | APPROVED o REJECTED. |
| `origen` | `text` | Sí | `Sin valor; debe suministrarse` | — | CLIENT si decidió el autor de la solicitud. COMMERCIAL si Comercial registró su aprobación con evidencia. |
| `motivo` | `text` | Sí | `''::text` | — | Motivo indicado por el cliente. Obligatorio al rechazar. |
| `autor_id` | `uuid` | Sí | `Sin valor; debe suministrarse` | usuarios.id | Cuenta autenticada que registró la decisión. |
| `clave_evidencia` | `text` | No | `NULL` | — | Clave privada del archivo de evidencia. Obligatoria si el origen es COMMERCIAL. No se devuelve al navegador. |
| `formato_evidencia` | `text` | No | `NULL` | — | Tipo validado de la evidencia (PDF, JPEG, PNG o WebP). |
| `sha256_evidencia` | `text` | No | `NULL` | — | Huella para comprobar la evidencia al descargarla. |
| `creado_en` | `timestamptz` | Sí | `now()` | — | Instante de la decisión. |

<!-- END FIELD DICTIONARY -->
