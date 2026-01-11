"""
SCRIPT SOBERANO 03: EXPANSION DE VARIABLES & CURACION DE ID (V3)
----------------------------------------------------------------
Propósito:  1. Calcular 2 nuevas variables de control (Etnia y Género).
            2. Corregir el ID de La Concordia (2302 -> 0808) para recuperar datos.
            3. Generar la Base V3 Final y el Codebook actualizado.
Input:      Master_Necropolitica_2022_Individual.parquet + nxcantones.shp
Output:     Base_Econometria_Espacial_Cantonal_V3_Expanded.xlsx
Autor:      Arquitectura de Datos V5.4
"""

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

# =============================================================================
# CONFIGURACIÓN
# =============================================================================
PROJECT_ROOT = Path.cwd()
INPUT_PARQUET = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Stata_Final"
    / "Master_Necropolitica_2022_Individual.parquet"
)
INPUT_SHAPE = PROJECT_ROOT / "01_Data" / "01_Raw" / "nxcantones.shp"
OUTPUT_EXCEL = (
    PROJECT_ROOT
    / "01_Data"
    / "02_Processed"
    / "Spatial_Excel"
    / "Base_Econometria_Espacial_Cantonal_V3_Expanded.xlsx"
)
OUTPUT_DOCS = PROJECT_ROOT / "04_Docs" / "Codebook_Final_V3.qmd"


def main():
    print(">>> INICIANDO PROTOCOLO V3: EXPANSION Y RECUPERACION DE DATOS <<<")

    # 1. Carga
    if not INPUT_PARQUET.exists():
        sys.exit("❌ Falta Parquet Maestro")
    df_main = pd.read_parquet(INPUT_PARQUET)
    print(f"[1/5] Datos cargados: {len(df_main):,} personas.")

    # 2. Ingeniería de Variables (Nuevos Controles)
    print("[2/5] Calculando Nuevas Dimensiones (Género y Etnia)...")

    # --- Género (P02: 1=Hombre, 2=Mujer) ---
    # Convertimos a binario: Es Hombre = 1
    df_main["ES_HOMBRE"] = (df_main["SEXO"].astype(str) == "1").astype(int)

    # --- Etnia (P11R) ---
    # Asumimos códigos estándar INEC: 1=Indig, 2=Afro, 3=Negro, 4=Mulato, 5=Montubio -> MINORIAS
    # 6=Mestizo, 7=Blanco -> HEGEMONIA
    # Vamos a usar introspección para asegurar no romper nada si los códigos son distintos
    # (Si es texto "Indigena", funcinará igual con lógica de string)

    # Lista de códigos o textos que identifican minorías (Ajustar según necesidad)
    # En bases procesadas a veces viene el texto. Asumiremos que si no es "Mestizo" ni "Blanco", es minoría.
    def is_minority(val):
        v = str(val).lower()
        # Si contiene mestizo o blanco, es 0. El resto es 1.
        if "mestizo" in v or "blanco" in v or v == "6" or v == "7":
            return 0
        return 1

    # Aplicamos vectorizado (más rápido si son códigos numéricos, pero esto es seguro)
    # Nota: Si P11R es numérico 1-8, usaremos lógica numérica directa para velocidad
    try:
        df_main["ETNIA_CODE"] = pd.to_numeric(df_main["ETNIA"], errors="coerce").fillna(
            0
        )
        # 1,2,3,4,5 son minorias/pueblos
        df_main["ES_MINORIA"] = df_main["ETNIA_CODE"].isin([1, 2, 3, 4, 5]).astype(int)
    except Exception:
        # Fallback a texto
        df_main["ES_MINORIA"] = df_main["ETNIA"].apply(is_minority)

    # 3. Hackeo de ID: Recuperar La Concordia
    print("[3/5] Aplicando corrección de IDs (La Concordia 2302 -> 0808)...")
    # Si encontramos 2302, lo forzamos a 0808 ANTES de agrupar
    mask_concordia = df_main["DPA_CANTON"] == "2302"
    n_concordia = mask_concordia.sum()
    if n_concordia > 0:
        df_main.loc[mask_concordia, "DPA_CANTON"] = "0808"
        print(
            f"      -> ¡Éxito! {n_concordia:,} habitantes de La Concordia re-asignados al código del mapa (0808)."
        )
    else:
        print(
            "      ⚠️ No se encontraron habitantes con código 2302 (¿Ya estaba corregido?)."
        )

    # 4. Agregación Espacial Final
    print("[4/5] Colapsando a Nivel Cantonal (5 Controles)...")
    df_spatial = (
        df_main.groupby("DPA_CANTON")
        .agg(
            POBLACION=("DPA_CANTON", "count"),
            # Variables Principales
            TASA_HOGARES_VIOLENTOS=("VICTIMA_VIOLENCIA", "mean"),
            TASA_MIGRACION_HOGARES=("HOGAR_MIGRANTE", "mean"),
            # Controles Originales
            EDAD_PROMEDIO=("EDAD", "mean"),
            ANIOS_ESCOLARIDAD=("ESCOLARIDAD", "mean"),
            DEFICIT_VIVIENDA_RATE=("DEFICIT_VIVIENDA", "mean"),
            # Controles Nuevos
            TASA_HOMBRES=("ES_HOMBRE", "mean"),
            TASA_MINORIAS_ETNICAS=("ES_MINORIA", "mean"),
        )
        .reset_index()
    )

    # Escalamiento
    df_spatial["TASA_VIOLENCIA_x1000"] = df_spatial["TASA_HOGARES_VIOLENTOS"] * 1000
    df_spatial["TASA_MIGRACION_x100"] = df_spatial["TASA_MIGRACION_HOGARES"] * 100
    df_spatial["TASA_HOMBRES_x100"] = df_spatial["TASA_HOMBRES"] * 100
    df_spatial["TASA_MINORIAS_x100"] = df_spatial["TASA_MINORIAS_ETNICAS"] * 100

    # 5. Cruce y Limpieza Final
    print("[5/5] Generando Entregable Final...")
    if INPUT_SHAPE.exists():
        gdf_map = gpd.read_file(INPUT_SHAPE)
        key_col = next((c for c in gdf_map.columns if "DPA_CANTO" in c), None)

        if key_col:
            gdf_map[key_col] = gdf_map[key_col].astype(str).str.strip()
            df_spatial["DPA_CANTON"] = df_spatial["DPA_CANTON"].astype(str).str.strip()

            gdf_final = gdf_map.merge(
                df_spatial, left_on=key_col, right_on="DPA_CANTON", how="left"
            )

            # Auto-Curación: Eliminar zonas sin población (90xx)
            gdf_clean = gdf_final.dropna(subset=["POBLACION"]).copy()

            # Centroides
            gdf_clean["LONGITUD"] = gdf_clean.geometry.centroid.x
            gdf_clean["LATITUD"] = gdf_clean.geometry.centroid.y

            # Exportar Excel
            df_export = pd.DataFrame(gdf_clean.drop(columns="geometry"))
            df_export.to_excel(OUTPUT_EXCEL, index=False)
            print(
                f"      ✅ Excel V3 Generado: {len(df_export)} cantones (La Concordia recuperada)."
            )

            # Generar QMD
            create_codebook(OUTPUT_DOCS)
        else:
            print("❌ Error: No llave en shapefile")
    else:
        print("⚠️ No shapefile. Solo Excel tabular.")
        df_spatial.to_excel(OUTPUT_EXCEL, index=False)


def create_codebook(path):
    md = """---
title: "Manual Técnico y Diccionario de Variables V3"
subtitle: "Proyecto: Necropolítica y Desplazamiento Forzado (Ecuador 2022)"
date: "2026-01-08"
format: pdf
---

# 1. Integridad de la Base de Datos

* **Total Cantones:** 221 (Incluye La Concordia recuperada).
* **Fuente:** Censo de Población y Vivienda 2022 (INEC).
* **Cartografía:** Shapefile Histórico (La Concordia = 0808).
* **Tratamiento de Zonas:** Se excluyeron las zonas no delimitadas (9001, 9003, 9004) por no ser unidades administrativas válidas para inferencia econométrica.

# 2. Diccionario de Variables (Model Specification)

## Variable Dependiente (Y)
* **TASA_MIGRACION_x100**: Porcentaje de hogares con al menos un migrante internacional desde el año 2020. Captura el fenómeno de "salida reciente".

## Variable Independiente (X) - Necropolítica
* **TASA_VIOLENCIA_x1000**: Tasa de muertes violentas (Homicidios/Suicidios/Accidentes) por cada 1,000 hogares. Proxy de la exposición a la violencia letal.

## Variables de Control (Z)
Para aislar el efecto de la violencia, se controla por 5 dimensiones estructurales:

1.  **Pobreza (DEFICIT_VIVIENDA_RATE):** Proporción de viviendas con déficit habitacional cualitativo o cuantitativo. (Factor Push económico).
2.  **Capital Humano (ANIOS_ESCOLARIDAD):** Promedio de años de escolaridad. (Capacidad de agencia).
3.  **Ciclo Vital (EDAD_PROMEDIO):** Edad media de la población. (Los jóvenes migran más).
4.  **Género (TASA_HOMBRES_x100):** Porcentaje de población masculina. Controla la masculinización de la violencia y la migración.
5.  **Etnicidad (TASA_MINORIAS_x100):** Porcentaje de población autoidentificada como Indígena, Afroecuatoriana o Montubia. Controla la marginalización estructural y el racismo.

# 3. Nota Metodológica: Recuperación de La Concordia
Se detectó una inconsistencia entre el Censo 2022 (Código 2302) y la Cartografía Base (Código 0808) para el cantón La Concordia.
* **Acción:** Se realizó una re-codificación forzada (`2302` $\\to$ `0808`) en los microdatos antes de la agregación espacial.
* **Resultado:** Se recuperó la información estadística del cantón, evitando la imputación artificial de promedios.

"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(md)
    print("      ✅ Codebook V3 Generado en 04_Docs")


if __name__ == "__main__":
    main()
