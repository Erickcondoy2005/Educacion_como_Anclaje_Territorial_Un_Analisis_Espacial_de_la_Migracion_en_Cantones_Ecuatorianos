import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import pytest
from necropolitica.spatial import convert_shapefile_to_parquet


def test_metadata_and_plot(tmp_path):
    pytest.importorskip("geopandas")
    pytest.importorskip("matplotlib")

    root = Path(".")
    shp = root / "01_Data" / "01_Raw" / "nxcantones.shp"
    if not shp.exists():
        pytest.skip("Shapefile not present")

    out_geo = tmp_path / "cantones_geo.parquet"
    out_wkt = tmp_path / "cantones_wkt.parquet"
    out_excel = tmp_path / "cantones.xlsx"

    res = convert_shapefile_to_parquet(
        shp, out_geo, out_wkt, out_excel=out_excel, overwrite=True
    )
    assert Path(res["geo_parquet"]).exists()
    df = pd.read_parquet(res["wkt_parquet"])
    assert "created_at" in df.columns
    assert "source_file" in df.columns
    assert "crs" in df.columns
    assert "crs_epsg" in df.columns

    # test module-level plotting function
    import geopandas as gpd
    from necropolitica.spatial import plot_gdf

    gdf = gpd.read_parquet(str(res["geo_parquet"]))
    out_png = tmp_path / "cantones_map.png"
    plot_gdf(gdf, out_png)
    assert out_png.exists()
