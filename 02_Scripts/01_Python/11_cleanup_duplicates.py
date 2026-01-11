#!/usr/bin/env python3
"""
LIMPIEZA FINAL: Eliminar columnas duplicadas y mantener atributos correctos
"""

from pathlib import Path

import geopandas as gpd

PROJECT_ROOT = Path.cwd()
GPKG_INPUT = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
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
print("LIMPIEZA DE COLUMNAS DUPLICADAS")
print("=" * 100)

# Cargar
gdf = gpd.read_file(GPKG_INPUT)
print(f"\nColumnas originales ({gdf.shape[1]}):")
for col in gdf.columns:
    print(f"  - {col}")

# Crear GeoDataFrame limpio manteniendo solo _y (atributos correctos)
cols_to_keep = [
    "DPA_CANTON",
    "DPA_DESCAN",
    "DPA_DESPRO",
    "SUPERFICIE",
    "CENTROID_X",
    "CENTROID_Y",
    "geometry",
]

# Mapear _y a nombres base
attr_cols = [
    "POBLACION",
    "TASA_HOGARES_VIOLENTOS",
    "TASA_MIGRACION_HOGARES",
    "DEFICIT_VIVIENDA_RATE",
    "EDAD_PROMEDIO",
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "TASA_MIGRACION_x100",
]

for col in attr_cols:
    if f"{col}_y" in gdf.columns:
        cols_to_keep.append((f"{col}_y", col))

# Seleccionar columnas
gdf_clean = gdf[
    [
        "DPA_CANTON",
        "DPA_DESCAN",
        "DPA_DESPRO",
        "SUPERFICIE",
        "CENTROID_X",
        "CENTROID_Y",
        "geometry",
    ]
    + [f"{col}_y" for col in attr_cols if f"{col}_y" in gdf.columns]
].copy()

# Renombrar columnas _y
rename_map = {f"{col}_y": col for col in attr_cols if f"{col}_y" in gdf.columns}
gdf_clean = gdf_clean.rename(columns=rename_map)

print(f"\nColumnas después de limpiar ({gdf_clean.shape[1]}):")
for col in gdf_clean.columns:
    dtype = gdf_clean[col].dtype
    non_null = gdf_clean[col].notna().sum() if col != "geometry" else gdf_clean.shape[0]
    print(
        f"  - {col:35s} | {str(dtype):15s} | Válidos: {non_null}/{gdf_clean.shape[0]}"
    )

# Exportar
gdf_clean.to_file(OUTPUT_GPKG, driver="GPKG")
print(f"\n✅ GeoPackage limpio: {OUTPUT_GPKG.name}")

gdf_clean.to_parquet(OUTPUT_PARQUET)
print(f"✅ Parquet limpio: {OUTPUT_PARQUET.name}")

print(
    f"\n✅ Dataset maestro: {gdf_clean.shape[0]} cantones con {gdf_clean.shape[1] - 1} atributos"
)
print("=" * 100)
