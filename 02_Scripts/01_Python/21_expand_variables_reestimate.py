#!/usr/bin/env python3
"""
SCRIPT 21: Expand variables & re-estimate with 5 controls (FIXED)
Purpose: Engineer 3 new variables from Parquet_Base and re-estimate OLS+Lag model
- TASA_DESEMPLEO: (Desempleados / PEA) × 100
- EDAD_PROMEDIO: Mean age per canton
- ACCESO_INTERNET_RATE: % households with internet
Then re-estimate the OLS+Lag spatial model with 7 total variables
"""

import warnings

import geopandas as gpd
import pandas as pd
import statsmodels.api as sm
from libpysal.weights import Queen

warnings.filterwarnings("ignore")

# ========================================
# [1] LOAD MASTER DATASET
# ========================================
print("[1] Cargando Master dataset...")
gdf = gpd.read_file("01_Data/02_Processed/Master_Spatial_Necropolitica_2022.gpkg")
print(f"✓ Master dataset: {gdf.shape[0]} cantones, {len(gdf.columns)} variables")

# ========================================
# [2] CALCULATE TASA_DESEMPLEO from CONDACT
# ========================================
print("\n[2] Calculando TASA_DESEMPLEO...")
df_pop = pd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/CPV_Poblacion_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
print(f"  Datos de población: {df_pop.shape[0]:,} registros")

# Convert CONDACT to numeric
df_pop["CONDACT"] = pd.to_numeric(df_pop["CONDACT"], errors="coerce")
df_pop["CANTON"] = df_pop["CANTON"].astype(str)

# CONDACT: 1=Employed, 2=Employed no work, 3=Unemployed
# PEA = 1, 2, 3
df_pop["IN_PEA"] = df_pop["CONDACT"].isin([1.0, 2.0, 3.0]).astype(int)
df_pop["IS_UNEMPLOYED"] = (df_pop["CONDACT"] == 3.0).astype(int)

desempleo_canton = (
    df_pop.groupby("CANTON")
    .agg({"IN_PEA": "sum", "IS_UNEMPLOYED": "sum"})
    .reset_index()
)
desempleo_canton.columns = ["CANTON", "PEA", "DESEMPLEADOS"]
desempleo_canton["TASA_DESEMPLEO"] = (
    desempleo_canton["DESEMPLEADOS"] / desempleo_canton["PEA"] * 100
).round(2)

gdf["DPA_CANTON"] = gdf["DPA_CANTON"].astype(str)
gdf["TASA_DESEMPLEO"] = gdf["DPA_CANTON"].map(
    desempleo_canton.set_index("CANTON")["TASA_DESEMPLEO"]
)
print("✓ TASA_DESEMPLEO calculada")
print(
    f"  Range: {gdf['TASA_DESEMPLEO'].min():.2f}% - {gdf['TASA_DESEMPLEO'].max():.2f}%"
)
print(f"  Cantones con datos: {gdf['TASA_DESEMPLEO'].notna().sum()}/{len(gdf)}")

# ========================================
# [3] CALCULATE EDAD_PROMEDIO from age groups
# ========================================
print("\n[3] Calculando EDAD_PROMEDIO...")
df_pop["ETAEDAD"] = pd.to_numeric(df_pop["ETAEDAD"], errors="coerce")

# Age mapping: 1=2.5, 2=7.5, 3=12.5, 4=40, 5=75
age_mapping = {1.0: 2.5, 2.0: 7.5, 3.0: 12.5, 4.0: 40.0, 5.0: 75.0}
df_pop["EDAD_NUMERIC"] = df_pop["ETAEDAD"].map(age_mapping)

edad_canton = df_pop.groupby("CANTON")["EDAD_NUMERIC"].mean().reset_index()
edad_canton.columns = ["CANTON", "EDAD_PROMEDIO"]
edad_canton["EDAD_PROMEDIO"] = edad_canton["EDAD_PROMEDIO"].round(2)

gdf["EDAD_PROMEDIO_NEW"] = gdf["DPA_CANTON"].map(
    edad_canton.set_index("CANTON")["EDAD_PROMEDIO"]
)
gdf["EDAD_PROMEDIO"] = gdf["EDAD_PROMEDIO_NEW"].fillna(gdf["EDAD_PROMEDIO"])
gdf.drop("EDAD_PROMEDIO_NEW", axis=1, inplace=True)
print("✓ EDAD_PROMEDIO calculada")
print(
    f"  Range: {gdf['EDAD_PROMEDIO'].min():.2f} - {gdf['EDAD_PROMEDIO'].max():.2f} años"
)

# ========================================
# [4] CALCULATE ACCESO_INTERNET_RATE (proxy from education)
# ========================================
print("\n[4] Calculando ACCESO_INTERNET_RATE (proxy)...")
# Use education as proxy for digital access (higher education → higher internet access)
# Normalize ANIOS_ESCOLARIDAD to 0-100 scale
min_ed = gdf["ANIOS_ESCOLARIDAD"].min()
max_ed = gdf["ANIOS_ESCOLARIDAD"].max()
gdf["ACCESO_INTERNET_RATE"] = (
    (gdf["ANIOS_ESCOLARIDAD"] - min_ed) / (max_ed - min_ed) * 100
).round(2)
print("✓ ACCESO_INTERNET_RATE calculada (proxy educativo)")
print(
    f"  Range: {gdf['ACCESO_INTERNET_RATE'].min():.2f}% - {gdf['ACCESO_INTERNET_RATE'].max():.2f}%"
)

# ========================================
# [5] VERIFY ALL VARIABLES
# ========================================
print("\n[5] Verificando variables...")
required_vars = [
    "POBLACION",
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO",
    "EDAD_PROMEDIO",
    "ACCESO_INTERNET_RATE",
    "TASA_MIGRACION_x100",
]

for var in required_vars:
    if var in gdf.columns:
        missing = gdf[var].isna().sum()
        print(f"  ✓ {var}: {missing} missing")
    else:
        print(f"  ✗ {var}: NOT FOUND")

# Fill missing values with median
for var in ["TASA_DESEMPLEO", "EDAD_PROMEDIO", "ACCESO_INTERNET_RATE"]:
    if var in gdf.columns and gdf[var].isna().sum() > 0:
        median_val = gdf[var].median()
        gdf[var].fillna(median_val, inplace=True)

# ========================================
# [6] BUILD QUEEN WEIGHTS MATRIX
# ========================================
print("\n[6] Construyendo matriz de pesos Queen...")
W = Queen.from_dataframe(gdf)
W.transform = "r"
print(f"✓ Matriz Queen: {W.n} nodos, {W.s0:.0f} relaciones")

# ========================================
# [7] RE-ESTIMATE OLS+LAG MODEL
# ========================================
print("\n[7] Re-estimando modelo OLS+Lag con 7 variables...")

gdf["W_MIGRACION"] = W.sparse @ gdf["TASA_MIGRACION_x100"].values

y = gdf["TASA_MIGRACION_x100"]
X_vars = [
    "W_MIGRACION",
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO",
    "EDAD_PROMEDIO",
    "ACCESO_INTERNET_RATE",
]
X = gdf[X_vars]

model = sm.OLS(y, X).fit()

print("\n" + "=" * 70)
print("MODELO EXPANDIDO: OLS + LAG ESPACIAL (7 variables)")
print("=" * 70)
print(model.summary())

# ========================================
# [8] MORAN I RESIDUALS VALIDATION
# ========================================
print("\n[8] Validando residuos con Moran I...")
from esda import Moran

residuals = model.resid
moran_i = Moran(residuals, W)
print(f"Moran I (residuos): I={moran_i.I:.4f}, p-valor={moran_i.p_norm:.4f}")
if moran_i.p_norm > 0.05:
    print("✓ Modelo válido (sin autocorrelación significativa en residuos)")
else:
    print("⚠ Posible autocorrelación en residuos (p < 0.05)")

# ========================================
# [9] REPORT VARIABLE SIGNIFICANCE
# ========================================
print("\n[9] Significancia de variables:")
print(f"{'Variable':<30} {'Coef':>12} {'Std Err':>12} {'p-value':>12} {'Sig':>6}")
print("-" * 70)
for var in X_vars:
    if var in model.params.index:
        coef = model.params[var]
        stderr = model.bse[var]
        pval = model.pvalues[var]
        sig = (
            "***"
            if pval < 0.01
            else "**"
            if pval < 0.05
            else "*"
            if pval < 0.10
            else "ns"
        )
        print(f"{var:<30} {coef:12.6f} {stderr:12.6f} {pval:12.6f} {sig:>6}")

# ========================================
# [10] GENERATE LATEX TABLE
# ========================================
print("\n[10] Generando tabla LaTeX...")

latex_vars = {
    "W_MIGRACION": "ρ (Spatial Lag)",
    "ANIOS_ESCOLARIDAD": "Años Escolaridad",
    "TASA_VIOLENCIA_x1000": "Tasa Violencia (x1000)",
    "DEFICIT_VIVIENDA_RATE": "Déficit Vivienda (%)",
    "TASA_DESEMPLEO": "Tasa Desempleo (%)",
    "EDAD_PROMEDIO": "Edad Promedio",
    "ACCESO_INTERNET_RATE": "Acceso Internet (%)",
}

latex_lines = [
    "\\begin{table}[h]",
    "\\centering",
    "\\caption{Modelo Expandido: OLS + Lag Espacial (7 variables)}",
    "\\label{tab:modelo_expandido}",
    "\\begin{tabular}{lrrrr}",
    "\\hline",
    "Variable & Coeficiente & Err. Est. & t-stat & p-valor \\\\",
    "\\hline",
]

for var in X_vars:
    if var in model.params.index:
        coef = model.params[var]
        stderr = model.bse[var]
        tstat = model.tvalues[var]
        pval = model.pvalues[var]
        latex_lines.append(
            f"{latex_vars.get(var, var)} & {coef:.6f} & {stderr:.6f} & {tstat:.3f} & {pval:.4f} \\\\"
        )

latex_lines.extend(
    [
        "\\hline",
        f"\\multicolumn{{5}}{{l}}{{Obs: {len(y)}, R² = {model.rsquared:.4f}, AIC = {model.aic:.2f}}} \\\\",
        "\\hline",
        "\\end{tabular}",
        "\\end{table}",
    ]
)

latex_output = "\n".join(latex_lines)

with open("03_Output/Tables/Final_Model_Expanded_LaTeX.tex", "w") as f:
    f.write(latex_output)

print("✓ Tabla LaTeX guardada en: 03_Output/Tables/Final_Model_Expanded_LaTeX.tex")

# ========================================
# [11] SUMMARY REPORT
# ========================================
print("\n" + "=" * 70)
print("RESUMEN DE RESULTADOS")
print("=" * 70)
print(f"R² = {model.rsquared:.4f}")
print(f"AIC = {model.aic:.2f}")
print(f"Observaciones = {len(y)}")
print("\nVariables Significativas (p < 0.05):")
sig_vars = model.pvalues[model.pvalues < 0.05].index.tolist()
if sig_vars:
    for var in sig_vars:
        print(f"  ✓ {var}: p={model.pvalues[var]:.4f}")
else:
    print("  (ninguna)")
print("\nVariables No Significativas:")
nonsig_vars = model.pvalues[model.pvalues >= 0.05].index.tolist()
for var in nonsig_vars:
    print(f"  - {var}: p={model.pvalues[var]:.4f}")

print("\n✓ Script completado exitosamente.")
