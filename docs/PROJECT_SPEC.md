# Project Specification: Explaining House Prices with Hedonic Regression (D3.js + JavaScript)

> **Historical planning brief:** later user requests supersede the original multi-model and diagnostic-panel sections below. The current implementation uses one Ridge, observed-price exploration and same-price comparisons. About this project replaces the original Methodology page. README.md, config/study.json and docs/CODE_STRUCTURE.md describe the delivered scope.

Purpose of this file: a complete brief for an AI assistant to produce (1) a working static web application (HTML, CSS, JavaScript, D3.js, plus Python data preparation and modelling) and (2) an English course report of at most 30 pages. Follow every rule in Section 0. Do not invent numbers, sources or results. Where a result is not yet computed, write `[RESULT PENDING]`.

---

## 0. Non-negotiable rules for the generating assistant

1. **No fabricated results.** Every number in the report must come from the code's actual output on the chosen dataset. If the pipeline has not been run, write `[RESULT PENDING]`.
2. **No fabricated references.** Cite only sources listed in Section 9. Do not invent URLs, page numbers or quotations.
3. **No causal claims.** A regression coefficient is an association conditional on the included variables. Never write that a feature "causes" a price change or that an improvement "adds" a dollar amount to value.
4. **No pollution claims.** The chosen dataset (Ames Housing) contains no air-quality variable. The report must not claim anything about pollution and house prices. Pollution is mentioned only in the limitations and future work, as a variable that was not observed.
5. **No sensitive or proxy variables used as drivers.** Do not use any race- or ethnicity-related variable. Neighbourhood identifiers are allowed as descriptive categories, but the report must discuss that they can act as proxies for socio-economic factors.
6. **Scope discipline.** Implement only what Section 3 lists. No deep learning, no hyperparameter search beyond the grid in Section 5.4, no features outside the dataset.
7. **Length.** The report must not exceed 30 pages in the target layout (A4, 11 pt body, 1.15 spacing, figures included). Plan with the page budget in Section 8.
8. **Reproducibility.** Every step runs from a single command documented in the README. Random seeds are fixed and stated.
9. **Language.** Code comments, UI text and the report are in English.
10. **Verify licence and terms** of the dataset before the report is finalised. Record the licence text or URL in `DATA_SOURCES.md`.

---

## 1. Project in one sentence

Using the Ames Housing dataset (sales of residential homes in Ames, Iowa, 2006–2010), build and evaluate interpretable regression models of log sale price, and provide an interactive D3.js explorer that shows which property features are associated with price, how much the model predicts correctly, where it fails, and how uncertain each association is.

## 2. Research questions

- **RQ1 (descriptive):** How is sale price distributed, and how does it vary with living area, number of rooms, overall quality, year built and neighbourhood?
- **RQ2 (association):** After adjusting for the other included features, which variables have the strongest association with log price, and what is the size of each association with an uncertainty interval?
- **RQ3 (predictive performance):** How accurately does each model predict sale price on held-out data, compared with a simple baseline?
- **RQ4 (diagnostics):** Where does the best model systematically over- or under-predict, and do residuals depend on price level, neighbourhood or house age?

Explicitly out of scope: causal effects of any feature, any pollution or environmental variable, individual valuation advice, and forecasting prices for other cities or years.

## 3. Scope of deliverables

### 3.1 Data pipeline (Python 3, pandas)

- Load the Ames Housing data from a local CSV obtained from the official or an accepted public source (record the source).
- Clean, validate and split the data. Export a processed dataset and a JSON file for the front end.

### 3.2 Modelling (Python 3, scikit-learn, statsmodels)

- Baseline model, interpretable linear models with regularisation, and one non-linear benchmark (gradient boosting) used only for comparison.
- Export coefficients with confidence intervals, predictions and residuals on the test set, and cross-validated metrics.

### 3.3 Analytical core (plain JavaScript, no DOM access)

- Pure functions to filter the exported records, compute summary statistics, map coefficient values to display units, and compute residual summaries.
- Must be testable with `node --test` without a browser.

### 3.4 Visualisation (D3.js v7, bundled locally)

- Scatter plot of area against price, coloured by quality.
- Coefficient plot with intervals and a toggle for each variable group.
- Predicted vs actual plot with the identity line.
- Residual plot against predicted price, with a loess-like or binned mean line.
- Neighbourhood comparison (small multiples or sorted bars).
- Model comparison table and chart.
- Linked filters: changing any control updates all views.

### 3.5 Report (English, max 30 pages)

- Structured as in Section 8. Figures are captures or exports from the delivered application.

### 3.6 Repository structure

```
housing-hedonic/
  data/raw/                 (raw CSV; document source and licence)
  data/processed/           cleaned CSV, split indices, JSON for the front end
  scripts/prepare.py        load, clean, validate, split, export
  scripts/model.py          fit models, cross-validate, export coefficients and predictions
  scripts/serve.py          static server
  dist/index.html
  dist/css/style.css
  dist/js/core.js           pure analytics
  dist/js/charts.js         D3 rendering
  dist/js/app.js            state, events, wiring
  dist/vendor/d3.v7.min.js  local pinned copy
  tests/core.test.js
  tests/test_prepare.py
  tests/test_model.py
  report/report.pdf or report.docx
  docs/VALIDATION.md
  README.md
  DATA_SOURCES.md
```

---

## 4. Data specification

### 4.1 Source

- Dataset: Ames Housing (De Cock, 2011), 2,930 residential sales and about 80 variables. Use the full version. Note that the Kaggle "House Prices" competition file is a subset (roughly 1,460 training rows) and must not be presented as the full dataset.
- Record in `DATA_SOURCES.md`: exact source URL, retrieval date, file name, row and column count, and licence terms verified on the source page.

### 4.2 Target

- `SalePrice` (US dollars). Model `log(SalePrice)`. Report all results in dollars after back-transformation, and state that back-transformed means are medians on the log scale unless a bias correction is applied.

### 4.3 Features to use (fixed before modelling)

Choose a core set in advance, documented in the report:

- Size: `GrLivArea`, `TotalBsmtSF`, `1stFlrSF`, `GarageArea`, `LotArea`.
- Rooms: `BedroomAbvGr`, `FullBath`, `TotRmsAbvGrd`.
- Quality and condition: `OverallQual`, `OverallCond`.
- Age: `YearBuilt`, `YearRemodAdd`.
- Location: `Neighborhood` (categorical).
- Type and style: `HouseStyle`, `BldgType` (categorical).
- Other: `Fireplaces`, `CentralAir` (categorical), `KitchenQual` (ordinal).

Features outside this list are not used unless the report documents the change as a deviation.

### 4.4 Data quality rules (fixed in advance)

- Document missing values per variable. Impute `LotFrontage` with the neighbourhood median; for other variables, use the rule that matches the variable's meaning (e.g., absence of a garage gives area zero). Record every imputation rule and the number of rows affected.
- Remove exact duplicate rows and log them.
- Check for implausible values (e.g., living area zero, sale year outside 2006–2010). Remove and log.
- Do not remove high-price outliers unless they fail a rule above. Instead, report their influence in the diagnostics.

### 4.5 Train, validation and test split

- Random split with a fixed seed (e.g., 42): 80% training, 20% test.
- Test set is used once, for the final evaluation in RQ3. Model choices use cross-validation on the training set only.
- Store split indices in `data/processed/split.json`.

### 4.6 Ethics and proxy note

- Neighbourhood can encode socio-economic differences. The report must say this and must not interpret neighbourhood coefficients as the value of a community.

---

## 5. Analytical method

### 5.1 Baseline

- Predict the training-set median of `log(SalePrice)` for every house. Report baseline RMSE and MAE on the test set.

### 5.2 Interpretable linear models

- **Model A:** OLS on log price with the core features (statsmodels), reporting coefficients, standard errors and 95% confidence intervals.
- **Model B:** Ridge regression (scikit-learn) with standardised numeric features and one-hot encoded categoricals. Choose the penalty alpha from the grid {0.01, 0.1, 1, 10, 100} by 10-fold cross-validation on the training set.

### 5.3 Non-linear benchmark

- Gradient boosting regressor (scikit-learn) with default settings plus a small grid for `max_depth` in {2, 3} and `n_estimators` in {200, 400}, chosen by 5-fold cross-validation on training data. Used only to compare predictive accuracy. It is not interpreted causally, and its feature importances are not reported as effects.

### 5.4 Hyperparameter rule

- The grids in 5.2 and 5.3 are fixed before running. No additional tuning after seeing test results.

### 5.5 Evaluation metrics

- On the log scale: RMSE and R².
- On the dollar scale: MAE and median absolute percentage error (MdAPE), computed after back-transformation.
- Report cross-validated metrics (mean and standard deviation over folds) for model selection and one test-set evaluation for the final report.

### 5.6 Uncertainty

- For Model A, use the OLS confidence intervals.
- For Model B, use a bootstrap over observations (1,000 resamples, seed fixed) to get intervals for the standardised coefficients. Report that these intervals do not account for model selection.

### 5.7 Diagnostics

- Variance inflation factors for numeric predictors; report any VIF above 10 and what was done.
- Residual plots against fitted values and against key features.
- Influence measure (Cook's distance); report the number of highly influential observations and whether conclusions change if they are removed (sensitivity analysis).
- Check whether residual variance differs by neighbourhood or house age.

### 5.8 What must not be done

- No causal language for any coefficient.
- No selection of features or models after seeing test results.
- No outlier removal beyond Section 4.4.
- No claim that the model can value an individual house for a transaction.

---

## 6. Application specification

### 6.1 Layout

- **Header:** title, dataset name, record count, and the model currently shown.
- **Left panel (controls):**
  - Model selector (Baseline, Model A, Model B, Gradient boosting).
  - Feature group toggles for the coefficient plot.
  - Neighbourhood filter (multi-select, with "All" option).
  - Price range filter (dollar range slider or two numeric inputs).
  - Quality filter (OverallQual range).
- **Main area, top:** scatter plot of living area (x) against sale price (y), points coloured by OverallQual using a sequential scale. A toggle switches the y axis between dollars and log dollars.
- **Main area, second:** coefficient plot. One row per variable (in display units, e.g., dollars per additional square foot), with a point estimate and a 95% interval. Reference line at zero. Rows sorted by absolute effect.
- **Main area, third:** predicted vs actual plot with identity line. Points coloured by neighbourhood group or by selected filter.
- **Main area, fourth:** residual plot against predicted price with a binned mean line and a zero reference line.
- **Main area, fifth:** model comparison table (RMSE, MAE, MdAPE, R², with fold standard deviations).
- **Footer:** data coverage line (number of records shown after filters), link to About this project, and the disclaimer "Associations, not causal effects".

### 6.2 Interaction rules

- Changing any control updates all views from one shared state object.
- Clicking a point in the scatter or the predicted-vs-actual plot shows that house's features, its actual price, its predicted price in each model, and its residual. Use the table alternative for reading.
- Clicking a coefficient row highlights the variable's distribution in the scatter.
- Empty filter selections show "No records match this selection" rather than stale values.
- Price range inputs with min greater than max show a warning.
- Every summary shows its denominator (number of houses).

### 6.3 Accessibility requirements

- Native form controls with visible labels.
- Focusable chart elements activatable with Enter or Space.
- Colour is never the only channel: use shape or labels for neighbourhood groups and for positive versus negative coefficients.
- Each chart has a text alternative table.
- Body text contrast at least 4.5:1.

### 6.4 About this project page

A project introduction covering purpose, role, source, units and all eleven groups of features on index.html. Detailed analytical notes remain in an optional disclosure and match the report wording.

### 6.5 Technical constraints

- Static files only: HTML, CSS, ES modules, local D3 v7 bundle. No CDN dependency at runtime, no build step, no database.
- Data and model outputs loaded from local JSON.
- Works in current Chrome, Firefox and Edge. Responsive to 768 px; below that, charts scroll horizontally rather than shrinking labels.
- State lives in memory.

### 6.6 D3 specifics to implement and explain in code comments

- `d3.scaleLinear` for area and price axes; `d3.scaleSequential` for quality colour; `d3.scaleBand` for coefficient rows and neighbourhood bars.
- Scatter with a key function in `.data(d, d => d.id)`, with explicit enter/update/exit handling when filters change.
- Coefficient plot built with `d3.scaleLinear` for values and error-bar lines drawn with `d3.line` or `line` elements.
- Residual binned mean with `d3.bin` or manual binning in `core.js`, drawn with `d3.line`.
- Transitions at most 300 ms, disabled when `prefers-reduced-motion` is set.
- Axes via `d3.axisBottom` and `d3.axisLeft`; explicit tick formats for dollars (e.g., `d3.format("$,.0f")`).
- A brush on the scatter to select a range of living area and update the other views.

---

## 7. Testing and verification

### 7.1 JavaScript tests (`node --test tests/core.test.js`)

- Summary statistics (median, mean) on a small hand-computed fixture match exactly.
- Back-transformation from log scale to dollars matches `Math.exp` on the fixture.
- Coefficient unit conversion (e.g., from log-coefficient to dollars at the median) matches hand calculation.
- Filters (neighbourhood, price range, quality) return expected record counts.
- Empty input returns empty output without throwing.

### 7.2 Python tests (`python -m unittest discover -s tests -p 'test_*.py'`)

- Imputation rule for `LotFrontage` gives the neighbourhood median on a fixture.
- Duplicate removal and implausible-value removal are counted correctly.
- Split sizes are 80/20 and reproducible with the fixed seed.
- Baseline RMSE equals the hand-computed value on a fixture.
- Model A coefficients match `statsmodels` output on a small fixture.

### 7.3 Cross-check

- Recompute one fitted prediction in JavaScript from exported coefficients and compare with the Python prediction. Must match within 1e-6 on the log scale.

### 7.4 Browser checks (document in `docs/VALIDATION.md`)

- Each control changes the displayed values.
- Keyboard-only operation of model selector, filters and chart elements.
- No console errors on load.
- Chart values match the table alternative.

### 7.5 Reporting of verification

State which checks were run and their results, and what they do not show (usability, accessibility certification and external validity are not established).

---

## 8. Report specification (English, maximum 30 pages)

### 8.1 Page budget

| Section                                                  | Pages    |
| -------------------------------------------------------- | -------- |
| Title page and abstract                                  | 1        |
| Table of contents and figure list                        | 1        |
| 1. Introduction and research questions                   | 2        |
| 2. Data, features and cleaning                           | 4        |
| 3. Methods (baseline, linear models, benchmark, metrics) | 4        |
| 4. System design and D3 implementation                   | 4        |
| 5. Results (RQ1–RQ4)                                     | 7        |
| 6. Verification and testing                              | 2        |
| 7. Limitations and responsible interpretation            | 2        |
| 8. Conclusion and future work                            | 1        |
| References                                               | 1        |
| Appendix: code structure, AI-use disclosure              | 1        |
| **Total**                                                | **≤ 30** |

Stop at about 28 pages to leave margin for layout.

### 8.2 Content requirements per section

**Abstract (≤ 200 words):** problem, dataset, models, main test-set result with actual numbers, main limitation. Use `[RESULT PENDING]` for any uncomputed number.

**1. Introduction:** why house-price modelling is a standard applied problem, the research questions from Section 2, and an explicit statement that the project explains associations and predicts prices in one historical dataset, without causal or pollution claims.

**2. Data:** source and licence, the full-dataset-versus-Kaggle-subset distinction, feature list with reasons, missing-value table, imputation rules with row counts, duplicates and implausible values removed, and the split.

**3. Methods:** formulas for log-price regression, Ridge penalty, gradient boosting setup, metrics on both scales, bootstrap procedure, VIF and Cook's distance definitions. State what was fixed before running.

**4. System design:** architecture (data → Python models → JSON → pure JS core → D3 rendering → state), a table mapping each D3 feature to file and function, and a short code excerpt of a keyed data join with enter/update/exit.

**5. Results:**

- RQ1: distribution of prices, scatter of area against price, neighbourhood summary with counts.
- RQ2: coefficient table for Model A and Model B with intervals; coefficient plot; state which associations are clearly away from zero and which overlap zero. Use association language only.
- RQ3: model comparison table with cross-validated and test-set metrics, baseline included; state how much the models improve on the baseline in dollar terms.
- RQ4: residual plot, influence sensitivity result, and where the model errs most.
  Every result sentence states the number of houses it is based on.

**6. Verification:** test list with outcomes, cross-check result, browser checks, and what they do not establish.

**7. Limitations (required items):** Ames is one city over 2006–2010, so results do not transfer to other markets or years; no transaction-level information on financing, seller motivation or negotiation; neighbourhood may proxy for unobserved socio-economic factors; no pollution, environmental or school-quality data, so unobserved confounding is certain, not hypothetical; the test set is a single random split; bootstrap intervals ignore model selection; log-scale back-transformation gives medians.

**8. Conclusion and future work:** restate only what the results show. Future work may include: adding a verified environmental covariate from another dataset (e.g., a city with air-quality data joined by location) and comparing coefficients with and without it; spatial models; repeated cross-validation; a user test of the interface with a named protocol.

**Appendix:** repository structure, run commands, and an AI-use disclosure paragraph stating which parts were produced with AI assistance and that the team reviewed and understands all code and text.

### 8.3 Formatting rules

- Figures numbered and captioned; each caption states the data source and the number of houses.
- Tables with units in headers.
- Equations numbered if used.
- Limit bullet lists in the main text; use them only in limitations and future work if needed.
- Citations consistent (IEEE or APA).

---

## 9. Reference list (use only these; add a source only if it was consulted and is verifiable)

1. De Cock, D. (2011). Ames, Iowa: Alternative to the Boston Housing data as an end of semester regression project. _Journal of Statistics Education_, 19(3). (Verify the exact citation details before use.)
2. Ames Housing dataset, official or accepted public source. Record URL, retrieval date and licence.
3. Bostock, M. D3.js documentation (v7). https://d3js.org/ (record the exact pages used: d3-scale, d3-shape, d3-array, d3-selection, d3-brush, d3-format).
4. Pedregosa, F. et al. (2011). Scikit-learn: Machine learning in Python. _Journal of Machine Learning Research_, 12, 2825–2830.
5. Seabold, S., and Perktold, J. (2010). Statsmodels: Econometric and statistical modeling with Python. _Proceedings of the 9th Python in Science Conference._
6. Hastie, T., Tibshirani, R., and Friedman, J. (2009). _The Elements of Statistical Learning_ (2nd ed.). Springer. (For ridge regression and boosting.)
7. Rosen, S. (1974). Hedonic prices and implicit markets: Product differentiation in pure competition. _Journal of Political Economy_, 82(1), 34–55. (For the hedonic framework.)

If any reference cannot be verified, omit the claim it supports.

---

## 10. Deliverables checklist (ticked by the team, not assumed)

- [ ] Dataset source, licence and row count recorded in DATA_SOURCES.md
- [ ] Cleaning log with every rule and row count
- [ ] Python pipeline runs from one command
- [ ] Baseline, Model A, Model B and benchmark fitted; grids fixed in advance
- [ ] Cross-validated metrics and single test-set evaluation reported
- [ ] Diagnostics (VIF, residuals, Cook's distance, sensitivity) reported
- [ ] JavaScript core tests pass
- [ ] Python tests pass
- [ ] Cross-check of one prediction between Python and JavaScript
- [ ] D3 application runs locally with no console errors
- [ ] Every control verified in the browser
- [ ] Report written with real numbers; page count ≤ 30
- [ ] All figures regenerated from final outputs
- [ ] References verified
- [ ] Causal, pollution and proxy-variable disclaimers present in the report
- [ ] AI-use disclosure included
- [ ] README complete

---

## 11. Instructions for the generating assistant (ChatGPT or similar)

Work in this order:

1. Write `prepare.py`, load the dataset, and produce the missing-value and cleaning log. Stop and report these before modelling.
2. Write `model.py` with the baseline, Model A, Model B and the benchmark, using the grids in Section 5. Export coefficients, intervals, predictions, residuals and metrics. Show the outputs.
3. Write `core.js` with pure functions and its tests. Run the tests and show output.
4. Write `charts.js`, `app.js`, `index.html`, `style.css`.
5. Produce the cross-check script and its result.
6. Draft the report section by section, inserting real numbers from steps 1–5. Use `[RESULT PENDING]` where a number is missing.
7. Check length and trim to ≤ 30 pages.
8. Produce the Section 10 checklist with each item marked done, not done or not applicable, with reasons.

If the cleaned data or model outputs do not support a planned analysis, do not force it. Report the limitation and the minimal analysis the data does support.

Do not change research questions, feature list, grids, split or metrics after seeing test results. If a change is unavoidable, record it in the report as a deviation with the reason.
