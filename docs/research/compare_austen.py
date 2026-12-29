"""Compare pinned public Pride and Prejudice samples. Python 3.10+, no packages.

Run python3 compare_austen.py to print JSON. Uses GitHub snapshots, not live
catalogs. Downloads text and metadata only (including a source tree for the
EPUB). The nine audio records are a hand-selected sample, not a catalog count.
"""
from collections import Counter
from itertools import combinations
import io
import json
import re
import tarfile
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

SE = 'standardebooks/jane-austen_pride-and-prejudice'
SE_REV = '91ffbebc833e7e4d06730afbb81a6024dc92e7cc'
LV = 'smwa/wistfulbooks/d78f21372ddd74eae1c31b3976150db695766c7d/catalog/books/'
PG = {
    '1342': ('81db45c9c48c592f0b77f01fc59e677ad0a5634e', '1342-0.txt'),
    '42671': ('eb6e7f3ab94b31f44bd9a644514e97f6c3d93663', '42671.txt'),
}
SLUGS = [
    'pride-and-prejudice-by-jane-austen',
    'pride-and-prejudice-by-jane-austen-solo-project',
    'pride-and-prejudice-by-jane-austen-2',
    'pride-and-prejudice-solo-version-3-by-jane-austen',
    'pride-and-prejudice-v-4-by-jane-austen',
    'pride-and-prejudice-by-jane-austen-3',
    'orgullo-y-prejuicio1-by-jane-austen',
    'orgullo-y-prejuicio-vol-2-by-jane-austen',
    'pride-and-prejudice-a-play-by-mary-keith-medbery-mackaye',
]


def fetch(url):
    req = Request(url, headers={'User-Agent': 'Library-Austen-Comparison/1.0'})
    with urlopen(req, timeout=40) as response:
        return response.read()


def standard_ebooks():
    url = f'https://codeload.github.com/{SE}/tar.gz/{SE_REV}'
    with tarfile.open(fileobj=io.BytesIO(fetch(url)), mode='r:gz') as archive:
        base = f'jane-austen_pride-and-prejudice-{SE_REV}/src/epub/'

        def read_xml(path):
            return ET.fromstring(archive.extractfile(base + path).read())

        opf = read_xml('content.opf')
        sources = [s.text for s in opf.findall('.//{*}source')]
        chapters = []
        for n in range(1, 62):
            doc = read_xml(f'text/chapter-{n}.xhtml')
            chapters.extend(''.join(p.itertext()) for p in doc.findall('.//{*}p'))
    return ' '.join(chapters), sources


def phrases(text):
    # Bound the body of this specific novel. Keep internal headings in PG.
    text = text[text.index('It is a truth universally acknowledged'):]
    text = text[:text.index('uniting them.') + len('uniting them.')]
    words = re.findall('[a-z]+', text.lower())
    return {tuple(words[i:i+5]) for i in range(len(words)-4)}


def audio(slug):
    path = LV + slug + '.json'
    book = json.loads(fetch('https://raw.githubusercontent.com/' + path))
    tracks = book['sections']
    ids = Counter(r for track in tracks for r in track['readers'])
    return {
        'snapshot': 'https://github.com/' + path.replace('wistfulbooks/', 'wistfulbooks/blob/'),
        'title': book['title'], 'language': book['language'],
        'read_by': [p['name'] for p in book['supporters'] if p['role'] == 'Read by'],
        'section_count': len(tracks), 'sections_per_reader_id': dict(ids),
        'sections_without_reader_ids': sum(not t['readers'] for t in tracks),
        'listed_seconds': book['duration'],
        'summed_seconds': sum(t['duration'] for t in tracks),
    }


def main():
    text, sources = standard_ebooks()
    sets = {'Standard Ebooks': phrases(text)}
    provenance = {'Standard Ebooks': f'https://github.com/{SE}/tree/{SE_REV}'}
    for number, (revision, file) in PG.items():
        repo = f'GITenberg/Pride-and-Prejudice_{number}'
        label = f'Gutenberg {number}'
        provenance[label] = f'https://github.com/{repo}/blob/{revision}/{file}'
        url = f'https://raw.githubusercontent.com/{repo}/{revision}/{file}'
        sets[label] = phrases(fetch(url).decode('utf-8'))
    scores = {}
    for a, b in combinations(sets, 2):
        scores[f'{a} vs {b}'] = round(len(sets[a] & sets[b]) / len(sets[a] | sets[b]), 8)
    print(json.dumps({
        'text_snapshots': provenance, 'standard_ebooks_declared_sources': sources,
        'unique_five_word_sequences': {name: len(s) for name, s in sets.items()},
        'five_word_jaccard_similarity': scores,
        'selected_audio_snapshots': [audio(slug) for slug in SLUGS],
    }, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
