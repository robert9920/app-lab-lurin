-- Esquema 14. Edición de la última revisión de una cotización con reemplazo de su PDF.
-- Actualización 13→14 sin pérdida de datos. Ejecutar como propietario del esquema, con respaldo previo:
--   psql "<cadena del propietario>" -v ON_ERROR_STOP=1 -f sql/12_edicion_cotizaciones.sql
BEGIN;
LOCK TABLE migraciones_esquema IN EXCLUSIVE MODE;
LOCK TABLE revisiones_cotizacion IN ACCESS EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 13 THEN
  RAISE EXCEPTION 'Se requiere esquema 13';
 END IF;
END $$;

-- Las revisiones no se eliminan. Solo la última de cada cotización admite cambios, y únicamente en su
-- contenido (datos, PDF e idempotencia); número, autor de la emisión y fecha de creación se conservan.
CREATE FUNCTION revision_cotizacion_protegida() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP = 'DELETE' THEN
  RAISE EXCEPTION 'El historial es inmutable';
 END IF;
 IF (NEW.id, NEW.cotizacion_id, NEW.revision, NEW.emitido_por, NEW.creado_en)
    IS DISTINCT FROM (OLD.id, OLD.cotizacion_id, OLD.revision, OLD.emitido_por, OLD.creado_en) THEN
  RAISE EXCEPTION 'Solo se puede reemplazar el contenido de la revisión' USING ERRCODE = '23514';
 END IF;
 IF EXISTS (SELECT 1 FROM revisiones_cotizacion
            WHERE cotizacion_id = OLD.cotizacion_id AND revision > OLD.revision) THEN
  RAISE EXCEPTION 'Solo se puede editar la última revisión' USING ERRCODE = '23514';
 END IF;
 RETURN NEW;
END $$;
DROP TRIGGER revisiones_cotizacion_inmutables ON revisiones_cotizacion;
CREATE TRIGGER revisiones_cotizacion_protegidas BEFORE UPDATE OR DELETE ON revisiones_cotizacion
 FOR EACH ROW EXECUTE FUNCTION revision_cotizacion_protegida();

DO $$
BEGIN
 IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lab_runtime') THEN
  GRANT UPDATE (datos, clave_idempotencia, huella_peticion, clave_archivo, sha256, tamano_bytes)
   ON revisiones_cotizacion TO lab_runtime;
 END IF;
END $$;
INSERT INTO migraciones_esquema(version) VALUES (14);
COMMIT;
