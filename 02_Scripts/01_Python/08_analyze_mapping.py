#!/usr/bin/env python3
"""
ALTERNATIVA: Usar cantones_geo.parquet PERO recuperar DPA_CANTON desde el nombre
usando un diccionario de mapeo o directamente desde DPA_DESCAN
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

PROJECT_ROOT = Path.cwd()
GEO_PARQUET = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Parquet_Base" / "cantones_geo.parquet"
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

print("=" * 100)
print("SOLUCIÓN ALTERNATIVA: Recuperación de DPA_CANTON desde DESCAN")
print("=" * 100)

# Cargar geometrías
print("\n[1] Cargando geometrías...")
gdf_geo = gpd.read_parquet(GEO_PARQUET)
print(f"    Geometrías: {gdf_geo.shape[0]}")
print(f"    Muestra de DPA_DESCAN: {gdf_geo['DPA_DESCAN'].head(10).tolist()}")
print(f"    Únicos: {gdf_geo['DPA_DESCAN'].nunique()}")

# Cargar atributos
print("\n[2] Cargando atributos...")
df_attr = pd.read_excel(EXCEL_ATTRS)
print(f"    Atributos: {df_attr.shape[0]} cantones")
print(f"    DPA_CANTON muestra: {df_attr['DPA_CANTON'].head(10).tolist()}")

# Crear mapeo: DPA_CANTON -> DPA_DESCAN (nombre)
# Necesitamos conocer el mapeo de códigos a nombres
print("\n[3] Analizando posible mapeo DPA_CANTON...")

# Mostrar algunos valores de DPA_CANTON
print("    Valores únicos de DPA_CANTON en atributos (primeros 20):")
for idx, dpa in enumerate(sorted(df_attr["DPA_CANTON"].unique())[:20], 1):
    print(f"      {idx:2d}. {dpa}")

# Si no podemos mapear automáticamente, usamos otro enfoque:
# Agregar DPA_DESCAN de geo a atributos y luego merge por nombre + DPA_PROVIN

print("\n[4] Intentando merge por geografía similar...")

# Extraer nombre de cantón de DPA_DESCAN
gdf_geo["CANTON_NAME"] = gdf_geo["DPA_DESCAN"].str.strip().str.upper()

# Obtener provincia de DPA_PROVIN (está en geo)
gdf_geo["PROVINCIA_NAME"] = gdf_geo["DPA_DESPRO"].str.strip().str.upper()

print(f"    Provincias únicas en geo: {gdf_geo['PROVINCIA_NAME'].nunique()}")
print(f"    Primeras provincias: {gdf_geo['PROVINCIA_NAME'].unique()[:10]}")

# Crear una tabla de referencia con DPA_CANTON de atributos
print("\n[5] Creando tabla de referencia...")

# Asumir que podemos mapear por un diccionario manual o por patrón
# Por ahora, usar un acercamiento directo: grupo por DPA_DESCAN único

# Obtener los 67 cantones únicos de DPA_DESCAN
unique_cantones = gdf_geo[
    ["DPA_DESCAN", "DPA_PROVIN", "PROVINCIA_NAME", "CANTON_NAME"]
].drop_duplicates("DPA_DESCAN")
unique_cantones = unique_cantones.sort_values("DPA_PROVIN")

print(f"    Cantones únicos encontrados en geometría: {len(unique_cantones)}")
print("\n    Lista de cantones:")
for idx, (_, row) in enumerate(unique_cantones.iterrows(), 1):
    prov_code = str(row["DPA_PROVIN"]).zfill(2) if pd.notna(row["DPA_PROVIN"]) else "??"
    print(f"      {idx:2d}. {prov_code} | {row['CANTON_NAME']:30s}")

print("\n⚠️ Necesitamos el mapeo DPA_PROVIN/DPA_CANT a partir de atributos")
print("   Verificando si hay una relación con POBLACION...")

# Intentar match por población
attr_by_pop = df_attr.sort_values("POBLACION", ascending=False)[
    ["DPA_CANTON", "POBLACION"]
].head(10)
print("\n   Top 10 cantones por población (en atributos):")
print(attr_by_pop.to_string())

print("=" * 100)
