"""Lectura, preparación y controles de calidad de registros contables.

El archivo de entrada se abre en modo lectura; los CSV son archivos nuevos.
"""

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

HOJAS = ("Registros", "Cat_Cuentas", "Cat_Sociedades", "Cat_TiposDoc", "Cat_Usuarios")
CLAVES = {
    "Cat_Cuentas": "txtAccNo",
    "Cat_Sociedades": "txtCia",
    "Cat_TiposDoc": "txtDocType",
    "Cat_Usuarios": "txtUserId",
}
FECHAS = ("txtGLcreate", "datGLdate")


def texto(valor):
    """Conserva los identificadores como texto y elimina espacios exteriores."""
    return "" if valor is None else str(valor).strip()


def fecha_iso(valor):
    """Convierte AAAAMMDD a fecha ISO; si no es válida, devuelve vacío."""
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    try:
        return datetime.strptime(texto(valor), "%Y%m%d").date().isoformat()
    except ValueError:
        return ""


def leer_catalogo(hoja, clave):
    """Crea un índice por clave; claves duplicadas impiden una unión ambigua."""
    filas = hoja.iter_rows(values_only=True)
    encabezados = next(filas)
    if clave not in encabezados:
        raise ValueError(f"Falta la columna {clave} en {hoja.title}")
    indice = {}
    for valores in filas:
        registro = dict(zip(encabezados, valores))
        identificador = texto(registro[clave])
        if not identificador:
            continue
        if identificador in indice:
            raise ValueError(f"Clave duplicada en {hoja.title}: {identificador}")
        indice[identificador] = registro
    return indice


def preparar_excel(archivo, salida, reporte):
    """Lee el libro por filas, conserva valores y exporta una tabla enriquecida."""
    archivo, salida, reporte = map(Path, (archivo, salida, reporte))
    if not archivo.is_file():
        raise FileNotFoundError(f"No se encontró el archivo: {archivo}")
    libro = load_workbook(archivo, read_only=True, data_only=True)
    try:
        faltantes = [nombre for nombre in HOJAS if nombre not in libro.sheetnames]
        if faltantes:
            raise ValueError(f"Faltan hojas requeridas: {', '.join(faltantes)}")
        catalogos = {nombre: leer_catalogo(libro[nombre], clave) for nombre, clave in CLAVES.items()}
        filas = libro["Registros"].iter_rows(values_only=True)
        encabezados = list(next(filas))
        requeridas = {"txtCia", "txtAccNo", "txtDocNo", "txtBatchNo", "txtYear", "txtDocType", "txtUserId", *FECHAS}
        if requeridas.difference(encabezados):
            raise ValueError(f"Faltan columnas requeridas: {sorted(requeridas.difference(encabezados))}")
        adicionales = ["fecha_creacion_iso", "fecha_contable_iso", "cuenta_rubro", "cuenta_naturaleza", "sociedad_nombre", "sociedad_pais", "tipo_documento_descripcion", "usuario_area"]
        calidad = Counter()
        fechas_invalidas = Counter()
        referencias = Counter()
        claves_vistas = set()
        documentos = set()
        salida.parent.mkdir(parents=True, exist_ok=True)
        reporte.parent.mkdir(parents=True, exist_ok=True)
        with salida.open("w", encoding="utf-8-sig", newline="") as f:
            escritor = csv.DictWriter(f, fieldnames=encabezados + adicionales)
            escritor.writeheader()
            for valores in filas:
                if all(v is None for v in valores):
                    continue
                fila = dict(zip(encabezados, valores))
                calidad["filas_procesadas"] += 1
                for nombre, valor in fila.items():
                    if valor is None or (isinstance(valor, str) and not valor.strip()):
                        calidad[f"vacios:{nombre}"] += 1
                for clave in ("txtCia", "txtAccNo", "txtDocNo", "txtBatchNo", "txtYear", "txtDocType", "txtUserId"):
                    fila[clave] = texto(fila[clave])
                documento = (fila["txtCia"], fila["txtYear"], fila["txtDocNo"])
                clave_linea = (*documento, fila["txtBatchNo"])
                documentos.add(documento)
                if clave_linea in claves_vistas:
                    calidad["claves_linea_repetidas"] += 1
                claves_vistas.add(clave_linea)
                fecha_creacion = fecha_iso(fila["txtGLcreate"])
                fecha_contable = fecha_iso(fila["datGLdate"])
                for nombre, valor in (("txtGLcreate", fecha_creacion), ("datGLdate", fecha_contable)):
                    if not valor:
                        fechas_invalidas[nombre] += 1
                cuenta = catalogos["Cat_Cuentas"].get(fila["txtAccNo"])
                sociedad = catalogos["Cat_Sociedades"].get(fila["txtCia"])
                tipo = catalogos["Cat_TiposDoc"].get(fila["txtDocType"])
                usuario = catalogos["Cat_Usuarios"].get(fila["txtUserId"])
                for nombre, valor in (("cuenta", cuenta), ("sociedad", sociedad), ("tipo_documento", tipo), ("usuario", usuario)):
                    if valor is None:
                        referencias[nombre] += 1
                fila.update({"fecha_creacion_iso": fecha_creacion, "fecha_contable_iso": fecha_contable,
                    "cuenta_rubro": (cuenta or {}).get("Rubro", ""), "cuenta_naturaleza": (cuenta or {}).get("Naturaleza", ""),
                    "sociedad_nombre": (sociedad or {}).get("Sociedad", ""), "sociedad_pais": (sociedad or {}).get("Pais", ""),
                    "tipo_documento_descripcion": (tipo or {}).get("Descripcion", ""), "usuario_area": (usuario or {}).get("Area", "")})
                escritor.writerow(fila)
        resumen = {"archivo_entrada": archivo.name, "filas_procesadas": calidad["filas_procesadas"],
            "documentos_unicos_clave_propuesta": len(documentos), "claves_linea_repetidas": calidad["claves_linea_repetidas"],
            "vacios_por_columna": {k.split(":", 1)[1]: v for k, v in calidad.items() if k.startswith("vacios:")},
            "fechas_invalidas_o_vacias": dict(fechas_invalidas), "referencias_sin_catalogo": dict(referencias),
            "nota": "Los vacíos se conservan. Validar claves y reglas con el socioformador; este proceso no determina incumplimientos."}
        reporte.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
        return resumen
    finally:
        libro.close()
