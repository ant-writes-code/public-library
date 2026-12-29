"""Rebuild the reviewed public charts. No refresh runs when readers open the library."""
import argparse
import csv
from hashlib import sha256
import io
import json
from math import isfinite
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import owid_import
else:
    import owid_import

# Immutable revisions, CSV paths and SHA-256 digests. Each table has its own
# selection and terms below. A new revision requires another rights review.
SNAPSHOTS = {
    "orbital-launches": (
        "datasets/orbital-launches", "f3adf103d358479c55eb39c6af5f41d5d6452fbb",
        "data/orbital-launches-by-state.csv", "2f458cffe0c11b812af624d91ced43aaf76d035e83abbd6432845d58f09c8c19",
    ),
    "us-federal-outlays-by-function": (
        "datasets/us-federal-outlays-by-function", "b9a25c0f73ae0f9a1d590bda7ec2ce14b0588971",
        "data/outlays-by-superfunction.csv", "405e5a9c3b67f2544e36ea8dc22bcf60fba1dd9668cc5a40aab71f7f0291a320",
    ),
    "employment-us": (
        "datasets/employment-us", "88b359912f8b3df6fa09d924d9b6b5a7013202a6",
        "data/aat1.csv", "33f6a6cd08c36da15896fb76ca60a59df1b8393b8e5df5a7188abf7ed8010dad",
    ),
    "us-historical-mortality": (
        "datasets/us-historical-mortality", "54e6fa6539b6d03d7f377b7afdd8f7a33fb988a8",
        "data/death-rates-life-expectancy.csv", "f04c42b26214f459bc1ae601335c8ce08556d226ffb5a51e08d17d79657420de",
    ),
    "us-measles-cases": (
        "datasets/us-measles-cases", "baa602989b3dcfbe7e46fa3bc4b188cff91c9c5c",
        "data/annual-cases.csv", "75d44798aa9a54884c5334be5346674071adeeb26a8d31f6dd099bc0b95120ce",
    ),
    "antarctic-ozone-hole": (
        "datasets/antarctic-ozone-hole", "cb8caeb14dd1a1a6d98de9b708035f32e5f5a65d",
        "data/ozone-hole.csv", "efb1c5cb77870eb5b3868ced359ca7355e1799594fcb42b80f371576643f0769",
    ),
    "us-homelessness": (
        "datasets/us-homelessness", "590507253227822044cd85732a6713a5052ee31d",
        "data/national-trend.csv", "1c029dac7b59682f8856c9ec4940f6822380bc9f483421ea0626fc2b14dffe2f",
    ),
    "us-wildfires": (
        "datasets/us-wildfires", "dd7f22b9c334b761fd8f2a7ec697dce60868e6fc",
        "data/us-wildfires.csv", "ffc38128c51146b76bf069aca0434f38261e59480b87e84d83374e13fb9f3787",
    ),
    "us-health-insurance-coverage": (
        "datasets/us-health-insurance-coverage", "d693014792c617033fd4d432b1fcc4b73b9c6d45",
        "data/coverage.csv", "0584f473dfcbccfc3f1c89104a2b8c4ef613d60c90d6bd95e557c30c445592b8",
    ),
    "us-marriage-divorce-rates": (
        "datasets/us-marriage-divorce-rates", "b09bbf4a4ad604887c1b393e70ba03cb6279c96d",
        "data/us-marriage-divorce-national.csv", "15f44ac0777fd4e256d25d44cad237c7bf839f336e8ac513f3f41a148cd309de",
    ),
    "us-age-at-first-marriage": (
        "datasets/us-age-at-first-marriage", "fbd4bed61c2c4be48d34fb67f50b299422084a84",
        "data/median-age-first-marriage.csv", "23715f699cef2a57492710cc8f053dcfc2a3d074fa61af1d20402abd9cf8f105",
    ),
    "co2-data": (
        "owid/co2-data", "7c2082bcb5a4d340aa8b32a3374c68743848e2b0",
        "owid-co2-data.csv", "300fb68fe6b0d514ed7f5cf773df77d7e24a495438d84b76e2f39eba1584a0f7",
    ),
    "wheat-production": (
        "datasets/wheat-production", "b7f9e1c69c6fede55f64fc21b67a31215a18dacb",
        "data/world.csv", "e7b49249de26bb4a219fef6c25587967fcb2d35114bb81222c83ab73c31f3cd2",
    ),
    "palm-oil-production": (
        "datasets/palm-oil-production", "2c38a0aa2866832babb4a3ae500db665b42b4523",
        "data/regions.csv", "f20e220e21c3627ee774935401a1ef28d266d46fb27e95e2c5b40750b6d40cc3",
    ),
    "undernourishment": (
        "datasets/undernourishment", "b493fa1397e4886c3d314c6b839afc61392083ea",
        "data/undernourishment-regions.csv", "97e7372dbc4c6fcc9dc7e78dccee7e164ce364e982e65ab13867997b13b84a1c",
    ),
    "global-temp": (
        "datasets/global-temp", "c1f9b2a1d1f1d6ad5bf63f56ad88caace5d13c9f",
        "data/annual.csv", "46fc6fb42aaba874d41530d9fd976ca48af28ef8a070e08d5c3a5602648bf456",
    ),
    "world-population-prospects": (
        "datasets/world-population-prospects", "fa90dc98bf2a8f253d2a3249b4c9e349d09d4b0e",
        "data/population-indicators.csv", "f71ad6e84f14f0f86df4acd88942ab6476bb63bcdf3c61c4c5efd73c2b455d14",
    ),
    "world-bank-income-groups": (
        "datasets/world-bank-income-groups", "95ee8c1fa59c977e1c6debe43f2cf769191a7c36",
        "data/thresholds.csv", "ff49dc9e191700d15dae105bb506965431ddc728a72f0cca95a3b06b2941f783",
    ),
    "forest-area": (
        "datasets/forest-area", "d95ea7d6060a2898b7ea607103d1e0584b822576",
        "data/forest-area-regions.csv", "1c7d00d0b98185b17f93ee922dcc72f7902d01bf1ebff7cf9866daa2dfd507ce",
    ),
    "us-wealth-distribution": (
        "datasets/us-wealth-distribution", "a4b2d2beb977307e432cfaedefb358523957af04",
        "data/wealth-shares-by-group.csv", "cc05b75a5b19d1528c99bff32439c8e93f255101fe6f771697a0b50d994a8363",
    ),
    "battle-deaths": (
        "datasets/battle-deaths", "e4410f66a6bbb6de01c19bd6400c0145683ad383",
        "data/state-based-conflicts.csv", "b603be36ebf3e3de4ebde5ec60fbc6d2db4a73c7e05b0095c1509ceb53117854",
    ),
}

BY = "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/"
IGO = "CC BY 3.0 IGO https://creativecommons.org/licenses/by/3.0/igo/"
US_PD = "US federal data are public domain in the United States."
CDC_NOTE = ("Source material is available free from CDC. This independent selection and the links do not imply "
            "endorsement by CDC, ATSDR, HHS or the US government.")
FAO_TERMS = ("FAO database terms apply. Do not promote a commercial enterprise or product with the data, "
             "suggest FAO endorsement or misrepresent the data. "
             "https://www.fao.org/contact-us/terms/db-terms-of-use/en/")
US, WORLD = "United States", "World"

# Only these slices of the OWID archive are cleared for this snapshot. Check
# the series as well as the IDs. Several files mix unrelated rights holders.
# Place, first and last year, step, selected lines, source, description, caveat.
ARCHIVED = {
    1874: ("United Kingdom", 1701, 1831, 1, ["Smallpox"],
           "W. Guy (1882), Two Hundred and Fifty Years of Small Pox in London. Public domain in the US. "
           "Compiled by Sophie Ochmann for Our World in Data.",
           "How often did London face a major smallpox outbreak? Follow the peaks in annual deaths "
           "through the 1700s and into the early years of vaccination.",
           "These are London death counts. Population size and the reach of local records changed over time."),
    2898: ("Tokyo", 1950, 2015, 5, ["Population"],
           "© United Nations, Department of Economic and Social Affairs, Population Division. "
           "World Urbanization Prospects, 2018 Revision. Tokyo urban agglomeration estimates in millions. "
           "https://population.un.org/wup/ " + IGO,
           "Greater Tokyo more than tripled in population between 1950 and 2015. When did growth slow?",
           "The UN measures the urban area beyond the central city. This selection excludes projections."),
    2822: (US, 1790, 2010, 10, ["Urban", "Rural"],
           "US Census Bureau, historical population Table 4 and 2010 Census CPH-2-1, Table 4. " + US_PD,
           "In which census did more Americans live in urban areas than in rural ones? Follow two centuries "
           "of change, ten years at a time.",
           "The Census Bureau’s definition of an urban place changed over time."),
    4865: (US, 1967, 2018, 1, ["Living alone"],
           "US Census Bureau, Table AD-3, adults aged 18 or older. " + US_PD,
           "How common is living alone? The share of US adults living on their own rose from 7.6% "
           "in 1967 to 14.3% in 2018.",
           "The denominator is all adults aged 18 or older. This chart uses the US series only."),
    306: (US, 1930, 2015, 1, ["Spending"],
          "US Office of Management and Budget, Historical Tables, FY 2017 Budget. " + US_PD,
          "Compare US federal spending through the New Deal and World War II. Spending can rise as "
          "a share of the economy when the government spends more or when the economy shrinks.",
          "These historical estimates use US fiscal years. Later budgets revise some values."),
    2659: (US, 1929, 2014, 1, ["At home", "Away from home", "All food"],
           "US Department of Agriculture, Economic Research Service, Food Expenditure Series, "
           "historical 1929–2014 edition. " + US_PD,
           "How much of each dollar of disposable income went toward food? Compare the cost of meals "
           "at home and away from home through the Great Depression and beyond.",
           "Alcohol and tobacco are excluded. Published totals can differ slightly from the sum of rounded parts."),
    651: (US, 1910, 2016, 1, ["Production"],
          "US Energy Information Administration, annual crude oil production, series MCRFPUS1. " + US_PD,
          "After a peak around 1970, US crude oil production slipped for decades. Find the point "
          "where production began to climb again.",
          "Annual barrels produced in the US. This selection omits the separate model in the archive."),
    1937: (US, 1926, 1957, 1, ["All accidents", "Excluding roads"],
           "Source: CDC, Leading Causes of Death, 1900–1998. " + US_PD,
           "How much did traffic deaths contribute to fatal accidents in the US? The gap between "
           "the two lines shows the toll on the roads.",
           "The lower line excludes road deaths. Counts also reflect changes in population and death reporting."),
    928: (WORLD, 1950, 2017, 1, ["Population"],
          "US Census Bureau, International Database, 2017 edition. " + US_PD,
          "The world’s population passed six billion around the turn of the millennium. How long did "
          "the next billion take?",
          "The US Census Bureau’s 2017 estimates can differ from later revisions and UN population estimates."),
}


def archived_records(contents):
    items = {row["id"]: row for row in owid_import.build(contents)}
    for key, spec in ARCHIVED.items():
        place, first, last, step, names, source, description, note = spec
        row = items[f"owid-{key}"]
        chart = row["chart"]
        if (row["places"] != [place] or chart["labels"] != list(map(str, range(first, last + 1, step)))
                or [s["name"] for s in chart["series"]] != names):
            raise ValueError(f"Unreviewed archive selection for {key}")
        if key == 1874:
            row.update(places=["London", "United Kingdom"], author="W. Guy and Sophie Ochmann")
        if key == 2898:
            row.update(places=["Tokyo", "Japan"], author="UN DESA Population Division")
        rights = "CC BY 3.0 IGO" if key == 2898 else "Public domain in the US"
        credits = [source, f"Our World in Data compilation and processing under {BY}",
                   f"Library selected and plotted {', '.join(names)} for {row['places'][0]}, {first}–{last}."]
        if key == 1937:
            credits.append(CDC_NOTE)
        row.update(description=description, note=note, credits=credits,
                   access=f"{rights} · Our World in Data processing under CC BY 4.0")
        yield row


def read_file(url):
    with urlopen(url, timeout=120) as response:
        return response.read()


def read_table(name, directory):
    repo, rev, file, checksum = SNAPSHOTS[name]
    data = ((directory / Path(file).name).read_bytes() if directory else
            read_file(f"https://raw.githubusercontent.com/{repo}/{rev}/{file}"))
    if sha256(data).hexdigest() != checksum:
        raise ValueError(f"Unexpected revision of {name}")
    return csv.DictReader(io.TextIOWrapper(io.BytesIO(data), encoding="utf-8-sig", newline=""))


def number(value):
    value = float(value)
    if not isfinite(value):
        raise ValueError("Expected a finite measurement")
    return int(value) if value.is_integer() else value


def column(rows, field, start, end, *, year="year", step=1, **filters):
    """Require one published value for every selected year, never fill gaps."""
    result = {}
    for row in rows:
        if all(row[k] == v for k, v in filters.items()):
            date = int(row[year])
            if start <= date <= end:
                if date in result:
                    raise ValueError(f"Duplicate {field} for {date}")
                result[date] = number(row[field])
    return [result[y] for y in range(start, end + 1, step)]


def record(key, table, source, author, title, unit, start, end, lines, description, note,
           categories, tags, credits, *, places=(US,), focus=None, access="Public domain in the US",
           step=1, quarters=None):
    repo, rev, file, _ = SNAPSHOTS[table]
    labels = quarters or list(map(str, range(start, end + 1, step)))
    if any(len(values) != len(labels) for values in lines.values()):
        raise ValueError(f"Missing measurements in {key}")
    chart = dict(labels=labels, series=[dict(name=k, values=v) for k, v in lines.items()])
    if focus is not None:
        chart["focus"] = labels.index(str(focus))
    if access == "Public domain in the US":
        credits = [*credits, US_PD]
    if source == "CDC":
        credits = [*credits, CDC_NOTE]
    if repo.startswith("datasets/"):
        credits = [*credits, f"Library selected and plotted {start}–{end} from the DataHub archive ({file})."]
    item = dict(id=f"owid-{key}" if isinstance(key, int) else key, source=source, author=author,
                title=title, description=description, note=note, unit=unit, places=list(places),
                url=f"https://github.com/{repo}/tree/{rev}", start=start, end=end, chart=chart,
                frequency="Quarterly" if quarters else {1: "Annual", 5: "Every five years"}[step],
                access=access, credits=credits, categories=categories.split(), subjects=tags)
    if key in owid_import.PRIORITIES:
        item["priority"] = owid_import.PRIORITIES[key]
    return item


def federal_records(directory):
    table = "us-federal-outlays-by-function"
    defense = column(read_table(table, directory), "share_of_gdp_pct", 1940, 2025,
                     year="fiscal_year", period="FY", superfunction="National defense", status="actual")
    yield record("omb-defense", table, "OMB", "US Office of Management and Budget",
                 "US national defense spending as a share of GDP", "% of GDP · fiscal year", 1940, 2025,
                 {"National defense": defense},
                 "In 1940, national defense spending amounted to 1.7% of US output. By 1944 it reached 37%. "
                 "Follow the line past World War II and look for the next rise during the Korean War.",
                 "The fiscal year ended in June through 1976 and in September thereafter. The chart omits the "
                 "transition quarter and all forecasts. Veterans’ benefits are a separate budget category.",
                 "Politics History Economics",
                 ["World War II", "WWII", "Cold War", "Korean War", "Vietnam War", "military spending", "budget"],
                 ["US Office of Management and Budget, Historical Tables, FY 2027 Budget, table 3.1. "
                  "National defense shares from actual outlays. https://www.whitehouse.gov/omb/budget/historical-tables/"],
                 focus=1944)

    table = "employment-us"
    yield record("bls-annual-unemployment", table, "BLS", "US Bureau of Labor Statistics",
                 "Annual US unemployment rate", "% of civilian labor force", 1948, 2024,
                 {"Unemployment": column(read_table(table, directory), "unemployed_percent", 1948, 2024)},
                 "After the financial crisis intensified in 2008, the annual unemployment rate kept climbing. "
                 "It reached 9.6% in 2010. Look back to the early 1980s to find a higher annual figure.",
                 "Annual averages for people aged 16 and older can hide short spikes in unemployment. "
                 "The chart ends in 2024 because the 2025 survey missed October.",
                 "Economics History", ["employment", "jobs", "Great Recession", "financial crisis", "COVID-19"],
                 ["US Bureau of Labor Statistics, Current Population Survey, table A-1. "
                  "Published annual averages. https://www.bls.gov/cps/cpsaat01.htm",
                  "BLS.gov cannot vouch for the data or analyses derived from these data after the data "
                  "have been retrieved from BLS.gov."], focus=2010)

    table = "us-historical-mortality"
    rows = list(read_table(table, directory))
    yield record(2855, table, "CDC", "CDC National Center for Health Statistics",
                 "Life expectancy at birth in the US by sex", "Years", 1900, 2018,
                 {sex: column(rows, "life_expectancy_years", 1900, 2018, race="All Races", sex=sex)
                  for sex in ("Female", "Male")},
                 "The influenza pandemic hit during the final year of World War I. Life expectancy at birth "
                 "dropped by 11.8 years for both sexes from 1917 to 1918. Look at the rebound in 1919.",
                 "These estimates assume the year’s age-specific death rates continue throughout a lifetime. "
                 "Coverage changed as states joined the death registration system before 1933.",
                 "Medicine History", ["World War I", "WWI", "1918 flu", "influenza", "pandemic", "public health"],
                 ["Source: CDC, NCHS/DVS, National Vital Statistics System. Bastian B, Tejada Vera B, Arias E, "
                  "et al. Mortality trends in the United States, 1900–2018. National Center for Health Statistics, "
                  "CDC, HHS, 2020. DataHub reformatted the tables. Library selected all races by sex. "
                  "https://data.cdc.gov/NCHS/NCHS-Death-rates-and-life-expectancy-at-birth/w9j2-ggv5"],
                 focus=1918)

    table = "us-measles-cases"
    yield record(1836, table, "CDC", "US Centers for Disease Control and Prevention",
                 "Reported US measles cases", "Reported cases", 1962, 2024,
                 {"Measles": column(read_table(table, directory), "cases", 1962, 2024, provisional="false")},
                 "The US licensed its first measles vaccine in 1963. Reported cases fell from 481,530 in 1962 "
                 "to 22,231 in 1968. Look for later outbreaks on the line.",
                 "Case counts depend on reporting. A low national total can still include local outbreaks.",
                 "Medicine", ["public health", "vaccination", "outbreaks", "vaccines"],
                 ["Source: CDC, Measles Cases and Outbreaks. Library excluded provisional counts. "
                  "https://www.cdc.gov/measles/data-research/index.html"], focus=1963)

    table = "antarctic-ozone-hole"
    yield record(2723, table, "NASA Ozone Watch", "NASA Goddard Space Flight Center",
                 "The Antarctic ozone hole at its widest each year", "Million km²", 1996, 2025,
                 {"Ozone hole": column(read_table(table, directory), "max_daily_area_mkm2", 1996, 2025,
                                       data_status="published")},
                 "The largest daily area in 2019 was 16.4 million square kilometers. A year later it was "
                 "24.8 million. Look across several decades to see why one unusually small season can mislead.",
                 "Weather in the stratosphere affects the peak area. The chart starts after the missing 1995 "
                 "observation and excludes incomplete data for 2026.",
                 "Nature Science", ["environment", "ozone depletion", "atmosphere", "climate", "Montreal Protocol"],
                 ["NASA Ozone Watch, NASA Goddard Space Flight Center, Annual Records. Library selected published "
                  "daily maxima by year. NASA did not produce this chart. "
                  "https://ozonewatch.gsfc.nasa.gov/statistics/annual_data.html"],
                 places=("Antarctica",), focus=2019)

    table = "us-homelessness"
    rows = list(read_table(table, directory))
    yield record(355, table, "HUD", "US Department of Housing and Urban Development",
                 "People experiencing homelessness in the US", "People", 2007, 2020,
                 {s.title(): column(rows, s + "_homeless", 2007, 2020) for s in ("sheltered", "unsheltered")},
                 "Where did people experiencing homelessness spend the night? Compare counts in shelters "
                 "with counts of people sleeping in places such as cars or on the street.",
                 "HUD estimates homelessness on a single night in January. National totals cover reporting "
                 "jurisdictions. The chart stops before pandemic disruptions left the 2021 count incomplete.",
                 "Sociology", ["homelessness", "housing", "shelters"],
                 ["US Department of Housing and Urban Development, 2025 Annual Homelessness Assessment Report, "
                  "Part 1, Point-in-Time Counts by State. DataHub prepared national trends and flagged gaps."])

    table = "us-wildfires"
    yield record(2961, table, "NIFC", "National Interagency Fire Center",
                 "Recorded wildfires in the US", "Fires", 1983, 2025,
                 {"Wildfires": column(read_table(table, directory), "fires", 1983, 2025)},
                 "How often do wildfires break out in the United States? Compare the number of reported "
                 "fires each year since 1983.",
                 "A single fire can burn a vast area, so high counts need not mean more land burned. "
                 "The 2004 figure excludes North Carolina state lands.",
                 "Nature Science", ["wildfires", "forest fires", "natural hazards"],
                 ["National Interagency Fire Center, Total Wildland Fires and Acres, 1983–2025, from the "
                  "National Interagency Coordination Center. Fire counts only. "
                  "https://www.nifc.gov/fire-information/statistics/wildfires"])

    table = "us-health-insurance-coverage"
    coverage = column(read_table(table, directory), "pct", 2008, 2019, area=US, population="All people",
                      coverage="Any coverage")
    yield record(204, table, "Census Bureau", "US Census Bureau",
                 "US health insurance coverage under any plan", "% of survey population", 2008, 2019,
                 {"Any coverage": coverage},
                 "How did US health insurance coverage change as the Affordable Care Act took effect? "
                 "Look at the years around the opening of insurance marketplaces in 2014.",
                 "The American Community Survey measures current coverage among civilians of all ages living "
                 "outside institutions. This series ends before the missing standard 2020 estimate. "
                 "Earlier editions linked to the Current Population Survey. The surveys measure coverage differently.",
                 "Medicine", ["health insurance", "public health", "Medicaid", "Affordable Care Act"],
                 ["Source: US Census Bureau, American Community Survey, Health Insurance Historical Tables. "
                  "Table HIC-4. Library selected one-year estimates for the entire US survey population."],
                 focus=2014)

    table = "us-marriage-divorce-rates"
    yield record(4889, table, "CDC", "CDC National Center for Health Statistics",
                 "Annual US marriage rate", "Marriages per 1,000 people", 2000, 2024,
                 {"Marriages": column(read_table(table, directory), "marriage_rate", 2000, 2024)},
                 "US marriage rates fell sharply in 2020. How did the rebound compare with the longer "
                 "decline since 2000?",
                 "This rate counts marriages per thousand residents of all ages. Each marriage counts once.",
                 "Sociology", ["marriage", "family", "demography"],
                 ["Source: CDC/NCHS, National Vital Statistics System, national marriage and divorce trends. "
                  "Library selected the national marriage rates."], focus=2020)

    table = "us-age-at-first-marriage"
    rows = list(read_table(table, directory))
    yield record("census-first-marriage", table, "Census Bureau", "US Census Bureau",
                 "Median age at first marriage in the US", "Years", 1947, 2026,
                 {sex.title(): column(rows, sex, 1947, 2026) for sex in ("women", "men")},
                 "In the 1950s, Americans typically married for the first time in their early twenties. "
                 "Compare the rise in estimated median age for women and men.",
                 "The Census Bureau estimates the midpoint of first marriage ages using survey responses. "
                 "Methods have changed over time. The estimates include same-sex marriages from 2019.",
                 "Sociology", ["marriage", "family", "demography"],
                 ["US Census Bureau, Historical Marital Status Tables, MS-2, November 2026. Library selected "
                  "the Current Population Survey years. DataHub retained the revised estimates in 2011 and 2021."])


def climate_records(directory):
    table = "global-temp"
    yield record(1902, table, "Met Office", "Met Office Hadley Centre and Climatic Research Unit",
                 "Global temperature anomaly", "°C from 1961–1990 average", 1850, 2025,
                 {"Temperature": column(read_table(table, directory), "Mean", 1850, 2025,
                                        year="Year", Source="GCAG")},
                 "How far above or below the 1961–1990 average was each year? This global surface "
                 "temperature record combines land and ocean observations.",
                 "HadCRUT5 estimates the difference from a reference temperature. A value of 1 means "
                 "the global average was one degree Celsius warmer than the reference period.",
                 "Nature Science", ["climate change", "global warming", "HadCRUT5"],
                 ["HadCRUT.5.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/hadcrut5 and are "
                  "© British Crown Copyright, Met Office, provided under an Open Government Licence, "
                  "http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
                  "Morice et al. (2021), The HadCRUT5 data set. https://doi.org/10.1029/2019JD032361 "
                  "Library used only the annual HadCRUT5 series (legacy key GCAG). DataHub package under " + BY],
                 places=(WORLD,), access="Open Government Licence v3 · DataHub package CC BY 4.0")

    table = "co2-data"
    rows = [r for r in read_table(table, directory) if r["iso_code"] == "USA"]
    for key, field, title, label, start, end, description in [
        (553, "trade_co2_share", "US carbon dioxide emissions traded across borders", "Net trade", 1990, 2024,
         "Producing goods for US buyers can release carbon dioxide abroad. Positive values mean imports "
         "account for more emissions than exports. Compare the difference with US domestic emissions."),
        (3116, "share_global_co2", "US share of annual global carbon dioxide emissions", "Annual share", 1800, 2025,
         "What share of each year’s global carbon dioxide emissions came from the US? A falling share "
         "can reflect faster growth in emissions elsewhere."),
        (3115, "share_global_cumulative_co2", "US share of cumulative global carbon dioxide emissions",
         "Cumulative share", 1800, 2025,
         "What share of carbon dioxide released worldwide up to each year came from the US? Earlier emissions "
         "still count, so the cumulative share changes more slowly than the annual share."),
    ]:
        unit = "% of US domestic emissions" if key == 553 else "% of global emissions"
        yield record(key, table, "Our World in Data", "Our World in Data and Global Carbon Project",
                     title, unit, start, end, {label: column(rows, field, start, end)},
                     description, "These estimates cover fossil fuels and industry. They exclude land-use change.",
                     "Nature Science", ["climate change", "CO₂", "fossil fuels", "carbon emissions", label],
                     ["Global Carbon Project, Global Carbon Budget (2026), https://globalcarbonbudget.org/carbonbudget/ "
                      "Andrew, R. M. and Peters, G. P. (2026). The Global Carbon Project’s fossil CO₂ emissions "
                      "dataset (2026v11). https://doi.org/10.5281/zenodo.23667912",
                      "Our World in Data, CO₂ and Greenhouse Gas Emissions. Pablo Rosado, Hannah Ritchie, Max Roser, "
                      "Edouard Mathieu and Bobbie Macdonald compiled and processed the data. "
                      "https://ourworldindata.org/co2-and-greenhouse-gas-emissions",
                      f"Library selected and plotted US {field}, {start}–{end}. Both sources under {BY}"],
                     access="CC BY 4.0")


def food_and_land_records(directory):
    for key, table, field, title, label, end, filters, day, description, note in [
        (679, "wheat-production", "yield_tonnes_per_hectare", "Wheat yield worldwide", "Wheat", 2024, {}, 27,
         "In 1961, a hectare of wheat yielded just over a tonne on average. How much more grain "
         "can farmers harvest from the same amount of land today?",
         "World wheat production divided by harvested area. A hectare is about 2.47 acres."),
        (5755, "palm-oil-production", "palm_oil_tonnes_per_ha", "Palm oil yield worldwide", "Palm oil", 2023,
         {"region": WORLD}, 23,
         "How much oil comes from a hectare of oil palms? Compare the rise in output per hectare "
         "with the much lower yields of the 1960s.",
         "Oil output divided by harvested area. Fruit weighs more than the oil extracted from it."),
    ]:
        yield record(key, table, "FAOSTAT", "Food and Agriculture Organization of the United Nations", title,
                     "Tonnes per hectare", 1961, end,
                     {label: column(read_table(table, directory), field, 1961, end, **filters)},
                     description, note, "Agriculture", [label, "crop yields", "food production", "farming"],
                     ["FAO. 2025. FAOSTAT: Crops and livestock products. "
                      f"Accessed on {day} December 2026. https://www.fao.org/faostat/en/#data/QCL "
                      f"DataHub reports world production per harvested hectare. {BY}", FAO_TERMS],
                     places=(WORLD,), access="CC BY 4.0 · FAO database terms")

    table = "undernourishment"
    yield record(2937, table, "FAOSTAT", "Food and Agriculture Organization of the United Nations",
                 "Prevalence of undernourishment worldwide", "% of population", 2000, 2025,
                 {"Undernourished": column(read_table(table, directory), "undernourishment_pct",
                                            2000, 2025, area=WORLD)},
                 "What share of the world’s people regularly get too little food to meet their energy needs? "
                 "Trace the decline in the early 2000s and the rise around 2020.",
                 "FAO estimates hunger from the supply and distribution of food. The latest estimates "
                 "are the least certain. The agency revises earlier years as it receives better information.",
                 "Agriculture", ["hunger", "food security", "nutrition", "malnutrition"],
                 ["FAO. 2026. FAOSTAT: Suite of Food Security Indicators. Accessed on 12 December 2026. "
                  "https://www.fao.org/faostat/en/#data/FS Annual world estimates. " + BY, FAO_TERMS],
                 places=(WORLD,), access="CC BY 4.0 · FAO database terms")

    table = "forest-area"
    yield record(675, table, "FAOSTAT", "Food and Agriculture Organization of the United Nations",
                 "Forest area worldwide", "Hectares", 2010, 2025,
                 {"Forest": column(read_table(table, directory), "forest_area_ha", 2010, 2025,
                                   level="world", step=5)},
                 "How much of the world’s forest remains? Compare the area of land classified as forest "
                 "at five-year intervals.",
                 "The change in total area reflects forest losses and gains together. The world totals "
                 "combine estimates from 236 countries and areas.",
                 "Nature Science", ["forests", "deforestation", "land use", "biodiversity"],
                 ["FAO. 2026. Global Forest Resources Assessment 2025. Accessed on 5 December 2026. "
                  "https://fra-data.fao.org DataHub converted thousands of hectares to hectares "
                  "and summed country figures. " + BY, FAO_TERMS],
                 places=(WORLD,), step=5, access="CC BY 4.0 · FAO database terms")


def demographic_records(directory):
    table = "world-population-prospects"
    rows = [r for r in read_table(table, directory) if r["period"] == "estimate"]
    source = ("Copyright © 2024 by United Nations. United Nations, Department of Economic and Social Affairs, "
              "Population Division (2024). World Population Prospects 2024, Online Edition. "
              "https://population.un.org/wpp/ " + IGO)
    author = "United Nations, Department of Economic and Social Affairs, Population Division"
    yield record(2753, table, "UN DESA", author, "Population of the United States", "People", 1950, 2023,
                 {"Population": column(rows, "population", 1950, 2023, iso3="USA")},
                 "When did the US population pass 200 million? How long did it take to reach 300 million?",
                 "UN estimates for July 1 of each year. The chart excludes projections from 2024 onward.",
                 "Sociology", ["population", "demography", "population growth"],
                 [source, "DataHub converted the population estimates from thousands to people. "
                  "Library selected the US series. This independent chart does not imply UN endorsement."],
                 access="CC BY 3.0 IGO")

    world = column(rows, "population", 1950, 2023, location=WORLD)
    growth = [round(100 * (b - a) / a, 4) for a, b in zip(world, world[1:])]
    yield record(2908, table, "UN DESA", author, "Annual population growth worldwide", "% change", 1951, 2023,
                 {"Growth": growth},
                 "The world’s population can keep rising even as its growth rate falls. When did the annual "
                 "percentage increase reach its peak?",
                 "Each year compares the estimated population on July 1 with the previous July 1. "
                 "This calculation uses one edition of the UN estimates and excludes projections.",
                 "Sociology", ["population", "demography", "population growth"],
                 [source, "DataHub converted units and incorporated a UN update for Togo. Library calculated "
                  "percentage changes in world population from successive midyear estimates, rounded to four "
                  "decimal places. This independent calculation does not imply UN endorsement."],
                 places=(WORLD,), access="CC BY 3.0 IGO")


def wealth_record(directory):
    table = "us-wealth-distribution"
    shares = {}
    for r in read_table(table, directory):
        key = (r["quarter"].replace(":", " "), r["group"])
        if key in shares:
            raise ValueError("Duplicate wealth group")
        shares[key] = number(r["net_worth_pct"])
    labels = [f"{q // 4} Q{q % 4 + 1}" for q in range(1989 * 4 + 2, 2026 * 4 + 3)]
    one = [round(shares[q, "TopPt1"] + shares[q, "RemainingTop1"], 1) for q in labels]
    ten = [round(value + shares[q, "Next9"], 1) for q, value in zip(labels, one)]
    return record(3086, table, "Federal Reserve Board", "Board of Governors of the Federal Reserve System",
                  "Share of US household wealth held by the top 10% and 1%", "% of household net worth",
                  1989, 2026, {"Top 10%": ten, "Top 1%": one},
                  "What share of US wealth belongs to the wealthiest households? The top 10% includes the top 1%. "
                  "The gap between the lines shows the share held by the next 9%.",
                  "Net worth is the value of assets minus debts. The Federal Reserve estimates these shares "
                  "by combining household surveys with financial accounts. Rounding can affect the sums. "
                  "Earlier editions linked to the World Inequality Database. Its personal wealth series uses a different definition.",
                  "Economics", ["wealth inequality", "assets", "household finances", "net worth"],
                  ["Board of Governors of the Federal Reserve System, Distributional Financial Accounts, "
                   "18 December 2026. https://www.federalreserve.gov/releases/z1/dataviz/dfa/ "
                   "Board information in the public domain under https://www.federalreserve.gov/disclaimer.htm",
                   "Library summed the Board’s published quarterly net worth shares for the top 0.1%, next 0.9% "
                   "and next 9% to form the two groups. The Board did not produce this chart."],
                  access="Public domain in the US · Federal Reserve Board", quarters=labels)


def conflict_record(directory):
    table = "battle-deaths"
    totals = {}
    seen = set()
    for r in read_table(table, directory):
        if r["type_of_conflict"] not in ("intrastate", "internationalized intrastate"):
            continue
        year = int(r["year"])
        key = (year, r["conflict_id"])
        if key in seen:
            raise ValueError("Duplicate conflict year")
        seen.add(key)
        totals[year] = totals.get(year, 0) + int(r["deaths_best"])
    return record(5539, table, "UCDP", "Uppsala Conflict Data Program",
                  "Battle deaths in civil conflicts worldwide", "Estimated deaths", 1989, 2025,
                  {"Battle deaths": [totals[y] for y in range(1989, 2026)]},
                  "How many people died in fighting within countries? These estimates include civil conflicts "
                  "in which foreign troops joined one or both sides.",
                  "UCDP counts conflicts involving a government with at least 25 battle deaths that year. "
                  "The totals include civilians killed in battle. Reports can miss deaths, and indirect "
                  "losses from hunger or disease fall outside this measure.",
                  "Politics History", ["civil wars", "armed conflict", "battle deaths"],
                  ["Uppsala Conflict Data Program, Uppsala University. UCDP Battle-Related Deaths Dataset, "
                   "version 26.1, conflict level. https://ucdp.uu.se/downloads/ " + BY,
                   "Davies, Shawn, Therése Pettersson and Magnus Öberg (2026). Organized violence 1989–2025, "
                   "and violent political protests. Journal of Peace Research 63(4). https://doi.org/10.1093/jopres/xjag046",
                   "DataHub replaced codes with labels. Library summed best estimates for intrastate and "
                   "internationalized intrastate conflicts by year. This is an independent calculation."],
                  places=(WORLD,), access="CC BY 4.0")


def other_records(directory):
    table = "orbital-launches"
    rows = list(read_table(table, directory))
    yield record("gcat-orbit", table, "GCAT", "Jonathan C. McDowell",
                 "The space race, year by year", "Orbital launch attempts", 1957, 1991,
                 {"Soviet Union": column(rows, "attempts", 1957, 1991, state_code="SU"),
                  US: column(rows, "attempts", 1957, 1991, state_code="US")},
                 "In July 1969, American astronauts walked on the Moon. Over the whole year, the Soviet Union "
                 "made 82 orbital launch attempts, exactly twice as many as the United States.",
                 "GCAT assigns each launch to a country. Counts include failed attempts and deep-space launches "
                 "from Earth. Pad aborts and suborbital flights are excluded.",
                 "Technology Science History", ["Cold War", "Moon", "Apollo 11", "rockets", "Sputnik", "USSR"],
                 ["Data from GCAT (J. McDowell, planet4589.org/space/gcat). © 2020–2026 Jonathan McDowell. "
                  "McDowell, Jonathan C. (2020). General Catalog of Artificial Space Objects, Release 1.8.9, "
                  "Orbital Launch Log, updated 19 November 2026. https://planet4589.org/space/gcat/",
                  "DataHub aggregated launches by state and year. Library selected Soviet and US attempts. " + BY],
                 places=("Soviet Union", US), access="CC BY 4.0", focus=1969)

    table = "world-bank-income-groups"
    yield record(932, table, "World Bank", "World Bank",
                 "Low-income country classification threshold", "Current US dollars per person", 1989, 2027,
                 {"Threshold": column(read_table(table, directory), "low_max", 1989, 2027, year="fiscal_year")},
                 "How does the World Bank decide which economies qualify as low income? This line marks the "
                 "upper limit for gross national income per person in each fiscal year.",
                 "The Bank converts income using its Atlas method. Each fiscal year uses income from two calendar "
                 "years earlier. Fiscal 2027 began in July 2026 and uses 2025 data.",
                 "Economics", ["income groups", "GNI", "World Development Indicators", "economic development"],
                 ["The World Bank: Historical classification by income, lending, and fragile status: "
                  "World Bank Data Catalog (World Development Indicators). "
                  "https://datacatalog.worldbank.org/search/dataset/0037712 " + BY,
                  "DataHub reshaped the tables. Library selected low-income limits by fiscal year. Retain this "
                  "acknowledgment and require it in sublicenses. No World Bank endorsement is implied. "
                  "https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets"],
                 places=(WORLD,), access="CC BY 4.0 · World Bank dataset terms")
    yield wealth_record(directory)
    yield conflict_record(directory)


def build(contents, directory=None):
    return [*archived_records(contents), *federal_records(directory), *climate_records(directory),
            *food_and_land_records(directory), *demographic_records(directory), *other_records(directory)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Local copy of the pinned OWID tar.gz")
    parser.add_argument("--directory", type=Path, help="Local folder of pinned CSVs, each named as in SNAPSHOTS")
    args = parser.parse_args()
    contents = args.archive.read_bytes() if args.archive else read_file(owid_import.ARCHIVE)
    items = build(contents, args.directory)
    dest = Path(__file__).with_name("indicators.json")
    records = [json.dumps(row, ensure_ascii=False, allow_nan=False) for row in items]
    dest.write_text("[\n" + ",\n".join(records) + "\n]\n", encoding="utf8")
    print(len(items), "charts,", dest.stat().st_size, "bytes")
