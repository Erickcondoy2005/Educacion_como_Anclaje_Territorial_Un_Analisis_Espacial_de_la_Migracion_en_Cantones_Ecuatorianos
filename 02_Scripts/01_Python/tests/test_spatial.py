import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from necropolitica import spatial as ns


def test_collapse_individual_to_canton():
    df = pd.DataFrame(
        {
            "DPA_CANTON": ["0101", "0101", "0201"],
            "VICTIMA_VIOLENCIA": [1, 0, 0],
            "HOGAR_MIGRANTE": [0, 1, 0],
            "EDAD": [20, 30, 40],
            "ESCOLARIDAD": [5, 6, 7],
            "DEFICIT_VIVIENDA": ["1", "0", "1"],
        }
    )

    out = ns.collapse_individual_to_canton(df)
    assert "POBLACION" in out.columns
    assert out.loc[out["DPA_CANTON"] == "0101", "POBLACION"].iloc[0] == 2
    assert "TASA_VIOLENCIA_x1000" in out.columns


def test_merge_and_export_skip_if_no_geopandas(tmp_path):
    # If geopandas not installed, functions should raise
    try:
        import geopandas  # noqa: F401
    except Exception:
        import pytest

        with pytest.raises(RuntimeError):
            ns.merge_with_shapefile(
                pd.DataFrame({"DPA_CANTON": []}), Path("does_not_exist.shp")
            )
