-- LIMPIEZA OPERATIVA DEL ESQUEMA 16. DESTRUCTIVA E IRREVERSIBLE SIN RESPALDO.
-- No es una migración: no cambia la versión del esquema ni forma parte de la secuencia 01–14.
-- Conserva: catalogo_ensayos completo, migraciones_esquema, la fila de reglas_cotizacion
--           (IGV, vigencia, prefijo, etc.) y únicamente el usuario admin@example.com con su contraseña.
-- Elimina: solicitudes, muestras, ensayos, informes (metadatos), fotos (metadatos), cotizaciones y
--          revisiones, actividad completa (incluida la administrativa), borradores eliminados,
--          sesiones, límites de intentos, últimas conexiones, el resto de usuarios y todas las empresas.
-- Reinicia: la numeración de solicitudes (la próxima será SOL-<año>-00000001) y el último correlativo de
--           cotizaciones a 0 (la próxima será <prefijo>001).
--
-- Antes de ejecutar:
--  1. Respaldar la base (pg_dump o copia de seguridad del servidor flexible).
--  2. Detener la Function App (incluye el temporizador cleanup_draft_photos) para que nadie escriba.
--  3. Ejecutar como PROPIETARIO del esquema (lab_runtime no puede deshabilitar triggers), con psql:
--       psql "<cadena del propietario>" -v ON_ERROR_STOP=1 -f sql/limpieza_datos_operativos.sql
--     Ante cualquier error la transacción se revierte completa y los triggers siguen activos.
--  4. Opcional: exportar antes las claves de archivos que se van a borrar en Blob:
--       SELECT clave_archivo FROM informes UNION ALL SELECT clave_archivo FROM fotos
--       UNION ALL SELECT clave_archivo FROM revisiones_cotizacion
--       UNION ALL SELECT clave_archivo FROM cadenas_custodia
--       UNION ALL SELECT clave_evidencia FROM decisiones_cotizacion WHERE clave_evidencia IS NOT NULL;
-- Después: vaciar el contenedor de la aplicación en Azure Blob (ver docs/deployment.md,
-- «Limpieza operativa de datos») y volver a iniciar la Function App.
BEGIN;
LOCK TABLE migraciones_esquema, empresas, usuarios, solicitudes, muestras, ensayos_muestra, informes,
 actividad, sesiones, limites_intentos, reglas_cotizacion, cotizaciones, revisiones_cotizacion, fotos,
 conexiones_usuarios, borradores_eliminados, cadenas_custodia, decisiones_cotizacion, numeracion_solicitudes IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 16 THEN
  RAISE EXCEPTION 'La limpieza requiere esquema 16';
 END IF;
 IF (SELECT count(*) FROM usuarios WHERE lower(correo)='admin@example.com') <> 1 THEN
  RAISE EXCEPTION 'No existe exactamente un usuario admin@example.com; no se borra nada';
 END IF;
 IF NOT (SELECT 'ADMIN'=ANY(roles) AND activo FROM usuarios WHERE lower(correo)='admin@example.com') THEN
  RAISE EXCEPTION 'admin@example.com debe estar activo y tener el rol ADMIN';
 END IF;
END $$;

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
DELETE FROM actividad;
DELETE FROM solicitudes;
DELETE FROM borradores_eliminados;
DELETE FROM sesiones;
DELETE FROM limites_intentos;
DELETE FROM conexiones_usuarios;

UPDATE reglas_cotizacion SET actualizado_por=NULL, ultimo_correlativo=0;
UPDATE usuarios SET empresa_id=NULL WHERE lower(correo)='admin@example.com';
DELETE FROM usuarios WHERE lower(correo)<>'admin@example.com';
DELETE FROM empresas;

ALTER TABLE actividad ENABLE TRIGGER actividad_inmutable;
ALTER TABLE informes ENABLE TRIGGER informes_inmutables;
ALTER TABLE revisiones_cotizacion ENABLE TRIGGER revisiones_cotizacion_protegidas;
ALTER TABLE decisiones_cotizacion ENABLE TRIGGER decisiones_cotizacion_inmutables;
ALTER TABLE solicitudes ENABLE TRIGGER solicitudes_solo_eliminar_borradores;

DELETE FROM numeracion_solicitudes;
ALTER TABLE actividad ALTER COLUMN id RESTART WITH 1;

DO $$
BEGIN
 IF (SELECT count(*) FROM usuarios) <> 1 OR (SELECT count(*) FROM empresas) <> 0
    OR (SELECT count(*) FROM solicitudes) <> 0 OR (SELECT count(*) FROM actividad) <> 0
    OR (SELECT count(*) FROM cotizaciones) <> 0 OR (SELECT count(*) FROM reglas_cotizacion) <> 1
    OR (SELECT max(version) FROM migraciones_esquema) <> 16 THEN
  RAISE EXCEPTION 'Comprobación final fallida; se revierte la limpieza';
 END IF;
 IF (SELECT count(*) FROM pg_trigger WHERE tgenabled='D' AND tgname IN
     ('actividad_inmutable','informes_inmutables','revisiones_cotizacion_protegidas',
      'decisiones_cotizacion_inmutables','solicitudes_solo_eliminar_borradores')) <> 0 THEN
  RAISE EXCEPTION 'Algún trigger de protección quedó deshabilitado; se revierte la limpieza';
 END IF;
END $$;

SELECT (SELECT count(*) FROM catalogo_ensayos) catalogo_ensayos,
       (SELECT count(*) FROM usuarios) usuarios,
       (SELECT count(*) FROM empresas) empresas,
       (SELECT ultimo_correlativo FROM reglas_cotizacion) ultimo_correlativo,
       (SELECT max(version) FROM migraciones_esquema) version_esquema;
COMMIT;
