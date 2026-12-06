from pathlib import Path
import sys
import json
import unittest
import numpy as np
from sklearn.linear_model import Ridge

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from model import metrics


class ModelTests(unittest.TestCase):
    def test_log_rmse_by_hand(self):
        out = metrics(np.array([0.0, 1.0, 2.0]), np.ones(3))
        self.assertAlmostEqual(out["rmse_log"], np.sqrt(2 / 3))

    def test_ridge_matches_closed_form_fixture(self):
        x = np.array([[-2.0], [-1.0], [0.0], [1.0], [2.0]])
        y = np.array([-3.0, -1.0, 1.0, 3.0, 5.0])
        alpha = 10.0
        expected = np.linalg.solve(x.T @ x + alpha * np.eye(1), x.T @ (y - y.mean()))
        fitted = Ridge(alpha=alpha).fit(x, y)
        np.testing.assert_allclose(fitted.coef_, expected, atol=1e-12)
        self.assertAlmostEqual(fitted.intercept_, y.mean())

    def test_only_ridge_is_fitted_and_exported(self):
        data = json.loads((ROOT / "data/processed/dashboard.json").read_text())
        cfg = json.loads((ROOT / "config/study.json").read_text())
        self.assertEqual(set(data["models"]), {"ridge"})
        self.assertEqual(set(data["linear_specs"]), {"ridge"})
        self.assertEqual(set(data["coefficients"]), {"ridge"})
        self.assertEqual(
            set(data["linear_specs"]["ridge"]["numeric"]), set(cfg["numeric"])
        )
        self.assertFalse(data["selection"]["test_used_for_selection"])

    def test_frozen_test_n_and_single_prediction(self):
        data = json.loads((ROOT / "data/processed/dashboard.json").read_text())
        split = json.loads((ROOT / "data/processed/split.json").read_text())
        self.assertEqual(data["models"]["ridge"]["test"]["n"], len(split["test"]))
        self.assertTrue(all(set(r["predictions"]) == {"ridge"} for r in data["records"]))

    def test_bootstrap_intervals_finite(self):
        data = json.loads((ROOT / "data/processed/coefficients.json").read_text())
        for r in data["ridge"]:
            self.assertTrue(
                np.isfinite([r["lower_standardized"], r["upper_standardized"]]).all()
            )
            self.assertLessEqual(r["lower_standardized"], r["upper_standardized"])


if __name__ == "__main__":
    unittest.main()
