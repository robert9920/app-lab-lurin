-- OPCIONAL, producciÃ³n. Ejecutar como propietario del esquema en la base de destino (lab_lc en Azure; lab_lc_v3 local).
-- Crear previamente el rol LOGIN lab_runtime y asignarle contraseÃ±a por un canal seguro.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
DO $$ BEGIN EXECUTE format('GRANT CONNECT ON DATABASE %I TO lab_runtime', current_database()); END $$;
GRANT USAGE ON SCHEMA public TO lab_runtime;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO lab_runtime;
GRANT INSERT, UPDATE, DELETE ON empresas,usuarios,catalogo_ensayos,
 solicitudes,muestras,ensayos_muestra,sesiones,limites_intentos TO lab_runtime;
GRANT INSERT, DELETE ON fotos, cadenas_custodia TO lab_runtime;
GRANT INSERT ON conexiones_usuarios, borradores_eliminados TO lab_runtime;
GRANT UPDATE (ultima_conexion_en) ON conexiones_usuarios TO lab_runtime;
GRANT UPDATE (fotos_pendientes, ultimo_intento_en) ON borradores_eliminados TO lab_runtime;
GRANT INSERT ON informes,actividad TO lab_runtime;
GRANT UPDATE ON reglas_cotizacion TO lab_runtime;
GRANT INSERT ON cotizaciones,revisiones_cotizacion TO lab_runtime;
GRANT UPDATE (datos,clave_idempotencia,huella_peticion,clave_archivo,sha256,tamano_bytes)
 ON revisiones_cotizacion TO lab_runtime;
GRANT INSERT ON decisiones_cotizacion TO lab_runtime;
GRANT INSERT, UPDATE ON numeracion_solicitudes TO lab_runtime;
GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO lab_runtime;
-- Sin UPDATE/DELETE en informes/actividad ni escritura en migraciones_esquema.

