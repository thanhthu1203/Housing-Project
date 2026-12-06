# Source organisation

Start with README.md to run the delivered app. This map identifies the editable files; all custom code uses consistent formatting.

| Change                       | Edit                                               | Main responsibilities                                                  |
| ---------------------------- | -------------------------------------------------- | ---------------------------------------------------------------------- |
| Explorer structure or labels | dist/index.html                                    | Filters, panels, forms, table containers and About links               |
| Shared appearance            | dist/css/style.css                                 | Layout, charts, controls, profile and responsive styles                |
| About content                | scripts/templates/about.html                       | Introduction, role, data, 11 feature guides and limits                 |
| About appearance             | dist/css/about.css                                 | Guide cards, navigation, dataset facts and mobile layout               |
| Filter/event flow            | dist/js/app.js                                     | Shared state, update, selectHouse and event bindings                   |
| Descriptive calculations     | dist/js/core.js                                    | Summary, filters, annual means, price neighbours and amenity states    |
| SVG charts                   | dist/js/charts.js                                  | Scatter, histogram, neighbourhood bars, annual line and amenity matrix |
| Selected property            | dist/js/profile.js                                 | Original facts, recorded sale and comparison tables                    |
| One optional estimate        | dist/js/estimator.js                               | Form creation, edited inputs, Ridge reconstruction and reset           |
| Shared UI helpers            | dist/js/dom.js                                     | Number formats and safe text/table rendering                           |
| Data loading                 | dist/js/data.js                                    | Server JSON or embedded offline data                                   |
| Source labels                | dist/js/labels.js                                  | Readable descriptions of source codes                                  |
| Data preparation and model   | scripts/prepare.py, model.py, enrich_properties.py | Validate, split, fit one Ridge and join original property facts        |
| Build viewing copies         | scripts/build_about.py, make_preview.py            | Generate dist/about.html and OPEN_HouseLens_v3.html                    |

The HTML is divided into labelled sections. JavaScript files have module summaries and focused functions. Python imports, functions, tables and report text have readable spacing and line breaks. Formatters are pinned in package-lock.json and requirements-dev.txt; .editorconfig supplies matching editor defaults.

Run `python scripts/build_about.py` after editing the About template. Run `python scripts/make_preview.py` after changing any browser source. The full `python scripts/run_pipeline.py` also rebuilds both pages after reproducing the data science outputs. Viewing the included app requires neither formatter nor npm.

OPEN_HouseLens_v3.html is generated for convenient offline viewing. It includes readable generated JSON and the unchanged official minified D3 distribution. Make code changes in the modular source files above, rather than in that bundled copy.
