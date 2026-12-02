# FEMSA | Guía de operación del notebook de Auditoría

El notebook **FEMSA_Atlas_Auditoria.ipynb** reúne el trabajo del equipo Atlas en un archivo para Databricks. La vista de presentación muestra cobertura, reglas, relaciones entre rubros, montos atípicos y una lista de asientos para revisar.

## Configuración de la fuente

| Modo | Entrada | Configuración |
| --- | --- | --- |
| `DEMO` | Doce asientos ficticios | Usar el modo que viene configurado. Incluye un asiento con dos contrapartes. |
| `EXCEL` | Hojas `Registros` y `Cat_Cuentas` del libro académico | Indicar el directorio del volumen en `RUTA_VOLUMEN`, ajustar el libro y sus rangos, y configurar `LINEAS_ESPERADAS` cuando se conozca. Confirmar que el cómputo pueda leer archivos Excel. |
| `VOLUMEN` | `movimientos.csv` y `cuentas.csv` | Indicar el directorio del volumen. Los encabezados de movimientos son `sociedad, ejercicio, documento, linea, fecha_contable, cuenta, moneda, lado, importe`. El catálogo usa `cuenta, familia`. |

Importar el notebook a Databricks, conectar el cómputo de notebooks y ejecutar todas las celdas en orden. Mantener como texto las claves con ceros iniciales. En CSV usar fechas ISO o AAAAMMDD e importes firmados sin separador de miles. Dejar en blanco la familia de una cuenta cuando el catálogo aún no permita clasificarla.

La primera fecha de `FECHAS_GRAFO` inicia el historial. La segunda inicia el periodo que se revisará y la tercera es su límite exclusivo. La configuración académica usa enero a agosto de 2026 como historial y septiembre como periodo de revisión. Para explorar un asiento autorizado, indicar su clave en `ASIENTO_DETALLE` con el formato sociedad, ejercicio y documento separados por barras verticales.

## Lectura de las salidas

- Las cinco reglas del piloto evalúan combinaciones de familias en lados opuestos. La cobertura distingue coincidencias, evaluaciones sin coincidencia y asientos sin datos suficientes.
- Las relaciones usan asientos distintos. Un registro con varios cargos o abonos puede aparecer en más de un vínculo. El monto se registra a nivel del asiento.
- El IQR compara montos de asientos del mismo par de familias, sociedad y moneda. Requiere al menos 30 comparables con IQR positivo. Los umbrales son Q3 más 1.5 o 3 veces el IQR. La cola empírica requiere 100 comparables y usa un límite superior del 1 %, contando empates.
- La lista de revisión cuenta cada asiento una vez. La marca propuesta `PRIORITARIA` corresponde a un monto superior al umbral de 3 IQR o a una regla acompañada de una señal de monto o relación. Las demás coincidencias entran en `REVISION`. Auditoría puede revisar las razones y el asiento completo.
- El origen FAR de la muestra se mantiene sin confirmar hasta contar con una referencia de proceso. Los valores FAR visibles en la demostración pertenecen a casos ficticios.

## Publicación para Power BI

La ejecución inicial usa vistas temporales. Para guardar un lote, indicar un catálogo y esquema autorizados en `PUBLICAR_EN`, un identificador nuevo en `ID_PUBLICACION` y la huella SHA-256 del insumo en `HUELLA_FUENTE`. En DEMO, usar la huella de la versión del archivo de prueba. Si se cargan dos CSV, documentar la huella compuesta que identifica ambos archivos.

El manifiesto del lote enumera las tablas de asientos, evaluaciones, líneas, motivos, resumen, cola, señales y relaciones. Cuando se confirme la creación del manifiesto, usar las salidas de asientos y cola para calcular totales y las de señales, motivos y líneas para explicar un caso. Las tablas de relaciones se usan a su propio nivel de detalle.

La validación de una conexión de Power BI requiere un SQL Warehouse con lectura del esquema publicado. La evaluación de utilidad requiere acordar con Auditoría el volumen de casos a revisar y registrar sus dictámenes, incluyendo una muestra de casos sin aviso.

## Verificación

La demostración reconcilió 27 líneas, 12 asientos y 60 evaluaciones. La corrida académica procesó 200,000 líneas y consultó 1,707 cuentas de catálogo. Para septiembre de 2026, la cola incluyó 1,032 asientos candidatos. El cálculo produjo 9,980 filas de asiento y par de familias, agrupadas en 53 relaciones por sociedad y moneda. Las salidas de Databricks se usaron para el [paquete de tablas](../../../tablas/README.md) y el [tablero de Power BI](../../../power-bi/README.md). La variante de Power BI con conexión directa al warehouse requiere autenticar la cuenta de cada integrante.

[Importación de notebooks](https://docs.databricks.com/aws/en/notebooks/notebook-export-import) · [Lectura de Excel en Databricks](https://docs.databricks.com/aws/en/query/formats/excel) · [Conector de Power BI](https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop)
