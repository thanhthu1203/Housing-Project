from pathlib import Path
import sys
import json
import unittest
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from prepare import clean, make_split, HousingImputer, NUM, CAT


class PreparationTests(unittest.TestCase):
    def fixture(self):
        frame = pd.read_csv(ROOT / "data/raw/AmesHousing.csv").iloc[:4].copy()
        frame.columns = [c.replace(" ", "").replace("/", "") for c in frame.columns]
        return frame

    def test_frontage_training_neighbourhood_median(self):
        f = self.fixture()
        f["Neighborhood"] = ["A", "A", "B", "B"]
        f["LotFrontage"] = [10, 30, 100, 200]
        imputer = HousingImputer().fit(f)
        q = f.iloc[:1].copy()
        q["LotFrontage"] = np.nan
        self.assertEqual(imputer.transform(q).LotFrontage.iloc[0], 20)

    def test_test_values_cannot_change_training_median(self):
        f = self.fixture()
        f["LotFrontage"] = [10, 20, 30, 40]
        imputer = HousingImputer().fit(f)
        q = f.iloc[:1].copy()
        q["LotFrontage"] = np.nan
        q["Neighborhood"] = "NeverSeen"
        self.assertEqual(imputer.transform(q).LotFrontage.iloc[0], 25)

    def test_duplicate_and_fixed_invalidity_counts(self):
        f = self.fixture()
        f.loc[f.index[1], "GrLivArea"] = 0
        f.loc[f.index[2], "SalePrice"] = -1
        f.loc[f.index[3], "YrSold"] = 2020
        f = pd.concat([f, f.iloc[:1]], ignore_index=True)
        out, log = clean(f)
        self.assertEqual(
            (
                log["exact_duplicates"],
                log["invalid_area"],
                log["invalid_price"],
                log["invalid_sale_year"],
            ),
            (1, 1, 1, 1),
        )
        self.assertEqual(len(out), 1)

    def test_split_is_frozen_disjoint_and_80_20(self):
        a = make_split(2930)
        self.assertEqual(a, make_split(2930))
        self.assertEqual((len(a["train"]), len(a["test"])), (2344, 586))
        self.assertFalse(set(a["train"]) & set(a["test"]))

    def test_display_has_no_missing_model_features(self):
        f = self.fixture()
        f.loc[f.index[0], "GarageArea"] = np.nan
        f.loc[f.index[0], "GarageType"] = np.nan
        result = HousingImputer().fit(f).transform(f)
        self.assertEqual(result.GarageArea.iloc[0], 0)
        self.assertFalse(result[NUM + CAT].isna().any().any())


if __name__ == "__main__":
    unittest.main()
