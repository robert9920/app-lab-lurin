-- Esquema 12. Permite repetir el código de muestra entre puntos distintos.
BEGIN;
LOCK TABLE migraciones_esquema IN EXCLUSIVE MODE;
DO $$
BEGIN
 IF (SELECT max(version) FROM migraciones_esquema) IS DISTINCT FROM 11 THEN
  RAISE EXCEPTION 'Se requiere esquema 11';
 END IF;
END $$;

DROP INDEX codigo_muestra_unico;
CREATE UNIQUE INDEX codigo_muestra_unico ON muestras (
 solicitud_id, huella_codigo_muestra(btrim(calicata_sondaje)),
 huella_codigo_muestra(btrim(codigo_cliente))
);
INSERT INTO migraciones_esquema(version) VALUES (12);
COMMIT;
