import numpy as np
import pandas as pd
import pytest
from lab_micmac_test import compute_micmac, load_data


def test_compute_micmac_basic():
    # A is perfectly correlated with B (scaled), C is independent
    df = pd.DataFrame(
        {
            "A": [1, 2, 3, 4, 5],
            "B": [2, 4, 6, 8, 10],
            "C": [5, 3, 6, 2, 7],
        }
    )

    res = compute_micmac(df, method="spearman", dropna=False)
    assert len(res) == 3
    assert set(res.columns) >= {"Variable", "Motricidad (Influencia)", "Dependencia"}
    # Values non-negative
    assert (res["Motricidad (Influencia)"] >= 0).all()
    assert (res["Dependencia"] >= 0).all()


def test_load_data_impute_and_dropna(tmp_path):
    path = tmp_path / "tmp.xlsx"
    df = pd.DataFrame(
        {
            "A": [1.0, np.nan, 3.0],
            "B": [2.0, 4.0, np.nan],
            "C": [1.0, 2.0, 3.0],
        }
    )
    df.to_excel(path, index=False)

    # Impute mean
    df_imp = load_data(path, ["A", "B"], impute="mean", dropna=False)
    assert not df_imp.isna().any().any()

    # Dropna (complete-case) => only rows without any NA in selected vars
    df_drop = load_data(path, ["A", "B"], impute=None, dropna=True)
    assert df_drop.isna().sum().sum() == 0
    assert df_drop.shape[0] <= df.shape[0]

    # Missing file
    with pytest.raises(FileNotFoundError):
        load_data(path.parent / "nofile.xlsx", ["A"])
