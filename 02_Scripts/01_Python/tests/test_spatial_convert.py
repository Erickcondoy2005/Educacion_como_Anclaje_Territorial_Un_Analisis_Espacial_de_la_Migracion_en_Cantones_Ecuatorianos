import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from necropolitica.spatial import convert_shapefile_to_parquet


def test_convert_shapefile_to_parquet(tmp_path):
    pytest.importorskip("geopandas")
    root = Path(".")
    shp = root / "01_Data" / "01_Raw" / "nxcantones.shp"
    if not shp.exists():
        pytest.skip("Shapefile not present in this environment")

    out_geo = tmp_path / "cantones_geo.parquet"
    out_wkt = tmp_path / "cantones_wkt.parquet"
    out_excel = tmp_path / "cantones.xlsx"

    res = convert_shapefile_to_parquet(
        shp, out_geo, out_wkt, out_excel=out_excel, overwrite=True
    )

    assert Path(res["geo_parquet"]).exists()
    assert Path(res["wkt_parquet"]).exists()
    assert Path(res["excel"]).exists()
    assert res["count"] > 0

    # Read back the WKT parquet to ensure columns exist
    import pandas as pd

    df = pd.read_parquet(res["wkt_parquet"])
    assert "DPA_CANTON" in df.columns
    assert "WKT" in df.columns
    assert "CENTROID_X" in df.columns and "CENTROID_Y" in df.columns
    assert (
        "DPA_ANIO" not in df.columns
    )  # legacy column should be removed to avoid confusion
