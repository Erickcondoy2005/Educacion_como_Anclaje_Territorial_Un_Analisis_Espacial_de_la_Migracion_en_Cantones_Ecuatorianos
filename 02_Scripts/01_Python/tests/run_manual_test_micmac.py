import sys
from pathlib import Path

import pandas as pd

# Ensure package dir is on sys.path for imports when running tests directly
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lab_micmac_test import compute_micmac, load_data

# Basic compute test
print("Running manual checks...")
df = pd.DataFrame({"A": [1, 2, 3, 4, 5], "B": [2, 4, 6, 8, 10], "C": [5, 3, 6, 2, 7]})
res = compute_micmac(df)
print(res)
assert len(res) == 3
assert (res["Motricidad (Influencia)"] >= 0).all()

# Imputation test
p = Path("tests_tmp.csv")
df2 = pd.DataFrame({"A": [1.0, None, 3.0], "B": [2.0, 4.0, None], "C": [1.0, 2.0, 3.0]})
df2.to_csv(p, index=False)
df_imp = load_data(p, ["A", "B"], impute="mean")
print("Imputed df:", df_imp)
assert not df_imp.isna().any().any()

print("Manual checks passed")
