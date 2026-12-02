"""Punto de entrada: prepara una tabla CSV a partir del Excel del reto."""

import argparse
from pathlib import Path

from src.limpieza import preparar_excel

RAIZ = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Preparar datos del reto financiero")
    parser.add_argument("--entrada", type=Path, default=RAIZ / "data/raw/AnalisisDeRegistros_Datos.xlsx", help="Ruta del Excel de entrada")
    args = parser.parse_args()
    tabla = RAIZ / "data/processed/registros_preparados.csv"
    reporte = RAIZ / "reports/calidad_datos.json"
    try:
        resumen = preparar_excel(args.entrada, tabla, reporte)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error al preparar los datos: {error}\n")
    print(f"Filas procesadas: {resumen['filas_procesadas']:,}")
    print(f"Documentos (clave propuesta): {resumen['documentos_unicos_clave_propuesta']:,}")
    print(f"Tabla: {tabla}\nReporte de calidad: {reporte}")


if __name__ == "__main__":
    main()
