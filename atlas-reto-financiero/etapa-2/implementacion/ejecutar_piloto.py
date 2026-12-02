"""Ejecuta el piloto local de Auditoría y registra resultados agregados."""

import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import NamedTemporaryFile


CARPETA = Path(__file__).resolve().parent
ETAPA_2 = CARPETA.parent
sys.path.insert(0, str(ETAPA_2))

from explorar_etapa2 import (  # carga y transformación verificadas en la Etapa 2
    ARCHIVO_SQL, centavos, fecha_iso, importar_libro, limpia, validar_catalogos,
)
from femsa_perfil_piloto import normalizar_rubro


def sha256(archivo):
    with archivo.open("rb") as entrada:
        return hashlib.file_digest(entrada, "sha256").hexdigest()


def cargar_configuracion(conexion, config):
    conexion.executescript("""
        CREATE TEMP TABLE config_familias (rubro TEXT PRIMARY KEY, familia TEXT NOT NULL);
        CREATE TEMP TABLE config_reglas (regla_id TEXT PRIMARY KEY, nombre TEXT NOT NULL);
        CREATE TEMP TABLE config_pares (regla_id TEXT NOT NULL, familia_a TEXT NOT NULL,
                                       familia_b TEXT NOT NULL, PRIMARY KEY (regla_id, familia_a, familia_b));
    """)
    conexion.executemany(
        "INSERT INTO config_familias VALUES (?, ?)",
        ((normalizar_rubro(rubro), familia) for familia, rubros in config["familias"].items() for rubro in rubros),
    )
    conexion.executemany(
        "INSERT INTO config_reglas VALUES (?, ?)",
        ((regla["id"], regla["nombre"]) for regla in config["reglas"]),
    )
    if not config["reglas"]:
        raise ValueError("La configuración debe contener al menos una regla.")
    for regla in config["reglas"]:
        pares = set()
        for familia_a, familia_b in regla["pares"]:
            if familia_a == familia_b or familia_a not in config["familias"] or familia_b not in config["familias"]:
                raise ValueError(f"Par de familias inválido en {regla['id']}.")
            pares.add(tuple(sorted((familia_a, familia_b))))
        if len(pares) != len(regla["pares"]) or not pares:
            raise ValueError(f"La regla {regla['id']} tiene pares repetidos o vacíos.")
        conexion.executemany(
            "INSERT INTO config_pares VALUES (?, ?, ?)",
            ((regla["id"], familia_a, familia_b) for familia_a, familia_b in regla["pares"]),
        )


def obtener_resumen(conexion, calidad, config):
    reglas = [dict(fila) for fila in conexion.execute("""
        SELECT c.regla_id, r.nombre, COUNT(*) AS asientos_en_alcance,
               SUM(c.estado = 'COINCIDENCIA') AS coincidencia,
               SUM(c.estado = 'SIN_COINCIDENCIA') AS sin_coincidencia,
               SUM(c.estado = 'NO_EVALUABLE') AS no_evaluable
        FROM gold_cobertura c JOIN config_reglas r USING (regla_id)
        GROUP BY c.regla_id, r.nombre ORDER BY c.regla_id
    """)]
    poblacion = dict(conexion.execute("""
        WITH estados_por_asiento AS (
            SELECT sociedad, ejercicio, documento, SUM(estado = 'NO_EVALUABLE') AS no_evaluables,
                   MAX(estado = 'COINCIDENCIA') AS es_candidato
            FROM gold_cobertura GROUP BY sociedad, ejercicio, documento
        )
        SELECT COUNT(*) AS asientos_en_alcance,
               COALESCE(SUM(no_evaluables = 0), 0) AS asientos_con_cobertura_completa,
               COALESCE(SUM(no_evaluables > 0), 0) AS asientos_con_cobertura_incompleta,
               COALESCE(SUM(es_candidato), 0) AS candidatos_distintos,
               COALESCE(SUM(es_candidato AND no_evaluables > 0), 0) AS candidatos_con_cobertura_incompleta
        FROM estados_por_asiento
    """).fetchone())
    cantidad_oro = conexion.execute("SELECT COUNT(*) FROM gold_lineas").fetchone()[0]
    casos_oro = conexion.execute("SELECT COUNT(*) FROM gold_casos").fetchone()[0]
    if cantidad_oro != calidad["lineas_importadas"] or casos_oro != poblacion["candidatos_distintos"]:
        raise ValueError("La capa de salida no reconcilia con líneas y casos.")
    if any(regla["asientos_en_alcance"] != calidad["asientos"] for regla in reglas):
        raise ValueError("Las reglas no cubren el universo esperado de registros.")

    causas = [dict(fila) for fila in conexion.execute("""
        SELECT motivo_no_evaluable, COUNT(*) AS evaluaciones
        FROM gold_cobertura WHERE estado = 'NO_EVALUABLE'
        GROUP BY motivo_no_evaluable ORDER BY motivo_no_evaluable
    """)]
    far_catalogo = conexion.execute("""
        SELECT COUNT(*) FROM raw_Cat_Cuentas WHERE normalizar_rubro(Rubro) = 'proveedores - far'
    """).fetchone()[0]
    far_observado = conexion.execute("""
        SELECT COUNT(*) FROM gold_lineas WHERE normalizar_rubro(rubro) = 'proveedores - far'
    """).fetchone()[0]
    return {
        "version_reglas": config["version"],
        "estado_configuracion": config["estado"],
        "escenario": config["alcance"],
        "calidad": dict(calidad),
        "poblacion": poblacion,
        "estados_por_regla": reglas,
        "causas_no_evaluables": causas,
        "origen_far": {
            "cuentas_en_catalogo": far_catalogo,
            "lineas_con_rubro_far": far_observado,
            "estado": "NO_EVALUABLE",
            "porcentaje_fuera_de_far": None,
            "motivo": config["flujos_pendientes"]["FAR"],
        },
        "otros_flujos_pendientes": {
            id_regla: motivo for id_regla, motivo in config["flujos_pendientes"].items() if id_regla != "FAR"
        },
    }


def ejecutar(archivo, config):
    with closing(sqlite3.connect(":memory:")) as conexion:
        conexion.row_factory = sqlite3.Row
        for funcion in (limpia, fecha_iso, centavos, normalizar_rubro):
            conexion.create_function(funcion.__name__, 1, funcion, deterministic=True)
        importar_libro(conexion, archivo)
        validar_catalogos(conexion)
        conexion.executescript(ARCHIVO_SQL.read_text(encoding="utf-8"))
        calidad = conexion.execute("""
            SELECT lineas_importadas, lineas_preparadas, lineas_con_clave_incompleta,
                   asientos, sociedades_observadas, fecha_contable_min, fecha_contable_max,
                   lineas_sin_ambos_campos_unidad
            FROM controles_calidad
        """).fetchone()
        if not calidad["asientos"]:
            raise ValueError("El archivo no contiene asientos listos para analizar.")
        if calidad["lineas_importadas"] != calidad["lineas_preparadas"] or calidad["lineas_con_clave_incompleta"]:
            raise ValueError("El piloto se detuvo por diferencias de conteo o claves incompletas.")
        if conexion.execute("SELECT COUNT(*) FROM claves_linea_repetidas").fetchone()[0]:
            raise ValueError("El piloto se detuvo porque hay claves de línea repetidas.")

        cargar_configuracion(conexion, config)
        conexion.executescript((CARPETA / "capas_locales.sql").read_text(encoding="utf-8"))
        return obtener_resumen(conexion, calidad, config)


def guardar_json(destino, contenido):
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destino.parent, delete=False) as salida:
            temporal = Path(salida.name)
            salida.write(contenido)
        temporal.replace(destino)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("excel", type=Path, help="Libro académico AnalisisDeRegistros_Datos.xlsx")
    parser.add_argument("--salida", type=Path, help="Guardar un resumen agregado como JSON")
    args = parser.parse_args()
    ruta_config = CARPETA / "reglas_piloto.json"
    if args.salida is not None and (args.salida.suffix.lower() != ".json" or
                                    args.salida.resolve() in (ruta_config.resolve(), args.excel.resolve())):
        parser.error("La salida debe ser un archivo JSON distinto de los insumos.")
    config_bytes = ruta_config.read_bytes()
    huella = sha256(args.excel)
    resumen = ejecutar(args.excel, json.loads(config_bytes))
    if sha256(args.excel) != huella:
        raise ValueError("El Excel cambió durante la corrida. Vuelva a ejecutar con una copia estable.")
    resumen["evidencia"] = {
        "insumo_sha256": huella,
        "configuracion_sha256": hashlib.sha256(config_bytes).hexdigest(),
        "sql_preparacion_sha256": sha256(ARCHIVO_SQL),
        "sql_evaluacion_sha256": sha256(CARPETA / "capas_locales.sql"),
        "motor_local": f"SQLite {sqlite3.sqlite_version}",
    }
    contenido = json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"
    if args.salida is None:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(contenido)
    else:
        guardar_json(args.salida, contenido)
        print(f"Evidencia agregada guardada en {args.salida}")


if __name__ == "__main__":
    main()
