-- SQLite en memoria. El cargador prepara las tablas raw_*, las tablas
-- de plata y la configuración de familias y reglas para esta corrida.

CREATE TEMP TABLE gold_lineas AS
SELECT m.sociedad, m.ejercicio, m.documento, m.linea_asiento,
       m.fila_excel, m.fecha_contabilizacion, m.moneda, m.cuenta,
       m.rubro, f.familia, m.debe_haber, m.importe_local_centavos
FROM movimientos_preparados m
LEFT JOIN config_familias f ON normalizar_rubro(m.rubro) = f.rubro;

CREATE UNIQUE INDEX gold_linea_id ON gold_lineas (sociedad, ejercicio, documento, linea_asiento);

CREATE TEMP VIEW plata_calidad_asiento AS
WITH calidad_lineas AS (
    SELECT sociedad, ejercicio, documento,
           SUM(familia IS NULL) AS lineas_sin_familia,
           SUM(CASE WHEN debe_haber IN ('S', 'H') AND importe_local_centavos = 0 THEN 0
                    WHEN debe_haber = 'S' AND importe_local_centavos > 0 THEN 0
                    WHEN debe_haber = 'H' AND importe_local_centavos < 0 THEN 0
                    ELSE 1 END) AS lineas_incompatibles
    FROM gold_lineas GROUP BY sociedad, ejercicio, documento
)
SELECT a.sociedad, a.ejercicio, a.documento, a.lineas, l.lineas_sin_familia,
       CASE WHEN a.lineas < 2 THEN 'DETALLE_INCOMPLETO'
            WHEN a.saldo_local_centavos IS NULL THEN 'MONEDA_O_IMPORTE_NO_COMPARABLE'
            WHEN l.lineas_incompatibles > 0 THEN 'SIGNO_O_LADO_INCOMPATIBLE'
            WHEN a.saldo_local_centavos <> 0 THEN 'SALDO_LOCAL_SIN_CONCILIAR'
       END AS falla_calidad
FROM asientos_preparados a JOIN calidad_lineas l USING (sociedad, ejercicio, documento);

CREATE TEMP TABLE gold_motivos AS
SELECT p.regla_id, a.sociedad, a.ejercicio, a.documento,
       a.linea_asiento AS linea_a, b.linea_asiento AS linea_b,
       a.fila_excel AS fila_origen_a, b.fila_excel AS fila_origen_b,
       CASE WHEN q.lineas > 2 THEN 'REVISAR_RELACION_MULTILINEA'
            ELSE 'PARES_EN_LADOS_OPUESTOS' END AS contexto
FROM gold_lineas a
JOIN config_pares p ON p.familia_a = a.familia
JOIN gold_lineas b ON b.sociedad = a.sociedad AND b.ejercicio = a.ejercicio
                  AND b.documento = a.documento AND b.familia = p.familia_b
JOIN plata_calidad_asiento q ON q.sociedad = a.sociedad AND q.ejercicio = a.ejercicio
                            AND q.documento = a.documento AND q.falla_calidad IS NULL
WHERE (a.debe_haber = 'S' AND a.importe_local_centavos > 0 AND b.debe_haber = 'H' AND b.importe_local_centavos < 0)
   OR (a.debe_haber = 'H' AND a.importe_local_centavos < 0 AND b.debe_haber = 'S' AND b.importe_local_centavos > 0);

CREATE INDEX gold_motivo_asiento ON gold_motivos (sociedad, ejercicio, documento, regla_id);

CREATE TEMP TABLE gold_cobertura AS
WITH coincidencias AS (
    SELECT DISTINCT sociedad, ejercicio, documento, regla_id FROM gold_motivos
)
SELECT a.sociedad, a.ejercicio, a.documento, r.regla_id,
       CASE WHEN a.falla_calidad IS NOT NULL THEN 'NO_EVALUABLE'
            WHEN c.regla_id IS NOT NULL THEN 'COINCIDENCIA'
            WHEN a.lineas_sin_familia > 0 THEN 'NO_EVALUABLE'
            ELSE 'SIN_COINCIDENCIA' END AS estado,
       COALESCE(a.falla_calidad,
                CASE WHEN a.lineas_sin_familia > 0 AND c.regla_id IS NULL
                     THEN 'RUBRO_FUERA_DEL_MAPEO_PILOTO' END) AS motivo_no_evaluable
FROM plata_calidad_asiento a CROSS JOIN config_reglas r
LEFT JOIN coincidencias c ON c.sociedad = a.sociedad AND c.ejercicio = a.ejercicio
                         AND c.documento = a.documento AND c.regla_id = r.regla_id;

CREATE UNIQUE INDEX gold_cobertura_id ON gold_cobertura (sociedad, ejercicio, documento, regla_id);

CREATE TEMP VIEW gold_casos AS
SELECT sociedad, ejercicio, documento, COUNT(*) AS reglas_con_coincidencia
FROM gold_cobertura WHERE estado = 'COINCIDENCIA'
GROUP BY sociedad, ejercicio, documento;
