"""Validate the final one-model release and removal of unwanted display code."""

from pathlib import Path
import json
import re
import hashlib
import fitz
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
load = lambda p: json.loads((ROOT / p).read_text())
checks = []


def check(name, passed, detail=None):
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    if not passed:
        raise AssertionError((name, detail))


raw = pd.read_csv(ROOT / "data/raw/AmesHousing.csv")
check("Full source dimensions", raw.shape == (2930, 82))
manifest = load("data/raw/manifest.json")
check(
    "Retained source hashes",
    all(
        hashlib.sha256((ROOT / "data/raw" / p).read_bytes()).hexdigest() == v
        for p, v in manifest["files"].items()
    ),
)
split = load("data/processed/split.json")
a, b = set(split["train"]), set(split["test"])
check(
    "Disjoint complete split",
    len(a) == 2344 and len(b) == 586 and not a & b and a | b == set(range(2930)),
)
data = load("data/processed/dashboard.json")
check("Client payload matches analysis", data == load("dist/data/dashboard.json"))
check(
    "Only Ridge fitted and exported",
    set(data["models"])
    == set(data["coefficients"])
    == set(data["linear_specs"])
    == {"ridge"}
    and all(set(r["predictions"]) == {"ridge"} for r in data["records"]),
)
check("Test not used in selection", not data["selection"]["test_used_for_selection"])
check("Held-out denominator", data["models"]["ridge"]["test"]["n"] == 586)
check(
    "Source profiles and one sale each",
    all(
        len(r["property"]["facts"]) == 82 and len(r["property"]["sale_history"]) == 1
        for r in data["records"]
    ),
)
check(
    "JS fixtures pass",
    "tests 17" in (ROOT / "docs/js_test_run.log").read_text()
    and "pass 17" in (ROOT / "docs/js_test_run.log").read_text(),
)
check(
    "Python fixtures pass",
    "Ran 10 tests" in (ROOT / "docs/python_test_run.log").read_text()
    and "OK" in (ROOT / "docs/python_test_run.log").read_text(),
)
cross = load("docs/crosscheck.json")
check(
    "Ridge reconstruction matches",
    cross["status"] == "pass"
    and len(cross["checks"]) == 1
    and cross["checks"][0]["model"] == "ridge"
    and cross["checks"][0]["n"] == 2930
    and cross["checks"][0]["max_absolute_log_error"] < 1e-6,
)
browser = load("docs/browser_checks.json")
check(
    "Real browser and offline checks",
    all(c["passed"] for c in browser["checks"]) and not browser["errors"],
    len(browser["checks"]),
)
html = (ROOT / "dist/index.html").read_text()
charts = (ROOT / "dist/js/charts.js").read_text()
app = (ROOT / "dist/js/app.js").read_text()
model = (ROOT / "scripts/model.py").read_text()
check(
    "Deleted panel markup",
    all(
        f'id="{k}"' not in html
        for k in [
            "comparison",
            "prediction",
            "residual",
            "coefficients",
            "residual-feature",
            "model",
        ]
    ),
)
check(
    "Deleted rendering functions",
    all(
        k not in charts + app
        for k in [
            "renderComparison",
            "renderPrediction",
            "renderResidual",
            "renderCoefficients",
        ]
    ),
)
check(
    "Deleted alternative-model fitting",
    all(k not in model for k in ["GradientBoosting", "DummyRegressor", "OLSRegressor"]),
)
check(
    "Required actual-data views",
    'id="yearly-price"' in html
    and 'id="amenities"' in html
    and 'id="estimate-form"' in html,
)
check(
    "Distinct v3 entry",
    (ROOT / "OPEN_HouseLens_v3.html").is_file()
    and not (ROOT / "HouseLens_Preview.html").exists(),
)
about = (ROOT / "dist/about.html").read_text()
check(
    "About replaces the old route and explains eleven feature groups",
    not (ROOT / "dist/methodology.html").exists()
    and 'href="methodology.html"' not in html
    and html.count('href="about.html"') == 2
    and len(re.findall("data-guide-for=", about)) == 11
    and '<h1 id="about-title">About this project</h1>' in about,
)
check(
    "Focused UI source modules are present",
    all(
        (ROOT / "dist/js" / name).is_file()
        for name in [
            "app.js",
            "core.js",
            "charts.js",
            "profile.js",
            "estimator.js",
            "dom.js",
            "data.js",
            "labels.js",
        ]
    ),
)
check(
    "Consistent source formatting checked",
    "All matched files use Prettier code style!"
    in (ROOT / "docs/format_check.log").read_text()
    and "would be left unchanged" in (ROOT / "docs/black_check.log").read_text(),
)
tex = (ROOT / "report/report.tex").read_text()
pdf = fitz.open(ROOT / "report/report.pdf")
check("Report max 30 pages", 0 < len(pdf) <= 30, len(pdf))
abstract = tex.split("\\subsection*{Abstract}", 1)[1].split("\\vfill", 1)[0]
words = len(re.findall(r"\b[\w-]+\b", abstract))
check("Abstract max 200 words", words <= 200, words)
check(
    "Report single-model source",
    all(
        k not in tex
        for k in ["Gradient boosting", "GradientBoosting", "Model A", "OLSRegressor"]
    ),
)
check(
    "No pending results or overfull boxes",
    "[RESULT PENDING]" not in tex
    and "Overfull" not in (ROOT / "report/report.log").read_text(),
)


def esc(s):
    s = (
        str(s)
        .replace("–", "--")
        .replace("—", "---")
        .replace("²", "2")
        .replace("→", " to ")
        .replace("−", "-")
        .replace("±", "+/-")
    )
    return "".join(
        {
            "\\": r"\textbackslash{}",
            "&": r"\&",
            "%": r"\%",
            "$": r"\$",
            "#": r"\#",
            "_": r"\_",
            "{": r"\{",
            "}": r"\}",
            "~": r"\textasciitilde{}",
            "^": r"\textasciicircum{}",
        }.get(c, c)
        for c in s
    )


check(
    "Shared methodology matches report",
    all(esc(text) in tex for _, _, text in load("config/methodology.json")),
)
check(
    "Graphics resolve",
    all(
        (ROOT / "report" / path).is_file()
        for path in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex)
    ),
)
qa = fitz.open(ROOT / "output/HouseLens_Defense_QA_VI_v3.pdf")
md = (ROOT / "docs/DEFENSE_QA_VI.md").read_text()
check("Exactly 20 defence QAs", len(re.findall(r"^## \d+\.", md, re.M)) == 20)
check("Pending human review disclosed", "Human team review is pending." in tex)
result = {
    "status": "pass",
    "report_pages": len(pdf),
    "defense_pages": len(qa),
    "abstract_words": words,
    "browser_checks": len(browser["checks"]),
    "checks": checks,
}
(ROOT / "docs/artifact_validation.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: v for k, v in result.items() if k != "checks"}))
