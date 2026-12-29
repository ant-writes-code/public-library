"""Build the compact OWID selection from the archived OWID GitHub release."""
import argparse
import csv
from hashlib import sha256
import io
import itertools
import json
from math import isfinite
from pathlib import Path
import tarfile
from urllib.parse import quote
from urllib.request import urlopen

REVISION = "6155d4ca1ea14ef30e753010a25521eeb416e8a2"
ARCHIVE = f"https://codeload.github.com/owid/owid-datasets/tar.gz/{REVISION}"
DIGEST = "f81dd87a21f7683bdefcbbdcc007d6e07621cdb9c2447ca29f39f5306375ddff"
BASE = f"https://github.com/owid/owid-datasets/tree/{REVISION}/datasets/"
PLACES = {"U": "United States", "K": "United Kingdom", "W": "World"}
PRIORITIES = {2659: 5, 2825: 8, 699: 11, 292: 12, 464: 13, 1902: 14, 933: 15, 5756: 17}
TAGS = {
    2659: ["Great Depression", "food prices", "household budget"],
    2825: ["Great Depression", "labor", "manufacturing", "jobs", "working hours"],
    464: ["Great Depression", "employment", "labor", "agriculture", "manufacturing"],
    292: ["Great Depression", "trade", "World War I", "exports"],
    306: ["Great Depression", "New Deal", "World War II", "federal budget"],
    699: ["Great Depression", "Dust Bowl", "wheat", "corn", "food prices", "farming"],
    1902: ["climate change", "global warming"],
    5771: ["Great Depression", "income inequality", "financial crisis"],
    4192: ["whales", "whaling", "biodiversity"],
    2855: ["influenza", "pandemic", "public health"],
    2822: ["population", "urbanization", "census"],
    1874: ["epidemics", "London", "public health"],
    5756: ["poverty", "living standards", "nutrition"],
    933: ["polio", "vaccines", "public health"],
}
# Dataset ID | Entity | Display title | Unit | Credit | zero-based measure
# columns after Entity and Year with legend labels | optional editorial summary.
# Categories on # lines apply until the next heading.
SELECTION = """
# Economics History
2825|U|Factory working hours|Hours per week|E. B. Jones & US Bureau of Labor Statistics|0 BLS,1 Jones|Compare two historical estimates of weekly hours worked by US manufacturing production workers. Workers who kept their jobs could still lose income when employers reduced hours.
2659|U|Food spending as a share of disposable income|% of disposable income|US Department of Agriculture|0 At home,1 Away from home,2 All food|How much of each dollar of disposable income went toward food? The USDA counts meals at home and away, excluding alcohol and tobacco.
464|U|Employment in farming, industry and services|Workers|Our World in Data after Herrendorf et al.|3 Agriculture,4 Industry,5 Services|Compare employment across three sectors through the 1929 crash and the recovery. These counts omit people without jobs.
292|W|World exports at constant prices|Index, 1913 = 100|Federico & Tena-Junguito|0 Exports|Compare the fall in exports during the Great Depression with the disruption of World War I. At 100, exports equal their estimated 1913 volume.
306|U|US federal spending as a share of GDP|% of GDP|US Office of Management and Budget|0 Spending|Follow federal expenditure through the New Deal and World War II. The ratio can rise when spending increases or when economic output shrinks.
699|W|Grain prices adjusted for inflation|Index, 1900 = 100|David S. Jacks|11 Wheat,8 Corn,9 Rice|Compare real grain prices across the 1930s agricultural crisis, the Dust Bowl and postwar decades. Each crop uses its own 1900 price as the base.
2660|U|Merchandise imports and exports|% of GDP|Fouquin & Hugot, CEPII|0 Imports,1 Exports|Compare the value of goods bought from and sold to other countries relative to the size of the US economy.
3086|U|Share of personal wealth held by the top 10% and 1%|% of net personal wealth|World Inequality Database|0 Top 10%,1 Top 1%|The top 1% are included within the top 10%. Wealth includes assets after deducting debts.
2512|U|Share of pretax income going to the top 1%|Fraction of national income|World Inequality Database|0 Top 1%|A value of 0.15 means that the top 1% received 15% of pretax national income.
5771|U|Inequality of pretax income|Gini coefficient, 0–1|World Inequality Database|0 Gini|Higher Gini coefficients indicate more unequal income. Compare the 1920s with the Great Depression and the postwar economy.
951|K|Employment in British coal mining|Thousands of workers|UK DECC & BEIS|1 Coal mining|Follow changes in the size of the British coal workforce through the interwar slump and pit closures.
295|U|Tax revenue relative to economic output|% of GDP|Thomas Piketty|0 Tax revenue|Tax receipts can change because the economy grows or shrinks, even if tax rates stay the same.
2479|K|British labor productivity per hour|Index, 2013 = 100|Bank of England|0 Productivity
2845|W|Trade relative to the world economy|% of GDP|Penn World Table|0 Trade
312|K|Income inequality before and after redistribution|Gini coefficient, 0–1|OECD|0 After taxes,1 Before taxes
2828|U|Total tax receipts relative to GDP|% of GDP|OECD|0 Tax receipts
472|U|Public spending on unemployment|% of GDP|OECD|0 Benefits
475|U|Public spending on old age|% of GDP|OECD|0 Old age
477|U|Public spending on housing|% of GDP|OECD|0 Housing
478|U|Public spending on health|% of GDP|OECD|0 Health
926|U|Public spending on family benefits|% of GDP|OECD|0 Benefits
2872|U|Unemployment by education, ages 25–54|% of labor force|International Labour Organization|0 Advanced,1 Basic,3 All levels
656|U|Women in the labor force, ages 15 and older|% of women|Our World in Data after OECD and others|0 Participation
921|K|Weekly working hours for women aged 15 and older|Hours|OECD|0 Hours
5168|U|Household spending on housing, water and energy|% of GDP|United Nations|0 Housing and utilities
1016|U|Economic complexity of exports|Economic Complexity Index|Observatory of Economic Complexity|0 Complexity
5756|W|Poverty based on the cost of basic needs|% of population|Michail Moatsos, OECD|0 Below poverty line|These historical estimates use the cost of a basket of basic necessities. They differ from estimates based on a fixed international dollar threshold.
2852|Costa Rica|Income inequality in Costa Rica|Gini coefficient, 0–1|SEDLAC|0 Gini
275|U|Human Development Index|HDI score, 0–1|UN Development Programme|0 HDI
1844|U|Annual productivity growth|% change|OECD|0 Growth
932|W|Low-income country classification threshold|US dollars|World Bank|0 Threshold
# Medicine
1937|U|Deaths from accidents|Deaths|US Centers for Disease Control and Prevention|1 All accidents,0 Excluding roads
934|W|Obesity among adults aged 18 and older|% of adults|FAO|0 Obesity
1936|W|Deaths from mouth and lip cancers|Deaths|IHME|0 Deaths
4117|K|Deaths in the first 28 days of life|Deaths|Our World in Data after UN IGME|0 Neonatal deaths
1874|K|Deaths from smallpox in London|Deaths|Our World in Data|0 Smallpox|London mortality records document smallpox outbreaks before modern disease surveillance.
1941|Sweden|Smallpox mortality in Sweden|Deaths per 1,000 people|Edwardes|0 Smallpox
4233|India|Tuberculosis treatment coverage|% of cases|World Health Organization|0 Coverage
216|W|Reported cases of Guinea worm disease|Cases|The Carter Center|0 Cases
199|K|National Health Service expenditure|% of GDP|Office of Health Economics|0 NHS
204|U|Health insurance coverage under any plan|% of population|US Current Population Survey|0 Coverage
523|W|Health care access and quality|HAQ Index|IHME|0 Index
2448|W|Healthy life expectancy|Years|IHME|0 Healthy life
4120|W|Adult height by year of birth|Centimeters|NCD Risk Factor Collaboration|0 Men,1 Women|Each year refers to a birth cohort. The measurements describe adult stature.
1892|K|Life expectancy at birth in Britain|Years|Our World in Data after Riley and others|0 Life expectancy
2855|U|Life expectancy at birth by sex|Years|Our World in Data after US Social Security Administration|0 Female,1 Male|Compare life expectancy through the 1918 influenza pandemic and the 1930s. These estimates use mortality patterns for each year.
4242|W|Average body mass index by sex|kg/m²|NCD Risk Factor Collaboration|0 Men,1 Women
2676|W|Age-adjusted prevalence of mental disorders|% of population|IHME|0 Both sexes
4872|W|Children affected by stunting|Children|UNICEF, WHO & World Bank|0 Children
1906|W|Deaths from tetanus|Deaths|IHME|0 Deaths
4871|W|Deaths before the first birthday|Deaths|IHME|0 Infants
4869|W|Deaths in the first month of life|Deaths|IHME|0 Newborns
4915|W|People without safely managed drinking water|People|WHO & UNICEF|0 Population
2791|U|Reported smallpox cases|Cases|World Health Organization|0 Smallpox
2465|U|Cigarette sales per adult|Cigarettes per day|International Smoking Statistics|0 Daily sales
4867|W|Age-adjusted suicide rates|Deaths per 100,000|IHME|0 Men,1 Women
915|W|Reported polio cases worldwide|Cases|World Health Organization|0 Polio
1929|Great Britain|Deaths from cholera in Great Britain|Deaths|UK Office for National Statistics|0 Cholera
1836|U|Reported measles cases|Cases|Our World in Data|0 Measles
933|U|Polio cases and deaths|People|US Public Health Service, CDC & WHO|0 Cases,1 Deaths|Compare the polio epidemics of the early 1950s with the years after vaccine introduction.
645|W|BCG vaccine coverage among one-year-olds|% of children|World Health Organization|0 BCG
# Nature Science
3116|U|Share of annual global carbon dioxide emissions|% of world emissions|Our World in Data after Global Carbon Project|0 Annual share
553|U|Carbon dioxide traded across borders|% of domestic emissions|Global Carbon Project|0 Net trade
3115|U|Share of cumulative carbon dioxide emissions|% of world emissions|Our World in Data after Global Carbon Project|0 Cumulative share
5225|U|Deforestation associated with imports|Hectares|Pendrill et al.|0 Imported
3037|W|Recorded earthquake deaths|Deaths|NOAA|0 Earthquakes
675|W|Forest area worldwide|Hectares|FAO|0 Forest
959|U|Surface temperature anomaly in the US|°C from 1951–1980 average|NASA GISTEMP|0 Temperature
1020|W|Global freshwater use|Cubic meters|IGB|0 Freshwater
2827|W|Global production of plastics|Million tonnes|Our World in Data after Geyer et al. & OECD|0 Plastic
1902|Global|Global temperature anomaly|°C from 1961–1990 average|Met Office HadCRUT4|0 Temperature|How far above or below the 1961–1990 average was each year? This global surface temperature record combines land and ocean observations.
5366|W|Recorded deaths from drought|Deaths|EM-DAT|0 Drought
2723|W|Maximum area of the Antarctic ozone hole|Million km²|NASA|0 Ozone hole
2768|W|Emissions of ozone-depleting substances|Index, 1986 = 100|European Environment Agency|0 Emissions
2851|China|Domestic plastic waste generated in China|Tonnes|Brooks et al.|0 Plastic waste
5665|W|Exports of plastic waste|Tonnes|UN Comtrade Database|0 Waste
4190|South Africa|Rhinoceros poaching in South Africa|Rhinos|African Rhino Specialist Group|0 Poached
4252|W|Deaths attributed to air pollution|% of deaths|IHME|0 Air pollution
2862|W|Recorded shark attacks|Incidents|Global Shark Attack File|0 Attacks
3036|W|Significant earthquakes recorded|Events|NOAA|0 Earthquakes
2960|W|Significant volcanic eruptions recorded|Eruptions|NOAA|0 Eruptions
4192|W|Whales caught by species|Whales|Rocha et al. & International Whaling Commission|0 Blue,1 Fin,2 Sperm,3 Humpback|Compare reported catches across four whale species during the rise and decline of industrial whaling. Catches are not estimates of whale populations.
2961|U|Recorded wildfires in the US|Fires|National Interagency Fire Center|0 Wildfires
# Agriculture
4248|W|Land needed for a fixed quantity of crops|Index, 1961 = 1|FAO|0 Arable land
583|U|Fat available in the food supply|Grams per person per day|FAO|0 Fat
582|U|Protein available in the food supply|Grams per person per day|FAO|0 Protein
581|W|Daily food energy available per person|kcal per person per day|Our World in Data after FAO|0 Food energy
658|U|Food energy from grains and pulses|kcal per person per day|FAO|0 Grains,1 Pulses
2498|W|Industrial and small-scale fishing|Tonnes|Pauly & Zeller|0 Industrial,1 Artisanal
5059|U|Daily food energy per person in the US|kcal per person per day|FAO|0 Supply
5355|W|Fish caught for direct human consumption|Tonnes|FishStat via Sea Around Us|0 Fish
679|W|Wheat yield per hectare|Tonnes per hectare|FAO & Bayliss-Smith|0 Wheat
2937|W|Prevalence of undernourishment|% of population|World Bank|0 Undernourished
677|W|Agricultural land worldwide|Hectares|FAO & OECD|0 Farmland
5755|W|Palm oil yield|Tonnes per hectare|Our World in Data after FAO|0 Palm oil
# Technology Science
3177|W|Aviation accidents by phase of flight|Accidents|Aviation Safety Network|0 En route,2 Takeoff
5574|K|Electricity from fossil fuels and renewables|TWh|Our World in Data after BP & Ember|5 Fossil fuels,14 Renewables
486|U|Net energy imports|% of energy use|World Bank|0 Net imports
5570|W|Biofuel energy consumption|TWh|BP|0 Biofuels
5568|W|Fossil fuel production|TWh|BP & The Shift Project|0 Coal,1 Gas,2 Oil|Compare coal, gas and oil production in energy units. The same unit makes it possible to compare different fuels.
502|W|Fossil fuel consumption by source|TWh|Vaclav Smil & BP|0 Coal,1 Oil,2 Gas
651|U|Crude oil production in the United States|Barrels|US Energy Information Administration|0 Production
2719|U|Pieces of mail handled each year|Mail items|US Postal Service|0 Mail
5569|W|Primary energy consumption|TWh|Our World in Data after BP, EIA and others|0 Primary energy
# Politics History
135|W|Recorded airline hijackings|Hijackings|Aviation Safety Network|0 Hijackings
2755|W|Armed forces personnel worldwide|People|IISS via World Bank|0 Personnel
305|U|Perceived public-sector corruption|Index, 0–100|Transparency International|0 CPI
985|U|Recorded executions|People|Amnesty International|0 Executions
241|U|Human rights protection|Protection score|Fariss et al.|0 Protection
2732|U|Military expenditure relative to GDP|% of GDP|Correlates of War & SIPRI|0 Military
5534|U|Nuclear weapons tests|Tests|Arms Control Association|0 Tests
4135|W|Direct national elections worldwide|Elections|Hyde & Marinov|0 Elections
5535|W|Military spending worldwide|Constant 2019 US dollars|SIPRI|0 Military
5539|W|Deaths in civil conflicts|Deaths|Our World in Data after PRIO & UCDP|0 Deaths
126|K|British defense spending relative to GDP|% of GDP|UK Public Spending|0 Defense
120|W|United Nations peacekeeping missions|Missions|United Nations|0 Missions|Track the number of UN peacekeeping missions. One large mission counts the same as one small mission.
669|W|Countries granting women universal suffrage|Countries|Paxton et al., IPU & World Bank|0 Countries
# Sociology
2908|W|Annual population growth worldwide|% change|Our World in Data|0 Growth
4890|U|Births outside marriage|% of births|OECD Family Database|0 Births
2898|Tokyo|Population of the Tokyo urban area|Million people|UN World Urbanization Prospects|0 Population
532|England and Wales|Birth and death rates in England and Wales|Per 1,000 people|Our World in Data|0 Births,1 Deaths
4889|U|Annual marriage rate|Marriages per 1,000 people|Our World in Data|0 Marriages
5128|K|Duration of marriages ending in divorce|Years|Our World in Data|0 Duration
4901|U|Average age at marriage|Years|UN & OECD|0 Women,1 Men
928|W|World population|People|US Census Bureau|0 Population
269|Sweden|Birth rate in Sweden|Births per 1,000 people|Brian Mitchell|0 Births
355|U|People experiencing homelessness|People|US Department of Housing and Urban Development|0 Sheltered,1 Unsheltered
4865|U|Adults living alone|% of adults|US Census Bureau|0 Living alone
3271|U|Sex ratio at birth|Boys per 100 girls|Chao et al.|0 Ratio
2753|U|Population of the United States|People|Gapminder & UN|0 Population
2822|U|Urban and rural population in the United States|People|US Census Bureau|0 Urban,1 Rural|Compare US population counts by place of residence across successive censuses. Definitions of urban places changed over time.
235|U|Life satisfaction in survey responses|Cantril scale, 0–10|World Happiness Report|0 Satisfaction
# Education
240|U|Average schooling for people aged 15 and older|Years|Barro & Lee|0 Schooling
4151|U|Expected years of schooling|Years|UN Development Programme|0 Schooling
2839|U|Learning outcomes on standardized tests|Harmonized score|Altinok, Angrist & Patrinos|0 Learning
704|U|Women’s average years of schooling|Years|Our World in Data|0 Schooling
92|K|Government spending on education|% of GDP|World Bank|0 Education
"""


def selections():
    choices = {}
    for line in SELECTION.strip().splitlines():
        if line.startswith("#"):
            categories = line.split()[1:]
            continue
        key, place, title, unit, author, columns, *summary = line.split("|")
        cols = {}
        for item in columns.split(","):
            index, label = item.split(" ", 1)
            cols[int(index) + 2] = label
        if int(key) in choices:
            raise ValueError(f"Repeated OWID ID {key}")
        choices[int(key)] = (PLACES.get(place, place), title, unit, author, cols,
                             summary[0] if summary else "", categories)
    return choices


def observations(rows, entity, columns):
    header = next(rows)
    if header[:2] != ["Entity", "Year"] or len(header) <= max(columns):
        raise ValueError(f"Unexpected source columns for {entity}")
    points = {}
    for row in rows:
        if row[0] != entity or not row[1].isdigit():
            continue
        try:
            values = [float(row[i]) for i in columns]
        except ValueError:
            continue  # Some cells are blank or marked '..'.
        if not all(map(isfinite, values)):
            continue
        year = int(row[1])
        if year in points:
            raise ValueError(f"Repeated year {year} for {entity}")
        points[year] = [int(v) if v.is_integer() else v for v in values]

    # Use a complete run, never interpolate an absent year. Prefer the more
    # recent run if two periods share the same length.
    runs = []
    for step in (1, 5, 10):
        groups = itertools.groupby(enumerate(sorted(points)), key=lambda pair: pair[1] - step * pair[0])
        for _, pairs in groups:
            runs.append([year for _, year in pairs])
    years = max(runs, key=lambda r: (len(r), r[-1]))[-250:]
    if len(years) < 5:
        raise ValueError(f"Too few observations for {entity}")
    series = [
        {"name": name, "values": [points[year][j] for year in years]}
        for j, name in enumerate(columns.values())
    ]
    return years, series


def display(number):
    if isinstance(number, int):
        return f"{number:,.0f}"
    return f"{number:,.4f}".rstrip("0").rstrip(".")


def record(package, folder, choice, rows):
    entity, title, unit, author, columns, description, categories = choice
    years, series = observations(rows, entity, columns)
    period = {1: "Annual", 5: "Every five years", 10: "Decennial"}[years[1] - years[0]]
    key = package["id"]
    subjects = TAGS.get(key, []) + [t for t in package["owidTags"] if t != "Uncategorized"]
    subjects.extend(name for name in columns.values() if len(name) >= 3)
    place = "World" if entity == "Global" else entity
    if not description:
        first = series[0]
        values = first["values"]
        lowest, highest = min(values), max(values)
        low, high = years[values.index(lowest)], years[values.index(highest)]
        scope = "Worldwide" if place == "World" else place
        label = f" ({first['name']})" if len(series) > 1 else ""
        description = (f"{scope}{label} · The low was {display(lowest)} in {low}. "
                       f"The high was {display(highest)} in {high}.")
    result = dict(
        id=f"owid-{key}", source="Our World in Data", title=title, author=author,
        url=BASE + quote(folder, safe=""), description=description, categories=categories,
        subjects=list(dict.fromkeys(subjects)), places=[place], start=years[0], end=years[-1],
        frequency=period, unit=unit, access="Public CSV. Check original source terms.",
        note="Archived OWID table. Coverage shown is for the selected series. "
             "See datapackage.json for credits and definitions.",
        chart={"labels": list(map(str, years)), "series": series},
    )
    if "Great Depression" in subjects and 1933 in years:
        result["chart"]["focus"] = years.index(1933)
    if key in PRIORITIES:
        result["priority"] = PRIORITIES[key]
    return result


def build(contents):
    if sha256(contents).hexdigest() != DIGEST:
        raise ValueError("OWID archive checksum changed")
    selected = selections()
    found = {}
    # The pinned archive groups its CSV and schema by folder. Stream each
    # folder together to avoid repeatedly seeking through compressed CSVs.
    with tarfile.open(fileobj=io.BytesIO(contents), mode="r|gz") as archive:
        for folder, members in itertools.groupby(archive, key=lambda m: m.name.rsplit("/", 1)[0]):
            csv_data = package = None
            for member in members:
                if member.isfile() and member.name.endswith("/datapackage.json"):
                    package = json.load(archive.extractfile(member))
                elif member.isfile() and member.name.endswith(".csv"):
                    csv_data = archive.extractfile(member).read()
            if not package or package["id"] not in selected:
                continue
            key = package["id"]
            if not csv_data or key in found:
                raise ValueError(f"Missing or ambiguous OWID data for {key}")
            with io.TextIOWrapper(io.BytesIO(csv_data), "utf-8-sig", newline="") as f:
                found[key] = record(package, folder.split("/")[-1], selected[key], csv.reader(f))
    # A changed schema or a shifted zero-based column must not silently
    # reassign food expenditure, employment or working hours.
    for key, label, year, expected in [
        (2659, "All food", "1933", 25),
        (2825, "Jones", "1929", 48),
        (2825, "BLS", "1933", 38.1),
        (464, "Agriculture", "1933", 8438000),
        (292, "Exports", "1913", 100),
        (699, "Wheat", "1900", 100),
    ]:
        chart = found[key]["chart"]
        values = next(s["values"] for s in chart["series"] if s["name"] == label)
        if values[chart["labels"].index(year)] != expected:
            raise ValueError(f"Unexpected {label} entry for {year} in {key}")
    return [found[k] for k in selected]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Path to the pinned OWID tar.gz for offline builds")
    args = parser.parse_args()
    if args.archive:
        data = args.archive.read_bytes()
    else:
        with urlopen(ARCHIVE, timeout=120) as response:
            data = response.read()
    from link_only import link_only
    items = link_only(build(data))
    dest = Path(__file__).with_name("owid.json")
    dest.write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
    print(len(items), "datasets,", dest.stat().st_size, "bytes")
