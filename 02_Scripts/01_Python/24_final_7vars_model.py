#!/usr/bin/env python3
"""
SCRIPT 24 (v2): MODELO FINAL DE 7 VARIABLES (REVISADO)
Calcula variables faltantes en el mismo script

Y ~ Lag(Y) + ESCOLARIDAD + VIOLENCIA + DEFICIT + DESEMPLEO_REAL + DEPENDENCIA + ACCESO_INTERNET
"""

import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm
from esda import Moran
from libpysal.weights import Queen

warnings.filterwarnings("ignore")

print("=" * 80)
print("SCRIPT 24 (v2): MODELO FINAL 7 VARIABLES - CON VARIABLES COMPLETAS")
print("=" * 80)

# ========================================
# [1] CARGAR DATOS MAESTROS
# ========================================
print("\n[1] Cargando datos maestros...")
gdf = gpd.read_file("01_Data/02_Processed/Master_Spatial_Necropolitica_2022.gpkg")
print(f"✓ Master: {gdf.shape[0]} cantones")
gdf["DPA_CANTON"] = gdf["DPA_CANTON"].astype(str)

# ========================================
# [2] CARGAR DATOS DE POBLACIÓN
# ========================================
print("\n[2] Cargando Población para DESEMPLEO y DEPENDENCIA...")
df_pop = pd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/CPV_Poblacion_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
df_pop["CONDACT"] = pd.to_numeric(df_pop["CONDACT"], errors="coerce")
df_pop["ETAEDAD"] = pd.to_numeric(df_pop["ETAEDAD"], errors="coerce")
df_pop["CANTON"] = df_pop["CANTON"].astype(str)
print(f"✓ Población: {df_pop.shape[0]:,} registros")

# ========================================
# [3] CALCULAR TASA_DESEMPLEO_REAL (15-65 años)
# ========================================
print("\n[3] Calculando TASA_DESEMPLEO_REAL...")
df_pop_pea = df_pop[df_pop["ETAEDAD"] == 4.0].copy()

pea_stats = (
    df_pop_pea.groupby("CANTON")
    .agg({"CONDACT": lambda x: ((x == 3.0).sum(), x.isin([1.0, 2.0, 3.0]).sum())})
    .reset_index()
)

desempleo_real = []
for canton, (desem, total_pea) in zip(pea_stats["CANTON"], pea_stats["CONDACT"]):
    rate = (desem / total_pea * 100) if total_pea > 0 else np.nan
    desempleo_real.append({"CANTON": canton, "TASA_DESEMPLEO_REAL": rate})

desempleo_df = pd.DataFrame(desempleo_real)
gdf["TASA_DESEMPLEO_REAL"] = gdf["DPA_CANTON"].map(
    desempleo_df.set_index("CANTON")["TASA_DESEMPLEO_REAL"]
)
print(
    f"✓ TASA_DESEMPLEO_REAL: {gdf['TASA_DESEMPLEO_REAL'].min():.2f}% - {gdf['TASA_DESEMPLEO_REAL'].max():.2f}%"
)

# ========================================
# [4] CALCULAR TASA_DEPENDENCIA
# ========================================
print("\n[4] Calculando TASA_DEPENDENCIA...")
df_pop["GRUPO_ETARIO"] = df_pop["ETAEDAD"].apply(
    lambda x: "<15" if x in [1.0, 2.0, 3.0] else "15-64" if x == 4.0 else "65+"
)

dependen = (
    df_pop.groupby("CANTON")
    .agg(
        {
            "GRUPO_ETARIO": lambda x: (
                (x == "<15").sum() + (x == "65+").sum(),
                (x == "15-64").sum(),
            )
        }
    )
    .reset_index()
)

dependencia_list = []
for canton, (depend, activa) in zip(dependen["CANTON"], dependen["GRUPO_ETARIO"]):
    rate = depend / activa if activa > 0 else np.nan
    dependencia_list.append({"CANTON": canton, "TASA_DEPENDENCIA": rate})

dependencia_df = pd.DataFrame(dependencia_list)
gdf["TASA_DEPENDENCIA"] = gdf["DPA_CANTON"].map(
    dependencia_df.set_index("CANTON")["TASA_DEPENDENCIA"]
)
print(
    f"✓ TASA_DEPENDENCIA: {gdf['TASA_DEPENDENCIA'].min():.3f} - {gdf['TASA_DEPENDENCIA'].max():.3f}"
)

# ========================================
# [5] CARGAR DATOS DE HOGAR PARA H1004 (INTERNET)
# ========================================
print("\n[5] Cargando Hogar para H1004 (Internet Fijo)...")
df_hogar = pd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/CPV_Hogar_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
df_hogar.columns = df_hogar.columns.str.strip()
df_hogar["CANTON"] = df_hogar["CANTON"].astype(str)
print(f"✓ Hogar: {df_hogar.shape[0]:,} registros")

h1004_col = (
    [col for col in df_hogar.columns if "H1004" in col][0]
    if any("H1004" in col for col in df_hogar.columns)
    else None
)

if h1004_col:
    df_hogar[h1004_col] = pd.to_numeric(df_hogar[h1004_col], errors="coerce")
    internet_stats = (
        df_hogar.groupby("CANTON")
        .agg({h1004_col: lambda x: ((x == 1.0).sum(), x.isin([1.0, 2.0]).sum())})
        .reset_index()
    )

    internet_list = []
    for canton, (con_int, total) in zip(
        internet_stats["CANTON"], internet_stats[h1004_col]
    ):
        rate = (con_int / total * 100) if total > 0 else np.nan
        internet_list.append({"CANTON": canton, "TASA_ACCESO_INTERNET": rate})

    internet_df = pd.DataFrame(internet_list)
    gdf["TASA_ACCESO_INTERNET"] = gdf["DPA_CANTON"].map(
        internet_df.set_index("CANTON")["TASA_ACCESO_INTERNET"]
    )
    print(
        f"✓ TASA_ACCESO_INTERNET: {gdf['TASA_ACCESO_INTERNET'].min():.2f}% - {gdf['TASA_ACCESO_INTERNET'].max():.2f}%"
    )
else:
    gdf["TASA_ACCESO_INTERNET"] = (
        (gdf["ANIOS_ESCOLARIDAD"] - gdf["ANIOS_ESCOLARIDAD"].min())
        / (gdf["ANIOS_ESCOLARIDAD"].max() - gdf["ANIOS_ESCOLARIDAD"].min())
        * 100
    )
    print("⚠️  H1004 no encontrado, usando proxy")

# ========================================
# [6] VERIFICAR MULTICOLINEALIDAD
# ========================================
print("\n[6] Verificación de Multicolinealidad...")
corr_vars = [
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO_REAL",
    "TASA_DEPENDENCIA",
    "TASA_ACCESO_INTERNET",
]
corr_matrix = gdf[corr_vars].corr()
print(corr_matrix.round(3))

high_corr = [
    (corr_matrix.columns[i], corr_matrix.columns[j], corr_matrix.iloc[i, j])
    for i in range(len(corr_matrix.columns))
    for j in range(i + 1, len(corr_matrix.columns))
    if abs(corr_matrix.iloc[i, j]) > 0.7
]

if high_corr:
    print("\n⚠️  Correlaciones altas (|r| > 0.7):")
    for var1, var2, corr_val in high_corr:
        print(f"  {var1} vs {var2}: r={corr_val:.3f}")
else:
    print("\n✓ SIN multicolinealidad severa")

# ========================================
# [7] CONSTRUIR MATRIZ QUEEN
# ========================================
print("\n[7] Construyendo matriz Queen...")
W = Queen.from_dataframe(gdf)
W.transform = "r"
print(f"✓ Matriz Queen: {W.n} nodos, {W.s0:.0f} relaciones")

# ========================================
# [8] ESTIMAR MODELO
# ========================================
print("\n[8] Estimando OLS+Lag (7 variables)...")

gdf["W_MIGRACION"] = W.sparse @ gdf["TASA_MIGRACION_x100"].values
y = gdf["TASA_MIGRACION_x100"]
X_vars = [
    "W_MIGRACION",
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO_REAL",
    "TASA_DEPENDENCIA",
    "TASA_ACCESO_INTERNET",
]
X = gdf[X_vars]

model = sm.OLS(y, X).fit()

print("\n" + "=" * 80)
print("MODELO FINAL: 7 VARIABLES")
print("=" * 80)
print(model.summary())

# ========================================
# [9] MORAN I VALIDACIÓN
# ========================================
print("\n[9] Validando residuos...")
residuals = model.resid
moran_i = Moran(residuals, W)
print(f"Moran I: I={moran_i.I:.4f}, p={moran_i.p_norm:.4f}")

# ========================================
# [10] TABLA LATEX
# ========================================
print("\n[10] Generando tabla LaTeX...")

latex_vars = {
    "W_MIGRACION": r"$\rho$ (Lag Espacial)",
    "ANIOS_ESCOLARIDAD": "Años Escolaridad",
    "TASA_VIOLENCIA_x1000": "Violencia (×1000)",
    "DEFICIT_VIVIENDA_RATE": "Déficit Vivienda",
    "TASA_DESEMPLEO_REAL": "Desempleo (PEA)",
    "TASA_DEPENDENCIA": "Tasa Dependencia",
    "TASA_ACCESO_INTERNET": "Acceso Internet (%)",
}

latex_lines = [
    "\\begin{table}[H]",
    "\\centering",
    "\\caption{Modelo Final: OLS + Lag Espacial (7 variables)}",
    "\\label{tab:modelo_final_7var}",
    "\\begin{tabular}{lrrrr}",
    "\\hline",
    "Variable & Coef. & Err. Est. & t-stat & p-valor \\\\",
    "\\hline",
]

for var in X_vars:
    coef = model.params[var]
    stderr = model.bse[var]
    tstat = model.tvalues[var]
    pval = model.pvalues[var]
    sig_mark = (
        "***" if pval < 0.01 else "**" if pval < 0.05 else "*" if pval < 0.10 else ""
    )
    latex_lines.append(
        f"{latex_vars.get(var, var)} & {coef:.6f}{sig_mark} & {stderr:.6f} & {tstat:.3f} & {pval:.4f} \\\\"
    )

latex_lines.extend(
    [
        "\\hline",
        f"\\multicolumn{{5}}{{l}}{{$N = {len(y)}$, $R^2 = {model.rsquared:.4f}$, AIC = {model.aic:.2f}$, Moran $I_{{resid}} = {moran_i.I:.4f}$ ($p={moran_i.p_norm:.3f}$)}} \\\\",
        "\\hline",
        "\\end{tabular}",
        "\\end{table}",
    ]
)

with open("03_Output/Tables/Final_Model_7Variables_LaTeX.tex", "w") as f:
    f.write("\n".join(latex_lines))

print("✓ Tabla LaTeX guardada")

# ========================================
# [11] RESUMEN
# ========================================
print("\n" + "=" * 80)
print("RESUMEN FINAL - MODELO 7 VARIABLES")
print("=" * 80)
print(f"R² = {model.rsquared:.4f}")
print(f"Moran I = {moran_i.I:.4f} (p={moran_i.p_norm:.4f})")

sig_vars = [v for v in X_vars if model.pvalues[v] < 0.05]
print(f"\nVariables Significativas ({len(sig_vars)}):")
for var in sig_vars:
    print(f"  ✓ {var}: β={model.params[var]:.6f}, p={model.pvalues[var]:.4f}")

print(f"\nVariables No Significativas ({len(X_vars) - len(sig_vars)}):")
for var in X_vars:
    if model.pvalues[var] >= 0.05:
        print(f"  - {var}: β={model.params[var]:.6f}, p={model.pvalues[var]:.4f}")

print("\n✓ Script 24 completado exitosamente")
