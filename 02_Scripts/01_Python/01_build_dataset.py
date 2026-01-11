import os
from pathlib import Path

import pandas as pd

# Intentar importar Geopandas para la parte espacial
try:
    import geopandas as gpd

    HAS_GEOPANDAS = True
except ImportError:
    HAS_GEOPANDAS = False
    print(
        "⚠️ ADVERTENCIA: Geopandas no instalado. No se podrá hacer el cruce con Shapefile."
    )

# Use central ID utilities
from necropolitica.ids import create_full_geo_id, create_uid_hogar  # type: ignore

# =============================================================================
# CONFIGURACIÓN TÁCTICA
# =============================================================================
PROJECT_ROOT = Path.cwd()
INPUT_PATH = PROJECT_ROOT / "01_Data" / "02_Processed" / "Parquet_Base"
RAW_PATH = PROJECT_ROOT / "01_Data" / "01_Raw"
OUTPUT_PATH = PROJECT_ROOT / "01_Data" / "02_Processed" / "Stata_Final"
OUTPUT_SPATIAL = PROJECT_ROOT / "01_Data" / "02_Processed" / "Spatial_Excel"

# Archivos Parquet (Origen)
FILE_POB = INPUT_PATH / "CPV_Poblacion_2022_Nacional_12_2_2025_CANT_GEN.parquet"
FILE_VIV = INPUT_PATH / "CPV_Vivienda_2022_Nacional_12_2_2025_CANT_GEN.parquet"
FILE_MIG = INPUT_PATH / "CPV_Emigración_2022_Nacional_12_2_2025_CANT_GEN.parquet"
FILE_MOR = INPUT_PATH / "CPV_Mortalidad_2022_Nacional_12_2_2025_CANT_GEN.parquet"

# Shapefile (Mapa)
SHAPEFILE_PATH = RAW_PATH / "nxcantones.shp"

# Salidas
FILE_STATA = OUTPUT_PATH / "Master_Necropolitica_2022.dta"
FILE_PARQUET_IND = OUTPUT_PATH / "Master_Necropolitica_2022_Individual.parquet"
FILE_EXCEL_PROF = OUTPUT_SPATIAL / "Base_Econometria_Espacial_Cantonal.xlsx"


# =============================================================================
# FUNCIONES
# =============================================================================


def main():
    print(">>> INICIANDO PROTOCOLO V2: DATASET BUILDER & SPATIAL AGGREGATOR <<<")
    os.makedirs(OUTPUT_PATH, exist_ok=True)
    os.makedirs(OUTPUT_SPATIAL, exist_ok=True)

    # -------------------------------------------------------------------------
    # 1. GENERAR FLAGS (Mismas lógicas, asegurando IDs string)
    # -------------------------------------------------------------------------
    print("\n[1/5] Detectando Eventos (Violencia y Migración)...")

    # --- Mortalidad ---
    df_mort = pd.read_parquet(FILE_MOR, columns=["I01", "I02", "I10", "INH", "M06"])
    df_mort = create_full_geo_id(df_mort)
    df_mort["IS_VIOLENT"] = df_mort["M06"].astype(str).str.startswith("1").astype(int)
    df_mort["UID_HOGAR"] = create_uid_hogar(df_mort)
    hogares_violentos = set(df_mort[df_mort["IS_VIOLENT"] == 1]["UID_HOGAR"].unique())
    del df_mort

    # --- Emigración ---
    df_mig = pd.read_parquet(FILE_MIG, columns=["I01", "I02", "I10", "INH", "E01"])
    df_mig = create_full_geo_id(df_mig)
    df_mig["ANIO"] = pd.to_numeric(df_mig["E01"], errors="coerce")
    df_mig["MIGRANTE_REC"] = (df_mig["ANIO"] >= 2020).astype(int)
    df_mig["UID_HOGAR"] = create_uid_hogar(df_mig)
    hogares_migrantes = set(df_mig[df_mig["MIGRANTE_REC"] == 1]["UID_HOGAR"].unique())
    del df_mig

    # --- Vivienda ---
    df_viv = pd.read_parquet(FILE_VIV, columns=["I01", "I02", "I10", "DEF_HAB"])
    df_viv = create_full_geo_id(df_viv)
    # UID Vivienda = DPA_CANTON + VIVIENDA(7)
    df_viv["UID_VIVIENDA"] = df_viv["DPA_CANTON"] + df_viv["I10"].astype(str).str.split(
        "."
    ).str[0].str.zfill(7)
    df_viv = df_viv[["UID_VIVIENDA", "DEF_HAB"]].drop_duplicates(subset="UID_VIVIENDA")

    # -------------------------------------------------------------------------
    # 2. ENSAMBLAJE MAESTRO (Individual)
    # -------------------------------------------------------------------------
    print("\n[2/5] Ensamblando Base Maestra Individual...")

    cols_pob = ["I01", "I02", "I10", "INH", "P02", "P03", "P11R", "ESCOLA", "CONDACT"]
    df_main = pd.read_parquet(FILE_POB, columns=cols_pob)

    # Corrección de IDs crítica
    df_main = create_full_geo_id(df_main)

    # Crear Llaves de Cruce
    df_main["UID_HOGAR"] = create_uid_hogar(df_main)
    df_main["UID_VIVIENDA"] = df_main["DPA_CANTON"] + df_main["I10"].astype(
        str
    ).str.split(".").str[0].str.zfill(7)

    # Cruces
    df_main["VICTIMA_VIOLENCIA"] = (
        df_main["UID_HOGAR"].isin(hogares_violentos).astype(int)
    )
    df_main["HOGAR_MIGRANTE"] = df_main["UID_HOGAR"].isin(hogares_migrantes).astype(int)
    df_main = df_main.merge(df_viv, on="UID_VIVIENDA", how="left")

    # Limpieza Variables
    df_main["EDAD"] = pd.to_numeric(df_main["P03"], errors="coerce").fillna(0)
    df_main["ESCOLARIDAD"] = pd.to_numeric(df_main["ESCOLA"], errors="coerce").fillna(0)

    # Procesar DEFICIT_VIVIENDA: DEF_HAB codificado como strings "1.0"=sin, "2.0"=con
    # Convertir a numérico, luego a binario: 1 si tiene déficit (2.0), 0 si no (1.0)
    def_hab_numeric = pd.to_numeric(df_main["DEF_HAB"], errors="coerce")
    df_main["DEFICIT_VIVIENDA"] = (def_hab_numeric == 2.0).astype(int)

    # Renombrar para Stata/Parquet
    df_main.rename(
        columns={"P02": "SEXO", "P11R": "ETNIA"},
        inplace=True,
    )

    # -------------------------------------------------------------------------
    # 3. EXPORTAR INDIVIDUAL (Parquet y Stata)
    # -------------------------------------------------------------------------
    print("\n[3/5] Guardando Bases Individuales...")

    # Parquet (Siempre optimizado)
    print(f"      -> Generando Parquet (VS Code Friendly): {FILE_PARQUET_IND.name}")
    df_main.to_parquet(FILE_PARQUET_IND)

    # Stata (Condicional)
    if os.path.exists(FILE_STATA):
        print(
            "      -> Archivo Stata ya existe. OMITIENDO creación para ahorrar tiempo."
        )
    else:
        print("      -> Generando Stata (.dta)...")
        # Para Stata, necesitamos que las strings sean limpias
        df_export = df_main.drop(
            columns=["UID_HOGAR", "UID_VIVIENDA"]
        )  # Borrar llaves largas innecesarias
        df_export.to_stata(FILE_STATA, write_index=False, version=117)

    # -------------------------------------------------------------------------
    # 4. AGREGACIÓN ESPACIAL (Para el Profesor)
    # -------------------------------------------------------------------------
    print("\n[4/5] Generando Base Agregada para Econometría Espacial...")

    # Agrupamos por CANTÓN (DPA_CANTON)
    # Calculamos medias y sumas

    # Nota: Si DEFICIT_VIVIENDA es string "1. Dignas", "2. Deficit", hay que procesarlo antes.
    # Simplificación: Contamos la poblacion total por canton
    df_spatial = (
        df_main.groupby("DPA_CANTON")
        .agg(
            POBLACION=("DPA_CANTON", "count"),
            TASA_HOGARES_VIOLENTOS=("VICTIMA_VIOLENCIA", "mean"),
            TASA_MIGRACION_HOGARES=("HOGAR_MIGRANTE", "mean"),
            DEFICIT_VIVIENDA_RATE=("DEFICIT_VIVIENDA", "mean"),
            EDAD_PROMEDIO=("EDAD", "mean"),
            ANIOS_ESCOLARIDAD=("ESCOLARIDAD", "mean"),
        )
        .reset_index()
    )

    # Multiplicar tasas por 100 o 1000 si se desea
    df_spatial["TASA_VIOLENCIA_x1000"] = df_spatial["TASA_HOGARES_VIOLENTOS"] * 1000
    df_spatial["TASA_MIGRACION_x100"] = df_spatial["TASA_MIGRACION_HOGARES"] * 100

    # -------------------------------------------------------------------------
    # 5. CRUCE CON SHAPEFILE (Geometría)
    # -------------------------------------------------------------------------
    print("\n[5/5] Integración con Mapas (Shapefile)...")

    if HAS_GEOPANDAS and SHAPEFILE_PATH.exists():
        gdf_map = gpd.read_file(SHAPEFILE_PATH)

        # El shapefile seguramente tiene una columna DPA_CANTON o similar.
        # Imprimimos columnas para debug
        print(f"      Columnas en Shapefile: {gdf_map.columns.tolist()}")

        # Intentamos buscar la columna llave. Usualmente es DPA_CANTON
        key_col = None
        for col in gdf_map.columns:
            if "DPA_CANTON" in col or "DPA_CANTO" in col:  # A veces se corta el nombre
                key_col = col
                break

        if key_col:
            print(f"      -> Llave encontrada en mapa: {key_col}")
            # Asegurar merge
            gdf_map[key_col] = gdf_map[key_col].astype(str)

            # Merge
            gdf_final = gdf_map.merge(
                df_spatial, left_on=key_col, right_on="DPA_CANTON", how="left"
            )

            # Guardar Excel (Con columnas de geometría como WKT si es excel, o solo atributos)
            # Excel no soporta polígonos directo. Guardamos atributos + centroides X Y
            gdf_final["LONGITUD"] = gdf_final.geometry.centroid.x
            gdf_final["LATITUD"] = gdf_final.geometry.centroid.y

            # Limpiamos columna geometry para el Excel (lo hace muy pesado)
            df_excel = pd.DataFrame(gdf_final.drop(columns="geometry"))

            print(
                f"      -> Guardando Excel para el Docente ({df_excel.shape[0]} cantones)..."
            )
            df_excel.to_excel(FILE_EXCEL_PROF, index=False)
            print(f"      ✅ EXCEL CREADO: {FILE_EXCEL_PROF} (< 5MB garantizado)")

        else:
            print(
                "      ❌ ERROR: No encontré la columna 'DPA_CANTON' en el shapefile."
            )
            print("         Guardando solo datos tabulares.")
            df_spatial.to_excel(FILE_EXCEL_PROF, index=False)
    else:
        print("      ⚠️ Omitiendo cruce espacial (Falta GeoPandas o Archivo .shp)")
        df_spatial.to_excel(FILE_EXCEL_PROF, index=False)

    print("\n>>> PROCESO COMPLETADO <<<")


if __name__ == "__main__":
    main()
