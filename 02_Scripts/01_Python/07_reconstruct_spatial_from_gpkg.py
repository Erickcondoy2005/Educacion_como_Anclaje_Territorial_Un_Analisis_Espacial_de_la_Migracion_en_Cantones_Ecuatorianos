#!/usr/bin/env python3
"""
RECONSTRUCCIÓN: Cargar geometría desde GPKG original sin fiona
"""

import warnings
from pathlib import Path

import geopandas as gpd
import pandas as pd

warnings.filterwarnings("ignore")

PROJECT_ROOT = Path.cwd()
GPKG_SOURCE = PROJECT_ROOT / "01_Data" / "01_Raw" / "BNCPV22.gpkg"
EXCEL_ATTRS = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Spatial_Excel"
    / "Base_Econometria_Espacial_Cantonal.xlsx"
)
OUTPUT_GPKG = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
)
OUTPUT_PARQUET = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Master_Spatial_Necropolitica_2022.parquet"
)

print("=" * 100)
print("RECONSTRUCCIÓN: Dataset Geoespacial desde GPKG Original")
print("=" * 100)

# =============================================================================
# 1. CARGAR GEOMETRÍA ORIGINAL (GPKG)
# =============================================================================
print("\n[1/4] Cargando geometría desde GPKG original...")

if not GPKG_SOURCE.exists():
    print(f"❌ FATAL: {GPKG_SOURCE} no existe")
    exit(1)

try:
    # Intentar cargar sin especificar capa (geopandas intenta la primera)
    gdf_manzanas = gpd.read_file(GPKG_SOURCE)
    print(f"    ✅ Manzanas cargadas: {gdf_manzanas.shape[0]} registros")
    print(f"    Columnas: {gdf_manzanas.columns.tolist()}")

    print("\n    Primeras filas:")
    print(gdf_manzanas[["DPAPROVIN", "DPACACANT"]].head(10))

except Exception as e:
    print(f"❌ Error cargando GPKG: {e}")
    exit(1)

# =============================================================================
# 2. CREAR CÓDIGO CANTONAL
# =============================================================================
print("\n[2/4] Creando código DPA_CANTON...")

try:
    # Búsqueda de columnas adecuadas
    print(f"    Columnas disponibles: {gdf_manzanas.columns.tolist()}")

    # Intentar encontrar provincia y cantón
    if "DPAPROVIN" in gdf_manzanas.columns and "DPACACANT" in gdf_manzanas.columns:
        gdf_manzanas["DPA_CANTON"] = gdf_manzanas["DPAPROVIN"].astype(str).str.zfill(
            2
        ) + gdf_manzanas["DPACACANT"].astype(str).str.zfill(2)
        print("    ✅ DPA_CANTON creado: DPAPROVIN + DPACACANT")
        print(f"    Primeros valores: {gdf_manzanas['DPA_CANTON'].head(10).tolist()}")
    else:
        print("❌ Columnas de provincia/cantón no encontradas")
        exit(1)

except Exception as e:
    print(f"❌ Error creando DPA_CANTON: {e}")
    exit(1)

# =============================================================================
# 3. REALIZAR DISSOLVE POR CANTÓN
# =============================================================================
print("\n[3/4] Realizando spatial dissolve por cantón...")

try:
    gdf_cantones = gdf_manzanas.dissolve(by="DPA_CANTON", aggfunc="first")
    gdf_cantones = gdf_cantones.reset_index()

    print(f"    ✅ Cantones disueltos: {gdf_cantones.shape[0]} cantones únicos")
    print(f"    Primeros DPA_CANTON: {gdf_cantones['DPA_CANTON'].head(10).tolist()}")

except Exception as e:
    print(f"❌ Error en dissolve: {e}")
    import traceback

    traceback.print_exc()
    exit(1)

# =============================================================================
# 4. CARGAR ATRIBUTOS
# =============================================================================
print("\n[4/4] Cargando atributos y realizando merge final...")

try:
    df_attrs = pd.read_excel(EXCEL_ATTRS)
    df_attrs["DPA_CANTON"] = df_attrs["DPA_CANTON"].astype(str).str.strip().str.zfill(4)

    print(f"    Atributos cargados: {df_attrs.shape[0]} cantones")
    print(
        f"    Códigos en Excel (primeros 10): {df_attrs['DPA_CANTON'].head(10).tolist()}"
    )

    # Garantizar formato
    gdf_cantones["DPA_CANTON"] = gdf_cantones["DPA_CANTON"].astype(str).str.strip()

    # Merge
    gdf_final = gdf_cantones.merge(df_attrs, on="DPA_CANTON", how="left")

    print(f"    Merge completado: {gdf_final.shape[0]} cantones con geometría")

    with_attrs = gdf_final["POBLACION"].notna().sum()
    print(f"    Cantones con atributos: {with_attrs}/{gdf_final.shape[0]}")

    if with_attrs < gdf_final.shape[0]:
        print("    Cantones SIN atributos:")
        for dpa in gdf_final[gdf_final["POBLACION"].isna()]["DPA_CANTON"]:
            print(f"      - {dpa}")

    # Exportar
    gdf_final.to_file(OUTPUT_GPKG, driver="GPKG")
    print(f"    ✅ GeoPackage: {OUTPUT_GPKG.name}")

    gdf_final.to_parquet(OUTPUT_PARQUET)
    print(f"    ✅ Parquet: {OUTPUT_PARQUET.name}")

    print("\n✅ RECONSTRUCCIÓN COMPLETADA")
    print(f"   Dataset maestro: {gdf_final.shape[0]} cantones")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback

    traceback.print_exc()
    exit(1)

print("=" * 100)
