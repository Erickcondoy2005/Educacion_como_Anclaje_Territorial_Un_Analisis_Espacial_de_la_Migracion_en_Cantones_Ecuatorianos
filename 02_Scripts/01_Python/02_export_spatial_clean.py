"""
SCRIPT SOBERANO 02: GENERADOR DE ENTREGABLE ESPACIAL (CLEAN VERSION)
--------------------------------------------------------------------
Propósito:  Toma la base maestra (Parquet) y el Mapa (Shapefile),
            calcula estadísticas cantonales, elimina zonas vacías
            (Zonas No Delimitadas) y genera el Excel final para el docente.
Input:      Master_Necropolitica_2022_Individual.parquet + nxcantones.shp
Output:     Base_Econometria_Espacial_Cantonal_V2_Clean.xlsx
Autor:      Arquitectura de Datos V5.4
Fecha:      2026-01-08
"""

import os
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
from necropolitica.ids import create_full_geo_id  # type: ignore

# =============================================================================
# 1. CONFIGURACIÓN TÁCTICA DE RUTAS
# =============================================================================
# Asumimos ejecución desde la raíz del proyecto
PROJECT_ROOT = Path.cwd()

# Rutas de Insumos
INPUT_PARQUET = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Stata_Final"
    / "Master_Necropolitica_2022_Individual.parquet"
)
MASTER_MAP = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Master_Cartografia_Cantones_2022.parquet"
)

# Rutas de Salida
OUTPUT_DIR = PROJECT_ROOT / "01_Data" / "02_Processed" / "Spatial_Excel"
OUTPUT_FILE = OUTPUT_DIR / "Base_Econometria_Espacial_Cantonal_V2_Clean.xlsx"
OUTPUT_PARQUET = OUTPUT_DIR / "Base_Econometria_Espacial_Cantonal_V2_Clean.parquet"


def main():
    print(">>> INICIANDO PROTOCOLO DE REFINAMIENTO ESPACIAL <<<")

    # Validaciones de existencia (Soberanía de Datos)
    if not INPUT_PARQUET.exists():
        sys.exit(
            f"❌ ERROR CRÍTICO: No se encuentra la base maestra en: {INPUT_PARQUET}"
        )

    if not MASTER_MAP.exists():
        sys.exit(
            f"❌ ERROR CRÍTICO: No se encontró el mapa de cantones en: {MASTER_MAP}"
        )

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # =========================================================================
    # 2. CARGA Y AGREGACIÓN ESTADÍSTICA
    # =========================================================================
    print(f"\n[1/4] Cargando Base Maestra: {INPUT_PARQUET.name}...")
    df_main = pd.read_parquet(INPUT_PARQUET)
    print(f"      -> Registros Individuales cargados: {len(df_main):,}")
    if {"I01", "I02"}.issubset(df_main.columns):
        df_main = create_full_geo_id(df_main)
        print(
            "      -> DPA_CANTON generado con create_full_geo_id para mantener 4 dígitos."
        )

    print("\n[2/4] Calculando Estadísticas Cantonales (Colapso Espacial)...")
    # Usar la utilidad compartida
    from necropolitica.spatial import collapse_individual_to_canton  # type: ignore

    df_spatial = collapse_individual_to_canton(df_main)

    print(f"      -> Cantones calculados: {len(df_spatial)}")

    # =========================================================================
    # 3. CRUCE CON MAPA MAESTRO Y VALIDACIÓN
    # =========================================================================
    print("\n[3/4] Fusionando datos estadísticos con el mapa maestro por atributo...")
    gdf_map = gpd.read_parquet(MASTER_MAP)
    gdf_map["DPA_CANTON"] = gdf_map["DPA_CANTON"].astype(str).str.zfill(4)
    df_spatial["DPA_CANTON"] = df_spatial["DPA_CANTON"].astype(str).str.zfill(4)

    gdf_final = gdf_map.merge(df_spatial, on="DPA_CANTON", how="left")

    total = len(gdf_final)
    matched = gdf_final["POBLACION"].notna().sum()
    print(f"      -> Cantones en mapa maestro: {total}")
    print(f"      -> Cantones con datos agregados: {matched}")
    if matched < total:
        missing = gdf_final[gdf_final["POBLACION"].isna()]["DPA_CANTON"].tolist()
        print(f"      ⚠️  Cantones sin estadísticas: {len(missing)} -> {missing}")
    else:
        print(
            "      ✅ Todos los cantones del mapa cuentan con datos agregados (match perfecto)."
        )

    # =========================================================================
    # 4. CURACIÓN Y EXPORTACIÓN FINAL
    # =========================================================================
    print("\n[4/4] Preparando entregables finales...")

    gdf_clean = gdf_final.dropna(subset=["POBLACION"]).copy()
    missing_after = gdf_final["POBLACION"].isna().sum()
    if missing_after > 0:
        print(
            f"      ⚠️  {missing_after} cantones sin datos quedan fuera de la exportación final."
        )
    else:
        print("      ✅ No se excluyó ningún cantón del entregable final.")

    gdf_clean["LONGITUD"] = gdf_clean.geometry.centroid.x
    gdf_clean["LATITUD"] = gdf_clean.geometry.centroid.y

    df_export = pd.DataFrame(gdf_clean.drop(columns="geometry"))
    df_export = df_export.sort_values(by="DPA_CANTON")
    df_export.to_excel(OUTPUT_FILE, index=False)
    gdf_clean.to_parquet(str(OUTPUT_PARQUET), index=False)

    print("\n>>> 🚀 PROCESO EXITOSO <<<")
    print(f"    Excel Docente: {OUTPUT_FILE.name} (path: {OUTPUT_FILE})")
    print(f"    Parquet Erick: {OUTPUT_PARQUET.name} (path: {OUTPUT_PARQUET})")
    print(f"    Cantones exportados (con datos): {len(df_export)}")
    print("    Listo para GeoDa / Parquet espacial.")


if __name__ == "__main__":
    main()
