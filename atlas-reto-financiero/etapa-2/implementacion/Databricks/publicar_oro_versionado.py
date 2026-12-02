"""Publicación versionada de las vistas del piloto Atlas en tablas Delta.

Ejecutar en la sesión que generó las vistas, después de sus comprobaciones.
Importar o ejecutar este archivo y llamar a ``publicar_oro`` con los argumentos
explícitos. El esquema ya debe existir y tener permisos apropiados para los datos.

El manifiesto ``<id>_publicacion`` se crea al final y es la señal de que el lote
pasó las comprobaciones. Los consumidores deben consultar únicamente lotes con
manifiesto. Una interrupción puede dejar tablas parciales. En ese caso se requiere
otro identificador o que el propietario limpie el lote por sus medios.
"""

import re
from datetime import datetime, timezone


def publicar_oro(spark, esquema, identificador, modo, configuracion, huella_fuente):
    """Publica un lote inmutable o verifica un lote completo existente.

    ``huella_fuente`` es el SHA-256 calculado sobre el archivo de entrada. En modo
    DEMO debe ser la huella de la versión del fixture utilizado. La función trata
    la huella como dato aportado por el ejecutor y no vuelve a calcularla.
    Las vistas deben proceder de un corte estable durante toda la publicación.
    En modo VOLUMEN, la huella corresponde al conjunto de entradas mediante un
    procedimiento de hash compuesto previamente documentado por el ejecutor.
    """
    from pyspark.sql import functions as F

    if not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", esquema):
        raise ValueError("Indica un catálogo y esquema existentes en minúsculas.")
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,30}", identificador):
        raise ValueError("Indica un identificador de 3 a 31 caracteres en minúsculas.")
    if modo not in {"DEMO", "EXCEL", "VOLUMEN"}:
        raise ValueError("El modo debe ser DEMO, EXCEL o VOLUMEN.")
    if not isinstance(configuracion, str) or not configuracion.strip():
        raise ValueError("Indica la versión de configuración utilizada.")
    if not isinstance(huella_fuente, str) or not re.fullmatch(r"[0-9a-f]{64}", huella_fuente):
        raise ValueError("Proporciona la huella SHA-256 de la fuente en minúsculas.")

    vistas = {
        "asientos": "femsa_oro_asientos" if modo == "DEMO" else "femsa_oro_asientos_volumen",
        "evaluaciones": "femsa_oro_evaluaciones",
        "lineas": "femsa_oro_lineas",
        "motivos": "femsa_oro_motivos",
        "resumen": "femsa_oro_resumen",
    }
    prefijo = f"{esquema}.{identificador}"
    destinos = {nombre: f"{prefijo}_{nombre}" for nombre in vistas}
    estado = f"{prefijo}_inicio"
    manifiesto = f"{prefijo}_publicacion"

    # Un manifiesto existente es el único marcador de publicación completa.
    if spark.catalog.tableExists(manifiesto):
        datos = spark.table(manifiesto).collect()
        if len(datos) != len(vistas) or {r.objeto for r in datos} != set(vistas):
            raise RuntimeError("El manifiesto existente está incompleto o contiene objetos inesperados.")
        for fila in datos:
            if (fila.modo, fila.configuracion, fila.huella_fuente, fila.tabla) != (
                modo, configuracion, huella_fuente, destinos[fila.objeto]
            ):
                raise RuntimeError("El identificador ya corresponde a otra publicación.")
            if not spark.catalog.tableExists(fila.tabla) or spark.table(fila.tabla).count() != fila.filas:
                raise RuntimeError("La publicación existente no concilia con su manifiesto.")
        return manifiesto

    ocupadas = [t for t in [estado, *destinos.values()] if spark.catalog.tableExists(t)]
    if ocupadas:
        raise FileExistsError("El identificador pertenece a un lote parcial o en curso; utiliza otro.")

    marcos = {}
    for nombre, vista in vistas.items():
        if not spark.catalog.tableExists(vista):
            raise RuntimeError(f"Falta la vista temporal {vista}; ejecuta primero el piloto.")
        marcos[nombre] = spark.table(vista)
    conteos = {nombre: marco.count() for nombre, marco in marcos.items()}
    asientos, evaluaciones, lineas = (marcos[n] for n in ("asientos", "evaluaciones", "lineas"))
    if conteos["asientos"] == 0 or conteos["lineas"] == 0:
        raise RuntimeError("El lote no tiene asientos o líneas para publicar.")
    if not spark.catalog.tableExists("femsa_bronce_movimientos"):
        raise RuntimeError("Falta la vista de origen para verificar la cobertura de líneas.")
    bronce = spark.table("femsa_bronce_movimientos")
    if conteos["lineas"] != bronce.count():
        raise RuntimeError("Las líneas publicables no reconcilian con la entrada.")
    if modo == "DEMO":
        if not spark.catalog.tableExists("femsa_fixture"):
            raise RuntimeError("Falta el fixture de demostración.")
        columnas = ["sociedad", "ejercicio", "documento", "linea", "fecha_contable", "cuenta", "moneda", "lado", "importe", "origen_prueba"]
        seleccion = [F.trim(F.col(c).cast("string")).alias(c) if c == "cuenta" else F.col(c).cast("string").alias(c) for c in columnas]
        fixture = spark.table("femsa_fixture").select(*seleccion)
        origen = bronce.select(*seleccion)
        referencia = F.col("referencia_fuente")
        marca_invalida = bronce.filter(referencia.isNull() | (referencia != "movimientos_ficticios")).limit(1).count()
        if marca_invalida or conteos["lineas"] != 27 or origen.exceptAll(fixture).limit(1).count() or fixture.exceptAll(origen).limit(1).count():
            raise RuntimeError("El origen no coincide con el fixture de DEMO.")
    else:
        referencia = F.col("referencia_fuente")
        valida = referencia.endswith(".xlsx · Registros") if modo == "EXCEL" else (referencia == "movimientos.csv")
        if bronce.filter(referencia.isNull() | ~valida | F.col("origen_prueba").isNotNull()).limit(1).count():
            raise RuntimeError("El modo solicitado no coincide con el origen de Bronce.")
    if conteos["evaluaciones"] != 5 * conteos["asientos"]:
        raise RuntimeError("Se esperaban cinco evaluaciones por asiento.")
    if asientos.filter(F.col("asiento_id").isNull()).limit(1).count():
        raise RuntimeError("Hay asientos sin identificador.")
    if asientos.groupBy("asiento_id").count().filter(F.col("count") != 1).limit(1).count():
        raise RuntimeError("La tabla de asientos contiene identificadores duplicados.")
    if evaluaciones.filter(F.col("asiento_id").isNull() | F.col("regla_id").isNull()).limit(1).count():
        raise RuntimeError("Hay evaluaciones sin asiento o regla.")
    if evaluaciones.groupBy("asiento_id", "regla_id").count().filter(F.col("count") != 1).limit(1).count():
        raise RuntimeError("Hay evaluaciones duplicadas para un asiento y regla.")
    if evaluaciones.filter(~F.col("regla_id").isin("R01", "R02", "R03", "R04", "R05")).limit(1).count():
        raise RuntimeError("Hay identificadores de regla ajenos a la configuración piloto.")
    for nombre in ("evaluaciones", "lineas", "motivos"):
        if marcos[nombre].filter(F.col("asiento_id").isNull()).limit(1).count():
            raise RuntimeError(f"Hay filas sin asiento en {nombre}.")
        if marcos[nombre].join(asientos.select("asiento_id"), "asiento_id", "left_anti").limit(1).count():
            raise RuntimeError(f"Hay filas de {nombre} sin asiento correspondiente.")
    if modo != "DEMO" and asientos.filter(
        F.col("origen_far_demo").isNull() | (F.col("origen_far_demo") != "SIN_CONFIRMAR")
    ).limit(1).count():
        raise RuntimeError("El origen FAR debe permanecer sin confirmar en datos de entrada.")

    # La creación exclusiva reserva el ID entre procesos concurrentes.
    iniciado = datetime.now(timezone.utc).isoformat()
    spark.sql(
        f"CREATE TABLE {estado} USING DELTA AS SELECT :id AS id, :inicio AS iniciado_utc",
        args={"id": identificador, "inicio": iniciado},
    )
    for nombre, vista in vistas.items():
        spark.sql(f"CREATE TABLE {destinos[nombre]} USING DELTA AS SELECT * FROM {vista}")
        if spark.table(destinos[nombre]).count() != conteos[nombre]:
            raise RuntimeError(f"Las filas publicadas de {nombre} no coinciden con la vista.")

    terminado = datetime.now(timezone.utc).isoformat()
    filas_manifiesto = [
        (nombre, destinos[nombre], conteos[nombre], modo, configuracion, huella_fuente, iniciado, terminado)
        for nombre in vistas
    ]
    esquema_manifiesto = (
        "objeto STRING, tabla STRING, filas LONG, modo STRING, configuracion STRING, "
        "huella_fuente STRING, iniciado_utc STRING, terminado_utc STRING"
    )
    manifiesto_temporal = f"femsa_manifiesto_{identificador}"
    spark.createDataFrame(filas_manifiesto, esquema_manifiesto).createOrReplaceTempView(manifiesto_temporal)
    spark.sql(f"CREATE TABLE {manifiesto} USING DELTA AS SELECT * FROM {manifiesto_temporal}")
    return manifiesto
