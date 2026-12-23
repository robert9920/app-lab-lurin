-- Etapa 1. Esquema 14 → 15. Ejecutar como propietario, con respaldo y la aplicación detenida.
-- Conserva las solicitudes históricas sin inventar datos de contacto ni de despacho.
BEGIN;
LOCK TABLE migraciones_esquema IN EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 14 THEN
  RAISE EXCEPTION 'Se requiere esquema 14';
 END IF;
END $$;

ALTER TABLE solicitudes
 ADD COLUMN nombre_proyecto text,
 ADD COLUMN empresa_solicitante text,
 ADD COLUMN ruc_solicitante text,
 ADD COLUMN contactos_solicitante text,
 ADD COLUMN cargo_solicitante text,
 ADD COLUMN correo_solicitante text,
 ADD COLUMN telefono_solicitante text,
 ADD COLUMN referencia_cadena text,
 ADD COLUMN fecha_envio date,
 ADD COLUMN responsable_envio text,
 ADD COLUMN telefono_envio text,
 ADD COLUMN correo_envio text,
 ADD COLUMN medio_envio text;
ALTER TABLE muestras ADD COLUMN descripcion_muestra text NOT NULL DEFAULT '';

-- Un único respaldo privado de la cadena por solicitud. La ruta se deriva de ambos UUID.
CREATE TABLE cadenas_custodia (
 solicitud_id uuid PRIMARY KEY REFERENCES solicitudes ON DELETE CASCADE,
 id uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
 formato text NOT NULL CHECK (formato IN ('application/pdf','image/jpeg','image/png','image/webp')),
 autor_id uuid NOT NULL REFERENCES usuarios,
 creado_en timestamptz NOT NULL DEFAULT now()
);

DO $$
BEGIN
 IF EXISTS (SELECT FROM pg_roles WHERE rolname='lab_runtime') THEN
  GRANT SELECT, INSERT, DELETE ON cadenas_custodia TO lab_runtime;
 END IF;
END $$;
INSERT INTO migraciones_esquema(version) VALUES(15);
COMMIT;
