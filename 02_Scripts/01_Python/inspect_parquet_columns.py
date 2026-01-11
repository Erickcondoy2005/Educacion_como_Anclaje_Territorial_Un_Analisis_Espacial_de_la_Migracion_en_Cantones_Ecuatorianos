"""Inspecta columnas y tipos de archivos Parquet.

Uso:
    python inspect_parquet_columns.py <path-or-glob>

El script intenta usar pyarrow.parquet para leer el esquema de forma rápida.
Si pyarrow no está disponible, intenta con pandas (puede ser más lento).
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path
from typing import Iterable, List, Tuple


def find_files(pattern: str) -> List[Path]:
    p = Path(pattern)
    if p.exists() and p.is_file():
        return [p]
    # allow glob patterns
    return [Path(x) for x in glob.glob(pattern, recursive=True)]


def inspect_with_pyarrow(path: Path) -> List[Tuple[str, str]]:
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(str(path))
    schema = pf.schema.to_arrow_schema()
    return [(f.name, str(f.type)) for f in schema]


def inspect_with_pandas(path: Path) -> List[Tuple[str, str]]:
    import pandas as pd

    # read zero rows but rely on pyarrow/fastparquet engine through pandas
    try:
        # pandas does not expose schema without reading; read a single row if possible
        df = pd.read_parquet(str(path), engine=None)  # engine=None lets pandas choose
        return [(c, str(df[c].dtype)) for c in df.columns]
    except Exception:
        # fallback: try reading only the first row to get dtypes
        df = pd.read_parquet(str(path), engine=None, columns=None)
        return [(c, str(df[c].dtype)) for c in df.columns]


def inspect(paths: Iterable[Path]) -> dict:
    result = {}
    for p in paths:
        try:
            try:
                cols = inspect_with_pyarrow(p)
                method = "pyarrow"
            except Exception:
                cols = inspect_with_pandas(p)
                method = "pandas"
            result[str(p)] = {"method": method, "columns": cols}
        except Exception as e:
            result[str(p)] = {"error": repr(e)}
    return result


def main():
    ap = argparse.ArgumentParser(description="Inspecciona columnas de archivos Parquet")
    ap.add_argument(
        "pattern", help="Archivo Parquet o patrón glob (ej: data/*.parquet)"
    )
    ap.add_argument("--json", action="store_true", help="Salida en JSON")
    args = ap.parse_args()

    files = find_files(args.pattern)
    if not files:
        print(f"No se encontraron archivos para: {args.pattern}", file=sys.stderr)
        sys.exit(2)

    res = inspect(files)
    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        for f, info in res.items():
            print("=", f)
            if "error" in info:
                print("  ERROR:", info["error"])
                continue
            print("  método:", info["method"])
            for c, t in info["columns"]:
                print("   -", c, ":", t)


if __name__ == "__main__":
    main()
