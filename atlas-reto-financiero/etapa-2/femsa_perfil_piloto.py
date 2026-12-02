"""Perfila el Excel sintético en memoria y entrega conteos agregados para el piloto.

Uso: python femsa_perfil_piloto.py RUTA_AL_EXCEL
Requiere openpyxl y los archivos de exploración de la Etapa 2 en este directorio.
"""

import argparse
from pathlib import Path
import sqlite3
import unicodedata

from explorar_etapa2 import (
    ARCHIVO_SQL,
    centavos,
    fecha_iso,
    importar_libro,
    limpia,
    validar_catalogos,
)


# Mapeo exploratorio del catálogo de ejemplo. Auditoría define su versión operativa.
RUBROS_PILOTO = {
    "efectivo": (
        "Efectivo", "Efectivo y equivalentes", "Caja Chica y fondo fijo",
        "Efectivo - Deposito Liquidación Vendedores",
    ),
    "ingreso": ("Ingresos", "Ventas"),
    "gasto": ("Gastos", "Gastos de Administracion", "Otros Gastos"),
    "activo": (
        "Clientes", "Inventarios", "Activo fijo", "Propiedad, Planta y Equipo", "Terrenos",
    ),
    "pasivo": ("Pasivos", "Proveedores", "Proveedores - FAR"),
    "provision": ("Provisiones", "Provisiones Nómina"),
}


def normalizar_rubro(valor):
    sin_acentos = unicodedata.normalize("NFKD", valor or "")
    texto = "".join(caracter for caracter in sin_acentos if not unicodedata.combining(caracter))
    return " ".join(texto.casefold().split())


def preparar_vistas(conexion):
    conexion.create_function("normalizar_rubro", 1, normalizar_rubro, deterministic=True)
    conexion.execute("CREATE TEMP TABLE rubros_piloto (rubro TEXT PRIMARY KEY, familia TEXT)")
    conexion.executemany(
        "INSERT INTO rubros_piloto VALUES (?, ?)",
        (
            (normalizar_rubro(rubro), familia)
            for familia, rubros in RUBROS_PILOTO.items()
            for rubro in rubros
        ),
    )
    conexion.executescript("""
        CREATE TEMP TABLE lineas_piloto AS
        SELECT m.sociedad, m.ejercicio, m.documento, m.linea_asiento, m.cuenta,
               normalizar_rubro(m.rubro) AS rubro, r.familia,
               m.debe_haber, m.importe_local_centavos AS importe
        FROM movimientos_preparados m
        LEFT JOIN rubros_piloto r ON normalizar_rubro(m.rubro) = r.rubro;

        CREATE INDEX lineas_piloto_asiento ON lineas_piloto (sociedad, ejercicio, documento);

        CREATE TEMP VIEW presencia_far AS
        SELECT sociedad, ejercicio, documento,
               MAX(rubro = 'proveedores - far') AS cuenta_far,
               MAX(rubro = 'proveedores') AS cuenta_proveedores
        FROM lineas_piloto
        GROUP BY sociedad, ejercicio, documento;

        CREATE TEMP TABLE coincidencias AS
        WITH reglas (regla, familia_a, familia_b) AS (
            VALUES ('R01', 'efectivo', 'ingreso'),
                   ('R02', 'efectivo', 'gasto'),
                   ('R03', 'activo', 'gasto'),
                   ('R04', 'pasivo', 'ingreso'),
                   ('R04', 'provision', 'ingreso'),
                   ('R05', 'activo', 'provision')
        )
        SELECT DISTINCT r.regla, a.sociedad, a.ejercicio, a.documento
        FROM lineas_piloto a
        JOIN reglas r ON r.familia_a = a.familia
        JOIN lineas_piloto b ON b.sociedad = a.sociedad AND b.ejercicio = a.ejercicio
                            AND b.documento = a.documento AND b.familia = r.familia_b
                            AND b.linea_asiento <> a.linea_asiento
        WHERE (a.debe_haber = 'S' AND a.importe > 0 AND b.debe_haber = 'H' AND b.importe < 0)
           OR (a.debe_haber = 'H' AND a.importe < 0 AND b.debe_haber = 'S' AND b.importe > 0);
    """)


def mostrar(conexion, titulo, sql):
    print(titulo)
    for fila in conexion.execute(sql):
        print("  " + " | ".join(str(valor) for valor in fila))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path, help="Libro sintetico AnalisisDeRegistros_Datos.xlsx")
    argumentos = parser.parse_args()

    with sqlite3.connect(":memory:") as conexion:
        conexion.create_function("limpia", 1, limpia, deterministic=True)
        conexion.create_function("fecha_iso", 1, fecha_iso, deterministic=True)
        conexion.create_function("centavos", 1, centavos, deterministic=True)
        importar_libro(conexion, argumentos.archivo)
        validar_catalogos(conexion)
        conexion.executescript(ARCHIVO_SQL.read_text(encoding="utf-8"))
        calidad = conexion.execute("SELECT lineas_importadas, lineas_preparadas, asientos FROM controles_calidad").fetchone()
        repetidas = conexion.execute("SELECT COUNT(*) FROM claves_linea_repetidas").fetchone()[0]
        if calidad[0] != calidad[1] or repetidas or conexion.execute(
            "SELECT COUNT(*) FROM controles_calidad WHERE lineas_con_clave_incompleta > 0"
        ).fetchone()[0]:
            raise ValueError("Verifique la integridad de las claves antes de perfilar.")

        preparar_vistas(conexion)
        print(f"Integridad | {calidad[0]} lineas fuente | {calidad[1]} lineas preparadas | {calidad[2]} asientos")
        mostrar(conexion, "Lineas por familia exploratoria", """
            SELECT COALESCE(familia, 'sin familia piloto'), COUNT(*)
            FROM lineas_piloto GROUP BY familia ORDER BY 2 DESC
        """)
        mostrar(conexion, "Presencia en cuentas (solo FAR | solo Proveedores | ambas | ninguna)", """
            SELECT SUM(cuenta_far = 1 AND cuenta_proveedores = 0),
                   SUM(cuenta_far = 0 AND cuenta_proveedores = 1),
                   SUM(cuenta_far = 1 AND cuenta_proveedores = 1),
                   SUM(cuenta_far = 0 AND cuenta_proveedores = 0)
            FROM presencia_far
        """)
        mostrar(conexion, "Asientos candidatos por regla (dos lados, con mapeo exploratorio)", """
            WITH lista (regla) AS (VALUES ('R01'), ('R02'), ('R03'), ('R04'), ('R05'))
            SELECT l.regla, COUNT(c.regla), SUM(CASE WHEN a.lineas > 2 THEN 1 ELSE 0 END)
            FROM lista l LEFT JOIN coincidencias c ON c.regla = l.regla
            LEFT JOIN asientos_preparados a ON a.sociedad = c.sociedad AND a.ejercicio = c.ejercicio
                                         AND a.documento = c.documento
            GROUP BY l.regla ORDER BY l.regla
        """)
        mostrar(conexion, "Asientos candidatos sin contar dos veces entre reglas", """
            SELECT COUNT(*) FROM (SELECT DISTINCT sociedad, ejercicio, documento FROM coincidencias)
        """)


if __name__ == "__main__":
    main()
