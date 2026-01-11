"""Transformations and aggregations for necropolitica pipeline.

Functions are small, pure, and testable; they accept DataFrames and return aggregated DataFrames
with a `DPA_CANTON` key to make merging straightforward.
"""

from __future__ import annotations

from typing import Optional

import pandas as pd

from .ids import ensure_dpa_key


def aggregate_violent_deaths(
    df: pd.DataFrame, m06_col: str, prov_col: str = "I01", canton_col: str = "I02"
) -> pd.DataFrame:
    """Return DataFrame with columns ['DPA_CANTON','violent_deaths'].

    `m06_col` should be the column indicating cause/violence (1 => violent death).
    The function will coerce numeric where possible and count rows where m06==1.
    """
    if m06_col not in df.columns:
        return pd.DataFrame(columns=["DPA_CANTON", "violent_deaths"])

    df2 = df[[m06_col, prov_col, canton_col]].copy()
    df2 = ensure_dpa_key(df2, prov_col, canton_col)

    # Try numeric equality first
    try:
        mask = pd.to_numeric(df2[m06_col], errors="coerce") == 1
    except Exception:
        mask = df2[m06_col].astype(str).str.startswith("1")

    violent = df2[mask]
    if violent.empty:
        return pd.DataFrame(columns=["DPA_CANTON", "violent_deaths"])

    out = violent.groupby("DPA_CANTON").size().rename("violent_deaths").reset_index()
    return out


def aggregate_migrants_recent(
    df: pd.DataFrame,
    e_col: str,
    year_cutoff: int = 2021,
    prov_col: str = "I01",
    canton_col: str = "I02",
) -> pd.DataFrame:
    """Return DataFrame with ['DPA_CANTON','migrants_recent'] for entries with E >= year_cutoff."""
    if e_col not in df.columns:
        return pd.DataFrame(columns=["DPA_CANTON", "migrants_recent"])

    df2 = df[[e_col, prov_col, canton_col]].copy()
    df2 = ensure_dpa_key(df2, prov_col, canton_col)
    df2["_year"] = pd.to_numeric(df2[e_col], errors="coerce")

    df_recent = df2[df2["_year"] >= year_cutoff]
    if df_recent.empty:
        return pd.DataFrame(columns=["DPA_CANTON", "migrants_recent"])

    out = df_recent.groupby("DPA_CANTON").size().rename("migrants_recent").reset_index()
    return out


def aggregate_population_total(
    df: pd.DataFrame,
    pop_col: Optional[str] = None,
    prov_col: str = "I01",
    canton_col: str = "I02",
) -> pd.DataFrame:
    """Aggregate total population by canton. If `pop_col` is None, try to guess a reasonable column."""
    colnames = df.columns
    if pop_col is None:
        candidates = [
            c for c in colnames if "POBL" in c.upper() or c.upper().startswith("P0")
        ]
        pop_col = candidates[0] if candidates else None

    if pop_col is None or pop_col not in colnames:
        return pd.DataFrame(columns=["DPA_CANTON", "population_total"])

    df2 = df[[pop_col, prov_col, canton_col]].copy()
    df2 = ensure_dpa_key(df2, prov_col, canton_col)
    df2[pop_col] = pd.to_numeric(df2[pop_col], errors="coerce").fillna(0)

    out = (
        df2.groupby("DPA_CANTON")[pop_col]
        .sum()
        .rename("population_total")
        .reset_index()
    )
    return out


def compute_viv_controls(
    df: pd.DataFrame,
    prov_col: str = "I01",
    canton_col: str = "I02",
    nbi_col: Optional[str] = None,
    edu_col: Optional[str] = None,
    desempleo_col: Optional[str] = None,
    edad_col: Optional[str] = None,
) -> pd.DataFrame:
    """Compute control statistics by canton from vivienda data.

    Returns DataFrame with DPA_CANTON and any of: 'nbi_mean', 'edu_mean', 'unemp_young_rate'.
    """
    df2 = df.copy()
    df2 = ensure_dpa_key(df2, prov_col, canton_col)

    frames = []

    if nbi_col and nbi_col in df2.columns:
        series = df2.groupby("DPA_CANTON")[nbi_col].apply(
            lambda x: pd.to_numeric(x, errors="coerce").mean()
        )
        frames.append(series.rename("nbi_mean"))

    if edu_col and edu_col in df2.columns:
        series = df2.groupby("DPA_CANTON")[edu_col].apply(
            lambda x: pd.to_numeric(x, errors="coerce").mean()
        )
        frames.append(series.rename("edu_mean"))

    if (
        desempleo_col
        and edad_col
        and desempleo_col in df2.columns
        and edad_col in df2.columns
    ):
        df2["_edad_num"] = pd.to_numeric(df2[edad_col], errors="coerce")
        young = df2[(df2["_edad_num"] >= 18) & (df2["_edad_num"] <= 29)]
        if not young.empty:
            series = young.groupby("DPA_CANTON")[desempleo_col].apply(
                lambda x: pd.to_numeric(x, errors="coerce").mean()
            )
            frames.append(series.rename("unemp_young_rate"))

    if not frames:
        return pd.DataFrame(columns=["DPA_CANTON"])

    result = pd.concat(frames, axis=1).reset_index()
    return result
