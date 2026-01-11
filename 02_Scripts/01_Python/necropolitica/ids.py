"""ID normalization utilities for necropolitica

Functions to create DPA codes and household IDs consistently across scripts.
"""

from __future__ import annotations

import pandas as pd


def ensure_dpa_key(
    df: pd.DataFrame, prov_col: str, canton_col: str, out_col: str = "DPA_CANTON"
) -> pd.DataFrame:
    """Create/ensure a DPA_CANTON key combining province and canton columns.

    ENFORCE 4-DIGIT DPA: province (2 digits) + canton (2 digits), both zero-padded.

    Returns the same DataFrame with `out_col` added.
    """
    if prov_col not in df.columns or canton_col not in df.columns:
        return df

    prov = df[prov_col].astype(str).str.strip().str.split(".").str[0]
    cant = df[canton_col].astype(str).str.strip().str.split(".").str[0]

    # Force 2-digit padding for canton to ensure canonical 4-digit DPA (prov 2 + cant 2)
    prov_padded = prov.str.zfill(2)
    cant_padded = cant.str.zfill(2)

    df[out_col] = prov_padded + cant_padded
    return df


def create_full_geo_id(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize `I01` (prov) and `I02` (canton) to create `DPA_CANTON` and `PROV_ID`/`CANT_ID`.

    Uses 2-digit padding for both province and canton (produces 4-digit DPA like '0101').
    """
    prov = df["I01"].astype(str).str.strip().str.split(".").str[0]
    cant = df["I02"].astype(str).str.strip().str.split(".").str[0]

    df["PROV_ID"] = prov.str.zfill(2)
    df["CANT_ID"] = cant.str.zfill(2)
    df["DPA_CANTON"] = df["PROV_ID"] + df["CANT_ID"]
    return df


def create_uid_hogar(df: pd.DataFrame) -> pd.Series:
    """Create household UID: DPA_CANTON + I10 (vivienda, 7 digits) + INH (hogar, 2 digits)."""
    return (
        df["DPA_CANTON"]
        + df["I10"].astype(str).str.split(".").str[0].str.zfill(7)
        + df["INH"].astype(str).str.split(".").str[0].str.zfill(2)
    )
