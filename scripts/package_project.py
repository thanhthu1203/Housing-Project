"""Package only the validated v3 scope with a distinct root and entry filename."""

from pathlib import Path
import json
import zipfile
import shutil
import hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
v = json.loads((ROOT / "docs/artifact_validation.json").read_text())
assert v["status"] == "pass" and v["report_pages"] <= 30
report = OUT / "HouseLens_Report_EN_v3.pdf"
shutil.copyfile(ROOT / "report/report.pdf", report)
latex = OUT / "HouseLens_Report_LaTeX_v3.zip"
with zipfile.ZipFile(latex, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in [ROOT / "report/report.tex", ROOT / "report/README_LATEX.md"]:
        z.write(p, p.relative_to(ROOT / "report"))
    for p in sorted((ROOT / "report/figures").glob("*.pdf")):
        z.write(p, p.relative_to(ROOT / "report"))
    z.write(ROOT / "report/figures/dashboard.png", "figures/dashboard.png")
    z.write(ROOT / "DATA_SOURCES.md", "DATA_SOURCES.md")
    z.write(ROOT / "LICENSE", "LICENSE")
project = OUT / "HouseLens_Project_v3.zip"
with zipfile.ZipFile(project, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if any(
            part in ["output", "__pycache__", ".venv", "node_modules", ".git"]
            for part in rel.parts
        ):
            continue
        if p.suffix in [".pyc", ".aux", ".toc", ".lof", ".out", ".xdv"]:
            continue
        z.write(p, Path("houselens-v3") / rel)
    z.write(
        OUT / "HouseLens_Defense_QA_VI_v3.pdf",
        "houselens-v3/output/HouseLens_Defense_QA_VI_v3.pdf",
    )
for p in [project, latex]:
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
with zipfile.ZipFile(project) as z:
    assert "houselens-v3/OPEN_HouseLens_v3.html" in z.namelist()
    html = z.read("houselens-v3/dist/index.html").decode()
    code = z.read("houselens-v3/dist/js/charts.js").decode()
    assert all(
        f'id="{k}"' not in html
        for k in ["comparison", "prediction", "residual", "coefficients"]
    )
    assert all(
        k not in code for k in ["renderPrediction", "renderResidual", "renderComparison"]
    )
    required = [
        "dist/about.html",
        "scripts/templates/about.html",
        "dist/css/about.css",
        "dist/js/profile.js",
        "dist/js/estimator.js",
        "dist/js/dom.js",
        "dist/js/data.js",
        "dist/js/labels.js",
        "docs/CODE_STRUCTURE.md",
        ".editorconfig",
        ".prettierrc.json",
        ".prettierignore",
        "pyproject.toml",
        "package-lock.json",
        "requirements-dev.txt",
    ]
    assert all("houselens-v3/" + name in z.namelist() for name in required)
    assert not any(
        "node_modules" in name or name.endswith("OPEN_HouseLens_v2.html")
        for name in z.namelist()
    )

paths = [
    project,
    report,
    latex,
    OUT / "HouseLens_Defense_QA_VI_v3.pdf",
    ROOT / "OPEN_HouseLens_v3.html",
]
manifest = [
    {
        "name": p.name,
        "path": str(p.resolve()),
        "bytes": p.stat().st_size,
        "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
    }
    for p in paths
]
(OUT / "DELIVERY_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
for row in manifest:
    print(json.dumps(row))
