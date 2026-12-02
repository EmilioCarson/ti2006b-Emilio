"""Construye relaciones contables y mide montos atípicos en un corte posterior."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from contextlib import closing
import csv
from datetime import date
from io import StringIO
from itertools import groupby, product
import json
import math
from pathlib import Path
import re
import sqlite3
from statistics import quantiles

from ejecutar_piloto import (
    ARCHIVO_SQL, CARPETA, cargar_configuracion, centavos, fecha_iso, guardar_json,
    importar_libro, limpia, normalizar_rubro, sha256, validar_catalogos,
)


NOMBRES = {
    "efectivo": "Efectivo", "ingreso": "Ingresos", "gasto": "Gastos",
    "activo": "Activos", "pasivo": "Pasivos", "provision": "Provisiones",
}
MEDIDAS = (
    "count", "comparable", "unusual", "extreme", "ambiguous", "novel", "rare",
    "log_unusual", "empirical_comparable", "empirical", "both_amount_methods",
)
MINIMO_EMPIRICO = 100

CLAVE = ("sociedad", "ejercicio", "documento")
PREFIJO = re.compile(r"^([A-Z])-?([0-9]{3})")


def preparar(archivo, conexion):
    conexion.row_factory = sqlite3.Row
    for funcion in (limpia, fecha_iso, centavos, normalizar_rubro):
        conexion.create_function(funcion.__name__, 1, funcion, deterministic=True)
    importar_libro(conexion, archivo)
    validar_catalogos(conexion)
    conexion.executescript(ARCHIVO_SQL.read_text(encoding="utf-8"))
    calidad = conexion.execute("SELECT * FROM controles_calidad").fetchone()
    if calidad["lineas_importadas"] != calidad["lineas_preparadas"] or calidad["lineas_con_clave_incompleta"]:
        raise ValueError("Los conteos o las claves no pasaron los controles de entrada.")
    if conexion.execute("SELECT 1 FROM claves_linea_repetidas LIMIT 1").fetchone():
        raise ValueError("Hay claves de línea repetidas. Corrija la fuente antes de evaluar.")
    cargar_configuracion(conexion, json.loads((CARPETA / "reglas_piloto.json").read_bytes()))
    return calidad


def caja(montos, minimo):
    if len(montos) < minimo:
        return None, "Historial insuficiente"
    q1, _, q3 = quantiles(montos, n=4, method="inclusive")
    if q3 <= q1:
        return None, "IQR cero"
    return (q1, q3, q3 + 1.5 * (q3 - q1), q3 + 3 * (q3 - q1)), "Comparable"


def extraer_relaciones(conexion, inicio, corte, fin):
    reglas = defaultdict(list)
    for identificador, cargo, abono in conexion.execute("SELECT * FROM config_pares"):
        reglas[(cargo, abono)].append(identificador)
        reglas[(abono, cargo)].append(identificador)
    filas = conexion.execute("""
        SELECT m.sociedad, m.ejercicio, m.documento, m.fecha_contabilizacion AS fecha,
               m.moneda, m.debe_haber AS lado, m.importe_local_centavos AS monto, m.cuenta, c.familia
        FROM movimientos_preparados m
        LEFT JOIN config_familias c ON c.rubro = normalizar_rubro(m.rubro)
        ORDER BY m.sociedad, m.ejercicio, m.documento
    """)
    base = defaultdict(list)
    prueba = defaultdict(list)
    historia = defaultdict(set)
    prefijos = defaultdict(Counter)
    poblacion = Counter()
    for asiento, registros in groupby(filas, key=lambda fila: tuple(fila[campo] for campo in CLAVE)):
        poblacion["base"] += 1
        lineas = list(registros)
        fechas = {fila["fecha"] for fila in lineas}
        if len(fechas) != 1 or None in fechas:
            poblacion["sin_fecha"] += 1
            continue
        fecha = fechas.pop()
        if not inicio <= fecha < fin:
            continue
        if fecha >= corte:
            poblacion["asientos"] += 1
            poblacion["lineas"] += len(lineas)
        monedas = {fila["moneda"] for fila in lineas}
        if len(monedas) != 1 or None in monedas or len(lineas) < 2:
            continue
        if any(fila["monto"] is None or fila["lado"] not in ("S", "H")
               or (fila["lado"] == "S" and fila["monto"] < 0)
               or (fila["lado"] == "H" and fila["monto"] > 0) for fila in lineas):
            continue
        if sum(fila["monto"] for fila in lineas) != 0:
            continue
        bruto = sum(fila["monto"] for fila in lineas if fila["lado"] == "S")
        lados = {"S": defaultdict(set), "H": defaultdict(set)}
        for fila in lineas:
            if fila["familia"] is None or fila["monto"] == 0:
                continue
            etiquetas = lados[fila["lado"]][fila["familia"]]
            coincidencia = PREFIJO.match((fila["cuenta"] or "").upper())
            if coincidencia:
                etiquetas.add("-".join(coincidencia.groups()))
        sector = (asiento[0], monedas.pop())
        for cargo, abono in product(lados["S"], lados["H"]):
            if cargo == abono:
                continue
            for regla in reglas.get((cargo, abono), ("Sin regla",)):
                grupo = (*sector, cargo, abono, regla)
                if fecha < corte:
                    base[grupo].append(bruto)
                    historia[(*sector, cargo)].add(asiento)
                else:
                    prueba[grupo].append((asiento, bruto, len(lineas)))
                    arista = (NOMBRES.get(cargo, cargo), NOMBRES.get(abono, abono), regla)
                    prefijos[(*arista, "Debe")].update(lados["S"][cargo])
                    prefijos[(*arista, "Haber")].update(lados["H"][abono])
    return base, prueba, historia, prefijos, poblacion


def resumir(conexion, calidad, inicio, corte, fin, minimo):
    base, prueba, historia, prefijos, poblacion = extraer_relaciones(conexion, inicio, corte, fin)
    if poblacion["base"] != calidad["asientos"]:
        raise ValueError("El universo de asientos no reconcilia con el piloto anterior.")

    sociedades = {
        fila[0]: f"Sociedad {i}" for i, fila in enumerate(
            conexion.execute("SELECT DISTINCT sociedad FROM asientos_preparados ORDER BY sociedad"), start=1,
        )
    }
    relaciones = defaultdict(lambda: defaultdict(set))
    totales = defaultdict(set)
    cohortes = []
    for grupo, observaciones in sorted(prueba.items()):
        sociedad, moneda, cargo, abono, regla = grupo
        montos = sorted(base[grupo])
        limites, estado = caja(montos, minimo)
        q1, q3, alto, extremo = limites or (None, None, None, None)
        caja_log = caja([math.log1p(importe / 100) for importe in montos], minimo)[0]
        historial_cargo = len(historia[(sociedad, moneda, cargo)])
        nuevo = not montos and historial_cargo >= minimo
        raro = bool(montos) and historial_cargo >= MINIMO_EMPIRICO and len(montos) * 100 <= historial_cargo
        comparable_empirico = len(montos) >= MINIMO_EMPIRICO
        arista = (NOMBRES.get(cargo, cargo), NOMBRES.get(abono, abono), regla)
        registros = relaciones[arista]
        segmento = defaultdict(set)
        for asiento, monto, lineas in observaciones:
            segmento["count"].add(asiento)
            if lineas > 2:
                segmento["ambiguous"].add(asiento)
            if nuevo:
                segmento["novel"].add(asiento)
            if raro:
                segmento["rare"].add(asiento)
            if limites is not None:
                segmento["comparable"].add(asiento)
                if monto > alto:
                    segmento["unusual"].add(asiento)
                if monto > extremo:
                    segmento["extreme"].add(asiento)
            if caja_log is not None and math.log1p(monto / 100) > caja_log[2]:
                segmento["log_unusual"].add(asiento)
            if comparable_empirico:
                segmento["empirical_comparable"].add(asiento)
                mayores_o_iguales = len(montos) - bisect_left(montos, monto)
                if 100 * (mayores_o_iguales + 1) <= len(montos) + 1:
                    segmento["empirical"].add(asiento)
                    if limites is not None and monto > alto:
                        segmento["both_amount_methods"].add(asiento)
        for categoria, valores in segmento.items():
            registros[categoria].update(valores)
            totales[categoria].update(valores)
        cohortes.append({
            "source": arista[0], "target": arista[1], "rule": regla, "currency": moneda,
            "cohort": f"{sociedades[sociedad]} · {arista[0]} a {arista[1]}",
            "n": len(montos), "scored": len(segmento["count"]),
            "q1": None if q1 is None else round(q1 / 100, 2),
            "q3": None if q3 is None else round(q3 / 100, 2), "lower": None,
            "upper": None if alto is None else round(alto / 100, 2),
            "upper3": None if extremo is None else round(extremo / 100, 2),
            "outliers": None if limites is None else len(segmento["unusual"]),
            "outliers3": None if limites is None else len(segmento["extreme"]),
            "log_outliers": None if caja_log is None else len(segmento["log_unusual"]),
            "empiricalOutliers": len(segmento["empirical"]) if comparable_empirico else None,
            "historicalChargeCount": historial_cargo,
            "historicalPairShare": round(len(montos) / historial_cargo, 5) if historial_cargo else None,
            "novel": len(segmento["novel"]), "rare": len(segmento["rare"]), "status": estado,
        })

    edges = []
    for arista, valores in relaciones.items():
        cargo, abono, regla = arista
        edges.append({
            "source": cargo, "target": abono, "rule": regla,
            **{m: len(valores[m]) for m in MEDIDAS},
            "prefixes": [
                {"side": lado, "name": etiqueta, "count": conteo}
                for lado in ("Debe", "Haber")
                for etiqueta, conteo in sorted(prefijos[(*arista, lado)].items(), key=lambda item: (-item[1], item[0]))[:3]
            ],
        })
    edges.sort(key=lambda item: (-item["count"], item["source"], item["target"], item["rule"]))
    assert len(totales["extreme"]) <= len(totales["unusual"]) <= len(totales["comparable"])
    assert len(totales["empirical"]) <= len(totales["empirical_comparable"])
    general = {m: len(totales[m]) for m in MEDIDAS}
    if general["count"] > poblacion["asientos"]:
        raise ValueError("Las relaciones exceden el total de asientos del periodo.")
    return {
        "meta": {
            "label": "FEMSA · Muestra académica sintética", "transactions": poblacion["asientos"], "lines": poblacion["lineas"],
            "baseTransactions": calidad["asientos"], "baseLines": calidad["lineas_importadas"],
            "timeline": {"start": inicio, "cut": corte, "endExclusive": fin}, "minimum": minimo,
            "empiricalMinimum": MINIMO_EMPIRICO,
            "rules": [fila[0] for fila in conexion.execute("SELECT regla_id FROM config_reglas ORDER BY regla_id")] + ["Sin regla"],
            "summary": {**general, "without_relation": poblacion["asientos"] - general["count"],
                        "without_iqr": general["count"] - general["comparable"], "without_date": poblacion["sin_fecha"]},
            "notes": [
                "Cada arco muestra asientos distintos con cargo y abono de familias diferentes.",
                "El importe es el total del Debe del asiento. No se distribuye entre posibles contrapartes.",
                "Una relación nueva estuvo ausente en el historial observado del cargo, sociedad y moneda.",
                "La señal de monto compara cohortes homogéneas y requiere historial suficiente.",
                "La cola empírica conserva empates y prioriza montos en el 1% superior del historial comparable.",
            ],
        },
        "edges": edges,
        "iqr": cohortes,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path)
    parser.add_argument("--inicio", type=date.fromisoformat, default=date(2026, 1, 1))
    parser.add_argument("--corte", type=date.fromisoformat, default=date(2026, 9, 1))
    parser.add_argument("--fin", type=date.fromisoformat, default=date(2026, 10, 1))
    parser.add_argument("--minimo", type=int, default=30)
    args = parser.parse_args()
    if not args.inicio < args.corte < args.fin or args.minimo < 4:
        parser.error("Se requiere inicio < corte < fin y al menos cuatro asientos por cohorte.")
    huella = sha256(args.archivo)
    with closing(sqlite3.connect(":memory:")) as conexion:
        calidad = preparar(args.archivo, conexion)
        data = resumir(conexion, calidad, *(d.isoformat() for d in (args.inicio, args.corte, args.fin)), args.minimo)
    if sha256(args.archivo) != huella:
        raise ValueError("El archivo fuente cambió durante la corrida.")
    data["meta"]["source_sha256"] = huella
    guardar_json(CARPETA / "grafo_femsa_datos.js", "window.FEMSA_GRAFO = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n")
    salida = StringIO(newline="")
    columnas = ["fecha_desde", "fecha_fin_exclusiva", "source", "target", "rule", *MEDIDAS]
    tabla = csv.DictWriter(salida, fieldnames=columnas, extrasaction="ignore", lineterminator="\n")
    tabla.writeheader()
    tabla.writerows(
        {"fecha_desde": args.corte, "fecha_fin_exclusiva": args.fin, **relacion}
        for relacion in data["edges"]
    )
    guardar_json(CARPETA / "grafo_femsa_powerbi.csv", salida.getvalue())
    print(json.dumps(data["meta"]["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
