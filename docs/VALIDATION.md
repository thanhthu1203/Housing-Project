# Executed HouseLens 3 verification

- **17 JavaScript tests passed.** Hand fixtures cover observed summaries, filters, log/dollar conversion, annual means and empty years, price-neighbour exclusion/tolerance/ranking, source amenity presence/absence/unknown and partial porch readings.
- **10 Python tests passed.** Includes source preparation, split, leakage rules, a hand error, Ridge closed-form fixture, single-family exports and finite conditional intervals.
- **2,930 Ridge predictions cross-checked.** JavaScript reconstructs the training scaling/reference encoding and agrees with Python within 1e-6 log units; maximum observed discrepancy about 1.78e-15. Held-out metrics agree.
- **97 real Chromium checks passed**, using headless shell 151.0.7922.34 and Playwright. The actual ES-module app and standalone v3 HTML were loaded. Tests assert the unwanted panels and rendering functions are deleted, then verify filters, keyboard paths, a real mouse brush, price windows and candidate scopes, source profiles, peer navigation, annual means/counts/gaps, source amenity states and tables, and the unchanged/edited 18-feature Ridge scenario. The About title, all eleven guide groups, source coverage, contents anchors, retained analysis notes, return links and responsive widths are checked in the modular and offline versions. Editing a scenario survives changes to comparison controls. The offline HTML makes no remote HTTP requests. No JavaScript exceptions occurred in exercised paths.
- Responsive layouts at 768 px and 390 px contain horizontal scrolling within chart/table panels. No property-photo control was added.
- **English report: 27 A4 pages**, 11 pt, 1.15 spacing, abstract 172 words. Source compiles with Tectonic; no overfull boxes. All shared methodology paragraphs match, graphic paths resolve, and current application figure exports are used. Rendered report pages and the amenity matrix were visually inspected.
- **Defence PDF: 4 pages, exactly 20 Q&A pairs** in the Markdown source. Scenario and amenity explanations match the final code.

Prettier checks all selected custom HTML, CSS, JavaScript, configuration and Markdown files; Black checks all 15 Python scripts/tests. Both pass. The generated offline copy keeps original third-party D3 unchanged. The About page and updated report system-design page were visually inspected.

The complete pipeline was rerun after the module refactor. It fits and exports Ridge only. The frozen alpha grid, seed, features and 80/20 split remain unchanged; the fitted Ridge test MAE remains 17,102 USD. Original source hashes and one-sale-per-PID facts are checked.

Exact receipts: js_test_run.log, python_test_run.log, browser_checks.json, crosscheck.json, pipeline_final.log, format_check.log, black_check.log and artifact_validation.json. The packaged v3 archive is tested for integrity and checked for the new entry file and deleted panel/rendering code.

These checks do not establish Firefox/Edge execution, human usability, screen-reader certification, current-market pricing or external validity. Human team review and authorship personalisation remain pending. See TEAM_REVIEW.md.
