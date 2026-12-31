-- Esquema 16. Rol Comercial, aprobación de cotizaciones por el cliente, numeración anual y contraseña temporal.
-- Actualización 15→16 sin pérdida de datos. Ejecutar como propietario del esquema, con respaldo previo y la aplicación detenida:
--   psql "<cadena del propietario>" -v ON_ERROR_STOP=1 -f sql/14_comercial_aprobacion_cotizaciones.sql
BEGIN;
LOCK TABLE migraciones_esquema IN EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 15 THEN
  RAISE EXCEPTION 'Se requiere esquema 15';
 END IF;
END $$;
LOCK TABLE usuarios, solicitudes, ensayos_muestra, revisiones_cotizacion IN ACCESS EXCLUSIVE MODE;

-- Una contraseña definida por administración es temporal: la cuenta debe elegir otra al ingresar.
ALTER TABLE usuarios ADD COLUMN cambiar_contrasena boolean NOT NULL DEFAULT false;

-- SOL-AA-00000001: correlativo por año de Lima, sin saltos por transacciones revertidas.
-- Los códigos existentes no cambian.
CREATE TABLE numeracion_solicitudes (
 anio integer PRIMARY KEY CHECK (anio BETWEEN 2000 AND 9999),
 ultimo bigint NOT NULL CHECK (ultimo BETWEEN 1 AND 99999999)
);
CREATE FUNCTION siguiente_codigo_solicitud(momento timestamptz DEFAULT now()) RETURNS text LANGUAGE plpgsql AS $$
DECLARE
 actual integer := extract(year FROM momento AT TIME ZONE 'America/Lima');
 numero bigint;
BEGIN
 INSERT INTO numeracion_solicitudes AS n (anio, ultimo) VALUES (actual, 1)
 ON CONFLICT (anio) DO UPDATE SET ultimo = n.ultimo + 1 RETURNING ultimo INTO numero;
 RETURN 'SOL-' || lpad((actual % 100)::text, 2, '0') || '-' || lpad(numero::text, 8, '0');
END $$;
ALTER TABLE solicitudes ALTER COLUMN codigo SET DEFAULT siguiente_codigo_solicitud();
DROP SEQUENCE numero_solicitud;

-- Una decisión por revisión. La evidencia es obligatoria cuando Comercial registra la aprobación del cliente.
CREATE TABLE decisiones_cotizacion (
 revision_id uuid PRIMARY KEY REFERENCES revisiones_cotizacion,
 decision text NOT NULL CHECK (decision IN ('APPROVED','REJECTED')),
 origen text NOT NULL CHECK (origen IN ('CLIENT','COMMERCIAL')),
 motivo text NOT NULL DEFAULT '' CHECK (char_length(motivo) <= 3000),
 autor_id uuid NOT NULL REFERENCES usuarios,
 clave_evidencia text UNIQUE,
 formato_evidencia text CHECK (formato_evidencia IN ('application/pdf','image/jpeg','image/png','image/webp')),
 sha256_evidencia text CHECK (sha256_evidencia ~ '^[a-f0-9]{64}$'),
 creado_en timestamptz NOT NULL DEFAULT now(),
 CONSTRAINT rechazo_con_motivo CHECK (decision <> 'REJECTED' OR length(btrim(motivo)) > 0),
 CONSTRAINT evidencia_comercial CHECK (
  (origen = 'CLIENT' AND num_nonnulls(clave_evidencia, formato_evidencia, sha256_evidencia) = 0)
  OR (origen = 'COMMERCIAL' AND decision = 'APPROVED'
      AND num_nonnulls(clave_evidencia, formato_evidencia, sha256_evidencia) = 3))
);
CREATE TRIGGER decisiones_cotizacion_inmutables BEFORE UPDATE OR DELETE ON decisiones_cotizacion
 FOR EACH ROW EXECUTE FUNCTION historial_inmutable();

-- Un ensayo aprobado se inicia con una cotización aprobada por el cliente. Los aprobados antes de esta
-- versión quedan exentos y conservan su operación.
ALTER TABLE ensayos_muestra
 ADD COLUMN revision_aprobada_id uuid REFERENCES revisiones_cotizacion,
 ADD COLUMN cotizacion_exenta boolean NOT NULL DEFAULT false;
UPDATE ensayos_muestra SET cotizacion_exenta = true WHERE estado_revision = 'APPROVED';
CREATE INDEX ensayos_revision_aprobada ON ensayos_muestra (revision_aprobada_id) WHERE revision_aprobada_id IS NOT NULL;

CREATE OR REPLACE FUNCTION revision_cotizacion_protegida() RETURNS trigger LANGUAGE plpgsql AS $$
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
 IF EXISTS (SELECT 1 FROM decisiones_cotizacion WHERE revision_id = OLD.id) THEN
  RAISE EXCEPTION 'La revisión ya tiene una decisión del cliente' USING ERRCODE = '23514';
 END IF;
 RETURN NEW;
END $$;

DO $$
BEGIN
 IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lab_runtime') THEN
  GRANT SELECT, INSERT ON decisiones_cotizacion TO lab_runtime;
  GRANT SELECT, INSERT, UPDATE ON numeracion_solicitudes TO lab_runtime;
 END IF;
END $$;
INSERT INTO migraciones_esquema(version) VALUES (16);
COMMIT;
