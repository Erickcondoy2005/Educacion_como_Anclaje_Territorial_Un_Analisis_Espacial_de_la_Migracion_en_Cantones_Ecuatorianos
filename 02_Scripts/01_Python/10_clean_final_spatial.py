#!/usr/bin/env python3
"""
LIMPIEZA FINAL: Filtrar dataset a los 67 cantones con atributos válidos
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd
from libpysal.weights import Queen

PROJECT_ROOT = Path.cwd()
GPKG_INPUT = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
)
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
WEIGHTS_FILE = PROJECT_ROOT / "01_Data" / "02_Processed" / "spatial_weights_queen.gal"

print("=" * 100)
print("LIMPIEZA FINAL: Selección de 67 Cantones Válidos")
print("=" * 100)

# Cargar GeoPackage
print("\n[1] Cargando GeoPackage...")
gdf = gpd.read_file(GPKG_INPUT)
print(f"    Total geometrías: {gdf.shape[0]}")

# Cargar atributos
print("\n[2] Cargando atributos...")
df_attr = pd.read_excel(EXCEL_ATTRS)
df_attr["DPA_CANTON"] = df_attr["DPA_CANTON"].astype(str).str.zfill(4)
valid_cantones = set(df_attr["DPA_CANTON"].unique())
print(f"    Cantones válidos: {len(valid_cantones)}")
print(f"    Códigos de muestra: {sorted(valid_cantones)[:10]}")

# Filtrar
print("\n[3] Filtrando a cantones válidos...")
gdf["DPA_CANTON"] = gdf["DPA_CANTON"].astype(str).str.zfill(4)
gdf_clean = gdf[gdf["DPA_CANTON"].isin(valid_cantones)].copy()
print(f"    Geometrías después de filtrar: {gdf_clean.shape[0]}")

# Merge
gdf_final = gdf_clean.merge(df_attr, on="DPA_CANTON", how="left")
print(f"    Merge completado: {gdf_final.shape[0]} cantones")
print(f"    Columnas: {gdf_final.columns.tolist()}")

# Validar
if "POBLACION" in gdf_final.columns:
    with_attrs = gdf_final["POBLACION"].notna().sum()
    print(f"    Cantones con atributos: {with_attrs}/{gdf_final.shape[0]}")
else:
    print("    ⚠️ Columna POBLACION no encontrada después de merge")
    print("    Intentando diagnóstico...")
    print(f"    Columnas en gdf_clean: {gdf_clean.columns.tolist()}")
    print(f"    Columnas en df_attr: {df_attr.columns.tolist()}")
    print(
        f"    DPA_CANTON sample en gdf_clean: {gdf_clean['DPA_CANTON'].head().tolist()}"
    )
    print(f"    DPA_CANTON sample en df_attr: {df_attr['DPA_CANTON'].head().tolist()}")

# Generar matriz de pesos
print("\n[4] Generando matriz de pesos espaciales...")
try:
    W = Queen.from_dataframe(gdf_final)
    W.to_file(str(WEIGHTS_FILE))
    print(f"    ✅ Matriz: {W.n} x {W.n} (Contigüidad Reina)")
    neighbors = [len(W.neighbors[i]) for i in range(W.n)]
    print(f"    Vecinos promedio: {sum(neighbors) / len(neighbors):.2f}")
except Exception as e:
    print(f"    ⚠️ Error generando matriz: {e}")

# Exportar
print("\n[5] Exportando resultado final...")
gdf_final.to_file(OUTPUT_GPKG, driver="GPKG")
print(f"    ✅ GeoPackage: {OUTPUT_GPKG.name}")

gdf_final.to_parquet(OUTPUT_PARQUET)
print(f"    ✅ Parquet: {OUTPUT_PARQUET.name}")

print("\n" + "=" * 100)
print("✅ DATASET MAESTRO GEOESPACIAL FINAL")
print(f"   Cantones: {gdf_final.shape[0]}")
print(f"   Atributos: {gdf_final.shape[1] - 1}")
print(f"   Proyección: {gdf_final.crs}")
print("   Geometría: Polígonos cantonales (disueltos desde manzanas)")
print(f"   Pesos: Contigüidad Reina ({WEIGHTS_FILE.name})")
print("=" * 100)
