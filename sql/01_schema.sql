-- Versión 16: instalar exclusivamente en una base NUEVA y vacía.
BEGIN;
CREATE TABLE migraciones_esquema (version integer PRIMARY KEY, aplicado_en timestamptz NOT NULL DEFAULT now());
CREATE TABLE empresas (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), nombre text NOT NULL,
 identificacion_tributaria text UNIQUE, activo boolean NOT NULL DEFAULT true, es_interna boolean NOT NULL DEFAULT false
);
CREATE TABLE usuarios (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), empresa_id uuid REFERENCES empresas,
 nombre text NOT NULL, num_telefono text, correo text NOT NULL UNIQUE CHECK(correo=lower(correo)),
 hash_contrasena text NOT NULL,
 roles text[] NOT NULL DEFAULT '{CLIENT}' CHECK(cardinality(roles)>0 AND roles <@ ARRAY['ADMIN','MANAGER','TECH','CLIENT']),
 activo boolean NOT NULL DEFAULT true, creado_en timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE catalogo_ensayos (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), codigo text NOT NULL UNIQUE, nombre text NOT NULL,
 metodo text NOT NULL DEFAULT '', categoria text NOT NULL DEFAULT 'Geotecnia',
 precio numeric NOT NULL CONSTRAINT catalogo_precio_valido CHECK(precio>0 AND precio=round(precio,2) AND precio NOT IN ('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric)), activo boolean NOT NULL DEFAULT true
);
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
CREATE TABLE solicitudes (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 codigo text NOT NULL UNIQUE DEFAULT siguiente_codigo_solicitud(),
 proyecto_id text, empresa_id uuid NOT NULL REFERENCES empresas, creado_por uuid NOT NULL REFERENCES usuarios,
 distrito text, provincia text, departamento text,
 codigo_ot text CHECK(codigo_ot IS NULL OR (codigo_ot=upper(trim(codigo_ot)) AND length(codigo_ot) BETWEEN 1 AND 60)),
 estado_solicitud text NOT NULL DEFAULT 'DRAFT'
 CHECK(estado_solicitud IN ('DRAFT','WAITING_ASSAYS','SUBMITTED','OBSERVED','APPROVED','REJECTED','CLOSED')),
 estado_general text NOT NULL DEFAULT 'CREATED' CONSTRAINT solicitudes_estado_general_valido CHECK(estado_general IN ('CREATED','CANCELLED','CLOSED')),
 observaciones text NOT NULL DEFAULT '', fecha_objetivo date, fecha_estimada_arribo date,
 version integer NOT NULL DEFAULT 1 CHECK(version>0),
 creado_en timestamptz NOT NULL DEFAULT now(), actualizado_en timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE muestras (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), solicitud_id uuid NOT NULL REFERENCES solicitudes,
 codigo_cliente text, calicata_sondaje text NOT NULL DEFAULT '', material text DEFAULT 'Suelo',
 coordenada_este numeric CONSTRAINT muestras_este_valido CHECK(coordenada_este>=100000 AND coordenada_este<1000000),
 coordenada_norte numeric CONSTRAINT muestras_norte_valido CHECK(coordenada_norte>=1000000 AND coordenada_norte<10000000),
 profundidad_inicial numeric CHECK(profundidad_inicial>=0), profundidad_final numeric CHECK(profundidad_final>=0),
 cantidad numeric CHECK(cantidad>0 AND cantidad=trunc(cantidad) AND cantidad NOT IN ('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric)),
 peso numeric CHECK(peso>0 AND peso=round(peso,1) AND peso NOT IN ('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric)), observaciones text NOT NULL DEFAULT '',
 recibido_en timestamptz, recibido_por uuid REFERENCES usuarios, transporte text NOT NULL DEFAULT '',
 cantidad_recibida numeric CHECK(cantidad_recibida>0 AND cantidad_recibida=trunc(cantidad_recibida) AND cantidad_recibida NOT IN ('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric)),
 peso_recibido numeric CHECK(peso_recibido>0 AND peso_recibido=round(peso_recibido,1) AND peso_recibido NOT IN ('NaN'::numeric,'Infinity'::numeric,'-Infinity'::numeric)), condicion text NOT NULL DEFAULT 'NOT_RECEIVED'
 CHECK(condicion IN ('NOT_RECEIVED','OK','OBSERVED','DAMAGED','INSUFFICIENT')),
 observaciones_recepcion text NOT NULL DEFAULT '',
 codigo_recepcion text CHECK(codigo_recepcion=upper(trim(codigo_recepcion)) AND length(codigo_recepcion) BETWEEN 1 AND 60),
 codigo_laboratorio text UNIQUE CHECK(codigo_laboratorio=upper(trim(codigo_laboratorio)) AND length(codigo_laboratorio) BETWEEN 1 AND 60),
 CHECK(condicion='NOT_RECEIVED' OR (codigo_recepcion IS NOT NULL AND codigo_laboratorio IS NOT NULL)),
 UNIQUE(solicitud_id,codigo_cliente), CHECK(profundidad_final IS NULL OR profundidad_inicial IS NULL OR profundidad_final>=profundidad_inicial),
 CHECK((condicion='NOT_RECEIVED' AND recibido_en IS NULL AND recibido_por IS NULL) OR
       (condicion<>'NOT_RECEIVED' AND recibido_en IS NOT NULL AND recibido_por IS NOT NULL)),
 CHECK(condicion IN ('NOT_RECEIVED','OK') OR length(trim(observaciones_recepcion))>0)
);
CREATE TABLE ensayos_muestra (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), muestra_id uuid NOT NULL REFERENCES muestras ON DELETE CASCADE,
 ensayo_id uuid NOT NULL REFERENCES catalogo_ensayos, tecnico_id uuid REFERENCES usuarios,
 estado_revision text NOT NULL DEFAULT 'PENDING' CHECK(estado_revision IN ('PENDING','APPROVED','REJECTED')),
 estado_ensayo text NOT NULL DEFAULT 'PENDING' CHECK(estado_ensayo IN ('PENDING','RUNNING','OBSERVED','COMPLETED','CANCELLED')),
 inicio_previsto date, fin_previsto date, iniciado_en timestamptz, completado_en timestamptz,
 observaciones text NOT NULL DEFAULT '', UNIQUE(muestra_id,ensayo_id),
 CHECK(fin_previsto IS NULL OR inicio_previsto IS NULL OR fin_previsto>=inicio_previsto),
 CHECK(estado_ensayo NOT IN ('RUNNING','OBSERVED','COMPLETED') OR (tecnico_id IS NOT NULL AND iniciado_en IS NOT NULL)),
 CHECK(estado_ensayo<>'COMPLETED' OR completado_en IS NOT NULL),
 CHECK(completado_en IS NULL OR (iniciado_en IS NOT NULL AND completado_en>=iniciado_en))
);
CREATE TABLE informes (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), solicitud_id uuid NOT NULL REFERENCES solicitudes,
 version integer NOT NULL CHECK(version>0), nombre text NOT NULL, clave_archivo text NOT NULL UNIQUE,
 sha256 text NOT NULL, tamano_bytes integer NOT NULL CHECK(tamano_bytes BETWEEN 1 AND 20971520),
 subido_por uuid NOT NULL REFERENCES usuarios, creado_en timestamptz NOT NULL DEFAULT now(),
 UNIQUE(solicitud_id,version)
);
CREATE TABLE actividad (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, solicitud_id uuid REFERENCES solicitudes,
 autor_id uuid REFERENCES usuarios, tipo text NOT NULL DEFAULT 'EVENT' CHECK(tipo IN ('EVENT','COMMENT')),
 mensaje text NOT NULL, detalle jsonb NOT NULL DEFAULT '{}', interno boolean NOT NULL DEFAULT true,
 creado_en timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE sesiones (
 hash_token text PRIMARY KEY, usuario_id uuid NOT NULL REFERENCES usuarios ON DELETE CASCADE,
 creado_en timestamptz NOT NULL DEFAULT now(), ultimo_acceso timestamptz NOT NULL DEFAULT now(),
 vence_en timestamptz NOT NULL
);
CREATE TABLE limites_intentos (
 clave_limite text PRIMARY KEY, numero_intentos integer NOT NULL DEFAULT 1, inicio_ventana timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX una_empresa_interna ON empresas(es_interna) WHERE es_interna;
CREATE INDEX solicitudes_autor ON solicitudes(creado_por);
CREATE INDEX solicitudes_empresa ON solicitudes(empresa_id);
CREATE INDEX ON solicitudes(proyecto_id,estado_solicitud);
CREATE INDEX ON muestras(solicitud_id);
CREATE INDEX ON ensayos_muestra(estado_ensayo,fin_previsto);
CREATE INDEX ON ensayos_muestra(tecnico_id);
CREATE INDEX ON actividad(solicitud_id,id);
CREATE INDEX ON sesiones(usuario_id);
CREATE INDEX ON sesiones(vence_en);
CREATE FUNCTION historial_inmutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'El historial es inmutable'; END $$;
CREATE TRIGGER actividad_inmutable BEFORE UPDATE OR DELETE ON actividad FOR EACH ROW EXECUTE FUNCTION historial_inmutable();
CREATE TRIGGER informes_inmutables BEFORE UPDATE OR DELETE ON informes FOR EACH ROW EXECUTE FUNCTION historial_inmutable();
ALTER TABLE usuarios ADD COLUMN cargo text CHECK(char_length(cargo)<=150);
ALTER TABLE usuarios DROP CONSTRAINT usuarios_roles_check;
ALTER TABLE usuarios ADD CONSTRAINT usuarios_roles_check CHECK(
 cardinality(roles)>0 AND roles <@ ARRAY['ADMIN','MANAGER','TECH','CLIENT','QUOTER']
);
ALTER TABLE catalogo_ensayos
 ADD COLUMN dias_minimos numeric CHECK(dias_minimos BETWEEN 0.1 AND 3650),
 ADD COLUMN dias_maximos numeric CHECK(dias_maximos BETWEEN 0.1 AND 3650),
 ADD COLUMN masa_referencia_kg numeric CHECK(masa_referencia_kg BETWEEN 0.01 AND 100000),
 ADD COLUMN precio_piso numeric CHECK(precio_piso BETWEEN 0.01 AND 100000000 AND precio_piso=round(precio_piso,2)),
 ADD COLUMN codigo_servicio text UNIQUE CHECK(codigo_servicio IN ('SER-001','SER-002','SER-003','SER-004')),
 ADD CONSTRAINT catalogo_plazos_consistentes CHECK(dias_minimos<=dias_maximos);
CREATE TABLE reglas_cotizacion (
 id boolean PRIMARY KEY DEFAULT true CHECK(id),
 version integer NOT NULL DEFAULT 1 CHECK(version>0),
 igv numeric NOT NULL DEFAULT 0.18 CHECK(igv BETWEEN 0 AND 1),
 vigencia_dias integer NOT NULL DEFAULT 15 CHECK(vigencia_dias BETWEEN 1 AND 3650),
 anticipo numeric NOT NULL DEFAULT 0.50 CHECK(anticipo BETWEEN 0 AND 1),
 pago_dias integer NOT NULL DEFAULT 30 CHECK(pago_dias BETWEEN 0 AND 3650),
 custodia_dias integer NOT NULL DEFAULT 30 CHECK(custodia_dias BETWEEN 0 AND 3650),
 descuento_maximo numeric NOT NULL DEFAULT 0.10 CHECK(descuento_maximo BETWEEN 0 AND 1),
 dias_muestra_adicional numeric NOT NULL DEFAULT 0.5 CHECK(dias_muestra_adicional BETWEEN 0 AND 90),
 margen_externo numeric NOT NULL DEFAULT 0.25 CHECK(margen_externo BETWEEN 0 AND 10),
 muestras_preparacion integer NOT NULL DEFAULT 2 CHECK(muestras_preparacion BETWEEN 1 AND 1000),
 muestras_eliminacion integer NOT NULL DEFAULT 2 CHECK(muestras_eliminacion BETWEEN 1 AND 1000),
 prefijo text NOT NULL DEFAULT 'COT-26-' CHECK(prefijo ~ '^[A-Z0-9][A-Z0-9-]{0,22}-$'),
 ultimo_correlativo bigint NOT NULL DEFAULT 104 CHECK(ultimo_correlativo BETWEEN 0 AND 999999999),
 numeracion_confirmada boolean NOT NULL DEFAULT false,
 version_tarifario text NOT NULL DEFAULT '25/06/2026' CHECK(char_length(version_tarifario) BETWEEN 1 AND 60),
 actualizado_por uuid REFERENCES usuarios,
 actualizado_en timestamptz NOT NULL DEFAULT now()
);
INSERT INTO reglas_cotizacion DEFAULT VALUES;
CREATE TABLE cotizaciones (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 solicitud_id uuid UNIQUE REFERENCES solicitudes,
 codigo text NOT NULL UNIQUE,
 prefijo text NOT NULL,
 correlativo bigint NOT NULL CHECK(correlativo BETWEEN 1 AND 999999999),
 creado_por uuid NOT NULL REFERENCES usuarios,
 creado_en timestamptz NOT NULL DEFAULT now(),
 UNIQUE(prefijo,correlativo),
 CHECK(codigo=prefijo || lpad(correlativo::text,greatest(3,length(correlativo::text)),'0'))
);
CREATE TABLE revisiones_cotizacion (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 cotizacion_id uuid NOT NULL REFERENCES cotizaciones,
 revision integer NOT NULL CHECK(revision>0),
 clave_idempotencia uuid NOT NULL UNIQUE,
 huella_peticion text NOT NULL CHECK(huella_peticion ~ '^[a-f0-9]{64}$'),
 datos jsonb NOT NULL CHECK(jsonb_typeof(datos)='object'),
 clave_archivo text NOT NULL UNIQUE,
 sha256 text NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'),
 tamano_bytes integer NOT NULL CHECK(tamano_bytes BETWEEN 1 AND 5242880),
 emitido_por uuid NOT NULL REFERENCES usuarios,
 creado_en timestamptz NOT NULL DEFAULT now(),
 UNIQUE(cotizacion_id,revision)
);
-- Solo la última revisión admite cambios de contenido; ninguna se elimina.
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
CREATE TRIGGER revisiones_cotizacion_protegidas BEFORE UPDATE OR DELETE ON revisiones_cotizacion
 FOR EACH ROW EXECUTE FUNCTION revision_cotizacion_protegida();
ALTER TABLE solicitudes ADD COLUMN columnas_ensayos uuid[] NOT NULL DEFAULT '{}';
ALTER TABLE muestras ADD COLUMN fecha_muestreo date, ADD COLUMN hora_muestreo time,
 ADD COLUMN posicion integer NOT NULL DEFAULT 0, ADD CHECK (hora_muestreo IS NULL OR fecha_muestreo IS NOT NULL);
WITH orden AS (SELECT id,row_number() OVER(PARTITION BY solicitud_id ORDER BY codigo_cliente NULLS LAST,id) n FROM muestras)
UPDATE muestras m SET posicion=orden.n FROM orden WHERE orden.id=m.id;
UPDATE solicitudes r SET columnas_ensayos=ARRAY(SELECT a.ensayo_id FROM ensayos_muestra a JOIN muestras m ON m.id=a.muestra_id JOIN catalogo_ensayos c ON c.id=a.ensayo_id WHERE m.solicitud_id=r.id GROUP BY a.ensayo_id,c.nombre ORDER BY min(m.posicion),c.nombre,a.ensayo_id);
ALTER TABLE muestras DROP CONSTRAINT muestras_solicitud_id_codigo_cliente_key;
CREATE FUNCTION huella_codigo_muestra(text) RETURNS bytea LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
 AS $$SELECT sha256(convert_to($1,'UTF8'))$$;
CREATE UNIQUE INDEX codigo_muestra_unico ON muestras (
 solicitud_id, huella_codigo_muestra(btrim(calicata_sondaje)),
 huella_codigo_muestra(btrim(codigo_cliente))
);
CREATE INDEX muestras_orden ON muestras(solicitud_id,posicion,id);
CREATE TABLE fotos (
 id uuid PRIMARY KEY, solicitud_id uuid NOT NULL REFERENCES solicitudes,
 muestra_id uuid REFERENCES muestras ON DELETE CASCADE, operacion uuid,
 alcance uuid[] NOT NULL, clave_archivo text NOT NULL UNIQUE, formato text NOT NULL,
 autor_id uuid NOT NULL REFERENCES usuarios, creado_en timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX fotos_solicitud ON fotos(solicitud_id);
CREATE UNIQUE INDEX foto_por_destino ON fotos(solicitud_id,coalesce(operacion,'00000000-0000-0000-0000-000000000000'),coalesce(muestra_id,'00000000-0000-0000-0000-000000000000'));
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

ALTER TABLE usuarios ADD COLUMN cambiar_contrasena boolean NOT NULL DEFAULT false;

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

-- Un ensayo aprobado se inicia con una cotización aprobada por el cliente. cotizacion_exenta solo
-- corresponde a los ensayos aprobados antes de la versión 16.
ALTER TABLE ensayos_muestra
 ADD COLUMN revision_aprobada_id uuid REFERENCES revisiones_cotizacion,
 ADD COLUMN cotizacion_exenta boolean NOT NULL DEFAULT false;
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

INSERT INTO migraciones_esquema(version) VALUES(16);
COMMIT;

