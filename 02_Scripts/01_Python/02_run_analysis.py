import sys
from pathlib import Path

import pandas as pd

# =============================================================================
# CONFIGURACIÓN TÁCTICA
# =============================================================================
PROJECT_ROOT = Path.cwd()
DATA_DIR = PROJECT_ROOT / "01_Data" / "02_Processed" / "Stata_Final"
INPUT_FILE = DATA_DIR / "Master_Necropolitica_2022.dta"
OUTPUT_PARQUET = DATA_DIR / "Master_Necropolitica_2022.parquet"


def main():
    print(">>> INICIANDO PROTOCOLO: ANÁLISIS PRELIMINAR & FORMATTING <<<")

    # 1. CARGA DE DATOS (Lectura .dta)
    if not INPUT_FILE.exists():
        print(f"❌ ERROR: No encuentro el archivo {INPUT_FILE}")
        print("   Ejecuta primero el script 01_build_dataset.py")
        sys.exit(1)

    print("\n[1/3] Leyendo Base Maestra (.dta)...")
    try:
        # Leemos el archivo Stata
        df = pd.read_stata(INPUT_FILE)
        print(f"      -> Leídas {len(df):,} filas.")
    except Exception as e:
        print(f"CRITICAL ERROR leyendo .dta: {e}")
        sys.exit(1)

    # 2. GENERACIÓN DE PARQUET (Para Visualización en VS Code)
    print("\n[2/3] Generando Espejo Parquet (Optimizado)...")
    try:
        # Optimización de tipos y guardado usando necropolitica.analysis
        from necropolitica.analysis import optimize_types_for_parquet  # type: ignore

        df = optimize_types_for_parquet(df)
        df.to_parquet(OUTPUT_PARQUET, engine="pyarrow", compression="snappy")
        print(f"      ✅ Guardado: {OUTPUT_PARQUET}")
        print("      (Ahora puedes abrir este archivo con 'Data Wrangler' en VS Code)")
    except Exception as e:
        print(f"⚠️ Alerta: No se pudo guardar el Parquet: {e}")

    # 3. MODELADO ECONOMÉTRICO (Logit)
    print("\n[3/3] Ejecutando Modelo Logit (Necropolítica -> Migración)...")

    # Definimos las variables
    # Y = Y_MIGRACION (0/1)
    # X = X_VIOLENCIA (0/1)
    # Controles: SEXO (Categórico), EDAD (Numérico), ETNIA (Categórico), DEFICIT_HABITACIONAL (Categórico)

    print("      -> Preparando matriz de regresión...")

    # Limpieza rápida de nulos para la regresión
    model_vars = [
        "Y_MIGRACION",
        "X_VIOLENCIA",
        "SEXO",
        "EDAD",
        "ETNIA",
        "DEFICIT_HABITACIONAL",
    ]
    df_reg = df[model_vars].dropna()

    # Fórmula estilo R/Stata
    # C(...) indica variable Categórica
    formula = "Y_MIGRACION ~ X_VIOLENCIA + EDAD + C(SEXO) + C(ETNIA) + C(DEFICIT_HABITACIONAL)"

    print(f"      -> Ajustando modelo: {formula}")
    print("      (Esto puede tardar unos minutos por la cantidad de datos...)")

    try:
        from necropolitica.analysis import (  # type: ignore
            odds_ratios_from_model,
            run_logit,
        )

        logit_model = run_logit(df_reg, formula)

        print("\n" + "=" * 80)
        print("RESULTADOS DEL MODELO LOGIT PRELIMINAR")
        print("=" * 80)
        print(logit_model.summary())

        # Interpretación con odds ratios
        print("\n>>> INTERPRETACIÓN (ODDS RATIOS):")
        odds_df, or_series = odds_ratios_from_model(logit_model)
        or_violencia = or_series.loc["X_VIOLENCIA"]
        print("Impacto de la VIOLENCIA en la MIGRACIÓN:")
        print(
            f"Una familia víctima de violencia tiene {or_violencia:.2f} veces más probabilidad de migrar"
        )
        print("(Controlando por Pobreza, Etnia y Edad)")

        print("=" * 80)

    except ImportError as e:
        print(f"❌ No se puede ejecutar la regresión: falta dependencia: {e}")
    except Exception as e:
        print(f"❌ Error en la regresión: {e}")
        print("Posible causa: Colinealidad perfecta o falta de convergencia.")


if __name__ == "__main__":
    main()
