"""Validate the full data, freeze a split, and fit train-only imputation rules."""

from pathlib import Path
import json
import hashlib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / "config/study.json").read_text())
NUM = CFG["numeric"]
CAT = CFG["categorical"]
FEATURES = NUM + CAT
QUALITY = {"Po": 1, "Fa": 2, "TA": 3, "Gd": 4, "Ex": 5}


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def normalize(frame):
    frame = frame.copy()
    frame.columns = [c.replace(" ", "").replace("/", "") for c in frame.columns]
    return frame


def clean(frame):
    data = normalize(frame)
    counts = {"rows_in": len(data)}
    duplicates = data.duplicated()
    counts["exact_duplicates"] = int(duplicates.sum())
    data = data.loc[~duplicates].copy()
    checks = [
        (
            "invalid_price",
            pd.to_numeric(data.SalePrice, errors="coerce").le(0)
            | pd.to_numeric(data.SalePrice, errors="coerce").isna(),
        ),
        (
            "invalid_area",
            pd.to_numeric(data.GrLivArea, errors="coerce").le(0)
            | pd.to_numeric(data.GrLivArea, errors="coerce").isna(),
        ),
    ]
    for name, mask in checks:
        mask = mask.reindex(data.index, fill_value=False)
        counts[name] = int(mask.sum())
        data = data.loc[~mask].copy()
    invalid_year = ~pd.to_numeric(data.YrSold, errors="coerce").between(2006, 2010)
    counts["invalid_sale_year"] = int(invalid_year.sum())
    data = data.loc[~invalid_year].copy()
    # Price and area extremes are deliberately retained unless a fixed invalidity rule applies.
    data["id"] = (
        data["Order"].astype(int).astype(str)
        if "Order" in data
        else (data.index + 1).astype(str)
    )
    data = data.reset_index(drop=True)
    counts["rows_out"] = len(data)
    return data, counts


class HousingImputer(TransformerMixin, BaseEstimator):
    """Fit medians in a training fold only; absence differs from an unknown reading."""

    def fit(self, X, y=None):
        work = X.copy()
        k = work["KitchenQual"]
        work["KitchenQual"] = k.map(QUALITY).fillna(pd.to_numeric(k, errors="coerce"))
        self.medians_ = {
            c: float(pd.to_numeric(work[c], errors="coerce").median())
            for c in NUM + ["LotFrontage"]
        }
        self.frontage_ = (
            pd.to_numeric(work.LotFrontage, errors="coerce")
            .groupby(work.Neighborhood)
            .median()
            .dropna()
            .to_dict()
        )
        return self

    def transform(self, X):
        work = X.copy()
        k = work.KitchenQual
        work["KitchenQual"] = k.map(QUALITY).fillna(pd.to_numeric(k, errors="coerce"))
        for c in NUM + ["LotFrontage"]:
            work[c] = pd.to_numeric(work[c], errors="coerce")
        # Semantic zero only when the source also indicates no structure.
        no_garage = work.GarageType.isna() | work.GarageType.eq("None")
        no_basement = work.BsmtQual.isna() | work.BsmtQual.eq("None")
        work.loc[work.GarageArea.isna() & no_garage, "GarageArea"] = 0.0
        work.loc[work.TotalBsmtSF.isna() & no_basement, "TotalBsmtSF"] = 0.0
        work.LotFrontage = work.LotFrontage.fillna(
            work.Neighborhood.map(self.frontage_)
        ).fillna(self.medians_["LotFrontage"])
        for c in NUM:
            work[c] = work[c].fillna(self.medians_[c])
        for c in CAT:
            work[c] = work[c].fillna("Missing").astype(str)
        return work


def make_split(n, seed=42):
    train, test = train_test_split(
        np.arange(n), test_size=0.2, random_state=seed, shuffle=True
    )
    return {"seed": seed, "train": train.tolist(), "test": test.tolist()}


def imputation_audit(raw, display, split):
    result = []
    for c in NUM + CAT + ["LotFrontage"]:
        missing = raw[c].isna()
        rule = (
            "Training neighbourhood median; fallback training global median. Not a"
            " predictor."
            if c == "LotFrontage"
            else (
                "Zero only for documented absence; otherwise training median."
                if c in ["GarageArea", "TotalBsmtSF"]
                else (
                    "Missing category."
                    if c in CAT
                    else (
                        "Training median; KitchenQual mapped Po=1, Fa=2, TA=3, Gd=4,"
                        " Ex=5."
                        if c == "KitchenQual"
                        else "Training median."
                    )
                )
            )
        )
        result.append(
            {
                "variable": c,
                "missing_all": int(missing.sum()),
                "imputed_train": int(missing.iloc[split["train"]].sum()),
                "imputed_test": int(missing.iloc[split["test"]].sum()),
                "rule": rule,
            }
        )
    return result


def main():
    raw = ROOT / "data/raw"
    if not (raw / "AmesHousing.csv").exists():
        from fetch_data import fetch

        fetch()
    manifest = json.loads((raw / "manifest.json").read_text())
    assert (
        hashlib.sha256((raw / "AmesHousing.csv").read_bytes()).hexdigest()
        == manifest["files"]["AmesHousing.csv"]
    ), "Raw CSV checksum mismatch"
    source = pd.read_csv(raw / "AmesHousing.csv")
    assert len(source) == 2930, "Expected the full 2930-row Ames dataset"
    data, log = clean(source)
    split = make_split(len(data), CFG["seed"])
    imputer = HousingImputer().fit(data.iloc[split["train"]])
    display = imputer.transform(data)
    data.to_csv(ROOT / "data/processed/cleaned.csv", index=False)
    display.to_csv(ROOT / "data/processed/display.csv", index=False)
    dump(ROOT / "data/processed/split.json", split)
    dump(ROOT / "data/processed/cleaning_log.json", log)
    missing = {c: int(v) for c, v in data.isna().sum().items() if v}
    dump(ROOT / "data/processed/missing_values.json", missing)
    audit = imputation_audit(data, display, split)
    dump(
        ROOT / "data/processed/imputation.json",
        {
            "fit_on_train_only": True,
            "training_medians": imputer.medians_,
            "variables": audit,
        },
    )
    print(
        json.dumps(
            {
                "shape": list(source.shape),
                "cleaning": log,
                "train": len(split["train"]),
                "test": len(split["test"]),
                "missing_core": {
                    c: int(data[c].isna().sum())
                    for c in FEATURES + ["LotFrontage"]
                    if data[c].isna().any()
                },
                "retained_high_price_outliers": True,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
