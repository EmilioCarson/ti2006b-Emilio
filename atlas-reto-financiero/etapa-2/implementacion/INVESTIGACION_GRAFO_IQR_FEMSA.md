# FEMSA · Investigación y piloto de grafo contable y anomalías

**Equipo Atlas | TI2006B | 24 de noviembre de 2026**

La solución propuesta permite responder tres preguntas por separado. ¿Qué cuentas coincidieron en el mismo asiento? ¿Qué tan habitual es esa combinación? ¿Qué tan alto es el importe frente a asientos comparables? Auditoría puede usar esas respuestas para seleccionar casos y volver al asiento completo para valorar su soporte.

[Abrir el explorador de relaciones](grafo_femsa.html) · [SQL de Databricks](Databricks/grafo_iqr_piloto.sql) · [Datos agregados para Power BI](grafo_femsa_powerbi.csv)

## 1. De los artículos al piloto

| Referencia | Idea que aporta | Adaptación para el reto |
| --- | --- | --- |
| Guo, Yu y Wilkin (2022), *Accounting Graph Topology* | Representar relaciones dentro y entre asientos usando la estructura de partida doble. Los autores ilustran el método con un caso. | Construir el grafo cuenta–asiento que conserva los lados contables. En el explorador agrupar las coincidencias por familias y contar asientos distintos. [Artículo y DOI](https://research.monash.edu/en/publications/a-picture-is-worth-a-thousand-journal-entries-accounting-graph-to/) |
| Schreyer et al. (2019), *Detection of Accounting Anomalies in the Latent Space* | Distinguir un atributo raro por sí solo de una combinación rara dentro de un contexto contable. El artículo usa autoencoders y anomalías inyectadas. | Medir con conteos qué tan frecuente es la contraparte histórica dentro de la misma sociedad, moneda y familia de cargo. Esta adaptación usa una estadística transparente. [Publicación original](https://arxiv.org/abs/1908.00734) |
| NIST, *What are outliers in the data?* | Usar cuartiles y límites basados en el rango intercuartílico para localizar observaciones extremas. | Estimar los cuartiles con un periodo anterior para cada grupo comparable y probar los límites superiores de 1.5 y 3 veces el IQR. [Método y ejemplos del NIST](https://itl.nist.gov/div898/handbook/prc/section1/prc16.htm) |
| Li et al., *ECOD* | Estimar cuán raro es un valor usando las colas de distribuciones empíricas. El método original combina señales de varias variables. | Implementar una sola cola empírica del importe por grupo. Comparar cuántos casos aporta y cuántos comparte con el IQR. [Publicación original](https://arxiv.org/abs/2201.00382) |
| Huang et al., *Connecting the Dots* | Usar redes neuronales de grafos para aprender representaciones de asientos y buscar casos atípicos. | Alternativa de investigación para una etapa posterior, con histórico suficiente, ejemplos revisados y una prueba de mejora frente a los métodos transparentes. [Texto de los autores](https://www.efk.admin.ch/wp-content/uploads/publikationen/fachtexte/20260210_connecting-the-dots_graph-neural-networks-for-auditing-accounting-journal-entries.pdf) |

Esta formulación nos permite explicar en la defensa qué idea tomamos de cada fuente, qué versión adaptamos y qué evaluamos con la muestra académica. Los límites y tamaños de muestra que aparecen abajo son parámetros del piloto.

## 2. Qué representa el grafo

**Vista de evidencia.** Un nodo puede ser un asiento o una cuenta. El vínculo identifica la participación de una cuenta en el asiento, con su lado contable. La línea de origen se conserva en la capa de detalle. La clave de trabajo de esta base es sociedad + ejercicio + documento, con la posición para cada línea. Un mismo número de documento puede existir en otras sociedades.

**Vista de exploración.** En el tablero, cada vínculo une una familia del Debe con una del Haber que aparecen en el mismo asiento. El grosor equivale a la cantidad de asientos distintos con ese vínculo. Al elegirlo se ven los prefijos más frecuentes por lado y sus conteos. Así se puede buscar, por ejemplo, en qué relaciones aparece `A-101` y cuántos asientos respaldan la observación. Un asiento con varias líneas admite más de una contraparte candidata. En el grafo los importes se conservan como contexto del asiento y el conteo general se calcula con asientos distintos.

**Ejemplo ficticio.** Un cargo de 24,000 a Gastos puede convivir con un abono de 20,000 a Efectivo y otro de 4,000 a Proveedores. La vista muestra dos relaciones candidatas. Cuando alguien abre el asiento debe poder ver las tres líneas y, si existe, la referencia autorizada que aclara la relación. Un vínculo indica coocurrencia contable en lados opuestos. La interpretación del movimiento se apoya en el detalle y los soportes. [Guo, Yu y Wilkin, topología contable](https://research.monash.edu/en/publications/a-picture-is-worth-a-thousand-journal-entries-accounting-graph-to/)

## 3. Cómo puntúa el piloto

### IQR superior

Para comparar montos, usar asientos conciliados en una moneda y tomar la suma del Debe, una vez por asiento y relación. El piloto estima el historial de enero a agosto de 2026 y evalúa septiembre. Compara dentro de la misma sociedad, moneda y par ordenado de familias. Si una familia aparece en el otro lado contable, se trata como una relación diferente. La versión por cuenta objetivo podría usar el importe de sus líneas, con una definición acordada con Auditoría.

Si el grupo aporta al menos **30 asientos históricos**, calcular `IQR = Q3 − Q1`. Se marca un monto cuando supera `Q3 + 1.5 × IQR` y se conserva el umbral `Q3 + 3 × IQR` para evaluar una cola más estricta. Si el grupo tiene pocos asientos o `Q1 = Q3`, la evaluación queda sin umbral IQR. Para comprobar el efecto de la asimetría, el piloto local repite el cálculo sobre `log(1 + importe)` y registra esa señal en una columna aparte. [Cuartiles en Databricks](https://docs.databricks.com/aws/en/sql/language-manual/functions/percentile) · [Medidas de dispersión del NIST](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm)

**Ejemplo ficticio.** Si Q1 es 8,000 y Q3 es 12,000, el IQR vale 4,000. El primer límite es 18,000. Un asiento de 24,000 queda marcado para revisar su contexto.

### Cola empírica de importe

Ordenar los importes históricos de la misma cohorte y contar cuántos son tan altos como el actual. El piloto usa `(1 + cantidad de importes históricos ≥ importe actual) ÷ (n + 1)`. Marca casos con resultado **≤1%** cuando hay **al menos 100** asientos en la cohorte. Los empates cuentan como iguales. El resultado describe la posición del importe frente al historial observado. Una prueba de cambio de distribución requiere revisar la composición y el periodo. [Li et al., ECOD](https://arxiv.org/abs/2201.00382)

### Relación nueva o rara

Para cada cargo A y abono B, calcular `asientos históricos con A y B ÷ asientos históricos comparables con el cargo A` dentro de la misma sociedad y moneda. Si no aparece A–B en el historial, el piloto marca una relación nueva cuando hay al menos 30 asientos comparables del cargo A. Si A–B ya apareció, se marca rara cuando su frecuencia es positiva y no supera 1%, con al menos 100 casos de A. «Nueva» equivale a primera observación en ese corte histórico. Se revisa si hubo un alta de catálogo, cambio de proceso o cobertura incompleta antes de interpretar el caso. [Schreyer et al., anomalías de relaciones contables](https://arxiv.org/abs/1908.00734)

### Señales de negocio

R01–R05 siguen identificando combinaciones que el socio propuso revisar. Un vínculo sin regla puede mostrar un patrón que valga la pena discutir. Para FAR se necesita un identificador de proceso o una combinación validada de campos de SAP. Mantener la categoría «Sin confirmar» mientras no se cuente con esa referencia. Los ejemplos del socio, como efectivo y anticipos, se deben revisar con sus excepciones y documentos de soporte. [Referencia profesional sobre la revisión de asientos](https://pcaobus.org/resources/staff-publications/audit-focus/audit-focus-journal-entries)

## 4. Qué implementaría después

| Prioridad | En qué consiste | Qué permite comprobar |
| --- | --- | --- |
| 1 · Alcance y evidencia | Confirmar el universo de líneas con fuente o balanza. Ajustar familias, prefijos y excepciones por sociedad. Conservar una llave de asiento y sus líneas. | Que el resultado cubre el universo acordado y permite revisar el documento que sostiene cada aviso. |
| 2 · Tablero de revisión | Cargar las salidas Oro en Power BI. En la primera página usar matriz de Debe/Haber y lista de casos. Agregar la vista de grafo si la organización aprueba un visual como Deneb. | Pasar de la relación agregada al asiento y comparar los motivos, horarios y montos. [Deneb y Vega](https://deneb.guide/) |
| 3 · Aumentar el alcance | Incorporar tipo de documento, repetición por periodo y comparación de tasas con su denominador. Agregar la prueba de FAR al obtener referencias autorizadas. | Distinguir un aumento real de un cambio de volumen, de catálogo o de estacionalidad. |
| 4 · Comparar métodos | Probar MAD o una línea base multivariable cuando el equipo ya tenga casos revisados. Reservar grafos avanzados para preguntas como patrones de varias cuentas a través de varios asientos. | Medir beneficio incremental frente a métodos que Auditoría ya puede interpretar. [GraphFrames en Databricks](https://docs.databricks.com/aws/en/integrations/graphframes/) · [NIST sobre MAD](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm) |

Las vistas Oro tienen granos distintos. La membresía almacena cuenta y lado por asiento. Los vínculos almacenan un asiento por par de familias. Las señales conservan versión, referencia temporal, soporte de historial y motivo. El resumen usa asientos distintos. El reporte debe poder mostrar el corte y el universo que cubrió cada método. El CSV entregado contiene relaciones agregadas para explorar la primera vista de Power BI.

## 5. Cómo demostrar valor con Auditoría

Comparar **reglas solas**, **reglas con señales de monto** y **reglas con monto y rareza de la relación** en el mismo corte posterior. Para cada alternativa, usar el mismo número de casos a revisar y definir el orden antes de ver los dictámenes. Si un asiento aparece varias veces, conservar sus razones y revisarlo una sola vez. Tomar también una muestra entre los casos sin alerta y los grupos sin historial para evaluar omisiones y cobertura.

Registrar la decisión del auditor, la evidencia solicitada y cuánto tardó en llegar a ella. Reportar cuántos casos fueron útiles, cuántos fueron nuevos frente a la selección por reglas, el tiempo mediano de revisión y qué parte de la población se pudo evaluar. Si hay una muestra etiquetada y representativa se podrán estimar indicadores de desempeño con sus denominadores. [PCAOB sobre completitud y evidencia](https://pcaobus.org/resources/staff-publications/audit-focus/audit-focus-journal-entries)

## 6. Resultados observados y lectura

La base académica contiene 200,000 líneas y 84,893 asientos. En septiembre de 2026 quedaron **10,033 asientos** y **23,376 líneas**. De estos, **7,725 asientos** aportaron al menos un par visible entre familias distintas. Los **2,308 restantes** quedaron fuera de esa vista por la combinación de familias disponible o por condiciones de evaluación. La vista incluye pares de R01–R05 y pares descriptivos fuera de esas reglas.

| Señal | Asientos marcados | Base de evaluación |
| --- | ---: | --- |
| IQR de 1.5 en escala original | 549 | 7,708 asientos con al menos una cohorte comparable |
| IQR de 3 en escala original | 224 | 7,708 asientos con al menos una cohorte comparable |
| IQR de 1.5 sobre `log(1 + importe)` | 58 | Mismas condiciones de soporte, con montos transformados |
| Cola empírica superior de 1% | 85 | 7,677 asientos con el soporte mínimo del método |
| Relación nueva en la referencia | 1 | Asientos del cargo con referencia suficiente por sociedad y moneda |
| Relación históricamente rara | 2 | Asientos del cargo con al menos 100 comparables históricos |

Los conteos anteriores son de **asientos distintos por señal**. Los 85 casos de cola empírica coincidieron también con IQR de 1.5 en al menos la misma relación. Esto permite ensayar una primera lista de revisión corta, conservando el resto para una muestra comparativa. La diferencia entre 549, 224 y 58 muestra cuánto cambia la carga al modificar la regla de detección. Auditoría puede valorar cuál aporta casos útiles con una capacidad de revisión fija.

La relación nueva fue **Pasivos al Debe / Ingresos al Haber**, que corresponde a R04. Las dos observaciones de una relación rara correspondieron a **Activos al Debe / Provisiones al Haber**, de R05. Ambos patrones quedaron sin un IQR comparable por el tamaño de sus cohortes. Este es un ejemplo de por qué vale la pena conservar señales de relación y de importe por separado. El explorador muestra **3,310 asientos multilínea** entre los que aportaron pares. Esto justifica que el tablero muestre relaciones candidatas y consulte las líneas completas para interpretarlas.

## 7. Reproducir y revisar

El [programa de análisis](analizar_grafo_iqr.py) utiliza el mismo Excel académico y el mismo mapeo base del piloto previo. Conserva los registros detallados en memoria y escribe solo resultados agregados en los archivos del explorador y Power BI. El código permite cambiar las fechas de referencia y evaluación. El notebook de auditoría debe ejecutarse antes de correr el SQL de grafos en su misma sesión de Databricks.

```powershell
$libroGrafo = Get-ChildItem -LiteralPath 'tmp/femsa_material' -Recurse -File -Filter 'AnalisisDeRegistros_Datos.xlsx' | Select-Object -First 1
$pythonGrafo = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $pythonGrafo .\output\etapa-2\implementacion\analizar_grafo_iqr.py $libroGrafo.FullName
```
