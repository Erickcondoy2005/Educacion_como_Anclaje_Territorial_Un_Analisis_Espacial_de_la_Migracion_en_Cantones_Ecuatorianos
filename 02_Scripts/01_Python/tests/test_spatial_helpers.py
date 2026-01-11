import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from necropolitica.spatial import compute_dpa


def test_compute_dpa_basic():
    s = pd.Series([1, "2", "1701", " 1701A", None, ""])
    out = compute_dpa(s)
    assert out.iloc[0] == "0001"
    assert out.iloc[1] == "0002"
    assert out.iloc[2] == "1701"
    assert out.iloc[3] == "1701"
    assert out.iloc[4] == "0000"
    assert out.iloc[5] == "0000"
