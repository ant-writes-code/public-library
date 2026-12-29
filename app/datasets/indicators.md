# Charts you can explore offline

The [snapshot](indicators.json) includes 33 interactive charts. Try **The space race, year by year** and move to 1969. The Soviet Union attempted 82 orbital launches and the United States attempted 41. The count includes failed launches. A trip to the Moon and a satellite launch each count as one attempt.

Open **Data credits** on a chart to see who produced the data, what the library selected or calculated and the terms for that selection. **Open dataset** leads to the specific archived edition. The credit notices travel with the chart in the downloaded library. If you republish a chart, keep those notices, source links, license links and any additional terms, and identify your own changes. Check the original terms for any additional tables or columns you want to use.

## What changed

Nine previews use specific slices of the [Our World in Data archive](https://github.com/owid/owid-datasets/tree/6155d4ca1ea14ef30e753010a25521eeb416e8a2). Twenty more use independently selected editions or sources for existing measures. Their original `owid-` identifiers keep saves working. Four are new entries covering orbital launches, defense spending, annual unemployment and median age at first marriage. Each chart uses a single edition throughout its time span. Revisions and changes in method mean that two editions can disagree for the same year.

### The nine archived selections

[Our World in Data’s license notice](https://github.com/owid/owid-grapher/blob/19d8b34f4703a2126b0d4a400f6f1653b0eeec04/site/gdocs/components/LicenseSection.tsx#L29-L49) applies [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) to its own work. The source notes in each archive folder identify who produced the observations. The following limits apply in addition to the credit for the compilation.

| Chart | Underlying observations included |
| --- | --- |
| London smallpox deaths | W. Guy’s 1882 paper, 1701–1831. Public domain in the US. Sophie Ochmann compiled the series for Our World in Data. |
| Tokyo population | [UN World Urbanization Prospects 2018](https://github.com/owid/etl/blob/398ecd0ea2ddc2680cbd94550bd52b82ec82124a/snapshots/un/2024-01-17/urban_agglomerations_largest_cities.csv.dvc), 1950–2015 urban agglomeration estimates in millions, every five years. [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/). |
| US urban and rural population | Census Bureau, historical Table 4 and 2010 Census Table 4, 1790–2010. Definitions of urban places changed. |
| Adults living alone | Census Bureau AD-3, US adults aged 18 and over, 1967–2018. Canadian figures excluded. |
| US federal spending | Office of Management and Budget, FY 2017 historical tables. US fiscal years 1930–2015 as a share of GDP. |
| Food spending | [USDA Economic Research Service](https://github.com/owid/etl/blob/398ecd0ea2ddc2680cbd94550bd52b82ec82124a/snapshots/usda_ers/2025-03-26/food_expenditure_in_us_archive.xlsx.dvc), historical 1929–2014 shares of disposable income. Alcohol and tobacco excluded. |
| Crude oil production | Energy Information Administration MCRFPUS1, reported US production, 1910–2016. The model in the same file is excluded. |
| Accident deaths | CDC, Leading Causes of Death, 1926–1957. Total accidental deaths and the subset excluding road deaths. |
| World population | US Census Bureau International Database, 2017 edition, 1950–2017. |

The last seven selections use US federal statistics in the US public domain. See [17 USC §105](https://www.law.cornell.edu/uscode/text/17/105). A federal website can also contain outside contributions, which need their own review.

### Other editions and new charts

| Source | Selection and terms |
| --- | --- |
| [GCAT](https://github.com/datasets/orbital-launches/tree/f3adf103d358479c55eb39c6af5f41d5d6452fbb) | Jonathan C. McDowell, Orbital Launch Log, release 1.8.9. DataHub grouped launch attempts by state and year. Soviet Union and US, 1957–1991. CC BY 4.0. |
| OMB, BLS, HUD, Census Bureau, NIFC, NASA and CDC | Ten US federal series in the US public domain. These include fiscal-year defense outlays, annual unemployment and one-night counts of homelessness. Health insurance uses American Community Survey table HIC-4. CDC supplies its own life expectancy, measles and marriage statistics. Agency notices appear in the respective chart credits. |
| [Federal Reserve Board](https://github.com/datasets/us-wealth-distribution/tree/a4b2d2beb977307e432cfaedefb358523957af04) | Distributional Financial Accounts, 1989 Q3–2026 Q3. The library sums quarter-end net worth shares from the Board’s five household groups to get the top 1% and 10%. [Board public domain policy](https://www.federalreserve.gov/disclaimer.htm). |
| [Uppsala Conflict Data Program](https://github.com/datasets/battle-deaths/tree/e4410f66a6bbb6de01c19bd6400c0145683ad383) | Battle-Related Deaths Dataset v26.1, conflict level. The library sums best estimates for intrastate and internationalized intrastate conflicts. CC BY 4.0. Cite the version and [Davies, Pettersson and Öberg (2026)](https://doi.org/10.1093/jopres/xjag046). |
| [Global Carbon Project](https://github.com/owid/etl/blob/398ecd0ea2ddc2680cbd94550bd52b82ec82124a/snapshots/gcp/2026-11-10/global_carbon_budget_national_emissions.xlsx.dvc) and [Our World in Data](https://github.com/owid/co2-data/tree/7c2082bcb5a4d340aa8b32a3374c68743848e2b0) | Global Carbon Budget 2026. US annual and cumulative shares of global CO₂ emissions and net trade as a share of domestic emissions. Land-use changes excluded. Both sources use CC BY 4.0 for these series. |
| [Met Office](https://github.com/datasets/global-temp/tree/c1f9b2a1d1f1d6ad5bf63f56ad88caace5d13c9f) | HadCRUT.5.2.0.0 annual global anomalies relative to 1961–1990. The archive retains the legacy key `GCAG`. Preserve the British Crown Copyright acknowledgment in the chart. Open Government Licence v3 and DataHub package CC BY 4.0. |
| FAO | World wheat and palm oil yields, undernourishment and forest area. CC BY 4.0 with [database terms](https://www.fao.org/contact-us/terms/db-terms-of-use/en/). No commercial promotion, implied endorsement or misrepresentation. Each chart names the edition and archive retrieval date. |
| [UN DESA](https://population.un.org/wpp/) | World Population Prospects 2024, Online Edition. US population and annual percentage change in the world population, computed from successive July 1 estimates. The last estimate is 2023. CC BY 3.0 IGO. |
| [World Bank](https://datacatalog.worldbank.org/search/dataset/0037712) | The maximum gross national income per person for a low-income economy. Fiscal years 1989–2027, based on income from two calendar years earlier. CC BY 4.0 plus [dataset terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets), including credit requirements for sublicenses. |

## Maintaining the snapshot

Readers need only the downloaded library. From `app/`, maintainers can run `python3 -m unittest test_indicators` offline. The optional rebuild command is `python3 datasets/indicator_import.py`. It downloads the pinned OWID archive and 21 pinned CSVs, checks their SHA-256 digests, then writes only `datasets/indicators.json`.

For a fully offline rebuild, pass `--archive /path/to/owid.tar.gz --directory /path/to/csv-folder`. The folder must contain each CSV under its original filename. The [importer](indicator_import.py) lists each repository, revision, path and checksum in `SNAPSHOTS`. [owid_import.py](owid_import.py) supplies the archive URL and checksum.

Before changing any input, check that its terms cover the exact edition, columns, geography and processing. Review the credits and any affected guides, test the values and coverage, and follow the [public chart review](PUBLIC.md) before rebuilding the library. A checksum confirms the chosen file still matches. It cannot establish reuse rights.
