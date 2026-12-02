# Tablero de auditoría en Power BI

El tablero lleva a Auditoría del panorama general a la línea de origen de cada asiento. Tiene nueve páginas: Panorama, Prioridades de septiembre, Casos y motivos, Contrapartes, Red de cuentas, Señales de monto y tres vistas de detalle del asiento.

| Proyecto | Qué contiene |
| --- | --- |
| [`redisenado/`](redisenado/Atlas_FEMSA_Tablero_Redisenado.pbip) | Tablero final, sin datos. Se conecta a las siete tablas del corte académico. |
| [`demostracion/`](demostracion/Atlas_FEMSA.pbip) | Versión de prueba con 12 asientos ficticios incorporados. Se abre sin archivos externos. |

## Abrir el tablero rediseñado

1. Descarga o clona el repositorio en una ruta corta, por ejemplo `C:\Atlas`.
2. Consigue las siete tablas del corte académico (ver [tablas](../tablas/README.md)) y descomprímelas en una carpeta local.
3. Abre `redisenado/Atlas_FEMSA_Tablero_Redisenado.pbip` en Power BI Desktop.
4. En **Inicio → Transformar datos → Editar parámetros**, indica en `RutaTablasAtlas` la carpeta de los CSV. Aplica y actualiza.
5. Comprueba la carga: **Panorama** debe mostrar 84,893 asientos y 4,449 avisos; **Prioridades** debe mostrar 1,032 casos y 235 de prioridad alta.

Power BI Desktop activa los botones con **Ctrl + clic**. En **Prioridades**, selecciona una fila antes de abrir **Ver asiento**.

## Conexión con Databricks

En producción, el modelo se conecta al SQL Warehouse de Databricks y lee las tablas de Oro. Los pasos están en [Flujo en Databricks y Power BI](../etapa-2/implementacion/FLUJO_EN_LAS_HERRAMIENTAS.md) y la función de conexión en [`Conexion_Databricks.pq`](../etapa-2/implementacion/Conexion_Databricks.pq).
