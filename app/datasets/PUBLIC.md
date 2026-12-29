# Public dataset snapshot

[Library](README.md) lets readers search **2,815 datasets** offline. The **416 interactive charts** include selected observations, a values table and credits. The other **2,399 listings** point to external sources. Select a listing for notes and access instructions. Opening the original source requires internet access.

A public website can host tables from many producers under different terms. Each reviewed chart covers a specific edition, selection and method. Before reusing a chart, read **Data credits**, preserve the source notices and license links, and identify any changes. The [project licenses](../../docs/LICENSE-CONTENT.md) do not extend to third-party data. The public-domain statements here concern US law.

## Where the 416 charts come from

| Snapshot | Charts | Source and review |
| --- | ---: | --- |
| [Maddison Project](history.md#maddison-project) | 170 | Jutta Bolt and Jan Luiten van Zanden, [Maddison Project Database 2023](https://doi.org/10.34894/INZBF2), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Preserve the underlying country citations when graphing these figures. |
| [US economic data](federal.md) | 164 | BEA, BLS, Census Bureau, Federal Reserve Board and OMB. The library uses independent copies of agency tables with edition-specific credits, units and date ranges. |
| [NOAA](geo.md#noaa) | 35 | Annual temperature and precipitation, plus monthly drought severity. Each chart identifies the selected period and source edition. |
| [Cross-topic indicators](indicators.md) | 33 | Nine selections from the OWID archive, 20 independently sourced replacements and four new charts. Terms vary by series. Examples include GCAT launch counts, NASA Ozone Watch statistics, FAO crops and the Met Office temperature record. |
| [Historical publications](historical.md) | 12 | Two Board tables on bank suspensions, two Census Bureau population comparisons, five USGS industrial series and three BEA national accounts charts. |
| [US Treasury](README.md#us-treasury) | 2 | Library calculated monthly averages from daily par yields and bill rates. |

Some charts use [US government works](https://www.copyright.gov/title17/92chap1.html#105). Others rely on specific licenses, including [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and the [Open Government Licence v3](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The [indicator notes](indicators.md) identify additional conditions, including those of FAO and the World Bank. A chart’s attribution covers the selected data only. Recheck other columns, later releases and third-party contributions separately.

## What stays at the source

- [NBER Macrohistory](history.md#nber) has 2,283 listings. The historical files combine government, private and scholarly sources. The review did not establish a redistribution grant for this collection. For bank suspensions, the library also offers independent annual charts from the 1937 *Federal Reserve Bulletin*. The monthly NBER listings stay separate.
- [Our World in Data](owid.md) has 108 external listings. These records direct readers to archived tables and the original producer notes. OWID’s own license leaves third-party rights with those producers.
- [IPUMS NHGIS](geo.md#ipums-nhgis) has seven linked census guides. The reviewed terms require permission to redistribute extracts. The library omits NHGIS values and calculated indexes. Two other comparisons now use a separate Census Bureau file.
- The [New York Fed](https://www.newyorkfed.org/markets/reference-rates/effr) has one external listing for the effective federal funds rate. The [Federal Reserve Board’s policy](https://www.federalreserve.gov/disclaimer.htm) covers the Board’s own material. Regional Reserve Banks have separate policies.

### What happened to the FRED listings?

The earlier catalog had 756 FRED listings. The review found no general permission to redistribute that bulk collection. Library retired 591 listings and retained 165 save identifiers. Of those, 164 now lead to independently sourced agency charts and one leads to the New York Fed. The updated dates, notes, units and values follow those sources. The public catalog contains no FRED data feed. A saved key such as `fred-gdpca` preserves the connection to an existing save. Follow the chart credit for the current source.

## Review a change before release

The checked-in JSON is sufficient for normal builds. The optional importers fetch archived material only when run explicitly. Keep working copies of source data and any account credentials outside the repository. Some live provider sites were unavailable during review. The source notes identify the archived evidence used. Check current terms before changing a selection.

1. Identify the producer, edition, columns, geographic scope, dates, units and rights for the proposed values. Record the evidence in the source notes. If the scope is unclear, keep an external listing without observations or calculated summaries. Use an original description.
2. Update the importer, credit notices and tests together. Recheck calculations against the underlying table. Review guide text, screenshots and examples for changed coverage. Preserve a save identifier only for a corresponding measure. Remove duplicate listings when replacing a link with a chart.
3. Keep this file in place. The portable build requires these notes. The [catalog](../dataset_catalog.py) always validates HTTPS destinations, regular dates, aligned finite series and unique identifiers. It rejects charts labeled NBER Macrohistory, FRED or IPUMS NHGIS. Every chart also requires credits and a matching entry in [reviewed.sha256](reviewed.sha256).
4. After reviewing the exact selection, use `chart_digest` on the dataset with any `HIGHLIGHTS` dates applied. Review the changed identifier and digest together. The digest covers the source, URLs, units, places, years, frequency, access note, methodology, credits and full chart, including selected dates. A matching hash confirms an unchanged selection. It cannot grant permission.
5. From `app/`, run `npm test`, `npm run test:browser` and `npm run release` as described in the [release guide](../../docs/releasing.md). The [packager](../tools/package_release.py) checks the actual HTML, including chart fingerprints in catalog records, the Home cache and collection entries, the complete set of reviewed chart IDs, the displayed chart count and the embedded notices. Rebuild the HTML after changing these notes because they are included in the download.
