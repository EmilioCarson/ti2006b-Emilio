// Consulta de función para Power Query. Nombrarla FEMSA_Oro.
// Anotar los datos del SQL Warehouse autorizado. La autenticación se hace en Power BI.
(salida as text) as table =>
let
    Host = "",
    RutaHTTP = "",
    Catalogo = "",
    Esquema = "",
    Prefijo = "",

    CamposAsientos = {
        {"asiento_id", type text}, {"sociedad", type text}, {"documento", type text},
        {"ejercicio", Int64.Type}, {"fecha_contable", type date}, {"moneda", type text},
        {"lineas_en_asiento", Int64.Type}, {"saldo", type number}, {"problema_datos", type text},
        {"origen_far_demo", type text}, {"contrapartes_far_demo", Int64.Type},
        {"importe_objetivo_demo", type number}, {"reglas_con_coincidencia", Int64.Type},
        {"reglas_no_evaluables", Int64.Type}
    },
    CamposEvaluaciones = {
        {"asiento_id", type text}, {"sociedad", type text}, {"documento", type text},
        {"ejercicio", Int64.Type}, {"fecha_contable", type date}, {"regla_id", type text},
        {"version_regla", Int64.Type}, {"estado_evaluacion", type text},
        {"razon_evaluacion", type text}, {"pares_regla_candidatos", Int64.Type}
    },
    CamposLineas = {
        {"asiento_id", type text}, {"sociedad", type text}, {"documento", type text},
        {"ejercicio", Int64.Type}, {"fecha_contable", type date}, {"linea", Int64.Type},
        {"cuenta", type text}, {"familia", type text}, {"moneda", type text},
        {"lado", type text}, {"importe", type number}, {"prefijo", type text},
        {"origen_prueba", type text}
    },
    Contratos = [asientos = CamposAsientos, evaluaciones = CamposEvaluaciones, lineas = CamposLineas],
    Campos = Record.Field(Contratos, salida),
    Conexion =
        if List.Contains(List.Transform({Host, RutaHTTP, Catalogo, Esquema, Prefijo}, Text.Trim), "")
        then error "Completa los datos del SQL Warehouse y de la publicación Delta del piloto."
        else DatabricksMultiCloud.Catalogs(Host, RutaHTTP, [Catalog = Catalogo, Database = Esquema, Implementation = "2.0"]),
    NivelCatalogo = Conexion{[Name = Catalogo, Kind = "Database"]}[Data],
    NivelEsquema = NivelCatalogo{[Name = Esquema, Kind = "Schema"]}[Data],
    Tabla = NivelEsquema{[Name = Prefijo & "_" & salida, Kind = "Table"]}[Data],
    Columnas = Table.SelectColumns(Tabla, List.Transform(Campos, each _{0})),
    Tipos = Table.TransformColumnTypes(Columnas, Campos, "en-US")
in
    Tipos
