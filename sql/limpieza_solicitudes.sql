-- LIMPIEZA DE DATOS DEL ESQUEMA 16 QUE CONSERVA LAS COTIZACIONES DIRECTAS. DESTRUCTIVA E IRREVERSIBLE SIN RESPALDO.
-- No es una migración: no cambia la versión del esquema ni forma parte de la secuencia 01–14.
-- Conserva: empresas, usuarios (contraseña, roles, empresa y última conexión), catalogo_ensayos, las
--           cotizaciones directas (sin solicitud) con todas sus revisiones y, porque la aplicación las
--           necesita, migraciones_esquema y las reglas_cotizacion (IGV, vigencia, prefijo, etc.).
-- Elimina: todo lo demás. Solicitudes y borradores con sus muestras, ensayos, informes, fotos y cadenas
--          (metadatos); cotizaciones de solicitudes con sus revisiones y decisiones; historial completo,
--          incluido el administrativo; sesiones (cada usuario vuelve a ingresar con su misma contraseña);
--          límites de intentos y registro de borradores eliminados.
-- Reinicia: la numeración de solicitudes (la próxima será SOL-<año>-00000001). El último correlativo de
--           cotizaciones queda en el mayor número directo conservado con el prefijo actual, o en 0. Los
--           números posteriores de las cotizaciones eliminadas se vuelven a usar.
--
-- Antes de ejecutar:
--  1. Respaldar la base (pg_dump o copia de seguridad del servidor flexible).
--  2. Detener la Function App (incluye el temporizador cleanup_draft_photos) para que nadie escriba.
--  3. Ejecutar como PROPIETARIO del esquema (lab_runtime no puede deshabilitar triggers), con psql:
--       psql "<cadena del propietario>" -v ON_ERROR_STOP=1 -f sql/limpieza_solicitudes.sql
--     Ante cualquier error la transacción se revierte completa y los triggers siguen activos.
-- Después: borrar los archivos en Azure Blob EXCEPTO las carpetas que devuelve la última consulta en
-- carpetas_a_conservar (PDF de las cotizaciones directas), y volver a iniciar la Function App. Ver
-- docs/deployment.md, «Limpieza que conserva las cotizaciones directas».
BEGIN;
LOCK TABLE migraciones_esquema, empresas, usuarios, catalogo_ensayos, reglas_cotizacion, solicitudes, muestras,
 ensayos_muestra, informes, actividad, cotizaciones, revisiones_cotizacion, fotos,
 sesiones, limites_intentos, conexiones_usuarios, borradores_eliminados, cadenas_custodia,
 decisiones_cotizacion, numeracion_solicitudes IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 16 THEN
  RAISE EXCEPTION 'La limpieza requiere esquema 16';
 END IF;
END $$;

-- Cantidad y huella del contenido de lo que se conserva, para compararlas antes de confirmar.
CREATE TEMP VIEW datos_conservados AS
SELECT 'empresas' dato, count(*) cantidad, md5(string_agg(md5(t::text), '' ORDER BY id)) huella FROM empresas t
UNION ALL SELECT 'usuarios', count(*), md5(string_agg(md5(t::text), '' ORDER BY id)) FROM usuarios t
UNION ALL SELECT 'conexiones', count(*), md5(string_agg(md5(t::text), '' ORDER BY usuario_id)) FROM conexiones_usuarios t
UNION ALL SELECT 'catalogo', count(*), md5(string_agg(md5(t::text), '' ORDER BY id)) FROM catalogo_ensayos t
UNION ALL SELECT 'cotizaciones', count(*), md5(string_agg(md5(t::text), '' ORDER BY id)) FROM cotizaciones t
 WHERE solicitud_id IS NULL
UNION ALL SELECT 'revisiones', count(*), md5(string_agg(md5(t::text), '' ORDER BY id)) FROM revisiones_cotizacion t
 WHERE cotizacion_id IN (SELECT id FROM cotizaciones WHERE solicitud_id IS NULL)
UNION ALL SELECT 'reglas', count(*), md5(string_agg(md5((to_jsonb(t)-'ultimo_correlativo')::text), '')) FROM reglas_cotizacion t;
CREATE TEMP TABLE antes ON COMMIT DROP AS SELECT * FROM datos_conservados;

ALTER TABLE actividad DISABLE TRIGGER actividad_inmutable;
ALTER TABLE informes DISABLE TRIGGER informes_inmutables;
ALTER TABLE revisiones_cotizacion DISABLE TRIGGER revisiones_cotizacion_protegidas;
ALTER TABLE decisiones_cotizacion DISABLE TRIGGER decisiones_cotizacion_inmutables;
ALTER TABLE solicitudes DISABLE TRIGGER solicitudes_solo_eliminar_borradores;

DELETE FROM decisiones_cotizacion;
DELETE FROM ensayos_muestra;
DELETE FROM revisiones_cotizacion WHERE cotizacion_id IN (SELECT id FROM cotizaciones WHERE solicitud_id IS NOT NULL);
DELETE FROM cotizaciones WHERE solicitud_id IS NOT NULL;
DELETE FROM informes;
DELETE FROM fotos;
DELETE FROM cadenas_custodia;
DELETE FROM muestras;
DELETE FROM actividad;
DELETE FROM solicitudes;
DELETE FROM borradores_eliminados;
DELETE FROM sesiones;
DELETE FROM limites_intentos;

ALTER TABLE actividad ENABLE TRIGGER actividad_inmutable;
ALTER TABLE informes ENABLE TRIGGER informes_inmutables;
ALTER TABLE revisiones_cotizacion ENABLE TRIGGER revisiones_cotizacion_protegidas;
ALTER TABLE decisiones_cotizacion ENABLE TRIGGER decisiones_cotizacion_inmutables;
ALTER TABLE solicitudes ENABLE TRIGGER solicitudes_solo_eliminar_borradores;

UPDATE reglas_cotizacion r SET ultimo_correlativo=
 coalesce((SELECT max(correlativo) FROM cotizaciones WHERE prefijo=r.prefijo), 0);
DELETE FROM numeracion_solicitudes;
ALTER TABLE actividad ALTER COLUMN id RESTART WITH 1;

DO $$
BEGIN
 IF (SELECT count(*) FROM solicitudes) <> 0 OR (SELECT count(*) FROM muestras) <> 0
    OR (SELECT count(*) FROM ensayos_muestra) <> 0 OR (SELECT count(*) FROM informes) <> 0
    OR (SELECT count(*) FROM fotos) <> 0 OR (SELECT count(*) FROM borradores_eliminados) <> 0
    OR (SELECT count(*) FROM cadenas_custodia) <> 0 OR (SELECT count(*) FROM decisiones_cotizacion) <> 0
    OR (SELECT count(*) FROM actividad) <> 0 OR (SELECT count(*) FROM sesiones) <> 0
    OR (SELECT count(*) FROM limites_intentos) <> 0 OR (SELECT count(*) FROM numeracion_solicitudes) <> 0
    OR EXISTS (SELECT 1 FROM cotizaciones WHERE solicitud_id IS NOT NULL)
    OR (SELECT count(*) FROM reglas_cotizacion) <> 1
    OR (SELECT max(version) FROM migraciones_esquema) <> 16 THEN
  RAISE EXCEPTION 'Quedaron datos que debían eliminarse; se revierte la limpieza';
 END IF;
 IF EXISTS (SELECT 1 FROM antes a FULL JOIN datos_conservados d USING (dato)
            WHERE (a.cantidad, a.huella) IS DISTINCT FROM (d.cantidad, d.huella)) THEN
  RAISE EXCEPTION 'Cambió un dato que debía conservarse; se revierte la limpieza';
 END IF;
 IF (SELECT count(*) FROM pg_trigger WHERE tgenabled='D' AND tgname IN
     ('actividad_inmutable','informes_inmutables','revisiones_cotizacion_protegidas',
      'decisiones_cotizacion_inmutables','solicitudes_solo_eliminar_borradores')) <> 0 THEN
  RAISE EXCEPTION 'Algún trigger de protección quedó deshabilitado; se revierte la limpieza';
 END IF;
END $$;

DROP VIEW datos_conservados;

SELECT (SELECT count(*) FROM empresas) empresas,
       (SELECT count(*) FROM usuarios) usuarios,
       (SELECT count(*) FROM catalogo_ensayos) catalogo_ensayos,
       (SELECT count(*) FROM cotizaciones) cotizaciones_directas,
       (SELECT count(*) FROM solicitudes) solicitudes,
       (SELECT ultimo_correlativo FROM reglas_cotizacion) ultimo_correlativo,
       (SELECT max(version) FROM migraciones_esquema) version_esquema,
       (SELECT string_agg(DISTINCT regexp_replace(clave_archivo, '[^/]+$', ''), E'\n')
          FROM revisiones_cotizacion) carpetas_a_conservar;
COMMIT;
