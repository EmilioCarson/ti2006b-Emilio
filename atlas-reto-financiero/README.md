# Atlas · Reto financiero FEMSA

Copia de trabajo personal de Emilio Alvarado (A01751864) del proyecto del equipo Atlas: Jacqueline Alanís, Jorge López, Emilio Alvarado, Ángel Hernández y Santiago Torres. Grupo 303, Tec de Monterrey, diciembre de 2026.

El repositorio original del equipo es privado. Esta carpeta reúne lo necesario para explicar el flujo completo: del Excel contable a la lista de asientos que Auditoría Interna debe revisar primero. No incluye los libros de origen ni las tablas exportadas, porque son material del socio formador.

## Entregables de la propuesta

| Entregable | Enlace |
| --- | --- |
| Reporte ejecutivo individual (CRISP-DM, hallazgos, acciones y conclusión) | [PDF](docs/reporte/Reporte_Ejecutivo_Atlas_FEMSA.pdf) · [Word](docs/reporte/Reporte_Ejecutivo_Atlas_FEMSA.docx) · [Google Docs](https://docs.google.com/document/d/1mFcd7yMmqq8KFz_xC7z_0Q8MqPkXk9tG0nzfkzKw10A/edit) |
| Presentación individual | [Diapositivas](https://claude.ai/artifact/HoJ5pX2JL63MpHJh2vC32n) |
| Video del recorrido del repositorio | [YouTube](https://youtu.be/D91iWAMq2_Y) |
| Modelo dimensional (Kimball, grano por línea) | [PDF](docs/04-modelo-dimensional/Modelo_Dimensional_Reto_Financiero_FEMSA_Atlas.pdf) · [draw.io](docs/04-modelo-dimensional/Modelo_Dimensional_FEMSA_Atlas.drawio) |
| Arquitectura BI y organización del equipo | [Actividad 2.13](docs/02-organizacion/Actividad_2.13_Organizacion_y_arquitectura.pdf) · [draw.io](docs/02-organizacion/Arquitectura_BI_FEMSA_2.13.drawio) |
| Entendimiento del socio formador | [PDF](docs/01-entendimiento/Entendimiento_del_socio_formador.pdf) |
| Avance de la etapa 2 | [PDF](docs/03-exploracion/Avance_Reto_FEMSA_Etapa_2.pdf) · [Diagrama de trabajo](docs/03-exploracion/Atlas_FEMSA_Diagrama_de_trabajo_y_modelo_dimensional.pdf) |
| Seguimiento en Jira y diseño del tablero | [Jira](docs/02-organizacion/Evidencia_Jira_Atlas.png) · [Tarea KAN-9](docs/02-organizacion/Jira_KAN-9_Power_BI.jpg) · [Lucidchart](docs/02-organizacion/Lucidchart_Power_BI.jpg) · [Tareas CSV](docs/02-organizacion/jira_reto_financiero.csv) |

## Qué hay en cada carpeta

| Carpeta o archivo | Para qué sirve |
| --- | --- |
| `docs/` | Reporte ejecutivo, modelo dimensional, arquitectura, avances y evidencia de Jira. |
| `main.py` y `src/` | Preparan el Excel: revisan las hojas, normalizan fechas, unen catálogos y generan un reporte de calidad. |
| `etapa-2/` | Exploración en SQL y Python, propuesta para Auditoría y prototipos interactivos con datos ficticios. |
| `etapa-2/implementacion/` | El piloto: reglas R01–R05, evidencia de la corrida, investigación de grafos e IQR y guías. |
| `etapa-2/implementacion/reglas_piloto.json` | Familias de cuentas y las cinco combinaciones que FEMSA pidió vigilar. |
| `etapa-2/implementacion/resumen_piloto.json` | Resultados agregados de la corrida: cuadre, cobertura y coincidencias por regla. |
| `etapa-2/implementacion/Databricks/` | Notebook principal, SQL de grafos e IQR y publicación de tablas Delta. |
| `tablas/` | Diccionario de las siete tablas que alimentan el tablero. |
| `power-bi/redisenado/` | Proyecto editable del tablero (nueve páginas). |

## Flujo

```text
Excel del socio → Bronce → Plata → Oro (Databricks) → Power BI → Auditoría
```

1. **Bronce** guarda la entrada sin modificar.
2. **Plata** normaliza fechas, monedas e importes y comprueba la llave del asiento: sociedad, ejercicio y documento.
3. **Oro** entrega asientos, evaluaciones por regla, líneas y señales de monto.
4. **Power BI** muestra Panorama → Prioridades → Detalle del asiento.

## Resultados del corte académico

| Medida | Valor |
| --- | ---: |
| Líneas contables cuadradas | 200,000 |
| Asientos (enero–septiembre 2026) | 84,893 |
| Asientos de septiembre | 10,033 |
| En la cola de revisión | 1,032 |
| Prioridad alta | 235 |

## Ejecutar la preparación

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --entrada "ruta\al\libro-autorizado.xlsx"
```

El libro debe tener las hojas `Registros`, `Cat_Cuentas`, `Cat_Sociedades`, `Cat_TiposDoc` y `Cat_Usuarios`. Para la corrida del piloto, sigue el [cuaderno de implementación](etapa-2/implementacion/README.md).
