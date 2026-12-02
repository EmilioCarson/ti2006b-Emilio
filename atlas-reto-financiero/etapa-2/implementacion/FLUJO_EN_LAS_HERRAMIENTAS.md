# FEMSA · Flujo en Databricks y Power BI

El Excel es una entrega de datos. En la operación propuesta, Databricks carga estos registros, revisa que estén completos y busca las combinaciones de cuentas. Power BI muestra los resultados y lleva al auditor hasta las líneas del asiento.

```text
Fuente autorizada → Databricks: Bronce → Plata → Oro → Power BI
                                             │
                                      Asientos y líneas
                                      Evaluaciones por regla
```

## Databricks · Construcción de las capas

El [cuaderno de Databricks](Databricks/FEMSA_Auditoria_Piloto.ipynb) parte de datos inventados que permiten revisar casos concretos. Al ejecutar sus celdas en orden, **Bronce** muestra los registros de entrada, **Plata** comprueba la clave y la conciliación, y **Oro** entrega asientos, evaluaciones y líneas. La prueba incluye dos sociedades con el mismo número de documento, una combinación en el mismo lado contable, un asiento sin conciliar y distintos orígenes FAR simulados. [Importar un notebook a Databricks](https://docs.databricks.com/aws/en/notebooks/notebook-export-import)

La demostración espera **12 asientos, 27 líneas y 60 evaluaciones** con las reglas R01–R05. Se puede comparar el resultado de cada regla con los controles dentro del notebook. Cuando se habilita la publicación en un esquema autorizado, el cuaderno crea las tablas Delta del piloto con un prefijo elegido para esa prueba. Las vistas temporales sirven para observar el flujo dentro del notebook. Las tablas Delta publicadas permiten que un SQL Warehouse y Power BI consulten el mismo resultado.

Cuando se cuente con el archivo académico en un volume autorizado, seleccionar `MODO = "EXCEL"`, indicar `RUTA_VOLUMEN` y adjuntar un cómputo compatible con el lector Excel de Databricks Runtime 17.1 o superior. El notebook toma las hojas `Registros` y `Cat_Cuentas`, conserva los identificadores como texto y muestra conteos y controles en Databricks. El porcentaje fuera de FAR queda pendiente de una referencia de proceso. La opción de publicación Delta de este piloto está habilitada para la demostración. [Lectura de Excel en Databricks](https://docs.databricks.com/aws/en/query/formats/excel)

## Power BI · Panorama, casos y detalle

El [proyecto de demostración de Power BI Desktop](../../power-bi/demostracion/Atlas_FEMSA.pbip) reúne el informe y los asientos ficticios para revisar el flujo mientras se configura el acceso al SQL Warehouse. El informe conserva por separado un registro por asiento, las evaluaciones por regla y las líneas contables. El campo común `asiento_id` hace posible filtrar el detalle desde el reporte. El [tablero del corte académico](../../power-bi/README.md) se abre con las exportaciones del equipo. [Abrir un proyecto Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview)

El recorrido es **Panorama → Ver casos → seleccionar un caso → Abrir asiento seleccionado**. En modo edición, usar `Ctrl` y clic para probar los botones. Si al abrir la copia de demostración aparecen visuales vacíos, pulsar **Actualizar** para cargar sus fuentes incorporadas.

### Conexión entre los dos

1. Ejecutar el notebook en el workspace y publicar las tablas de demostración en un catálogo y esquema autorizados. Anotar el catálogo, el esquema y el prefijo tal como aparecen en Databricks.
2. En los detalles de conexión del SQL Warehouse, obtener **Server Hostname** y **HTTP Path**. Confirmar acceso de lectura a las tablas con la cuenta que abrirá el reporte.
3. En Power BI, guardar una copia del proyecto para la conexión y abrir **Transformar datos**. Crear una consulta en blanco, pegar [la función Power Query](Conexion_Databricks.pq), completar sus cinco parámetros y nombrarla `FEMSA_Oro`. Desactivar la carga para la consulta de función.
4. Mantener los nombres de las tablas existentes para conservar las relaciones y visuales. Reemplazar la expresión de origen de `Asientos` por `FEMSA_Oro("asientos")`, la de `Evaluaciones` por `FEMSA_Oro("evaluaciones")` y la de `Lineas` por `FEMSA_Oro("lineas")`. Autenticar con OAuth cuando Power BI lo solicite. La cuenta y la credencial se gestionan en el conector.
5. Aplicar los cambios y actualizar. Comparar 12 asientos, 60 evaluaciones y 27 líneas con los resultados de Databricks. Escoger un asiento, verificar que sus cargos y abonos coincidan con el notebook y confirmar que el estado de cada regla se preserve al filtrar.

Si el SQL Warehouse de práctica no permite la conexión OAuth, se puede ensayar la visualización de forma independiente con la copia de demostración. La verificación de punta a punta requiere actualizar el reporte desde las tablas publicadas. [Conexión manual de Power BI a Databricks](https://docs.databricks.com/aws/en/partners/bi/power-bi/desktop) · [Conector de Power Query para Databricks](https://learn.microsoft.com/en-us/power-query/connectors/databricks)

## Estado de la verificación

### Integración de grafo y señales

El notebook `FEMSA_Auditoria_Piloto.ipynb` incorpora una sección que ejecuta `grafo_iqr_piloto.sql` en la misma sesión. Ambos archivos deben estar en la misma carpeta del workspace o se debe indicar la ruta absoluta del SQL en la configuración de la sección. La vista de relaciones cuenta asientos por par de familias y conserva el importe como dato del asiento. El IQR y la cola empírica se calculan cuando el historial del grupo tiene soporte suficiente.

La prueba local en Spark 4.0.1, con los doce asientos ficticios del notebook, produjo diez asientos en la ventana de revisión, nueve con calidad suficiente y ocho con diez relaciones entre familias. El historial ficticio es insuficiente para calcular las señales IQR y ECDF. El asiento ficticio 007 conserva dos contrapartes candidatas y el monto de 5,500 como contexto del asiento. Esta prueba no acredita una ejecución en Databricks.

El módulo `Databricks/publicar_oro_versionado.py` prepara la publicación por lote en un esquema autorizado. Su sintaxis Python fue comprobada. Su integración con el notebook y su ejecución con Delta en Databricks siguen pendientes, así como la conexión de esas tablas con Power BI. El manifiesto del módulo identifica un lote completado. Su huella de entrada debe suministrarse a partir del archivo utilizado.

- Se ejecutaron todas las celdas de la demostración con **Apache Spark 4.0.1 local**. Bronce conservó 27 líneas y Oro entregó 12 asientos y 60 evaluaciones. Se compararon casos, reglas, líneas e importes con los datos del proyecto Power BI.
- El validador oficial de Microsoft aceptó el informe sin errores ni advertencias. El modelo se deserializó en modo de compatibilidad Power BI y conservó 3 tablas, 2 relaciones y 7 medidas.
- Queda pendiente ejecutar el notebook en el workspace, publicar las tablas de prueba y actualizar el informe desde el SQL Warehouse. Databricks solicitó inicio de sesión. Power BI Desktop requiere instalación y el instalador oficial con firma válida de Microsoft está descargado.
