import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from necropolitica import analysis as na


def test_optimize_types_for_parquet():
    df = pd.DataFrame({"a": ["x", "x", "y"], "b": [1, 2, 3]})
    out = na.optimize_types_for_parquet(df.copy())
    assert out["a"].dtype.name in ("category", "object")


def test_run_logit_if_statsmodels():
    import pytest

    pytest.importorskip("statsmodels")

    df = pd.DataFrame(
        {
            "Y_MIGRACION": [0, 1, 0, 1, 0, 1],
            "X_VIOLENCIA": [0, 1, 0, 1, 0, 1],
            "EDAD": [20, 30, 40, 25, 60, 35],
            "SEXO": ["M", "F", "M", "F", "M", "F"],
            "ETNIA": ["A", "A", "B", "B", "A", "B"],
            "DEFICIT_HABITACIONAL": ["0", "1", "0", "1", "0", "1"],
        }
    )

    formula = "Y_MIGRACION ~ X_VIOLENCIA + EDAD + C(SEXO) + C(ETNIA) + C(DEFICIT_HABITACIONAL)"
    model = na.run_logit(df, formula)
    odds_df, or_series = na.odds_ratios_from_model(model)
    assert "X_VIOLENCIA" in or_series.index
