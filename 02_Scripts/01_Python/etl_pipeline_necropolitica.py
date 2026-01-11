#!/usr/bin/env python3
"""ETL_BIGDATA_V1.0

Pipeline automático para transformar los .sav y el diccionario Excel
en `dataset_necropolitica_final.dta` listo para modelado espacial.

Requisitos:
 - Los archivos raw residen en: <root>/01_Data/01_Raw/
 - Outputs se escriben en: <root>/01_Data/02_Processed/

El script intenta operar con memoria limitada: usa `pyreadstat` y
solicita solo las columnas necesarias (usecols) cuando es posible.
"""

import argparse
import json
import logging
from pathlib import Path
from typing import Dict, List

import pandas as pd
import pyreadstat

# Transform utilities
from necropolitica.transform import (
    aggregate_migrants_recent,
    aggregate_population_total,
    aggregate_violent_deaths,
    compute_viv_controls,
)  # type: ignore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("etl_necropolitica")


def find_project_root(start: Path) -> Path:
    # If user runs from project root, return it; otherwise use start
    return start


def parse_dictionary(xlsx_path: Path, sheets: List[str]) -> Dict[str, Dict[str, str]]:
    logger.info("Parsing dictionary: %s", xlsx_path)
    master = {}
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Dictionary not found: {xlsx_path}")

    for sheet in sheets:
        try:
            df = pd.read_excel(
                xlsx_path, sheet_name=sheet, header=None, engine="openpyxl"
            )
        except Exception as e:
            logger.warning("Sheet %s not found or unreadable: %s", sheet, e)
            continue

        # Find header row that contains 'CÓDIGO DE VARIABLE' (case-insensitive)
        header_row_idx = None
        for i, row in df.iterrows():
            if row.astype(str).str.upper().str.contains("CÓDIGO DE VARIABLE").any():
                header_row_idx = i
                break

        if header_row_idx is None:
            logger.warning("Anchor 'CÓDIGO DE VARIABLE' not found in sheet %s", sheet)
            continue

        header = df.iloc[header_row_idx].fillna("").astype(str).tolist()
        data = df.iloc[header_row_idx + 1 :].copy()
        data.columns = header

        # Heurística: buscar columnas que parezcan código y etiqueta
        cols = {c.strip().upper(): c for c in data.columns}
        code_col = None
        label_col = None
        for k in cols:
            if "CÓDIGO" in k or "CODIGO" in k or "CODE" in k:
                code_col = cols[k]
            if "NOMBRE" in k or "DESCRIP" in k or "LABEL" in k:
                label_col = cols[k]

        if code_col is None:
            # try first column
            code_col = data.columns[0]
        if label_col is None and len(data.columns) > 1:
            label_col = data.columns[1]

        mapping = {}
        for _, r in data.iterrows():
            code = r.get(code_col)
            label = r.get(label_col) if label_col in r else ""
            if pd.isna(code) or str(code).strip() == "":
                continue
            mapping[str(code).strip()] = (
                str(label).strip() if not pd.isna(label) else ""
            )

        master[sheet] = mapping
        logger.info("Parsed %d entries from sheet %s", len(mapping), sheet)

    return master


def write_master_map(master: Dict, out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf8") as f:
        json.dump(master, f, ensure_ascii=False, indent=2)
    logger.info("Wrote master dictionary map to %s", out_path)


def read_sav_minimal(path: Path, usecols: List[str] = None):
    if not path.exists():
        raise FileNotFoundError(path)
    try:
        if usecols:
            df, meta = pyreadstat.read_sav(
                str(path), usecols=usecols, apply_value_formats=False
            )
        else:
            df, meta = pyreadstat.read_sav(str(path), apply_value_formats=False)
        return df
    except Exception as e:
        logger.exception("Failed reading %s: %s", path, e)
        raise


def safe_list_files(root: Path, pattern: str):
    return sorted(root.glob(pattern))


def process_mortalidad(
    files: List[Path], master_map: Dict, processed: Path
) -> pd.DataFrame:
    records = []
    for f in files:
        logger.info("Processing mortalidad file %s", f.name)
        # Determine available columns from master_map
        codes = set()
        candidate_codes = ["M06", "I01", "I02"]
        for c in candidate_codes:
            for sheet_map in master_map.values():
                if c in sheet_map:
                    codes.add(c)
        usecols = list(codes) if codes else None
        try:
            df = read_sav_minimal(f, usecols=usecols)
        except FileNotFoundError:
            logger.warning("Missing file %s", f)
            continue

        colnames = df.columns
        m06 = next((c for c in colnames if str(c).upper().startswith("M06")), None)
        i01 = next((c for c in colnames if str(c).upper().startswith("I01")), None)
        i02 = next((c for c in colnames if str(c).upper().startswith("I02")), None)

        if m06 is None:
            logger.warning("M06 not found in %s; skipping file", f.name)
            continue

        if i01 and i02:
            df = df[[c for c in [m06, i01, i02] if c in df.columns]]
            grp = aggregate_violent_deaths(df, m06, prov_col=i01, canton_col=i02)
        else:
            grp = pd.DataFrame()

        records.append(grp)

    if records:
        out = pd.concat(records).groupby("DPA_CANTON").sum().reset_index()
    else:
        out = pd.DataFrame(columns=["DPA_CANTON", "violent_deaths"])

    return out


def process_emigracion(files: List[Path], master_map: Dict) -> pd.DataFrame:
    records = []
    for f in files:
        logger.info("Processing emigracion file %s", f.name)
        candidate_codes = ["E01", "I01", "I02"]
        codes = set()
        for c in candidate_codes:
            for sheet_map in master_map.values():
                if c in sheet_map:
                    codes.add(c)
        usecols = list(codes) if codes else None
        try:
            df = read_sav_minimal(f, usecols=usecols)
        except FileNotFoundError:
            logger.warning("Missing file %s", f)
            continue

        colnames = df.columns
        e01 = next((c for c in colnames if str(c).upper().startswith("E01")), None)
        i01 = next((c for c in colnames if str(c).upper().startswith("I01")), None)
        i02 = next((c for c in colnames if str(c).upper().startswith("I02")), None)

        if e01 is None:
            logger.warning("E01 not found in %s; skipping file", f.name)
            continue

        if i01 and i02:
            grp = aggregate_migrants_recent(
                df[[c for c in [e01, i01, i02] if c in df.columns]],
                e_col=e01,
                prov_col=i01,
                canton_col=i02,
            )
        else:
            grp = pd.DataFrame()

        records.append(grp)

    if records:
        out = pd.concat(records).groupby("DPA_CANTON").sum().reset_index()
    else:
        out = pd.DataFrame(columns=["DPA_CANTON", "migrants_recent"])

    return out


def process_population_vivienda(
    pop_files: List[Path], viv_files: List[Path], master_map: Dict
) -> pd.DataFrame:
    # Aggregate population totals and controls
    records = []
    for f in pop_files:
        logger.info("Processing poblacion file %s", f.name)
        try:
            df = read_sav_minimal(f)
        except FileNotFoundError:
            logger.warning("Missing file %s", f)
            continue

        grp = aggregate_population_total(df)
        if not grp.empty:
            records.append(grp)
        else:
            logger.warning("Could not detect population columns in %s", f.name)

    if records:
        pop_df = pd.concat(records).groupby("DPA_CANTON").sum().reset_index()
    else:
        pop_df = pd.DataFrame(columns=["DPA_CANTON", "population_total"])

    # Vivienda: attempt to compute NBI, escolaridad promedio, desempleo joven
    control_frames = []
    for f in viv_files:
        logger.info("Processing vivienda file %s", f.name)
        try:
            df = read_sav_minimal(f)
        except FileNotFoundError:
            logger.warning("Missing file %s", f)
            continue

        colnames = df.columns
        i01 = next((c for c in colnames if str(c).upper().startswith("I01")), None)
        i02 = next((c for c in colnames if str(c).upper().startswith("I02")), None)
        nbi = next((c for c in colnames if "NBI" in str(c).upper()), None)
        edu = next(
            (
                c
                for c in colnames
                if "ESCOLAR" in str(c).upper() or "EDU" in str(c).upper()
            ),
            None,
        )
        desempleo = next((c for c in colnames if "DESEMP" in str(c).upper()), None)
        edad = next((c for c in colnames if "EDAD" in str(c).upper()), None)

        if i01 and i02:
            controls = compute_viv_controls(
                df,
                prov_col=i01,
                canton_col=i02,
                nbi_col=nbi,
                edu_col=edu,
                desempleo_col=desempleo,
                edad_col=edad,
            )
            if not controls.empty:
                control_frames.append(controls)

    if control_frames:
        controls = control_frames[0]
        for cf in control_frames[1:]:
            controls = controls.merge(cf, on="DPA_CANTON", how="outer")
    else:
        controls = pd.DataFrame(columns=["DPA_CANTON"])

    # Merge population and controls
    result = pop_df.merge(controls, on="DPA_CANTON", how="outer")
    return result


def consolidate_and_export(
    mortal_df: pd.DataFrame,
    emigr_df: pd.DataFrame,
    pop_viv_df: pd.DataFrame,
    out_path: Path,
):
    dfs = [mortal_df, emigr_df, pop_viv_df]
    base = pd.DataFrame({"DPA_CANTON": []})
    for d in dfs:
        if d is None or d.empty:
            continue
        base = base.merge(d, on="DPA_CANTON", how="outer") if not base.empty else d

    if base.empty:
        base = pd.DataFrame(columns=["DPA_CANTON"])

    # Auto-healing
    for col in ["violent_deaths", "migrants_recent"]:
        if col in base.columns:
            base[col] = base[col].fillna(0).astype(int)

    # Drop DPA codes that end with 90 (non-delimited)
    if "DPA_CANTON" in base.columns:
        base = base[~base["DPA_CANTON"].str.endswith("90")]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # Use pandas to_stata; user requested Stata 14+ — default pandas writer should be compatible in most setups
        base.to_stata(str(out_path), write_index=False)
        logger.info("Wrote final dataset to %s", out_path)
    except Exception as e:
        logger.exception("Failed writing Stata file: %s", e)
        # fallback: write parquet
        alt = out_path.with_suffix(".parquet")
        base.to_parquet(alt)
        logger.info("Wrote fallback parquet to %s", alt)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root", default=".", help="Project root (default: current dir)"
    )
    args = parser.parse_args()

    root = Path(args.root)
    root = find_project_root(root)
    raw = root / "01_Data" / "01_Raw"
    processed = root / "01_Data" / "02_Processed"

    # Phase 1: parse dictionary
    dict_path = raw / "DICCIONARIO_BDD_CANTON.xlsx"
    sheets = ["Vivienda", "Hogar", "Mortalidad", "Emigración", "Población"]
    try:
        master_map = parse_dictionary(dict_path, sheets)
        write_master_map(master_map, processed / "master_dictionary_map.json")
    except FileNotFoundError:
        logger.error(
            "Dictionary not found at %s; continuing but many mappings may be missing",
            dict_path,
        )
        master_map = {}

    # Phase 2: mining and sub-processes
    mort_files = safe_list_files(raw, "CPV_Mortalidad_*.sav")
    emigr_files = safe_list_files(raw, "CPV_Emigracion_*.sav") + safe_list_files(
        raw, "CPV_Emigración_*.sav"
    )
    pop_files = safe_list_files(raw, "CPV_Poblacion_*.sav") + safe_list_files(
        raw, "CPV_Población_*.sav"
    )
    viv_files = safe_list_files(raw, "CPV_Vivienda_*.sav")

    mortal_df = process_mortalidad(mort_files, master_map, processed)
    emigr_df = process_emigracion(emigr_files, master_map)
    pop_viv_df = process_population_vivienda(pop_files, viv_files, master_map)

    # Phase 3: consolidation and export
    out_file = processed / "dataset_necropolitica_final.dta"
    consolidate_and_export(mortal_df, emigr_df, pop_viv_df, out_file)


if __name__ == "__main__":
    main()
