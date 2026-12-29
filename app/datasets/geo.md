# Climate and census data

The [public snapshot](PUBLIC.md) includes 35 NOAA climate charts, two Census Bureau charts and seven guides to IPUMS NHGIS tables for these comparisons. NOAA and Census Bureau charts work offline. To investigate a county, housing or education question, open a guide and follow its link to the NHGIS data finder.

## A closer look at the Dust Bowl

- **Rainfall on the Southern Great Plains** compares Oklahoma, Kansas and Texas from 1920 through 1945. Oklahoma averaged 22.77 inches of precipitation across the state in 1936, including the water equivalent of snow.
- **Drought severity in the Oklahoma Panhandle and Kansas** compares two smaller areas. In August 1934, the Palmer index for the Oklahoma Panhandle was −5.79. Values of −4 or lower indicate extreme drought. This index uses a water balance model and captures more than rainfall alone.
- **Population change in Dust Bowl counties** guides you to census figures for three groups of counties. Compare their populations in 1930 and 1940 using the method below. Births, deaths and migration all affect the counts. These figures alone cannot explain why people moved or where they went.

The first comparison uses whole states, the second uses climate divisions and the third uses counties. Their boundaries and observation dates differ.

## NOAA

[Climate at a Glance](https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/) provides national, state and climate division views. Seventeen annual charts show total precipitation in inches. Another 17 show calendar-year mean temperatures in degrees Fahrenheit. Each chart compares up to four states or shows the contiguous United States. Most series span 1895–2025. Alaska begins in 1925 and Hawaii in 1991. The Southern Great Plains charts focus on 1920–1945.

The [precipitation](https://github.com/datasets/us-precipitation/tree/4b8f0af2329eaab12bec227aa2d3294541c3e001) and [temperature](https://github.com/datasets/us-temperature/tree/fc2f1c45af1b841bbe5fee780628277a3b4c63d5) archives preserve NOAA files from December 18, 2026. Library joins the normalized annual files by state and year. The archives’ `sources.json` files identify the NOAA endpoint for each series. For a multistate comparison, **Open dataset** leads to the first state.

The 35th chart uses the [February 2017 nClimDiv snapshot](https://github.com/lawinslow/nclimdivr/blob/677c09425ff83c7d96e8da85fc46bb507dbaa81e/inst/extdata/climdiv-pdsidv-v1.0.0-20170206). It shows monthly Palmer Drought Severity Index observations for 1925–1945. The selected climate divisions are 3401 in Oklahoma and 1407 in Kansas.

Credit NOAA National Centers for Environmental Information and R. S. Vose et al. (2014), [NOAA Monthly U.S. Climate Divisional Database, nClimDiv](https://doi.org/10.7289/V5M32STR). These federal observations are public domain in the US. The [archived NOAA metadata](https://github.com/datasets/us-precipitation/blob/4b8f0af2329eaab12bec227aa2d3294541c3e001/archive/ncei-nclimdiv-metadata.html#L457-L468) describes citation and use conditions. Each chart credits the selected period and source edition, checked December 29, 2026. NOAA may revise figures and supplies no warranty.

## Census Bureau

Two state comparisons use the **Resident Population** field in the [2020 Census apportionment file](https://www2.census.gov/programs-surveys/decennial/2020/data/apportionment/apportionment.csv). Each state starts at 100. For example, an index of 150 means the state’s resident population grew by half since its first displayed census.

- **Population growth on the Pacific Coast, 1910–1930** compares California, Oregon and Washington. The file begins in 1910, which determines the baseline.
- **The postwar population boom in the Sun Belt** compares Arizona, Florida and Texas with New York from 1940 to 2010, using 1940 as the baseline.

These charts keep the old `nhgis-western` and `nhgis-sun-belt` save identifiers. Library calculated both indexes from Census Bureau figures. See the [source checks and method](historical.md#residents-of-seven-states) for the two matching copies of the Census file.

## IPUMS NHGIS

[IPUMS NHGIS time series tables](https://www.nhgis.org/time-series-tables) provide census statistics for multiple dates. Use the [NHGIS data finder](https://data2.nhgis.org/main) and register for free to request an extract. The seven descriptions in [references.json](references.json) give suggested years and places. These are instructions for exploring the tables at the provider.

The reviewed version 13.0 terms in the [state codebook](https://github.com/pprat2000/American-Society-Visualization/blob/c884ec52135115da62163bf7fbff698ca7a56148/flaskDirectory/Dataset/nhgis0002_ts_nominal_state_codebook.txt#L3344-L3369) and [county codebook](https://github.com/pprat2000/American-Society-Visualization/blob/c884ec52135115da62163bf7fbff698ca7a56148/flaskDirectory/Dataset/nhgis0002_ts_nominal_county_codebook.txt#L3347-L3372) require permission for redistribution in Library. The public edition omits extracts, observations, indexes and percentages from NHGIS. Check current terms before sharing an extract or calculations. The nominal tables use each census year’s boundaries.

| Question | Suggested calculation using the NHGIS table |
| --- | --- |
| How did Dust Bowl counties change? | Sum A00 within each group, divide by its 1930 sum and multiply by 100. The groups are Beaver, Cimarron and Texas in Oklahoma, Morton, Seward and Stevens in Kansas, and Dallam, Hansford and Sherman in Texas. |
| How did the early Atlantic coast grow? | Divide each state’s A00 count by its 1790 count and multiply by 100. Boundaries and enumeration practices changed. |
| What share lived in urban places? | Divide urban residents by the sum of urban and rural residents in A57. |
| What share was born abroad? | Divide foreign-born residents by the sum of foreign-born and native residents in AT5. |
| How much housing was occupied? | Divide households in AR5 by housing units in A41. |
| How many women participated in the labor force? | Divide women in the labor force by all women aged 16 and older in BS4. |
| What share of adults completed college? | In BX3, divide adults who completed at least four college years or held a bachelor’s degree or higher by adults aged 25 and older. The definition changed between 1980 and 1990. |

Credit IPUMS NHGIS, University of Minnesota, [www.nhgis.org](https://www.nhgis.org). Steven Manson, Jonathan Schroeder, David Van Riper and Steven Ruggles (2018), [IPUMS National Historical Geographic Information System, Version 13.0](https://doi.org/10.18128/D050.V13.0), Minneapolis, University of Minnesota.

## Rebuilding

From `app/`, run `python3 datasets/geo_import.py` for the NOAA charts. The [importer](geo_import.py) reads three pinned archives, checks alignment and featured observations and writes `datasets/geo.json`. It does not access NHGIS. The [historical importer](historical_import.py) builds the Census charts separately. Maintainers edit the seven external guides in `references.json` by hand. Follow the [public review steps](PUBLIC.md) before releasing changes.
