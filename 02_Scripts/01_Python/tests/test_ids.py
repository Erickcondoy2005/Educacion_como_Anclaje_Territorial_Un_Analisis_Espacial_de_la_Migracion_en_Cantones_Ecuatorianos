import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from necropolitica import ids


def test_create_full_geo_id_and_uid_hogar():
    df = pd.DataFrame(
        {"I01": [1, "2"], "I02": [1, "3"], "I10": [12, 34], "INH": [1, 2]}
    )
    df = ids.create_full_geo_id(df)
    assert "DPA_CANTON" in df.columns
    assert df.loc[0, "DPA_CANTON"] == "0101"
    assert df.loc[1, "DPA_CANTON"] == "0203"

    df["UID"] = ids.create_uid_hogar(df)
    assert df.loc[0, "UID"].startswith("0101")
    assert len(df.loc[0, "UID"]) >= 4


def test_ensure_dpa_key_force_4_digits():
    df = pd.DataFrame({"prov": [1, 1], "cant": [1, "1"]})
    df2 = ids.ensure_dpa_key(df.copy(), "prov", "cant")
    # enforce canonical 4-digit DPA
    assert df2.loc[0, "DPA_CANTON"] == "0101"
    assert df2.loc[1, "DPA_CANTON"] == "0101"
