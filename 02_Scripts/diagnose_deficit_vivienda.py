# filepath: scripts/diagnose_deficit_vivienda.py
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path.cwd()
INPUT_PARQUET = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Parquet_Base"
    / "CPV_Vivienda_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
INPUT_SAV = (
    PROJECT_ROOT
    / "01_Data"
    / "01_Raw"
    / "CPV_Vivienda_2022_Nacional_12_2_2025_CANT_GEN.sav"
)

print("=" * 80)
print("DIAGNÓSTICO: DEFICIT_VIVIENDA_RATE")
print("=" * 80)

# 1. Inspeccionar SAV original
print("\n[1] Inspeccionando SAV original...")
try:
    import pyreadstat

    df_sav, meta = pyreadstat.read_sav(INPUT_SAV)
    print(f"   Columnas en SAV: {df_sav.columns.tolist()}")

    # Buscar variantes de "DEFICIT"
    deficit_cols = [c for c in df_sav.columns if "DEF" in c.upper()]
    print(f"   Columnas con 'DEF': {deficit_cols}")

    if deficit_cols:
        for col in deficit_cols:
            print(f"\n   --- {col} ---")
            print(f"       Tipo: {df_sav[col].dtype}")
            print(
                f"       Valores únicos (top 10): {df_sav[col].value_counts().head(10).to_dict()}"
            )
            print(f"       NaNs: {df_sav[col].isna().sum()}")
except Exception as e:
    print(f"   ❌ Error leyendo SAV: {e}")

# 2. Inspeccionar Parquet
print("\n[2] Inspeccionando Parquet...")
try:
    df_parq = pd.read_parquet(INPUT_PARQUET)
    print(f"   Columnas en Parquet: {df_parq.columns.tolist()}")

    deficit_cols_parq = [c for c in df_parq.columns if "DEF" in c.upper()]
    print(f"   Columnas con 'DEF': {deficit_cols_parq}")

    if deficit_cols_parq:
        for col in deficit_cols_parq:
            print(f"\n   --- {col} ---")
            print(f"       Tipo: {df_parq[col].dtype}")
            print(
                f"       Valores únicos (top 10): {df_parq[col].value_counts().head(10).to_dict()}"
            )
            print(f"       NaNs: {df_parq[col].isna().sum()}")
    else:
        print("   ⚠️ NO HAY COLUMNAS CON 'DEF' EN PARQUET")
except Exception as e:
    print(f"   ❌ Error leyendo Parquet: {e}")

# 3. Inspeccionar dataset final (Master)
print("\n[3] Inspeccionando Master final...")
try:
    master = (
        PROJECT_ROOT
        / "01_Data"
        / "02_Processed"
        / "Stata_Final"
        / "Master_Necropolitica_2022.parquet"
    )
    df_master = pd.read_parquet(master)

    if "DEFICIT_VIVIENDA" in df_master.columns:
        print("   Columna: DEFICIT_VIVIENDA")
        print(f"       Tipo: {df_master['DEFICIT_VIVIENDA'].dtype}")
        print(
            f"       Valores únicos: {df_master['DEFICIT_VIVIENDA'].value_counts().to_dict()}"
        )
        print(f"       NaNs: {df_master['DEFICIT_VIVIENDA'].isna().sum()}")
    else:
        print("   ⚠️ DEFICIT_VIVIENDA NO EXISTE EN MASTER")
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n" + "=" * 80)
