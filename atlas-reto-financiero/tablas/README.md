# Tablas del corte académico

El tablero se alimenta de siete tablas que salen de la capa Oro en Databricks. Cubren enero a septiembre de 2026; la cola, las contrapartes, las relaciones y las señales corresponden a septiembre.

Los archivos no se incluyen en este repositorio porque derivan del libro del socio formador. Se obtienen en los materiales institucionales del reto o con el equipo Atlas.

| Archivo | Filas | Qué representa una fila |
| --- | ---: | --- |
| `asientos.csv` | 84,893 | Un asiento contable |
| `lineas.csv` | 200,000 | Una línea del asiento |
| `evaluaciones.csv` | 424,465 | El resultado de una regla para un asiento |
| `cola_revision.csv` | 1,032 | Un asiento seleccionado para revisión |
| `contrapartes.csv` | 1,164 | Un asiento y una combinación de prefijo y familias |
| `relaciones.csv` | 53 | Una relación entre familias por sociedad y moneda |
| `senales_dashboard.csv` | 9,980 | Un asiento y una relación con sus señales de monto |

`asiento_id` (sociedad | ejercicio | documento) enlaza el asiento con sus líneas, evaluaciones y motivos. Un asiento puede aparecer en varios vínculos del grafo; los conteos usan asientos distintos.

## Prioridad

En `cola_revision.csv`, un asiento es `PRIORITARIA` cuando su monto supera Q3 + 3 × IQR de su grupo comparable, o cuando una regla de FEMSA coincide con una señal de monto o de relación. Las demás coincidencias quedan en `REVISION`.
