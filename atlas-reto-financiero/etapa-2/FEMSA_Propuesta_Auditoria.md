# FEMSA · Propuesta de monitoreo de registros contables

**Equipo Atlas | TI2006B | Propuesta para las dos etapas restantes**

## 1. La decisión que queremos facilitar

Un auditor debería poder entrar al tablero y resolver tres cosas en orden. Primero, ubicar qué cuentas concentran los movimientos que se salen del flujo esperado. Después, elegir qué asientos vale la pena abrir por su monto, su repetición o la combinación de cuentas. Por último, encontrar las líneas y el soporte necesarios para explicar el asiento, solicitar información o escalarlo. El objetivo del reto es enfocar la revisión de posibles desviaciones en el registro contable, especialmente en su reconocimiento en el periodo que corresponde y en el flujo que siguió la operación.

La propuesta inicia con un periodo, una sociedad y una cuenta objetivo seleccionados junto con Auditoría. El mismo diseño se puede trasladar a otra sociedad o negocio al cambiar la configuración de cuentas y reglas que le corresponde. La auditoría decide si cada caso está justificado, si requiere soporte o si amerita seguimiento.

## 2. Qué significa FAR y por qué importa

La presentación de arranque define **FAR como «Facturas pendientes de aplicar»**. La ficha de entendimiento la llama «Facturas Pendientes por Pagar». Usamos el término de la presentación porque ahí explican el proceso completo y pedimos al socio que confirme el nombre operativo y la marca exacta que reconoce el flujo en SAP.

Según el ejemplo del socio, primero se aprueba una orden de compra. Cuando se registra la entrada del bien o servicio, SAP genera la FAR. Cuando llega la factura, se revisa y se compensa la FAR contra la cuenta por pagar al proveedor. El pago ocurre después. Piensa en la FAR como una cuenta puente entre la recepción y el registro de la factura del proveedor. Este flujo ayuda a reconocer la operación en el periodo que le corresponde aunque el pago quede para después.

Cuando el socio dice que la mayoría debería «venir de FAR», está describiendo lo que espera ver para la cuenta revisada en ese proceso. Si una operación se aparta de él, quiere saber **contra qué cuenta se registró y si esa relación tiene explicación**. Dio efectivo y anticipos a proveedores como ejemplos que le llamaron la atención. También dijo que algunas operaciones con partes relacionadas sí tenían lógica. El monto y la repetición fueron sus criterios de selección. La reunión no fijó un porcentaje objetivo, un umbral de dinero ni una exclusión universal.

El `Origen` que aparece en el catálogo de tipos de documento dice «Manual» o «Automático». Es otra característica del dato. El catálogo de cuentas trae el rubro `Proveedores - FAR`, que permite encontrar líneas relacionadas con esa cuenta. Para medir qué asientos realmente **provienen del flujo FAR** se necesita el campo o cruce que confirme Auditoría. Hasta entonces se pueden mostrar «con cuenta FAR en el asiento» y «sin cuenta FAR visible» como indicadores descriptivos, con el origen del flujo pendiente de validar.

## 3. Punto de partida verificado

| Evidencia del archivo académico | Qué significa para el piloto |
| --- | --- |
| 200,000 líneas y 84,893 asientos con la clave propuesta sociedad + ejercicio + documento | Una fila es un movimiento. El caso de revisión debe abrir el asiento entero. En la muestra `txtBatchNo` distinguió las líneas. Confirmar ambas claves para futuras extracciones de SAP. |
| Cuatro sociedades observadas. Fechas contables del 2 de enero al 30 de septiembre de 2026 | El tablero debe mostrar la población y el corte que realmente recibió. La fecha de captura se conserva para el detalle y las pruebas de corte. |
| 184,496 líneas sin los dos campos de unidad, equivalentes a 92.25% | Mantenerlas en la base como «unidad sin dato». Usar la sociedad como filtro de primera versión. Incorporar giro o unidad con un catálogo autorizado, incluyendo casos con asignación indeterminada. |
| 1,707 cuentas en el catálogo. Cinco pertenecen a `Proveedores - FAR`, con cero líneas de ese rubro entre los movimientos entregados | La muestra permite probar la lógica de presencia, pero no calcular un porcentaje de origen fuera de FAR. Para activar ese indicador hacen falta datos con ejemplos de ambos orígenes y la referencia de proceso autorizada. |
| Los prefijos en el archivo empiezan con una letra y tres dígitos, por ejemplo `A101` | Mostrar el formato `A-101` como en la sesión. Usar una tabla de equivalencias para relacionar códigos con rubros por cuenta y sociedad. Por ejemplo, `A101` agrupa varios subrubros de efectivo en el catálogo del reto. |
| 84,893 asientos cuadraron en moneda local. 2,544 presentan una diferencia de un centavo en MXN | Conservar ambas monedas. Antes de fijar tolerancias, reconciliar una extracción de SAP con su balanza independiente y documentar el redondeo acordado. |

La muestra del reto es sintética según el material del socio. Sus resultados sirven para probar la lógica y el uso del tablero. En el entorno corporativo, la cobertura dependerá de la integridad de cada extracción y de los datos disponibles para cada regla.

### Resultado de la primera corrida local

El perfil partió del Excel, mantuvo las 200,000 líneas y probó la coocurrencia de familias en lados contables opuestos. Obtuvo **4,449 asientos candidatos** con un mapeo exploratorio, sin exclusiones de negocio. Las coincidencias por regla fueron R01 **547**, R02 **3,194**, R03 **596**, R04 **58** y R05 **54**. Quedaron 36,797 líneas fuera de las seis familias piloto, principalmente en «Otros activos» y «Costo». Hace falta revisar qué rubros deberían entrar antes de estimar cobertura de la solución. Estos conteos son un punto de partida para seleccionar ejemplos y contrastarlos con Auditoría.

## 4. Reglas del piloto

| Regla | Primera forma de evaluarla |
| --- | --- |
| R01 · Efectivo o equivalentes e ingresos | Buscar ambos rubros en el mismo asiento, en lados contables opuestos. Pedir un ejemplo de venta de contado legítima para ensayar la excepción. |
| R02 · Efectivo o equivalentes y gastos | Abrir el asiento y revisar el proceso y los soportes cuando corresponda. Confirmar en qué operaciones esta relación es habitual. |
| R03 · Activos y gastos | Arrancar con el mapeo de clientes, inventarios y activos fijos. Cuando otro rubro sea ambiguo, dejar su alcance pendiente de clasificación. |
| R04 · Pasivos o provisiones e ingresos | Marcar la combinación según el mapeo vigente. Mantener visibles los documentos de reversa o reclasificación para que Auditoría evalúe su contexto. |
| R05 · Activos y provisiones | Mostrar la combinación y sus líneas de evidencia. Registrar las exclusiones que Auditoría apruebe con motivo y vigencia. |
| R06 · Activos e inversiones en proceso | Se puede ver la coincidencia de cuentas. Para revisar el flujo de capitalización hacen falta el vínculo al proyecto o al activo y la evidencia de aprobación. |
| R07 · FAR y cuentas por pagar | Se puede ver la coexistencia de cuentas. Para acreditar el flujo hacen falta las referencias para seguir la orden, la recepción, la factura o la compensación entre documentos según el proceso del socio. |

**Cómo aplicar las reglas sin perder el contexto.** Buscar primero asientos que contienen la cuenta elegida. Recuperar todas sus líneas y proponer como contrapartes las que están en el lado contrario al movimiento en revisión. Al encontrar varias contrapartes, mostrar el conjunto de cuentas y la relación como candidata. Si se dispone de una referencia contable suficiente, incorporar el enlace comprobado. Cuando falte el mapeo o un dato requerido, registrar la regla como no evaluable con su motivo.

**Cómo armar la fila de trabajo.** Un asiento tiene un caso para el alcance seleccionado y puede tener varios motivos. Mostrar el importe de las líneas objetivo en términos absolutos y en una moneda indicada. Para comparar el patrón entre sociedades, usar la conversión que defina el socio. Medir repetición con asientos distintos por sociedad, cuenta objetivo, rubro contraparte y periodo. Si una alerta aparece en dos rubros, puede contribuir a ambos grupos y cuenta una sola vez en el total general. Evitar sumar el importe de un mismo caso a cada rubro cuando la atribución sea ambigua.

**Cómo priorizar.** En la primera prueba, permitir ordenar por importe y por repetición y mostrar los dos valores. Un caso de monto alto puede merecer revisión aunque sea único. Muchos casos pequeños con el mismo patrón pueden merecer una revisión agrupada. Definir las bandas de prioridad después de que Auditoría revise ejemplos y diga cuántos casos puede atender. Un patrón aceptado queda documentado y se mantiene visible en la población y el historial.

## 5. Diseño del tablero para Auditoría Interna

| Vista | Qué mostraría | Decisión que facilita |
| --- | --- | --- |
| Panorama | Corte, filtros por sociedad y periodo contable, cuenta objetivo, asientos dentro del alcance, evaluados, con aviso y sin origen determinado. Después de validar el origen, comparar FAR, fuera de FAR, mixtos y sin dato. Mostrar tendencia por mes junto al número de asientos evaluados. | Distinguir un aumento real de una variación de volumen o un cambio de cobertura. |
| Rubros contraparte | Barras ordenadas por número de asientos distintos. Mostrar los principales prefijos y una opción para consultar el resto. Para cada rubro, mostrar sus cuentas, la tendencia y cuántos asientos aparecen también en otros rubros. | Pasar de un listado largo a patrones como «fuera de FAR y contra A-101 · Efectivo». |
| Casos para revisar | Una fila por asiento. Incluir monto de la cuenta objetivo, número de repeticiones del patrón, motivos, sociedad, fecha, estado y responsable si existe. Botón «Ver asiento». | Seleccionar el caso más relevante o revisar varios que siguen el mismo patrón. |
| Detalle del asiento | Todas las líneas con cuenta, cargo o abono, moneda, fecha, rubro y referencia a fuente. Resaltar la línea objetivo y las contrapartes candidatas. Mostrar qué regla, versión y dato generaron el aviso. | Revisar el contexto, solicitar soporte y registrar la decisión con evidencia. |

Usaría un reporte de Power BI con navegación de resumen a detalle. Primero pondría una barra de rubros junto a una lista de casos. Una matriz cuenta objetivo × rubro contraparte puede aportar cuando ya haya varias cuentas objetivo. Un diagrama de flujo sería secundario, porque comparar y localizar un caso concreto requiere menos esfuerzo con barras y tablas. [Navegación al detalle en Power BI](https://learn.microsoft.com/power-bi/guidance/report-drillthrough)

El estado de revisión debe registrarse en una bitácora aprobada con caso, responsable, fecha, decisión y referencia a soporte. El reporte muestra esos estados. Probar «Pendiente», «En revisión», «Justificado» y «Requiere seguimiento». Mantener la clasificación de la regla separada de la conclusión del auditor permite cambiar un criterio sin borrar decisiones anteriores. Para la demo, el HTML ilustra la experiencia y usa ejemplos inventados.

## 6. Métricas que valen para tomar decisiones

| Indicador | Fórmula y lectura |
| --- | --- |
| Cobertura | Asientos a los que se pudo aplicar cada regla correspondiente ÷ asientos dentro del alcance. Mostrar también cobertura por regla y motivo de falta de evaluación. |
| Participación fuera de FAR | Asientos confirmados fuera de FAR ÷ asientos con origen confirmado como FAR o fuera de FAR. Mostrar aparte mixtos y sin clasificar. Habilitar el indicador cuando exista una definición validada de origen. |
| Asientos con aviso | Asientos distintos con una o más reglas activadas ÷ asientos evaluados en el mismo alcance. Mostrar además el conteo. Si se incluye evaluación parcial, identificarla por separado. |
| Importe revisable | Suma de los importes absolutos de las líneas objetivo de los asientos del grupo, con deduplicación y moneda indicada. Expresa el volumen que conviene revisar. El daño económico requiere una conclusión separada. |
| Recurrencia | Cantidad de asientos distintos del patrón en el periodo, por sociedad, cuenta objetivo y rubro. Permite ver si el patrón se concentra o vuelve a ocurrir. |
| Tiempo de revisión | Mediana de minutos desde abrir el caso hasta registrar el primer dictamen, con el mismo conjunto de casos y comparado con el proceso manual. Completar con casos revisados por hora y porcentaje de alertas que el auditor consideró útiles. |

Cada porcentaje comparte los mismos filtros de periodo, cuenta y sociedad con su denominador. Si el denominador es cero, mostrar «Sin datos». Las reglas de moneda, origen y cobertura deben poder consultarse desde el tablero.

## 7. Arquitectura y portabilidad

**Databricks procesa, Power BI presenta.** Trasladar ahora la preparación a SQL de Databricks facilita que el socio pueda ejecutar el trabajo en su ambiente. Conservar la exploración de Python y SQLite como referencia para comprobar la migración. Al publicar vistas estables de consumo, el tablero puede seguir siendo Power BI y otro equipo puede conectarse a las mismas reglas desde Databricks AI/BI si ese entorno le conviene. [Arquitectura de tres capas de Databricks](https://docs.databricks.com/aws/en/lakehouse/medallion) · [Conexión con Power BI](https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop) · [Filtros de Databricks AI/BI](https://docs.databricks.com/aws/en/dashboards/manage/filters)

| Capa | Datos y controles |
| --- | --- |
| Bronce · Entrada | Guardar los archivos tal como llegaron en un volume autorizado. Registrar lote, fuente, hoja y fecha de corte. Cargar el Excel por hoja si el Runtime lo permite o generar CSV por hoja conservando identificadores como texto. |
| Plata · Preparación | Estandarizar tipos, fechas e importes. Separar línea y asiento y conciliar con fuente y balanza cuando esté disponible. Mapear cuenta original a prefijo y familia por sociedad, sistema y vigencia. Preservar los campos de origen y documentar los faltantes. |
| Oro · Análisis | Publicar vistas de asientos en alcance, motivos de aviso, patrones por rubro, líneas de detalle y evaluación por regla. Unir el estado de revisión desde la bitácora autorizada. Guardar la versión de cada regla y el lote que produjo el resultado. |

Para ampliar el alcance a otro giro, usar el mismo esquema de línea, asiento y aviso. Parametrizar las cuentas objetivo, la relación esperada, documentos válidos, moneda, vigencia y responsable de aprobar. Una regla puede estar activa en una sociedad y en prueba en otra. Así se conserva un núcleo común y cada negocio aplica su política. El informe anual de FEMSA confirma la diversidad de negocios. Las reglas del reto se deben validar por separado con cada dueño de proceso. [Informe Anual Integrado de FEMSA](https://annualreport.femsa.com/index.html)

Pilotear Power BI en modo Import con un corte autorizado y verificar que coincidan los conteos y la fecha de actualización con Databricks. Con mayor volumen o necesidad de frescura, comparar DirectQuery con mediciones de velocidad y costo. La edición gratuita sirve para el piloto académico con datos inventados o expresamente autorizados. Confirmar en el workspace escolar que la autenticación y el conector estén habilitados. En caso de bloqueo, probar la interfaz con un extracto de ejemplo y validar la conexión en un workspace autorizado. Para publicación, comprobar permisos por sociedad con un usuario lector, limitar acceso al detalle y mantener los datos y credenciales fuera de repositorios públicos. [Límites de Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations) · [Lectura de Excel en Databricks](https://docs.databricks.com/aws/en/query/formats/excel) · [Permisos por fila de Power BI](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security)

## 8. Qué construir y cómo comprobar que funciona

**Etapa restante 1 · Piloto de reglas y calidad.** Jorge prepara el workspace y publica las vistas de prueba. Santiago arma los pares de cuentas y la recurrencia con fecha de corte. Ángel valida junto con el socio la definición de FAR, las cuentas objetivo, las excepciones y una muestra de casos. Emilio conecta el primer corte o un extracto sintético y arma la navegación principal. Jacqueline coordina criterios y evidencias. La etapa termina cuando los conteos coinciden con el perfil local, se puede reproducir por qué se activó una regla y existen ejemplos de casos esperados, casos a investigar, casos con datos incompletos y asientos con varias contrapartes.

**Etapa restante 2 · Prueba con Auditoría y entrega.** Probar con un periodo adicional y una segunda sociedad o mapeo simulado. Pedir a dos revisores, si están disponibles, que encuentren un grupo por rubro, abran el asiento y expliquen por qué lo escalarían. Medir el tiempo frente al proceso manual en una muestra comparable. Revisar también una muestra de asientos sin aviso para detectar omisiones. Verificar permisos, fecha de corte y consistencia de los totales. Ajustar el catálogo, congelar la versión de las reglas y entregar el método junto con el reporte.

Después puede explorarse un segundo conjunto de señales, como registros de fin de periodo, usuarios con actividad atípica o combinaciones nuevas para una sociedad. Primero conviene usar reglas comprensibles, recopilar decisiones de Auditoría y evaluar si hacen falta técnicas estadísticas. La prioridad siempre conserva el motivo y la evidencia para revisión humana. [PCAOB, revisión de registros de diario](https://pcaobus.org/resources/staff-publications/audit-focus/audit-focus-journal-entries) · [IIA, evidencia de auditoría](https://www.theiia.org/en/content/podcast/understanding-audit-evidence/)

**Material para la prueba.** El [prototipo navegable](femsa-prototipo-auditoria.html) permite seguir un ejemplo ficticio desde `A-101 · Efectivo` hasta las líneas del asiento. El [piloto SQL](femsa-piloto-databricks.sql) contiene datos ficticios y se puede ejecutar como una consulta completa. Su sintaxis se verificó para Databricks y la lógica se probó localmente en DuckDB. El [perfil de la muestra académica](femsa_perfil_piloto.py) reutiliza la preparación de la Etapa 2 para reproducir los conteos como agregados. La validación directa del SQL Warehouse, el conector de Power BI y los permisos queda para el entorno autorizado.

## 9. Preguntas de validación para el socio

1. Para esta cuenta, ¿en qué campo o cruce de SAP confirmamos que el asiento viene del flujo FAR? ¿Nos enseñan un caso que sí viene de FAR y uno que no, con identificadores anonimizados?
2. ¿Cómo decidimos la contraparte si el asiento tiene varios cargos o abonos? ¿En qué casos hay una referencia que nos permite saber qué línea corresponde a cuál?
3. ¿Qué relaciones se esperan por sociedad y tipo de cuenta, y cuáles ameritan revisión? ¿Nos comparten el catálogo vigente y un ejemplo válido de una relación que inicialmente parezca extraña?
4. Si les mostramos el monto y la repetición del patrón, ¿qué combinación revisan primero? ¿Qué volumen de casos por corte pueden atender y qué moneda o monto de referencia usan?
5. ¿Con qué balanza hacemos la reconciliación, quién puede ver el detalle y dónde debe guardarse la decisión del auditor? Para R06 y R07, ¿qué identificadores podemos seguir entre documentos?

## Fuentes del reto

- FEMSA y Tecnológico de Monterrey. *Caso de uso - Correlación de registros - Socio formador TEC*, diapositivas 3 a 9. Glosario, proceso FAR, alcance y datos sintéticos.
- FEMSA. *Iniciativas Digitales - Auditoría Interna Registros Contables - Vertical Financiera*, páginas 2 y 3. Alcance de las correlaciones y cobertura.
- FEMSA. *Entendimiento Financiera - Incumplimiento Contable* y *AnalisisDeRegistros_Datos*. Ficha, registros y catálogos.
- Equipo Atlas. *Avance Reto FEMSA Etapa 2*, evidencia de exploración SQL y transcripción de la sesión de preguntas con el socioformador.
