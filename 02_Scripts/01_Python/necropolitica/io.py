"""IO utilities for necropolitica ETL

Contains functions to convert .sav files to Parquet using pyreadstat and pyarrow.
Designed to be imported by CLI wrappers to keep backward compatibility.
"""

from __future__ import annotations

import logging
import math
from pathlib import Path

logger = logging.getLogger(__name__)


def check_dependencies() -> None:
    """Raise an ImportError if required libraries are missing."""
    try:
        import pandas as pd  # noqa: F401
        import pyarrow as pa  # noqa: F401
        import pyarrow.parquet as pq  # noqa: F401
        import pyreadstat  # noqa: F401
    except ImportError as e:
        raise ImportError(f"Missing dependency: {e}") from e


def convert_sav_file(sav_path: Path, out_path: Path, chunksize: int = 100_000) -> int:
    """Convert a single .sav file to Parquet.

    Returns number of rows written.
    """
    check_dependencies()
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq
    import pyreadstat

    writer = None
    total_rows = 0

    sav_path = sav_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    reader = pyreadstat.read_file_in_chunks(
        pyreadstat.read_sav, str(sav_path), chunksize=chunksize
    )

    for i, chunk in enumerate(reader):
        if isinstance(chunk, tuple):
            df = chunk[0]
        else:
            df = chunk

        if not isinstance(df, pd.DataFrame):
            df = pd.DataFrame(df)

        # Hygiene
        df.columns = df.columns.str.strip().str.upper()
        df = df.astype(str)

        table = pa.Table.from_pandas(df, preserve_index=False)

        if writer is None:
            if out_path.exists():
                out_path.unlink()
            writer = pq.ParquetWriter(str(out_path), table.schema)

        writer.write_table(table)
        total_rows += len(df)

        if i % 10 == 0:
            logger.info(
                "%s: %s filas procesadas...",
                sav_path.name,
                f"{total_rows:,}".replace(",", "."),
            )

    if writer:
        try:
            writer.close()
        except Exception:
            pass

    if out_path.exists():
        size_mb = math.ceil(out_path.stat().st_size / (1024 * 1024))
        logger.info("Wrote %s (%s MB)", out_path.name, size_mb)

    return total_rows


def convert_sav_dir(
    input_dir: Path, output_dir: Path, chunksize: int = 100_000
) -> None:
    """Convert all .sav files in `input_dir` to Parquet in `output_dir`.

    Keeps behavior compatible with the original script (raises on missing dirs).
    """
    check_dependencies()

    project_root = input_dir
    if not (project_root.exists() and (project_root.parent / "01_Data").exists()):
        # Allow calling from project root; do not strictly enforce too much here.
        logger.debug("Input dir %s existence: %s", input_dir, input_dir.exists())

    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)

    sav_files = sorted(input_dir.rglob("*.sav"))
    if not sav_files:
        raise FileNotFoundError(f"No .sav files found in {input_dir}")

    for sav in sav_files:
        logger.info("Processing %s", sav.name)
        out_path = output_dir / (sav.stem + ".parquet")
        try:
            convert_sav_file(sav, out_path, chunksize=chunksize)
        except Exception as e:
            logger.exception("Failed processing %s: %s", sav, e)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Convert .sav files to Parquet")
    parser.add_argument("input_dir", help="Directory with .sav files")
    parser.add_argument("output_dir", help="Output directory for Parquet files")
    parser.add_argument("--chunksize", type=int, default=100000)
    args = parser.parse_args()

    convert_sav_dir(
        Path(args.input_dir), Path(args.output_dir), chunksize=args.chunksize
    )
