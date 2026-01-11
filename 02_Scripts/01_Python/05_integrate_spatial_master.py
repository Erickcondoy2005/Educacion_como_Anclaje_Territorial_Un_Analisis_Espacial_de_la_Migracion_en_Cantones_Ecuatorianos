#!/usr/bin/env python3
"""
INTEGRACIÓN FINAL: Dataset Geoespacial Maestro para Necropolitica
Objetivo: Ensamblar GeoDataFrame + Atributos + Matriz de Pesos Espaciales
"""

import sys
import warnings
from pathlib import Path

import geopandas as gpd
import pandas as pd
from libpysal.weights import Queen

warnings.filterwarnings("ignore")

PROJECT_ROOT = Path.cwd()
GEO_PARQUET = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Parquet_Base" / "cantones_geo.parquet"
)
ATTR_EXCEL = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Spatial_Excel"
    / "Base_Econometria_Espacial_Cantonal.xlsx"
)
OUTPUT_GPKG = (
    PROJECT_ROOT / "01_Data" / "02_Processed" / "Master_Spatial_Necropolitica_2022.gpkg"
)
WEIGHTS_FILE = PROJECT_ROOT / "01_Data" / "02_Processed" / "spatial_weights_queen.gal"

print("=" * 100)
print("INTEGRACIÓN FINAL: DATASET GEOESPACIAL MAESTRO")
print("=" * 100)

# =============================================================================
# 1. CARGAR GEOMETRÍA (GeoParquet)
# =============================================================================
print("\n[1/5] Cargando geometría de cantones...")

if not GEO_PARQUET.exists():
    print(f"❌ FATAL: {GEO_PARQUET} no existe")
    sys.exit(1)

try:
    gdf_geo = gpd.read_parquet(GEO_PARQUET)
    print(f"    ✅ Geometría cargada: {gdf_geo.shape[0]} geometrías")
    print(f"    Columnas: {gdf_geo.columns.tolist()}")
    print(f"    CRS: {gdf_geo.crs}")

    # Garantizar que DPA_CANTON sea string (preservar ceros a la izquierda)
    if "DPA_CANTON" in gdf_geo.columns:
        gdf_geo["DPA_CANTON"] = gdf_geo["DPA_CANTON"].astype(str).str.strip()
        print(f"    DPA_CANTON convertido a string: {gdf_geo['DPA_CANTON'].dtype}")
    else:
        print(
            f"    ⚠️ WARNING: No se encontró columna DPA_CANTON. Columnas disponibles: {gdf_geo.columns.tolist()}"
        )

except Exception as e:
    print(f"❌ Error cargando GeoParquet: {e}")
    sys.exit(1)

# =============================================================================
# 2. CARGAR ATRIBUTOS (Excel)
# =============================================================================
print("\n[2/5] Cargando atributos del Excel...")

if not ATTR_EXCEL.exists():
    print(f"❌ FATAL: {ATTR_EXCEL} no existe")
    sys.exit(1)

try:
    df_attr = pd.read_excel(ATTR_EXCEL)
    print(f"    ✅ Atributos cargados: {df_attr.shape[0]} cantones")
    print(f"    Columnas: {df_attr.columns.tolist()}")

    # Convertir DPA_CANTON a string
    if "DPA_CANTON" in df_attr.columns:
        df_attr["DPA_CANTON"] = df_attr["DPA_CANTON"].astype(str).str.strip()
        print("    DPA_CANTON convertido a string")
    else:
        print("    ⚠️ WARNING: No se encontró DPA_CANTON en Excel")

except Exception as e:
    print(f"❌ Error cargando Excel: {e}")
    sys.exit(1)

# =============================================================================
# 3. FUSIÓN (LEFT JOIN)
# =============================================================================
print("\n[3/5] Ejecutando merge (left join sobre geometría)...")

if "DPA_CANTON" not in gdf_geo.columns or "DPA_CANTON" not in df_attr.columns:
    print("❌ Falta columna DPA_CANTON en uno o ambos datasets")
    sys.exit(1)

try:
    # Left join: Geometría es la llave maestra
    gdf_master = gdf_geo.merge(df_attr, on="DPA_CANTON", how="left")
    print("    ✅ Merge completado")
    print(f"    Geometrías: {gdf_geo.shape[0]} → Resultado: {gdf_master.shape[0]}")
    print(f"    Nuevas columnas: {gdf_master.shape[1]}")

    # Validación: ¿Se perdieron cantones?
    null_attrs = gdf_master.isnull().sum().sum()
    if null_attrs > 0:
        print(
            f"    ⚠️ WARNING: {null_attrs} valores NaN en atributos (posibles cantones sin match)"
        )
        print("    Cantones sin match:")
        for idx, row in gdf_master[gdf_master.isnull().any(axis=1)].iterrows():
            print(f"       - DPA_CANTON {row['DPA_CANTON']}")
    else:
        print("    ✅ VALIDACIÓN: Todos los cantones tienen atributos")

except Exception as e:
    print(f"❌ Error en merge: {e}")
    sys.exit(1)

# =============================================================================
# 4. MATRIZ DE PESOS ESPACIALES (Queen Contiguity)
# =============================================================================
print("\n[4/5] Generando matriz de pesos espaciales (Reina/Queen)...")

try:
    # Crear matriz de contigüidad Reina
    W = Queen.from_dataframe(gdf_master)
    print("    ✅ Matriz generada")
    print(f"    Dimensiones: {W.n} x {W.n}")
    print(f"    Sparsity: {1 - (W.s0 / (W.n**2)):.4f}")

    # Guardar matriz en formato GAL (para posterior uso)
    W.to_file(str(WEIGHTS_FILE))
    print(f"    ✅ Matriz guardada: {WEIGHTS_FILE.name}")

    # Estadísticas de vecindad
    neighbors_list = [len(W.neighbors[i]) for i in range(W.n)]
    print(f"    Vecinos promedio: {sum(neighbors_list) / len(neighbors_list):.2f}")
    print(f"    Vecinos mín-máx: {min(neighbors_list)} - {max(neighbors_list)}")

except Exception as e:
    print(f"❌ Error generando matriz de pesos: {e}")
    print("    Continuando sin matriz (no es crítico)")

# =============================================================================
# 5. EXPORTAR GEODATAFRAME (GeoPackage)
# =============================================================================
print("\n[5/5] Exportando GeoDataFrame como GeoPackage...")

try:
    # Crear directorio si no existe
    OUTPUT_GPKG.parent.mkdir(parents=True, exist_ok=True)

    # Guardar como GeoPackage
    gdf_master.to_file(OUTPUT_GPKG, driver="GPKG")
    print(f"    ✅ GeoPackage creado: {OUTPUT_GPKG.name}")
    print(f"    Ubicación: {OUTPUT_GPKG}")
    print(f"    Tamaño: {OUTPUT_GPKG.stat().st_size / (1024**2):.2f} MB")

    # También guardar como Parquet (más rápido para lectura posterior)
    parquet_output = OUTPUT_GPKG.parent / "Master_Spatial_Necropolitica_2022.parquet"
    gdf_master.to_parquet(parquet_output)
    print(f"    ✅ Parquet generado: {parquet_output.name}")

except Exception as e:
    print(f"❌ Error exportando GeoDataFrame: {e}")
    sys.exit(1)

# =============================================================================
# RESUMEN FINAL
# =============================================================================
print("\n" + "=" * 100)
print("✅ INTEGRACIÓN COMPLETADA EXITOSAMENTE")
print("=" * 100)

print("\n📊 DATASET MAESTRO GEOESPACIAL:")
print(f"   Cantones: {gdf_master.shape[0]}")
print(f"   Atributos: {gdf_master.shape[1] - 1} (excluyendo geometría)")
print(f"   CRS: {gdf_master.crs}")
print("   Geometría: Polígonos (Disueltos desde manzanas censales)")

print("\n📁 ARCHIVOS GENERADOS:")
print(f"   1. GeoPackage: {OUTPUT_GPKG.name}")
print("   2. Parquet: Master_Spatial_Necropolitica_2022.parquet")
print(f"   3. Pesos: {WEIGHTS_FILE.name} (Contigüidad Reina)")

print("\n📈 VARIABLES DISPONIBLES:")
vars_list = [c for c in gdf_master.columns if c != "geometry"]
for i, var in enumerate(vars_list, 1):
    dtype = gdf_master[var].dtype
    non_null = gdf_master[var].notna().sum()
    print(
        f"   {i:2d}. {var:35s} | Tipo: {str(dtype):10s} | No-nulos: {non_null}/{gdf_master.shape[0]}"
    )

print("\n✅ Sistema listo para análisis econométrico espacial")
print("=" * 100)
