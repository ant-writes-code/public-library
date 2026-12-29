"""Build federal.json from pinned, independent US agency releases and extracts."""
import argparse
import csv
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
from urllib.request import urlopen


# GitHub datasets organization. Each entry fixes the revision, path and SHA-256.
INPUTS = {
    "cpi-us": (
        "5caf900305202cb7592011331d6cefe84a0b195a", "data/cpiai.csv",
        "de4082fe05e31e4b37cbda1c23ac923f1001ad27a06e85ed99506da7d1cc48bb"),
    "gdp-us": (
        "b8a6f50fa7aa3c5e1c39e11ba9ec10f98d464bf2", "data/quarter.csv",
        "29ce4e04c8853dfce03cb541f281c51d858b4d0ba841ed751b8999a3c699cd9c"),
    "us-average-prices": (
        "4adff1c145893b7c06185c7027ed8e166a52f95d", "data/us-average-prices.csv",
        "fc98b1c74c6dc0d3bbebde7431d3d809feb2fff71551613edee47fc678ed2747"),
    "us-construction-spending": (
        "09edb706cae04c42f77f13502fe170cfa9e9eac1", "archive/totsatime.csv.gz",
        "77c8ef44038e13c8409cf8b823650ff5e18836e4f2a26f48f8605cba68ca787f"),
    "us-consumer-prices-by-category": (
        "dddc35833d49663640f5f452000e6801d9e850db", "data/monthly.csv",
        "723a7526ae2922db1a356e19d99d87040df7983a327de95cb26889358df3a45b"),
    "us-durable-goods-orders": (
        "3a4224e8ca02850d9314e8eff9dba8c21fe11784", "data/by-group.csv",
        "54265695ac84ec42c4455cde7eafd587069aa733d278a2f4b85bad7f5317a3c5"),
    "us-federal-employment": (
        "f2209a8426f7a890a1c819deebebfa75dae4f735", "data/federal-employment.csv",
        "6ffc30c54f26a7a061f9f4ef1120dda50cbbf2c19a9baa5be2031b1d39a698de"),
    "us-federal-outlays-by-function": (
        "b9a25c0f73ae0f9a1d590bda7ec2ce14b0588971", "data/outlays-by-superfunction.csv",
        "405e5a9c3b67f2544e36ea8dc22bcf60fba1dd9668cc5a40aab71f7f0291a320"),
    "us-federal-receipts": (
        "c2d67c8e2bd493b93644897de6593cf6527ae071", "data/receipts.csv",
        "4a96f37e45ac31f83d5c0fea61ca4a5aa26c104b55aa8b307665f523cfca9716"),
    "us-gambling-spending": (
        "0f89650632e54aa84cc019b4793abfc36c7e6f97", "archive/NipaDataA.txt",
        "ee5f1db60c96fa17784a6efe7c728f57a993187318b2989bea2fd296fd7f5b3c"),
    "us-housing-starts": (
        "bfef2813b530f7a2a0b731025546bd18958e8db4", "data/monthly-sa.csv",
        "22e38b58fcee138238ac272480ddc4bcd78c7a91e9626c49a07bdf44bf8d48f3"),
    "us-industrial-production": (
        "8dd83d4185a5c88ac5ac1931d6f26dd4752cfedc", "data/us-industrial-production.csv",
        "ac0fceb69169e9c044c4a36e94d4668f4cd979551995ae74524b6a3a621e1021"),
    "us-labor-force-participation": (
        "c5bde3d07dd3d4d48df61a26159704d7f5036cd4", "data/participation-rate.csv",
        "14f7b846ee4ee8674981ad347e919bf478ddd20a73368203c211be93e98c9776"),
    "us-money-supply": (
        "52e2510b38c7ad54707b80f54034736712b21587", "data/us-money-supply.csv",
        "f20459d6d9c556c328cc0ce6345f0ce7a63b6d2c7691e8c055f53b7c654caf8b"),
    "us-personal-saving-rate": (
        "a04091be8e7c6082360457756240e664658d5fb3", "data/us-personal-saving-rate.csv",
        "0ceb77a06381b8e8c2d0379e96bc66917ab0449264c43b62f608097acbd829e3"),
    "us-productivity": (
        "4c25fc16e7bbe8e71a60f00be03f78cfeb5e5ea6", "data/productivity.csv",
        "6fcdbc4125426f1d0c4df45c2897e675820c188843d8efdae750df5495a44dc6"),
    "us-retail-sales": (
        "2073a4a67760352b95b52d2b9d441cd7ea4d6541", "data/retail-sales.csv",
        "d9df5c09e39da2badf4955c46c17a9e29d728f63b4ff483a0789f324f8c718fa"),
    "us-unemployment-by-race": (
        "d8fb453152b80b8b35def4fa2f5f145f5d6e5386", "data/monthly.csv",
        "45a071f5fbec78a0bd5cd004bd2b63214dace25a843905c979497a8692c0cd10"),
}

BLS = "BLS"
BEA = "BEA"
CENSUS = "Census Bureau"
BOARD = "Federal Reserve Board"
OMB = "OMB"
PRODUCERS = {
    BLS: "US Bureau of Labor Statistics",
    BEA: "US Bureau of Economic Analysis",
    CENSUS: "US Census Bureau",
    BOARD: "Board of Governors of the Federal Reserve System",
    OMB: "US Office of Management and Budget",
}
BLS_NOTICE = ("BLS.gov cannot vouch for the data or analyses derived from these data "
              "after the data have been retrieved from BLS.gov.")
NIPA = "https://www.bea.gov/itable/national-gdp-and-personal-income"
MILLIONS = "Millions of dollars"
BILLIONS = "Billions of dollars"
REAL = "Billions of chained 2017 dollars"
INDEX = "Index, 2017 = 100"
PERCENT = "Percent"
ANNUAL_RATE = "Seasonally adjusted at an annual rate."
# Stable save keys are independent of the source codes and chart labels.
HIGHLIGHTS = {
    "gdpca": (5, "1929", "1933"),
    "cpiaucns": (6, "1929-01", "1933-01"),
    "indpro": (7, "1929-07", "1932-07"),
    "unrate": (8, "2020-02", "2020-04"),
    "houst": (11, "2006-01", "2009-04"),
    "gdpc1": (14, "2019 Q4", "2020 Q2"),
}


def contents(repo, directory):
    revision, path, digest = INPUTS[repo]
    if directory is None:
        url = f"https://raw.githubusercontent.com/datasets/{repo}/{revision}/{path}"
        with urlopen(url, timeout=60) as response:
            raw = response.read()
    else:
        raw = (directory / repo / path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unexpected file content in {repo}/{path}")
    if path.endswith(".gz"):
        raw = gzip.decompress(raw)
    encoding = "cp1252" if path.endswith(".txt") else "utf-8-sig"
    return io.StringIO(raw.decode(encoding), newline="")


def rows(repo, directory=None):
    return csv.DictReader(contents(repo, directory))


def period(label, frequency):
    if frequency == "Annual" and re.fullmatch(r"[0-9]{4}", label):
        return int(label)
    if frequency == "Monthly" and re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", label):
        return int(label[:4]) * 12 + int(label[-2:])
    if frequency == "Quarterly" and re.fullmatch(r"[0-9]{4} Q[1-4]", label):
        return int(label[:4]) * 4 + int(label[-1])
    raise ValueError(f"Invalid {frequency} label {label}")


def excerpt(points, frequency):
    """Pick one uninterrupted run. Never interpolate gaps or compress the time axis."""
    runs = [[]]
    previous = None
    for label, value in sorted(points):
        current = period(label, frequency)
        if current == previous or not math.isfinite(value):
            raise ValueError(f"Duplicate date or invalid value at {label}")
        if previous is not None and current != previous + 1:
            runs.append([])
        runs[-1].append((label, value))
        previous = current
    # Prefer the latest in a tie. Retain full years' worth of months when trimming.
    best = max(reversed(runs), key=len)
    if len(best) < 2:
        raise ValueError("No consecutive observations")
    if len(best) > 400:
        best = best[-396:] if frequency == "Monthly" else best[-400:]
    return best, len(runs) > 1


def record(repo, source, release, key, title, description, unit, points, note, topics,
           *, landing, frequency="Monthly", name="United States", region=None):
    data, gaps = excerpt(points, frequency)
    labels = [p[0] for p in data]
    chart = dict(labels=labels, series=[dict(name=name, values=[p[1] for p in data])])
    start, end = int(labels[0][:4]), int(labels[-1][:4])
    revision, path, _ = INPUTS[repo]
    author = PRODUCERS[source]
    if repo == "us-housing-starts":
        author += " and US Department of Housing and Urban Development"
    credits = [f"{author}. {release}.", f"Archived by DataHub in datasets/{repo}, revision {revision[:12]}."]
    if source == CENSUS:
        credits.append("This independent chart carries no Census Bureau endorsement or certification.")
    if source == BLS:
        credits.append(BLS_NOTICE)
    if repo in {"gdp-us", "cpi-us"}:
        credits.append("The archive carries the Open Data Commons Public Domain Dedication and License 1.0.")
    if gaps:
        note += " Missing periods separate the available data. This chart shows one uninterrupted span."
    categories = ["Economics", "History" if start < 1946 else "Business"]
    filetype = "CSV"
    if path.endswith(".gz"):
        filetype = "compressed CSV (.gz)"
    elif path.endswith(".txt"):
        filetype = "comma-separated text file"

    row = dict(
        id="fred-" + key, title=title, author=author, source=source, description=description,
        categories=categories, subjects=topics.split("|"), places=["United States"] + ([region] if region else []),
        start=start, end=end, unit=unit, frequency=frequency, note=note, chart=chart, credits=credits,
        url=f"https://github.com/datasets/{repo}/blob/{revision}/{path}", landing=landing,
        access=f"Download the {filetype} from the linked GitHub archive. Agency data may have been revised since this snapshot.",
    )
    if key in HIGHLIGHTS:
        row["priority"], base, focus = HIGHLIGHTS[key]
        chart.update(baseline=labels.index(base), focus=labels.index(focus))
    return row


def monthly(data, field, *, date="month", divisor=1, **filters):
    for r in data:
        if r[field] and all(r[k] == v for k, v in filters.items()):
            yield r[date][:7], float(r[field]) / divisor


# Save key, BEA series register code, display unit, editorial title and interpretation.
ANNUAL = [
    ("gdpca", "A191RX", REAL, "US real GDP since 1929",
     "How far did the economy shrink in the Great Depression? Compare the value of US output in 1929 and 1933 after removing the effect of changing prices."),
    ("gdpa", "A191RC", BILLIONS, "US nominal GDP by year",
     "Measure the value of final goods and services made in the US at the prices paid each year. Inflation can raise GDP even if output stays flat."),
    ("a191rl1a225nbea", "A191RL", "Annual percent change", "US economic growth by year",
     "Find years when real GDP fell below the previous year’s level. A negative rate indicates a decline in inflation-adjusted output."),
    ("a191rd3a086nbea", "A191RD", INDEX, "US GDP price deflator",
     "This broad price index covers final output produced in the US, including investments and exports. Imports fall outside its scope."),
    ("expgsca", "A020RX", REAL, "US exports after inflation",
     "Compare the volume of goods and services the US sells abroad across periods with very different price levels."),
    ("impgsca", "A021RX", REAL, "US imports after inflation",
     "Follow the volume of goods and services Americans purchase abroad after accounting for changes in prices."),
    ("expgsa", "B020RC", BILLIONS, "Value of US exports",
     "Measure goods and services sold abroad at each year’s prices. Changes can reflect prices, quantities or both."),
    ("impgsa", "B021RC", BILLIONS, "Value of US imports",
     "Track purchases from abroad in current dollars. A rise in import prices can raise this total without an increase in quantities."),
    ("b021re1a156nbea", "B021RE", PERCENT, "US imports as a share of GDP",
     "How large are purchases of foreign goods and services compared with the value of the economy’s domestic output?"),
    ("a019re1a156nbea", "A019RE", PERCENT, "US trade balance as a share of GDP",
     "Exports minus imports gives the trade balance. Values below zero mark years when imports exceeded exports."),
    ("b235rc1a027nbea", "B235RC", BILLIONS, "US customs duties on imports",
     "Follow federal receipts from customs and other import duties. Collections depend on trade volumes as well as tariff rates."),
    ("fctax", "B075RC", BILLIONS, "Federal taxes on corporate income",
     "Track taxes owed to the federal government by corporations and other enterprises in the national income accounts."),
    ("trp6001a027nbea", "TRP600", BILLIONS, "Federal spending on nutrition assistance",
     "Follow benefits under the Supplemental Nutrition Assistance Program, formerly known as food stamps. Total payments depend on enrollment and benefit levels."),
    ("a3274c0a144nbea", "A3274C", MILLIONS, "After-tax corporate profits from the rest of the world",
     "Explore the international component of corporate profits in US accounts. These figures exclude inventory valuation and capital consumption adjustments."),
    ("w270re1a156nbea", "W270RE", PERCENT, "Wages paid to people as a share of US income",
     "Compare wage and salary payments to individuals with gross domestic income. Employer contributions to benefits appear elsewhere in the accounts."),
    ("a445re1a156nbea", "A445RE", PERCENT, "Corporate profits as a share of US income",
     "How much gross domestic income went to domestic corporate profits? The measure adjusts for changes in inventory values and the cost of replacing capital."),
    ("ba06rc1a027nbea", "BA06RC", BILLIONS, "US wages and salaries in the labor statistics accounts",
     "Start with the Bureau of Labor Statistics wage total used by BEA to reconcile payroll records with the national income accounts."),
    ("a229rc0a052nbea", "A229RC", "Dollars per person", "After-tax income per person in the US",
     "Divide disposable personal income by population to compare average income after personal taxes across years."),
    ("a229rx0a048nbea", "A229RX", "Chained 2017 dollars per person", "Annual purchasing power of US after-tax income",
     "See how much income remained per person after personal taxes, with price changes taken out. This is an average across the population."),
    ("a939rc0a052nbea", "A939RC", "Dollars per person", "US nominal GDP per person",
     "Dividing the value of US production by population helps separate changes in the size of the economy from population growth."),
    ("a792rc0a052nbea", "A792RC", "Dollars per person", "US personal income per person",
     "This average includes earnings, income from assets and transfer payments before personal taxes."),
    ("a071rc1a027nbea", "A071RC", BILLIONS, "US personal saving by year",
     "See how much disposable personal income remained after consumer spending, interest payments and transfers."),
    ("a072rc1a156nbea", "A072RC", PERCENT, "US personal saving rate by year",
     "For each dollar of disposable personal income, what share did Americans save? Explore the annual rate through economic booms and recessions."),
    ("pceca", "DPCERC", BILLIONS, "Annual US personal consumption spending",
     "Add up spending on goods and services bought by households or on their behalf, valued at each year’s prices."),
    ("pcecca", "DPCERX", REAL, "US consumer spending after inflation",
     "How much did Americans consume each year? The chained measure adjusts for changing prices and spending patterns."),
    ("dphcrc1a027nbea", "DPHCRC", BILLIONS, "Household consumption in the US",
     "Examine the household part of personal consumption expenditures separately from the spending of nonprofits serving households."),
    ("dcafrc1a027nbea", "DCAFRC", BILLIONS, "What Americans spend on clothing and footwear",
     "Follow the dollars spent each year on clothing, shoes and related services. The total reflects both prices and the amount purchased."),
    ("dpetrc1a027nbea", "DPETRC", BILLIONS, "What Americans spend on pets",
     "Track spending on pets, pet products and related services. Population growth and rising prices can both increase the national total."),
    ("dgamrc1a027nbea", "DGAMRC", BILLIONS, "US consumer spending on gambling",
     "Explore the cost of gambling services in household budgets. Winnings offset wagers when measuring this spending."),
    ("dpcerg3a086nbea", "DPCERG", INDEX, "US personal consumption price index",
     "The PCE index tracks prices across the mix of goods and services purchased by or for households."),
    ("dpccrg3a086nbea", "DPCCRG", INDEX, "US core consumption price index",
     "Remove food and energy from the PCE basket to follow the level of other consumer prices over time."),
    ("dpccrv1a225nbea", "DPCCRV", "Annual percent change", "US core PCE inflation by year",
     "Measure how fast prices changed from one year to the next for consumer purchases excluding food and energy."),
    ("dtenrg3a086nbea", "DTENRG", INDEX, "US rent prices in the consumption accounts",
     "See how prices changed for tenants renting nonfarm housing. The index tracks the cost of rental services."),
]


def national_accounts(directory):
    repo = "us-gambling-spending"
    values = {code: [] for _, code, *_ in ANNUAL}
    for r in rows(repo, directory):
        code = r["%SeriesCode"]
        if code in values:
            values[code].append((r["Period"], float(r["Value"].replace(",", ""))))
    for key, code, unit, title, description in ANNUAL:
        note = f"BEA national income accounts, series {code}, November 25, 2026 release."
        divisor = 1000 if unit in (BILLIONS, REAL) else 1
        if divisor == 1000:
            note += " Amounts converted from millions to billions."
        topics = ["National accounts", code]
        if code.startswith("A191") or code == "A939RC":
            topics.extend(["GDP", "Gross domestic product", "Economic growth", "Recession", "Recovery"])
        if code in {"A020RX", "A021RX", "B020RC", "B021RC", "B021RE", "A019RE", "B235RC"}:
            topics.extend(["International trade", "Foreign trade", "Tariffs" if code == "B235RC" else "Trade"])
        if code.startswith("D"):
            topics.extend(["Consumer spending", "Personal consumption expenditures", "PCE"])
        if unit == INDEX or code == "DPCCRV":
            topics.extend(["Prices", "Inflation"])
        if code == "TRP600":
            topics.extend(["SNAP", "Food stamps", "Poverty"])
        points = [(y, v / divisor) for y, v in values[code]]
        yield record(repo, BEA, f"National Income and Product Accounts, {code}", key, title,
                     description, unit, points, note, "|".join(topics), frequency="Annual", landing=NIPA)

    repo = "gdp-us"
    data = list(rows(repo, directory))
    for key, code, field, title in [
        ("gdpc1", "A191RX", "level-chained", "US real GDP by quarter"),
        ("gdp", "A191RC", "level-current", "US nominal GDP by quarter"),
        ("a191rl1q225sbea", "A191RL", "change-chained", "Quarterly growth in US real GDP"),
        ("a191rp1q027sbea", "A191RP", "change-current", "Quarterly growth in US nominal GDP"),
    ]:
        points = []
        for r in data:
            if not re.fullmatch(r"[0-9]{4}-(01|04|07|10)-01", r["date"]):
                raise ValueError(f"Invalid quarter {r['date']}")
            if r[field]:
                label = r["date"][:4] + " Q" + str(int(r["date"][5:7]) // 3 + 1)
                points.append((label, float(r[field])))
        real = field.endswith("chained")
        if field.startswith("change"):
            unit = "Annualized percent change"
            description = "What would a quarter’s growth rate mean if it lasted a year?"
        else:
            unit = REAL if real else BILLIONS
            description = "Compare the pace of production across quarters from the postwar economy to the pandemic."
        description += (" These figures adjust for inflation." if real else " These figures include price changes.")
        yield record(repo, BEA, f"National Income and Product Accounts, {code}", key, title, description,
                     unit, points, f"{ANNUAL_RATE} The archive rounds this series to one decimal place.",
                     "GDP|Gross domestic product|Economic growth|Recession|Business cycles|" + code,
                     frequency="Quarterly", landing=NIPA)

    repo = "us-personal-saving-rate"
    data = list(rows(repo, directory))
    for key, code, field, unit, title, description in [
        ("pi", "A065RC", "personal_income", BILLIONS, "US personal income by month",
         "Track income from work, ownership of assets and government benefits before personal taxes."),
        ("pce", "DPCERC", "consumption", BILLIONS, "US consumer spending by month",
         "Follow the pace of spending by and for households, including health care paid for on their behalf."),
        ("pmsave", "A071RC", "personal_saving", BILLIONS, "US personal saving by month",
         "Follow the gap between disposable personal income and personal outlays as households weather downturns."),
        ("dspi", "A067RC", "disposable_income", BILLIONS, "US disposable personal income",
         "How much personal income remains after taxes? Track the total available for spending and saving."),
        ("psavert", "A072RC", "saving_rate", PERCENT, "US personal saving rate by month",
         "The share of disposable income saved can climb when spending suddenly drops, as it did in early 2020."),
        ("a229rx0", "A229RX", "real_disposable_income_per_person", "Chained 2017 dollars per person",
         "Monthly purchasing power of US after-tax income",
         "Compare the pace of disposable income per person across months after accounting for inflation."),
    ]:
        note = "Seasonally adjusted." if unit == PERCENT else ANNUAL_RATE
        if unit == BILLIONS:
            note += " Converted from millions to billions."
        yield record(repo, BEA, f"National Income and Product Accounts, table 2.6, {code}, December 2026",
                     key, title, description, unit, monthly(data, field, divisor=1000 if unit == BILLIONS else 1),
                     note, "Personal consumption expenditures|PCE" if key == "pce" else "Household budgets|Income|Saving",
                     landing=NIPA)


def labor(directory):
    def series(repo, code, survey, *args, **kwargs):
        return record(repo, BLS, f"{survey}, {code}", *args,
                      landing="https://data.bls.gov/timeseries/" + code, **kwargs)

    repo = "cpi-us"
    points = [(r["Date"][:7], float(r["Index"])) for r in rows(repo, directory)
              if "1913-01" <= r["Date"][:7] <= "1945-12"]
    yield series(repo, "CUUR0000SA0", "Consumer Price Index", "cpiaucns",
                 "US consumer prices from 1913 to 1945",
                 "Follow the price of a typical urban shopping basket through two world wars and the Great Depression.",
                 "Index, 1982–84 = 100", points,
                 "All items for urban consumers, US city average. Compare the same month across years because the index retains seasonal swings.",
                 "CPI|Consumer price index|Inflation|Deflation|Cost of living|Purchasing power", name="CPI-U")
    repo = "us-consumer-prices-by-category"
    yield series(repo, "CUUR0000SEHA", "Consumer Price Index", "cuur0000seha",
                 "US rent prices for primary residences",
                 "This index follows rent paid by urban tenants. It excludes the imputed rent of owner-occupied homes.",
                 "Index, 1982–84 = 100", monthly(rows(repo, directory), "source_index", date="date", series_id="CUUR0000SEHA"),
                 "US city average, without seasonal adjustment. The chart uses the original BLS index.",
                 "Housing|Rent|CPI|Consumer price index|Inflation|Cost of living", name="Rent index")

    repo = "us-unemployment-by-race"
    data = list(rows(repo, directory))
    for key, code, field, title, population in [
        ("unrate", "LNS14000000", "total", "US unemployment rate", "people age 16 and older"),
        ("lns14000003", "LNS14000003", "white", "Unemployment among White Americans", "White people age 16 and older"),
        ("lns14000006", "LNS14000006", "black", "Unemployment among Black Americans", "Black people age 16 and older"),
        ("lns14000009", "LNS14000009", "hispanic", "Unemployment among Hispanic Americans", "Hispanic people of any race age 16 and older"),
        ("lns14000031", "LNS14000031", "black_men_20_and_over", "Unemployment among Black men age 20 and older", "Black men age 20 and older"),
    ]:
        note = "Seasonally adjusted. Unemployment includes people out of work who are looking for a job and people on temporary layoff. October 2025 had no survey."
        if key != "unrate":
            note += " Hispanic origin can overlap with race. The race categories changed in 2003."
        yield series(repo, code, "Current Population Survey", key, title,
                     f"Among {population} in the labor force, what share were unemployed? Compare the recessions of 2008 and 2020.",
                     PERCENT, monthly(data, field), note, "Unemployment rate|Jobs|Labor force|Employment|Recession")

    repo = "us-labor-force-participation"
    yield series(repo, "LNS11300002", "Current Population Survey", "lns11300002",
                 "Women’s participation in the US labor force",
                 "What share of women age 16 and over are working or counted as unemployed?",
                 PERCENT, monthly(rows(repo, directory), "participation_rate", series_id="LNS11300002"),
                 "Seasonally adjusted. The denominator is the civilian population of women outside institutions.",
                 "Labor market|Employment|Women’s work|Jobs")
    repo = "us-federal-employment"
    yield series(repo, "CES9091000001", "Current Employment Statistics", "ces9091000001",
                 "US federal civilian payrolls", "Follow federal jobs, including the Postal Service. Temporary hiring for the census leaves a visible mark.",
                 "Thousands of jobs", monthly(rows(repo, directory), "federal", date="date", divisor=1000),
                 "Seasonally adjusted payroll jobs divided by 1,000. Excludes the armed forces and some intelligence agencies. Recent months are provisional.",
                 "Employment|Government jobs|Public sector|Labor market")

    repo = "us-productivity"
    data = list(rows(repo, directory))
    for key, code, field, title, description in [
        ("ophnfb", "PRS85006093", "output_per_hour", "US labor productivity outside farming",
         "Compare real business output per hour worked across decades of changes in technology and organization."),
        ("comprnfb", "PRS85006153", "real_hourly_compensation", "US hourly compensation after inflation",
         "Track the purchasing power of wages and benefits earned per hour of work."),
        ("ulcnfb", "PRS85006113", "unit_labor_costs", "US labor costs per unit of output",
         "How much does it cost to produce a unit of output? Labor costs per unit rise when hourly compensation grows faster than productivity."),
    ]:
        yield series(repo, code, "Productivity and Costs", key, title, description, INDEX,
                     [(r["quarter"].replace("-", " "), float(r[field])) for r in data],
                     "Seasonally adjusted nonfarm business sector. Excludes farms, government, households and nonprofits.",
                     "Labor productivity|Compensation|Wages|Business", frequency="Quarterly")

    repo = "us-average-prices"
    data = list(rows(repo, directory))
    for code, item, unit in [
        ("701111", "all-purpose white flour", "pound"),
        ("701312", "long-grain white rice", "pound"),
        ("702111", "white bread", "pound"),
        ("703112", "ground beef", "pound"),
        ("704111", "sliced bacon", "pound"),
        ("706111", "whole fresh chicken", "pound"),
        ("708111", "large Grade A eggs", "dozen"),
        ("709112", "whole milk", "gallon"),
        ("710212", "cheddar cheese", "pound"),
        ("711211", "bananas", "pound"),
        ("712112", "white potatoes", "pound"),
        ("712311", "field-grown tomatoes", "pound"),
        ("713111", "frozen orange juice concentrate", "16 ounces"),
        ("715211", "white sugar", "pound"),
        ("717311", "ground coffee", "pound"),
        ("718311", "potato chips", "16 ounces"),
        ("FC3101", "uncooked beef steaks", "pound"),
        ("FF1101", "boneless chicken breast", "pound"),
        ("FL2101", "romaine lettuce", "pound"),
        ("FN1101", "soft drinks", "2 liters"),
        ("FS1101", "butter in sticks", "pound"),
        ("72610", "electricity", "kilowatt-hour"),
        ("74714", "regular unleaded gasoline", "gallon"),
        ("7471A", "gasoline across all grades", "gallon"),
    ]:
        group = "Energy" if code.startswith(("72", "74")) else "Groceries|Food prices"
        yield series(repo, "APU0000" + code, "Average Price Data", "apu0000" + code.lower(),
                     f"US price of {item}", f"Compare what people paid for {item} in US cities over time. Local prices vary around this average.",
                     "Dollars per " + unit, monthly(data, "price", date="date", item_code=code),
                     "Current dollars, without seasonal adjustment. The mix of brands and stores in the sample can change.",
                     "Prices|Cost of living|Inflation|" + group, name="Average price")


def board(directory):
    repo = "us-industrial-production"
    data = list(rows(repo, directory))
    for key, code, field, title, description in [
        ("indpro", "IP.B50001.S", "industrial_production", "US industrial production from 1919 to 1951",
         "Follow output at factories, mines and utilities through the Great Depression and the surge in wartime production."),
        ("ipmansics", "IP.B00004.S", "manufacturing_production", "Industrial production in US manufacturing",
         "See how factory output changed during the financial crisis and the pandemic. This series uses the older industry classification."),
        ("tcu", "CAPUTL.B50001.S", "capacity_utilization", "How much US industrial capacity is in use?",
         "Compare current production with the amount that factories, mines and utilities could sustain over time."),
        ("cumfns", "CAPUTL.B00004.S", "manufacturing_capacity_utilization", "US manufacturing capacity in use",
         "Follow the share of sustainable factory output that manufacturers actually produced."),
    ]:
        output = code.startswith("IP.")
        points = monthly(data, field)
        if key == "indpro":
            points = [(d, v) for d, v in points if "1919-01" <= d <= "1951-12"]
        note = "Seasonally adjusted. "
        note += ("The average level of production in 2022 equals 100." if output else
                 "The denominator is estimated sustainable production at full capacity.")
        yield record(repo, BOARD, f"G.17 Industrial Production and Capacity Utilization, {code}, December 16, 2026",
                     key, title, description, "Index, 2022 = 100" if output else PERCENT, points, note,
                     "Manufacturing|Industrial production|Business cycles|Recession|Recovery" if output else
                     "Industry|Capacity utilization|Manufacturing",
                     landing="https://www.federalreserve.gov/releases/g17/current/default.htm")

    repo = "us-money-supply"
    data = list(rows(repo, directory))
    for key, field, description in [
        ("m1sl", "m1", "M1 measures money readily available for transactions. A major change in the accounts included in M1 explains the jump in 2020."),
        ("m2sl", "m2", "M2 combines liquid money with savings, small time deposits and retail money market funds. Follow its rapid expansion in 2020."),
    ]:
        yield record(repo, BOARD, "H.6 Money Stock Measures, December 2026", key,
                     "US money supply measured by " + field.upper(), description, BILLIONS, monthly(data, field),
                     "Seasonally adjusted. Savings deposits entered M1 in May 2020, breaking comparability with earlier M1. M2 already included those deposits.",
                     "Money supply|Banking|Monetary policy", landing="https://www.federalreserve.gov/releases/h6/",
                     name=field.upper())


def census(directory):
    repo = "us-housing-starts"
    data = list(rows(repo, directory))
    for key, field, region in [
        ("houst", "total", None), ("houst1f", "one_unit", None), ("houst5f", "five_plus_units", None),
        ("houstne1f", "northeast_one_unit", "Northeast"), ("housts1f", "south_one_unit", "South"),
        ("houstw1f", "west_one_unit", "West"), ("houstmw", "midwest_total", "Midwest"),
        ("houstne", "northeast_total", "Northeast"), ("housts", "south_total", "South"),
        ("houstw", "west_total", "West"),
    ]:
        kind = "Single-family housing starts" if field.endswith("one_unit") else "Housing starts"
        if field == "five_plus_units":
            kind = "Housing starts in buildings with at least five units"
        title = kind + " in the " + (region or "US")
        yield record(repo, CENSUS, "Survey of Construction, New Residential Construction", key, title,
                     "How quickly did builders start work on privately owned homes? Compare the building boom before 2008 with the years that followed.",
                     "Thousands of units per year", monthly(data, field),
                     f"{ANNUAL_RATE} Each apartment counts as one housing unit. Starts measure the beginning of construction.",
                     "Housing starts|Construction|Real estate|Housing market|Homes",
                     landing="https://www.census.gov/construction/nrc/index.html", region=region,
                     name=region or "United States")

    repo = "us-retail-sales"
    data = list(rows(repo, directory))
    for key, field, kind in [
        ("44000uss", "retail-sales-total", "all retailers"),
        ("4400auss", "retail-sales-total-excl-motor-vehicle-and-parts-dealers", "retailers excluding vehicle and parts dealers"),
        ("44x72uss", "retail-and-food-services-sales-total", "retailers and food services"),
        ("44w72uss", "retail-sales-and-food-services-excl-motor-vehicle-and-parts-and-gasoline-stations",
         "retail and food services excluding auto dealers, parts and gasoline stations"),
        ("44111usn", "44111", "new car dealers"), ("44112usn", "44112", "used car dealers"),
        ("4413uss", "4413", "auto parts and tire stores"), ("442usn", "442", "furniture and home furnishing stores"),
        ("4441uss", "4441", "building material suppliers"), ("444uss", "444", "home and garden suppliers"),
        ("44511usn", "44511", "supermarkets and other grocers excluding convenience stores"),
        ("4451uss", "4451", "grocery stores"), ("4453usn", "4453", "beer, wine and liquor stores"),
        ("445uss", "445", "food and beverage stores"), ("4482usn", "4482", "shoe stores"),
        ("44831uss", "44831", "jewelry stores"), ("448usn", "448", "clothing and accessory stores"),
        ("45111usn", "45111", "sporting goods stores"), ("45112usn", "45112", "hobby, toy and game stores"),
        ("451211usn", "451211", "bookstores"), ("4541uss", "4541", "online and mail-order stores"),
        ("7225usn", "7225", "restaurants and other eating places"),
        ("722uss", "722", "food services and drinking places"),
    ]:
        adjusted = key.endswith("uss")
        note = ("Adjusted for season, holidays and trading days." if adjusted else
                "Unadjusted monthly figures retain seasonal patterns. Compare the same month across years.")
        if field == "4541":
            note += " This category excludes online sales by retailers classified in other industries."
        survey = "Monthly Retail Trade Survey" + (", NAICS " + field if field.isdigit() else "")
        points = monthly(data, "sales_usd_m", series=field, seasonally_adjusted="yes" if adjusted else "no")
        yield record(repo, CENSUS, survey, "mrtssm" + key, "US sales at " + kind,
                     f"Follow monthly receipts at {kind}. Sales can rise when prices go up even if customers buy the same amount.",
                     MILLIONS, points, note + " Figures are in current dollars. The latest estimates can change.",
                     "Retail sales|Shopping|Consumer spending|Business", landing="https://www.census.gov/retail/index.html")

    repo = "us-durable-goods-orders"
    data = list(rows(repo, directory))
    for key, group, code, category in [
        ("dgorder", "All durable goods", "MDM", "durable goods"),
        ("adxtno", "Durable goods except transport equipment", "DXT", "durable goods excluding transport equipment"),
        ("a33sno", "Machinery", "33S", "machinery"),
        ("a34sno", "Computers and electronics", "34S", "computers and electronics"),
        ("neworder", "Business equipment (capital goods except defence and aircraft)", "NXA", "nondefense capital goods excluding aircraft"),
    ]:
        yield record(repo, CENSUS, f"Manufacturers’ Shipments, Inventories and Orders, M3 group {code}",
                     key, "New US factory orders for " + category,
                     "Buyers at home and abroad place orders with US manufacturers. Cancellations reduce the value of new orders.",
                     MILLIONS, monthly(data, "new_orders", group=group),
                     "Seasonally adjusted current dollars. New orders exclude semiconductors. November 2026 is an advance estimate.",
                     "Manufacturing|Durable goods|Business demand|Industry", landing="https://www.census.gov/manufacturing/m3/")


# The Census workbook uses separate headings for all, private and public projects.
CONSTRUCTION = {
    "tlamuscons": "Total Amusement and recreation", "tlcomcons": "Total Commercial",
    "tlcmucons": "Total Communication", "tlcadcons": "Total Conservation and development",
    "tleducons": "Total Educational", "tlhlthcons": "Total Health care",
    "tlhwycons": "Total Highway and street", "tllodgcons": "Total Lodging",
    "tlmfgcons": "Total Manufacturing", "tlnrescons": "Total Nonresidential",
    "tlofcons": "Total Office", "tlpwrcons": "Total Power", "tlpscons": "Total Public safety",
    "tlrelcons": "Total Religious", "tlrescons": "Total Residential",
    "tlswdcons": "Total Sewage and waste disposal", "ttlcons": "Total Construction",
    "tltranscons": "Total Transportation", "tlwscons": "Total Water supply",
    "prcomcons": "Private Commercial", "prcmucons": "Private Communication",
    "prhlthcons": "Private Health care", "plodgcons": "Private Lodging",
    "prmfgcons": "Private Manufacturing", "pnrescons": "Private Nonresidential",
    "profcons": "Private Office", "prpwrcons": "Private Power", "prrescons": "Private Residential",
    "tlprvcons": "Total Private Construction", "pbcomcons": "Public Commercial",
    "pbeducons": "Public Education", "pbhwycons": "Public Highway and street",
    "pbnrescons": "Public Nonresidential", "pbpwrcons": "Public Power",
    "pbrescons": "Public Residential", "pbswgcons": "Public Sewage and waste disposal",
    "tlpblcons": "Total Public Construction", "pbtranscons": "Public Transportation",
    "pbwscons": "Public Water supply",
}


def construction(directory):
    repo = "us-construction-spending"
    data = list(csv.reader(contents(repo, directory)))
    headings = [re.sub(r"\d$", "", h.replace("_x000D_", "").replace("\n", " ")).strip() for h in data[3]]
    months = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    values = []
    for row in data[4:]:
        match = re.fullmatch(r"([A-Z][a-z]{2})-(\d{2})[pr]?", row[0]) if row else None
        if match:
            year = int(match[2])
            year += 1900 if year >= 90 else 2000
            values.append((f"{year}-{months.index(match[1]) + 1:02d}", row))
    for key, heading in CONSTRUCTION.items():
        col = headings.index(heading)
        # The source uses zero as a missing-value placeholder for some pre-2002 categories.
        points = [(d, float(r[col])) for d, r in values if r[col] and (d >= "2002-01" or float(r[col]) != 0)]
        label = heading.removeprefix("Total ").lower()
        if label.endswith("construction"):
            title = "US spending on " + label
        else:
            title = "US construction spending on " + label.replace("educational", "education") + " projects"
        yield record(repo, CENSUS, f"Construction Spending, {heading}, December 1, 2026",
                     key, title, "Measure the value of construction work completed during the month, including work on projects already underway.",
                     "Millions of dollars per year", points,
                     f"{ANNUAL_RATE} Current dollars. The newest estimate is preliminary. Early missing values shown as zeros in the source are omitted.",
                     "Construction spending|Investment|Infrastructure", landing="https://www.census.gov/construction/c30/c30index.html")


def budget(directory):
    for repo, key, table, field, title, description in [
        ("us-federal-receipts", "fyfr", "2.1", "total", "US federal revenue by fiscal year",
         "Track money collected by the federal government from taxes, social insurance contributions and other sources."),
        ("us-federal-outlays-by-function", "fyonet", "3.1", "outlays_million_usd", "US federal spending by fiscal year",
         "See how total federal outlays changed from World War II through the pandemic, before adjusting for inflation."),
    ]:
        points = []
        for r in rows(repo, directory):
            if key == "fyfr":
                include = r["estimate"] == "no" and r["fiscal_year"].isdigit()
            else:
                include = r["status"] == "actual" and r["period"] == "FY" and r["superfunction"] == "Total, federal outlays"
            if include:
                points.append((r["fiscal_year"], float(r[field])))
        yield record(repo, OMB, f"FY 2027 Budget, Historical Tables, table {table}", key, title, description,
                     MILLIONS, points, "Fiscal-year actuals in current dollars. The series excludes estimates and the 1976 transition quarter. Fiscal years have ended in September since 1977.",
                     "Public finance|Federal budget|Government spending|Taxes", frequency="Annual",
                     landing="https://www.whitehouse.gov/omb/budget/historical-tables/")


def build(directory=None):
    records = [item for provider in (national_accounts, labor, board, census, construction, budget)
               for item in provider(directory)]
    if len(records) != 164 or len({r["id"] for r in records}) != len(records):
        raise ValueError("Expected 164 distinct series")
    return sorted(records, key=lambda r: (r.get("priority", 100), r["title"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, help="Local input tree, with one directory per archive")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("federal.json"))
    args = parser.parse_args()
    snapshots = build(args.directory)
    args.output.write_text(json.dumps(snapshots, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n",
                           encoding="utf-8")
    print(f"Wrote {len(snapshots)} charts to {args.output}")
