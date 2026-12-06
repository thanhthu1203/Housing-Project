"""Build the single-Ridge, price-and-amenity report from executed outputs."""

from pathlib import Path
import json
import re
import pandas as pd
import cairosvg

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report"
load = lambda p: json.loads((ROOT / p).read_text())
data = load("data/processed/dashboard.json")
model = data["models"]["ridge"]
coeff = data["coefficients"]["ridge"]
methods = {k: (t, v) for k, t, v in load("config/methodology.json")}
f = pd.DataFrame(data["records"])
prices = f.SalePrice
annual = f.groupby("YearSold").SalePrice.agg(["count", "mean"])
neighbours = (
    f.groupby("Neighborhood")
    .SalePrice.agg(["count", "median"])
    .sort_values("median", ascending=False)
)
checks = load("docs/browser_checks.json")["checks"]
imputation = load("data/processed/imputation.json")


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


def p(s):
    return esc(s) + "\n\n"


def h(s):
    return r"\subsection*{" + esc(s) + "}\n"


def shared(k):
    return p(methods[k][1])


def money(v):
    return f"{v:,.0f}"


def table(head, rows, caption, spec=None):
    body = "\n".join(" & ".join(esc(v) for v in row) + r" \\" for row in rows)
    return (
        r"\begin{table}[H]\centering\small\setlength{\tabcolsep}{5pt}\caption{"
        + esc(caption)
        + r"}\begin{tabular}{"
        + (spec or ("l" + "r" * (len(head) - 1)))
        + r"}\toprule "
        + " & ".join(esc(v) for v in head)
        + r" \\ \midrule"
        + "\n"
        + body
        + "\n"
        + r"\bottomrule\end{tabular}\end{table}"
        + "\n"
    )


def fig(name, caption, height=".34"):
    return (
        r"\begin{figure}[H]\centering\includegraphics[width=\linewidth,height="
        + height
        + r"\textheight,keepaspectratio]{figures/"
        + name
        + r".pdf}\caption{"
        + esc(caption)
        + r"}\end{figure}"
        + "\n"
    )


pages = []


def page(s):
    pages.append(s)


for path in (OUT / "figures").glob("*.svg"):
    cairosvg.svg2pdf(url=str(path), write_to=str(path.with_suffix(".pdf")))
page(
    r"""\thispagestyle{empty}{\sffamily\bfseries\color{navy}DATA SCIENCE AND DATA VISUALIZATION}\par
\vspace{18mm}{\fontsize{42}{45}\selectfont\color{navy}HouseLens 3}\par
\vspace{5mm}{\Large Prices, Property Facts and Amenity Comparisons}\par
\vspace{5mm}{\large D3.js and JavaScript explorer with one optional Ridge estimator}\par
\vspace{8mm}
\noindent
\colorbox{pale}{
\parbox{.94\linewidth}{
\vspace{2mm}\textbf{Ames, Iowa \textbullet\ 2006--2010 \textbullet\ Historical
USD}\\Observed sales, transparent comparisons and one reproducible estimation model.
\vspace{2mm}}}
\subsection*{Abstract}
This project combines historical housing analysis with an interactive D3.js and JavaScript
explorer. The full Ames Housing source contains 2,930 residential sales and 82 original
fields. The interface links observed-price distributions, living-area and neighbourhood
views, annual mean prices from 2006 to 2010, property profiles and comparisons of
similarly priced houses. A deterministic search shows up to six alternatives and a
seven-row amenity matrix distinguishes recorded presence, absence and unknown values. Each
source property has one recorded sale rather than a complete purchase history. One
optional Ridge model estimates log sale price from 18 fixed predictors. Training-only
preprocessing and ten-fold cross-validation select alpha 10; 1,000 conditional bootstrap
resamples describe coefficient uncertainty. On 586 held-out houses, Ridge achieves log
RMSE 0.1275, dollar MAE 17,102 and median absolute percentage error 6.60\%.
Model-comparison, prediction-versus-actual and residual chart code is excluded from the
interface. Scenario estimates reuse the same Ridge parameters and do not forecast current
or future markets. Historical, single-city observations support exploratory comparisons,
not causal effects or transaction appraisals.
\vfill Prepared 5 December 2026\hfill English course report\par
\small AI assistance and pending human author review are disclosed in the appendix.
"""
)
page(
    r"\begingroup\small\setcounter{tocdepth}{1}\tableofcontents\vspace{5mm}\listoffigures\endgroup{}"
    + p(
        "Reading guide: Sections 1–3 describe the study and analytical methods; Section 4"
        " explains implementation; Section 5 reports computed findings; Sections 6–8"
        " separate verification, limitations and conclusions. This revision implements"
        " the requested single-model scope and removes diagnostic-chart presentation"
        " code."
    )
)
page(
    r"\section{Introduction and research questions}"
    + shared("purpose")
    + p(
        "A useful property explorer should answer practical questions: which homes sold"
        " at a similar price, how their room counts and amenities differ, and how"
        " observed transaction prices vary across years and areas. A technical model"
        " leaderboard is not required to answer these questions. The application"
        " therefore prioritises observed data and direct comparisons; a single optional"
        " estimate remains available for an explicitly edited feature scenario."
    )
    + table(
        ["Question", "Evidence"],
        [
            [
                "RQ1: How do recorded prices vary?",
                "Distributions, area scatter, annual means and neighbourhood medians",
            ],
            [
                "RQ2: What differs at a similar price?",
                "Source profiles, price-neighbour table and amenity matrix",
            ],
            [
                "RQ3: What does one Ridge model estimate?",
                "Conditional coefficients, training CV and held-out error",
            ],
            [
                "RQ4: What are the practical limits?",
                "Missing-data semantics, group errors and source coverage",
            ],
        ],
        "Final research questions and evidence.",
        r"p{.38\linewidth}p{.55\linewidth}",
    )
    + p(
        "The term similar price refers to observed historical sale prices, not a"
        " model-derived similarity score. The comparison is descriptive and"
        " retrospective. It does not identify otherwise identical properties, the"
        " financial return from an improvement, or a causal neighbourhood premium. The"
        " estimation component follows the same restraint: it reuses historical patterns"
        " and does not turn the source into a current listing or valuation service."
    )
    + p(
        "The original brief proposed a broader model-comparison interface. The user"
        " subsequently requested its removal, deletion of accuracy and residual chart"
        " code, one predictive model only, annual price information and feature/amenity"
        " comparisons. These explicit scope changes are documented rather than treated as"
        " test-driven model selection."
    )
)
page(
    r"\section{Data and preparation}"
    + h("Accepted source and reproducible provenance")
    + shared("source")
    + table(
        ["Item", "Recorded scope"],
        [
            ["Rows / original columns", "2,930 / 82"],
            ["Geography", "Ames, Iowa, United States"],
            ["Sale years", "2006–2010"],
            ["Currency", "Historical USD, not inflation-adjusted"],
            ["Source object", "AmesHousing 0.0.4 / ames_raw"],
            ["Model predictors", "18: 14 numeric and 4 categorical"],
            ["Property identifier", "One unique PID per source record"],
        ],
        "Source scope: all 2,930 transactions.",
        r"p{.31\linewidth}p{.62\linewidth}",
    )
    + p(
        "The CRAN source archive, raw R data object, original DESCRIPTION and dictionary,"
        " exported CSV and GPL-2 text are retained. A SHA-256 manifest checks source"
        " identity before preparation. CSV export preserves all 82 original fields;"
        " normalised names are used by the processing scripts. Retrieval occurred on 4"
        " December 2026 UTC, corresponding to 5 December in Vietnam. The source article"
        " is cited rather than redistributed [1,2]."
    )
    + p(
        "No address geocoding, image scraping, live listing feed or external property"
        " attributes are used. The source contains categorical neighbourhood codes rather"
        " than coordinates or street addresses. Its years define historical coverage; a"
        " random split within those years is not an experiment in forecasting later"
        " market prices."
    )
)
feature_rows = [
    ["Size", "GrLivArea, TotalBsmtSF, 1stFlrSF, GarageArea, LotArea", "Square feet"],
    ["Rooms", "BedroomAbvGr, FullBath, TotRmsAbvGrd", "Counts"],
    ["Quality / condition", "OverallQual, OverallCond, KitchenQual", "Ordered ratings"],
    ["Construction / remodel", "YearBuilt, YearRemodAdd", "Calendar years"],
    ["Location / type", "Neighborhood, HouseStyle, BldgType", "Categories"],
    ["Other", "Fireplaces, CentralAir", "Count / category"],
]
page(
    h("Predictors, source facts and definitions")
    + shared("features")
    + table(
        ["Group", "Variables", "Units"],
        feature_rows,
        "The fixed 18 model inputs; source profiles expose the original 82 fields.",
        r"p{.21\linewidth}p{.52\linewidth}p{.19\linewidth}",
    )
    + p(
        "BedroomAbvGr counts bedrooms above ground. TotRmsAbvGrd counts above-ground"
        " rooms excluding bathrooms; FullBath counts full bathrooms above ground."
        " GrLivArea is above-ground living area. These overlapping room and area measures"
        " should not be treated as independent descriptions of a house."
    )
    + p(
        "OverallQual describes material and finish quality on a 1–10 scale. OverallCond"
        " describes general condition. KitchenQual maps source categories to 1–5. These"
        " are quality ratings, not construction completion percentages. Adjacent rating"
        " steps are treated as equally spaced by the linear estimator, an assumption that"
        " may be imperfect."
    )
    + p(
        "Age at sale is sale year minus construction year. The profile does not claim an"
        " exact current age for a building that may have changed since the historical"
        " observation. Additional amenity fields such as Pool Area, Wood Deck SF and"
        " Garage Cars are used for display and comparison, not silently added as model"
        " inputs."
    )
)
miss = [
    [v["variable"], v["missing_all"], v["imputed_train"], v["imputed_test"]]
    for v in imputation["variables"]
    if v["missing_all"]
]
page(
    h("Cleaning results and the frozen split")
    + shared("preparation")
    + table(
        ["Rule", "Rows removed"],
        [
            ["Exact full-row duplicates", 0],
            ["Missing / nonpositive sale price", 0],
            ["Missing / nonpositive living area", 0],
            ["Sale year outside 2006–2010", 0],
            ["Retained transactions", 2930],
        ],
        "Fixed cleaning rules applied to 2,930 input rows.",
    )
    + table(
        ["Field", "Missing overall", "Train filled", "Test filled"],
        miss,
        "Nonzero missingness among model fields and documented LotFrontage; denominator"
        " 2,930.",
    )
    + p(
        "Every removal count is zero for the accepted snapshot. This observed result does"
        " not make validation redundant: separate fixtures exercise duplicates, invalid"
        " values and reproducible splitting. Valid large-area and high-price transactions"
        " remain in the sample. Full-source missing counts are exported in"
        " missing_values.json."
    )
    + p(
        "The stored split has 2,344 training and 586 test houses with seed 42. Neither"
        " price-neighbour search nor interface filtering changes this analytical split."
        " Exploratory comparisons can use all observed records, while held-out estimation"
        " error in the report uses only the original test subset."
    )
)
page(
    h("Training-only transformations and source display")
    + p(
        "Preparation produces cleaned.csv with original missingness and display.csv with"
        " training-imputed model fields. Cross-validation starts from cleaned.csv and"
        " fits the imputer, scaler and encoder separately inside each training fold. This"
        " avoids letting validation observations influence a fold training median or"
        " feature scale."
    )
    + table(
        ["Operation", "Rule"],
        [
            ["Numeric missingness", "Training median if genuinely unknown"],
            [
                "Garage / basement area",
                "Zero only when absence is confirmed; otherwise training median",
            ],
            [
                "LotFrontage",
                "Training neighbourhood median, fallback global median; not a predictor",
            ],
            [
                "Numeric scaling",
                "Subtract training mean, divide by population training SD",
            ],
            ["Categories", "One-hot encoding, first training level omitted"],
            [
                "Unknown category",
                "Reference-coded zero vector, as exported for reconstruction",
            ],
        ],
        "Transformation rules fitted from 2,344 training houses.",
        r"p{.30\linewidth}p{.63\linewidth}",
    )
    + p(
        "For the final training fit (n = 2,344), basement area has median 988 square"
        " feet, garage area 476 square feet and LotFrontage a global median of 68 feet."
        " LotFrontage has 393 missing training and 97 missing test values; it remains"
        " outside the predictor list."
    )
    + p(
        "Profiles and the amenity matrix use original source facts rather than"
        " substituting imputed feature values as if they were observed property"
        " measurements. Unknown source readings are labelled explicitly. This separation"
        " is essential: a model may require a complete numerical input, while a"
        " comparison should not invent a real-world facility."
    )
)
page(
    r"\section{Analytical methods}"
    + h("Observed price summaries and annual means")
    + p(
        "All price summaries describe actual SalePrice. A cohort is defined by"
        " neighbourhood, bedrooms, observed price, quality and an area-brush interval."
        " The application applies these conditions jointly before computing counts,"
        " arithmetic means, medians and quartiles. Empty cohorts produce N/A, not stale"
        " values."
    )
    + r"\begin{equation}\overline P_t=\frac{1}{n_t}\sum_{i:YearSold_i=t}P_i,\qquad"
    r" t\in\{2006,\ldots,2010\}.\end{equation}"
    + p(
        "Annual means use sale year, not construction year. Each point includes its"
        " transaction count. All five year labels remain defined, but a year with no"
        " matching records has a null mean and no point. The line breaks across that gap"
        " rather than imputing a price or connecting an unsupported trend."
    )
    + p(
        "A transaction mean is not the mean of neighbourhood means: each included"
        " transaction receives equal weight. Counts vary by year, and each year contains"
        " a different mix of houses. Consequently, differences between annual means do"
        " not measure appreciation of a fixed property or a constant-quality index."
    )
    + p(
        "Neighbourhood bars use unadjusted medians and show sample sizes. A high"
        " neighbourhood median can reflect larger, newer or higher-quality houses as well"
        " as omitted local conditions. The app does not isolate a location-only causal"
        " effect."
    )
)
page(
    h("Price-neighbour search and ranking")
    + shared("interaction")
    + r"\begin{equation}\mathcal C(h,\tau)=\{i:i\ne h,\ |P_i-P_h|\leq\tau"
    r" P_h\}.\end{equation}"
    + p(
        "The available tolerances are exact price (zero), 5%, 10% and 20%. The default is"
        " 10%. Candidates use either all source sales or the current filtered cohort. The"
        " selected ID is always excluded. Eligible records are sorted first by absolute"
        " dollar-price difference, then absolute living-area difference, then numeric ID;"
        " the first six are shown."
    )
    + p(
        "The ranking is deterministic and contains no learned clustering or second"
        " predictive model. A stable tie-break is useful because many prices repeat"
        " exactly. No-match windows show an explicit empty state instead of silently"
        " expanding the tolerance or inventing alternatives."
    )
    + p(
        "Opening an alternative changes the selected profile and recalculates its"
        " neighbours. Chart filters remain unchanged. When an all-source alternative lies"
        " outside those filters, the profile states this explicitly. Source scope and"
        " price window remain visible, preventing an apparently precise comparison from"
        " hiding how candidates were chosen."
    )
)
page(
    h("Amenity states and source uncertainty")
    + table(
        ["Amenity", "Original source fields"],
        [
            ["Central air", "Central Air: Y / N"],
            ["Garage", "Garage Cars and Garage Area"],
            ["Basement", "Total Bsmt SF"],
            ["Fireplace", "Fireplaces"],
            ["Outdoor deck", "Wood Deck SF"],
            [
                "Porch / sunroom",
                "Open Porch SF, Enclosed Porch, 3Ssn Porch, Screen Porch",
            ],
            ["Pool", "Pool Area"],
        ],
        "Seven comparison rows derived from original source facts.",
        r"p{.27\linewidth}p{.66\linewidth}",
    )
    + p(
        "Each house-feature cell has three possible availability states. A recorded"
        " positive count or area establishes presence. An explicit zero, or N for central"
        " air, establishes recorded absence. Missing, invalid or insufficient readings"
        " are unknown. Numeric details such as garage spaces and basement area remain"
        " visible in the cell, tooltip and table alternative."
    )
    + p(
        "Porches combine several source fields. Any positive recorded component"
        " establishes that some porch space exists. If all components are recorded as"
        " zero, absence is known. If only zeros and missing components are observed,"
        " availability remains unknown. A displayed partial area is labelled as recorded"
        " area rather than asserted as a complete total."
    )
    + p(
        "These are amenities of the property. The source has no verified distances to"
        " schools, transport, shops or other neighbourhood services. Such features are"
        " not inferred from a neighbourhood code. The matrix is a source comparison, not"
        " a weighted recommendation or universal ranking of better homes."
    )
)
page(
    h("One optional Ridge estimator")
    + shared("models")
    + r"\begin{equation}\widehat\beta=\arg\min_{b_0,b}\left\{\sum_{i\in train}(\ln"
    r" P_i-b_0-x_i^\top b)^2+\alpha\lVert b\rVert_2^2\right\}.\end{equation}"
    + p(
        "The model includes an intercept that is not penalised. Standardising numeric"
        " inputs makes the common L2 penalty meaningful across differently scaled"
        " variables. Ridge shrinks correlated slopes and can stabilise estimation; it"
        " does not remove confounding or turn observational associations into"
        " intervention effects [3,4]."
    )
    + p(
        "The property profile initially shows the saved estimate for that historical"
        " record inside an optional collapsed panel. The user can edit all 18 inputs and"
        " estimate another feature scenario. The browser applies the exported training"
        " means, scales, category references, intercept and coefficients. It performs no"
        " fitting, model selection or external AI call."
    )
    + p(
        "The feature form is not a time-series forecasting model. Sale year is not a"
        " predictor, and inputs use the historical definitions and units. An estimate for"
        " an edited configuration should not be advertised as the current or future"
        " market value of an actual property."
    )
)
page(
    h("Cross-validation and conditional coefficient intervals")
    + shared("intervals")
    + table(
        ["Setting", "Frozen choice"],
        [
            ["Training / test", "80/20, seed 42"],
            ["Predictive family", "Ridge only"],
            ["Alpha grid", "0.01, 0.1, 1, 10, 100"],
            ["Training CV", "10 shuffled folds, seed 42"],
            ["Selection criterion", "Mean validation log RMSE"],
            ["Bootstrap", "1,000 training-row resamples, seed 42"],
        ],
        "Fixed procedure for 2,344 training houses.",
        r"p{.36\linewidth}p{.57\linewidth}",
    )
    + p(
        "For the 2,344 training houses, CV selects alpha 10. The choice is saved before"
        " the 586-house held-out evaluation. There is no search across alternative"
        " predictive families in this delivery and no new tuning after viewing test"
        " results."
    )
    + p(
        "Bootstrap draws use the fixed final transformed training design, so coefficient"
        " terms retain the same scale and category references across samples. Conditional"
        " percentile intervals are useful for cautious interpretation, but they are"
        " neither individual-house prediction intervals nor complete uncertainty"
        " statements."
    )
)
page(
    h("Metrics and interpretation on two scales")
    + shared("evaluation")
    + r"""\begin{align}RMSE_{log}&=\sqrt{n^{-1}\sum_i(\ln P_i-\widehat z_i)^2},\\MAE_{USD}&=n^{-1}\sum_i|P_i-\exp(\widehat z_i)|,\\MdAPE&=100\operatorname{median}_i\frac{|P_i-\exp(\widehat z_i)|}{P_i}.\end{align}"""
    + p(
        "Log R-squared compares squared log prediction error with the variation around"
        " the test log-price mean. It is not classification accuracy. Dollar RMSE gives"
        " larger misses more weight than MAE. Mean signed error can hide large absolute"
        " errors because positive and negative values cancel."
    )
    + p(
        "The report also inspects error groups by observed price, age and neighbourhood."
        " These descriptive slices of the same held-out sample are not fresh validation"
        " experiments; choosing an attractive slice after inspection would introduce"
        " selection bias. No diagnostic chart renderer remains in the application."
    )
    + p(
        "Exponentiating an estimated expected log price does not generally produce"
        " expected arithmetic-mean dollars. No smearing correction is applied."
        " Coefficient-to-dollar contrasts use a stated training price anchor, and are"
        " reference-dependent conditional associations rather than additive renovation"
        " returns."
    )
)
page(
    r"\section{System and visualization design}"
    + table(
        ["Layer", "Responsibility"],
        [
            ["prepare.py", "Source hash, validation, frozen split and imputation audit"],
            [
                "model.py",
                "One Ridge grid, CV, bootstrap, coefficients and held-out metrics",
            ],
            [
                "enrich_properties.py",
                "Join all original fields and the single recorded sale by ID",
            ],
            [
                "core.js",
                "Pure summaries, filters, yearly means, neighbours and amenity states",
            ],
            ["charts.js", "Observed-data charts and amenity matrix only"],
            ["app.js", "Shared state, filter events and view coordination"],
            [
                "profile.js / estimator.js",
                "Source facts/comparisons and one optional Ridge form",
            ],
            [
                "dom.js / data.js / labels.js",
                "UI helpers, server/offline loading and source labels",
            ],
            [
                "templates/about.html",
                "Project introduction, data and eleven feature guides",
            ],
            [
                "make_preview.py",
                "Embed local assets and JSON into OPEN_HouseLens_v3.html",
            ],
        ],
        "Code responsibilities and data flow.",
        r"p{.32\linewidth}p{.61\linewidth}",
    )
    + p(
        "Python owns model fitting and auditable exports. The browser owns observed-data"
        " filtering, comparison and deterministic reconstruction of one optional"
        " estimate. The same pure core supplies both graphical values and table"
        " alternatives. No database, runtime CDN, build step or external AI API is"
        " required to view the included results."
    )
    + p(
        "About this project introduces the purpose, role, source and units, then explains"
        " all eleven groups of controls and views on index.html. Detailed analytical"
        " notes remain in an expandable section. Custom HTML, CSS, JavaScript and Python"
        " use consistent formatting; the profile and optional estimator are separate"
        " modules."
    )
    + p(
        "Only Ridge is fitted and exported. The former alternative-model training and"
        " comparison code has been removed. Source data, configuration, split, metrics,"
        " coefficients and predictions remain available for inspection. Displaying extra"
        " source facts does not expand the fixed model feature list."
    )
    + p(
        "A new versioned entry filename and visible HouseLens 3 stamp distinguish this"
        " release from earlier downloads. The server-based source and standalone HTML"
        " share the same rendering and analytical code."
    )
)
page(
    h("D3 mechanisms and interaction")
    + table(
        ["Function", "Encoding and mechanism"],
        [
            [
                "renderScatter",
                (
                    "Linear area/price axes, sequential quality colour, keyed data join"
                    " and brushX"
                ),
            ],
            [
                "renderYearlyPrices",
                "Year/price axes, five observed means, counts and missing-year gaps",
            ],
            [
                "renderNeighborhood",
                "Sorted observed medians with counts and band positions",
            ],
            ["renderDistribution", "Observed-price histogram with counts"],
            [
                "renderAmenityComparison",
                (
                    "Band axes for houses/amenities, labelled three-state cells and"
                    " source details"
                ),
            ],
        ],
        "Actual D3 renderers in charts.js [5].",
        r"p{.35\linewidth}p{.58\linewidth}",
    )
    + r"""\begin{lstlisting}[language=JavaScript]
const update = root.selectAll('.scatter-point')
  .data(rows, d => d.id);
update.exit().remove();
const nodes = update.enter().append('path')
  .attr('class', 'point scatter-point').merge(update);
\end{lstlisting}"""
    + p(
        "Stable IDs preserve element identity as filters change. The living-area brush"
        " has its own strip below the scatter, leaving points selectable. Native controls"
        " have visible labels; point and matrix interactions support keyboard paths."
        " Colour is supplemented with Yes, No and Unknown text, source detail labels,"
        " focus tooltips and table alternatives."
    )
    + p(
        "The deleted model-comparison, prediction-versus-actual, coefficient-chart and"
        " residual-chart markup, listeners and rendering functions are not merely hidden"
        " with CSS. Numerical evaluation remains in the report. Narrow layouts use"
        " panel-level horizontal scrolling so tables and matrix labels do not force page"
        " overflow."
    )
)
page(
    h("Property profile and the delivered interface")
    + r"""\begin{figure}[H]\centering\includegraphics[width=\linewidth,height=.36\textheight,keepaspectratio]{figures/dashboard.png}\caption{HouseLens 3 main interface. Source: AmesHousing 0.0.4; all 2,930 observed transactions. Summary cards use observed prices and area, without model-error panels.}\end{figure}"""
    + p(
        "A selected profile shows bedrooms, rooms excluding bathrooms, bathrooms,"
        " location category, age at sale, construction/remodel years, quality,"
        " living/lot/basement area, garage facts, style and parcel identifier. All 82"
        " original fields remain accessible in an expandable table. A recorded sale lists"
        " its month, year, price, type and condition."
    )
    + p(
        "Every PID is unique in the 2,930-house source. Consequently, the app does not"
        " fabricate prior purchases, owners, exact street addresses or a full timeline."
        " It also contains no property-photo feature, as the user clarified that no"
        " photos should be added."
    )
    + p(
        "The default workflow is observed-price exploration and same-price comparison."
        " The Ridge scenario panel is optional and closed initially. Changing it does not"
        " change the observed comparison anchor or quietly recalculate the"
        " price-neighbour list from a model estimate."
    )
)
page(
    r"\section{Computed results}"
    + h("RQ1: Overall observed prices and area")
    + table(
        ["Statistic", "Observed USD"],
        [
            ["Count", len(f)],
            ["Mean", money(prices.mean())],
            ["Median", money(prices.median())],
            ["25th percentile", money(prices.quantile(0.25))],
            ["75th percentile", money(prices.quantile(0.75))],
            ["Minimum", money(prices.min())],
            ["Maximum", money(prices.max())],
        ],
        "Historical price distribution; n = 2,930 sales.",
    )
    + fig(
        "area_price",
        "Observed area versus price. Source: AmesHousing 0.0.4; n = 2,930 sales; colour"
        " represents material/finish quality.",
        ".29",
    )
    + p(
        "Among the 2,930 transactions, the mean exceeds the median and the upper price"
        " range is long. Similar living areas are associated with substantially different"
        " prices and quality ratings. Valid large-area observations remain visible; the"
        " analysis does not remove difficult observations to improve apparent"
        " performance."
    )
)
page(
    h("RQ1: Annual observed mean prices")
    + table(
        ["Sale year", "Sales n", "Mean price USD"],
        [[int(y), int(v["count"]), money(v["mean"])] for y, v in annual.iterrows()],
        "All 2,930 sales partitioned by YearSold.",
    )
    + fig(
        "yearly_prices",
        "Observed arithmetic mean by sale year. Source: AmesHousing 0.0.4; n = 2,930"
        " sales, with per-year counts.",
        ".33",
    )
    + p(
        "For the 2,930 observed sales, 2007 has the highest annual mean, 185,138 USD (n ="
        " 694), and 2010 the lowest, 172,598 USD (n = 341). The remaining annual means"
        " are 181,762 USD in 2006 (n = 625), 178,842 USD in 2008 (n = 622), and 181,405"
        " USD in 2009 (n = 648)."
    )
    + p(
        "These different transaction groups do not establish changes in the value of a"
        " fixed house. Cohort filters recompute the same arithmetic summaries, while"
        " absent years produce gaps. Observed prices and optional Ridge estimates remain"
        " separate."
    )
)
page(
    h("RQ1: Neighbourhood composition")
    + table(
        ["Neighbourhood", "Sales n", "Median USD"],
        [
            [name, int(v["count"]), money(v["median"])]
            for name, v in neighbours.head(6).iterrows()
        ],
        "Six largest observed neighbourhood medians within 2,930 source sales.",
    )
    + fig(
        "neighborhoods",
        "Sorted neighbourhood medians and counts. Source: AmesHousing 0.0.4; all 2,930"
        " sales.",
        ".42",
    )
    + p(
        "Within the 2,930-house source, StoneBr has the highest observed neighbourhood"
        " median, 319,000 USD (n = 51). The comparison is unadjusted and combines"
        " differences in size, quality, age and other recorded or unobserved factors."
        " Sample counts are essential context rather than decorative labels."
    )
)
demo = data["records"][0]
peers = sorted(
    [
        r
        for r in data["records"]
        if r["id"] != demo["id"]
        and abs(r["SalePrice"] - demo["SalePrice"]) <= demo["SalePrice"] * 0.1 + 1e-8
    ],
    key=lambda r: (
        abs(r["SalePrice"] - demo["SalePrice"]),
        abs(r["GrLivArea"] - demo["GrLivArea"]),
        int(r["id"]),
    ),
)[:6]
page(
    h("RQ2: Same-price features and amenities")
    + table(
        ["House", "Price USD", "Beds", "Area sq ft", "Neighbourhood"],
        [
            [
                r["id"],
                money(r["SalePrice"]),
                int(r["BedroomAbvGr"]),
                int(r["GrLivArea"]),
                r["Neighborhood"],
            ]
            for r in [demo, *peers[:3]]
        ],
        "Selected example and first three price neighbours; candidates from all 2,930"
        " sales, tolerance 10%.",
    )
    + fig(
        "amenity_comparison",
        "Source amenity matrix for one selected house and six price neighbours (n = 7)."
        " Source: AmesHousing 0.0.4; original facts, no imputed amenity readings.",
        ".35",
    )
    + p(
        "For the selected example (house 1, n = 1), the actual sale price is 215,000 USD,"
        " with three bedrooms, 1,656 square feet of living area and neighbourhood NAmes."
        " Its first six price neighbours also sold for 215,000 USD, yet differ in room"
        " count, location, area and age. The displayed exact-price ties are observed"
        " data, not fabricated comparables."
    )
    + p(
        "Across this seven-house example, central air, garage, basement and fireplace"
        " presence are shared, while deck and porch availability vary. No pool is"
        " recorded for these seven houses. The complete table and cell details expose"
        " quantitative differences such as garage capacity and basement area even when"
        " availability is shared."
    )
)
nums = [r for r in coeff if r["kind"] == "numeric"]
page(
    h("RQ3: Conditional Ridge associations")
    + table(
        ["Feature / increment", "Contrast USD", "Conditional 95% interval USD"],
        [
            [
                r["feature"] + " " + r["unit"],
                money(r["effect_usd"]),
                money(r["lower_usd"]) + " to " + money(r["upper_usd"]),
            ]
            for r in nums
        ],
        "Ridge finite contrasts at the 160,000 USD training anchor; n = 2,344; 1,000"
        " conditional bootstrap draws.",
        r"p{.40\linewidth}rp{.32\linewidth}",
    )
    + p(
        "For the 2,344-house training fit, a one-point OverallQual contrast is 12,636 USD"
        " at the stated anchor, with conditional interval 10,177–15,063 USD. A"
        " 100-square-foot living-area contrast is 3,700 USD, with interval 2,829–4,608"
        " USD. These labelled increments are different scales and should not be ranked as"
        " a universal feature-importance score."
    )
    + p(
        "For the same 2,344-house fit, bedroom count, total rooms and first-floor area"
        " have intervals spanning zero. Their conditional slopes hold other overlapping"
        " size and room variables fixed. They do not show that rooms never matter or that"
        " a physical room addition reduces a sale price."
    )
)
m = model["test"]
cv = model["cv"]
page(
    h("RQ3: Single-model held-out evaluation")
    + table(
        ["Metric", "Ridge result"],
        [
            ["Held-out houses", m["n"]],
            ["Log RMSE", f"{m['rmse_log']:.4f}"],
            ["Dollar MAE", money(m["mae_usd"])],
            ["Dollar RMSE", money(m["rmse_usd"])],
            ["MdAPE %", f"{m['mdape_pct']:.2f}"],
            ["Log R-squared", f"{m['r2_log']:.4f}"],
            ["Mean actual-minus-predicted USD", money(m["bias_usd"])],
        ],
        "One final evaluation on 586 frozen held-out houses; no comparison across"
        " predictive families.",
    )
    + table(
        ["Training CV metric", "Mean +/- fold SD"],
        [
            ["Log RMSE", f"{cv['mean']['rmse_log']:.4f} +/- {cv['sd']['rmse_log']:.4f}"],
            [
                "Dollar MAE",
                money(cv["mean"]["mae_usd"]) + " +/- " + money(cv["sd"]["mae_usd"]),
            ],
            ["MdAPE %", f"{cv['mean']['mdape_pct']:.2f} +/- {cv['sd']['mdape_pct']:.2f}"],
        ],
        "Chosen-alpha ten-fold CV on 2,344 training houses; selection-CV estimates, not"
        " nested-CV estimates.",
    )
    + p(
        "On 586 held-out houses, MAE 17,102 USD describes average absolute error, not an"
        " error bound for each property. MdAPE 6.60% is a different summary, the median"
        " absolute percentage error. Log R-squared 0.9121 is not 91.21% classification"
        " accuracy. These figures do not establish forecasting ability beyond the source"
        " city and period."
    )
    + p(
        "Among the same 586 test houses, the 65 sales of at least 300,000 USD have MAE"
        " 45,631 USD and mean under-prediction 37,429 USD. This outcome-defined subgroup"
        " is exploratory. The maximum numeric VIF on the 2,344-house training design is"
        " about 5.210; no predeclared numeric term crosses 10."
    )
)
page(
    r"\section{Verification}"
    + table(
        ["Check", "Executed result"],
        [
            ["JavaScript fixtures", "17 passed"],
            ["Python fixtures", "10 passed"],
            [
                "Cross-language reconstruction",
                "All 2,930 Ridge predictions match within 1e-6 log units",
            ],
            ["Real Chromium integration", str(len(checks)) + " checks passed"],
            ["Source identity", "Retained raw file SHA-256 hashes match"],
            ["Responsive layouts", "768 px and 390 px, panel overflow contained"],
        ],
        "Executed checks; exact receipts and environment versions are retained in docs/.",
        r"p{.37\linewidth}p{.56\linewidth}",
    )
    + p(
        "Fixtures verify means, medians, filters, annual means, null years,"
        " exact/tolerance price matching, selected-ID exclusion, deterministic ranking"
        " and amenity missing-data semantics. Python fixtures cover preparation and"
        " splitting, a hand-computed error, a Ridge closed-form example, single-model"
        " exports and finite bootstrap intervals."
    )
    + p(
        "The browser opens the actual module application and standalone v3 HTML. Checks"
        " verify that removed panel IDs and rendering functions are absent; exercise"
        " native controls, keyboard selection, a real area brush, source profiles, price"
        " windows, candidate scopes and peer navigation; compare annual means and amenity"
        " states against independent Python calculations; and validate scenario"
        " reconstruction for both unchanged and edited features."
    )
    + p(
        "All 2,930 exported Ridge predictions agree with JavaScript reconstruction, with"
        " maximum log difference about 1.78e-15. Tests do not certify human usability,"
        " screen-reader accessibility, every browser or external validity. Firefox and"
        " Edge were not executed. Human team review is pending."
    )
)
page(
    r"\section{Limitations and responsible use}"
    + shared("limits")
    + p(
        "The source describes transactions from one city and historical period. Nominal"
        " USD is not inflation-adjusted. A random within-source holdout may benefit from"
        " shared market conditions across training and test records, unlike a later-year"
        " or different-city deployment. A new market requires newly licensed data,"
        " compatible definitions and independent validation."
    )
    + p(
        "Amenity comparisons are only as complete as their original readings. A missing"
        " facility measurement is not automatically absence. Similar prices can hide"
        " large differences in size, type, age, transaction conditions and unobserved"
        " characteristics. The deterministic search is not a professional"
        " comparable-sales adjustment or an economic recommendation."
    )
    + p(
        "One unique PID occurs per source record, so earlier and later purchases cannot"
        " be reconstructed. No property photographs are supplied and none are added in"
        " this version. Extra geographic or environmental covariates would require a"
        " verified external join and a new documented analysis, not assumptions from"
        " neighbourhood names."
    )
    + p(
        "Ridge assumes a linear conditional log-price relationship after encoding and"
        " treats ordinal ratings numerically. Conditional bootstrap intervals ignore"
        " preprocessing and alpha-selection uncertainty. Exponentiation is not an"
        " arithmetic-mean bias correction. Optional scenarios may combine attributes in"
        " configurations rare or absent in the training sample."
    )
)
page(
    r"\section{Conclusion and practical application}"
    + p(
        "HouseLens 3 answers the requested housing-exploration workflow using observed"
        " prices, annual means, source profiles and comparisons of houses within a stated"
        " price window. The seven-row amenity matrix makes property trade-offs visible"
        " and separates recorded absence from unknown information. No model-comparison,"
        " accuracy or residual-chart code remains in the interface."
    )
    + p(
        "The optional estimation component uses one Ridge fit only. With 2,344 training"
        " and 586 test houses, alpha 10 is selected using training CV. Held-out MAE is"
        " 17,102 USD and MdAPE 6.60%. These historical findings support a reproducible"
        " educational application, not current-market valuation advice or a promise of"
        " future prices."
    )
    + h("Suggested demonstration")
    + p(
        "Open OPEN_HouseLens_v3.html, filter bedrooms and neighbourhood, inspect the"
        " annual mean-price line, then select a house. Read its actual price, room"
        " counts, area, location and recorded sale. Choose exact price or a percentage"
        " window and compare the amenity rows; open another house to inspect the"
        " differences. Optionally edit all 18 estimation inputs and explain that the same"
        " Ridge parameters are reused."
    )
    + h("Focused next work")
    + p(
        "Potential extensions include verified local-market transactions, out-of-time"
        " evaluation, spatially aware validation and a task-based usability study. A"
        " proposed user protocol asks volunteers to locate same-price houses, explain an"
        " unknown amenity and distinguish observed price from an optional estimate. No"
        " participant results or external-market accuracy are claimed."
    )
)
page(
    r"""\addcontentsline{toc}{section}{References}
\begin{thebibliography}{9}\small
\bibitem{data} M. Kuhn and contributors, \textit{AmesHousing: The Ames Iowa Housing Data},
version 0.0.4, CRAN. \url{https://cran.r-project.org/package=AmesHousing}. Accepted
archive: \url{https://cran.r-project.org/src/contrib/AmesHousing_0.0.4.tar.gz}. GPL-2;
source DESCRIPTION, dictionary and licence retained. Retrieved 4 December 2026 UTC.
\bibitem{decock} D. De Cock, ``Ames, Iowa: Alternative to the Boston Housing data as an
end of semester regression project,'' \textit{Journal of Statistics Education}, vol. 19,
no. 3, 2011. \url{https://jse.amstat.org/v19n3/decock.pdf}.
\bibitem{ridge} Scikit-learn developers, ``Ridge,'' API documentation.
\url{https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html}.
Consulted 5 December 2026 (Vietnam).
\bibitem{sklearn} F. Pedregosa \textit{et al.}, ``Scikit-learn: Machine learning in
Python,'' \textit{Journal of Machine Learning Research}, vol. 12, pp. 2825--2830, 2011.
\url{https://jmlr.org/papers/v12/pedregosa11a.html}.
\bibitem{d3} M. Bostock and D3 contributors, \textit{D3 documentation}. Consulted pages:
\url{https://d3js.org/d3-scale/linear}; \url{https://d3js.org/d3-scale/band};
\url{https://d3js.org/d3-selection/joining}; \url{https://d3js.org/d3-brush};
\url{https://d3js.org/d3-shape/line}; \url{https://d3js.org/d3-format}. Local runtime D3
7.9.0, ISC licence. Consulted 5 December 2026 (Vietnam).
\end{thebibliography}"""
)
page(
    r"\section*{Appendix: Reproduction and AI"
    r" use}\addcontentsline{toc}{section}{Appendix: Reproduction and AI use}"
    + r"""\begin{lstlisting}[language=bash]
python -m pip install -r requirements.txt
python scripts/run_pipeline.py
python scripts/serve.py
node --test tests/core.test.js
python -m unittest discover -s tests -p 'test_*.py'
\end{lstlisting}"""
    + p(
        "For direct viewing, open OPEN_HouseLens_v3.html. The static source is"
        " dist/index.html; the Python server is required for its local JSON and ES"
        " modules. The single pipeline command prepares the source, fits Ridge, exports"
        " and enriches records, checks JavaScript reconstruction and regenerates About"
        " this project and the standalone page."
    )
    + table(
        ["Location", "Purpose"],
        [
            ["config/study.json", "Fixed feature, split, alpha-grid and scope choices"],
            [
                "data/processed/",
                "Audit, split, one-model outputs and original source profiles",
            ],
            ["tests/", "Pure JavaScript and Python fixtures"],
            ["docs/", "Verification receipts, defence preparation and source guide"],
            ["report/", "English LaTeX source, compiled PDF and final-app figures"],
        ],
        "Repository map.",
        r"p{.32\linewidth}p{.61\linewidth}",
    )
    + h("AI-use disclosure")
    + p(
        "AI assistance was used to draft and revise the data pipeline, JavaScript core,"
        " D3 interface, tests and documents. Executed numerical and browser checks are"
        " documented, but they do not replace author understanding. Human team review is"
        " pending. Student authors must review the source, reproduce results, personalise"
        " authorship details and confirm their understanding before submission under"
        " course rules."
    )
    + p(
        "The final scope follows the user requests: one Ridge model, no model-comparison"
        " or diagnostic-chart display code, annual observed prices, source profiles and"
        " similar-price amenity comparisons. No property photos or unobserved purchase"
        " history are fabricated."
    )
)
preamble = r"""\documentclass[11pt,a4paper]{article}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}\usepackage{lmodern}
\usepackage[a4paper,margin=20mm,headheight=15pt]{geometry}
\usepackage{amsmath,graphicx,booktabs,array,float,setspace,xcolor,listings,microtype,caption,fancyhdr,titlesec}
\usepackage[hidelinks,breaklinks]{hyperref}\usepackage{xurl}
\definecolor{navy}{HTML}{162F47}\definecolor{pale}{HTML}{EEF3F3}
\setstretch{1.15}\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
\titleformat{\section}{\Large\bfseries\color{navy}}{\thesection}{.7em}{}
\titleformat{\subsection}{\large\bfseries\color{navy}}{\thesubsection}{.6em}{}
\captionsetup{font=small,labelfont=bf,skip=5pt}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\sffamily HouseLens 3 / Ames Housing}
\fancyhead[R]{\small\sffamily Historical USD}
\fancyfoot[C]{\small\thepage}
\setlength{\emergencystretch}{3em}
\lstdefinelanguage{JavaScript}{keywords={const,let,return,if,else,for},sensitive=true,morecomment=[l]{//},morestring=[b]',morestring=[b]"}
\lstset{basicstyle=\ttfamily\footnotesize,breaklines=true,columns=fullflexible,backgroundcolor=\color{pale},frame=single,rulecolor=\color{pale},xleftmargin=4pt,xrightmargin=4pt}
\hypersetup{pdftitle={HouseLens 3: Prices, Facts and Amenity
Comparisons},pdfauthor={HouseLens course project}}
\begin{document}
"""
(OUT / "report.tex").write_text(
    preamble + "\n\\clearpage\n".join(pages) + "\n\\end{document}\n"
)
annual.to_csv(ROOT / "data/processed/yearly_prices.csv", index_label="YearSold")
print(
    f"Generated {len(pages)} planned report pages from one Ridge model and"
    f" {len(f)} source sales"
)
