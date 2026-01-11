#!/usr/bin/env python3
"""
SCRIPT 22: CORRECCIÓN DE EMERGENCIA - Variables correctas (SIN multicolinealidad)
Ingenierizar:
1. TASA_DESEMPLEO_REAL: Solo población 15-65 (PEA válida)
2. EDAD_PROMEDIO: Mantener (control demográfico)
3. TASA_DEPENDENCIA: (Pob<15 + Pob>65) / Pob 15-65 (presión económica)

Modelo final: Y ~ Lag(Y) + ESCOLARIDAD + VIOLENCIA + DEFICIT + DESEMPLEO_REAL + TASA_DEPENDENCIA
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
print("SCRIPT 22: CORRECCIÓN DE EMERGENCIA - VARIABLES CORRECTAS")
print("=" * 80)

# ========================================
# [1] LOAD MASTER & POBLACIÓN DATA
# ========================================
print("\n[1] Cargando datos...")
gdf = gpd.read_file("01_Data/02_Processed/Master_Spatial_Necropolitica_2022.gpkg")
print(f"✓ Master: {gdf.shape[0]} cantones")

df_pop = pd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/CPV_Poblacion_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
print(f"✓ Población: {df_pop.shape[0]:,} registros")

# Convertir columnas numéricas
df_pop["CONDACT"] = pd.to_numeric(df_pop["CONDACT"], errors="coerce")
df_pop["ETAEDAD"] = pd.to_numeric(df_pop["ETAEDAD"], errors="coerce")
df_pop["CANTON"] = df_pop["CANTON"].astype(str)

# ========================================
# [2] CALCULAR TASA_DESEMPLEO_REAL
# ========================================
print("\n[2] Ingenierizando TASA_DESEMPLEO_REAL (solo edad 15-65)...")

# ETAEDAD=4 corresponde a edad 15-64 (la PEA válida)
df_pop_pea = df_pop[df_pop["ETAEDAD"] == 4.0].copy()
print(f"  Población 15-64 años: {len(df_pop_pea):,} registros")

# En la PEA válida (edad 15-64):
# CONDACT=1: Ocupados
# CONDACT=2: Ocupados sin trabajar
# CONDACT=3: Desempleados
pea_stats = (
    df_pop_pea.groupby("CANTON")
    .agg(
        {
            "CONDACT": lambda x: (
                (x == 3.0).sum(),  # Desempleados
                x.isin([1.0, 2.0, 3.0]).sum(),  # Total PEA (1+2+3)
            )
        }
    )
    .reset_index()
)

# Desempacar tuplas
desempleo_real = []
for canton, (desem, total_pea) in zip(pea_stats["CANTON"], pea_stats["CONDACT"]):
    if total_pea > 0:
        rate = (desem / total_pea) * 100
    else:
        rate = np.nan
    desempleo_real.append({"CANTON": canton, "TASA_DESEMPLEO_REAL": rate})

desempleo_df = pd.DataFrame(desempleo_real)
print("\n  Estadísticas TASA_DESEMPLEO_REAL:")
print(f"    Media: {desempleo_df['TASA_DESEMPLEO_REAL'].mean():.2f}%")
print(f"    Min:   {desempleo_df['TASA_DESEMPLEO_REAL'].min():.2f}%")
print(f"    Max:   {desempleo_df['TASA_DESEMPLEO_REAL'].max():.2f}%")
print(
    f"    Rango: {desempleo_df['TASA_DESEMPLEO_REAL'].max() - desempleo_df['TASA_DESEMPLEO_REAL'].min():.2f}pp"
)

gdf["DPA_CANTON"] = gdf["DPA_CANTON"].astype(str)
gdf["TASA_DESEMPLEO_REAL"] = gdf["DPA_CANTON"].map(
    desempleo_df.set_index("CANTON")["TASA_DESEMPLEO_REAL"]
)
print(
    f"✓ TASA_DESEMPLEO_REAL mapeada ({gdf['TASA_DESEMPLEO_REAL'].notna().sum()}/{len(gdf)})"
)

# ========================================
# [3] MANTENER EDAD_PROMEDIO
# ========================================
print("\n[3] Manteniendo EDAD_PROMEDIO...")
# Ya existe en Master dataset - solo verificar
if "EDAD_PROMEDIO" not in gdf.columns:
    # Calcular si no existe
    age_mapping = {1.0: 2.5, 2.0: 7.5, 3.0: 12.5, 4.0: 40.0, 5.0: 75.0}
    df_pop["EDAD_NUMERIC"] = df_pop["ETAEDAD"].map(age_mapping)
    edad_canton = df_pop.groupby("CANTON")["EDAD_NUMERIC"].mean().reset_index()
    edad_canton.columns = ["CANTON", "EDAD_PROMEDIO"]
    gdf["EDAD_PROMEDIO"] = gdf["DPA_CANTON"].map(
        edad_canton.set_index("CANTON")["EDAD_PROMEDIO"]
    )

print(
    f"✓ EDAD_PROMEDIO: {gdf['EDAD_PROMEDIO'].min():.2f} - {gdf['EDAD_PROMEDIO'].max():.2f} años"
)

# ========================================
# [4] CALCULAR TASA_DEPENDENCIA
# ========================================
print("\n[4] Ingenierizando TASA_DEPENDENCIA...")
print("  Definición: (Pob<15 + Pob>65) / Pob 15-65")
print("  Lógica: Alta dependencia = presión económica → migración")

# Población por grupos etarios
# ETAEDAD: 1,2,3=<15; 4=15-64; 5=65+
df_pop["GRUPO_ETARIO"] = df_pop["ETAEDAD"].apply(
    lambda x: "<15" if x in [1.0, 2.0, 3.0] else "15-64" if x == 4.0 else "65+"
)

dependen = (
    df_pop.groupby("CANTON")
    .agg(
        {
            "GRUPO_ETARIO": lambda x: (
                (x == "<15").sum() + (x == "65+").sum(),  # Dependientes
                (x == "15-64").sum(),  # Población activa
            )
        }
    )
    .reset_index()
)

# Desempacar tuplas
dependencia_list = []
for canton, (depend, activa) in zip(dependen["CANTON"], dependen["GRUPO_ETARIO"]):
    if activa > 0:
        rate = depend / activa  # Mantener como razón, no porcentaje
    else:
        rate = np.nan
    dependencia_list.append({"CANTON": canton, "TASA_DEPENDENCIA": rate})

dependencia_df = pd.DataFrame(dependencia_list)
print("\n  Estadísticas TASA_DEPENDENCIA:")
print(f"    Media: {dependencia_df['TASA_DEPENDENCIA'].mean():.3f}")
print(f"    Min:   {dependencia_df['TASA_DEPENDENCIA'].min():.3f}")
print(f"    Max:   {dependencia_df['TASA_DEPENDENCIA'].max():.3f}")
print(
    f"    Rango: {dependencia_df['TASA_DEPENDENCIA'].max() - dependencia_df['TASA_DEPENDENCIA'].min():.3f}"
)

gdf["TASA_DEPENDENCIA"] = gdf["DPA_CANTON"].map(
    dependencia_df.set_index("CANTON")["TASA_DEPENDENCIA"]
)
print(
    f"✓ TASA_DEPENDENCIA mapeada ({gdf['TASA_DEPENDENCIA'].notna().sum()}/{len(gdf)})"
)

# ========================================
# [5] VERIFICAR VARIABLES FINALES
# ========================================
print("\n[5] Verificación de variables finales...")
required_vars = [
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO_REAL",
    "EDAD_PROMEDIO",
    "TASA_DEPENDENCIA",
    "TASA_MIGRACION_x100",
]

print("\n  Variables en dataset:")
for var in required_vars:
    if var in gdf.columns:
        missing = gdf[var].isna().sum()
        print(f"    ✓ {var}: {missing} missing")
    else:
        print(f"    ✗ {var}: NOT FOUND")

# Rellenar missing con mediana
for var in ["TASA_DESEMPLEO_REAL", "EDAD_PROMEDIO", "TASA_DEPENDENCIA"]:
    if var in gdf.columns and gdf[var].isna().sum() > 0:
        median_val = gdf[var].median()
        gdf[var].fillna(median_val, inplace=True)
        print(f"  → {var}: filled {gdf[var].isna().sum()} missing")

# ========================================
# [6] VERIFICAR MULTICOLINEALIDAD
# ========================================
print("\n[6] Verificación de Multicolinealidad...")
corr_vars = [
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO_REAL",
    "EDAD_PROMEDIO",
    "TASA_DEPENDENCIA",
]
corr_matrix = gdf[corr_vars].corr()
print("\n  Matriz de Correlación:")
print(corr_matrix.round(3))

# Buscar correlaciones altas
high_corr = []
for i in range(len(corr_matrix.columns)):
    for j in range(i + 1, len(corr_matrix.columns)):
        corr_val = corr_matrix.iloc[i, j]
        if abs(corr_val) > 0.7:
            high_corr.append((corr_matrix.columns[i], corr_matrix.columns[j], corr_val))

if high_corr:
    print("\n  ⚠ Correlaciones altas (|r| > 0.7):")
    for var1, var2, corr_val in high_corr:
        print(f"    {var1} vs {var2}: r={corr_val:.3f}")
else:
    print("\n  ✓ NO hay multicolinealidad severa (|r| < 0.7)")

# ========================================
# [7] CONSTRUIR MATRIZ QUEEN
# ========================================
print("\n[7] Construyendo matriz de pesos Queen...")
W = Queen.from_dataframe(gdf)
W.transform = "r"
print(f"✓ Matriz Queen: {W.n} nodos, {W.s0:.0f} relaciones")

# ========================================
# [8] ESTIMAR MODELO OLS+LAG (6 VARIABLES)
# ========================================
print("\n[8] Estimando OLS+Lag con 6 variables...")
print(
    "  Ecuación: Y ~ Lag(Y) + ESCOLARIDAD + VIOLENCIA + DEFICIT + DESEMPLEO_REAL + DEPENDENCIA"
)

gdf["W_MIGRACION"] = W.sparse @ gdf["TASA_MIGRACION_x100"].values

y = gdf["TASA_MIGRACION_x100"]
X_vars = [
    "W_MIGRACION",
    "ANIOS_ESCOLARIDAD",
    "TASA_VIOLENCIA_x1000",
    "DEFICIT_VIVIENDA_RATE",
    "TASA_DESEMPLEO_REAL",
    "TASA_DEPENDENCIA",
]
X = gdf[X_vars]

model = sm.OLS(y, X).fit()

print("\n" + "=" * 80)
print("MODELO FINAL: OLS + LAG ESPACIAL (6 variables)")
print("=" * 80)
print(model.summary())

# ========================================
# [9] MORAN I VALIDACIÓN
# ========================================
print("\n[9] Validando residuos con Moran I...")
residuals = model.resid
moran_i = Moran(residuals, W)
print(f"Moran I (residuos): I={moran_i.I:.4f}, p-valor={moran_i.p_norm:.4f}")
if moran_i.p_norm > 0.05:
    print("✓ Modelo válido (sin autocorrelación)")
else:
    print("⚠ Posible autocorrelación (p < 0.05)")

# ========================================
# [10] TABLA DE SIGNIFICANCIA
# ========================================
print("\n[10] Significancia de variables:")
print(f"{'Variable':<30} {'Coef':>12} {'Std Err':>12} {'p-value':>12} {'Sig':>6}")
print("-" * 72)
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
# [11] GENERAR TABLA LATEX
# ========================================
print("\n[11] Generando tabla LaTeX...")

latex_vars = {
    "W_MIGRACION": r"$\rho$ (Lag Espacial)",
    "ANIOS_ESCOLARIDAD": "Años Escolaridad",
    "TASA_VIOLENCIA_x1000": "Violencia (x1000)",
    "DEFICIT_VIVIENDA_RATE": "Déficit Vivienda",
    "TASA_DESEMPLEO_REAL": "Desempleo (PEA 15-65)",
    "TASA_DEPENDENCIA": "Tasa Dependencia",
}

latex_lines = [
    "\\begin{table}[H]",
    "\\centering",
    "\\caption{Modelo Final: OLS + Lag Espacial (6 variables)}",
    "\\label{tab:modelo_final}",
    "\\begin{tabular}{lrrrr}",
    "\\hline",
    "Variable & Coef. & Err. Est. & t-stat & p-valor \\\\",
    "\\hline",
]

for var in X_vars:
    if var in model.params.index:
        coef = model.params[var]
        stderr = model.bse[var]
        tstat = model.tvalues[var]
        pval = model.pvalues[var]
        sig_mark = (
            "***"
            if pval < 0.01
            else "**"
            if pval < 0.05
            else "*"
            if pval < 0.10
            else ""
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

latex_output = "\n".join(latex_lines)

with open("03_Output/Tables/Final_Model_Corrected_LaTeX.tex", "w") as f:
    f.write(latex_output)

print("✓ Tabla LaTeX guardada: Final_Model_Corrected_LaTeX.tex")

# ========================================
# [12] RESUMEN FINAL
# ========================================
print("\n" + "=" * 80)
print("RESUMEN FINAL")
print("=" * 80)
print(f"\nR²         = {model.rsquared:.4f}")
print(f"AIC        = {model.aic:.2f}")
print(f"Obs        = {len(y)}")
print(f"Moran I    = {moran_i.I:.4f} (p={moran_i.p_norm:.4f})")

print("\nVariables Significativas (p < 0.05):")
sig_vars = model.pvalues[model.pvalues < 0.05].index.tolist()
if sig_vars:
    for var in sig_vars:
        coef = model.params[var]
        pval = model.pvalues[var]
        print(f"  ✓ {var}: β={coef:.6f}, p={pval:.4f}")
else:
    print("  (ninguna)")

print("\nVariables No Significativas (p ≥ 0.05):")
nonsig_vars = model.pvalues[model.pvalues >= 0.05].index.tolist()
for var in nonsig_vars:
    coef = model.params[var]
    pval = model.pvalues[var]
    print(f"  - {var}: β={coef:.6f}, p={pval:.4f}")

# Verificación de hipótesis principal
print(f"\n{'=' * 80}")
print("VERIFICACIÓN DE HIPÓTESIS:")
print(f"{'=' * 80}")
if "ANIOS_ESCOLARIDAD" in model.pvalues.index:
    ed_pval = model.pvalues["ANIOS_ESCOLARIDAD"]
    ed_coef = model.params["ANIOS_ESCOLARIDAD"]
    if ed_pval < 0.05:
        print(f"✓ ESCOLARIDAD RECUPERÓ SIGNIFICANCIA: p={ed_pval:.4f}, β={ed_coef:.6f}")
    else:
        print(f"✗ ESCOLARIDAD no significativa: p={ed_pval:.4f}, β={ed_coef:.6f}")

if "TASA_DESEMPLEO_REAL" in model.pvalues.index:
    des_pval = model.pvalues["TASA_DESEMPLEO_REAL"]
    des_coef = model.params["TASA_DESEMPLEO_REAL"]
    if des_pval < 0.05:
        print(f"✓ DESEMPLEO es significativo: p={des_pval:.4f}, β={des_coef:.6f}")
    else:
        print(f"- DESEMPLEO no significativo: p={des_pval:.4f}, β={des_coef:.6f}")

print("\n✓ Script 22 completado exitosamente")
