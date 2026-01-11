#!/usr/bin/env python3
"""
SCRIPT 26: CARTOGRAFÍA ECONOMÉTRICA
Mapas de Validación del Modelo y Paradoja Digital

Outputs:
1. Map_Model_Validation.png - 3 paneles: Real, Predicho, Residuos
2. Map_Digital_Paradox.png - 2 paneles: Migración vs. Internet
"""

import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from libpysal.weights import Queen
from matplotlib.colors import TwoSlopeNorm

warnings.filterwarnings("ignore")

print("=" * 80)
print("SCRIPT 26: CARTOGRAFÍA ECONOMÉTRICA (VISUALIZACIÓN ESPACIAL)")
print("=" * 80)

# ========================================
# [1] CARGAR DATOS MAESTROS (DOBLE CAPA)
# ========================================
print("\n[1] Cargando datos espaciales maestros (doble capa)...")

# Capa 1: FONDO (Geometría nacional completa)
gdf_nacional = gpd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/cantones_geo.parquet"
)
print(f"✓ {len(gdf_nacional)} cantones nacionales cargados (fondo)")

# Capa 2: FRENTE (Datos del estudio)
gdf = gpd.read_file("01_Data/02_Processed/Master_Spatial_Necropolitica_2022.gpkg")
gdf["DPA_CANTON"] = gdf["DPA_CANTON"].astype(str)
print(f"✓ {len(gdf)} cantones con datos del estudio cargados (frente)")

# ========================================
# [2] CARGAR DATOS PARA VARIABLES DEL MODELO
# ========================================
print("\n[2] Cargando datos de población y hogar...")

# Población (para desempleo y dependencia)
df_pop = pd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/CPV_Poblacion_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
df_pop["CONDACT"] = pd.to_numeric(df_pop["CONDACT"], errors="coerce")
df_pop["ETAEDAD"] = pd.to_numeric(df_pop["ETAEDAD"], errors="coerce")
df_pop["CANTON"] = df_pop["CANTON"].astype(str)

# Desempleo real (PEA 15-65)
print("   Calculando TASA_DESEMPLEO_REAL...")
df_pop_pea = df_pop[df_pop["ETAEDAD"] == 4.0].copy()
pea_stats = (
    df_pop_pea.groupby("CANTON")
    .apply(
        lambda x: pd.Series(
            {"desempleados": (x["CONDACT"] == 3.0).sum(), "pea": len(x)}
        )
    )
    .reset_index()
)
pea_stats["TASA_DESEMPLEO_REAL"] = 100 * pea_stats["desempleados"] / pea_stats["pea"]
pea_stats = pea_stats[["CANTON", "TASA_DESEMPLEO_REAL"]]

# Dependencia
print("   Calculando TASA_DEPENDENCIA...")


def calc_dependencia(etaedad_series):
    menores = (etaedad_series < 3.0).sum()
    activos = ((etaedad_series >= 3.0) & (etaedad_series < 8.0)).sum()
    mayores = (etaedad_series >= 8.0).sum()
    if activos > 0:
        return (menores + mayores) / activos
    else:
        return np.nan


edad_grupos = df_pop.groupby("CANTON")["ETAEDAD"].apply(calc_dependencia).reset_index()
edad_grupos.columns = ["CANTON", "TASA_DEPENDENCIA"]

# Hogar (para internet)
print("   Calculando TASA_ACCESO_INTERNET...")
df_hogar = pd.read_parquet(
    "01_Data/02_Processed/Parquet_Base/CPV_Hogar_2022_Nacional_12_2_2025_CANT_GEN.parquet"
)
df_hogar["CANTON"] = df_hogar["CANTON"].astype(str)
df_hogar["H1004"] = pd.to_numeric(df_hogar["H1004"], errors="coerce")

hogar_internet = (
    df_hogar[df_hogar["H1004"] == 1.0]
    .groupby("CANTON")
    .size()
    .reset_index(name="count_internet")
)
hogar_total = df_hogar.groupby("CANTON").size().reset_index(name="count_total")
hogar_internet = hogar_internet.merge(hogar_total, on="CANTON", how="left")
hogar_internet["TASA_ACCESO_INTERNET"] = (
    100 * hogar_internet["count_internet"] / hogar_internet["count_total"]
)
hogar_internet = hogar_internet[["CANTON", "TASA_ACCESO_INTERNET"]]

print("✓ Variables calculadas")

# ========================================
# [3] MERGE CON GEODATAFRAME
# ========================================
print("\n[3] Fusionando variables con geodataframe...")
gdf = gdf.merge(pea_stats, left_on="DPA_CANTON", right_on="CANTON", how="left")
gdf = gdf.merge(edad_grupos, left_on="DPA_CANTON", right_on="CANTON", how="left")
gdf = gdf.merge(hogar_internet, left_on="DPA_CANTON", right_on="CANTON", how="left")

print(
    f"✓ {gdf[['TASA_DESEMPLEO_REAL', 'TASA_DEPENDENCIA', 'TASA_ACCESO_INTERNET']].notna().sum().sum()} valores calculados"
)

# ========================================
# [4] DEFINIR COEFICIENTES DEL MODELO (Script 24)
# ========================================
print("\n[4] Definiendo coeficientes del modelo...")
coef = {
    "rho": 0.3000,
    "escolaridad": -1.8080,
    "violencia": -0.0185,
    "deficit": -0.6809,
    "desempleo": 0.0341,
    "dependencia": 5.0727,
    "internet": 0.1526,
}

# ========================================
# [5] CALCULAR PREDICCIONES
# ========================================
print("\n[5] Calculando predicciones del modelo...")

# Normalizar variables para mejor estabilidad numérica
y_obs = gdf["TASA_MIGRACION_HOGARES"].values
X_cols = {
    "ANIOS_ESCOLARIDAD": "escolaridad",
    "TASA_VIOLENCIA_x1000": "violencia",
    "DEFICIT_VIVIENDA_RATE": "deficit",
    "TASA_DESEMPLEO_REAL": "desempleo",
    "TASA_DEPENDENCIA": "dependencia",
    "TASA_ACCESO_INTERNET": "internet",
}

# Modelo: Y = rho*W*Y + X*beta
# Resolvemos iterativamente o usamos aproximación
# Para simplificar, usamos: Y_pred = X*beta (sin lag espacial en las predicciones)
# El lag espacial es parte de la estimación pero en predicciones usamos BLUP

print("   Calculando predicciones (solo componente de X*beta)...")

# Crear matriz de pesos espaciales
W = Queen.from_dataframe(gdf)
W.transform = "r"  # row-standardized

X_beta = np.zeros(len(gdf))
for col, coef_name in X_cols.items():
    if col in gdf.columns:
        X_beta += gdf[col].fillna(gdf[col].mean()).values * coef[coef_name]

# Para incluir lag espacial en predicciones, resolvemos: Y_pred = (I-rho*W)^-1 * X*beta
# Aproximación: iteramos 5 veces para convergencia
y_pred = X_beta.copy()
for iteration in range(5):
    y_pred = X_beta + coef["rho"] * (W.sparse * y_pred).flatten()

# Asegurar que predicciones están en rango razonable (0-8% típicamente)
y_pred = np.clip(y_pred, 0, gdf["TASA_MIGRACION_HOGARES"].max() + 1)

# Calcular residuos
residuos = y_obs - y_pred

gdf["Y_PRED"] = y_pred
gdf["RESIDUOS"] = residuos

print(
    f"✓ R² (visual): {1 - (residuos**2).sum() / ((y_obs - y_obs.mean()) ** 2).sum():.4f}"
)
print(f"   Predicciones rango: [{y_pred.min():.2f}, {y_pred.max():.2f}]")
print(f"   Residuos rango: [{residuos.min():.2f}, {residuos.max():.2f}]")

# ========================================
# FIGURA 1: VALIDACIÓN DEL MODELO (3 PANELES)
# ========================================
print("\n[6] Generando Figura 1: Validación del Modelo...")

fig, axes = plt.subplots(1, 3, figsize=(18, 5.5))
fig.suptitle(
    "Validación del Modelo OLS + Lag Espacial (7 Variables)\nDatos Reales vs. Predicciones vs. Residuos",
    fontsize=15,
    fontweight="bold",
    y=1.00,
)

# Panel 1: Datos Reales
ax1 = axes[0]
# Fondo: Todo Ecuador en gris
gdf_nacional.plot(ax=ax1, color="#f0f0f0", edgecolor="#d0d0d0", linewidth=0.5)
# Frente: Datos del estudio coloreados
gdf.plot(
    column="TASA_MIGRACION_HOGARES",
    ax=ax1,
    cmap="YlOrRd",
    edgecolor="black",
    linewidth=0.3,
    legend=True,
    legend_kwds={"label": "Migración (%)", "shrink": 0.8},
)
ax1.set_title("Panel A: Datos Reales (Y)", fontsize=12, fontweight="bold", pad=10)
ax1.set_axis_off()

# Panel 2: Predicciones
ax2 = axes[1]
# Fondo: Todo Ecuador en gris
gdf_nacional.plot(ax=ax2, color="#f0f0f0", edgecolor="#d0d0d0", linewidth=0.5)
# Frente: Predicciones del modelo
gdf.plot(
    column="Y_PRED",
    ax=ax2,
    cmap="YlOrRd",
    edgecolor="black",
    linewidth=0.3,
    legend=True,
    legend_kwds={"label": "Predicción (%)", "shrink": 0.8},
)
ax2.set_title(
    "Panel B: Predicciones del Modelo (Ŷ)", fontsize=12, fontweight="bold", pad=10
)
ax2.set_axis_off()

# Panel 3: Residuos (colormap divergente centrado en 0)
ax3 = axes[2]
# Fondo: Todo Ecuador en gris
gdf_nacional.plot(ax=ax3, color="#f0f0f0", edgecolor="#d0d0d0", linewidth=0.5)
# Frente: Residuos con colormap divergente
vmin = residuos.min()
vmax = residuos.max()
center = 0
if vmin < 0 < vmax:
    norm = TwoSlopeNorm(vmin=vmin, vcenter=center, vmax=vmax)
else:
    norm = None

gdf.plot(
    column="RESIDUOS",
    ax=ax3,
    cmap="RdBu_r",
    norm=norm,
    edgecolor="black",
    linewidth=0.3,
    legend=True,
    legend_kwds={"label": "Residuos (Y-Ŷ)", "shrink": 0.8},
)
ax3.set_title(
    "Panel C: Residuos (Lo No Explicado)", fontsize=12, fontweight="bold", pad=10
)
ax3.set_axis_off()

# Nota al pie
fig.text(
    0.5,
    0.02,
    "Nota: Fondo gris = todo Ecuador. Colores = 67 cantones del estudio. Si residuos parecen aleatorios, modelo es válido.",
    ha="center",
    fontsize=10,
    style="italic",
    bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.7),
)

plt.tight_layout(rect=[0, 0.04, 1, 0.98])
plt.savefig(
    "03_Output/Figures/Map_Model_Validation.png",
    dpi=300,
    bbox_inches="tight",
    facecolor="white",
)
print("✓ Mapa 1 guardado: 03_Output/Figures/Map_Model_Validation.png")
plt.close()

# ========================================
# FIGURA 2: LA PARADOJA DIGITAL (2 PANELES)
# ========================================
print("\n[7] Generando Figura 2: La Paradoja Digital...")

fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
fig.suptitle(
    "La Paradoja Digital: Patrón Espacial\nTasa de Migración vs. Acceso a Internet",
    fontsize=15,
    fontweight="bold",
    y=1.00,
)

# Panel Izquierdo: Migración (Rojo)
ax1 = axes[0]
# Fondo: Todo Ecuador en gris
gdf_nacional.plot(ax=ax1, color="#f0f0f0", edgecolor="#d0d0d0", linewidth=0.5)
# Frente: Migración en rojo
gdf.plot(
    column="TASA_MIGRACION_HOGARES",
    ax=ax1,
    cmap="Reds",
    edgecolor="black",
    linewidth=0.3,
    legend=True,
    legend_kwds={"label": "Migración (%)", "shrink": 0.8},
)
ax1.set_title(
    "Panel A: Tasa de Migración (Datos Reales)", fontsize=12, fontweight="bold", pad=10
)
ax1.set_axis_off()

# Panel Derecho: Internet (Azul)
ax2 = axes[1]
# Fondo: Todo Ecuador en gris
gdf_nacional.plot(ax=ax2, color="#f0f0f0", edgecolor="#d0d0d0", linewidth=0.5)
# Frente: Internet en azul
gdf.plot(
    column="TASA_ACCESO_INTERNET",
    ax=ax2,
    cmap="Blues",
    edgecolor="black",
    linewidth=0.3,
    legend=True,
    legend_kwds={"label": "Internet (%)", "shrink": 0.8},
)
ax2.set_title("Panel B: Acceso a Internet Fijo", fontsize=12, fontweight="bold", pad=10)
ax2.set_axis_off()

# Nota al pie (teórica)
fig.text(
    0.5,
    0.02,
    "Fondo gris = todo Ecuador. Colores = 67 cantones. Observa: ¿Coinciden rojo oscuro (migración) con azul oscuro (internet)?\n"
    "La Paradoja Digital: Más internet NO retiene; facilita búsqueda laboral (β=+0.15***).",
    ha="center",
    fontsize=9,
    style="italic",
    bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.7),
)

plt.tight_layout(rect=[0, 0.08, 1, 0.98])
plt.savefig(
    "03_Output/Figures/Map_Digital_Paradox.png",
    dpi=300,
    bbox_inches="tight",
    facecolor="white",
)
print("✓ Mapa 2 guardado: 03_Output/Figures/Map_Digital_Paradox.png")
plt.close()

# ========================================
# RESUMEN FINAL
# ========================================
print("\n" + "=" * 80)
print("RESUMEN DE MAPAS GENERADOS")
print("=" * 80)
print("\n✅ 2 Mapas Econométricos Completados:\n")

print("1. VALIDACIÓN DEL MODELO (Map_Model_Validation.png)")
print("   - Panel A: Datos reales (TASA_MIGRACION)")
print("   - Panel B: Predicciones del modelo (Ŷ)")
print("   - Panel C: Residuos (colormap divergente RdBu)")
print('   - Tamaño: 18 × 5.5", 300 dpi')
print("   - Interpretación: Si Panel C es aleatorio, modelo es válido\n")

print("2. LA PARADOJA DIGITAL (Map_Digital_Paradox.png)")
print("   - Panel A: Migración (colormap Reds)")
print("   - Panel B: Internet (colormap Blues)")
print('   - Tamaño: 14 × 5.5", 300 dpi')
print("   - Pregunta visual: ¿Coinciden los patrones rojo y azul?\n")

print("📁 Ubicación: 03_Output/Figures/")
print("📊 Formato: PNG 300 dpi (publicable)")
print("🎨 Estilo: Mapas académicos, colores temáticos\n")

print("=" * 80)
print("✅ SCRIPT 26 COMPLETADO EXITOSAMENTE")
print("=" * 80)
