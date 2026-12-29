# Our World in Data

The original selection covered 137 topics from the [Our World in Data archive](https://github.com/owid/owid-datasets/tree/6155d4ca1ea14ef30e753010a25521eeb416e8a2). The [public snapshot](PUBLIC.md) keeps all 137 save identifiers. **29 now open interactive charts.** The other 108 lead to the archived tables. In a linked folder, open the CSV for the data and `datapackage.json` for the original producers, column definitions and source links.

The **Our World in Data** filter shows 12 charts and 108 external listings. Nine charts use specific rows and columns from the original archive. Three use the newer [OWID carbon dioxide dataset](https://github.com/owid/co2-data/tree/7c2082bcb5a4d340aa8b32a3374c68743848e2b0). The remaining 17 charts now appear under their respective producers. Search by topic to find every edition regardless of the source label.

## Follow a household through the Great Depression

Open **Categories → Indicators → Prices**. In **Food spending as a share of disposable income**, choose 1929 and **Compare from**, then move to 1933. The share rose from 23.4% to 25%. Compare this change with the BLS consumer price index. A larger food share can reflect falling income as well as changing prices. The ratio alone cannot tell us how much food families bought.

For a wider view, follow the **More datasets** links.

- [Factory working hours](https://github.com/owid/owid-datasets/tree/6155d4ca1ea14ef30e753010a25521eeb416e8a2/datasets/New%20estimates%20of%20hours%20of%20work%20per%20week%2C%201900-1957%20-%20Jones%20%281963%29) offers two estimates. Compare E. B. Jones with the Bureau of Labor Statistics for 1929 and 1933. Both refer to production workers. See [Jones, 1963](https://www.jstor.org/stable/1927922) for differences in measurement.
- [World exports](https://github.com/owid/owid-datasets/tree/6155d4ca1ea14ef30e753010a25521eeb416e8a2/datasets/Trade%20%E2%80%93%20Giovanni%20and%20Tena-Junguito%20%282016%29) uses 1913 as its base. Federico and Tena-Junguito measure the volume of goods exported at constant prices. The [grain price series](https://github.com/owid/owid-datasets/tree/6155d4ca1ea14ef30e753010a25521eeb416e8a2/datasets/Real%20Commodity%20Price%20Index%20since%201850%20-%20Jacks%20%282016%29) from David S. Jacks uses 1900 as its base. Compare changes within each series because the index levels have different meanings.

## How the chart sources changed

The [nine original selections](indicators.md#the-nine-archived-selections) include London smallpox deaths, Tokyo population, two US Census demographic series, US federal spending, food spending, crude oil production, accident deaths and world population. The other 20 charts use independent editions. Library keeps each edition separate because coverage, definitions and revised values can differ.

| Source shown on chart | Selected measure and coverage |
| --- | --- |
| Our World in Data | Global Carbon Budget 2026. US shares of annual and cumulative global emissions from 1800 to 2025 and net trade as a share of US emissions from 1990 to 2024. |
| CDC | US life expectancy by sex, 1900–2018. Reported measles cases, 1962–2024. Marriages per thousand people, 2000–2024. |
| NASA Ozone Watch | Largest daily Antarctic ozone hole area each year, 1996–2025. Coverage starts after the missing 1995 observation. |
| HUD | Sheltered and unsheltered US homelessness, 2007–2020. The 2021 unsheltered count was incomplete. |
| NIFC | Reported US wildfires, 1983–2025. |
| Census Bureau | US health insurance coverage under any plan, 2008–2019. Uses the American Community Survey before the gap in standard 2020 estimates. |
| Met Office | HadCRUT5 global temperature anomalies, 1850–2025, relative to 1961–1990. |
| FAOSTAT | Global wheat and palm oil yields from 1961 to 2024 and 2023 respectively. Undernourishment, 2000–2025. Forest area every five years, 2010–2025. |
| UN DESA | US population, 1950–2023, and world population growth, 1951–2023, from World Population Prospects 2024 estimates. Projections excluded. |
| World Bank | Income ceiling for low-income economies, fiscal years 1989–2027. Fiscal 2027 began in July 2026. |
| Federal Reserve Board | Quarterly shares of US household net worth held by the top 10% and 1%, third quarter 1989 through third quarter 2026. |
| UCDP | Battle deaths in civil conflicts, 1989–2025, from version 26.1 of the conflict-level dataset. |

Some measures deserve separate listings. The [average age at marriage](https://github.com/owid/owid-datasets/tree/6155d4ca1ea14ef30e753010a25521eeb416e8a2/datasets/Estimated%20average%20age%20at%20marriage%2C%20by%20gender%20%28UN%20and%20OECD%29) table stays linked. A separate Census Bureau chart measures the **median age at first marriage**.

## Rights and reproduction

[OWID’s policy](https://ourworldindata.org/how-to-use-our-world-in-data) licenses its own work under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Third-party sources retain their own terms. See the [chart notes](indicators.md) for the producers, exact editions, credit requirements and processing. The external listings in [owid.json](owid.json) contain descriptions and source information. They omit the underlying observations and calculated range summaries.

The [archive importer](owid_import.py) selects one place and up to four measures per ID. It chooses the longest uninterrupted sequence of common annual, five-year or ten-year observations, favoring the more recent sequence in a tie. It keeps up to the last 250 points. The source may itself include estimates.

To reproduce the snapshots from `app/`, follow the [indicator rebuild instructions](indicators.md#maintaining-the-snapshot) first. Then run `python3 datasets/owid_import.py`. Both importers verify the same [pinned archive](https://codeload.github.com/owid/owid-datasets/tar.gz/6155d4ca1ea14ef30e753010a25521eeb416e8a2), about 78 MB. Pass `--archive PATH_TO_TAR_GZ` to use a local copy. The [link filter](link_only.py) excludes IDs already in `indicators.json` and removes chart values from the remaining records. Review proposed changes under the [public snapshot policy](PUBLIC.md) before release.
