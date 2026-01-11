#!/usr/bin/env python3
from pathlib import Path

import geopandas as gpd

GEO_PARQUET = Path("01_Data/02_Processed/Parquet_Base/cantones_geo.parquet")

gdf = gpd.read_parquet(GEO_PARQUET)
print(f"Shape: {gdf.shape}")
print("\nPrimeras 10 filas de DPA_CANTON:")
print(gdf[["DPA_CANTON", "DPA_DESCAN"]].head(10))

print(f"\nValores únicos en DPA_CANTON: {gdf['DPA_CANTON'].unique()[:20]}")
print(f"Total únicos: {gdf['DPA_CANTON'].nunique()}")

print("\nValor counts DPA_CANTON:")
print(gdf["DPA_CANTON"].value_counts().head(10))

# Verificar tipos de dato
print(f"\nDPA_CANTON dtype: {gdf['DPA_CANTON'].dtype}")
print("Primeros valores como repr:")
for i, val in enumerate(gdf["DPA_CANTON"].head(5)):
    print(f"  {i}: {repr(val)}")
