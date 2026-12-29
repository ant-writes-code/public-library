"""Rebuild archive.json from three fixed, metadata-only GitHub snapshots."""

import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen

WATCH = 'bhwilkoff/Archive-Watch/24ef384b7d96ddde04e3b1fb3608394b6c777f87/'
PRELINGER = 'yardenac/prelinger/656c15bccd586ddc2276b9fc9bcbe06279a84ebb/'
FILES = {
    'films.json': (WATCH + 'catalog-index.json', '8d5f03c27f432c983a5861ee11023c1b3ceb1c025bd494fd0ee9e51def87b74c'),
    'lang.json': (WATCH + 'tools/.language_cache.json', '1ba43c418672bb639ed85d37dbb90ae62de47d6557800caf14027b65e6bc8685'),
    'prelinger-data.json': (PRELINGER + 'all.json', '37c6172decad6fc797c8519f2e6ddb589d0a776ac02b6781846dd5b22492a9ec'),
}


def read(name, directory):
    path, checksum = FILES[name]
    if directory:
        data = (directory / name).read_bytes()
    else:
        with urlopen('https://raw.githubusercontent.com/' + path, timeout=90) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f'Unexpected snapshot for {name}')
    return json.loads(data)


# Work-level commentary and search terms. Titles, years, credits and running
# times come from the indexes unless a byline or display title is specified.
# Tag adaptations by the original writer without conflating film and book.
ADAPTATIONS = {
    'hamlet-1921': 'William Shakespeare',
    'silent-romeo-und-julia-im-schnee': 'William Shakespeare',
    'frankenstein-1910-1080p-hd-2017-restoration': 'Mary Wollstonecraft Shelley',
    'sherlock-holmes-1916': 'Arthur Conan Doyle',
    'sherlock-holmes-1922-by-albert-parker': 'Arthur Conan Doyle',
    'SherlockHolmesAndTheSecretWeapon1943': 'Arthur Conan Doyle',
    'BillSpragueCollection-OLIVERTWISTPUBLICDOMAIN': 'Charles Dickens',
    '1915_20230911': 'Lewis Carroll',
}
DEPRESSION = {
    'plow_that_broke_the_plains': (
        'Dust Bowl|Great Plains|drought|soil erosion|farming|Resettlement Administration',
        'Pare Lorentz traces how plowing the grasslands left the Great Plains vulnerable to drought and dust storms.'),
    'gov.fdr.257': (
        'Franklin D. Roosevelt|FDR|New Deal|government|relief',
        'A compilation of period footage covering Franklin D. Roosevelt and the federal response to the Depression.'),
    'my-man-godfrey-4-k': (
        'screwball comedy|poverty|homelessness|class|William Powell|Carole Lombard',
        'A socialite on a scavenger hunt recruits a man living in a New York shantytown as her family’s butler.'),
    'WeWorkAg1930': (
        'New Deal|WPA|Works Progress Administration|African American history|employment|Federal Theatre Project',
        'A government film presents the WPA’s work with Black Americans, including footage of the Federal Theatre Project.'),
    'sIvanBes1938_2': (
        'South Dakota|Britton|home movies|everyday life|small towns|1930s',
        'Ivan Besse filmed everyday life in Britton, South Dakota, in 1938 and 1939. The archive divides this collection into ten parts.'),
    'ValleyTown-AStudyOfMachinesAndMen': (
        'Pennsylvania|steelworkers|unemployment|labor|automation|industry',
        'In a Pennsylvania steel town, machines replace workers. The film follows what happens to the families who depended on those jobs.'),
    '1933-03-09_President_Roosevelts_Emergency_Bank_Bill': (
        'New Deal|Franklin D. Roosevelt|FDR|banks|banking crisis|Emergency Banking Act|Congress',
        'A brief newsreel reports on Congress passing the Emergency Banking Act in March 1933.'),
    '1933-03-05_Extra_Special_Roosevelt_Inaugurated': (
        'New Deal|Franklin D. Roosevelt|FDR|inaugural address|inauguration',
        'Newsreel coverage of Franklin D. Roosevelt taking office during the banking crisis of 1933.'),
    'WorkPays1937': (
        'New Deal|WPA|Works Progress Administration|public works|unemployment',
        'A two-part case for government employment programs, made by the agency responsible for the projects.'),
    'mt-mtt-474u': ('Dust Bowl|drought|Great Plains|agriculture', 'News footage of the Dust Bowl in the United States.'),
    'National1933': ('New Deal|NRA|National Recovery Administration|Jimmy Durante', 'A promotional short for the National Recovery Administration.'),
    'TheCity_201505': ('urban planning|housing|New York World’s Fair|industry', 'A film made for the 1939 New York World’s Fair contrasts life in industrial cities with a proposed model for planned communities.'),
    'ItHappen1937_2': ('Pennsylvania|Norristown|business|local history|advertising', 'A promotional portrait of the people and businesses of Norristown, near Philadelphia.'),
    'ManAgain1937': ('New Deal|WPA|floods|Ohio River|disaster relief', 'WPA workers help people displaced by the Ohio River flood of 1937.'),
    'YourSoci1940': ('New Deal|Social Security|retirement|insurance', 'An early explanation of how Social Security benefits worked.'),
    'BetterHo1935': ('New Deal|housing|mortgages|National Housing Act', 'A promotional newsreel explains federal housing policy to builders and homeowners.'),
    'Financin1935': ('finance|loans|consumer credit|advertising', 'A lender promotes installment loans to American families in the 1930s.'),
    'ShockTro1938': ('New Deal|WPA|New England|hurricane|disaster relief', 'A federal account of the response to the 1938 New England hurricane.'),
    'Rainfort1937': ('New Deal|WPA|Dust Bowl|conservation|drought', 'The first part of a WPA documentary on drought and efforts to conserve soil and water.'),
    'TennesseeValley1936': ('New Deal|Tennessee Valley Authority|TVA|electricity|infrastructure', ''),
    'CivilianConservationCorps1935': ('New Deal|Civilian Conservation Corps|CCC|conservation|employment', ''),
    'TheGreatDepression_827': ('New Deal|animation|Workers Film and Photo League', ''),
    'SocialSecurityForThePeople1939': ('New Deal|Social Security|insurance', ''),
    'RebuildingIndianCountry1933': ('New Deal|Civilian Conservation Corps|Native American history|conservation', ''),
    'people-of-the-cumberland-1937': ('Tennessee|labor|education|Highlander Folk School', ''),
    'and-so-they-live-1940': ('Appalachia|Kentucky|poverty|rural education', ''),
    '1933-04-17_Protest_By_School_Teachers': (
        'education|labor|protest|unpaid wages',
        'Newsreel coverage of a mass demonstration demanding back pay for teachers.'),
    '1935-04-24_2200_Men_Out_On_Strike': ('industry|labor|automobiles|strike', ''),
    '1934-06-27_President_Reports_To_Nation': ('New Deal|Franklin D. Roosevelt|FDR|economic recovery', ''),
    '1933-10-23_President_Outlines_Recovery_Progress': ('New Deal|Franklin D. Roosevelt|FDR|economic recovery', ''),
}

PICKS = [
    'plow_that_broke_the_plains', 'gov.fdr.257', 'my-man-godfrey-4-k', 'WeWorkAg1930',
    'sIvanBes1938_2', 'ValleyTown-AStudyOfMachinesAndMen', 'metropolis_202511',
    'his_girl_friday', 'the-general-1926-remux-1080p-dts-hd-ma-51-x264', 'manwithcamera4k',
    'Brzdac1921', '1933-03-09_President_Roosevelts_Emergency_Bank_Bill',
    'TheCity_201505', 'a-trip-to-the-moon-1902-tmdbid-775', 'TheStranger720p',
]

# Related parts and alternate copies are grouped only after an individual review.
LINKS = {
    'sIvanBes1938_2': ['sIvanBes1938' + ('' if n == 1 else f'_{n}')
                       for n in (2, 3, 4, 1, 5, 6, 7, 8, 9, 10)],
    'ItHappen1937_2': ['ItHappen1937_2', 'ItHappen1937_3'],
    'WorkPays1937': ['WorkPays1937', 'WorkPays1937_2'],
    'PostwarG': ['PostwarG', 'PostwarG_2', 'PostwarG_3', 'PostwarG_4'],
    'VoiceofV1944': ['VoiceofV1944', 'VoiceofV1944_2'],
    'WeWorkAg1930': ['WeWorkAg1930', 'we-work-again-1937_202506'],
    'National1933': ['National1933', '0169_National_Recovery_Administration_NRA_Promo_10_43_59_00'],
}
CREDITS = {
    'gov.fdr.257': 'Franklin D. Roosevelt Presidential Library',
    'sIvanBes1938_2': 'Ivan Besse',
    'TheCity_201505': 'Ralph Steiner and Willard Van Dyke',
    'WeWorkAg1930': 'Works Progress Administration',
    'WorkPays1937': 'Works Progress Administration',
    'the-general-1926-remux-1080p-dts-hd-ma-51-x264': 'Clyde Bruckman and Buster Keaton',
}
TITLES = {
    'gov.fdr.257': 'FDR Compilation 2: Great Depression and New Deal',
    'sIvanBes1938_2': 'Britton, South Dakota, 1938–39',
    'ItHappen1937_2': 'It Happened in Norristown',
    'WorkPays1937': 'Work Pays America',
}
CLASSICS = """
the-river_1929
his_girl_friday livingDead_4k TheStranger720p detour1945HD scarlet-street-4-k
manwithcamera4k CarnivalOfSouls_823 TheLittlePrincess1939 The_Little_Shop_of_Horrors.mpeg
TerrorByNight SherlockHolmesAndTheSecretWeapon1943 TheWomanInGreen_894 the_bigamist
white.zombie.1932 the-hich-hicker-4-k salt-of-the-earth-1954 royal-wedding-1951
meet-john-4k plan-94-k Impact_1949 suddenly doa-4-k TheFlyingDeuces720p1939
""".split()
OTHER_SOURCES = {'ForHealt1941', 'the-atom-comes-to-town-1957', '79074TheRiver_201601',
                 'MarketStreet19064KScan20181016', 'memphis-4k'}
GENRES = {'Comedy': 'Humor', 'Crime': 'Mystery', 'Thriller': 'Mystery',
          'Action': 'Adventure', 'Western': 'Adventure', 'War': 'History',
          'Musical': 'Music', 'Romance': 'Romance', 'Drama': 'Drama', 'Fantasy': 'Fantasy',
          'Mystery': 'Mystery', 'Horror': 'Horror', 'Science Fiction': 'Science Fiction',
          'Adventure': 'Adventure', 'Music': 'Music', 'History': 'History'}
LANGUAGES = {
    'en': 'English', 'de': 'German', 'es': 'Spanish', 'fr': 'French', 'it': 'Italian',
    'ja': 'Japanese', 'ru': 'Russian', 'sv': 'Swedish', 'zh': 'Chinese', 'da': 'Danish',
    'nl': 'Dutch', 'cs': 'Czech', 'hu': 'Hungarian', 'pt': 'Portuguese', 'pl': 'Polish',
    'fi': 'Finnish', 'el': 'Greek', 'no': 'Norwegian', 'uk': 'Ukrainian', 'zxx': 'Silent',
}

def choose(record, previous):
    identifier, kind = record['id'], record['contentType']
    if not re.fullmatch('[a-zA-Z0-9_][a-zA-Z0-9._-]{0,128}', identifier):
        return False
    if not record['playable'] or not record['year'] or not record['minutes']:
        return False
    if identifier in DEPRESSION or identifier in PICKS or identifier in CLASSICS:
        return True
    if record['noRecommend'] or identifier in OTHER_SOURCES:
        return False
    if kind in ('silent-film', 'feature-film'):
        return (record['director'] and 1895 <= record['year'] <= 1930
                and record['minutes'] >= 10 and (record['votes'] or 0) >= 200)
    if kind == 'short-film':
        return (record['documentary'] and record['director'] and record['year'] <= 1960
                and record['minutes'] >= 10)
    if kind == 'newsreel':
        return re.match(r'\d{4}-\d\d-\d\d_', identifier) and len(record['title']) >= 16
    return (kind in ('ephemeral', 'home-movie') and previous.get('subject') and previous.get('licenseurl')
            and previous.get('creator') and previous.get('downloads', 0) > 15000 and record['minutes'] >= 4
            and not re.search(r'\b(reel|part|volume)\s', record['title'], re.I))


def make_video(identifier, record, previous, languages):
    prelinger = bool(previous)
    label = {
        'newsreel': 'Newsreel', 'silent-film': 'Silent film', 'short-film': 'Short film',
        'feature-film': 'Feature film', 'home-movie': 'Home movie', 'animation': 'Animation',
    }.get(record.get('contentType'), 'Archive copy')
    if record.get('documentary'):
        label = 'Documentary'
    if identifier == 'Rainfort1937':
        label = 'Part 1'
    if prelinger:
        licence = previous.get('licenseurl', '')
        if 'publicdomain' in licence:
            rights = 'Marked public domain in the archive snapshot'
        elif '/by-nc/3.0/us/' in licence:
            rights = 'CC BY-NC 3.0 US in the archive snapshot'
        elif '/by-sa/3.0/' in licence:
            rights = 'CC BY-SA 3.0 in the archive snapshot'
        else:
            rights = 'Check item rights'
    else:
        rights = 'Check item rights'
    if label == 'Silent film' or identifier.startswith('sIvanBes'):
        language = 'Silent'
    else:
        language = LANGUAGES.get(languages.get(identifier, {}).get('lang'), 'Unknown')
    result = dict(source='Prelinger Archives' if prelinger else 'Internet Archive',
                  url='https://archive.org/details/' + identifier, label=label, language=language,
                  rights=rights)
    if record.get('minutes'):
        result['seconds'] = record['minutes'] * 60
    return result


def build(directory):
    index = read('films.json', directory)
    languages = read('lang.json', directory)
    prelinger = {row['identifier']: row for row in read('prelinger-data.json', directory)['response']['docs']
                 if row['mediatype'] == 'movies'}
    records = {row[0]: dict(zip(index['fields'], row)) for row in index['items']}
    selected = []
    skip = {part for parts in LINKS.values() for part in parts[1:]}
    for identifier, item in records.items():
        older = prelinger.get(identifier, {})
        if identifier in skip or not choose(item, older):
            continue
        title = TITLES.get(identifier) or item['title']
        if title == 'World-Wide News Events':
            title += ' · ' + identifier[:10]
        author = CREDITS.get(identifier) or item['director']
        if not author or author == 'Unknown':
            author = ', '.join(n for n in older.get('creator', []) if n != 'Unknown')
        if not author:
            author = 'Prelinger Archives' if older else 'Internet Archive'
        videos = []
        for n, part in enumerate(LINKS.get(identifier, [identifier]), 1):
            video = make_video(part, records.get(part, {}), prelinger.get(part, {}), languages)
            if identifier in LINKS:
                if identifier in ('WeWorkAg1930', 'National1933'):
                    video['label'] = 'Archive copy ' + str(n)
                else:
                    video['label'] = 'Part ' + str(n)
            videos.append(video)
        kind = 'Film'
        if item['documentary'] or identifier in ('WeWorkAg1930', 'CivilianConservationCorps1935',
                                                  'ManAgain1937', 'TennesseeValley1936', 'ShockTro1938'):
            kind = 'Documentary'
        elif item['contentType'] in ('newsreel', 'home-movie', 'ephemeral'):
            kind = 'Historical footage'
        genres = (item['genres'] or '').split('|')
        categories = ['Classics'] if kind == 'Film' else ['History']
        categories.extend(GENRES[g] for g in genres if g in GENRES)
        subjects = [g for g in genres if g] + older.get('subject', [])
        if item['contentType'] == 'newsreel':
            subjects.append('Newsreel')
            if re.match(r'\d{4}-\d\d-\d\d_', identifier):
                videos[0]['label'] += ' · ' + identifier[:10]
        if item['contentType'] == 'silent-film':
            subjects.append('Silent cinema')
        if identifier in ADAPTATIONS:
            subjects.extend(['Literary adaptation', ADAPTATIONS[identifier]])
        if identifier in DEPRESSION:
            subjects.extend(['The Great Depression', *DEPRESSION[identifier][0].split('|')])
            categories += ['History', 'Economics']
        topical = ' '.join([title, *subjects]).casefold()
        for category, terms in {
            'Agriculture': r'farm|agricultur|dust bowl', 'Politics': r'new deal|president|election|inaugur',
            'Economics': r'banking|credit|finance|unemployment', 'Technology': r'computer|aviation|engineering',
            'Science': r'astronomy|atom(ic)?|space|physics|biology', 'Education': r'school|education',
            'Medicine': r'health|disease|medicine', 'Nature': r'conservation|forest|wildlife',
        }.items():
            if re.search(r'\b(' + terms + r')', topical):
                categories.append(category)
        if 'vietnam' in topical:
            subjects.append('Vietnam War')
        result = dict(id='ia-' + identifier, title=title, year=item['year'], author=author, kind=kind,
                      categories=list(dict.fromkeys(categories)), subjects=list(dict.fromkeys(subjects)),
                      videos=videos)
        if identifier in DEPRESSION and DEPRESSION[identifier][1]:
            result['description'] = DEPRESSION[identifier][1]
        if identifier in PICKS:
            result['priority'] = PICKS.index(identifier) + 1
        selected.append(result)
    keys = {w['id'] for w in selected}
    if any('ia-' + key not in keys for key in PICKS + list(DEPRESSION)):
        raise ValueError('Missing a selected work')
    return sorted(selected, key=lambda w: (w.get('priority', 99), w['title'].casefold(), w['id']))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--directory', type=Path, help='Read local metadata snapshots using the names in FILES.')
    works = build(cli.parse_args().directory)
    output = json.dumps(works, separators=(',', ':'), ensure_ascii=False)
    Path(__file__).with_suffix('.json').write_text(output + '\n', encoding='utf-8')
    print(f"{len(works):,} works, {sum(len(row['videos']) for row in works):,} listings")
