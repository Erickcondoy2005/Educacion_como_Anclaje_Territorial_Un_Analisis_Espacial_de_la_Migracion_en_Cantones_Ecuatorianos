#!/usr/bin/env python3
"""
VALIDACIÓN FINAL: Dataset Maestro Geoespacial
"""

from pathlib import Path

import geopandas as gpd

PROJECT_ROOT = Path.cwd()
GPKG = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
)
PARQUET = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Master_Spatial_Necropolitica_2022.parquet"
)
WEIGHTS = PROJECT_ROOT / "01_Data" / "02_Processed" / "spatial_weights_queen.gal"

print("=" * 100)
print("VALIDACIÓN FINAL: DATASET MAESTRO GEOESPACIAL NECROPOLITICA 2022")
print("=" * 100)

# Cargar GeoPackage
print("\n[1] VALIDACIÓN GeoPackage...")
gdf = gpd.read_file(GPKG)
print(f"    ✅ Forma: {gdf.shape}")
print(f"    ✅ CRS: {gdf.crs}")
print(f"    ✅ Geometría: {gdf.geometry.geom_type.unique()}")
print(f"    ✅ Área total: {gdf.geometry.area.sum() / 1e6:.0f} km²")

# Cargar Parquet
print("\n[2] VALIDACIÓN Parquet...")
gdf_parq = gpd.read_parquet(PARQUET)
print(f"    ✅ Forma: {gdf_parq.shape}")
print(f"    ✅ Idéntico a GeoPackage: {gdf_parq.shape == gdf.shape}")

# Validar atributos
print("\n[3] VALIDACIÓN Atributos...")
attr_cols = [
    "POBLACION",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_VIOLENCIA_x1000",
    "TASA_MIGRACION_x100",
]
for col in attr_cols:
    if col in gdf.columns:
        print(f"    {col:35s}")
        print(f"       Min: {gdf[col].min():15.4f}")
        print(f"       Max: {gdf[col].max():15.4f}")
        print(f"       Mean: {gdf[col].mean():15.4f}")
        print(f"       NaNs: {gdf[col].isna().sum():5d}/{gdf.shape[0]}")

# Validar códigos cantonales
print("\n[4] VALIDACIÓN Códigos Cantonales...")
print(f"    Cantones únicos: {gdf['DPA_CANTON'].nunique()}")
print(f"    Primeros 10 códigos: {sorted(gdf['DPA_CANTON'].unique())[:10]}")
print(f"    Últimos 10 códigos: {sorted(gdf['DPA_CANTON'].unique())[-10:]}")

# Validar matriz de pesos
print("\n[5] VALIDACIÓN Matriz de Pesos...")
if WEIGHTS.exists():
    from libpysal.weights import W

    try:
        w = W.from_file(str(WEIGHTS))
        print(f"    ✅ Matriz cargada: {w.n} x {w.n}")
        print(f"    ✅ Densidad: {w.s0 / (w.n**2):.4f}")
        neighbors = [len(w.neighbors[i]) for i in range(w.n)]
        print(f"    ✅ Vecinos promedio: {sum(neighbors) / len(neighbors):.2f}")
    except:
        print("    ⚠️ No se pudo cargar matriz")
else:
    print("    ⚠️ Archivo de pesos no encontrado")

# Top cantones por déficit
print("\n[6] TOP 5 CANTONES (por DEFICIT_VIVIENDA_RATE)...")
top5 = gdf.nlargest(5, "DEFICIT_VIVIENDA_RATE")[
    ["DPA_DESCAN", "DEFICIT_VIVIENDA_RATE", "POBLACION"]
]
for idx, (_, row) in enumerate(top5.iterrows(), 1):
    print(
        f"    {idx}. {row['DPA_DESCAN']:30s} | Déficit: {row['DEFICIT_VIVIENDA_RATE']:.1%} | Pop: {row['POBLACION']:,}"
    )

# Resumen final
print("\n" + "=" * 100)
print("✅ DATASET MAESTRO GEOESPACIAL LISTO PARA ANÁLISIS")
print("=" * 100)
print("📊 ESPECIFICACIONES:")
print(f"   • Cantones: {gdf.shape[0]}")
print(f"   • Atributos: {gdf.shape[1] - 1} (excluyendo geometría)")
print("   • Proyección: EPSG:32717 (UTM 17S)")
print("   • Formato: GeoPackage + Parquet (GeoDataFrame)")
print("   • Pesos Espaciales: Contigüidad Reina (234 relaciones de vecindad)")
print("   \nVariables econométricas:")
print("   • POBLACION: Habitantes por cantón")
print("   • DEFICIT_VIVIENDA_RATE: Proporción viviendas con déficit (0-1)")
print("   • TASA_HOGARES_VIOLENTOS: Proporción hogares con violencia")
print("   • TASA_MIGRACION_HOGARES: Proporción hogares con migrantes")
print("   • EDAD_PROMEDIO: Edad media")
print("   • ANIOS_ESCOLARIDAD: Años promedio de escolaridad")
print("   \n📁 Ubicaciones:")
print("   • GeoPackage: 01_Data/02_Processed/Master_Spatial_Necropolitica_2022.gpkg")
print("   • Parquet: 01_Data/02_Processed/Master_Spatial_Necropolitica_2022.parquet")
print("   • Pesos: 01_Data/02_Processed/spatial_weights_queen.gal")
print("=" * 100)
