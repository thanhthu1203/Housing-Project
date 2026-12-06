# Data provenance and licence

Accepted full data source: CRAN `AmesHousing` 0.0.4, object `ames_raw`.

- Package page: https://cran.r-project.org/package=AmesHousing
- Exact downloaded source: https://cran.r-project.org/src/contrib/AmesHousing_0.0.4.tar.gz
- Retrieved: 2026-12-04 UTC (2026-12-05 in Vietnam); exact timestamp in `data/raw/manifest.json`.
- Export: `data/raw/AmesHousing.csv`, 2,930 rows, 82 original columns.
- Raw object: `data/raw/ames_raw.rda`; source archive and original DESCRIPTION and dictionary retained.
- Licence: GPL-2, explicitly declared by the source package, which describes and distributes both raw and processed data. The source DESCRIPTION and full GPL version 2 text are included. Licence URL: https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt . Its URL was unavailable during retrieval; the standard system copy of GPL-2 is included and hashed.
- CRAN page and source DESCRIPTION were checked before delivery. This project uses the package's raw table rather than the 1,460-row Kaggle competition subset.
- CSV was exported with pyreadr, preserving all 82 original column names. `prepare.py` normalises names such as `Gr Liv Area` to `GrLivArea` without adding external data.
- SHA-256 checksums of all raw files are in `data/raw/manifest.json`; preparation verifies them before processing. Regenerating source from CRAN requires network access and `pyreadr`; normal regeneration uses the included CSV.

Original study: De Cock, D. (2011). Ames, Iowa: Alternative to the Boston Housing data as an end of semester regression project. Journal of Statistics Education, 19(3). https://jse.amstat.org/v19n3/decock.pdf . The paper is cited, not redistributed. Attribution: Dean De Cock for the underlying Ames study; Max Kuhn and contributors for the AmesHousing package (see retained DESCRIPTION).

## Coverage and meaning

Ames, Iowa, United States; residential sales during 2006-2010. Prices are historical USD, not inflation-adjusted. OverallQual measures material and finish quality from 1 to 10; it does not measure percentage completion. BedroomAbvGr counts bedrooms above ground; TotRmsAbvGrd counts above-ground rooms excluding bathrooms. Neighborhood is a category, not a geographic coordinate or distance.

No current Vietnam transactions are provided. The app has no current listing feed or new-property appraisal service. Neighbourhood differences may reflect omitted socio-economic characteristics.

## Software attribution

D3 v7.9.0 is bundled locally from https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js . Its ISC licence is retained in `dist/vendor/D3-LICENSE`. D3 documentation: https://d3js.org . Original project code is distributed under GPL-2; third-party licences and source notices remain in place. Exact Python versions are in `requirements.txt` and `docs/environment.json`.
