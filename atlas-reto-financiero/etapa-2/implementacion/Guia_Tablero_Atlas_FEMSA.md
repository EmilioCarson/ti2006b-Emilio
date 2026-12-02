# Tablero de auditoría de registros contables

Equipo Atlas · Reto financiero FEMSA · TI2006B

Muestra académica de enero a septiembre de 2026. Ventana de revisión de septiembre de 2026.

## Qué decisión facilita

El tablero ayuda al auditor a decidir qué asientos revisar primero y qué evidencia pedir. FEMSA explicó que ya relacionaba cuentas a mano, pero el volumen complicaba repetir ese trabajo. El tablero automatiza la búsqueda de cuentas que aparecen juntas, agrupa los resultados por rubro y prefijo y lleva al detalle del asiento. Por ejemplo, el prefijo A-101 permite concentrar la revisión en los registros asociados al efectivo, según el ejemplo que dio el socio. La revisión culmina al contrastar la combinación de cuentas con el propósito del asiento y revisar su soporte o autorización.

El socio también señaló que espera que la mayor parte de ciertos registros provenga de FAR. Para probarlo en otro corte hace falta un campo de origen, o una combinación de campos que Auditoría valide, y un universo de cuentas objetivo. La muestra conserva el origen como **sin confirmar**. Así queda visible qué información se requiere antes de reportar un porcentaje FAR o fuera de FAR.

## Del Excel al tablero

| Paso | Qué hicimos | Para qué sirve |
| --- | --- | --- |
| 1. Recibir los datos | Usamos las hojas de registros y de catálogo del Excel académico y cargamos el corte a un volumen de Databricks. | Conservar una referencia de origen y entender a qué rubro pertenece cada cuenta. |
| 2. Preparar los registros | Estandarizamos fechas, moneda, lado contable y claves. Identificamos un asiento por sociedad, ejercicio y documento, y distinguimos sus renglones por posición. Revisamos saldo, familias faltantes y condiciones para evaluar. | Un documento puede repetir su número en otra sociedad. Mantener la clave completa evita mezclar operaciones. |
| 3. Guardar los resultados | Databricks generó tablas Delta en `workspace.femsa_atlas`, con el prefijo `atlas_sep2026_`. `lineas` guarda un renglón contable, `asientos` un asiento, `evaluaciones` un resultado por asiento y regla, `senales` un resultado por asiento y par y `cola_revision` un candidato por asiento. | Cada tabla conserva su propio nivel de detalle. Así se puede sumar líneas o contar asientos según la pregunta. |
| 4. Revisar las dimensiones | En el servidor están las vistas de fecha contable, sociedad y cuenta observada. El lote devuelve 239 fechas presentes, 4 sociedades y 44 cuentas observadas. El catálogo original y la cuenta efectivamente usada en este corte tienen alcances distintos. | Fecha y sociedad permiten filtrar el corte. Cuenta permite pasar de un identificador a un prefijo y a una familia. Campos como descripción de transacción o responsable de SAP requieren el catálogo autorizado. |
| 5. Alimentar Power BI | El proyecto de entrega importa los CSV obtenidos del mismo lote del SQL Warehouse. Power Query abre los archivos, promueve encabezados, selecciona columnas, asigna tipos y convierte textos nulos de la exportación donde aplica. Se preparó un proyecto alterno con el conector nativo de Databricks en modo Import. | El archivo de presentación puede mostrar el corte ya cargado. El proyecto con conector se diseñó para actualizar desde el Warehouse después de autenticar la cuenta. |
| 6. Conectar el modelo | `Asientos` es la llave común hacia `Lineas`, `Evaluaciones`, la cola y las contrapartes de detalle. `Relaciones` y `Senales` tienen filtros propios porque su unidad es el par de familias. Las tarjetas usan DAX para contar cada asiento una sola vez cuando corresponde. | Al abrir un caso se recuperan sus líneas y los resultados de las reglas. Contar asientos por separado evita confundir enlaces, motivos y personas a revisar. |
| 7. Validar resultados | Comparamos los recuentos del SQL Warehouse con las importaciones. Verificamos 200,000 líneas, 84,893 asientos y 424,465 evaluaciones en la muestra, y 23,376 líneas y 10,033 asientos en septiembre. | Permite explicar cualquier diferencia entre la vista general, que usa la muestra completa, y la cola, el grafo y las señales, que se enfocan en septiembre. |

La consulta de servidor usa el SQL Warehouse de Databricks, su hostname y su HTTP Path, catálogo `workspace` y esquema `femsa_atlas`. En Power BI, **Inicio → Transformar datos → Editor avanzado** muestra la consulta M de cada tabla. Los pasos «Columnas seleccionadas», «Tipo cambiado» y «Filas filtradas» cumplen funciones parecidas a `SELECT`, `CAST` y `WHERE` en SQL. [Conector oficial de Databricks](https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop)

En el proyecto llamamos **Bronce** a los datos tal como se recibieron, **Plata** a los registros con campos consistentes y controles de calidad, y **Oro** a las tablas con las que contamos asientos y explicamos avisos. Si alguien cuestiona un dato del tablero, se sigue la clave del asiento hacia sus líneas y desde ahí al registro de origen. En otro negocio se podría cambiar el catálogo, las cuentas objetivo y los parámetros manteniendo el mismo recorrido de revisión.

## Cómo navegar la historia

1. **Panorama.** Consulta el universo completo y filtra una sociedad. Las tarjetas indican volumen, cobertura y avisos. Hubo 56,684 asientos con las cinco reglas evaluables, equivalentes al 66.8 %. En 28,209 faltó información para al menos una regla. La regla R02, efectivo y gastos, registró 3,194 coincidencias en todo el periodo. Un mismo asiento puede coincidir con varias reglas.
2. **Prioridades de septiembre.** La cola contiene 1,032 candidatos distintos, 235 con prioridad propuesta alta y 797 para revisión. Se incorporaron 490 asientos con alguna coincidencia contable, 567 con IQR de 1.5, 86 en la cola empírica del 1 % y 3 con relación nueva o poco frecuente. Las señales se traslapan. La lista reúne cada asiento una sola vez y conserva sus motivos.
3. **Casos y motivos.** Consulta el resultado de las cinco reglas por asiento. Las combinaciones del piloto son R01 efectivo e ingresos, R02 efectivo y gastos, R03 activos y gastos, R04 pasivos o provisiones e ingresos y R05 activos y provisiones. Cada combinación evalúa la presencia de las familias en lados contables opuestos. Los estados distinguen una coincidencia, una evaluación sin coincidencia y falta de datos para evaluar.
4. **Contrapartes.** Filtra por sociedad, prioridad o moneda y selecciona el prefijo del abono. En la cola de septiembre, A-101 aparece en 424 asientos distintos del piloto. Al filtrar la sociedad 1505 quedan 183. Selecciona un asiento y abre su evidencia.
5. **Red de cuentas.** Escoge sociedad, moneda y familias. El diagrama destaca hasta doce vínculos frecuentes. La tabla muestra los conteos exactos por sociedad y moneda y permite consultar relaciones adicionales. Por ejemplo, para 1505 en MXN, Activo al Debe y Pasivo al Haber coincidieron en 1,371 asientos en septiembre y 10,609 en el historial. Las ventanas tienen duraciones distintas. Para comparar intensidad entre periodos, usa una tasa y explicita su denominador.
6. **Señales de monto.** Elige una moneda y un resultado IQR. La tabla muestra el importe, el número de asientos comparables y los dos límites. Cuando se repite un asiento en varias filas, cada fila explica una combinación de cuentas diferente. Los indicadores cuentan asientos distintos.
7. **Detalle del asiento.** Desde Prioridades, Casos o Contrapartes, elige un asiento y usa **Ver asiento** o el menú de obtención de detalles. En Power BI Desktop, usa **Ctrl + clic** sobre un botón de navegación. En el detalle se pueden revisar cargos, abonos, cuenta, saldo y motivo de la regla. Para cierre de auditoría, se contrasta el registro con el comprobante y la autorización del proceso.

Para reproducir la comparación en SQL desde Databricks:

```sql
SELECT COUNT(*) AS filas, COUNT(DISTINCT asiento_id) AS asientos
FROM workspace.femsa_atlas.atlas_sep2026_cola_revision;
```

Ambas columnas deben devolver 1,032 para este lote. La suma de la tabla de la red representa participaciones en vínculos, ya que el mismo asiento puede aportar varios pares.

### Cómo leer los indicadores principales

| Indicador | Cómo se obtiene | Decisión que apoya |
| --- | --- | --- |
| Cobertura completa | Asientos con las cinco reglas evaluables ÷ total de asientos de la selección. | Si es baja, revisar qué campos faltan antes de interpretar cuántas alertas aparecen. |
| Asientos con aviso | Asientos distintos con al menos una coincidencia en R01–R05. | Dimensionar cuántos expedientes produjo la revisión por reglas. |
| Asientos por prefijo | Conteo distinto de claves de asiento para el prefijo del abono seleccionado. | Revisar en bloque las cuentas del mismo rubro y abrir después los casos de interés. |
| Prioridad alta | Conteo de asientos de la cola con clasificación propuesta prioritaria. | Ordenar la primera tanda de revisión y registrar qué alertas resultaron útiles. |

## Cómo implementamos el grafo

Se usó el principio de partida doble del artículo de Guo, Yu y Wilkin para representar relaciones dentro de los asientos. En Databricks agrupamos primero las líneas por asiento, cuenta y lado. Después unimos las cuentas del Debe con las del Haber dentro de la misma clave de asiento. Convertimos cada cuenta en una familia contable y contamos asientos distintos por par, sociedad y moneda. Power BI dibuja la red a partir de esos conteos y actualiza la selección cuando cambian los filtros.

Si un asiento tiene un cargo a Gastos y abonos en Efectivo y Proveedores, el grafo enseña dos vínculos que el auditor puede investigar. El grosor indica frecuencia y no reparte el importe entre vínculos. Para decidir si el registro tiene sentido financiero se revisan todos los renglones. [Guo, Yu y Wilkin (2022), topología contable](https://doi.org/10.2308/ISYS-2021-003)

## Cómo implementamos IQR y rareza

**Importe atípico.** Comparamos el importe del Debe de cada asiento balanceado de septiembre contra asientos de enero a agosto con la misma sociedad, moneda y familias en los mismos lados. Con al menos 30 comparables y un IQR positivo, calculamos el cuartil bajo (Q1) y el alto (Q3). El rango intercuartílico es `IQR = Q3 − Q1`. Los límites superiores son `Q3 + 1.5 × IQR` y `Q3 + 3 × IQR`. Con Q1 de 8,000 y Q3 de 12,000, el primer límite queda en 18,000 y el segundo en 24,000. Estos umbrales ayudan a elegir expedientes que ameritan revisión. [NIST, cuartiles y límites](https://itl.nist.gov/div898/handbook/prc/section1/prc16.htm)

**Cola empírica.** Medimos qué parte de los importes históricos es igual o superior al actual. La fórmula del piloto es `(1 + número de importes históricos iguales o superiores) ÷ (n + 1)`. La marca requiere al menos 100 comparables y un resultado de 1 % o menos. Esta adaptación usa una sola distribución de importes por grupo. [Li y colaboradores, método ECOD](https://arxiv.org/abs/2201.00382)

**Relación nueva o poco frecuente.** Supongamos que una sociedad registró 1,000 asientos con determinado cargo, y solo 5 también incluían cierto abono. Su frecuencia histórica para ese cargo y moneda es 0.5 %. El piloto marca una relación nueva con 30 comparables como mínimo y cero apariciones en la base. Marca una relación poco frecuente con 100 comparables como mínimo y una frecuencia positiva de hasta 1 %. Así se pueden detectar combinaciones poco habituales incluso cuando el importe por sí solo parece normal. [Schreyer y colaboradores, anomalías contables por contexto](https://arxiv.org/abs/1908.00734)

**Resultado del corte.** Se observaron 9,980 vínculos de asiento y par de familias, distribuidos en 53 combinaciones por sociedad y moneda. Hubo 7,979 asientos con al menos un IQR calculable, 567 superaron el límite de 1.5 IQR, 230 superaron el de 3 y 86 se ubicaron en la cola empírica. Los 230 ya están incluidos en los 567. La prioridad alta se propone cuando una relación supera 3 IQR o cuando una regla contable coincide con una señal de monto o relación. Las señales son razones para abrir un expediente. El dictamen corresponde a quien revise el contexto y los soportes.

## Alcance de la entrega

El tablero de Power BI Desktop contiene el corte académico verificado. Las vistas de servidor se pueden consultar con acceso a Databricks. La variante con conector nativo requiere autenticación OAuth en Power Query para verificar su actualización. La liga de entrega se obtiene al publicar en un espacio institucional de Power BI Service y compartir el reporte con acceso de lectura. [Publicación desde Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-upload-desktop-files)
