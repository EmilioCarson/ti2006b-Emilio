-- FEMSA | Prueba del contrato de evaluación de reglas en Databricks SQL
-- En un workspace autorizado, abre SQL Editor, elige un SQL Warehouse disponible
-- y ejecuta todo el bloque como una sola consulta. Solo usa datos ficticios en memoria.
-- El resultado se puede revisar en pantalla. La consulta no crea ni reemplaza tablas.
--
-- Grano: una fila por sociedad, ejercicio, documento y regla. El mismo número de
-- documento en dos sociedades identifica asientos distintos. La versión se decide
-- por fecha contable. Los símbolos FAR_DEMO y NO_FAR_DEMO simulan una fuente validada.
-- Ningún campo del Excel entregado se trata como indicador de origen FAR.
--
-- Comprobaciones esperadas: 12 asientos y 60 evaluaciones. En cada una de R01–R05
-- hay 1 COINCIDENCIA, 9 SIN_COINCIDENCIA y 2 NO_EVALUABLE. La cobertura es 10/12.
-- DEMO_A/002 activa R03 con la versión 2. DEMO_A/005 no activa R02 pese a contener
-- ambos rubros, porque están del mismo lado. DEMO_A/007 queda FUERA_DE_FAR con dos
-- contrapartes candidatas y monto objetivo 5,500 MXN, registrado a nivel de asiento.
-- DEMO_A/008 tiene origen DESCONOCIDO, DEMO_A/009 MIXTO y DEMO_A/010 se separa
-- por importe no conciliado. R06 y R07 requieren referencias entre documentos.

WITH lineas AS (
    SELECT * FROM VALUES
        ('DEMO_A', 2026, '001', 1, DATE '2026-10-15', 'A10101', 'EFECTIVO',  'MXN', 'S', 3000.00, NULL),
        ('DEMO_A', 2026, '001', 2, DATE '2026-10-15', 'I30101', 'INGRESO',   'MXN', 'H',-3000.00, NULL),
        ('DEMO_B', 2026, '001', 1, DATE '2026-10-15', 'G40101', 'GASTO',     'MXN', 'S', 2000.00, NULL),
        ('DEMO_B', 2026, '001', 2, DATE '2026-10-15', 'A10101', 'EFECTIVO',  'MXN', 'H',-2000.00, NULL),
        ('DEMO_A', 2026, '002', 1, DATE '2026-11-03', 'A20401', 'ACTIVO',    'MXN', 'S', 1500.00, NULL),
        ('DEMO_A', 2026, '002', 2, DATE '2026-11-03', 'G40101', 'GASTO',     'MXN', 'H',-1500.00, NULL),
        ('DEMO_A', 2026, '003', 1, DATE '2026-11-03', 'P25001', 'PASIVO',    'MXN', 'S', 1200.00, NULL),
        ('DEMO_A', 2026, '003', 2, DATE '2026-11-03', 'I30101', 'INGRESO',   'MXN', 'H',-1200.00, NULL),
        ('DEMO_A', 2026, '004', 1, DATE '2026-11-03', 'A20401', 'ACTIVO',    'MXN', 'S',  900.00, NULL),
        ('DEMO_A', 2026, '004', 2, DATE '2026-11-03', 'P28001', 'PROVISION', 'MXN', 'H', -900.00, NULL),
        ('DEMO_A', 2026, '005', 1, DATE '2026-11-03', 'A10101', 'EFECTIVO',  'MXN', 'S',  100.00, NULL),
        ('DEMO_A', 2026, '005', 2, DATE '2026-11-03', 'G40101', 'GASTO',     'MXN', 'S',  100.00, NULL),
        ('DEMO_A', 2026, '005', 3, DATE '2026-11-03', 'X90001', 'OTRO',      'MXN', 'H', -200.00, NULL),
        ('DEMO_A', 2026, '006', 1, DATE '2026-11-04', 'A25001', 'ACTIVO',    'MXN', 'S', 2500.00, NULL),
        ('DEMO_A', 2026, '006', 2, DATE '2026-11-04', 'P24001', 'PASIVO',    'MXN', 'H',-2500.00, 'FAR_DEMO'),
        ('DEMO_A', 2026, '007', 1, DATE '2026-11-04', 'A10101', 'EFECTIVO',  'MXN', 'S', 4500.00, NULL),
        ('DEMO_A', 2026, '007', 2, DATE '2026-11-04', 'A15001', 'ACTIVO',    'MXN', 'S', 1000.00, NULL),
        ('DEMO_A', 2026, '007', 3, DATE '2026-11-04', 'P24001', 'PASIVO',    'MXN', 'H',-5500.00, 'NO_FAR_DEMO'),
        ('DEMO_A', 2026, '008', 1, DATE '2026-11-04', 'A10101', 'EFECTIVO',  'MXN', 'S',  500.00, NULL),
        ('DEMO_A', 2026, '008', 2, DATE '2026-11-04', 'P24001', 'PASIVO',    'MXN', 'H', -500.00, NULL),
        ('DEMO_A', 2026, '009', 1, DATE '2026-11-04', 'A10101', 'EFECTIVO',  'MXN', 'S',  300.00, NULL),
        ('DEMO_A', 2026, '009', 2, DATE '2026-11-04', 'P24001', 'PASIVO',    'MXN', 'H', -200.00, 'NO_FAR_DEMO'),
        ('DEMO_A', 2026, '009', 3, DATE '2026-11-04', 'P24001', 'PASIVO',    'MXN', 'H', -100.00, 'FAR_DEMO'),
        ('DEMO_A', 2026, '010', 1, DATE '2026-11-04', 'A10101', 'EFECTIVO',  'MXN', 'S',  300.00, NULL),
        ('DEMO_A', 2026, '010', 2, DATE '2026-11-04', 'P24001', 'PASIVO',    'MXN', 'H', -290.00, 'NO_FAR_DEMO'),
        ('DEMO_A', 2026, '011', 1, DATE '2026-11-04', 'A10101', 'EFECTIVO',  'MXN', 'S',  400.00, NULL),
        ('DEMO_A', 2026, '011', 2, DATE '2026-11-04', 'X91001', NULL,        'MXN', 'H', -400.00, NULL)
    AS t(sociedad, ejercicio, documento, linea, fecha_contable, cuenta, familia, moneda, lado, importe, origen_prueba)
),
versiones AS (
    SELECT * FROM VALUES
        ('R01', 1, DATE '2026-01-01', CAST(NULL AS DATE)),
        ('R02', 1, DATE '2026-01-01', CAST(NULL AS DATE)),
        ('R03', 1, DATE '2026-01-01', DATE '2026-11-01'),
        ('R03', 2, DATE '2026-11-01', CAST(NULL AS DATE)),
        ('R04', 1, DATE '2026-01-01', CAST(NULL AS DATE)),
        ('R05', 1, DATE '2026-01-01', CAST(NULL AS DATE))
    AS t(regla_id, version, desde, hasta_exclusiva)
),
-- R03, versión 2, conserva el mapeo de versión 1 para probar el cambio de vigencia.
-- EFECTIVO incluye equivalentes. ACTIVO excluye esa familia en este piloto.
combinaciones AS (
    SELECT * FROM VALUES
        ('R01', 1, 'EFECTIVO',  'INGRESO'),
        ('R02', 1, 'EFECTIVO',  'GASTO'),
        ('R03', 1, 'ACTIVO',    'GASTO'),
        ('R03', 2, 'ACTIVO',    'GASTO'),
        ('R04', 1, 'PASIVO',    'INGRESO'),
        ('R04', 1, 'PROVISION', 'INGRESO'),
        ('R05', 1, 'ACTIVO',    'PROVISION')
    AS t(regla_id, version, familia_a, familia_b)
),
asientos AS (
    SELECT sociedad, ejercicio, documento, MIN(fecha_contable) AS fecha_contable,
           MIN(moneda) AS moneda, COUNT(*) AS lineas_en_asiento,
           CASE
               WHEN COUNT(*) < 2 OR COUNT(*) <> COUNT(DISTINCT linea) THEN 'Detalle incompleto o clave repetida'
               WHEN COUNT(DISTINCT fecha_contable) <> 1 OR COUNT(fecha_contable) <> COUNT(*) THEN 'Fecha contable indeterminada'
               WHEN COUNT(DISTINCT moneda) <> 1 OR COUNT(moneda) <> COUNT(*) THEN 'Moneda no comparable'
               WHEN SUM(CASE WHEN (lado = 'S' AND importe >= 0) OR (lado = 'H' AND importe <= 0)
                             THEN 0 ELSE 1 END) > 0 THEN 'Importe o lado inválido'
               WHEN SUM(importe) <> 0 THEN 'Saldo pendiente de conciliación'
               WHEN COUNT(familia) <> COUNT(*) THEN 'Cuenta sin familia'
           END AS problema_datos
    FROM lineas
    GROUP BY sociedad, ejercicio, documento
),
reglas AS (SELECT DISTINCT regla_id FROM versiones),
seleccion AS (
    SELECT a.sociedad, a.ejercicio, a.documento, r.regla_id,
           COUNT(v.version) AS num_versiones,
           CASE WHEN COUNT(v.version) = 1 THEN MAX(v.version) END AS version
    FROM asientos a
    CROSS JOIN reglas r
    LEFT JOIN versiones v
      ON v.regla_id = r.regla_id AND a.fecha_contable >= v.desde
     AND (a.fecha_contable < v.hasta_exclusiva OR v.hasta_exclusiva IS NULL)
    GROUP BY a.sociedad, a.ejercicio, a.documento, r.regla_id
),
pares AS (
    SELECT v.sociedad, v.ejercicio, v.documento, v.regla_id,
           COUNT(*) AS pares_candidatos
    FROM seleccion v
    JOIN asientos a USING (sociedad, ejercicio, documento)
    JOIN combinaciones c ON c.regla_id = v.regla_id AND c.version = v.version
    JOIN lineas b ON b.sociedad = v.sociedad AND b.ejercicio = v.ejercicio
      AND b.documento = v.documento AND b.familia = c.familia_a AND b.importe <> 0
    JOIN lineas x ON x.sociedad = b.sociedad AND x.ejercicio = b.ejercicio
      AND x.documento = b.documento AND x.familia = c.familia_b AND x.importe <> 0
      AND x.lado <> b.lado AND x.linea <> b.linea AND x.cuenta <> b.cuenta
    WHERE a.problema_datos IS NULL
    GROUP BY v.sociedad, v.ejercicio, v.documento, v.regla_id
),
-- Alcance FAR ficticio. El número de línea se conserva para enlazar evidencia.
far_objetivo AS (
    SELECT sociedad, ejercicio, documento, linea, lado, importe, origen_prueba
    FROM lineas
    WHERE sociedad = 'DEMO_A' AND cuenta = 'P24001'
),
far_asiento AS (
    SELECT sociedad, ejercicio, documento,
           CASE
               WHEN COUNT(CASE WHEN origen_prueba = 'FAR_DEMO' THEN 1 END) = COUNT(*) THEN 'FAR'
               WHEN COUNT(CASE WHEN origen_prueba = 'NO_FAR_DEMO' THEN 1 END) = COUNT(*) THEN 'FUERA_DE_FAR'
               WHEN COUNT(CASE WHEN origen_prueba IN ('FAR_DEMO', 'NO_FAR_DEMO') THEN 1 END) = 0 THEN 'DESCONOCIDO'
               WHEN COUNT(CASE WHEN origen_prueba IN ('FAR_DEMO', 'NO_FAR_DEMO') THEN 1 END) < COUNT(*) THEN 'PARCIAL'
               ELSE 'MIXTO'
           END AS origen_far,
           SUM(ABS(importe)) AS importe_objetivo
    FROM far_objetivo
    GROUP BY sociedad, ejercicio, documento
),
far_contrapartes AS (
    SELECT f.sociedad, f.ejercicio, f.documento,
           COUNT(DISTINCT x.linea) AS num_contrapartes_candidatas
    FROM far_objetivo f
    JOIN asientos a USING (sociedad, ejercicio, documento)
    JOIN lineas x ON x.sociedad = f.sociedad AND x.ejercicio = f.ejercicio
      AND x.documento = f.documento AND x.linea <> f.linea
      AND x.cuenta <> 'P24001' AND x.lado <> f.lado AND x.importe <> 0
    WHERE a.problema_datos IS NULL AND f.importe <> 0
    GROUP BY f.sociedad, f.ejercicio, f.documento
),
evaluacion AS (
    SELECT a.sociedad, a.ejercicio, a.documento, a.fecha_contable, a.moneda,
           v.regla_id, v.version AS version_regla,
           CASE
               WHEN a.problema_datos IS NOT NULL OR v.num_versiones <> 1 THEN 'NO_EVALUABLE'
               WHEN p.pares_candidatos > 0 THEN 'COINCIDENCIA'
               ELSE 'SIN_COINCIDENCIA'
           END AS estado_evaluacion,
           CASE
               WHEN a.problema_datos IS NOT NULL THEN a.problema_datos
               WHEN v.num_versiones = 0 THEN 'Sin regla vigente para esta fecha'
               WHEN v.num_versiones > 1 THEN 'Vigencias superpuestas'
               WHEN p.pares_candidatos > 0 AND a.lineas_en_asiento > 2 THEN 'Coincidencia con atribución por confirmar'
               WHEN p.pares_candidatos > 0 THEN 'Familias en lados opuestos'
               ELSE 'Sin cruce de familias en lados opuestos'
           END AS razon_evaluacion,
           CASE WHEN a.problema_datos IS NULL AND v.num_versiones = 1
                THEN COALESCE(p.pares_candidatos, 0) END AS pares_regla_candidatos,
           COALESCE(f.origen_far, 'FUERA_DE_ALCANCE') AS origen_far_demo,
           CASE WHEN a.problema_datos IS NULL THEN f.importe_objetivo END AS importe_objetivo_demo,
           CASE WHEN a.problema_datos IS NULL AND f.documento IS NOT NULL
                THEN COALESCE(x.num_contrapartes_candidatas, 0) END AS contrapartes_far_demo
    FROM asientos a
    JOIN seleccion v USING (sociedad, ejercicio, documento)
    LEFT JOIN pares p USING (sociedad, ejercicio, documento, regla_id)
    LEFT JOIN far_asiento f USING (sociedad, ejercicio, documento)
    LEFT JOIN far_contrapartes x USING (sociedad, ejercicio, documento)
)
-- Las tres columnas FAR son contexto repetido por regla para esta prueba.
-- Contar FAR y sumar importes desde un conjunto de asientos únicos, no desde las 60 filas.
SELECT *
FROM evaluacion
ORDER BY sociedad, ejercicio, documento, regla_id;
