# FEMSA · Cuaderno de implementación del piloto

**Equipo Atlas | TI2006B | Corte técnico del 23 de noviembre de 2026**

Para seguir el piloto en las aplicaciones, abre [Flujo en Databricks y Power BI](FLUJO_EN_LAS_HERRAMIENTAS.md).

La [investigación de grafos y anomalías](INVESTIGACION_GRAFO_IQR_FEMSA.md) documenta los artículos, los métodos probados y los resultados del corte académico posterior. Incluye el acceso al explorador interactivo y a la extensión SQL.

El piloto transforma el Excel del reto en un conjunto de asientos que Auditoría puede revisar. En esta primera implementación, cada evaluación tiene un resultado. Las coincidencias conservan las líneas que las explican y los casos que quedaron sin evaluar registran el motivo. El despliegue previsto utiliza Databricks para preparar los datos y Power BI para guiar la revisión.

## 1. Qué se construyó

| Archivo | Para qué sirve |
| --- | --- |
| [Arquitectura y controles](ARQUITECTURA_Y_CONTROLES.md) | Define qué guarda cada capa, quién usa cada dato, cómo se gobiernan las reglas y cómo se comprueba la solución. |
| [Configuración de reglas](reglas_piloto.json) | Reúne las familias de cuentas y las combinaciones R01 a R05. La versión `0.1.0-piloto` aplica a la muestra académica. |
| [Carga y ejecución](ejecutar_piloto.py) y [SQL local](capas_locales.sql) | Reutilizan la preparación de la Etapa 2 y construyen las salidas de evaluación, motivos, asientos y líneas. |
| [Evidencia agregada](resumen_piloto.json) | Guarda los resultados del lote con la huella del insumo, la configuración aplicada y el SQL ejecutado. |
| [Prueba SQL para Databricks](databricks_piloto.sql) | Prueba la lógica con doce asientos inventados, versiones de reglas por fecha y ejemplos de FAR, fuera de FAR, mixto y desconocido. |
| [Prototipo interactivo](../femsa-prototipo-auditoria.html) | Permite abrir el recorrido de Auditoría de rubro a asiento con datos ficticios. |

## 2. Cómo se ejecuta cada parte y por qué

1. **Conservar la entrada.** Abrir el Excel en modo lectura y registrar su huella SHA-256. Esta huella permite comprobar si dos corridas usaron exactamente el mismo archivo. El libro de entrada conserva sus hojas y su información original.
2. **Preparar las líneas.** Normalizar fechas, monedas, lados e importes. Unir las líneas con los catálogos mediante sus llaves y verificar que el cruce conserve el número de filas. El asiento se identifica con sociedad, ejercicio y documento. En esta muestra, `txtBatchNo` distingue la línea. Si hay claves incompletas o repetidas, la corrida se detiene con un mensaje verificable.
3. **Calificar el asiento.** Comprobar que tenga detalle suficiente, que se pueda conciliar en su moneda local y que el signo concuerde con el lado contable. Un saldo incompatible deja al asiento dentro de la población y bloquea su evaluación de reglas. El piloto usa saldo local igual a cero. Auditoría confirmará la tolerancia y la conciliación con la balanza en el siguiente entorno.
4. **Buscar combinaciones definidas.** Aplicar el catálogo de familias y comparar los lados del mismo asiento. Cada coincidencia guarda la regla, las dos líneas que la activaron y su referencia a las filas del Excel. Si el asiento tiene varias líneas, la coincidencia es una relación candidata y se conserva el detalle para revisión.
5. **Separar coincidencias de cobertura.** Cada asiento genera un resultado por regla. `COINCIDENCIA` indica que se encontró el patrón. `SIN_COINCIDENCIA` se usa cuando hay información suficiente y el patrón no aparece. `NO_EVALUABLE` explica qué dato o control faltó. Un asiento sin coincidencia en una regla puede coincidir en otra. Si faltan rubros, una coincidencia comprobable sigue visible y las evaluaciones pendientes se reportan aparte.
6. **Guardar evidencia.** Registrar solo resultados agregados en el JSON. Las tablas de detalle existen en memoria durante la ejecución local. Registrar huellas del insumo, de las reglas y del SQL ayuda a reproducir el corte. Las conclusiones de Auditoría tienen su propio registro en la arquitectura de destino.

## 3. Resultado y controles de la primera corrida

La entrada y la preparación reconciliaron **200,000 líneas**. Los **84,893 asientos** del piloto produjeron 424,465 evaluaciones, una por cada una de las cinco reglas. En 56,684 asientos se pudieron aplicar las cinco reglas. Los 28,209 restantes quedaron pendientes porque al menos una de sus líneas tenía un rubro que la configuración piloto todavía no clasifica. La cobertura completa del corte fue **66.77%**.

| Regla | Coincidencias candidatas | Sin coincidencia | No evaluables |
| --- | ---: | ---: | ---: |
| R01 · Efectivo e ingresos | 547 | 56,137 | 28,209 |
| R02 · Efectivo y gastos | 3,194 | 53,490 | 28,209 |
| R03 · Activos y gastos | 596 | 56,088 | 28,209 |
| R04 · Pasivos o provisiones e ingresos | 58 | 56,626 | 28,209 |
| R05 · Activos y provisiones | 54 | 56,630 | 28,209 |

Hubo 4,449 asientos candidatos distintos. Empezaría la revisión de ejemplos por R02, que concentró más casos en este corte. En paralelo, validaría cómo clasificar «Otros activos» y «Costo», que explican los rubros fuera del mapeo en la muestra. Se mantuvo el porcentaje fuera de FAR como no disponible, ya que el archivo no permite acreditar ese origen.

Además del corte, la prueba local con cinco asientos ficticios comprobó que se conservan dos documentos iguales en sociedades distintas, se distingue un par del mismo lado contable, el saldo sin conciliar entra como pendiente y una coincidencia multilínea conserva la evidencia aunque el resto del asiento quede parcialmente evaluado.

## 4. Repetir la corrida en Windows

Abre el repositorio en VS Code y ejecuta desde la raíz. Usa la ruta donde guardaste el libro académico autorizado.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\etapa-2\implementacion\ejecutar_piloto.py "data\raw\AnalisisDeRegistros_Datos.xlsx" --salida "data\resumen_piloto_local.json"
```

En otra computadora se puede usar Python 3.11 o superior con `openpyxl` y pasar la ruta completa del libro. El parámetro `--salida` guarda el resumen en un archivo JSON. Si se omite, el programa muestra el resumen en la terminal. Para comparar dos lotes, guardar cada resultado con un nombre distinto y contrastar las huellas, las poblaciones y el resultado de cada regla.

## 5. Conectar el tablero cuando esté disponible Power BI

1. **Primera comprobación.** Power BI Desktop puede importar el JSON agregado para revisar tarjetas de población, cobertura y coincidencias por regla. Usar la tabla `poblacion` para cifras globales y expandir `estados_por_regla` para una tabla por regla. En la vista por regla, calcular evaluados como coincidencias más casos sin coincidencia. En el resumen global, usar el número de asientos con cobertura completa. Mantener el detalle fuera de este archivo de evidencia.
2. **Prueba con Databricks.** Iniciar sesión en el workspace autorizado, abrir SQL Editor y ejecutar la [consulta ficticia](databricks_piloto.sql) completa con un SQL Warehouse disponible. Comparar con los conteos esperados del encabezado. Después, confirmar el catálogo y esquema para publicar vistas de consumo propias del piloto.
3. **Modelo para el tablero.** Usar una vista con una fila por asiento y relacionarla de uno a muchos con evaluaciones, motivos y líneas. Filtrar por la sociedad y el periodo del asiento. Calcular los totales por asiento desde su vista única y los porcentajes por regla desde evaluaciones. Si una persona abre un motivo, mantener la navegación al asiento entero para que pueda revisar los demás movimientos.
4. **Prueba de uso.** Frente al mismo grupo de casos, pedir al auditor que localice un patrón, abra las líneas y documente qué haría. Medir el tiempo hasta el primer dictamen, cuántos avisos fueron útiles y qué casos se encontraron al revisar una muestra sin aviso. Esta comprobación determina si la solución reduce trabajo y mantiene la calidad de la revisión.

[Conectar Power BI a Databricks](https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop) · [Abrir el detalle desde el reporte](https://learn.microsoft.com/power-bi/guidance/report-drillthrough)

## 6. Registro de avance y dependencias

| Movimiento | Resultado o evidencia | Punto de cierre |
| --- | --- | --- |
| Arquitectura de destino | Capas bronce, plata y oro con accesos y pruebas de aceptación definidos. | Confirmar catálogo, esquema, permisos y enlace Power BI con un usuario lector. |
| Corrida local | Los conteos y causas de evaluación quedaron registrados en la evidencia agregada. | Comparar los conteos en una extracción autorizada y conciliada con balanza. |
| Consulta de aceptación | Sintaxis de Databricks comprobada con SQLGlot y consulta traducida ejecutada en DuckDB con datos ficticios. | Ejecutar en el SQL Warehouse y verificar los 60 resultados esperados. |
| Control remoto | El workspace de Databricks mostró la pantalla de inicio de sesión. Power BI Desktop no apareció entre las aplicaciones instaladas consultadas. | Sesión autorizada para el ensayo de Databricks y Power BI Desktop disponible para verificar el reporte. |
| FAR, R06 y R07 | FAR sigue sin origen verificable en esta extracción. Los dos flujos requieren enlaces a otros documentos. | Obtener ejemplos, referencias de SAP y confirmación de Auditoría. |
| Validación de utilidad | El prototipo permite practicar la navegación desde un rubro hasta el asiento. | Medir tiempo y utilidad de los avisos con quien revisa los movimientos. |
