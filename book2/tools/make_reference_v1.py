"""The versioned reference-curve file, starting with version 1 of every ship's curves (Chapter 14)."""
from pathlib import Path

import pandas as pd

curves = pd.read_csv("data/raw/fleet/reference_curves_fleet.csv")
curves.insert(2, "version", "v1")
curves.insert(3, "effective_from", "2023-01-01")
Path("reference").mkdir(exist_ok=True)
curves.drop(columns=["trim_m"]).to_csv("reference/reference_curves.csv", index=False)
