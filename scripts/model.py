"""One Ridge model: train-only CV, bootstrap uncertainty and frozen holdout metrics."""

from pathlib import Path
import json
import warnings
import time
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits
from prepare import ROOT, CFG, NUM, CAT, FEATURES, HousingImputer, dump

warnings.filterwarnings("ignore", message="Found unknown categories")
GROUPS = {
    **{
        k: "Size"
        for k in ["GrLivArea", "TotalBsmtSF", "1stFlrSF", "GarageArea", "LotArea"]
    },
    **{k: "Rooms" for k in ["BedroomAbvGr", "FullBath", "TotRmsAbvGrd"]},
    **{k: "Quality" for k in ["OverallQual", "OverallCond", "KitchenQual"]},
    **{k: "Age" for k in ["YearBuilt", "YearRemodAdd"]},
    "Neighborhood": "Location",
    "HouseStyle": "Type",
    "BldgType": "Type",
    "CentralAir": "Other",
    "Fireplaces": "Other",
}

STEPS = {
    "GrLivArea": 100,
    "TotalBsmtSF": 100,
    "1stFlrSF": 100,
    "GarageArea": 100,
    "LotArea": 1000,
    "YearBuilt": 10,
    "YearRemodAdd": 10,
}

LABELS = {
    "GrLivArea": "Above-ground living area",
    "TotalBsmtSF": "Basement area",
    "1stFlrSF": "First-floor area",
    "GarageArea": "Garage area",
    "LotArea": "Lot area",
    "BedroomAbvGr": "Bedrooms above ground",
    "FullBath": "Full bathrooms above ground",
    "TotRmsAbvGrd": "Rooms above ground (excl. baths)",
    "OverallQual": "Material and finish quality",
    "OverallCond": "Overall condition",
    "YearBuilt": "Construction year",
    "YearRemodAdd": "Remodel year",
    "Fireplaces": "Fireplaces",
    "KitchenQual": "Kitchen quality",
}


def pipeline(estimator):
    design = ColumnTransformer(
        [
            ("num", StandardScaler(), NUM),
            (
                "cat",
                OneHotEncoder(drop="first", handle_unknown="ignore", sparse_output=False),
                CAT,
            ),
        ],
        remainder="drop",
    )
    return Pipeline(
        [("impute", HousingImputer()), ("design", design), ("regressor", estimator)]
    )


def metrics(ylog, pred):
    ylog = np.asarray(ylog)
    pred = np.asarray(pred)
    assert np.isfinite(pred).all(), "Nonfinite prediction"
    y = np.exp(ylog)
    p = np.exp(pred)
    err = y - p
    assert np.isfinite(p).all(), "Overflow on back-transformation"
    ss = float(np.sum((ylog - ylog.mean()) ** 2))
    return {
        "rmse_log": float(np.sqrt(np.mean((ylog - pred) ** 2))),
        "r2_log": float(1 - np.sum((ylog - pred) ** 2) / ss) if ss else None,
        "mae_usd": float(np.mean(abs(err))),
        "rmse_usd": float(np.sqrt(np.mean(err**2))),
        "mdape_pct": float(np.median(abs(err) / y) * 100),
        "bias_usd": float(np.mean(err)),
        "n": len(y),
    }


def cv_evaluate(frame, y, estimator, folds):
    scores = []
    for train, val in KFold(n_splits=folds, shuffle=True, random_state=CFG["seed"]).split(
        frame
    ):
        fitted = pipeline(clone(estimator)).fit(frame.iloc[train], y[train])
        scores.append(metrics(y[val], fitted.predict(frame.iloc[val])))
    keys = ["rmse_log", "r2_log", "mae_usd", "rmse_usd", "mdape_pct"]
    return {
        "folds": folds,
        "n_training": len(frame),
        "mean": {k: float(np.mean([s[k] for s in scores])) for k in keys},
        "sd": {k: float(np.std([s[k] for s in scores], ddof=1)) for k in keys},
        "fold_scores": scores,
    }


def group_metrics(frame, pred_log):
    work = frame[["SalePrice", "Neighborhood", "YrSold", "YearBuilt"]].copy()
    work["pred"] = np.exp(pred_log)
    work["error"] = work.SalePrice - work.pred
    work["age"] = work.YrSold - work.YearBuilt
    work["age_band"] = pd.cut(
        work.age,
        [-np.inf, 20, 50, np.inf],
        labels=["Under 20 years", "20–49 years", "50 years and over"],
        right=False,
    ).astype(str)
    work["price_band"] = pd.cut(
        work.SalePrice,
        [-np.inf, 100000, 200000, 300000, np.inf],
        labels=["Under $100k", "$100k–$200k", "$200k–$300k", "$300k+"],
        right=False,
    ).astype(str)
    out = {}
    for column in ["Neighborhood", "age_band", "price_band"]:
        values = []
        for name, part in work.groupby(column, observed=True):
            values.append(
                {
                    "group": str(name),
                    "n": len(part),
                    "mae_usd": float(abs(part.error).mean()),
                    "bias_usd": float(part.error.mean()),
                    "residual_variance_usd2": (
                        float(part.error.var(ddof=1)) if len(part) > 1 else None
                    ),
                }
            )
        out[column] = sorted(values, key=lambda r: r["mae_usd"], reverse=True)
    return out


def export_spec(pipe, frame):
    imputer = pipe.named_steps["impute"]
    design = pipe.named_steps["design"]
    reg = pipe.named_steps["regressor"]
    scaler = design.named_transformers_["num"]
    encoder = design.named_transformers_["cat"]
    return {
        "numeric": NUM,
        "categorical": CAT,
        "means": scaler.mean_.tolist(),
        "scales": scaler.scale_.tolist(),
        "category_levels": {k: list(v) for k, v in zip(CAT, encoder.categories_)},
        "encoded_names": list(design.get_feature_names_out()),
        "intercept": float(reg.intercept_),
        "coefficients": reg.coef_.tolist(),
        "training_medians": imputer.medians_,
        "n_training": len(frame),
    }


def coefficient_rows(pipe, key, lower, upper, se, anchor, n_training):
    spec = export_spec(pipe, pd.DataFrame(index=range(1)))
    encoder = pipe.named_steps["design"].named_transformers_["cat"]
    rows = []
    j = 0
    for k in NUM:
        scale = spec["scales"][j]
        step = STEPS.get(k, 1)
        unit = (
            f"+{step} sq ft"
            if k in ["GrLivArea", "TotalBsmtSF", "1stFlrSF", "GarageArea", "LotArea"]
            else (
                f"+{step} years"
                if k in ["YearBuilt", "YearRemodAdd"]
                else (
                    "+1 quality point"
                    if k in ["OverallQual", "OverallCond", "KitchenQual"]
                    else "+1 count"
                )
            )
        )
        beta = float(spec["coefficients"][j])
        lo = float(lower[j])
        hi = float(upper[j])
        raw_beta = beta / scale
        raw_lo = lo / scale
        raw_hi = hi / scale
        rows.append(
            {
                "id": k,
                "feature": k,
                "label": LABELS[k],
                "group": GROUPS[k],
                "kind": "numeric",
                "step": step,
                "unit": unit,
                "beta_standardized": beta,
                "lower_standardized": lo,
                "upper_standardized": hi,
                "se_standardized": None if se is None else float(se[j]),
                "beta_log_unit": raw_beta,
                "lower_log_unit": raw_lo,
                "upper_log_unit": raw_hi,
                "effect_usd": float(anchor * np.expm1(raw_beta * step)),
                "lower_usd": float(anchor * np.expm1(raw_lo * step)),
                "upper_usd": float(anchor * np.expm1(raw_hi * step)),
                "percent": float(100 * np.expm1(raw_beta * step)),
                "n_training": n_training,
            }
        )
        j += 1
    for k, levels in zip(CAT, encoder.categories_):
        for level in levels[1:]:
            beta = float(spec["coefficients"][j])
            lo = float(lower[j])
            hi = float(upper[j])
            rows.append(
                {
                    "id": f"{k}={level}",
                    "feature": k,
                    "label": f"{k}: {level} vs {levels[0]}",
                    "group": GROUPS[k],
                    "kind": "categorical",
                    "step": 1,
                    "unit": f"{level} vs {levels[0]}",
                    "beta_standardized": beta,
                    "lower_standardized": lo,
                    "upper_standardized": hi,
                    "se_standardized": None if se is None else float(se[j]),
                    "beta_log_unit": beta,
                    "lower_log_unit": lo,
                    "upper_log_unit": hi,
                    "effect_usd": float(anchor * np.expm1(beta)),
                    "lower_usd": float(anchor * np.expm1(lo)),
                    "upper_usd": float(anchor * np.expm1(hi)),
                    "percent": float(100 * np.expm1(beta)),
                    "n_training": n_training,
                }
            )
            j += 1
    return rows


def run():
    started = time.time()
    data = pd.read_csv(ROOT / "data/processed/cleaned.csv", dtype={"id": str})
    split = json.loads((ROOT / "data/processed/split.json").read_text())
    tr = data.iloc[split["train"]].copy()
    te = data.iloc[split["test"]].copy()
    y = np.log(tr.SalePrice.to_numpy())
    grid = [
        {
            "alpha": alpha,
            "cv": cv_evaluate(tr, y, Ridge(alpha=alpha), CFG["ridge_cv_folds"]),
        }
        for alpha in CFG["ridge_alphas"]
    ]
    best = min(grid, key=lambda v: v["cv"]["mean"]["rmse_log"])
    alpha = best["alpha"]
    selection = {
        "selected_model": "ridge",
        "ridge_alpha": alpha,
        "test_used_for_selection": False,
        "selection_metric": CFG["selection_metric"],
        "grid": grid,
    }
    # Freeze the training-only choice before evaluating the held-out houses.
    dump(ROOT / "data/processed/selection.json", selection)
    fitted = pipeline(Ridge(alpha=alpha)).fit(tr, y)
    Xtr = fitted.named_steps["design"].transform(
        fitted.named_steps["impute"].transform(tr)
    )
    rng = np.random.default_rng(CFG["seed"])
    draws = []
    for _ in range(CFG["bootstrap_resamples"]):
        indices = rng.integers(0, len(tr), len(tr))
        draws.append(Ridge(alpha=alpha).fit(Xtr[indices], y[indices]).coef_)
    lo, hi = np.quantile(np.asarray(draws), [0.025, 0.975], axis=0)
    anchor = float(np.exp(np.median(y)))
    coefs = {"ridge": coefficient_rows(fitted, "ridge", lo, hi, None, anchor, len(tr))}
    pred = fitted.predict(te)
    evaluation = {
        "ridge": {
            "name": "Ridge regression",
            "test": metrics(np.log(te.SalePrice.to_numpy()), pred),
            "cv": best["cv"],
            "residual_groups": group_metrics(te, pred),
        }
    }
    # Multicollinearity diagnostics on numeric training predictors only.
    numeric = Xtr[:, : len(NUM)]
    vifs = []
    for i, name in enumerate(NUM):
        target = numeric[:, i]
        others = np.column_stack([np.ones(len(tr)), np.delete(numeric, i, axis=1)])
        residual = target - others @ np.linalg.lstsq(others, target, rcond=None)[0]
        r2 = 1 - float(residual @ residual) / float(((target - target.mean()) ** 2).sum())
        vifs.append({"feature": name, "vif": float(1 / (1 - r2))})
    diagnostics = {
        "vif": vifs,
        "vif_above_10": [v for v in vifs if v["vif"] > 10],
        "n_training": len(tr),
        "note": (
            "Ridge only. The former model-comparison and diagnostic-chart UI was removed"
            " at the user request."
        ),
    }
    display = fitted.named_steps["impute"].transform(data)
    values = np.empty(len(data))
    values[split["test"]] = pred
    values[split["train"]] = fitted.predict(tr)
    records = []
    test_set = set(split["test"])
    for i, row in display.iterrows():
        rec = {k: str(row[k]) if k in CAT else float(row[k]) for k in FEATURES}
        actual = float(row.SalePrice)
        rec.update(
            id=str(row.id),
            SalePrice=actual,
            LogSalePrice=float(np.log(actual)),
            YearSold=int(row.YrSold),
            AgeAtSale=int(row.YrSold - row.YearBuilt),
            LotFrontage=float(row.LotFrontage),
            split="test" if i in test_set else "train",
            predictions={
                "ridge": {
                    "log": float(values[i]),
                    "usd": float(np.exp(values[i])),
                    "residual": float(actual - np.exp(values[i])),
                }
            },
        )
        records.append(rec)
    payload = {
        "meta": {
            "title": "HouseLens 3: Prices and same-price amenity comparisons",
            "version": "3.0",
            "dataset": "Ames Housing, full raw version",
            "city": "Ames, Iowa, USA",
            "period": "2006–2010",
            "currency": "USD",
            "seed": CFG["seed"],
            "n": len(data),
            "train_n": len(tr),
            "test_n": len(te),
            "anchor_price": anchor,
            "interface_model": "ridge",
            "numeric": NUM,
            "categorical": CAT,
            "features": FEATURES,
            "deviations": CFG["deviations"],
            "finish_note": (
                "Material/finish quality, not percentage construction completion."
            ),
            "prediction_note": (
                "One Ridge model of log price. Exponentiation is median-type under a"
                " zero-median log-error assumption; not current or future market"
                " forecasting."
            ),
            "bootstrap_note": (
                "1000 training-row resamples; preprocessing and alpha fixed; no"
                " model-selection uncertainty."
            ),
        },
        "records": records,
        "models": evaluation,
        "coefficients": coefs,
        "linear_specs": {"ridge": export_spec(fitted, tr)},
        "selection": {k: v for k, v in selection.items() if k != "grid"},
        "diagnostics": diagnostics,
        "cleaning": json.loads((ROOT / "data/processed/cleaning_log.json").read_text()),
        "source": json.loads((ROOT / "data/raw/manifest.json").read_text()),
    }
    for path in ["data/processed/dashboard.json", "dist/data/dashboard.json"]:
        dump(ROOT / path, payload)
    dump(ROOT / "data/processed/metrics.json", evaluation)
    dump(ROOT / "data/processed/coefficients.json", coefs)
    dump(ROOT / "data/processed/diagnostics.json", diagnostics)
    pd.DataFrame(
        [
            {
                "id": r["id"],
                "split": r["split"],
                "actual": r["SalePrice"],
                "ridge_predicted": r["predictions"]["ridge"]["usd"],
            }
            for r in records
        ]
    ).to_csv(ROOT / "data/processed/predictions.csv", index=False)
    print(
        json.dumps(
            {
                "model": "ridge",
                "alpha": alpha,
                "test": evaluation["ridge"]["test"],
                "seconds": time.time() - started,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
