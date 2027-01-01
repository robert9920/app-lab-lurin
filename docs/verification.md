# Verificación del esquema 16

## Campos obligatorios

En local, con PostgreSQL 17 aislado y datos ficticios. Solo cambia client: ni validaciones, ni API, ni esquema.

- **Contra la API.** 86 comprobaciones. Quitar cada dato marcado se rechaza, o aparece en «Falta completar» al calcular una cotización, y enviar solo los marcados se acepta. «Categoría» es la excepción: la exige solo la pantalla.
- **Chrome con Playwright.** En todos los formularios, a 1440 y 390 px, la marca coincide con la lista esperada y con lo que anuncia el control. Incluye los casos que dependen de otro dato: rol Cliente, condición de la muestra, acción elegida, rechazo, origen, partidas EXT, plazo sin sugerencia y excepción de precio.
- **Flujos completos.** Las 25 comprobaciones de crear, cotizar, aprobar, editar y administrar siguen correctas.
- **Frontend.** Pasaron Prettier (JSX), ESLint, 38 pruebas y la compilación de Vite.
- **Pendiente en el entorno real.** Publicar client.

## Ediciones de la solicitud y filtros

En local, con PostgreSQL 17 aislado y datos ficticios. No cambia el esquema.

- **Backend.** Pasaron 150 pruebas y Ruff. Las nuevas comprueban que el borrador no cuenta ediciones, que un guardado con varios cambios suma uno, que retirar y volver a solicitar suman y que la revisión y los comentarios no. También, que la búsqueda usa solo códigos, la fecha de emisión y los dos estados añadidos en Cotizaciones.
- **Frontend.** Pasaron Prettier (JSX), ESLint, 38 pruebas y la compilación de Vite.
- **Chrome con Playwright,** contra Functions con `lab_runtime`: 17 listas de seis usuarios, a 1440, 1100 y 390 px. Se usó cada filtro con opciones, se recargó la página y se limpió. Filas parejas, panel plegado en móvil y ninguna página desbordada. Los ensayos de las tarjetas de Inicio coinciden con los de Trabajo.
- **Flujos completos.** Las 25 comprobaciones de crear, cotizar, aprobar, editar y administrar siguen correctas.
- **Pendiente en el entorno real.** Publicar api y client juntos.

## Diseño homogéneo

En local, con PostgreSQL 17 aislado y datos ficticios. Solo cambia client: ni API, ni esquema, ni permisos.

- **Medición antes y después.** Chrome recorrió 57 pantallas en cada tamaño (1440 y 390 px), con cliente, jefatura, técnico, Comercial y administración, incluido el ingreso. Los últimos retoques se volvieron a medir con cliente y Comercial.
  - Títulos de sección: de 16 y 20 px a 20 px en todas. Margen de tarjeta: de 16 a 27 px a 24 px en escritorio y 18 px en móvil. Separación bajo el título: 12 px.
  - Textos con contraste menor de 4,5:1: ninguno. Antes los había en pestañas, etiquetas, descripciones y mensajes sin datos.
  - Las llamadas a la API de cada pantalla son idénticas y ninguna página se desborda a lo ancho.
- **Mensajes sin datos.** Comprobados en Resumen, Recepción, Ensayos, Documentos e Historial.
- **Flujos completos.** 25 comprobaciones correctas: crear, enviar, revisar, cotizar, aprobar, editar, nueva revisión con evidencia, usuarios, contraseñas y catálogo.
- **Frontend.** Pasaron Prettier (JSX), ESLint, 37 pruebas y la compilación de Vite. El backend no cambió.
- **Pendiente en el entorno real.** Publicar client.

## Confirmaciones de 3 segundos y cancelación de solicitudes

En local, con PostgreSQL 17 aislado y datos ficticios. No cambia el esquema.

- **Backend.** Pasaron 148 pruebas y Ruff. Las dos nuevas comprueban que el autor cancela con motivo antes de aprobar la cotización, el rechazo sin motivo o solo con espacios, el bloqueo tras aprobar él o Comercial con evidencia (también con una revisión posterior pendiente o rechazada) y que Comercial conserva la opción con motivo.
- **Frontend.** Pasaron Prettier, ESLint, 37 pruebas y la compilación de Vite.
- **Chrome con Playwright,** contra Functions con `lab_runtime`: 23 comprobaciones correctas con cliente, Comercial, jefatura y administración, en escritorio y móvil. La confirmación aparece una sola vez, sigue visible al pasar del formulario a la ficha y desaparece a los 3,5 s. El motivo de cancelación se ve arriba de la ficha y en Historial.
- **Pendiente en el entorno real.** Publicar api y client.

## Avisos de error visibles y limpieza que conserva las cotizaciones directas

En local, con PostgreSQL 17 aislado y datos ficticios. No cambia el esquema.

- **Limpieza.** `sql/limpieza_solicitudes.sql` se ejecutó con 3 solicitudes, 3 cotizaciones directas y 1 de solicitud, con dos revisiones cada una y una decisión.
  - Conservó 2 empresas, 6 usuarios con su última conexión, 58 ensayos, las 3 cotizaciones directas con sus 6 revisiones y las reglas. El resto quedó en 0.
  - El correlativo quedó en 107, el mayor directo con el prefijo actual, y la siguiente solicitud fue SOL-26-00000001.
  - Una modificación provocada del catálogo revirtió todo, con los triggers activos.
  - Se comprobaron la segunda ejecución, una base sin cotizaciones directas y el rechazo en otro esquema.
  - Sobre una base ya limpia se emitió una cotización directa y se creó y cotizó una solicitud.
- **Backend.** Pasaron 146 pruebas y Ruff. La nueva comprueba que el cierre indique solo lo que falta.
- **Frontend.** Pasaron Prettier, ESLint, 35 pruebas y la compilación de Vite.
- **Chrome con Playwright.** 18 comprobaciones correctas. El aviso apareció una sola vez, dentro de la ventana y sobre lo demás:
  - «Cerrar servicio» al final de la página, en escritorio y en móvil;
  - carga de informe, recepción, ensayos de la ficha y Trabajo;
  - modal de Administración, reglas de cotización e ingreso en móvil;
  - matriz con celdas inválidas, solicitud inexistente y edición no permitida.

  El aviso duró 10,6 s y se cerró con su botón sin cerrar el modal.
- **Pendiente en el entorno real.** Publicar api y client. La limpieza no se ejecutó en ninguna base real.

## Comercial y aprobación de cotizaciones

Todo se ejecutó en local, en un PostgreSQL 17 aislado y con datos ficticios.

- **Migración 15→16.** [SQL 14](../sql/14_comercial_aprobacion_cotizaciones.sql) conservó los códigos existentes y marcó exentos los 13 ensayos ya aprobados. La segunda ejecución se rechazó. La estructura final coincide con la instalación limpia. Doce altas simultáneas como `lab_runtime` dieron SOL-26-00000001 a SOL-26-00000012, sin repetidos ni saltos. `lab_runtime` no puede eliminar decisiones.
- **Limpieza.** Ambos scripts terminaron en COMMIT, también con una cotización ya decidida, y la numeración volvió a SOL-26-00000001.
- **Backend.** Pasaron 145 pruebas y Ruff. Las 13 nuevas (`test_schema16.py`) cubren numeración, edición con ensayos aprobados, permisos por rol, privacidad de cotizaciones, decisión con PDF desactualizado, evidencia obligatoria, ensayos que no pueden salir, inicio bloqueado y permitido, contraseña temporal, catálogo de jefatura y Excel.
- **Frontend.** Pasaron Prettier, ESLint, 35 pruebas y la compilación de Vite.
- **Chrome con Playwright,** contra Functions con el rol `lab_runtime`: 25 comprobaciones correctas del recorrido completo con cliente, Comercial, jefatura y administración. Incluyen campos en gris, Excel de jefatura, aprobación del cliente, nueva revisión con ensayos bloqueados, aprobación con evidencia, contraseña generada y elegida, vista móvil e íconos.
- **Sin ejecutar.** Las pruebas de `client/e2e` corresponden a esquemas anteriores (usan el título de solicitud retirado y la revisión por jefatura) y no se actualizaron.
- **Pendiente en el entorno real.** Aplicar SQL 14 con respaldo, publicar api y client, y repetir el recorrido en Azure, incluida la evidencia en Blob. No se modificaron las bases de usuario ni Azure.

## Solicitud del cliente · etapa 1 (esquema 15)

- **Migración.** En una instancia aislada de PostgreSQL 17, se preparó `lab_lc_v15_migration_test` con el esquema 14 de Git, catálogo, datos de prueba y permisos. [SQL 13](../sql/13_solicitud_cadena_custodia.sql) conservó los identificadores, códigos, versiones y estados de las tres solicitudes, y dejó 18 tablas en la versión 15. Se rechazó la repetición del script y se comprobó el permiso de inserción de `lab_runtime` en `cadenas_custodia`.
- **Instalación limpia.** Se ejecutaron los scripts 01 a 04 en `lab_lc_v15_unit_test`. Las columnas, tipos, nulabilidad y valores predeterminados coincidieron con la base migrada.
- **Backend.** Pasaron las 132 pruebas de pytest en la base aislada. Se comprobaron, entre otros casos, borradores incompletos, validación de envío, permisos de lectura y modificación de la cadena, sustitución, fallos de almacenamiento, reintentos, limpieza y exportaciones. Ruff y la comprobación de formato pasaron en los archivos Python revisados.
- **Frontend.** Pasaron las 30 pruebas, lint y build. En Chrome con API simulada se revisaron el formulario de escritorio (1366 × 900) y móvil (390 × 844), la precarga del solicitante y del origen, el adjunto PNG, el autoguardado y la reapertura del borrador. El desplazamiento horizontal quedó contenido en la matriz.
- **Exportación.** Con C1/M1 y C2/M1, el PDF y el Excel mostraron dos ensayos de humedad y uno de granulometría, tres en total. Se revisó el PDF con cero, dos y diez tipos de ensayo y textos largos. En Excel se verificaron los conteos y las columnas inmovilizadas.
- **Pendiente en el entorno real.** Probar desde el navegador con Functions y AppControlHH reales, verificar la carga, sustitución, descarga y eliminación en el almacenamiento privado de Azure y seguir la [guía de publicación](deployment.md). No se modificaron las bases de usuario ni se publicó en Azure.

## Edición de la última revisión de cotización y columna Cotizador (esquema 14)

- **Migración (base ficticia `lab_lc_v14_migration_test`):**
  - Se instaló el esquema 13 desde Git (01+02+03) y se aplicó SQL12: queda la versión 14, el trigger `revisiones_cotizacion_protegidas` y UPDATE de `lab_runtime` solo sobre `clave_archivo, clave_idempotencia, datos, huella_peticion, sha256, tamano_bytes`.
  - Repetir SQL12 se rechaza con «Se requiere esquema 13».
  - `limpieza_solicitudes.sql` y `limpieza_datos_operativos.sql` terminaron en COMMIT sobre esa base, con el trigger nuevo habilitado al final.
- **Backend:** pasaron 127 pruebas en `lab_lc_v14_unit_test` (instalación limpia 01+02+03) y Ruff; `manage.py migrate` reconoce la versión 14. La prueba nueva de edición comprueba:
  - mismo id, número, emisor y fecha de creación, con datos y sha256 nuevos;
  - el PDF anterior se elimina tras confirmar la transacción y la descarga devuelve el nuevo con el cliente corregido;
  - reintento idempotente; un fallo de subida revierte la edición y conserva el PDF anterior;
  - 409 con sha256 desactualizado o cuando ya existe R2; 400 al enviar la edición a `/quotes/issue` o con otra cotización; 403 sin QUOTER;
  - el trigger impide actualizar una revisión que no es la última, cambiar su número y eliminarla;
  - `creator_name` en la lista y orden `sort=creator`.
- **Frontend:** pasaron Prettier, ESLint, las 27 pruebas y la compilación de Vite.
- **Chrome con Playwright,** con func y Vite en puertos 7072/5174 contra `lab_lc_v13_ui_test` migrada a 14:
  - Se emitió COT-26-105 R1. «Editar» aparece solo en la última revisión y el editor muestra «Rev. 1 · edición».
  - Se cambió el cliente, se añadió «Contenido de Humedad» desde el tarifario y se guardó tras confirmar el aviso de reemplazo.
  - El historial sigue con una sola revisión R1, con el cliente y total nuevos y «Editada por Administrador del piloto · fecha».
  - El PDF descargado (`COT-26-105-R1.pdf`) contiene el cliente corregido y el ensayo añadido, no el cliente original. En el almacenamiento local de la cotización queda un único PDF.
  - La lista muestra la columna «Cotizador».
- **Pendiente:** ejecutar SQL12 en la base real (con respaldo) y publicar api y client; repetir la prueba en Azure, incluida la eliminación del blob reemplazado.

## Método pendiente oculto y columnas redimensionables (esquema 13 sin cambios)

- **Backend:** pasaron 126 pruebas en `lab_lc_v13_unit_test` y Ruff. La exportación PDF/xlsx muestra un método real (ASTM D2216) y omite «Por confirmar con laboratorio».
- **Frontend:** pasaron Prettier, ESLint, las 27 pruebas (incluida la de `knownMethod`) y la compilación de Vite.
- **Chrome con Playwright,** con func y Vite en puertos 7072/5174 contra `lab_lc_v13_ui_test`, donde LC-001 lleva el método «Por confirmar con laboratorio»:
  - **Método:** «Contenido de Humedad» no muestra método y «Análisis Granulométrico…» muestra ASTM D6913. Los .pdf y .xlsx descargados no contienen el texto pendiente.
  - **Arrastre** (cabecera y celdas cambian a la vez):
    - ensayo: 100 → 180 px;
    - Calicata/sondaje: 150 → 210 px;
    - Muestra: 130 → 90 px;
    - Observaciones: 210 → 310 px.
  - **Columnas fijas:** con desplazamiento horizontal siguen contiguas y alineadas con su cabecera.
  - **Restablecer y teclado:** el doble clic devuelve el ensayo a 100 px y la flecha derecha suma 10 px.
- **Pendiente:** publicar el client (y la api, por la exportación) y repetir en Azure.


- **Backend:** pasaron 126 pruebas en `lab_lc_v13_unit_test`, además de Ruff.
  - Una sesión sigue respondiendo tras 3 días sin actividad. Renueva `vence_en` a 400 días y `/session` reenvía la cookie con `Max-Age` de 400 días. Con `vence_en` vencido devuelve 401.
  - Una partida EXT vacía o con cantidad 0 calcula con importe 0 y se emite; el PDF es válido. CATALOG con cantidad 0 se rechaza.
  - `POST /sample-matrix/{pdf|xlsx}`:
    - el PDF es válido;
    - el .xlsx tiene partes XML bien formadas, escapa `<&>` y guarda `=SUM(...)` como texto;
    - devuelve 403 para quien no es CLIENT, 400 ante campos extra, 404 ante un ensayo inexistente o un formato no admitido y 401 sin sesión.
- **Frontend:** pasaron Prettier, ESLint, las 26 pruebas y la compilación de Vite.
- **Chrome con Playwright,** con func y Vite en puertos 7072/5174 contra `lab_lc_v13_ui_test`:
  - La sesión siguió activa al recargar tras simular 2 días de inactividad.
  - Matriz:
    - las cabeceras de ensayo son horizontales, de 100 px, con el método debajo y dos botones de icono;
    - «Quitar columna» pidió confirmación en una solicitud enviada y retiró la columna;
    - «Pegar Excel» ya no aparece;
    - «Exportar PDF» y «Exportar Excel» descargaron `muestras-SOL-DEMO-002.pdf/.xlsx`.
  - Jefatura ve en «Resumen y muestras» las columnas «Fecha / hora muestreo» y «Coordenadas (Este / Norte)».
  - En una cotización directa, una partida EXT sin datos calculó USD 0.00 y habilitó «Emitir PDF».
- **Pendiente:** publicar api y client de forma coordinada y repetir en Azure. Las variables `SESSION_IDLE_MINUTES` y `SESSION_HOURS` ya no se usan y se pueden eliminar de la Function App.

## Numeración de cotizaciones sin confirmación previa (esquema 13 sin cambios)

- Se retiró la casilla «Jefatura confirmó el prefijo y el último número emitido» de Cotizaciones → Reglas. La emisión ya no la exige y el cálculo ya no devuelve `numeration_confirmed`. La columna `numeracion_confirmada` sigue en la tabla sin uso, para no cambiar el esquema. La API rechaza con 400 un guardado de reglas que todavía la envíe.
- El último correlativo ya no tiene como mínimo el valor guardado anteriormente (104). Puede ser 0, y entonces la próxima cotización es `COT-26-001`. Solo se rechaza con 409 un valor menor que el mayor correlativo ya emitido con ese prefijo, para no repetir códigos.
- Pasaron 122 pruebas de backend en `lab_lc_v13_unit_test`, incluida una nueva:
  - guarda 0 sin confirmación y emite `COT-26-001`;
  - rechaza volver a 0 después de emitir;
  - admite 0 con otro prefijo.
- También pasaron Ruff, Prettier, ESLint, las 26 pruebas de frontend y la compilación de Vite.
- Ambos scripts de limpieza dejan el correlativo en 0; se ejecutaron de nuevo sobre copias ficticias.
- Queda pendiente publicar api y client de forma coordinada y emitir una cotización de prueba en Azure.

## Ordenamiento, rendimiento y limpieza (esquema 13 sin cambios)

Se usó un clúster PostgreSQL 17 temporal en 127.0.0.1:55432 con bases ficticias nuevas: `lab_lc_v13_unit_test`, `lab_lc_v13_cleanup_test` y `lab_lc_v13_ui_test`. No se usaron lab_lc ni lab_lc_v3.

- **Backend.** Pasaron 121 pruebas, entre ellas 10 nuevas en `tests/test_sorting.py`. Comprueban:
  - cada clave `sort`/`dir` de `/requests`, `/work`, `/reports` y `/quotes`, con el mismo conjunto de filas y el mismo total que sin orden, para MANAGER, CLIENT y TECH;
  - el orden ascendente y descendente, y páginas ordenadas sin solapamiento;
  - el error 400 ante claves o sentidos no permitidos;
  - la escritura del último acceso como máximo una vez por minuto.

  Las pruebas existentes de caducidad por inactividad y de límite 429 siguen pasando. Ruff pasó en el código modificado.
- **Frontend.** Pasaron 26 pruebas (5 nuevas de `sorting.js`), ESLint, Prettier y la compilación de Vite. Con `node server.mjs` local, `/assets` se sirve con gzip y `Cache-Control: public, max-age=31536000, immutable`, e `index.html` con `no-store`. El JS principal transfiere 145 KB comprimido frente a 455 KB.
- **Chrome con Playwright** (func y Vite locales contra `lab_lc_v13_ui_test`):
  - Ordenamiento en Solicitudes por código ascendente y descendente, y por fecha objetivo.
  - Ordenamiento en Trabajo por muestra, Administración por nombre y muestras de la ficha.
  - En Reglas de cotización, «Reglas guardadas.» y el botón comparten el mismo centro vertical.
  - Revisados también Recepción, Historial, el editor de cotización y el modal de revisión de ensayos.
- **Limpieza.** `sql/limpieza_datos_operativos.sql` se ejecutó sobre datos ficticios en las 17 tablas: actividad administrativa, informe, foto, cotización con revisión, sesiones, límites, conexiones y borrador retirado. Quedaron 58 ensayos, solo admin@example.com sin empresa, 0 empresas, el correlativo en 0 y la versión 13. Los cuatro triggers volvieron a quedar activos y la siguiente solicitud fue SOL-00000001. Sin el administrador, el script se detuvo antes de borrar.
- **Limpieza de solicitudes y cotizaciones.** `sql/limpieza_solicitudes.sql` se ejecutó sobre una copia ficticia con:
  - 6 solicitudes, incluido un borrador, con informe y foto;
  - una cotización generada desde una solicitud y una directa, cada una con su revisión;
  - un borrador eliminado y actividad administrativa.

  Quedaron 0 solicitudes, 0 cotizaciones y 0 revisiones. Se conservaron las mismas 2 empresas, los 5 usuarios con sus 3 sesiones, 58 ensayos y 4 eventos administrativos. El correlativo quedó en 0, los triggers quedaron activos y la siguiente solicitud fue SOL-00000001.
- **Pendiente en Azure.** Fijar la concurrencia HTTP manual en 4 y el máximo de instancias, publicar api y client, y medir `Server-Timing` y la carga real. Vaciar el contenedor Blob tras la limpieza. Las pruebas locales no verifican Flex Consumption, la red privada ni el almacenamiento desplegado.

## Verificación previa del esquema 13

La instalación limpia y la migración SQL 11 se validaron en bases ficticias. Se conservaron las solicitudes y muestras existentes. Para la conexión histórica se comprobó que el servidor eligiera el instante más reciente entre sesión e inicio de sesión.

Pasaron 111 pruebas del backend y 21 del frontend, Ruff, ESLint y la compilación de Vite. Se comprobó la eliminación con fotos, la recuperación de una falla de limpieza y la protección del historial activo. Se simularon peticiones concurrentes de autoguardado y envío con conexiones separadas a PostgreSQL.

En Chrome se verificaron los conteos al desplazar la matriz a 1500 y 390 píxeles, la confirmación de borrado y la última conexión a las 20:30 de Lima. Azure Functions Core Tools registró el temporizador localmente. Queda validar su ejecución con la identidad administrada de la Function App después de publicar.

## Verificación anterior del esquema 12

La instalación limpia y SQL 10 se comprobaron en bases ficticias locales. La migración conservó el número de muestras. Las pruebas comprobaron códigos largos entre puntos distintos, duplicados sin calicata, intercambio de claves, retiros con historial y bloqueo por permisos, versión o estado.

Pasaron 107 pruebas del backend, 21 del frontend, Ruff, ESLint y la compilación de Vite. Chrome verificó la matriz en escritorio y móvil, el selector de fotos por punto, los controles de recepción e informes y los filtros de cotizaciones con descarga de la revisión encontrada.

Las dos líneas del Word exportado y de los PDF emitidos coinciden en altura y grosor. Se verificó un PDF con un cargo de cuatro líneas y una cotización de 14 páginas. Queda probar el flujo con los servicios de Azure después de publicar.

## Verificación anterior del esquema 11

Pasaron 104 pruebas de backend y 20 de frontend, Ruff, ESLint y la compilación de Vite. Se comprobaron los nombres de archivo admitidos por las exclusiones de publicación de Functions y App Service, incluidos el módulo de fotos, el certificado público, la plantilla de cotización y el servidor del frontend.

En Chrome se verificaron la revisión masiva con una decisión individual distinta y la vigencia de cotización manual y automática. La prueba de emisión comprobó los días de vigencia en el PDF de una nueva revisión y la descarga intacta de la anterior. Las pruebas de fotos cubrieron los tres formatos, una sustitución fallida, la privacidad del borrador y el alcance de un técnico en dos lotes de recepción.

Instalación limpia en `lab_lc_v11_unit_test` y actualización SQL 09 sobre un esquema 10 ficticio con datos demostrativos en `lab_lc_v11_migration_test`. Se conservó el número de muestras. Las pruebas se ejecutaron en PostgreSQL local con transacciones de prueba y almacenamiento temporal.

En Chrome se comprobó la matriz con M1, M10 y M2 pegadas desde Excel, asignación a todas, medianoche frente a hora vacía y presentación a 1450 y 390 px. Se simularon 20 minutos de inactividad y una respuesta 401 durante la carga de una foto. Al autenticarse en la misma pestaña se recuperó la selección, se reintentó la carga y quedó un solo borrador. El regreso a Solicitudes dentro de 30 segundos generó cero peticiones adicionales al listado y a los 31 segundos volvió a consultar.

### Rendimiento medido localmente

Medianas en milisegundos de cinco lecturas después de una de calentamiento. Se comparó el manejador anterior con el nuevo usando el mismo navegador Chrome, proxy Node, manejador Python y PostgreSQL. Cada solicitud ficticia tenía cuatro muestras y tres ensayos por muestra. Se leyó la primera página, con caché del cliente desactivada para esta medición. Las duraciones de las distintas capas se solapan.

| Solicitudes coincidentes | Implementación | Navegador | Proxy | Function | Llamadas SQL |
|---|---|---:|---:|---:|---:|
| 4 | Anterior | 42,1 | 16,6 | 14,6 | 11,3 |
| 4 | Esquema 11 | 35,9 | 17,0 | 14,3 | 9,6 |
| 120 | Anterior | 4273,8 | 4246,8 | 4244,7 | 4235,6 |
| 120 | Esquema 11 | 42,5 | 16,9 | 15,7 | 10,4 |

Pendiente en Azure: repetir la medición en Application Insights y comprobar la carga y la lectura autorizada de una foto con la identidad administrada después de publicar.

## Verificación anterior del esquema 10

| Comprobación | Resultado local |
|---|---|
| Esquema y migración | Instalación limpia y SQL08 sobre esquema 9 ficticio. Catorce tablas, cuatro servicios sin duplicar, columnas consistentes, datos y correlativo de solicitudes preservados. Repetir SQL08 se rechaza. |
| Backend | 98 pruebas de pytest. Cotización directa, origen vinculado, montos e IGV, tercerización, confirmación de excepciones, precio actualizado, PDF privado, revocación de acceso por rol, CSRF y recuperación después de un fallo de almacenamiento. |
| Emisión concurrente | En otra base local ficticia, emisiones directas simultáneas obtuvieron códigos distintos. Repetir una clave devolvió la revisión original. Dos emisiones concurrentes de la misma solicitud produjeron una sola revisión nueva. |
| PDF | Extracción de texto, PDF histórico idéntico y generación con partidas extensas. Se comprobó una cotización ficticia de diez páginas con tabla paginada, totales, condiciones y bloque de aceptación. Costo interno y justificación no aparecen en el PDF. |
| Seguridad y límites | Se comprobó el código 429 y Retry-After para rutas nuevas y existentes con cuota de usuario compartida. El proxy local aplicó 60/15 min en autenticación y 300/min general, e inyectó su propia Function Key en las llamadas al servidor de prueba. |
| Frontend | 17 pruebas de Vitest, ESLint y build. Chrome con API ficticia comprobó edición de reglas, cotización directa, reintento con la misma clave, carga de una revisión previa, selección parcial desde solicitud y menú por rol. Verificación de escritorio y móvil. |
| Contratos | OpenAPI, diccionario, Mermaid y SVG del esquema 10. La plantilla Word, el Excel, el código VBA y la configuración privada existente no se modificaron. |

Pendiente en Azure: aplicar SQL08, configurar las cuentas bancarias aprobadas, publicar API y cliente, confirmar numeración con jefatura y comprobar emisión, descarga y restricciones con usuarios autorizados. La revisión local no verificó la red, la Function Key ni el almacenamiento del despliegue.

Si una interrupción ocurre entre la carga del blob y la confirmación de PostgreSQL, se puede producir un archivo privado huérfano. Un reintento no crea una segunda revisión emitida. Para depurar almacenamiento comparar claves referenciadas, comprobar los respaldos y excluir las cargas recientes.

## Antecedente · esquema 9

Comprobada el **7 de octubre de 2026**. Se utilizaron exclusivamente bases ficticias locales: `lab_lc_v9_unit_test`, `lab_lc_v9_clean_test`, `lab_lc_v9_migration_test` y las dos últimas con sufijo `_recheck`. No se modificaron `lab_lc_v3`, `lab_lc`, AppControlHH, configuraciones privadas ni recursos Azure.

| Comprobación | Resultado verificado |
|---|---|
| Backend | **94 pruebas pytest aprobadas** sobre PostgreSQL, con rollback por prueba. Incluyen trece casos nuevos de borradores, envío, privacidad, motivos y alcance del técnico. Ruff sin errores. |
| Borradores | Guardado sin muestras y con filas incompletas; filas vacías omitidas, códigos repetidos y valores introducidos inválidos rechazados. Borrador privado y filtro derivado de DRAFT. Cancelación bloqueada en servidor; envío y edición posterior exigen declaración completa. Se conserva control de versión. |
| Motivos y privacidad | Observación/cancelación actuales e históricas visibles al cliente mediante una proyección limitada de actividad; muestra, ensayo, motivo, responsable y fecha. Otras notas internas siguen ocultas; el técnico solo recibe eventos de sus ensayos y muestras autorizados. |
| Migración e instalación | SQL07 actualiza **8→9 sin pérdida de registros**, conservando correlativos, contraseñas y protecciones de historial/informes. Solo cambian tres restricciones NOT NULL. Once tablas; columnas y restricciones coinciden con instalación limpia9. Repetir SQL07 se rechaza. Reproducible con `scripts/verify_schema9.py` sobre bases locales vacías permitidas. |
| Frontend | **17 pruebas Vitest aprobadas**, ESLint sin errores ni advertencias y build Vite correcto: **1839 módulos**. Búsquedas administrativas sin tildes ni diferencias de mayúsculas, filas parciales y etiquetas de borrador comprobadas. |
| Navegador y revisión visual | `scripts/check_schema9_ui.mjs`, con respuestas HTTP ficticias y sin datos reales: Guardar borrador en los tres pasos, Borrador sin cancelación, comentarios por muestra e indicaciones junto a acciones, motivos visibles y búsqueda sin tildes. Revisión de escritorio y móvil; comentarios multilínea y acciones apiladas. Capturas en `.local/review-v9/`, excluidas de publicación. |
| Documentación y contratos | README, AGENTS, deployment, OpenAPI9, diccionario de campos, Mermaid y SVG actualizados. ERD renderizado e inspeccionado. Los campos de motivos son proyecciones JSON, sin nuevas columnas. |
| Publicación | `.gitignore`, `.funcignore` y exclusiones VS Code conservan fuentes y certificados públicos, excluyendo secretos, entornos, cachés, pruebas y PDF locales. Sin nuevas dependencias, variables ni servicios Azure. |

Las restricciones iniciales del entorno para temporales de pytest y procesos auxiliares de Vite/Chrome se resolvieron con los permisos técnicos de ejecución. El primer verificador de migración encontró una limitación de codificación de consola después de las aserciones; se ajustó su salida y se repitió satisfactoriamente en bases ficticias nuevas. No hay bloqueo local pendiente.

**Publicación pendiente:** sobre una base en esquema8, ejecutar **solo `sql/07_actualizacion_borradores.sql`**, con respaldo y la aplicación detenida; publicar `api` y `client` coordinadamente. **No repetir SQL06**, que reinicia datos. En Azure comprobar guardado/envío, privacidad del borrador y motivos con cuentas autorizadas. No se verificaron recursos Azure desplegados ni se ejecutó el conjunto histórico E2E contra una API real en esta actualización: el recorrido visual usa HTTP ficticio y las reglas backend se prueban en PostgreSQL. Las pruebas locales no certifican producción.

## Antecedentes · esquema 8

Comprobada el **7 de octubre de 2026**. Se trabajó únicamente en bases ficticias locales (`lab_lc_v8_unit_test`, `lab_lc_v8_migration_test`, `lab_lc_v8_clean_test` y `lab_lc_v8_reset_test`). No se modificaron lab_lc_v3, lab_lc, AppControlHH, archivos originales de Referencia, configuraciones privadas ni recursos Azure.

| Comprobación | Resultado verificado |
|---|---|
| Catálogo oficial | **58 nombres y precios** comparados directamente con el XML del Excel original, hoja ID_Ensayos; SQL02 y SQL06 cargan LC-001…LC-058. Trabajo de Campo/Oficina excluidos, métodos por confirmar, activos y precios USD. |
| Backend | **81 pruebas pytest aprobadas** en PostgreSQL con rollback por prueba. Incluye privacidad/borradores/técnicos, revisión individual/OT/recepción/informes/cancelación y pruebas nuevas de esquema8. |
| Precio y administración | Edición por UUID cambia código sin añadir otra fila; código duplicado409. Precio positivo/finito/máximo2decimales; CLIENT/TECH sin precio ni permiso de modificación y MANAGER con lectura de precio. |
| Economía | Agregación conciliada por tipo/empresa y mes con **125 ensayos completados adicionales**; suma exacta, cancelación conserva completados, excluye proyección y cambio de precio recalcula valor. Serie12meses; economía solo ADMIN/MANAGER. La suite operativa además comprueba conjuntos superiores a100solicitudes. |
| Solicitudes y validación | Sin titulo en payload/respuesta/esquema; fecha_arribo opcional; coordenadas independientes por muestra, vacías válidas y formatos inválidos rechazados. Profundidad5.12345 preservada. Peso declarado/recibido rechaza negativos/cero/no finitos/más de1decimal; precisión de catálogo inválida rechazada. |
| SQL06 y base limpia | Version8, once tablas y catálogo58. Reinicio elimina solo datos operativos, conserva usuario/empresa/hash de contraseña/sesión/auditoría administrativa/correlativo; triggers reactivados, borrado de auditoría bloqueado y segunda ejecución SQL06 rechazada. Columnas/tipos/null/default coinciden con instalación limpia. Verificador reproducible: scripts/verify_schema8.py, solo dos bases locales vacías permitidas. |
| Frontend | **14 pruebas Vitest**, ESLint sin errores/advertencias y build Vite correcto, **1839 módulos**. Pruebas de búsqueda por nombre/código/método, categorías/activos, profundidad sin alterar valor, pegado de coordenadas, peso y filtros administrativos. |
| Chrome sintético | Administración filtra58registros, edita código/precio por ID y limpia filtros. Formulario externo sin nombre/coordenadas de cabecera, fechas opcionales; pegado30muestras con coordenadas, añadir2ensayos a todas, confirmar payload sin título y profundidad original. Selector con categorías y nombre largo. Escritorio1560px y móvil390px, sin errores de React ni desbordamiento horizontal de página; las tablas/gráficos conservan su propio desplazamiento. scripts/check_schema8_ui.mjs reproduce la comprobación con HTTP ficticio, sin API/base reales. |
| Revisión visual | Capturas de catálogo, fechas, matriz30, selector y economía en `.local/review-v8/`, inspeccionadas; diagrama SVG regenerado e inspeccionado. |
| Contratos/documentación | OpenAPI8, Mermaid/SVG, diccionario completo de campos, inventario tipográfico, README, AGENTS y deployment actualizados. Ruff y formato de archivos Python correctos. |
| Publicación | API: **29 archivos admitidos**, sin settings privados, entornos Windows, cachés, pruebas ni PDF; fuentes de economía y certificados públicos incluidos. Client conserva fuentes/build/servidor proxy/lockfile/PM2; dist sola no constituye su paquete. No se añadieron dependencias ni variables Azure. .gitignore/.funcignore y exclusiones VS Code continúan adecuadas. |

Las ejecuciones inicialmente restringidas de esbuild/temporales se completaron con los permisos técnicos necesarios. Se corrigieron una consulta mensual SQL y expectativas de pruebas antiguas que aún buscaban títulos. La primera salida del verificador SQL encontró una limitación de codificación de consola después de pasar todas sus aserciones; su mensaje final se ajustó para Windows. Las esperas del verificador de navegador se adaptaron a la actualización de React.

**Pendiente de publicación:** aplicar SQL06 explícitamente (reinicio autorizado) y publicar backend/frontend coordinadamente. Confirmar después en Azure login conservado, nuevo catálogo, precios/dashboard, solicitud/recepción/aprobación, PDFs y aislamiento real. No se verificaron servicios Azure desplegados ni se ejecutó el conjunto histórico E2E con una API real: el recorrido visual usa respuestas ficticias; las reglas backend se prueban sobre PostgreSQL. No ejecutar SQL06 automáticamente ni sobre una base que ya está en8. Las pruebas locales no certifican producción.

## Antecedentes · esquema 7

Ejecutada el **5 de octubre de 2026**. Solo se crearon y utilizaron las bases ficticias `lab_lc_v7_unit_test` y `lab_lc_v7_migration_test`; no se modificaron `lab_lc_v3`, `lab_lc`, AppControlHH, configuraciones privadas ni recursos Azure.

## Ajustes de Recepción e Informes — sin migración

Comprobados el **5 de octubre de 2026**, conservando el esquema 7 y las reglas operativas existentes.

| Comprobación | Resultado real |
|---|---|
| Backend / pytest | **68 pruebas aprobadas** en `lab_lc_v7_unit_test`, con rollback por prueba; cuatro nuevas cubren los conteos de recepción y la búsqueda de informes. La suite existente de carga, descarga, privacidad y permisos también pasa. |
| Recepción / PostgreSQL | Condiciones combinadas, conteos de una muestra una sola vez aunque tenga dos ensayos, dos técnicos con alcances distintos, filtros NOT_RECEIVED/issues/NO_OT, recepción conforme sin OT y exclusión de solicitudes canceladas/cerradas. `reception_counts` se devuelve solo con view=reception. |
| Informes / PostgreSQL | Búsqueda parcial por código o título sin distinguir mayúsculas; coincidencia solo en proyecto excluida. Proyecto independiente AND, versiones conservadas y acceso denegado a cliente ajeno o técnico sin asignación. |
| Frontend | **10 pruebas Vitest aprobadas**, ESLint sin errores ni advertencias y build Vite correcto (**1834 módulos**). |
| Python / contratos | Ruff y formato correctos en los archivos modificados. OpenAPI regenerado y comprobado: conteos de recepción y búsqueda de informes documentados; README y AGENTS actualizados. |
| Chrome / Playwright | Respuestas HTTP exclusivamente ficticias: indicadores combinados y Sin OT independiente, eliminación de status de enlaces antiguos sin restringir la primera consulta, reinicio de página, conservación de otros filtros, recarga/regreso y limpieza. Informes sin carga para ADMIN/MANAGER/TECH/CLIENT, búsqueda y proyecto separados, cero registros y carga conservada desde Documentos para MANAGER. Sin errores de React. |
| Revisión visual | Capturas de Recepción e Informes a **1560 y 390 px**, con registros y vacío, en `.local/review-reception-reports/`; inspección de indicadores compactos, paneles y tablas. |

Las primeras ejecuciones restringidas no pudieron iniciar esbuild ni gestionar temporales de pytest; se repitieron con permisos técnicos y finalizaron correctamente. La comprobación de navegador necesitó ajustar una espera de navegación, sin cambios adicionales de aplicación. No hay bloqueo local pendiente.

**Publicación pendiente:** volver a publicar `api` y `client` coordinadamente y comprobar recepción, búsqueda y descarga con los servicios Azure desplegados. Esta actualización **no requiere SQL, variables ni servicios nuevos**; no repetir SQL05 sobre una base ya en esquema 7. Las pruebas locales no verifican los recursos Azure. No se cambiaron dependencias ni las exclusiones de publicación.

## Resultados de estados y cancelación — esquema 7

| Comprobación | Resultado real |
|---|---|
| Backend / pytest | **64 pruebas aprobadas** sobre PostgreSQL ficticio, con rollback por prueba. Incluyen las pruebas anteriores adaptadas al cierre con un completado y siete casos nuevos v7. |
| Frontend / Vitest | **10 pruebas aprobadas**, cuatro archivos. Clasificación exclusiva, prioridad de cancelación/rechazo, singular/plural y distinción de muestras/ensayos. |
| Ruff / formato / ESLint | Sin errores; formato Python correcto. |
| Vite producción | Build correcto, **1834 módulos**; dist generado con el proxy conservado fuera de dist. |
| Conteos y filtros SQL | Las ocho categorías se concilian con listados/ficha/Work, decisiones mixtas y transición operativa. **125 solicitudes** ficticias verificadas: 100 filas en primera página, 25 en segunda y total completo, sin ampliación del técnico por filtros manipulados. |
| Permisos | Borradores exclusivos incluso cancelados; autor/jefatura pueden cancelar, ADMIN sin MANAGER y TECH no. Roles CLIENT+TECH mantienen resumen propio sin ampliar operaciones. Solicitud cancelada no admite comentarios ni acciones; desaparece de recepción/carga y del selector de destino de nuevos informes. |
| Cancelación y cierre | Motivo, versión y control de acceso; preservación de responsables, fechas, completados, rechazados e informes. Impresión de etiquetas sigue disponible después de cancelar. Cierre sin completados se rechaza incluso con informe y ensayos cancelados; cierre válido fija CLOSED y no permite cancelar. |
| SQL 05 | Cadena **3→4→5→6→7** en una base inicialmente vacía. También ejecución independiente de 6→7, bloqueo de repetición, conservación de cierre histórico sin completados y cancelación auditada de abiertos de rechazos globales antiguos. |
| Coherencia de esquema | Instalación limpia y migración coinciden en nombres, tipos, nulabilidad y defaults; **11 tablas, 96 campos**. Única nueva columna física: solicitudes.estado_general. No contadores persistidos ni ensayos ficticios. |
| Contratos/documentación | OpenAPI, diccionario README, AGENTS, Mermaid y SVG v7. Nuevos filtros assay_status/request_status, row_kind informativo y conteos documentados; parámetros antiguos conservados. |
| Chrome / Playwright | Respuestas HTTP **sintéticas**, sin datos reales: conteos en listado/ficha, ocho opciones iguales en ambas vistas, selección múltiple, recarga/regreso/URL y limpieza. Botones centrados en cuatro vistas a **1560 y 390 px**. Filas sin ensayos no seleccionables; rechazo sin doble estado. Sin errores de React. Capturas locales revisadas, incluido SVG. |
| Exclusiones | .gitignore y .funcignore conservan exclusiones de secretos, cachés, entornos, PDF y pruebas. El módulo services/statuses.py sí se incluye al publicar API. No fue necesario cambiar las exclusiones. |

La primera ejecución restringida encontró errores de permisos al iniciar esbuild y gestionar temporales pytest. Las comprobaciones finales se ejecutaron con autorización técnica y terminaron correctamente; no queda un bloqueo de validación local.

**Pendiente en Azure:** respaldar, aplicar solo 6→7 cuando la base esté en versión6, publicar API/client coordinadamente y repetir pruebas de aceptación con identidad Blob, proxy y PostgreSQL desplegados. El navegador sintético no sustituye una prueba integrada contra los servicios Azure ni se ha realizado un despliegue en esta entrega. La compilación no prueba esa infraestructura. Véase deployment.md.

## Historial de comprobaciones — esquema 6

Ejecutada el **2 de octubre de 2026**, con PostgreSQL y servidores locales aislados. Se conservaron `lab_lc_v3`, `lab_lc`, AppControlHH y la configuración privada original. No se publicaron cambios ni se modificaron recursos Azure.

## Resultados de esta actualización

| Comprobación | Resultado |
|---|---|
| Backend / pytest | **57 pruebas aprobadas**, con rollback por prueba sobre `lab_lc_v6_unit_test`. |
| Frontend / Vitest | **8 pruebas aprobadas**. |
| Chrome / Playwright | **8 recorridos aprobados**: cuatro nuevos v6 y cuatro de regresión v5, contra Functions 7072 y Vite 5174 aislados. |
| Ruff / ESLint | Sin errores. |
| Vite producción | Compilación correcta, **1833 módulos**; paquete dist generado. |
| SQL 05 | Cadena 3→4→5→6 en `lab_lc_v6_migration_test`. Conversión de aprobado=true/false a APPROVED/PENDING, sin modificar estados operativos, técnicos, fechas ni identidades. |
| Integridad de migración | Tipos, nulabilidad y defaults coinciden con instalación limpia. Once tablas, 95 campos. Repetir 5→6 se rechaza. Se conserva la prueba de rollback de cantidades históricas incompatibles con 3→4. |
| Contratos y documentación | README/diccionario, Mermaid, SVG y **30 rutas** OpenAPI actualizados a esquema6. Inventario de **92 reglas tipográficas** con variables, selectores y líneas. |
| Publicación | **27 archivos** del backend admitidos por .funcignore; sin settings privados, entornos, cachés ni pruebas. Fuentes, adaptador de proyectos y certificados públicos incluidos. Las exclusiones de VS Code del frontend conservan fuentes/proxy/lockfile y excluyen dependencias locales, pruebas y secretos. |
| Revisión visual | Capturas inspeccionadas de cabecera a 768 y 390 px, revisión individual y rechazo visible al cliente a 1440 px, más render del SVG. Sin truncamiento de nombre/empresa ni desbordamiento horizontal global en móvil. |

Cobertura funcional nueva: nombre y empresa de sesión/login; avisos repetidos reinician el plazo de 5s + 500ms; mensajes de celdas desaparecen y marcas inválidas permanecen. Fallo de consulta conserva su estado tras ocultar el aviso y ofrece reintento, sin rueda infinita. Flechas de sacos suman 1 y peso suma 0.1; escritura manual 0.025 se conserva y al incrementar resulta 0.125, sin stepMismatch.

Las cuatro listas limpian filtros, página y búsquedas de selectores manteniendo la sección. Solicitudes muestra creación en Lima. El filtro separado de definición ya no aparece; En revisión incluye solicitudes APPROVED con ensayos pendientes y Pendiente de ensayos incluye muestras sin ensayos de solicitudes abiertas. Selección múltiple, URL, solicitante/empresa y privacidad conservan los controles de regresión.

Revisión comprobada: decisiones distintas en una transacción, motivo obligatorio al rechazar, no seleccionados pendientes, aprobado continúa disponible y rechazado no admite operaciones. Motivo e historial públicos legibles para el autor, con actor/fecha; no se expone JSON de auditoría. Reenvío conserva ID, limpia la revisión actual y conserva el motivo anterior en historial. Todos rechazados lleva a OBSERVED; reenvío vuelve al estado de envío. Cierre con rechazo resuelto funciona si el trabajo aceptado está resuelto, no faltan ensayos por definir y hay informe.

Seguridad y concurrencia: revisión solo MANAGER, administrador sin ese rol denegado; reenvío solo CLIENT autor, cliente ajeno y técnico denegados. Identificadores externos, lotes incompatibles y duplicados se rechazan sin escritura parcial. Revisiones ya decididas no se modifican; versiones obsoletas generan conflicto. La suite conserva aislamiento de borradores/técnicos, sesiones, PDF y agregados superiores a cien solicitudes.

Bases ficticias de esta entrega: `lab_lc_v6_unit_test`, `lab_lc_v6_test`, `lab_lc_v6_migration_test`. Se pueden eliminar después de revisar; no son bases operativas. Capturas en `.local/review-v6/`, excluidas de publicación. No se cambiaron dependencias: las auditorías históricas más abajo no se presentan como consultas nuevas.

## Pendiente después de publicar

- En una base en versión5, aplicar **solo la nueva sección 5→6** del SQL05; confirmar versión6 y publicar api/client coordinadamente. No ejecutar 01 ni todo el SQL05 sobre esa base. No se requieren nuevas variables ni servicios Azure.
- Comprobar en Azure login/proxy, cookies, filtros, revisión mixta/reenvío y descargas privadas con cuentas autorizadas. No se han ejecutado comprobaciones sobre recursos desplegados.
- Los datos reales de nombres no se editaron. Si el nombre registrado contiene «cliente interno» o similar, el administrador debe editarlo para mostrar únicamente el nombre deseado.
- La impresión física y el zoom nativo 80% continúan con las limitaciones de la revisión histórica; esta actualización no modifica el diseño de etiquetas.

---

# Registro histórico · esquema 5

Ejecutada el **2 de octubre de 2026**, con PostgreSQL local, Azure Functions local y cuentas ficticias. Se conservaron `lab_lc_v3`, las configuraciones privadas originales y los datos de Azure. No se publicaron cambios.

## Resultados de esta actualización

| Comprobación | Resultado |
|---|---|
| Backend / pytest | **49 pruebas aprobadas** en `lab_lc_v5_unit_test`, con rollback por prueba. |
| Frontend / Vitest | **8 pruebas aprobadas**. |
| Chrome / Playwright | **4 recorridos aprobados** contra Functions 7072 y Vite 5174 aislados. |
| Ruff / ESLint | Sin errores. |
| Vite producción | Compilación correcta, 1829 módulos. |
| SQL 05 | Actualización aislada 3→4→5; aprobado se incorpora sin alterar estados, técnicos ni fechas existentes. |
| Integridad de migración | Columnas, tipos, nulabilidad y valores predeterminados coinciden con instalación limpia. Repetir la actualización es rechazado. Se conserva la prueba de rollback de cantidades históricas incompatibles con 3→4. |
| Documentación | Once tablas y **95 campos**; README, Mermaid, SVG y **28 rutas** OpenAPI regenerados desde el esquema instalado. Inventario CSS con **91 reglas de tamaño**, sus variables, selectores y líneas. |
| Interfaz | Inspección de tablas y filtros, formulario externo compacto, resultados vacíos, acciones al seleccionar, revisión de ensayos y logo/pie. Vistas 1440, 1024 y 768 px; vista cliente a 100 % y simulación CSS de escala 80 %. |
| Etiquetas | OT inferior izquierda con separador; ausencia de OT indicada con raya. Lotes de 1, 8 y 9, tamaño A4 y dos páginas para nueve etiquetas comprobados. PDF renderizado para inspección visual. |

Cobertura nueva: aprobación parcial con otra muestra sin ensayos; edición específica de selecciones no aprobadas; rechazo de eliminación de ensayos aprobados, operaciones sobre ensayos sin aprobar y versiones obsoletas; segunda aprobación que conserva el inicio del trabajo previo; cierre bloqueado por muestras pendientes. Se mantienen las comprobaciones de permisos, privacidad de borradores, aislamiento de técnicos y agregados sobre más de cien solicitudes.

Filtros verificados: opciones autorizadas por solicitante/empresa, búsqueda sin distinguir mayúsculas, selección con teclado, etiqueta conservada al recargar, estados múltiples y fechas inclusivas de Lima en servidor. Cliente externo sin filtro de proyecto; carga visible y vacío diferenciado. Coordenadas opcionales independientes, decimales válidos y límites de dígitos incorrectos cubiertos por pruebas.

Bases ficticias creadas: `lab_lc_v5_unit_test`, `lab_lc_v5_test` y `lab_lc_v5_migration_test`. Pueden eliminarse después de revisar los resultados; no son las bases operativas. Las capturas y PDF de comprobación están en `.local/review-v5/`, excluido de publicación. No se cambiaron dependencias ni la configuración de Azure; las auditorías históricas de dependencias que siguen abajo no se presentan como consultas nuevas.

## Pendiente después de publicar

- Aplicar **solo la nueva sección 4→5** de SQL 05 si la base ya está en versión 4; publicar API y frontend coordinadamente y comprobar la versión 5. No ejecutar el esquema de instalación sobre una base existente.
- Comprobar en Azure login/proxy, filtros, aprobación parcial, PDF privado y permisos con cuentas reales autorizadas. Las pruebas locales no validan recursos desplegados.
- Confirmar en una impresora física A4, escala 100 %, sin ajuste automático, las medidas de etiquetas. La revisión al 80 % usó escala CSS en Chrome; queda pendiente contrastarla con el zoom nativo del navegador del equipo de destino.

---

# Registro histórico · esquema 4

Ejecutada el **1 de octubre de 2026**, hora de Lima, con PostgreSQL local y datos ficticios. No se publicaron paquetes ni se modificaron recursos o datos en Azure. La base local existente lab_lc_v3 y su local.settings.json privado se conservaron.

## Resultados ejecutados

| Comprobación | Resultado |
|---|---|
| Backend / pytest | **36 pruebas aprobadas** en lab_lc_v4_unit_test; transacciones rollback. |
| Frontend / Vitest | **8 pruebas aprobadas**, incluidos pegado con calicata vacía, campos opcionales y payloads explícitos. |
| Chrome / Playwright | **7 recorridos aprobados**, contra API Functions real 7072 y Vite 5174 en entorno separado. |
| Ruff / ESLint | Sin errores ni advertencias de lint. |
| Vite producción | Build correcto; 1826 módulos, CSS y JS generados. |
| Servidor construido | Arranque en NODE_ENV=production, healthz, recarga de ruta SPA y cabeceras comprobados sin llamar Azure. |
| Publicación y limpieza | 26 archivos admitidos por el filtro .funcignore, incluido services/projects.py y certificados públicos; sin settings privados, entornos ni pruebas. Retiradas 26 carpetas de caché/copia temporal; fuentes, dependencias, dist y PDF reales conservados. |
| Esquema nuevo | SQL 01/02/03 sobre bases ficticias vacías; once tablas. |
| Migración SQL 05 | Versión 3→4; conservación de IDs, empresa y código antiguo; cantidades no convertidas; pesos nuevos NULL. |
| Fallo de migración | Sacos fraccionarios abortan; rollback deja versión3 sin columnas nuevas. Repetir 05 después de éxito es rechazado. |
| Coherencia | Columnas/tipos/nulabilidad/defaults de migración idénticos a instalación limpia; README con **94 campos**, Mermaid/SVG y **26 rutas** OpenAPI. |
| Catálogo AppControlHH | Consulta real de solo lectura en local: nueve proyectos; búsqueda por código sin distinguir mayúsculas y validación al crear en el recorrido. Búsqueda por nombre y fallo de origen cubiertos en backend. |
| PDF / visual | Acta con sacos y peso recibidos separados, etiqueta y diagrama renderizados e inspeccionados. Dimensiones/paginación 1/8/9 etiquetas e IDs autorizados cubiertos por backend. |
| Dependencias Python | pip-audit de versiones fijadas: sin vulnerabilidades conocidas en esta consulta. |
| Dependencias Node | npm audit: **dos paquetes con avisos**; uno en desarrollo y uno en producción, descritos abajo. |

Bases creadas solo para esta entrega: lab_lc_v4_test (recorridos), lab_lc_v4_unit_test (unitarias) y lab_lc_v4_migration_test (actualización aislada). Se pueden eliminar posteriormente sin afectar lab_lc_v3 ni AppControlHH. AppControlHH solo se leyó; no se añadieron proyectos ni permisos en esa base.

## Cobertura

- Cuentas manuales, edición de nombre/correo/teléfono/empresa/roles/activo, contraseña y revocación; último administrador protegido; empresa interna única y editable.
- Solicitudes propias del cliente, borradores privados y dos técnicos compartiendo solicitud: muestras/ensayos, recepción, documentos, actas, etiquetas, historial y métricas según asignación.
- Solicitud interna con **33 muestras**, envío sin ensayos y coordenadas vacías. Recepción parcial insuficiente con sacos/peso; OT manual antes de recepción completa; agregar ensayos conserva IDs, cantidad declarada y peso recibido. Aprobación y asignación posteriores, PDF inmediatamente disponible.
- Solicitud externa sin selector; código EXTERNO impuesto en servidor. Códigos forjados, muestras de otra solicitud, transiciones inválidas y conflicto de versión rechazados.
- OT bloquea asignar/iniciar/retomar nuevos; material no conforme bloquea ejecución. Observar/completar trabajos históricos ya iniciados no requiere inventar una OT. Lotes incompatibles revierten de forma atómica.
- Dashboard y filtro NOT_RECEIVED concuerdan sobre recepciones pendientes, incluidos envíos WAITING_ASSAYS; agregado sobre más de cien solicitudes y límites del técnico.
- Navegación directa, recarga y regreso con filtros; contraste del inicio cliente; tabla horizontal, paneles derechos, paginadores y vista de tablet. Datos de PDF renderizados legibles; no se probó una impresora física.
- manage.py migrate acepta esquema4 sin reinstalar ni cambiar solicitudes existentes. scripts/verify_migration.py permite repetir la comprobación SQL únicamente sobre una base ficticia vacía prevista, nunca elimina datos existentes.

Las primeras ejecuciones necesitaron permisos ampliados del entorno para temporales/procesos auxiliares. Hubo ajustes a las esperas y selectores de pruebas E2E durante el desarrollo; el resultado final es siete aprobadas. Poppler avisó de su fuente Symbol de sustitución; acta y etiqueta se renderizaron y sus textos se inspeccionaron correctamente. No hay un bloqueo actual de aprobación pendiente.

## Avisos de dependencias, sin cambios de versión

- **brace-expansion 1.1.18**, transitiva de ESLint/minimatch: aviso de severidad alta en herramientas de desarrollo.
- **ip-address 10.7.0**, transitiva de express-rate-limit 8.7.0: aviso moderado presente también con `npm audit --omit=dev`.

No se aplicó actualización automática ni se cambió el servidor proxy/dependencias de producción, conforme al alcance solicitado. Estos avisos siguen pendientes de una actualización separada y validada; la auditoría no equivale a certificar seguridad ni demuestra que la aplicación sea explotable. La entrega no afirma cero vulnerabilidades Node. Reconsultar audit antes de publicar, pues los avisos cambian.

## Pendiente en los recursos reales

Aplicar SQL05 con respaldo/mantenimiento en lab_lc y lab_lc_v3, configurar PROJECTS_DATABASE_URL privado y permisos SELECT reales, marcar empresa interna y desplegar ambos paquetes. Comprobar allí TLS/CA, conectividad a AppControlHH, login/cookies/CSRF, carga y descarga Blob con identidad administrada, red privada cuando corresponda y restauración coordinada PostgreSQL/PDF. Las pruebas locales no verifican esos recursos Azure.

## Reproducción

Pruebas unitarias: preparar una base ficticia vacía con 01/02/03, configurar TEST_DATABASE_URL privado (nombre permitido: lab_lc_v4_unit_test) y ejecutar pytest desde api. No utilizar lab_lc ni lab_lc_v3. Frontend: npm run lint, npm test, npm run build. E2E: LAB_E2E_URL y contraseñas ficticias en LAB_E2E_PASSWORD / LAB_E2E_CLIENT_PASSWORD / LAB_E2E_TECH_PASSWORD; npm run test:e2e desde client, con catálogo origen accesible.

Para SQL05: crear lab_lc_v4_migration_test vacía, configurar TEST_MIGRATION_DATABASE_URL y ejecutar python scripts/verify_migration.py desde la raíz. El comprobador deja los registros ficticios verificados y rehúsa una base ya usada; preparar otra instalación vacía bajo ese nombre para repetir. No hay contraseñas universales en SQL ni en pruebas.
