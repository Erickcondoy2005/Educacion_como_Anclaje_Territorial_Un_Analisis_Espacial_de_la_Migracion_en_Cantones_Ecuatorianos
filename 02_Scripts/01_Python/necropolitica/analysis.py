"""Analysis helpers: type optimization and model wrappers."""

from __future__ import annotations

from typing import Tuple

import pandas as pd


def optimize_types_for_parquet(df: pd.DataFrame) -> pd.DataFrame:
    """Convert object columns to categorical when cardinality is low to reduce size."""
    for col in df.select_dtypes(include=["object"]).columns:
        num_unique = df[col].nunique()
        num_total = len(df)
        if num_total > 0 and (num_unique / num_total) < 0.5:
            df[col] = df[col].astype("category")
    return df


def run_logit(df: pd.DataFrame, formula: str):
    """Run a logit model using statsmodels. Returns fitted model or raises ImportError if statsmodels missing."""
    try:
        import statsmodels.formula.api as smf
    except Exception as e:
        raise ImportError("statsmodels is required to run logit") from e

    model = smf.logit(formula=formula, data=df).fit(disp=0)
    return model


def odds_ratios_from_model(model) -> Tuple[pd.DataFrame, pd.Series]:
    """Return a DataFrame with exponentiated conf int and OR column and a Series of OR values."""
    import numpy as np

    params = model.params
    conf = model.conf_int()
    conf["OR"] = params
    conf.columns = ["2.5%", "97.5%", "OR"]
    odds_ratios = np.exp(conf)
    or_series = np.exp(params)
    return odds_ratios, or_series
