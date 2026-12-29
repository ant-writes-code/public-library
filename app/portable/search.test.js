import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInThisContext } from 'node:vm'

// Exercise the same classic JS function used by the portable page's worker.
const makeSearch = runInThisContext(readFileSync(new URL('search.js', import.meta.url), 'utf8') + '\nmakeSearch')
const english = { language: 'English', source: 'Project Gutenberg', label: 'Text' }
const solo = { language: 'English', source: 'LibriVox', label: 'Version 3', reader_count: 1, narrators: ['Karen Savage'] }
const french = { language: 'French', source: 'LibriVox', label: 'Version 4', reader_count: 3, narrators: [] }
const defaults = {
  year: null, cover: false, categories: ['Classics'], subjects: [], description: '',
  editions: [english], recordings: [], pick: null, ebook: 1, audio: 0
}
const find = makeSearch([
  {...defaults, title: 'Pride and Prejudice', id: 'a', downloads: 12, pick: 1, author: 'Jane Austen',
    audio: 2, recordings: [solo, french]},
  {...defaults, title: 'Jane Eyre', id: 'b', downloads: 10, pick: 0, author: 'Charlotte Brontë'},
  {...defaults, title: 'Frankenstein', id: 'c', downloads: 20, author: 'Mary Shelley',
    categories: ['Classics', 'Science Fiction']}
])
const ids = params => find(params).books.map(book => book.id)

test('matches prefix terms across title, author and narrator', () => {
  assert.deepEqual(ids({q: 'Kare savage jane'}), ['a'])
  assert.deepEqual(ids({q: 'bronte'}), ['b'])
  assert.deepEqual(ids({q: 'jane'}), ['b', 'a'])
  assert.equal(find({q: 'frankenstien'}).suggestion, 'frankenstein')
  assert.equal(find({q: 'frankenstien', format: 'audio'}).suggestion, undefined)
})

test('applies all filters within the same version', () => {
  const options = {format: 'both', language: 'French', source: 'LibriVox'}
  assert.deepEqual(ids({...options, voice: 'multi'}), ['a'])
  assert.deepEqual(ids({...options, voice: 'solo'}), [])
  assert.deepEqual(ids({...options, format: 'ebook'}), [])
  assert.deepEqual(ids({...options, source: 'Project Gutenberg'}), [])
  assert.deepEqual(ids({format: 'ebook', category: 'Science Fiction'}), ['c'])
})

test('handles source order, pagination and saved IDs', () => {
  assert.deepEqual(ids({picks: '1'}), ['b', 'a'])
  assert.deepEqual(ids({skipPicks: '1'}), ['c'])
  assert.deepEqual(ids({ids: JSON.stringify(['a', 'c'])}), ['c', 'a'])
  assert.deepEqual(ids({ids: '[]'}), [])
  assert.deepEqual(ids({sort: 'title', offset: 1, limit: 1}), ['b'])
  assert.equal(find({limit: '1'}).total, 3)
  assert.equal('editions' in find({}).books[0], false)
})

test('course lectures and archive copies yield one card per work with cross-format previews', () => {
  const video = {...defaults, editions: [], ebook: 0, subjects: ['Great Depression']}
  const course = {...video, id: 'course', title: 'Financial Markets', author: 'Robert Shiller',
    kind: 'Course', priority: 1, year: 2008, videos: [
      {source: 'Open Yale Courses', language: 'English', label: 'Course introduction'},
      {source: 'Open Yale Courses', language: 'English', label: 'Investor behavior and the crash'}]}
  const film = {...video, id: 'film', title: 'The River', author: 'Pare Lorentz',
    kind: 'Documentary', year: 1938, videos: [
      {source: 'Library of Congress', language: 'English', label: 'Original'},
      {source: 'Internet Archive', language: 'French', label: 'French version'}]}
  const book = {...defaults, id: 'book', title: 'The Great Depression', author: 'Ann Smith'}
  const lookup = makeSearch([film, course, book])
  const result = lookup({q: 'Great Depression', group: '1'})
  assert.equal(result.total, 3)
  assert.equal(result.groups.video.total, 2)
  assert.equal(result.groups.books.total, 1)
  assert.deepEqual(result.groups.books.books.map(b => b.id), ['book'])
  const lecture = lookup({q: 'shiller investor crash', kind: 'Course'})
  assert.equal(lecture.total, 1)
  assert.equal(lecture.books[0].videoCount, 2)
  assert.equal(lecture.books[0].provider, 'Open Yale Courses')
  assert.equal(lookup({q: 'river', source: 'Internet Archive', language: 'English'}).total, 0)
  assert.equal(lookup({q: 'river', source: 'Internet Archive', language: 'French'}).total, 1)
  assert.equal(lookup({format: 'video', voice: 'solo'}).total, 0)
  assert.equal(lookup({format: 'video', group: '1', q: 'great depression'}).groups, undefined)
  assert.deepEqual(lookup({format: 'video'}).books.map(b => b.id), ['course', 'film'])
  assert.deepEqual(lookup({format: 'video', sort: 'oldest'}).books.map(b => b.id), ['film', 'course'])
  assert.deepEqual(lookup({format: 'books'}).books.map(b => b.id), ['book'])
})

test('data coverage, locations and observation years work across all three search groups', () => {
  const chart = {labels: ['1930', '1940'], series: [{name: 'Oklahoma', values: [100, 82.5]}]}
  const dataset = {chart, contexts: [{name: 'The Great Depression'}], source: 'Census Bureau',
    places: ['United States', 'Oklahoma'], start: 1930, end: 1940, observationYears: [1930, 1940], frequency: 'Decennial', unit: 'Index'}
  const subject = {subjects: ['The Great Depression'], title: 'Dust Bowl', author: 'Researcher'}
  const lookup = makeSearch([
    {...defaults, ...subject, id: 'written'},
    {...defaults, ...subject, ebook: 0, editions: [], kind: 'Documentary', id: 'video'},
    {...defaults, ...subject, ebook: 0, editions: [], dataset, priority: 2, id: 'historical'},
    {...defaults, ...subject, subjects: [], ebook: 0, editions: [], id: 'modern',
      dataset: {...dataset, source: 'IPUMS NHGIS', start: 2010, end: 2020, observationYears: [2010, 2020], contexts: [], chart: undefined}}
  ])
  const query = {q: 'Great Depression', group: '1'}
  const result = lookup(query)
  assert.equal(result.total, 3)
  assert.deepEqual(Object.keys(result.groups).sort(), ['books', 'dataset', 'video'])
  assert.equal(result.groups.dataset.chartTotal, 1)
  assert.equal(result.groups.dataset.books[0].dataset.chart.series[0].values[1], 82.5)
  assert.equal(lookup({...query, format: 'dataset'}).groups, undefined)
  assert.equal(lookup({format: 'books'}).total, 1)
  assert.equal(lookup({format: 'dataset', source: 'IPUMS NHGIS', year: '2020', preview: '1'}).total, 0)
  assert.equal(lookup({format: 'dataset', place: 'Oklahoma', frequency: 'Decennial', year: '1940'}).total, 1)
  assert.equal(lookup({format: 'dataset', language: 'English'}).total, 0)
  assert.equal(lookup({q: 'Oklahoma 1934'}).total, 0)
  assert.equal(lookup({q: 'Oklahoma 1930'}).total, 1)
  assert.equal(lookup({format: 'dataset', sort: 'newest'}).books[0].id, 'modern')
})

test('dataset search samples charts and links independently and paginates each section', () => {
  const subject = {title: 'Railroads', author: 'Historian'}
  const data = {source: 'Our World in Data', start: 1930, end: 1931, places: ['United States'],
    frequency: 'Annual', unit: 'Index', contexts: [], url: 'https://ourworldindata.org/'}
  const chart = {labels: ['1930', '1931'], series: [{name: 'Railroads', values: [100, 93]}]}
  // All links sort ahead of the charts. Sampling the combined list first
  // would therefore hide every chart.
  const entries = ['link', 'plot'].flatMap(kind => [1, 2, 3, 4].map(n => ({
    ...defaults, ...subject, id: kind + n, title: 'Railroads ' + kind + n, ebook: 0, editions: [],
    dataset: kind === 'link' ? data : {...data, chart}
  })))
  const search = makeSearch([...entries, {...defaults, ...subject, id: 'book'}])
  const params = {q: 'Railroads', sort: 'title', format: 'dataset', split: '1', limit: '2'}
  const shelf = search(params)
  const keys = result => result.books.map(b => b.id)
  assert.equal(shelf.total, 8)
  assert.equal(shelf.chartTotal, 4)
  assert.deepEqual(keys(shelf), ['plot1', 'plot2', 'link1', 'link2'])
  const group = search({q: params.q, sort: 'title', group: '1'}).groups.dataset
  assert.equal(group.total, 8)
  assert.equal(group.chartTotal, 4)
  assert.deepEqual(keys(group), ['plot1', 'plot2', 'plot3', 'link1', 'link2', 'link3'])
  const links = search({...params, preview: 'links', offset: '2'})
  assert.equal(links.total, 4)
  assert.deepEqual(keys(links), ['link3', 'link4'])
  assert.ok(links.books.every(b => b.dataset.url && !b.dataset.chart))
  assert.deepEqual(keys(search({...params, preview: '1', offset: '2'})), ['plot3', 'plot4'])
  const saved = search({...params, ids: ['link2', 'link4']})
  assert.equal(saved.total, 2)
  assert.equal(saved.chartTotal, 0)
  assert.deepEqual(keys(saved), ['link2', 'link4'])
})

test('topics respect filters and include new works without crossing word or field boundaries', () => {
  const dictionary = {
    qualifiers: ['history'],
    aliases: {'wwi':0, 'world war i':0, 'wwii':1},
    topics: [
      {name:'World War I', phrases:['world war i','world war 1914 1918'], exclude:[], related:['WWII']},
      {name:'World War II', phrases:['world war ii'], exclude:[], related:['WWI']}
    ]
  }
  const work = {...defaults, author:'Historian', recent:1}
  const lookup = makeSearch([
    {...work, id:'b', title:'Z Letters', _topics:[[0, 1000, '']]},
    {...work, id:'c', title:'A Diary', subjects:['History — World War, 1914-1918']},
    {...work, id:'d', title:'World War II'},
    {...work, id:'e', title:'World War', subjects:['I remember']}
  ], dictionary)
  const names = params => lookup(params).books.map(b=>b.id)
  assert.deepEqual(names({q:'WWI'}), ['b', 'c'])
  assert.deepEqual(names({q:'the World War I', sort:'title'}), ['c', 'b'])
  assert.deepEqual(names({q:'WWI history'}), ['c'])
  assert.deepEqual(names({q:'WWI', keywords:'1'}), [])
  assert.deepEqual(names({q:'WWII'}), ['d'])
  assert.deepEqual(names({q:'WWI', ids:['d']}), [])
  assert.deepEqual(lookup({q:'WWI'}).topic.related, ['WWII'])
})

test('artwork has its own group, filters, museum impressions and Wikidata terms', () => {
  const work = {...defaults, author: 'A. Artist', title: 'The Garden', id: 'print', cover: true,
    editions: [], ebook: 0, year: 1810, priority: 1, art: {source: 'Gallery', movements: ['Romanticism'],
      medium: 'Print', country: 'France', publicDomain: true, wikidata: 'Q124', alternate: [{source: 'Museum'}]}}
  const search = makeSearch([work,
    {...work, id: 'painting', priority: 2, year: null, cover: false, art: {source: 'Gallery', movements: [], medium: 'Painting'}},
    {...defaults, id: 'book', title: 'The Garden of Eden', author: 'John'}])
  const groups = search({q: 'Garden', group: '1'}).groups
  assert.equal(groups.books.total, 1)
  assert.equal(groups.art.total, 2)
  assert.deepEqual(search({format: 'books'}).books.map(b => b.id), ['book'])
  assert.equal(search({format: 'art', language: 'English'}).total, 0)
  const filters = {artist: 'A. Artist', medium: 'Print', country: 'France', source: 'Museum',
    movement: 'Romanticism', period: '1800-1899', rights: 'public', illustrated: '1'}
  assert.deepEqual(search(filters).books.map(b => b.id), ['print'])
  assert.equal(search({format: 'art', q: 'Q124 Museum'}).total, 1)
  assert.equal(search({format: 'art', period: '1900-1949'}).total, 0)
  assert.equal(search({medium: 'Painting', illustrated: '1'}).total, 0)
  assert.equal(search({medium: 'Painting', rights: 'public'}).total, 0)
})

test('subject area membership survives two refreshes and respects topic matches and legacy shelves', () => {
  const rules = {
    areas: [{slug:'literature', tags:['Classics']}, {slug:'performing', tags:[], videoKinds:['Film']}],
    topics: [{name:'Jane Austen', kind:'Person', phrases:['jane austen'], exclude:[], areas:['people', 'literature']}],
    aliases: {'jane austen':0}, qualifiers:[],
  }
  const freshlyAdded = {...defaults, title:'Emma', id:'novel', author:'Jane Austen', recent:1}
  const books = [freshlyAdded,
    {...defaults, id:'adaptation', title:'Emma', kind:'Film', author:'Director', recent:2, ebook:0},
    {...defaults, id:'other', title:'Emma', author:'Anonymous', _areas:['life']}]
  for (let i=0; i<2; i++) {
    const lookup = makeSearch(books, rules)
    assert.equal(lookup({area:'people'}).total, 1)
    assert.equal(lookup({area:'performing'}).total, 1)
    assert.equal(lookup({area:'literature', format:'video'}).books[0].id, 'adaptation')
    assert.equal(lookup({area:'literature', group:'1'}).groups.books.total, 1)
    assert.equal(lookup({category:'Classics', group:'1'}).groups.video.total, 1)
    assert.equal(lookup({area:'life', q:'Jane Austen'}).total, 0)
    assert.equal(lookup({area:'unknown'}).total, 0)
    assert.deepEqual(freshlyAdded._topics, [[0,630,'By the creator']])
    assert.deepEqual(freshlyAdded._areas, ['literature','people'])
  }
})
