# Publicación en Azure desde VS Code

## Comercial y aprobación de cotizaciones · actualizar de 15 a 16

La api nueva exige la versión 16 y la anterior no funciona con ella. Reserva una ventana corta y haz los pasos seguidos. No hay variables, dependencias ni servicios nuevos.

**En local**

1. Detén `func start` y `npm run dev`.
2. Respalda `lab_lc_v3`. En pgAdmin, como propietario, comprueba que la versión sea **15** y ejecuta completo **solo [SQL 14](../sql/14_comercial_aprobacion_cotizaciones.sql)**:

   ```sql
   SELECT current_database(), max(version) FROM migraciones_esquema;
   ```

3. Repite la consulta: debe devolver **16**. Vuelve a iniciar las dos ventanas.

**En Azure**

1. Decide qué cuenta tendrá el rol **Comercial**. Sin ella nadie puede aprobar ensayos.
2. Respalda PostgreSQL y el contenedor privado, y **detén la Function App**.
3. Conectado a **lab_lc** como propietario, comprueba la versión **15** y ejecuta completo **solo SQL 14**. Es una transacción: si falla o la versión no coincide, no cambia nada.
   - Conserva códigos, cotizaciones, usuarios y contraseñas.
   - Los ensayos ya aprobados podrán iniciarse sin cotización.
   - Si existe `lab_runtime`, recibe los permisos necesarios. Para otro rol limitado, repite los GRANT del final del script con su nombre.
4. Confirma la versión **16**.
5. Desde VS Code publica **api** en la Function App e iníciala. Después publica **client** en App Service.
6. En Administración asigna **Comercial** a quien corresponda. Quien ya era Cotizador aparece como Comercial, sin cambios en su cuenta. Editar una cuenta cierra sus sesiones.
7. Prueba el recorrido: el cliente envía, Comercial aprueba y cotiza, el cliente aprueba la cotización y jefatura ve habilitado «Iniciar». Crea también un usuario de prueba con contraseña generada y comprueba que se le pida elegir la suya.

La evidencia de aprobación se guarda en el mismo contenedor privado, bajo `cotizaciones/`. Para volver atrás, restaura juntas la base, los archivos y los paquetes anteriores del mismo punto.

## Solicitud del cliente · actualizar de 14 a 15

1. Consultar en pgAdmin la base y la versión antes de elegir el script. El destino local es `lab_lc_v3` y el de Azure es `lab_lc`.

   ```sql
   SELECT current_database(), max(version) FROM migraciones_esquema;
   ```

2. Respaldar PostgreSQL y los archivos privados. Suspender escrituras y detener la API durante el cambio. Si la versión es 13, aplicar primero la actualización 13→14 descrita abajo. Si es 14, ejecutar **solo [SQL 13](../sql/13_solicitud_cadena_custodia.sql)** completo como propietario. La transacción comprueba la versión y conserva registros y correlativos. No repetir si ya devuelve 15. En una instalación nueva usar 01 y 02, sin las migraciones históricas.
3. Confirmar versión 15. Si existe `lab_runtime`, SQL 13 concede SELECT, INSERT y DELETE sobre `cadenas_custodia`. Para un rol propio con permisos por columna conceder también lectura y escritura en los campos nuevos de solicitudes y muestras. No ejecutar scripts de limpieza.
4. En local reiniciar las dos ventanas habituales de Anaconda (`func start` en api y `npm run dev` en client). En Azure publicar primero **api** y luego **client** desde VS Code. Reanudar el servicio con ambas versiones compatibles. No se agregan dependencias, variables, contenedores ni servicios.
5. Confirmar que la identidad de Functions conserva lectura, escritura y eliminación en el contenedor privado. Se reutiliza el directorio privado local o el mismo contenedor de fotos. Los objetos de cadena usan `fotos/solicitud/{id}/cadena-{uuid}` para incluirlos en la limpieza de borradores. La API entrega los bytes solo tras autorizar la solicitud. Un reemplazo elimina la copia previa después de confirmar la transacción.
6. Probar con una cuenta cliente un borrador, un adjunto, su descarga y el envío. Verificar un segundo usuario sin acceso al borrador, la lectura de jefatura tras enviar y las exportaciones PDF y Excel. Comprobar que los proyectos internos muestran código y nombre. La procedencia se sugiere desde el historial propio cuando es inequívoca. AppControlHH conserva SELECT de dos columnas.

Ante una incidencia, detener escrituras antes de volver a una versión compatible. No retirar las columnas ni eliminar los archivos nuevos. Si se requiere restaurar, conservar primero las altas posteriores y recuperar la base y los archivos del mismo punto. Los apartados siguientes describen versiones anteriores.

## Actualizar del esquema 13 al 14 (edición de revisiones de cotización)

Esta entrega **sí cambia el esquema**. Ejecuta el SQL antes de publicar: la api nueva necesita el trigger y el permiso nuevos para editar revisiones.

1. Respalda PostgreSQL (copia del servidor flexible o `pg_dump`).
2. Verifica el destino con `SELECT current_database(), max(version) FROM migraciones_esquema;`: debe ser **lab_lc** y **13**.
3. Ejecuta [SQL 12](../sql/12_edicion_cotizaciones.sql) completo como **propietario** del esquema (pgAdmin con la consulta completa, o `psql -v ON_ERROR_STOP=1 -f sql/12_edicion_cotizaciones.sql`).
   - Una sola transacción. Comprueba la versión 13; si no coincide, no cambia nada.
   - Sustituye el trigger `revisiones_cotizacion_inmutables` por `revisiones_cotizacion_protegidas`: ninguna revisión se elimina y solo la última admite cambios de contenido.
   - Si existe `lab_runtime`, le concede UPDATE solo sobre `datos, clave_idempotencia, huella_peticion, clave_archivo, sha256, tamano_bytes`.
   - Registra la versión 14. No modifica datos existentes.
4. Confirma que la consulta del paso 2 devuelve **14**.
5. Publica **api** en Functions y después **client** en App Service. No hay variables ni recursos nuevos. La identidad de Functions debe poder eliminar blobs en el contenedor privado para retirar el PDF reemplazado; Storage Blob Data Contributor ya lo permite.
6. Prueba en el portal: edita la última revisión de una cotización de prueba, cambia el cliente y añade un ensayo, guarda y descarga el PDF; debe mostrar los datos nuevos con el mismo número de revisión. Comprueba la columna **Cotizador** en la lista.

Si la api nueva se publica antes del SQL, la edición devuelve error y la emisión normal sigue funcionando. Si hay que revertir, restaura el respaldo de la base junto con los paquetes anteriores: los PDF reemplazados ya no existen en Blob, salvo que el contenedor tenga versionado o eliminación temporal activos.

## Rendimiento, ordenamiento por columnas y limpieza (sin cambio de esquema)

Esta entrega no cambia el esquema 13, las variables ni los recursos. Publica primero **api** en Functions y después **client** en App Service. client añade la dependencia `compression`: publica la carpeta completa con su `package-lock.json`, igual que siempre.

**Concurrencia de Functions (lo más importante para la primera carga).** Con la opción «Usar un número asignado por el sistema», Flex Consumption asigna a Python **una** petición HTTP simultánea por instancia, sea cual sea la memoria. Cada pantalla pide 2–4 datos en paralelo: `/projects`, `/catalog`, `/technicians` y la lista. Con una sola instancia siempre preparada, el resto de peticiones abre instancias bajo demanda que arrancan en frío, y la pantalla espera a la más lenta. Por eso la carga tarda 5–6 s y vuelve a tardar cuando caducan los 30 s de caché del navegador.

En **Function App → Escala y simultaneidad**:

1. Simultaneidad HTTP: **Asignar manualmente = 4**. Coincide con el pool de cada proceso: 5 conexiones normales más 2 del contador de límites. Equivale a `az functionapp scale config set -g <grupo> -n <function-app> --trigger-type http --trigger-settings perInstanceConcurrency=4`.
2. Instancias siempre preparadas: mantener `http = 1`. Así una página completa cabe en la instancia caliente.
3. Recuento máximo de instancias: reducir de 100 a un valor acorde con PostgreSQL, por ejemplo **10**. Cada instancia puede abrir hasta 7 conexiones, así que el máximo de instancias por 7 debe quedar por debajo de `max_connections`, menos las conexiones reservadas y las administrativas.
4. Confirmar que PostgreSQL y la Function App estén en la misma región y que App Service del portal tenga Always On.

Guardar reinicia la Function App. Después, en las herramientas de red del navegador, compara `Server-Timing` de `GET /api/requests` y el tiempo total al volver a Trabajo de laboratorio pasados 30 s.

**Cambios incluidos en el código:**
- El proxy reutiliza conexiones TLS hacia Functions mediante keep-alive.
- El proxy comprime HTML, JS, CSS y JSON. El JS principal baja de unos 455 KB a 145 KB transferidos.
- Los archivos `/assets` con hash se guardan en caché un año.
- Cada petición registra el último acceso de la sesión como máximo una vez por minuto. Las sesiones son persistentes: no caducan por inactividad, solo al cerrar sesión o al revocarse.
- El contador de límites usa una única sentencia en autocommit.
- Cotizaciones reutiliza la caché de lectura como las demás listas.

**Ordenamiento.** Las listas paginadas aceptan `sort` y `dir` (`asc`/`desc`) con una lista permitida por ruta (ver OpenAPI). Una clave desconocida devuelve 400 y sin `sort` se conserva el orden anterior.

### Limpieza operativa de datos (opcional, destructiva)

[sql/limpieza_datos_operativos.sql](../sql/limpieza_datos_operativos.sql):
- **Conserva:** el catálogo de ensayos, la versión del esquema, las reglas de cotización y únicamente `admin@example.com`, con su contraseña y sin empresa.
- **Borra:** todo lo demás, incluidas todas las empresas y el historial administrativo.
- **Reinicia:** la numeración de solicitudes (la próxima será SOL-26-00000001, con el año en curso) y el último correlativo de cotizaciones a 0, así que la próxima cotización será `COT-26-001`.

No es una migración: no se ejecuta en instalaciones nuevas ni la ejecuta `manage.py migrate`.

1. Respaldar PostgreSQL (copia del servidor flexible o `pg_dump`) y, si se quiere conservar evidencia, el contenedor de archivos.
2. **Detener** la Function App. Esto detiene también el temporizador `cleanup_draft_photos` y evita escrituras durante la limpieza.
3. Verificar el destino con `SELECT current_database(), max(version) FROM migraciones_esquema;`: debe ser **lab_lc** y **16**.
4. Ejecutar el script completo como **propietario** (pgAdmin con la consulta completa, o `psql -v ON_ERROR_STOP=1 -f`).
   - Se ejecuta en una sola transacción.
   - Comprueba la versión 16 y que exista el administrador activo. Si falta, no borra nada.
   - Deshabilita y vuelve a habilitar los triggers de protección, y valida el resultado antes del COMMIT.
   - Ante cualquier error se revierte por completo.
5. **Vaciar los archivos en Blob.** Ninguna fila conservada apunta a archivos, así que se vacía todo el contenedor privado de la aplicación (`STORAGE_CONTAINER`, en esta instalación `lab-informes`). Contiene:
   - informes `{solicitud}/{informe}.pdf` en la raíz;
   - fotos en `fotos/`;
   - cotizaciones y evidencias de aprobación en `cotizaciones/`.

   Desde el portal, en **Cuenta de almacenamiento → Contenedores → lab-informes**, selecciona todos y elimina. También puedes usar `az storage blob delete-batch --account-name <cuenta> --source lab-informes --auth-mode login` con un usuario que tenga Storage Blob Data Contributor.

   **No** tocar la cuenta o los contenedores del host de Functions (`azure-webjobs-hosts`, `azure-webjobs-secrets` y el contenedor de despliegue de Flex). Si la cuenta tiene versionado o eliminación temporal, los blobs quedan recuperables hasta que caduque la retención o se eliminen esas versiones.
6. Iniciar la Function App, entrar con `admin@example.com` y confirmar:
   - el catálogo (58 ensayos);
   - Administración con un solo usuario;
   - en Cotizaciones → Reglas, el último correlativo en 0.

   Si la contraseña del administrador nunca se inicializó, usar `python manage.py password` desde api con la cadena del propietario.

### Limpieza que conserva las cotizaciones directas (opcional, destructiva)

[sql/limpieza_solicitudes.sql](../sql/limpieza_solicitudes.sql):
- **Conserva:**
  - empresas;
  - usuarios, con su contraseña, roles, empresa y última conexión;
  - el catálogo de ensayos;
  - las cotizaciones directas (sin solicitud), con todas sus revisiones;
  - las reglas de cotización y la versión del esquema, que la aplicación necesita para funcionar.
- **Borra:**
  - todas las solicitudes, incluidos los borradores, con sus muestras, ensayos, informes, fotos y cadenas;
  - las cotizaciones generadas desde solicitudes, con sus revisiones y decisiones;
  - todo el historial, incluido el administrativo;
  - las sesiones: cada usuario vuelve a ingresar con su misma contraseña;
  - los límites de intentos y el registro de borradores eliminados.
- **Reinicia:** la numeración de solicitudes (la próxima será SOL-26-00000001, con el año en curso). El último correlativo de cotizaciones queda en el mayor número directo conservado con el prefijo actual, o en 0 si no hay. Los números posteriores que tenían las cotizaciones borradas se vuelven a usar; si ya los enviaste a un cliente, sube el correlativo en **Cotizaciones → Reglas**.

1. Respaldar PostgreSQL y el contenedor de archivos, y **detener** la Function App.
2. Verificar que el destino sea **lab_lc** (o **lab_lc_v3** en local) en versión **16**.
3. Ejecutar el script completo como **propietario**.
   - Se ejecuta en una sola transacción.
   - Antes del COMMIT comprueba que se eliminó todo lo previsto y que el contenido conservado es idéntico.
   - Ante cualquier error se revierte por completo.
   - La última consulta devuelve `carpetas_a_conservar`: **copia esa lista**.
4. **Borrar los archivos que ya no se usan.** **No** vacíes todo el contenedor `lab-informes`: perderías los PDF de las cotizaciones directas.
   - En la raíz, elimina todo **excepto** la carpeta `cotizaciones`.
   - Dentro de `cotizaciones`, elimina las carpetas que **no** estén en `carpetas_a_conservar`.
   - En local, haz lo mismo en la carpeta de `UPLOAD_DIR`.
   - No tocar los contenedores del host de Functions.

   Este paso solo libera espacio. Si no lo haces, la aplicación funciona igual.
5. Iniciar la Function App y confirmar:
   - Solicitudes, Recepción, Trabajo e Informes están vacíos.
   - En Cotizaciones solo quedan las directas y sus PDF se abren.
   - Los usuarios entran con su contraseña.

## Actualizar del esquema 12 al 13

1. Respalda la base y confirma que es lab_lc en Azure o lab_lc_v3 en local. En versión 12, ejecuta solo [SQL 11](../sql/11_borradores_ultima_conexion.sql) como propietario. Confirma que la consulta de migraciones devuelve 13.
2. Publica api en Functions y después client en App Service. La limpieza de fotos usa el almacenamiento anfitrión ya configurado y el contenedor privado que usa la aplicación. Comprueba que Functions registra cleanup_draft_photos y que su identidad puede listar y eliminar fotos en ese contenedor. Storage Blob Data Contributor ya concede estas operaciones.
3. En el portal elimina un borrador de prueba con foto y verifica que se retire del listado. Comprueba que las fotos del UUID se eliminen del contenedor tras ejecutar la limpieza y que Administración muestre la hora de la actividad reciente. Para diagnosticar un reintento, revisa los registros de cleanup_draft_photos.

### Si «Emitir PDF» está deshabilitado

En Cotizaciones → Reglas revisa el prefijo y el último correlativo y guarda si cambian. Regresa a la cotización y pulsa Calcular después de completar los campos que falten. Si el cálculo exige una excepción de precio, confírmala e indica el motivo.

El backend lee la plantilla después de pulsar «Emitir PDF». Si devuelve «La plantilla PDF de cotización no está disponible», comprueba que la raíz desplegada desde api contenga data/quote-template.pdf y vuelve a publicar esa carpeta. El Word fuente se utiliza para generar el PDF sanitizado que ya va en api.

## Actualizar del esquema 11 al 12

1. Respalda PostgreSQL. Confirma en pgAdmin que la conexión apunta a `lab_lc` para Azure o a `lab_lc_v3` en local y que la versión es 11.
2. Ejecuta únicamente [SQL 10](../sql/10_mejoras_muestras.sql) como propietario. Comprobar que `SELECT max(version) FROM migraciones_esquema` devuelva 12. La migración sustituye el índice único de muestras y conserva sus datos.
3. Publica `api` en Functions y `client` en App Service desde VS Code. En local reinicia ambos procesos. El backend ya incluye la base PDF corregida y usa el almacenamiento, la identidad y las variables actuales.
4. Verifica que una cotización pueda encontrarse por contacto y fecha de generación en Lima, y que el PDF nuevo muestre las líneas alineadas. Confirma que se admita el mismo código de muestra en dos puntos y que el retiro de un ensayo rechazado deje su motivo visible en el historial. Conserva la migración anterior como paso previo si la base está en versión 10.


## Actualizar de esquema 10 a 11

1. Respalda la base y coordina una ventana de publicación. Comprueba el destino con SELECT current_database(), max(version) FROM migraciones_esquema. En Azure debe indicar **lab_lc** y **10**.
2. Ejecuta solo sql/09_registro_muestras.sql como propietario y verifica la versión 11. La migración concede permisos a lab_runtime si existe. Si usas otro rol de ejecución, concédele SELECT, INSERT y DELETE sobre fotos.
3. Publica **api** con compilación remota desde VS Code y **client** en App Service. Se usan la identidad, el contenedor privado y las variables existentes. Incluye fotos/solicitud/ y fotos/recepcion/ en respaldos y restauraciones. La retirada de una foto elimina el vínculo de la aplicación. Incluye blobs sin referencia en la conciliación de almacenamiento.
4. Prueba una foto y un borrador. En Network compara la primera carga y el regreso a la lista dentro de 30 segundos. En Application Insights contrasta duración p50/p95 de GET requests por instancia y periodo de inactividad. Compara los tiempos con PostgreSQL y el proxy antes de cambiar la capacidad.

La respuesta de la lista incluye `Server-Timing`. En las herramientas de red del navegador, `sql` mide las llamadas SQL instrumentadas desde Python, `function` mide el manejador completo y `proxy` mide la espera del servidor Node hasta recibir las cabeceras de Functions. Los tiempos se solapan. Compara la duración total del navegador con el registro de la misma petición en Application Insights. La configuración mostrada de Flex Consumption (2 GB, una instancia HTTP siempre preparada) ayuda con el arranque en frío. La misma medición después de publicar permite localizar la espera real. [Azure Functions Flex Consumption](https://learn.microsoft.com/en-us/azure/azure-functions/flex-consumption-plan)

En local aplica el mismo SQL a **lab_lc_v3** si está en versión 10, instala las dependencias de Python en tu entorno y reinicia func start y npm run dev.

## Actualización anterior de esquema 9 a 10

1. Respaldar PostgreSQL y el contenedor privado con todos sus prefijos. Guardar los paquetes anteriores y detener el backend durante la actualización. Confirmar base `lab_lc` en Azure o `lab_lc_v3` en local y versión **9** con `SELECT max(version) FROM migraciones_esquema;`.
2. Ejecutar solo `sql/08_cotizaciones.sql` de BEGIN a COMMIT como propietario. Verificar versión **10**. El papel opcional `lab_runtime`, si existe, recibe únicamente los permisos nuevos necesarios. Si la instalación usa otro rol limitado, concederle SELECT en las tres tablas nuevas, UPDATE en reglas e INSERT en series/revisiones.
3. En **Function App → Variables de entorno**, configurar **`QUOTE_BANK_ACCOUNTS_JSON`** con las cuentas de la tabla de pago de la plantilla Word aprobada para este uso. El valor es un arreglo JSON en una sola línea. Ejemplo ficticio de estructura:

   ```json
   [{"bank":"BANCO DE EJEMPLO","account_type":"Ahorro dólares","account":"000-000000","cci":"00000000000000000000"}]
   ```

   El ajuste queda solo en Functions o en una referencia privada de Key Vault. Para prueba local, usar datos ficticios en `api/local.settings.json`. Sin datos válidos, la preparación y el cálculo están disponibles, y la emisión se bloquea con 503. El contenido bancario queda dentro del PDF privado de cada revisión. El paquete `api` incluye `data/quote-template.pdf`, la base de diseño sin datos bancarios derivada de la exportación de Word. Mantener los archivos de `Extra` fuera de Azure, Git y el frontend. Las cotizaciones emitidas siguen en el almacenamiento privado, bajo `cotizaciones/`.
4. Publicar primero **api** a Function App con compilación remota y después **client** a App Service como carpeta con código, lockfile y proxy. Verificar logs de arranque y las nuevas rutas `/api/quotes`. Mantener el comando de inicio y variables del proxy descritos más abajo.
5. Asignar un usuario de prueba a **Comercial**, confirmar la numeración real con jefatura en Reglas y emitir una cotización directa y otra vinculada. Verificar montos, PDF, revisión histórica, denegación sin rol y `429`/Retry-After. Confirmar HTTPS y que la red y la Function Key impiden acceso directo sin autorización. Retirar el acceso de prueba que no se necesite.

No se requiere un recurso nuevo. Añadir al presupuesto de PostgreSQL un pool de contadores de hasta dos conexiones por proceso de Functions, además de las cinco conexiones del pool normal. El cupo de IP del proxy se aplica por instancia. Si se debe revertir, preservar los PDF y las emisiones registradas desde el corte y restaurar la base y paquetes compatibles con la política de recuperación.

Instalación nueva: SQL00 de producción crea `lab_lc`. Ejecutar SQL01 (esquema 16), SQL02, SQL04 si se usa `lab_runtime` y bootstrap. SQL05–14 son actualizaciones para bases existentes.

## Antecedente: esquema 8 → 9 sin eliminar datos

Conservar todos los recursos y variables vigentes. Azure sigue en **lab_lc** y local en **lab_lc_v3**. No hay nuevas variables ni servicios.

1. Respaldar PostgreSQL y conservar los paquetes anteriores. Detener el backend y evitar escrituras durante la actualización/publicación.
2. Con el propietario en pgAdmin comprobar `SELECT current_database(); SELECT max(version) FROM migraciones_esquema;`. Si la versión es **8**, ejecutar **solo sql/07_actualizacion_borradores.sql**, desde BEGIN hasta COMMIT. Comprobar versión9. Si falla, ejecutar ROLLBACK y corregir antes de reintentar.
3. Publicar desde VS Code **api** y **client**, con sus exclusiones/build/comandos de inicio existentes. No ejecutar SQL01, demo ni SQL06 sobre la base actual: **SQL06 reinicia datos y no pertenece a esta actualización**.
4. Probar borrador incompleto desde cada paso, recuperación, bloqueo de cancelación, envío tras completar campos, privacidad, búsqueda sin tildes y motivos de ensayo visibles al cliente.

SQL07 conserva todos los registros, correlativos, documentos y triggers. Solo permite NULL para proyecto aún no seleccionado y código/material incompletos de borradores. Para revertir después de guardar datos parciales, restaurar el respaldo y paquetes compatibles de forma coordinada; el backend antiguo no admite estos borradores. No borrar PDF por esta actualización.

## Antecedente: esquema 7 → 8 con reinicio operativo

No cambiar recursos, variables ni comandos de inicio de Azure. Conservar configuración de origen/proxy, TLS, conexiones e identidad Blob. Azure usa **lab_lc** y local **lab_lc_v3**. Esta actualización elimina los datos operativos según autorización; no es una migración que los conserve.

1. Respaldar base y PDF; conservar paquetes/ajustes privados anteriores. Exportar `SELECT clave_archivo FROM informes;` antes de borrar metadatos. Detener Functions anterior y restringir el portal durante SQL y publicación.
2. Con el propietario en pgAdmin verificar `SELECT current_database(); SELECT max(version) FROM migraciones_esquema;`. Desde 3–6 aplicar primero los bloques pendientes de SQL05 hasta 7. Desde 7 ejecutar **SQL06 completo** (`sql/06_actualizacion_catalogo_muestras.sql`), una vez y en su transacción. No repetir SQL01/05/06 sobre versión8.
3. SQL06 borra solicitudes, muestras, ensayos, informes (metadatos), historial ligado a solicitudes y catálogo. Conserva usuarios, empresas, contraseñas, sesiones, límites, historial administrativo y correlativos. Reinstala 58 ensayos oficiales/precios USD, añade fecha estimada de arribo, mueve coordenadas a muestras y retira titulo. Los triggers de inmutabilidad quedan activos al finalizar. Si falla: ROLLBACK, corregir y reintentar desde versión7; no saltar comprobaciones.
4. Comprobar versión8, `SELECT count(*) FROM catalogo_ensayos;` =58 y que solicitudes/muestras/ensayos/informes estén vacíos. Verificar login existente, empresas/usuarios y correlativos conservados. `manage.py migrate` nunca ejecuta este reinicio; no es un paso posterior obligatorio.
5. **Backend:** abrir api como carpeta en VS Code y publicar en la Function App existente, con compilación remota y .funcignore vigente. Incluye services/economics.py; excluye pruebas, entornos, temporales y settings privados. **Frontend:** abrir client y publicar la carpeta completa según .vscode/settings.json; compilación remota genera dist. dist sola no incluye servidor/proxy. Mantener el comando PM2, API_TARGET y FUNCTION_PROXY_KEY actuales. Reiniciar ambos; no servir backend/frontend antiguos con esquema8.
6. Comprobar 58 ensayos activos, edición por ID/precio, filtros administrativos, ausencia de título, fechas opcionales, coordenadas por muestra, profundidad 5.00, peso máximo1 decimal, recepción e informes. Verificar dashboard económico solo ADMIN/MANAGER y recalculado por precio vigente. Revisar permisos/borradores/técnicos y descargas privadas.
7. Los PDF físicos anteriores permanecen privados. Después de comprobar el respaldo, limpiar por separado solo las claves exportadas que ya no estén referenciadas. No borrar todo el contenedor/carpeta; Blob puede retener versiones según sus políticas. El SQL no requiere permisos de borrado en Storage.
8. Reversión: restaurar juntos respaldo PostgreSQL y paquetes anteriores; conservar PDF necesarios. Las pruebas locales no certifican recursos Azure desplegados.

**Base nueva y vacía:** SQL00 correspondiente crea lab_lc (Azure) o lab_lc_v3 (local); SQL01 instala directamente8; SQL02 catálogo58; SQL04 permisos runtime opcionales; administrador inicial con manage.py bootstrap. SQL03 solo datos ficticios. No ejecutar05 ni06 después de01. Mantener las dos ventanas Anaconda y configuración privada descritas en README.

## 0. Antecedente: actualización de esquema 3 a 4

No recrear App Service, Functions, Blob ni la base lab_lc. Conservar los ajustes de proxy, origen, sesiones y almacenamiento que ya funcionan. Esta entrega modifica el esquema; coordinar SQL y ambos paquetes durante una ventana de mantenimiento.

1. Respaldar lab_lc y los PDF/versiones referenciados. Conservar los paquetes anteriores y una copia privada de ajustes. Probar restauración en base separada; no ejecutar 01_schema.sql sobre lab_lc existente.
2. Pausar el acceso al portal y detener Functions para evitar peticiones de la versión anterior durante el cambio. Con el propietario, conectado expresamente a **lab_lc**, comprobar `SELECT current_database(); SELECT max(version) FROM migraciones_esquema;`. La versión requerida es 3.
3. El **primer bloque** de `sql/05_actualizacion_solicitudes.sql`, antes de «NUEVA SECCIÓN», convierte UUID de proyecto en código conservando empresa/autor, retira proyectos y miembros_proyecto, añade geografía, pesos, teléfono, empresa interna, OT y WAITING_ASSAYS. Conserva informes y sus claves Blob; no mueve PDFs. Rechaza cantidades fraccionarias/no finitas sin convertirlas. Este bloque termina en versión 4 y once tablas. Desde versión3, el archivo completo aplica cuatro transacciones sucesivas y termina en versión7. Desde versión4 ejecutar 4→5, 5→6 y 6→7; desde versión5, 5→6 y 6→7; desde versión6, solo6→7. No ejecutar 01 ni demo sobre una base existente.
4. En el mismo servidor PostgreSQL verificar que **AppControlHH.public.proyecto** exista con `id_proyecto` y `nombre`, y que la cuenta elegida pueda leerlos. La conexión es independiente de lab_lc: pertenecer al mismo servidor no concede automáticamente permisos sobre otra base. Puede usarse una cuenta ya autorizada; se recomienda una cuenta de lectura, sin obligar a cambiar tu cuenta actual de laboratorio. Véase el ejemplo GRANT del README, ejecutado en AppControlHH por su propietario.
5. En **Functions → Variables de entorno**, añadir **PROJECTS_DATABASE_URL**. Ejemplo sin credenciales reales:

   ```text
   postgresql+psycopg://LECTOR:CLAVE_URL_ENCODED@SERVIDOR.postgres.database.azure.com:5432/AppControlHH?sslmode=verify-full&sslrootcert=/home/site/wwwroot/certs/azure-postgresql-roots.pem
   ```

   Es un secreto del backend; no añadirlo a App Service ni VITE_. Reutilizar hostname, TLS y acceso de red vigentes si es el mismo servidor. Para otro servidor autorizar su conectividad/DNS desde Functions, sin abrir acceso público indiscriminado. La contraseña es de PostgreSQL, no una contraseña del portal. La URL requiere verify-full en producción, con el certificado público del paquete. [TLS PostgreSQL](https://learn.microsoft.com/en-us/azure/postgresql/security/security-tls-how-to-connect).
6. Publicar **api** y **client** desde sus carpetas separadas en VS Code, con las exclusiones existentes y build remoto. No cambian el comando PM2 ni API_TARGET/FUNCTION_PROXY_KEY. Reiniciar Functions y portal tras guardar configuración y desplegar; los cambios de ajustes reinician Functions por defecto. [Configuración de Functions](https://learn.microsoft.com/en-us/azure/azure-functions/functions-how-to-use-azure-function-app-settings).
7. En Administración → Empresas → Editar, marcar la empresa interna. Las otras son externas. Comprobar login y solicitudes de ambos tipos. Los usuarios CLIENT ahora consultan sus solicitudes, no las de todos los clientes de su proyecto anterior. TECH mantiene solo asignaciones propias. Los borradores ajenos siguen privados.
8. Probar búsqueda interna por código/nombre y mayúsculas, envío sin ensayos, recepción parcial con sacos/peso, edición agregando ensayos, OT manual, aprobación/asignación y PDF. Coordenadas este/norte deben aceptar vacío. Al editar datos históricos completar distrito/provincia/departamento; no se inventaron valores en 05.

No se añade tabla/servicio de catálogo ni se cambia Blob. PROJECTS_DATABASE_URL solo se utiliza al buscar/validar proyectos internos nuevos; si AppControlHH no responde, solicitudes existentes, login y documentos siguen operando. Para revertir esta migración, restaurar base y paquetes compatibles coordinadamente: el paquete v3 no funciona sobre esquema4. Las antiguas tablas de proyectos solo pueden recuperarse del respaldo. No restaurar un dump sobre lab_lc activo ni borrar PDF por la actualización.

Local: mismos pasos SQL sobre **lab_lc_v3**, manteniendo el nombre; añadir PROJECTS_DATABASE_URL a local.settings.json sin sobrescribirlo. Reiniciar las dos ventanas Anaconda. No apuntar la configuración local a Azure accidentalmente.

## 1. Recursos y red antes de publicar

Crear en una misma región con disponibilidad de Flex: App Service Linux **Basic B1 / Node 24 LTS**, Functions **Flex Consumption / Python 3.12 / 2048 MB**, PostgreSQL Flexible Server PostgreSQL 17, almacenamiento del host de Functions, almacenamiento de informes StorageV2 Standard y Application Insights. B1 es punto inicial, no una capacidad garantizada; observar carga y ajustar. B1 y Flex no ofrecen el flujo de slots descrito para otros planes: conservar paquetes/configuraciones para reversión. No habilitar Easy Auth: los usuarios acceden con correo y contraseña propios.

Red propuesta `10.40.0.0/16` (cambiar si se superpone con redes corporativas):

| Subred | CIDR | Uso/delegación |
|---|---|---|
| portal | 10.40.1.0/26 | Integración saliente App Service; Microsoft.Web/serverFarms |
| functions | 10.40.2.0/24 | Integración Flex; Microsoft.App/environments |
| endpoints | 10.40.3.0/24 | Endpoints privados, sin delegación |
| GatewaySubnet | 10.40.4.0/27 | VPN Gateway; nombre obligatorio |
| dns-inbound | 10.40.5.0/28 | Azure DNS Private Resolver, Microsoft.Network/dnsResolvers |

Crear VPN Gateway basado en rutas, SKU VpnGw1, conexión punto a sitio OpenVPN, autenticación por certificado y pool de clientes `172.20.100.0/24` sin solapamientos. Instalar certificado cliente y perfil VPN solo en equipos de operación; nunca en el repositorio. Crear Private Resolver inbound en su subred y configurar su IP como DNS del perfil VPN; volver a descargar el perfil al modificar DNS. Integrar App Service y Functions en sus subredes respectivas.

Crear PostgreSQL con modo de red que admita **Private Endpoint** (no mezclar con el modo de subred delegada de PostgreSQL); crear endpoint y deshabilitar acceso público después de verificar conectividad. Crear endpoints privados para Functions y Blob de informes. Vincular a la VNet las zonas `privatelink.azurewebsites.net`, `privatelink.postgres.database.azure.com` y `privatelink.blob.core.windows.net`; aceptar los grupos DNS automáticos del endpoint. La zona de App Service debe incluir los registros de Functions y su SCM cuando corresponda. App Service del portal conserva entrada pública HTTPS para clientes externos; Functions, PostgreSQL e informes quedan privados.

El almacenamiento del host y el contenedor de despliegue de Flex son distintos de los informes. Conservar la configuración generada al crear Flex y aplicar los endpoints Blob/Queue/Table que use el host, sus zonas privadas y acceso desde la subred Functions antes de deshabilitar su red pública. No eliminar contenedores de despliegue ni de claves. No aplicar permisos del contenedor de informes como sustituto de los permisos del host.

Antes de publicar: desde el equipo conectado a VPN, resolver con `Resolve-DnsName` los nombres normales de Functions, PostgreSQL y Storage; deben resolver a IP privadas. Probar 443 y 5432 con `Test-NetConnection`. Usar siempre el hostname normal, no una IP ni el nombre privatelink en las conexiones TLS. Si falla DNS/VPN, corregirlo antes del despliegue; no abrir temporalmente todos los servicios a Internet.

Referencias: [integración App Service](https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration), [red de Functions](https://learn.microsoft.com/en-us/azure/azure-functions/functions-networking-options), [VPN punto a sitio](https://learn.microsoft.com/en-us/azure/vpn-gateway/point-to-site-about).

## 2. PostgreSQL desde cero

Desde el equipo de operación conectado por VPN, usando VS Code con cliente PostgreSQL o psql:

1. Conectado a `postgres`, ejecutar `sql/00_create_database.sql` fuera de transacción. Crea **lab_lc**. No usar el script local.
2. Cambiar conexión a `lab_lc` y ejecutar `sql/01_schema.sql` y después `sql/02_catalog.sql`.
3. **No ejecutar `03_demo.sql`** en producción.
4. Opcional y recomendado: crear rol LOGIN `lab_runtime` sin superusuario, CREATEDB ni CREATEROLE. Asignar contraseña con un diálogo seguro o `\password lab_runtime` en psql. Conservar al propietario del esquema como cuenta de instalación separada.
5. Si se creó ese rol, como propietario ejecutar `sql/04_runtime_permissions.sql` en `lab_lc`. El script usa la base de la conexión; verificarla antes con `SELECT current_database();`.
6. Configurar lectura de AppControlHH (sección 0, pasos 4–5).
7. Inicializar el primer administrador con `python manage.py bootstrap` desde `api` en el equipo autorizado, con variables privadas de producción. El comando pregunta correo, nombre y contraseña sin eco. Usar la cuenta configurada para la aplicación; si elegiste conservar tu cuenta existente, no es obligatorio crear lab_runtime ni ejecutar 04. Las variables de entorno prevalecen sobre local.settings.json; abrir una ventana exclusiva y cerrarla al finalizar.

En local el script de creación es `00_create_database_local.sql`, seguido de 01, 02 y opcionalmente 03. No se cambia tu `local.settings.json`. `manage.py migrate` acepta los nombres previstos y exige base vacía o esquema compatible; `demo` rechaza siempre `lab_lc`, incluso si APP_ENV se configura mal.

TLS: `sslmode=verify-full`. Se incluye api/certs/azure-postgresql-roots.pem, descargado de los emisores oficiales y verificado el 11/09/2026. Para renovarlo, descargar desde la documentación oficial los certificados raíz públicos **DigiCert Global Root G2** y **Microsoft RSA Root CA 2017**, verificando emisor y vigencia; concatenar PEM en `api/certs/azure-postgresql-roots.pem`. No incorporar certificados intermedios, certificados de servidor ni claves privadas. El paquete admite ese directorio. Usar en Linux `sslrootcert=/home/site/wwwroot/certs/azure-postgresql-roots.pem`; comprobar que exista tras el despliegue. Si el montaje del plan usa otra ruta, configurar la ruta real antes del primer acceso. [TLS y rotación de certificados](https://learn.microsoft.com/en-us/azure/postgresql/security/security-tls).

## 3. PDF: cuenta y contenedor

Crear cuenta StorageV2 Standard, redundancia ZRS donde esté disponible, acceso seguro obligatorio, TLS mínimo 1.2, acceso anónimo de blobs deshabilitado y espacio de nombres jerárquico desactivado. Crear contenedor **lab-informes**, nivel de acceso **Private**. Deshabilitar acceso público de red tras comprobar endpoint privado/DNS. No habilitar sitio web estático ni CORS: el navegador descarga mediante la API.

Habilitar identidad administrada de sistema en Functions. En IAM del contenedor lab-informes, asignarle **Storage Blob Data Contributor**, con alcance del contenedor. Esperar propagación RBAC. `DefaultAzureCredential` usa esa identidad en Azure; no necesita una clave de cuenta para los PDF. Deshabilitar acceso mediante claves compartidas en esta cuenta dedicada si ningún otro consumidor lo requiere.

No crear carpetas: la aplicación genera claves de archivo por solicitud e informe. `informes.clave_archivo` guarda esa referencia; PostgreSQL no contiene el PDF. Cada carga conserva una versión propia. Activar versionado de blobs, eliminación temporal de blobs y contenedores con 30 días iniciales de retención. Ajustar la retención a la política empresarial y evitar reglas lifecycle que eliminen archivos todavía referenciados.

## 4. Variables de Functions y publicación del backend

Plantillas sin secretos en `docs/settings/functions.example.json` y `docs/settings/app-service.example.json`, formato de edición avanzada del portal. Reemplazar marcadores en una copia privada; combinar con los ajustes existentes, no reemplazar la configuración del host. No guardar la copia con secretos en el proyecto.

| Variable propia | Valor |
|---|---|
| APP_ENV | production |
| APP_ORIGIN | https://HOST-PORTAL; origen exacto sin ruta/barra final |
| DATABASE_URL | postgresql+psycopg://lab_runtime:CLAVE_URL_ENCODED@HOST.postgres.database.azure.com:5432/lab_lc?sslmode=verify-full&sslrootcert=/home/site/wwwroot/certs/azure-postgresql-roots.pem |
| PROJECTS_DATABASE_URL | Conexión privada a AppControlHH; mismo formato TLS que DATABASE_URL, cuenta autorizada a leer public.proyecto(id_proyecto,nombre). |
| STORAGE_MODE | azure |
| STORAGE_ACCOUNT_URL | https://CUENTA-INFORMES.blob.core.windows.net |
| STORAGE_CONTAINER | lab-informes |

`SESSION_IDLE_MINUTES` y `SESSION_HOURS` ya no se leen: las sesiones son persistentes, se renuevan con la actividad hasta un límite técnico de 400 días y terminan al cerrar sesión o al revocarse. Si existen en la Function App, se pueden eliminar.

Codificar caracteres especiales de usuario/contraseña en la URL; nunca poner la URL en comandos compartidos, logs o capturas. Configurar secretos en variables privadas del servicio o referencias Key Vault. No subir local.settings.json. No definir UPLOAD_DIR en Azure. Mantener los ajustes generados para almacenamiento del host y Application Insights. Para esta instalación inicial usar la conexión protegida de almacenamiento del host generada por Azure; su acceso de red privado debe funcionar. Migrar ese host a identidad requiere sus roles específicos, no solo el permiso de informes.

**Flex:** Python y versión 3.12 son propiedades del runtime del recurso. No copiar como ajustes `FUNCTIONS_WORKER_RUNTIME`, `FUNCTIONS_EXTENSION_VERSION`, `WEBSITE_RUN_FROM_PACKAGE`, `SCM_DO_BUILD_DURING_DEPLOYMENT` ni `ENABLE_ORYX_BUILD` de guías para otros planes. Tampoco Always On; Flex utiliza opciones propias de escalado/always ready. Usar una instancia HTTP always ready y concurrencia HTTP asignada manualmente en 4 (Python usa 1 si se deja al sistema); revisar latencia de arranque y conexiones antes de abrir acceso amplio. El pool permite hasta cinco conexiones por proceso; dimensionar máximo de instancias y presupuesto de PostgreSQL conjuntamente.

Instalar extensión Azure Functions de VS Code, iniciar sesión en la suscripción correcta y **abrir api como carpeta del workspace**. Seleccionar `Azure Functions: Deploy to Function App...`, destino Flex correcto, con compilación remota. La raíz publicada debe contener host.json, function_app.py y requirements.txt. Incluir requirements.lock.txt, schema_names.py, blueprints, services, módulos comunes, logo y certificados públicos. `.funcignore` excluye secretos, PDFs locales, entornos, cachés, pruebas y manage.py. No copiar dependencias de Windows a Linux.

Comprobar en logs que se instalaron requisitos y se descubrieron funciones. Crear/obtener una **host function key** para que el proxy pueda invocar todas las rutas; no usar la master key. Guardarla solo en App Service. Mantener AuthLevel.FUNCTION además de la sesión del usuario. Sin CORS comodín ni Easy Auth. [Despliegue remoto](https://learn.microsoft.com/en-us/azure/azure-functions/functions-deployment-technologies), [ajustes de Flex](https://learn.microsoft.com/en-us/azure/azure-functions/functions-app-settings#flex-consumption-plan).

## 5. Frontend: VS Code, build y arranque

`npm run build` genera únicamente `dist`; **no comprime la aplicación ni incluye el servidor proxy**. La ruta principal es publicar **client completo con exclusiones**, y construir en Azure. No seleccionar dist.

1. Abrir `client` como carpeta en VS Code para aplicar su `.vscode/settings.json`.
2. Verificar localmente `npm ci`, `npm run lint`, `npm test`, `npm run build`.
3. App Service: publicación de código, Linux, Node **24 LTS**, B1; HTTPS Only, TLS mínimo 1.2, Always On habilitado; integración VNet configurada. No contenedor personalizado.
4. Definir las variables de la tabla siguiente antes de publicar.
5. Extensión Azure App Service → **Deploy to Web App...** → seleccionar client y el recurso correcto. Confirmar despliegue con build remoto. Se incluyen src, public, index.html, vite.config.js, package.json, package-lock.json, server.mjs y ecosystem.config.cjs. Se excluyen dist local, node_modules, pruebas, secretos y archivos privados.
6. Confirmar en logs restauración de dependencias y ejecución de Vite. Verificar que dist/index.html exista en la aplicación publicada.
7. Comando de inicio: **`pm2 start ecosystem.config.cjs --no-daemon`**. El PM2 provisto por la imagen Node supervisa server.mjs en primer plano. `npm start` sigue disponible para ejecutar localmente el paquete construido. No usar vite preview en producción.

| Variable App Service | Valor |
|---|---|
| NODE_ENV | production |
| SCM_DO_BUILD_DURING_DEPLOYMENT | true (solo App Service, no Flex) |
| NPM_CONFIG_PRODUCTION | false (Vite/Tailwind necesitan devDependencies al construir) |
| API_TARGET | https://HOST-FUNCTIONS.azurewebsites.net, sin /api |
| FUNCTION_PROXY_KEY | host function key privada |

No fijar PORT: el servidor utiliza el puerto de la plataforma. No definir secretos VITE_. Health Check `/healthz` verifica el proceso del portal, no la disponibilidad de PostgreSQL/Blob; monitorizar adicionalmente operaciones reales. No publicar mapas de código con secretos ni habilitar logs de cuerpos/cookies.

VS Code comprime los archivos al publicar. `.gitignore` controla Git, **no sustituye** appService.zipIgnorePattern ni `.funcignore`. Si se abre la raíz del monorepo, los ajustes anidados no se aplican: abrir cada carpeta por separado como se indica.

[Node, build y PM2 en App Service](https://learn.microsoft.com/en-us/azure/app-service/configure-language-nodejs).

## 6. Aceptación antes de admitir clientes

- Revisar el paquete: sin configuraciones privadas, PDFs locales, claves o entornos Windows; con lockfiles, logo y CA públicos.
- Probar /healthz, login, persistencia de sesión, cierre y revocación con ADMIN y cuenta creada desde la plataforma.
- Marcar empresa interna; probar búsqueda de catálogo de AppControlHH y solicitud externa sin selector. Verificar privacidad por autor y asignación del técnico, sin membresías de proyecto.
- Probar CSRF/origen incorrectos, borradores exclusivos y técnicos compartiendo solicitud sin ampliar alcance.
- Cargar PDF válido hasta 20 MiB, descargarlo con usuario autorizado y denegar otra empresa. Confirmar acceso anónimo al blob denegado y disponibilidad inmediata de la versión nueva.
- Recargar una URL interna y comprobar proxy, cookies Secure/HttpOnly/SameSite y filtros.
- Verificar DNS privado desde App Service/Functions y acceso administrativo por VPN. La URL pública de Functions no debe permitir acceso desde fuera de la red.
- Application Insights: alertas 5xx, latencia, fallos Blob y saturación/conexiones de PostgreSQL; no registrar credenciales ni documentación.

## 7. Respaldos y reversión

Configurar PostgreSQL PITR con retención inicial de 30 días y probar una restauración. Ajustar RPO/RTO con el responsable. Copia lógica opcional: `pg_dump -h HOST -U OPERADOR -d lab_lc -Fc -f lab_lc_FECHA.dump`, contraseña interactiva o PGPASSFILE privado, TLS verificado. Respaldar también los blobs/versiones referenciados: el dump no contiene los PDF.

Restaurar a base nueva con `pg_restore --no-owner --no-privileges --exit-on-error`, sin ejecutar antes 01_schema.sql. Reaplicar permisos runtime. Restaurar archivos a contenedor privado de recuperación y conciliar tamaño/SHA256. Revocar sesiones restauradas antes de habilitar tráfico. Mantener el servicio en mantenimiento durante la restauración coordinada.

Conservar paquetes frontend/API y configuración de la misma entrega. B1/Flex: revertir ambos mediante redespliegue del paquete anterior; no dar instrucciones de swap de slots inexistentes. No apuntar una entrega a un esquema incompatible. Cualquier cambio futuro de esquema necesita estrategia de reversión propia.

Una carga escribe Blob antes del commit SQL: un fallo puede dejar un archivo huérfano invisible a usuarios. Su limpieza requiere conciliación con informes y antigüedad de seguridad, nunca borrar objetos recientes automáticamente. Probar recuperación periódicamente. Recursos privados, VPN, DNS Resolver y respaldos generan costes adicionales a App Service/Functions.
