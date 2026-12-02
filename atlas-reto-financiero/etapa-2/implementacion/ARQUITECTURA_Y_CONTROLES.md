# FEMSA · Arquitectura y controles de implementación

**Equipo Atlas | TI2006B | Diseño del piloto de auditoría contable**

## 1. Alcance y estado de partida

El piloto convierte líneas contables en asientos que un auditor puede revisar. Parte de un corte conocido, busca combinaciones de cuentas, muestra el motivo del aviso y permite regresar a las líneas originales. El auditor conserva la decisión sobre el asiento y registra el soporte que la explica. Mediremos si este recorrido reduce el tiempo invertido en armar y revisar un caso.

La [exploración anterior](../evidencia_sql.txt) registró 200,000 líneas, 84,893 asientos con la clave propuesta y cuatro sociedades observadas. La [propuesta del reto](../FEMSA_Propuesta_Auditoria.md) documentó 4,449 coincidencias distintas con el mapeo exploratorio de R01 a R05. Esas cifras son una referencia para reconciliar la siguiente corrida. Si esta aplica condiciones adicionales o cambia la clasificación de cuentas, se documentará la diferencia por regla, población y versión.

El [prototipo de navegación](../femsa-prototipo-auditoria.html) usa datos ficticios. La [consulta de aceptación](databricks_piloto.sql) se preparó para Databricks y se verificó localmente con datos ficticios. El [cuaderno del piloto](README.md) explica cómo se ejecutó la primera prueba con el archivo académico y enlaza los conteos observados. Este documento define la arquitectura de destino y las comprobaciones para avanzar.

## 2. Cómo viajan los datos

```text
Excel de registros y catálogos + datos SAP autorizados cuando estén disponibles
                                   ↓
bronze   Archivo original, tablas de entrada y registro del lote
                                   ↓
silver   Líneas normalizadas, asientos agrupados y controles de calidad
                                   ↓
gold     Evaluación de reglas, casos, motivos y detalle para consulta
                                   ↓
Power BI Conecta con las vistas y lleva del rubro a las líneas del asiento

Bitácora de revisión aprobada → estado y decisión visibles en el tablero
```

### Bronce · Conservar el insumo

Cada ejecución empieza con un lote. Registrar origen, nombre del archivo, hoja, fecha de corte, huella del archivo, cantidad de filas y momento de carga. Preservar los identificadores como texto para conservar los ceros iniciales. Si un auditor abre una línea, la referencia de lote y fila le permite regresar al mismo registro recibido. Una nueva entrega del mismo archivo con la misma huella se identifica como repetición. Un archivo corregido se registra como una nueva versión del corte.

### Plata · Preparar y comprobar

Normalizar fechas, monedas, importes y lados contables. Conservar fecha de contabilización y fecha de registro, porque explican aspectos distintos del asiento. Asociar el catálogo por clave y vigencia. Mantener visibles los campos sin dato y los rubros sin mapa. Reconciliar cantidad de líneas, claves y montos por sociedad, periodo y moneda. Si aparece un duplicado o un importe inválido, registrar el motivo y evitar que la línea se pierda durante la preparación.

En la muestra académica se agrupa un asiento con sociedad, ejercicio y documento. `txtBatchNo` distinguió sus líneas. En una extracción que mezcle sistemas o tipos de libro, añadir esos identificadores cuando el socio confirme que forman parte de la clave. Guardar el saldo de cada asiento por moneda y verificar la tolerancia aplicable con Auditoría. Un asiento con saldo dudoso o con líneas incompletas debe conservarse en la población, con su motivo y el efecto sobre la evaluación.

### Oro · Entregar resultados explicables

Primero se identifica qué reglas corresponden a cada asiento. Luego se evalúa la combinación de cuentas y se conserva el resultado, incluidos los casos en que faltó información. Los motivos conservan la versión de la regla, las líneas que la activaron y el lote. La lista de casos permite abrir el asiento completo. El tablero lee estas salidas y utiliza las mismas definiciones para cualquier filtro o página.

Cuando hay varios cargos o abonos posibles, mostrar el conjunto de contrapartes candidatas. Si una referencia de SAP permite enlazar dos líneas de manera comprobable, conservar la referencia. Para los demás casos, mantener la relación candidata y evitar asignar dinero a cada posible contraparte.

## 3. Contrato de datos

Los nombres son lógicos. El catálogo y el esquema físicos se elegirán para el workspace autorizado. La columna de grano describe qué representa una fila. Esa definición controla cómo se agrupa y qué valores se pueden sumar.

| Entidad lógica | Grano | Campos mínimos y control |
| --- | --- | --- |
| `bronze.lotes` | Un lote de una fuente y una versión | `lote_id`, origen, huella, fecha de corte, fecha de ingreso y conteo de filas. Registrar archivo y hoja por insumo. |
| `bronze.registros` | Una fila de la fuente | `lote_id`, archivo, hoja, referencia de fila y campos originales. La referencia a origen debe ser recuperable. |
| `silver.lineas` | Una línea contable dentro de un asiento y de un lote | `asiento_id`, `linea_id`, sociedad, ejercicio, documento, fecha contable, fecha de registro, cuenta, lado, moneda, importe, rubro, prefijo, resultado de controles y referencia a origen. |
| `silver.asientos` | Un asiento dentro de un lote | `asiento_id`, sociedad, ejercicio, documento, periodo, cantidad de líneas, moneda o monedas presentes y estado de conciliación. |
| Configuración de cuentas y reglas | Una versión por ámbito y vigencia | Sociedad o alcance común, origen, cuenta o rubro, familia contable, regla, vigencia, versión y responsable de aprobación. Detectar cruces ambiguos o vigencias superpuestas antes de publicar. |
| `gold.evaluaciones` | Un asiento por regla aplicable dentro de un lote | `asiento_id`, regla y versión, ámbito, resultado y motivo cuando falten datos. Es la fuente de cobertura. |
| `gold.casos` | Un asiento dentro del alcance consultado | Identificador de caso, sociedad, periodo, origen FAR, cuenta objetivo si se configuró, moneda e importe de la cuenta objetivo si es comparable. Contar asientos distintos en el total general. |
| `gold.motivos` | Una combinación identificada dentro de un caso y una regla | `caso_id`, regla, versión, cuenta objetivo, grupo contraparte, referencias de líneas e indicador de ambigüedad. Unirse al caso mediante una relación de uno a muchos. |
| `gold.lineas` | Una línea disponible en el detalle de un caso | `caso_id`, `linea_id`, cuenta, cargo o abono, moneda, importe y referencia de origen. Incluir todas las líneas del asiento visible. |
| `gold.resumen` y `gold.cobertura` | Un conjunto de sociedad, periodo y alcance | Asientos en alcance, evaluaciones completas, pendientes y avisos. Conservar el denominador para cada tasa. Una unión con los motivos puede multiplicar las filas, por lo que los totales se calculan desde los asientos o evaluaciones. |
| Bitácora de revisión | Un evento de seguimiento por caso | Caso, estado, fecha, revisor, decisión, motivo y referencia a soporte. Conservar el historial cuando se reprocesa el lote. |

La clave lógica de un asiento debe permanecer estable entre corridas del mismo origen. Cuando cambie un dato de la fuente, guardar una nueva versión del resultado y conservar la referencia de la revisión anterior. Si el mismo caso se investiga para varias cuentas, la vista permite distinguir los alcances y el total sigue contando asientos distintos.

En la versión local, SQLite crea en memoria `raw_Registros` y `raw_Cat_*` para la entrada, y reutiliza `movimientos_preparados` y `asientos_preparados` para la preparación. Las salidas temporales `gold_cobertura`, `gold_motivos`, `gold_casos` y `gold_lineas` sirven para verificar que la regla pueda explicarse y reconciliarse. `resumen_piloto.json` conserva únicamente métricas agregadas de la corrida. El contrato lógico para Databricks prevé conservar la procedencia y el detalle dentro del entorno que autorice el socio.

### Estados que usa la evaluación

| Estado | Cuándo se usa |
| --- | --- |
| Fuera del alcance | La regla se diseñó para otras sociedades, periodos, cuentas o procesos. Se excluye del denominador de esa regla. |
| No evaluable (`NO_EVALUABLE`) | La regla corresponde al caso y falta un dato necesario, un mapeo o una condición de calidad. El motivo queda visible y el caso se conserva en el denominador. |
| Sin coincidencia (`SIN_COINCIDENCIA`) | Se aplicó la regla y no se encontró el patrón. Se requiere información suficiente para sostener la conclusión. |
| Coincidencia candidata (`COINCIDENCIA`) | Se aplicó la regla y se encontraron líneas que podrían requerir revisión. Si otros datos faltan, indicar que la cobertura del asiento es parcial. La decisión de Auditoría se registra en la bitácora. |

El origen FAR se gestiona por separado. Con el dato o vínculo que confirme el socio se distinguen **FAR**, **fuera de FAR**, **mixto** y **sin confirmar**. En el Excel actual el origen del catálogo describe si el tipo de documento es manual o automático. El rubro `Proveedores - FAR` permite describir presencia de determinadas cuentas, y en la muestra no aparece en las líneas. El indicador «fuera de FAR» se muestra como no disponible hasta validar de dónde viene el movimiento. La cobertura de una regla es el número de evaluaciones posibles dividido entre el número de casos donde correspondía intentarla. Si el denominador es cero, el tablero indica «Sin datos».

## 4. Registro de decisiones

Este registro documenta el razonamiento del diseño. Las decisiones de clasificación contable y excepciones operativas deben aprobarse con el socio antes de usarse con datos corporativos.

| ID | Decisión y motivo | Estado y condición de revisión |
| --- | --- | --- |
| D01 | Llevar preparación y reglas a Databricks y conservar Power BI para el tablero. Así se alinea la ejecución al entorno que mencionó FEMSA y se evita duplicar la lógica entre visualizadores. | Diseño adoptado para el piloto. Validar con conexión, conteos, actualización y un perfil lector. |
| D02 | Separar línea, asiento, motivo y evento de revisión. Cada objeto tiene un nivel distinto y así cada visual usa el conteo correcto. | Aplicable al modelo lógico. Validar la unicidad de la clave contra otro corte de SAP. |
| D03 | Empezar con R01 a R05 y dejar documentada la evidencia que requieren R06 y R07. | Las primeras cinco reglas tienen una referencia local. La capitalización y el flujo FAR completo requieren identificadores autorizados que conecten sus documentos. |
| D04 | Determinar FAR solo con evidencia de proceso. Mantener visible el desconocimiento para que el tablero no mezcle casos confirmados y casos incompletos. | Pendiente de dos ejemplos contrastados y definición aprobada del campo o cruce. |
| D05 | Reutilizar la lógica y configurar rubros, combinaciones y excepciones por negocio, sociedad y vigencia. | Piloto con mapeo exploratorio. Incorporar el catálogo vigente y un segundo ámbito para probar portabilidad. |
| D06 | Iniciar sin umbrales fijos de negocio. Mostrar monto y recurrencia para que Auditoría compare el orden con la carga que puede atender. | Calibrar con casos conocidos. Si se incorpora una prioridad, guardar su fórmula, parámetros, fecha de vigencia y métricas de validación. |
| D07 | Conservar las decisiones de revisión fuera del cálculo de alertas. | Definir bitácora institucional y dueño. La demostración visual permite ensayar el recorrido. |

Una nueva versión de una regla debe registrar qué cambió, por qué, quién aprobó, cuándo entra en vigor y qué prueba la respalda. Antes de activarla, aplicar la versión anterior y la nueva al mismo corte. Confirmar qué casos entran y salen y explicar la diferencia. Conservar también un caso positivo, uno negativo y uno con información incompleta.

## 5. Acceso y operación

| Perfil | Lectura que necesita | Escritura que necesita |
| --- | --- | --- |
| Operación de datos | Insumos autorizados, catálogos y resultados de ejecución | Lotes y tablas de preparación según su función. |
| Diseño BI | Vistas oro autorizadas y muestra para pruebas | Reporte y modelo semántico. |
| Auditoría | Resumen y detalle dentro de las sociedades asignadas | Estado y decisión en la bitácora aprobada. |
| Dirección | Indicadores consolidados dentro de su ámbito | Sin escritura. |

Usar permisos de datos y grupos corporativos para limitar el acceso desde el origen. En Power BI, probar con un lector de cada sociedad que puede ver sus casos y que el detalle de otra sociedad queda fuera de su alcance. Un filtro visible de la página organiza la consulta. Los permisos son los que controlan el acceso. Mantener respaldos, datos detallados y credenciales en los espacios habilitados para cada uso. La evidencia académica puede mostrar conteos, casos ficticios y el recorrido visual. [Permisos por fila en Power BI](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security)

## 6. Aceptación y evidencia del piloto

| Prueba | Resultado esperado | Evidencia y punto de partida |
| --- | --- | --- |
| T01 · Integridad de carga | Filas de entrada, preparadas y señaladas por calidad se pueden reconciliar. La misma huella no duplica el corte. | Comparar con la evidencia de Etapa 2 y registrar el conteo por lote. |
| T02 · Agrupación del asiento | Un mismo documento en dos sociedades genera dos asientos. Se conservan todas sus líneas. | Ejemplo reproducible con clave completa y línea repetida para comprobar el control. |
| T03 · Conciliación | Sumas por sociedad, periodo y moneda cuadran contra la fuente. Un saldo fuera de tolerancia queda visible. | Verificación de importes y balanza autorizada cuando esté disponible. |
| T04 · R01 a R05 | Se detecta el par en lados opuestos. Dos cuentas del mismo lado no activan esa coincidencia. | Comparar con la referencia exploratoria y registrar cambios por reglas o mapeos. |
| T05 · Contrapartes múltiples | La vista incluye todas las líneas, distingue las posibles contrapartes y no duplica el monto objetivo. | Ejemplo ficticio con más de dos líneas. También sirve para evaluar la claridad del tablero. |
| T06 · FAR y cobertura | Con el Excel actual, el origen sigue sin confirmar. Las pruebas ficticias prueban las cuatro categorías de origen. Un caso no evaluable sigue en el denominador de su regla. | Comparar con la ficha y pedir confirmación del origen al socio. |
| T07 · Paridad y permisos del tablero | Los totales, corte y cobertura coinciden con las vistas en Databricks. El detalle respeta la sociedad autorizada. | Probar con una cuenta lectora y capturar cifras del mismo corte en ambas herramientas. |
| T08 · Utilidad | Un revisor encuentra un patrón, abre sus líneas y registra qué haría. Se mide la duración del mismo ejercicio manual y con el tablero. | Registrar mediana de minutos, casos revisados, avisos útiles y motivos de omisión al revisar una muestra sin aviso. |

Guardar por prueba fecha, lote, versión, estado, resultado observado y referencia al respaldo. La evidencia permite distinguir una prueba ejecutada en local, una ejecutada con datos ficticios en Databricks y una validada con Auditoría. Aprobar un control en un entorno no sustituye la comprobación en el entorno de destino.

## 7. Puntos de control para avanzar

1. **Cerrar el corte de referencia.** Ejecutar la carga y la evaluación local, reconciliar la población y conservar el registro de calidad. Confirmar la llave del asiento, las cuentas objetivo y la definición de FAR con ejemplos del socio.
2. **Comprobar Databricks.** Ejecutar con datos demostrativos, fijar el catálogo y esquema del piloto, y comparar los resultados de calidad y de reglas con la referencia. Verificar lectura, escritura permitida y consulta desde el SQL Warehouse.
3. **Conectar Power BI.** Cargar las vistas de consumo, incluir corte y cobertura en el panorama y probar navegación de rubro a caso y a líneas. Validar el perfil lector, la actualización y los totales en ambas herramientas.
4. **Validar con Auditoría.** Recorrer un caso señalado, uno explicado por una excepción conocida y uno sin información suficiente. Comparar tiempos y proponer cambios de configuración. Cerrar la versión cuando estén reunidas las evidencias de aceptación.
