-- Esquema 9 a 10. Ejecutar como propietario durante mantenimiento.
BEGIN;
LOCK TABLE migraciones_esquema IN ACCESS EXCLUSIVE MODE;
DO $$ BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 9 THEN
  RAISE EXCEPTION 'SQL08 requiere esquema 9; no ejecutar sobre otra versión';
 END IF;
END $$;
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
CREATE TRIGGER revisiones_cotizacion_inmutables BEFORE UPDATE OR DELETE ON revisiones_cotizacion
 FOR EACH ROW EXECUTE FUNCTION historial_inmutable();

-- Datos técnicos del Excel. Comparación de nombres normalizados; al aplicar,
-- exigir el código y nombre originales para no tocar entradas personalizadas.
UPDATE catalogo_ensayos AS c SET
 metodo=CASE WHEN d.norma IS NOT NULL AND c.metodo IN ('','Por confirmar con laboratorio') THEN d.norma ELSE c.metodo END,
 dias_minimos=coalesce(c.dias_minimos,d.dias_minimos),
 dias_maximos=coalesce(c.dias_maximos,d.dias_maximos),
 masa_referencia_kg=coalesce(c.masa_referencia_kg,d.masa),
 codigo_servicio=coalesce(c.codigo_servicio,d.servicio)
FROM (VALUES
 ('LC-001','Contenido de Humedad','ASTM D2216',2,2,1,NULL),
 ('LC-002','Análisis Granulométrico por Tamizado < N° 3in.','ASTM D6913',3,4,3,NULL),
 ('LC-003','Análisis Granulométrico por Sedimentación (Hidrómetro). Incluye Gs. < N° 4','ASTM D7928',5,5,1,NULL),
 ('LC-004','Límites de Consistencia < N° 4','ASTM D4318',3,4,1,NULL),
 ('LC-005','Clasificación por SUCS','ASTM D2487',3,4,NULL,NULL),
 ('LC-006','Gravedad Específica de Suelos Finos < N° 4','ASTM D854',3,3,1,NULL),
 ('LC-007','Peso Volumétrico de Suelos Cohesivos (Parafina)','ASTM D7263',2,2,0.5,NULL),
 ('LC-008','Densidad Máxima','ASTM D7382',2,2,5,NULL),
 ('LC-009','Densidad Mínima','ASTM D4254',2,2,5,NULL),
 ('LC-010','Medición de PH',NULL,0.5,0.5,NULL,NULL),
 ('LC-011','Medición de turbidez',NULL,0.5,0.5,NULL,NULL),
 ('LC-012','Medición de solidos suspendidos',NULL,1,1,NULL,NULL),
 ('LC-013','Proctor Estándar','ASTM D698',3,3,35,NULL),
 ('LC-014','Proctor Modificado','ASTM D1557',3,3,35,NULL),
 ('LC-015','Compresión No Confinada en Suelos Cohesivos (incluye Gs)','ASTM D2166M',3,3,NULL,NULL),
 ('LC-016','Triaxial UU Ø 2" — 3 especímenes','ASTM D2850',3,3,7,NULL),
 ('LC-017','Triaxial UU Ø 2.8" — 3 especímenes','ASTM D2850',3,3,10,NULL),
 ('LC-018','Triaxial UU Ø 4" — 3 especímenes','ASTM D2850',3,3,25,NULL),
 ('LC-019','Triaxial UU Ø 6" — 3 especímenes','ASTM D2850',3,3,50,NULL),
 ('LC-020','Triaxial CU Ø 2" — 3 especímenes','ASTM D4767',4,4,7,NULL),
 ('LC-021','Triaxial CU Ø 2.8" — 3 especímenes','ASTM D4767',4,4,10,NULL),
 ('LC-022','Triaxial CU Ø 4" — 3 especímenes','ASTM D4767',4,4,25,NULL),
 ('LC-023','Triaxial CU Ø 6" — 3 especímenes','ASTM D4767',5,5,50,NULL),
 ('LC-024','Triaxial CD Ø 2" — 3 especímenes','ASTM D7181',5,5,7,NULL),
 ('LC-025','Triaxial CD Ø 2.8" — 3 especímenes','ASTM D7181',5,5,10,NULL),
 ('LC-026','Triaxial CD Ø 4" — 3 especímenes','ASTM D7181',5,5,25,NULL),
 ('LC-027','Triaxial CD Ø 6" — 3 especímenes','ASTM D7181',6,7,50,NULL),
 ('LC-028','Corte Directo < N°4 (≤400 kPa, 3 especímenes)','ASTM D3080M',3,3,7,NULL),
 ('LC-029','Pared Flexible (Suelo Cohesivo) Ø 2" — 1 especímen','ASTM D5084',3,5,2,NULL),
 ('LC-030','Pared Flexible (Suelo Cohesivo) Ø 2.8" — 1 especímen','ASTM D5084',3,5,2,NULL),
 ('LC-031','Pared Flexible (Suelo Cohesivo) Ø 4" — 1 especímen','ASTM D5084',3,5,2,NULL),
 ('LC-032','Pared Flexible (Suelo Cohesivo) Ø 6" — 1 especímen','ASTM D5084',3,5,15,NULL),
 ('LC-033','Consolidación Unidimensional hasta 600 kPa','ASTM D2435M',12,12,5,NULL),
 ('LC-034','Consolidación Unidimensional hasta 1200 kPa','ASTM D2435M',12,12,5,NULL),
 ('LC-035','Consolidación Unidimensional hasta 2400 kPa','ASTM D2435M',12,12,5,NULL),
 ('LC-036','Expansión o Colapso Unidimensional — Método C','ASTM D4546',7,7,5,NULL),
 ('LC-037','Sedimentación estática: Selección de floculante (15), optima dilución del relave, optima dosificación de floculante y densificación de relave',NULL,3,3,NULL,NULL),
 ('LC-040','Centrifugado: Con y sin floculante, con 02 velocidades de tambor',NULL,4,4,NULL,NULL),
 ('LC-041','Filtración al vacío: Selección de medio filtrante, 3 espesores de torta, 4 tiempos de secado.',NULL,4,4,NULL,NULL),
 ('LC-043','Filtración a presión: selección de medio filtrante, 3 espesores de torta',NULL,4,4,NULL,NULL),
 ('LC-045','Medición de tensión de fluencia 10 puntos, yield stress vs contenido de sólidos',NULL,1,1,NULL,NULL),
 ('LC-047','Medición de slump para un contenido de sólidos, altura del cono 30 cm',NULL,1,1,NULL,NULL),
 ('LC-048','Medición de slump para un contenido de sólidos, altura del cono 15 cm',NULL,1,1,NULL,NULL),
 ('LC-049','Pruebas de exudación a un contenido de sólidos',NULL,1,1,NULL,NULL),
 ('LC-050','UCS por diseño (Un contenido de sólidos, un contenido de cemento y 05 tiempos de curado: 7, 15, 28, 60 y 90 días) total 15 probetas 2"X 4". No incluye cemento.',NULL,7,90,NULL,NULL),
 ('LC-051','Medición de contenido de humedad a 7, 15, 28, 60 y 90 días curado (por  diseño)',NULL,7,90,NULL,NULL),
 ('LC-052','Medición de pH a las probetas  a 7, 15, 28, 60 y 90 días curado (por  diseño)',NULL,7,90,NULL,NULL),
 ('LC-053','Celda de desecación: control de temperatura, humedad relativa y radiación.',NULL,20,20,NULL,NULL),
 ('LC-054','Apertura de Tubo Shelby',NULL,NULL,NULL,NULL,'SER-001'),
 ('LC-055','Preparación de Muestras para Relaves por 30kg',NULL,NULL,NULL,NULL,'SER-002'),
 ('LC-056','Salud y Seguridad de Muestras para Relaves',NULL,NULL,NULL,NULL,'SER-003'),
 ('LC-057','Eliminación de Muestras por 30kg',NULL,NULL,NULL,NULL,'SER-004'),
 ('LC-058','Limite de Contracción',NULL,NULL,NULL,NULL,NULL)) AS d(codigo,nombre,norma,dias_minimos,dias_maximos,masa,servicio)
WHERE c.codigo=d.codigo AND c.nombre=d.nombre;


DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='lab_runtime') THEN
  GRANT SELECT,UPDATE ON reglas_cotizacion TO lab_runtime;
  GRANT SELECT,INSERT ON cotizaciones,revisiones_cotizacion TO lab_runtime;
 END IF;
END $$;
INSERT INTO migraciones_esquema(version) VALUES(10);
COMMIT;
