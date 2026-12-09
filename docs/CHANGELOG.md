# Changelog

## Unreleased — visualisation upgrade

- Section 04: price by quality / bedrooms / rooms / baths / fireplaces, with raw step change and the Ridge effect with other inputs held fixed.
- Section 05: schematic Ames map (neighbourhood bubbles or every house). Positions are approximate and live in `dist/js/geo.js`; the source has no coordinates.
- Section 06: mix-adjusted yearly price trend, extrapolated five years with 80% / 95% bands. A trend extension of five sale years, not a forecast.
- New pure functions in `core.js` (`priceByLevel`, `averageStepPct`, `ridgeUnitEffectPct`, `neighborhoodProfile`, `priceTrend`) with 3 new tests. `docs/browser_checks.json` and `docs/VALIDATION.md` predate this change.

- Reformat custom HTML, CSS, JavaScript and Python with consistent indentation and line breaks.
- Separate DOM helpers, data loading, source labels, property profiles and the optional estimator from the application controller.
- Replace the Methodology navigation with About this project: purpose, role, data, units and 11 feature guides matching index.html. Retain the detailed analysis notes in an optional disclosure.
- Add editable About template, separate page styles, a source map and pinned formatting tools.
- Update the offline preview bundler to handle the same source modules and embed the complete About guide.
- Preserve the observed data, comparison rules and one Ridge model. The removed model panels stay absent.

## Previous functional update

### HouseLens 2 — functional scope

- One Ridge family only. Removed alternative-model fitting/imports and exports.
- Deleted model-comparison, prediction-vs-actual, residual and coefficient chart markup, listeners and render functions.
- Replaced model metric cards with observed mean price and median living area.
- Retained observed annual means for 2006–2010, with counts, filters and gaps.
- Retained source profiles and deterministic same-price neighbours; added a seven-row source-amenity matrix with quantitative details and Yes/No/Unknown states.
- One optional 18-feature scenario form reconstructs the existing Ridge estimate; it is not future-market forecasting.
- No property photos added after the user clarified that only model panels should be removed.
- New OPEN_HouseLens_v2.html entry and houselens-v2 ZIP root avoid confusing earlier extracted versions.
- English report and Vietnamese defence material rewritten for this single-model scope.
