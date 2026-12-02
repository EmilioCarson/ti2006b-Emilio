-- FEMSA | Piloto de auditoría con asientos ficticios.
-- Ejecutar el bloque completo como una consulta en Databricks SQL.
-- Los CTE solo existen durante la consulta. No se escriben tablas ni se leen archivos.
-- Salida: un registro CALIDAD por asiento, REGLA por asiento y regla activada,
-- y FAR por asiento y cuenta objetivo. Usar el tipo de registro al contar casos.
-- R06 y R07 requieren identificadores de proceso para comprobar el flujo completo.
-- Los valores FAR_DEMO y NO_FAR_DEMO se añadieron para probar el clasificador.
-- No existen en la muestra entregada. Confirmar la fuente del origen con el socio.

WITH lineas_demo AS (
    SELECT * FROM VALUES
        ('DEMO-A', 2026, '001', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',  3000.00, NULL),
        ('DEMO-A', 2026, '001', 2, 'I-301-01', 'INGRESO',   'MXN', 'H', -3000.00, NULL),
        ('DEMO-B', 2026, '001', 1, 'G-401-01', 'GASTO',     'MXN', 'S',  2000.00, NULL),
        ('DEMO-B', 2026, '001', 2, 'A-101-01', 'EFECTIVO',  'MXN', 'H', -2000.00, NULL),
        ('DEMO-A', 2026, '002', 1, 'A-204-01', 'ACTIVO',    'MXN', 'S',  1500.00, NULL),
        ('DEMO-A', 2026, '002', 2, 'G-401-01', 'GASTO',     'MXN', 'H', -1500.00, NULL),
        ('DEMO-A', 2026, '003', 1, 'P-250-01', 'PASIVO',    'MXN', 'S',  1200.00, NULL),
        ('DEMO-A', 2026, '003', 2, 'I-301-01', 'INGRESO',   'MXN', 'H', -1200.00, NULL),
        ('DEMO-A', 2026, '004', 1, 'A-204-01', 'ACTIVO',    'MXN', 'S',   900.00, NULL),
        ('DEMO-A', 2026, '004', 2, 'P-280-01', 'PROVISION', 'MXN', 'H',  -900.00, NULL),
        ('DEMO-A', 2026, '005', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',   100.00, NULL),
        ('DEMO-A', 2026, '005', 2, 'G-401-01', 'GASTO',     'MXN', 'S',   100.00, NULL),
        ('DEMO-A', 2026, '005', 3, 'X-900-01', 'OTRO',      'MXN', 'H',  -200.00, NULL),
        ('DEMO-A', 2026, '010', 1, 'A-250-01', 'ACTIVO',    'MXN', 'S',  2500.00, NULL),
        ('DEMO-A', 2026, '010', 2, 'P-240-01', 'PASIVO',    'MXN', 'H', -2500.00, 'FAR_DEMO'),
        ('DEMO-A', 2026, '011', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',  4500.00, NULL),
        ('DEMO-A', 2026, '011', 2, 'A-150-01', 'ACTIVO',    'MXN', 'S',  1000.00, NULL),
        ('DEMO-A', 2026, '011', 3, 'P-240-01', 'PASIVO',    'MXN', 'H', -5500.00, 'NO_FAR_DEMO'),
        ('DEMO-A', 2026, '012', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',   500.00, NULL),
        ('DEMO-A', 2026, '012', 2, 'P-240-01', 'PASIVO',    'MXN', 'H',  -500.00, NULL),
        ('DEMO-A', 2026, '013', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',   300.00, NULL),
        ('DEMO-A', 2026, '013', 2, 'P-240-01', 'PASIVO',    'MXN', 'H',  -200.00, 'NO_FAR_DEMO'),
        ('DEMO-A', 2026, '013', 3, 'P-240-01', 'PASIVO',    'MXN', 'H',  -100.00, 'FAR_DEMO'),
        ('DEMO-A', 2026, '014', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',   300.00, NULL),
        ('DEMO-A', 2026, '014', 2, 'P-240-01', 'PASIVO',    'MXN', 'H',  -290.00, 'NO_FAR_DEMO'),
        ('DEMO-A', 2026, '015', 1, 'A-101-01', 'EFECTIVO',  'MXN', 'S',   800.00, NULL),
        ('DEMO-A', 2026, '015', 2, 'P-240-01', 'PASIVO',    'MXN', 'H',  -800.00, 'NO_FAR_DEMO')
    AS d(sociedad, ejercicio, documento, linea, cuenta, grupo, moneda, lado, importe, origen_demo)
),

-- Efectivo incluye equivalentes. ACTIVO abarca clientes, inventarios y activo fijo.
-- En este piloto se separa efectivo de ACTIVO para distinguir R02 de R03.
reglas AS (
    SELECT * FROM VALUES
        ('R01', 'EFECTIVO', 'INGRESO'),
        ('R02', 'EFECTIVO', 'GASTO'),
        ('R03', 'ACTIVO', 'GASTO'),
        ('R04', 'PASIVO', 'INGRESO'),
        ('R04', 'PROVISION', 'INGRESO'),
        ('R05', 'ACTIVO', 'PROVISION')
    AS r(regla, grupo_base, grupo_contra)
),
alcance_far AS (
    SELECT 'DEMO-A' AS sociedad, 'P-240-01' AS cuenta_objetivo
),
lineas AS (
    SELECT d.*,
        NULLIF(REGEXP_EXTRACT(cuenta, '^([A-Z])-?[0-9][0-9][0-9]', 1), '')
          || '-' || NULLIF(REGEXP_EXTRACT(cuenta, '^[A-Z]-?([0-9][0-9][0-9])', 1), '') AS prefijo
    FROM lineas_demo d
),
asientos AS (
    SELECT sociedad, ejercicio, documento,
        COUNT(*) AS cantidad_lineas,
        CASE WHEN COUNT(DISTINCT moneda) = 1 AND COUNT(moneda) = COUNT(*)
             THEN MIN(moneda) END AS moneda,
        CASE WHEN COUNT(DISTINCT moneda) = 1 AND COUNT(moneda) = COUNT(*)
                  AND COUNT(importe) = COUNT(*) THEN SUM(importe) END AS saldo,
        CASE
            WHEN COUNT(*) <> COUNT(DISTINCT linea) THEN 'Clave de línea repetida o vacía'
            WHEN COUNT(*) < 2 THEN 'Detalle incompleto'
            WHEN COUNT(DISTINCT moneda) <> 1 OR COUNT(moneda) <> COUNT(*) THEN 'Moneda no comparable'
            WHEN COUNT(importe) <> COUNT(*) THEN 'Importe faltante'
            WHEN SUM(CASE WHEN lado = 'S' AND importe > 0 THEN 0
                          WHEN lado = 'H' AND importe < 0 THEN 0
                          WHEN lado IN ('S', 'H') AND importe = 0 THEN 0 ELSE 1 END) > 0
                THEN 'Signo no corresponde a debe/haber'
            WHEN SUM(importe) <> 0 THEN 'Saldo del asiento pendiente de conciliación'
            WHEN COUNT(grupo) <> COUNT(*) THEN 'Cuenta sin clasificación'
            ELSE 'Comparable'
        END AS estado_calidad,
        TO_JSON(ARRAY_SORT(COLLECT_LIST(NAMED_STRUCT(
            'linea', linea, 'cuenta', cuenta, 'grupo', grupo, 'lado', lado,
            'importe', importe, 'moneda', moneda, 'origen_demo', origen_demo
        )))) AS lineas_asiento
    FROM lineas
    GROUP BY sociedad, ejercicio, documento
),
lineas_comparables AS (
    SELECT l.*
    FROM lineas l
    INNER JOIN asientos a USING (sociedad, ejercicio, documento)
    WHERE a.estado_calidad = 'Comparable' AND l.importe <> 0
),
pares_regla AS (
    SELECT x.sociedad, x.ejercicio, x.documento, r.regla, x.linea AS linea_base,
        x.cuenta AS cuenta_base, y.linea AS linea_contra, y.cuenta AS cuenta_contra,
        y.prefijo AS prefijo_contra
    FROM reglas r
    INNER JOIN lineas_comparables x ON x.grupo = r.grupo_base
    INNER JOIN lineas_comparables y
        ON y.sociedad = x.sociedad AND y.ejercicio = x.ejercicio AND y.documento = x.documento
       AND y.grupo = r.grupo_contra AND y.lado <> x.lado
       AND y.linea <> x.linea AND y.cuenta <> x.cuenta
),
casos_regla AS (
    SELECT sociedad, ejercicio, documento, regla,
        COUNT(*) AS cantidad_pares_candidatos,
        TO_JSON(ARRAY_SORT(COLLECT_LIST(NAMED_STRUCT(
            'linea_base', linea_base, 'cuenta_base', cuenta_base,
            'linea_contra', linea_contra, 'cuenta_contra', cuenta_contra, 'prefijo_contra', prefijo_contra
        )))) AS pares_candidatos
    FROM pares_regla
    GROUP BY sociedad, ejercicio, documento, regla
),
lineas_far AS (
    SELECT l.*
    FROM lineas l
    INNER JOIN alcance_far f ON f.sociedad = l.sociedad AND f.cuenta_objetivo = l.cuenta
),
casos_far AS (
    SELECT sociedad, ejercicio, documento, cuenta AS cuenta_objetivo,
        CASE
            WHEN COUNT(CASE WHEN origen_demo = 'FAR_DEMO' THEN 1 END) = COUNT(*) THEN 'FAR'
            WHEN COUNT(CASE WHEN origen_demo = 'NO_FAR_DEMO' THEN 1 END) = COUNT(*) THEN 'Fuera de FAR'
            WHEN COUNT(CASE WHEN origen_demo IN ('FAR_DEMO', 'NO_FAR_DEMO') THEN 1 END) = 0
                THEN 'Sin origen clasificado'
            WHEN COUNT(CASE WHEN origen_demo IN ('FAR_DEMO', 'NO_FAR_DEMO') THEN 1 END) < COUNT(*)
                THEN 'Origen parcialmente clasificado'
            ELSE 'Mixto'
        END AS origen_cuenta_objetivo,
        SUM(ABS(importe)) AS importe_lineas_objetivo
    FROM lineas_far
    GROUP BY sociedad, ejercicio, documento, cuenta
),
pares_far AS (
    SELECT x.sociedad, x.ejercicio, x.documento, x.cuenta AS cuenta_objetivo,
        COUNT(*) AS cantidad_pares_candidatos,
        TO_JSON(ARRAY_SORT(COLLECT_LIST(NAMED_STRUCT(
            'linea_base', x.linea, 'cuenta_base', x.cuenta,
            'linea_contra', y.linea, 'cuenta_contra', y.cuenta, 'prefijo_contra', y.prefijo
        )))) AS pares_candidatos
    FROM lineas_far x
    INNER JOIN lineas_comparables y
        ON y.sociedad = x.sociedad AND y.ejercicio = x.ejercicio AND y.documento = x.documento
       AND y.lado <> x.lado AND y.linea <> x.linea AND y.cuenta <> x.cuenta
    WHERE x.importe <> 0
    GROUP BY x.sociedad, x.ejercicio, x.documento, x.cuenta
),
registros AS (
    SELECT sociedad, ejercicio, documento, 'CALIDAD' AS tipo, CAST(NULL AS STRING) AS referencia,
        CAST(NULL AS STRING) AS origen, CAST(NULL AS DECIMAL(24,2)) AS importe_objetivo,
        CAST(NULL AS BIGINT) AS cantidad_pares_candidatos, CAST(NULL AS STRING) AS pares_candidatos
    FROM asientos
    UNION ALL
    SELECT sociedad, ejercicio, documento, 'REGLA', regla, NULL, NULL,
        cantidad_pares_candidatos, pares_candidatos
    FROM casos_regla
    UNION ALL
    SELECT f.sociedad, f.ejercicio, f.documento, 'FAR', f.cuenta_objetivo, f.origen_cuenta_objetivo,
        CASE WHEN a.estado_calidad = 'Comparable' THEN f.importe_lineas_objetivo END,
        COALESCE(p.cantidad_pares_candidatos, 0), p.pares_candidatos
    FROM casos_far f
    INNER JOIN asientos a USING (sociedad, ejercicio, documento)
    LEFT JOIN pares_far p USING (sociedad, ejercicio, documento, cuenta_objetivo)
)
SELECT r.tipo, r.sociedad, r.ejercicio, r.documento, r.referencia, r.origen,
    a.moneda, a.cantidad_lineas, a.saldo, a.estado_calidad, r.importe_objetivo,
    r.cantidad_pares_candidatos,
    CASE
        WHEN r.tipo = 'CALIDAD' THEN NULL
        WHEN a.estado_calidad <> 'Comparable' THEN 'Pendiente de control de datos'
        WHEN r.cantidad_pares_candidatos = 0 THEN 'Sin contraparte candidata'
        WHEN a.cantidad_lineas > 2 OR r.cantidad_pares_candidatos > 1
            THEN 'Varias líneas: asignación por confirmar'
        ELSE 'Una contraparte candidata'
    END AS lectura_cruce,
    r.pares_candidatos, a.lineas_asiento
FROM registros r
INNER JOIN asientos a USING (sociedad, ejercicio, documento)
ORDER BY r.tipo, r.sociedad, r.ejercicio, r.documento, r.referencia;
