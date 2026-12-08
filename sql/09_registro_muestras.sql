BEGIN;
LOCK TABLE migraciones_esquema IN EXCLUSIVE MODE;
DO $$ BEGIN IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 10 THEN RAISE EXCEPTION 'Se requiere esquema 10'; END IF; END $$;
ALTER TABLE solicitudes ADD COLUMN columnas_ensayos uuid[] NOT NULL DEFAULT '{}';
ALTER TABLE muestras ADD COLUMN fecha_muestreo date, ADD COLUMN hora_muestreo time,
 ADD COLUMN posicion integer NOT NULL DEFAULT 0, ADD CHECK (hora_muestreo IS NULL OR fecha_muestreo IS NOT NULL);
WITH orden AS (SELECT id,row_number() OVER(PARTITION BY solicitud_id ORDER BY codigo_cliente NULLS LAST,id) n FROM muestras)
UPDATE muestras m SET posicion=orden.n FROM orden WHERE orden.id=m.id;
UPDATE solicitudes r SET columnas_ensayos=ARRAY(SELECT a.ensayo_id FROM ensayos_muestra a JOIN muestras m ON m.id=a.muestra_id JOIN catalogo_ensayos c ON c.id=a.ensayo_id WHERE m.solicitud_id=r.id GROUP BY a.ensayo_id,c.nombre ORDER BY min(m.posicion),c.nombre,a.ensayo_id);
ALTER TABLE muestras DROP CONSTRAINT muestras_solicitud_id_codigo_cliente_key;
CREATE FUNCTION huella_codigo_muestra(text) RETURNS bytea LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
 AS $$SELECT sha256(convert_to($1,'UTF8'))$$;
CREATE UNIQUE INDEX codigo_muestra_unico ON muestras(solicitud_id,huella_codigo_muestra(codigo_cliente));
CREATE INDEX muestras_orden ON muestras(solicitud_id,posicion,id);
CREATE TABLE fotos (
 id uuid PRIMARY KEY, solicitud_id uuid NOT NULL REFERENCES solicitudes,
 muestra_id uuid REFERENCES muestras ON DELETE CASCADE, operacion uuid,
 alcance uuid[] NOT NULL, clave_archivo text NOT NULL UNIQUE, formato text NOT NULL,
 autor_id uuid NOT NULL REFERENCES usuarios, creado_en timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX fotos_solicitud ON fotos(solicitud_id);
CREATE UNIQUE INDEX foto_por_destino ON fotos(solicitud_id,coalesce(operacion,'00000000-0000-0000-0000-000000000000'),coalesce(muestra_id,'00000000-0000-0000-0000-000000000000'));
DO $$ BEGIN IF EXISTS(SELECT FROM pg_roles WHERE rolname='lab_runtime') THEN GRANT SELECT, INSERT, DELETE ON fotos TO lab_runtime; END IF; END $$;
INSERT INTO migraciones_esquema(version) VALUES(11);
COMMIT;
