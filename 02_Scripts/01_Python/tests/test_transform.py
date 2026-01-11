import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
from necropolitica import transform as tr


def test_aggregate_violent_deaths():
    df = pd.DataFrame({"M06": [1, 0, 1], "I01": [1, 1, 1], "I02": [1, 1, 2]})
    out = tr.aggregate_violent_deaths(df, "M06", prov_col="I01", canton_col="I02")
    assert "DPA_CANTON" in out.columns
    # DPA for rows with M06==1: (1,1)->0101 (row0), (1,2)->0102 (row2)
    assert out.loc[out["DPA_CANTON"] == "0101", "violent_deaths"].iloc[0] == 1


def test_aggregate_migrants_recent():
    df = pd.DataFrame({"E01": [2022, 2019, 2021], "I01": [1, 1, 1], "I02": [1, 1, 1]})
    out = tr.aggregate_migrants_recent(
        df, "E01", year_cutoff=2021, prov_col="I01", canton_col="I02"
    )
    assert out["migrants_recent"].sum() == 2


def test_aggregate_population_total_and_controls():
    pop = pd.DataFrame({"POBL": [10, 20], "I01": [1, 1], "I02": [1, 2]})
    pop_out = tr.aggregate_population_total(
        pop, pop_col="POBL", prov_col="I01", canton_col="I02"
    )
    assert (
        pop_out.loc[pop_out["DPA_CANTON"] == "0101", "population_total"].iloc[0] == 10
    )

    viv = pd.DataFrame(
        {
            "NBI": [1, 0, 1],
            "ESCOLA": [5, 6, 7],
            "DESEMP": [1, 0, 1],
            "EDAD": [20, 25, 40],
            "I01": [1, 1, 1],
            "I02": [1, 1, 2],
        }
    )
    controls = tr.compute_viv_controls(
        viv,
        prov_col="I01",
        canton_col="I02",
        nbi_col="NBI",
        edu_col="ESCOLA",
        desempleo_col="DESEMP",
        edad_col="EDAD",
    )
    assert "nbi_mean" in controls.columns
    assert "edu_mean" in controls.columns
    # unemp_young_rate should exist for canton 0101 (two youngs: 20,25 with desemps 1 and 0 -> mean 0.5)
    val = controls.loc[controls["DPA_CANTON"] == "0101", "unemp_young_rate"].iloc[0]
    assert abs(val - 0.5) < 1e-8
