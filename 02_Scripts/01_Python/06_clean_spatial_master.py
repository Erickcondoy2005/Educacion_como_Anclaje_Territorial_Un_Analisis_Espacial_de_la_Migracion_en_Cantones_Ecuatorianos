#!/usr/bin/env python3
"""
Limpieza y validación del Dataset Maestro Geoespacial
Objetivo: Filtrar áreas no válidas (DPA_CANTON = "0000") y verificar integridad
"""

from pathlib import Path

import geopandas as gpd

PROJECT_ROOT = Path.cwd()
GPKG_FILE = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
)

print("=" * 100)
print("LIMPIEZA Y VALIDACIÓN: Dataset Maestro Geoespacial")
print("=" * 100)

# Cargar GeoPackage
print("\n[1] Cargando GeoPackage...")
gdf = gpd.read_file(GPKG_FILE)
print(f"    Forma original: {gdf.shape}")
print(f"    Cantones únicos en DPA_CANTON: {gdf['DPA_CANTON'].nunique()}")

# Identificar filas con DPA_CANTON = "0000"
print("\n[2] Identificando áreas no válidas (DPA_CANTON = '0000')...")
invalid_rows = gdf[gdf["DPA_CANTON"] == "0000"]
print(f"    Filas con DPA_CANTON = '0000': {len(invalid_rows)}")

# Filtrar
print("\n[3] Filtrando dataset...")
gdf_clean = gdf[gdf["DPA_CANTON"] != "0000"].copy()
print(f"    Forma después de filtrar: {gdf_clean.shape}")
print(f"    Cantones válidos: {gdf_clean['DPA_CANTON'].nunique()}")

# Verificar integridad de atributos
print("\n[4] Verificando integridad de atributos...")
attr_cols = [
    "POBLACION",
    "TASA_HOGARES_VIOLENTOS",
    "TASA_MIGRACION_HOGARES",
    "DEFICIT_VIVIENDA_RATE",
    "EDAD_PROMEDIO",
    "ANIOS_ESCOLARIDAD",
]

for col in attr_cols:
    if col in gdf_clean.columns:
        non_null = gdf_clean[col].notna().sum()
        print(f"    {col:30s}: {non_null}/{len(gdf_clean)} valores válidos")

# Exportar GeoPackage limpio
output_gpkg = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Master_Spatial_Necropolitica_2022_CLEAN.gpkg"
)
print("\n[5] Exportando GeoPackage limpio...")
gdf_clean.to_file(output_gpkg, driver="GPKG")
print(f"    ✅ Guardado: {output_gpkg.name}")

# Exportar como Parquet limpio
output_parquet = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Master_Spatial_Necropolitica_2022_CLEAN.parquet"
)
gdf_clean.to_parquet(output_parquet)
print(f"    ✅ Guardado: {output_parquet.name}")

print("\n" + "=" * 100)
print("✅ LIMPIEZA COMPLETADA")
print(f"Dataset maestro: {len(gdf_clean)} cantones válidos con geometría y atributos")
print("=" * 100)
