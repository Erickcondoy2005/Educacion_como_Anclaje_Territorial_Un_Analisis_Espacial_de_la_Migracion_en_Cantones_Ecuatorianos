import argparse
import logging
from pathlib import Path
from typing import List, Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


DEFAULT_VARS = [
    "TASA_VIOLENCIA_x1000",
    "TASA_MIGRACION_x100",
    "DEFICIT_VIVIENDA_RATE",
    "ANIOS_ESCOLARIDAD",
    "EDAD_PROMEDIO",
]


def load_data(
    path: Path, vars: List[str], impute: Optional[str] = None, dropna: bool = False
) -> pd.DataFrame:
    """Load data from Excel and select variables.

    Args:
        path: Path to Excel file.
        vars: List of variable names to select.
        impute: Optional imputation strategy: None|'mean'|'median'.
        dropna: If True, drop any rows with NA across selected vars (complete-case).

    Returns:
        DataFrame with selected variables.

    Raises:
        FileNotFoundError: If file does not exist.
        KeyError: If any requested variable is missing.
    """
    if not path.exists():
        logging.error("Archivo no encontrado: %s", path)
        raise FileNotFoundError(f"Input file not found: {path}")

    # Support Excel and CSV inputs
    if path.suffix.lower() in (".xls", ".xlsx"):
        df = pd.read_excel(path)
    elif path.suffix.lower() in (".csv",):
        df = pd.read_csv(path)
    else:
        # Fallback: try read_excel then read_csv
        try:
            df = pd.read_excel(path)
        except Exception:
            df = pd.read_csv(path)

    logging.info("Sistema cargado: %d registros detectados.", df.shape[0])

    missing = [v for v in vars if v not in df.columns]
    if missing:
        logging.error("Faltan columnas requeridas en el archivo: %s", missing)
        raise KeyError(f"Missing required columns: {missing}")

    df_vars = df[vars].copy()

    if impute in ("mean", "median"):
        if impute == "mean":
            df_vars = df_vars.fillna(df_vars.mean())
        else:
            df_vars = df_vars.fillna(df_vars.median())
        logging.info("Imputación aplicada: %s", impute)
    elif dropna:
        df_vars = df_vars.dropna()
        logging.info(
            "Se aplicó dropna: filas con NA removidas (n=%d)", df_vars.shape[0]
        )
    else:
        logging.info("NAs preservados; corr será calculada por pares (pairwise).")

    return df_vars


def compute_micmac(
    df_sys: pd.DataFrame, method: str = "spearman", dropna: bool = False
) -> pd.DataFrame:
    """Compute MICMAC-like motricidad and dependencia from correlation matrix.

    Args:
        df_sys: DataFrame with only the variables of interest (columns are variables).
        method: Correlation method to use (default 'spearman').
        dropna: If True, uses complete-case correlation (drop rows with any NA first).

    Returns:
        DataFrame with columns ['Variable', 'Motricidad (Influencia)', 'Dependencia']
    """
    if df_sys.empty:
        logging.error("El DataFrame de entrada está vacío.")
        raise ValueError("Empty input dataframe")

    if dropna:
        corr_df = df_sys.dropna().corr(method=method).abs()
    else:
        corr_df = df_sys.corr(method=method).abs()

    motricidad = corr_df.sum(axis=1) - 1
    dependencia = corr_df.sum(axis=0) - 1

    micmac_results = pd.DataFrame(
        {
            "Variable": list(df_sys.columns),
            "Motricidad (Influencia)": motricidad.values,
            "Dependencia": dependencia.values,
        }
    )
    return micmac_results


def plot_micmac(
    micmac_results: pd.DataFrame,
    title: Optional[str] = None,
    save_path: Optional[Path] = None,
):
    """Plot motricidad vs dependencia with quartile lines and labels."""
    plt.figure(figsize=(12, 8))
    sns.set_style("whitegrid")

    sns.scatterplot(
        data=micmac_results,
        x="Dependencia",
        y="Motricidad (Influencia)",
        s=200,
        color="darkred",
    )

    mean_mot = micmac_results["Motricidad (Influencia)"].mean()
    mean_dep = micmac_results["Dependencia"].mean()

    plt.axhline(mean_mot, color="navy", linestyle="--")
    plt.axvline(mean_dep, color="navy", linestyle="--")

    # Labels
    plt.text(
        micmac_results["Dependencia"].max(),
        micmac_results["Motricidad (Influencia)"].max(),
        "ZONA DE PODER\n(Variables Clave)",
        ha="right",
        color="green",
        fontweight="bold",
    )

    plt.text(
        micmac_results["Dependencia"].max(),
        micmac_results["Motricidad (Influencia)"].min(),
        "ZONA DE RESULTADO\n(Síntomas)",
        ha="right",
        color="gray",
    )

    plt.text(
        micmac_results["Dependencia"].min(),
        micmac_results["Motricidad (Influencia)"].max(),
        "ZONA AUTÓNOMA\n(Desconectadas)",
        ha="left",
        color="blue",
    )

    plt.text(
        micmac_results["Dependencia"].min(),
        micmac_results["Motricidad (Influencia)"].min(),
        "ZONA DE PALANCA\n(Secundarias)",
        ha="left",
        color="orange",
    )

    for i in range(micmac_results.shape[0]):
        plt.text(
            micmac_results.Dependencia.iat[i] + 0.02,
            micmac_results["Motricidad (Influencia)"].iat[i],
            micmac_results.Variable.iat[i],
            fontsize=10,
        )

    plt.title(title or "Análisis Estructural MICMAC (Data-Driven)")
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=200)
        logging.info("Figura guardada en %s", save_path)
    else:
        plt.show()


def report_keys(micmac_results: pd.DataFrame) -> List[str]:
    """Return variables with motricidad above the mean."""
    mean_mot = micmac_results["Motricidad (Influencia)"].mean()
    fuertes = micmac_results[micmac_results["Motricidad (Influencia)"] > mean_mot]
    logging.info("Variables con alta motricidad: %s", fuertes["Variable"].tolist())
    return fuertes["Variable"].tolist()


def parse_args():
    parser = argparse.ArgumentParser(description="MICMAC-style analysis (simplified)")
    parser.add_argument(
        "--input", "-i", type=Path, required=True, help="Path to input Excel file"
    )
    parser.add_argument(
        "--vars",
        "-v",
        nargs="+",
        default=DEFAULT_VARS,
        help="Variables to include (space-separated). Defaults to preset list.",
    )
    parser.add_argument(
        "--dropna",
        action="store_true",
        help="Drop rows with any NA before correlation (complete-case)",
    )
    parser.add_argument(
        "--impute",
        choices=["none", "mean", "median"],
        default="none",
        help="Imputation strategy for missing values (default: none)",
    )
    parser.add_argument(
        "--save-plot", type=Path, help="Path to save the micmac plot (PNG/PDF)"
    )
    parser.add_argument(
        "--output", type=Path, help="Path to save micmac results as CSV"
    )
    parser.add_argument(
        "--method",
        choices=["spearman", "pearson"],
        default="spearman",
        help="Correlation method",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    impute = None if args.impute == "none" else args.impute

    try:
        df_sys = load_data(args.input, args.vars, impute=impute, dropna=args.dropna)
    except (FileNotFoundError, KeyError, ValueError) as e:
        logging.error(str(e))
        return

    micmac_results = compute_micmac(df_sys, method=args.method, dropna=args.dropna)

    if args.output:
        micmac_results.to_csv(args.output, index=False)
        logging.info("Resultados guardados en %s", args.output)

    report_keys(micmac_results)
    plot_micmac(
        micmac_results, title="Análisis MICMAC (Data-Driven)", save_path=args.save_plot
    )


if __name__ == "__main__":
    main()
