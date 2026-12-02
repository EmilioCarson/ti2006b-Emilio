# Atlas · Reto financiero FEMSA

Copia de trabajo personal de Emilio Alvarado (A01751864) del proyecto del equipo Atlas: Jacqueline Alanís, Jorge López, Emilio Alvarado, Ángel Hernández y Santiago Torres. Grupo 303, Tec de Monterrey, diciembre de 2026.

El repositorio original del equipo es privado. Esta carpeta reúne lo necesario para explicar el flujo completo: del Excel contable a la lista de asientos que Auditoría Interna debe revisar primero. No incluye los libros de origen ni las tablas exportadas, porque son material del socio formador.

## Qué hay en cada carpeta

| Carpeta o archivo | Para qué sirve |
| --- | --- |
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
