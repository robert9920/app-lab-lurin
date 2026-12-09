-- Esquema 13. Eliminación de borradores y última conexión por usuario.
BEGIN;
LOCK TABLE migraciones_esquema IN EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 12 THEN
  RAISE EXCEPTION 'Se requiere esquema 12';
 END IF;
END $$;

CREATE TABLE conexiones_usuarios (
 usuario_id uuid PRIMARY KEY REFERENCES usuarios ON DELETE CASCADE,
 ultima_conexion_en timestamptz NOT NULL
);

CREATE TABLE borradores_eliminados (
 id uuid PRIMARY KEY,
 autor_id uuid NOT NULL REFERENCES usuarios,
 eliminado_en timestamptz NOT NULL DEFAULT clock_timestamp(),
 fotos_pendientes boolean NOT NULL DEFAULT true,
 ultimo_intento_en timestamptz
);
CREATE INDEX borradores_limpieza_pendiente
 ON borradores_eliminados (ultimo_intento_en NULLS FIRST, eliminado_en, id)
 WHERE fotos_pendientes;

ALTER TABLE muestras
 DROP CONSTRAINT muestras_solicitud_id_fkey,
 ADD CONSTRAINT muestras_solicitud_id_fkey FOREIGN KEY(solicitud_id) REFERENCES solicitudes ON DELETE CASCADE;
ALTER TABLE fotos
 DROP CONSTRAINT fotos_solicitud_id_fkey,
 ADD CONSTRAINT fotos_solicitud_id_fkey FOREIGN KEY(solicitud_id) REFERENCES solicitudes ON DELETE CASCADE;
ALTER TABLE actividad
 DROP CONSTRAINT actividad_solicitud_id_fkey,
 ADD CONSTRAINT actividad_solicitud_id_fkey FOREIGN KEY(solicitud_id) REFERENCES solicitudes ON DELETE CASCADE;

CREATE FUNCTION registrar_borrador_eliminado() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF OLD.estado_solicitud <> 'DRAFT' OR OLD.estado_general <> 'CREATED' THEN
  RAISE EXCEPTION 'Solo se pueden eliminar solicitudes en borrador' USING ERRCODE = '23514';
 END IF;
 INSERT INTO borradores_eliminados (id, autor_id) VALUES (OLD.id, OLD.creado_por);
 RETURN OLD;
END $$;

CREATE TRIGGER solicitudes_solo_eliminar_borradores
 BEFORE DELETE ON solicitudes FOR EACH ROW EXECUTE FUNCTION registrar_borrador_eliminado();

CREATE OR REPLACE FUNCTION historial_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 -- El padre ya no existe durante el borrado de actividad por la FK en cascada.
 IF TG_OP = 'DELETE' AND TG_TABLE_NAME = 'actividad' THEN
  IF OLD.solicitud_id IS NOT NULL
    AND EXISTS (SELECT 1 FROM borradores_eliminados WHERE id = OLD.solicitud_id)
    AND NOT EXISTS (SELECT 1 FROM solicitudes WHERE id = OLD.solicitud_id) THEN
   RETURN OLD;
  END IF;
 END IF;
 RAISE EXCEPTION 'El historial es inmutable';
END $$;

INSERT INTO conexiones_usuarios (usuario_id, ultima_conexion_en)
 SELECT usuario_id, max(fecha)
 FROM (
  SELECT usuario_id, ultimo_acceso AS fecha FROM sesiones
  UNION ALL
  SELECT autor_id, creado_en FROM actividad
   WHERE tipo = 'EVENT' AND solicitud_id IS NULL AND mensaje = 'Inicio de sesión' AND autor_id IS NOT NULL
 ) conexiones
 GROUP BY usuario_id;

DO $$
BEGIN
 IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lab_runtime') THEN
  GRANT SELECT, INSERT ON conexiones_usuarios, borradores_eliminados TO lab_runtime;
  GRANT UPDATE (ultima_conexion_en) ON conexiones_usuarios TO lab_runtime;
  GRANT UPDATE (fotos_pendientes, ultimo_intento_en) ON borradores_eliminados TO lab_runtime;
 END IF;
END $$;
INSERT INTO migraciones_esquema(version) VALUES (13);
COMMIT;
