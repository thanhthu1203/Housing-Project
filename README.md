# HouseLens 3 — prices and same-price amenity comparisons

A Data Science + **D3.js v7 / plain JavaScript** project using the full 2,930-sale Ames Housing dataset, 2006–2010, historical USD.

## Open the correct version

Open **OPEN_HouseLens_v3.html** directly. It embeds code, local D3, data and About this project; no installation, build, internet or API key is needed. Confirm the visible **HOUSELENS 3 / HOME EXPLORER** label. This release has no Model Comparison, Held-out Accuracy or Where Estimates Miss panels. Their rendering code has been deleted.

For the original modular source:

```bash
cd houselens-v3
python scripts/serve.py
```

Use the server URL printed by the script. Do not open dist/index.html as a file URL because its ES modules and JSON need HTTP. If you still see old model panels, close that tab and open OPEN_HouseLens_v3.html from this new folder instead of an earlier extracted project.

## What the interface does

- Filter recorded sales by neighbourhood, bedrooms, actual price, material/finish quality and an area brush.
- Inspect observed mean/median price, median living area and the area/price scatter.
- See arithmetic mean sale prices by year **2006–2010**, counts, and gaps for empty years.
- Click a house to inspect its source facts, all 82 original fields, age at sale and its recorded sale.
- Find up to six other houses at exactly the same price or within ±5%, ±10% or ±20%; choose all source sales or current filters. Rank by price difference, then area difference, then ID.
- Compare bedrooms, bathrooms, neighbourhood, area, quality and age, plus a **seven-row amenity matrix**: central air, garage, basement, fireplace, deck, porch and pool. Yes, No and Unknown are distinct. Original quantities appear in cells, focus/hover tooltips and a table.
- Optionally open the estimated-price panel and edit all 18 features to estimate another scenario with **one Ridge model**. The same exported training parameters are reused without retraining or another model.

The dataset contains one sale per unique PID, not a complete purchase or ownership history. Exact addresses and property photos are not supplied, and no photo feature has been added. Finish means material/finish quality, not percentage construction completion. Nearby services, schools and transport distances are not inferred. The model is historical, not a forecast of future or current prices in another market.

## Read and edit the source

The custom HTML, CSS, JavaScript and Python are formatted with indentation, line breaks and section comments. JavaScript modules separate filters, charts, property facts and the single estimator. See docs/CODE_GUIDE_VI.md for the functions and docs/CODE_STRUCTURE.md for editing locations.

**About this project** replaces the former Methodology navigation. It introduces the purpose and role of the project, identifies the source and units, and explains all 11 groups of controls and views on index.html. The detailed analytical notes are still available in an expandable section.

Edit scripts/templates/about.html for the About content, then run `python scripts/build_about.py`. Edit dist/index.html, dist/css/ and dist/js/ for the explorer, then run `python scripts/make_preview.py`. OPEN_HouseLens_v3.html is a generated viewing copy; its data and unchanged third-party D3 are embedded for offline use.

Optional consistent formatting:

```bash
npm ci
npm run format
python -m pip install -r requirements-dev.txt
python -m black scripts tests
npm run format:check
python -m black --check scripts tests
```

## Reproduce the complete analysis

Python 3.12 and Node 18+ are recommended:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
```

Windows activation: `.venv\Scripts\activate`. The single pipeline command validates the raw CSV hash, cleans, freezes the seed-42 split, fits one Ridge family using train-only CV, runs 1,000 bootstrap resamples, exports and enriches properties, cross-checks predictions in JavaScript, builds About this project and regenerates the standalone v3 HTML. Included source data is sufficient; no network call is needed. Optional fresh retrieval: `python scripts/fetch_data.py`.

Only Ridge is fitted/exported. The alpha grid remains 0.01, 0.1, 1, 10, 100 with ten-fold training CV. Selected alpha: 10. Split: 2,344 train / 586 test. Held-out log RMSE: 0.1275; MAE: 17,102 USD; dollar RMSE: 33,351; MdAPE: 6.60%; log R²: 0.9121. These are regression metrics, not classification accuracy. Evaluation is documented in the report, without diagnostic chart UI.

## Verification

```bash
node --test tests/core.test.js
python -m unittest discover -s tests -p 'test_*.py'
node scripts/crosscheck.mjs
```

17 JavaScript and 10 Python fixtures pass. All 2,930 Ridge log predictions match between Python and JavaScript within 1e-6. Real-browser checks cover removed code, filters, yearly means, price neighbours, amenity source states, the scenario form, keyboard paths, empty states and responsive layouts. Exact receipts: docs/browser_checks.json and docs/VALIDATION.md.

Optional browser/figure dependencies:

```bash
python -m pip install -r requirements-report.txt
playwright install chromium --only-shell
python scripts/browser_check.py
```

Alternatively set CHROME_EXECUTABLE to an existing compatible Chromium/headless-shell binary.

## Files

| Location                             | Purpose                                                                                     |
| ------------------------------------ | ------------------------------------------------------------------------------------------- |
| scripts/prepare.py                   | Source validation, cleaning, split and imputation audit                                     |
| scripts/model.py                     | Ridge only: CV, bootstrap, coefficients and held-out metrics                                |
| scripts/enrich_properties.py         | Original attributes and single recorded sale by ID                                          |
| dist/js/core.js                      | Pure summaries, filters, annual means, price neighbours, amenities and Ridge reconstruction |
| dist/js/charts.js                    | Observed-data plots and amenity matrix; no deleted model plot renderers                     |
| dist/js/app.js                       | Shared state and event coordination                                                         |
| dist/js/profile.js                   | Source facts, recorded sale, price neighbours and amenity tables                            |
| dist/js/estimator.js                 | Optional 18-input form using one fixed Ridge model                                          |
| dist/js/dom.js / data.js / labels.js | DOM helpers, server/offline data loading and source labels                                  |
| scripts/templates/about.html         | Editable About introduction and feature guide                                               |
| dist/about.html / dist/css/about.css | Generated About page and its responsive styles                                              |
| config/study.json                    | Frozen numerical choices and final user scope                                               |
| data/raw/                            | Original source, dictionary, licence and hashes                                             |
| data/processed/                      | One-model exports, split, logs and source-enriched payload                                  |
| report/                              | English report, LaTeX source and current-app figure exports                                 |
| docs/DEFENSE_QA_VI.md                | Twenty Vietnamese defence Q&A pairs and demo sequence                                       |

## Report and licence

The report is English, A4, 11 pt, 1.15 spacing, at most 30 pages. Generate source with `python scripts/build_report.py`, then compile report/report.tex using Tectonic or Overleaf pdfLaTeX. The source ZIP needs no Python to compile. Run `python scripts/build_defense.py`, `python scripts/validate_artifacts.py` and `python scripts/package_project.py` to refresh the remaining delivery files after validation.

Original code and the accepted AmesHousing source carry GPL-2; D3 has its retained ISC licence. See DATA_SOURCES.md and LICENSE. AI assisted the implementation and writing. Automated checks were executed; human student author review is pending. Add authorship/course details and independently understand and reproduce the work before submission. No external AI service runs in this application.
