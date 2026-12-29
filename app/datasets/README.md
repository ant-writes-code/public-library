# Datasets in Library

**Explore 416 interactive charts offline and find 2,399 more datasets at their sources.** The [public snapshot](PUBLIC.md) includes 2,815 listings across 23 source labels. You can search all of them without a connection. You need internet access to open a publisher’s site or an archived file.

## Start with a question

- **Who launched more rockets in 1969?** Search for **The space race** and open the GCAT chart. Move the slider to 1969. The two lines count Soviet and US launch attempts, including failures. Which country was ahead three years earlier?
- **How did the Great Depression change a household budget?** Search **Great Depression** under **All formats**. Choose **View all** for datasets and then **Interactive charts**. Compare the share of income spent on food with consumer prices and economic output. A family can spend a larger share of its income on food even as prices fall. Try the films, books and recordings alongside the statistics.
- **How dry was the Dust Bowl?** Search **Oklahoma rainfall 1936** for annual precipitation and **Oklahoma Panhandle** for monthly drought severity. The [geographic notes](geo.md) explain why the two measures differ and how to investigate census changes in nearby counties.

## Find and compare datasets

1. Choose **Datasets**. **Overview** separates chart cards from compact links. Select **Interactive charts** to see only charts or **More datasets** to browse the external listings. When only links match, you can open them directly from the results.
2. Narrow the results by source, category, geography, frequency or year. The year filter uses the listed coverage. A source can have gaps. For five-year and decennial series, the filter uses the selected observation years.
3. Move the slider, hover with a mouse or focus the slider and use the arrow keys. **Explore chart** opens the selected date in a larger view. **View values** shows the numbers behind the graph. **Data credits** identifies the source and the library’s changes.
4. Choose **Compare from** at a starting date, then move to another date. **Clear comparison** lets you select a new starting point. The chart reports percentage changes from positive values and absolute differences from zero or negative values.
5. For a compact listing, select its title for notes or **Open** to go directly to the source. In the detail view, **Open dataset** leads to the publisher, data explorer or archived file. Look for **Related series** to compare historical versions. You can save a listing alongside a book or film.

In **Categories → Indicators**, each of 11 questions brings together three datasets. Try **Interest rates** in 2008. **Jump charts to** sets each chart to its first observation in a shared year. Then move the sliders independently. Check the units and dates before comparing monthly, quarterly and annual measures.

## Source directory

The counts below use the source names shown in the filters. A single chart can compare several series. For an archived compilation, check the individual credits to identify the original producers.

| Source | Charts | External listings | Examples and notes |
| --- | ---: | ---: | --- |
| [Maddison Project](history.md#maddison-project) | 170 | 0 | GDP per person and recovery from the 1929 crash |
| [Census Bureau](federal.md) | 81 | 0 | Housing and retail sales, [state populations](historical.md) and [health coverage](indicators.md) |
| [BEA](federal.md) | 46 | 0 | GDP, personal income and [historical national accounts](historical.md) |
| [BLS](federal.md) | 37 | 0 | Prices, jobs and [annual unemployment](indicators.md) |
| [NOAA](geo.md#noaa) | 35 | 0 | Temperature, precipitation and drought |
| [Our World in Data](owid.md) | 12 | 108 | Food spending, urbanization, carbon emissions and health |
| [Federal Reserve Board](federal.md) | 9 | 0 | Industrial production, [bank suspensions](historical.md) and [household wealth](indicators.md) |
| [USGS](historical.md) | 5 | 0 | Steel, iron ore, pig iron, copper and lead |
| [FAOSTAT](indicators.md) | 4 | 0 | Crop yields, undernourishment and forest area |
| [OMB](federal.md) | 3 | 0 | Federal receipts, outlays and [national defense](indicators.md) |
| [CDC](indicators.md) | 3 | 0 | Life expectancy, measles and marriage rates |
| [UN DESA](indicators.md) | 2 | 0 | US population and world population growth |
| [US Treasury](#us-treasury) | 2 | 0 | Monthly comparisons of short- and long-term yields |
| [NASA Ozone Watch](indicators.md) | 1 | 0 | Annual maximum area of the Antarctic ozone hole |
| [HUD](indicators.md) | 1 | 0 | Sheltered and unsheltered homelessness |
| [NIFC](indicators.md) | 1 | 0 | Wildfire counts |
| [Met Office](indicators.md) | 1 | 0 | Global surface temperature relative to 1961–1990 |
| [GCAT](indicators.md) | 1 | 0 | US and Soviet orbital launch attempts |
| [World Bank](indicators.md) | 1 | 0 | Low-income classification threshold |
| [UCDP](indicators.md) | 1 | 0 | Battle deaths in civil conflicts |
| [NBER Macrohistory](history.md#nber) | 0 | 2,283 | Historical unemployment, industrial output and stock prices |
| [IPUMS NHGIS](geo.md#ipums-nhgis) | 0 | 7 | Census comparisons, including Dust Bowl counties |
| [New York Fed](https://www.newyorkfed.org/markets/reference-rates/effr) | 0 | 1 | Effective federal funds rate |

## US Treasury

The US Department of the Treasury, Office of Debt Management, publishes daily annualized yields. The two charts highlight December 2008. They answer different questions.

- **US Treasury yields over three months, two years and ten years** uses the [Daily Treasury Par Yield Curve Rates](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve) from 1995 through 2025. The three maturities are points on a fitted curve. Short-term yields can rise above long-term yields. This is called an inversion. [Archived table and source notes](https://github.com/datasets/us-treasury-yield-curve/tree/0c1d8f4c3a5b4047835c639fd45bb4812958361e).
- **Short-term US Treasury bill yields** uses the [Daily Treasury Bill Rates](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_bill_rates) from 2002 through 2025. It shows coupon-equivalent secondary-market yields on recently auctioned four-, thirteen- and twenty-six-week bills. [Archived table and source notes](https://github.com/datasets/us-treasury-bill-rates/tree/192d778694a9c24b0b444c95c00f2a12b7d4006f).

These Treasury observations are [US government works](https://www.copyright.gov/title17/92chap1.html#105) in the US public domain. DataHub archived the tables in December 2026. Library averaged the available daily quotes separately for each maturity and month, then rounded to three decimal places. Missing quotes are omitted, including three short-term quotes in December 2008. Each monthly average requires at least 12 observations. The percentages remain annual yields.

The optional [Treasury importer](treasury_import.py) checks both file hashes and rejects duplicate dates. Run `python3 datasets/treasury_import.py` from `app/`. To use local copies, append a directory containing `us-treasury-yield-curve/us-treasury-yield-curve.csv` and `us-treasury-bill-rates/daily.csv`.

## How search and updates work

[Topic rules](../dataset_catalog.py) combine dates, measures and geography. For example, a Dust Bowl search can surface rainfall on the Great Plains in the 1930s. An unemployment chart starting in 1948 cannot show the Great Depression. Topic matches suggest comparisons. A shared trend alone cannot establish a cause.

The downloaded library contains the selected values and credits. Automatic book and film checks leave these datasets unchanged. The original providers can revise their figures or change their access terms. See the [public snapshot review](PUBLIC.md) for how to verify, update and rebuild a chart.
