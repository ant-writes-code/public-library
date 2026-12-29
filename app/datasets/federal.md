# US economic charts

The library includes 164 interactive charts built from US government statistics. Open **Data credits** under a chart to see who published the figures. **Open dataset** takes you to the exact file used for the preview. **Provider catalog** leads to the agency, where newer releases may be available.

For a historical starting point, compare **US real GDP since 1929** with **US consumer prices from 1913 to 1945**. One chart tracks inflation-adjusted production. The other shows how the cost of an urban shopping basket changed. The default dates compare 1929 with 1933. **US industrial production from 1919 to 1951** compares July 1929 with July 1932.

## Sources and measurement

| Producer | Charts | What the figures measure |
| --- | ---: | --- |
| [Bureau of Economic Analysis](https://www.bea.gov/itable/national-gdp-and-personal-income) | 43 | 33 annual national accounts series, four quarterly GDP measures and six monthly income, saving and spending measures. |
| [Bureau of Labor Statistics](https://www.bls.gov/) | 36 | Two consumer price indexes, 24 average prices, five unemployment rates, labor force participation among women, federal payroll jobs and three productivity or labor cost measures. |
| [Census Bureau](https://www.census.gov/) | 77 | Ten housing starts series with HUD, 23 retail sales measures, five durable goods order series and 39 construction spending measures. |
| [Federal Reserve Board](https://www.federalreserve.gov/) | 6 | Four G.17 industrial production and capacity measures and two H.6 measures of the money supply. |
| [Office of Management and Budget](https://www.whitehouse.gov/omb/budget/historical-tables/) | 2 | Federal receipts and outlays from tables 2.1 and 3.1 of the FY 2027 budget, through fiscal year 2025. |

### Reading a chart

- Each preview shows one uninterrupted period. An observation always occupies one month, quarter or year. A gap ends the visible sequence. The October 2025 survey gap, for example, means the unemployment preview ends in September 2025.
- The historical consumer price and industrial production windows preserve the Great Depression and World War II. Elsewhere the importer selects the longest uninterrupted stretch, favoring the latest in a tie. When a monthly stretch exceeds the 400-point chart limit, it keeps the last 396 months, or 33 years. The date filters describe the period shown.
- BEA reports many dollar totals in millions. The importer divides those figures by 1,000 when the chart says billions. Chained 2017 dollars account for inflation. Quarterly growth rates are annualized. The quarterly GDP archive rounds to one decimal place.
- BLS average prices retain the unit for each item, such as dollars per dozen eggs. Payroll jobs are shown in thousands. The CPI uses the original 1982–84 base.
- A housing start counts a housing unit. A building with ten apartments contributes ten units. Housing starts and construction spending are annual rates. The Census construction worksheet uses zero for some unavailable breakdowns before 2002. The importer omits those placeholders and retains the separately rounded totals.
- The Board’s industrial production index uses 2022 as 100. Capacity utilization is a percentage. M1 gained savings deposits in May 2020, which explains the jump. M2 already included them.
- OMB charts include fiscal-year actuals. They exclude forecast years and the three-month transition period in 1976.

## Reuse and attribution

The reviewed inputs are public-domain US government statistics or independent extracts of those tables. The review covers these particular figures. An agency website may also contain third-party material with separate terms. The US public-domain basis is [17 USC § 105](https://www.law.cornell.edu/uscode/text/17/105) and the [definition of a US government work](https://www.law.cornell.edu/uscode/text/17/101).

- BEA’s [reproduction guidance](https://www.bea.gov/help/faq/145) permits reuse absent separate restrictions and asks for credit. The [archived provenance](https://github.com/datasets/us-gambling-spending/blob/0f89650632e54aa84cc019b4793abfc36c7e6f97/archive/PROVENANCE.md) identifies the November 25, 2026 release of the annual accounts.
- BLS asks for [credit](https://www.bls.gov/opub/copyright-information.htm). The charts include the [API notice](https://www.bls.gov/developers/termsOfService.htm). BLS.gov cannot vouch for the data or analyses derived from these data after the data have been retrieved from BLS.gov.
- Census Bureau and HUD figures come from their own statistical releases. The [Census worksheet archive](https://github.com/datasets/us-construction-spending/blob/09edb706cae04c42f77f13502fe170cfa9e9eac1/archive/PROVENANCE.md) documents the worksheet conversion. The Census Bureau has neither endorsed nor certified these independent charts.
- The [Board’s policy](https://www.federalreserve.gov/disclaimer.htm) permits redistribution of its information unless otherwise indicated and asks for attribution. See the [archived terms](https://github.com/datasets/us-industrial-production/blob/8dd83d4185a5c88ac5ac1931d6f26dd4752cfedc/archive/frb-website-policies.html#L1361). The policy applies to the Board’s own releases. Regional Reserve Banks have separate terms.
- The [White House copyright notice](https://www.whitehouse.gov/copyright/) covers government-produced budget materials. See the [archived notice](https://github.com/datasets/us-federal-outlays-by-function/blob/b9a25c0f73ae0f9a1d590bda7ec2ce14b0588971/archive/whitehouse-copyright.html#L892).
- DataHub’s [datasets archives](https://github.com/datasets) preserve the source files. The quarterly GDP and historical CPI packages also carry the [Open Data Commons Public Domain Dedication and License 1.0](https://opendatacommons.org/licenses/pddl/1-0/).

The original `fred-` save identifiers remain so existing bookmarks still resolve. The keys are the only carryover from the earlier catalog. The importer has no connection to FRED. It reads independent agency files, builds dates and chart values from those files and supplies original catalog text.

## Rebuilding the snapshot

Readers need only the library download. Maintainers can run these commands from the `app` directory with Python 3.

```sh
python3 datasets/federal_import.py
python3 -m unittest test_federal
```

The importer checks the SHA-256 of each of 18 inputs pinned by revision in [federal_import.py](federal_import.py). To work offline, use `--directory PATH` with those files stored as `PATH/<repository>/<path>`, for example `PATH/gdp-us/data/quarter.csv`. Use `--output FILE` to compare a rebuild without changing the checked-in JSON. The standard library build uses the checked-in snapshot and requires no network access for these charts.

A new release can change historical values, categories or index bases. Review the source, rights, units, changes, gaps and credit text when updating a pin. Follow the [public snapshot review](PUBLIC.md) before shipping revised charts.
