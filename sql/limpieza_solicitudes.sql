-- LIMPIEZA DE SOLICITUDES Y COTIZACIONES DEL ESQUEMA 16. DESTRUCTIVA E IRREVERSIBLE SIN RESPALDO.
-- No es una migración: no cambia la versión del esquema ni forma parte de la secuencia 01–14.
-- Conserva: empresas, usuarios (contraseñas, roles y empresa), sesiones, límites de intentos,
--           últimas conexiones, catalogo_ensayos, la configuración de reglas_cotizacion (IGV, vigencia,
--           prefijo, etc.) y la actividad administrativa (sin solicitud).
-- Elimina: todas las solicitudes (también borradores) con sus muestras, ensayos, informes (metadatos),
--          fotos (metadatos), historial y comentarios; todas las cotizaciones (directas y generadas
--          desde una solicitud) con sus revisiones; y el registro de borradores eliminados.
-- Reinicia: la numeración de solicitudes (la próxima será SOL-<año>-00000001) y el último correlativo de
--           cotizaciones a 0 (la próxima será <prefijo>001).
--
-- Antes de ejecutar:
--  1. Respaldar la base (pg_dump o copia de seguridad del servidor flexible).
--  2. Detener la Function App (incluye el temporizador cleanup_draft_photos) para que nadie escriba.
--  3. Ejecutar como PROPIETARIO del esquema (lab_runtime no puede deshabilitar triggers), con psql:
--       psql "<cadena del propietario>" -v ON_ERROR_STOP=1 -f sql/limpieza_solicitudes.sql
--     Ante cualquier error la transacción se revierte completa y los triggers siguen activos.
-- Después: vaciar el contenedor de la aplicación en Azure Blob (ver docs/deployment.md,
-- «Limpieza de solicitudes y cotizaciones») y volver a iniciar la Function App.
BEGIN;
LOCK TABLE migraciones_esquema, empresas, usuarios, catalogo_ensayos, reglas_cotizacion, solicitudes, muestras,
 ensayos_muestra, informes, actividad, cotizaciones, revisiones_cotizacion, fotos,
 borradores_eliminados, cadenas_custodia, decisiones_cotizacion, numeracion_solicitudes IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 16 THEN
  RAISE EXCEPTION 'La limpieza requiere esquema 16';
 END IF;
END $$;

CREATE TEMP TABLE conservados ON COMMIT DROP AS
SELECT (SELECT count(*) FROM empresas) empresas,
       (SELECT count(*) FROM usuarios) usuarios,
       (SELECT count(*) FROM catalogo_ensayos) catalogo,
       (SELECT count(*) FROM actividad WHERE solicitud_id IS NULL) actividad_administrativa;

ALTER TABLE actividad DISABLE TRIGGER actividad_inmutable;
ALTER TABLE informes DISABLE TRIGGER informes_inmutables;
ALTER TABLE revisiones_cotizacion DISABLE TRIGGER revisiones_cotizacion_protegidas;
ALTER TABLE decisiones_cotizacion DISABLE TRIGGER decisiones_cotizacion_inmutables;
ALTER TABLE solicitudes DISABLE TRIGGER solicitudes_solo_eliminar_borradores;

DELETE FROM decisiones_cotizacion;
DELETE FROM ensayos_muestra;
DELETE FROM revisiones_cotizacion;
DELETE FROM cotizaciones;
DELETE FROM informes;
DELETE FROM fotos;
DELETE FROM cadenas_custodia;
DELETE FROM muestras;
DELETE FROM actividad WHERE solicitud_id IS NOT NULL;
DELETE FROM solicitudes;
DELETE FROM borradores_eliminados;

ALTER TABLE actividad ENABLE TRIGGER actividad_inmutable;
ALTER TABLE informes ENABLE TRIGGER informes_inmutables;
ALTER TABLE revisiones_cotizacion ENABLE TRIGGER revisiones_cotizacion_protegidas;
ALTER TABLE decisiones_cotizacion ENABLE TRIGGER decisiones_cotizacion_inmutables;
ALTER TABLE solicitudes ENABLE TRIGGER solicitudes_solo_eliminar_borradores;

UPDATE reglas_cotizacion SET ultimo_correlativo=0;
DELETE FROM numeracion_solicitudes;

DO $$
BEGIN
 IF (SELECT count(*) FROM solicitudes) <> 0 OR (SELECT count(*) FROM muestras) <> 0
    OR (SELECT count(*) FROM ensayos_muestra) <> 0 OR (SELECT count(*) FROM informes) <> 0
    OR (SELECT count(*) FROM fotos) <> 0 OR (SELECT count(*) FROM borradores_eliminados) <> 0
    OR (SELECT count(*) FROM actividad WHERE solicitud_id IS NOT NULL) <> 0
    OR (SELECT count(*) FROM cotizaciones) <> 0 OR (SELECT count(*) FROM revisiones_cotizacion) <> 0
    OR (SELECT count(*) FROM reglas_cotizacion) <> 1
    OR (SELECT max(version) FROM migraciones_esquema) <> 16 THEN
  RAISE EXCEPTION 'Quedaron datos de solicitudes o cotizaciones; se revierte la limpieza';
 END IF;
 IF (SELECT (empresas, usuarios, catalogo, actividad_administrativa) FROM conservados)
    IS DISTINCT FROM ((SELECT count(*) FROM empresas), (SELECT count(*) FROM usuarios),
                      (SELECT count(*) FROM catalogo_ensayos),
                      (SELECT count(*) FROM actividad WHERE solicitud_id IS NULL)) THEN
  RAISE EXCEPTION 'Cambió un dato que debía conservarse; se revierte la limpieza';
 END IF;
 IF (SELECT count(*) FROM pg_trigger WHERE tgenabled='D' AND tgname IN
     ('actividad_inmutable','informes_inmutables','revisiones_cotizacion_protegidas',
      'decisiones_cotizacion_inmutables','solicitudes_solo_eliminar_borradores')) <> 0 THEN
  RAISE EXCEPTION 'Algún trigger de protección quedó deshabilitado; se revierte la limpieza';
 END IF;
END $$;

SELECT empresas, usuarios, catalogo catalogo_ensayos, actividad_administrativa,
       (SELECT count(*) FROM solicitudes) solicitudes, (SELECT count(*) FROM cotizaciones) cotizaciones,
       (SELECT ultimo_correlativo FROM reglas_cotizacion) ultimo_correlativo,
       (SELECT max(version) FROM migraciones_esquema) version_esquema
  FROM conservados;
COMMIT;
