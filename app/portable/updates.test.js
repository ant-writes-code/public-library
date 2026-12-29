import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInThisContext } from 'node:vm'

const source = ['feeds.js', 'updates.js', 'search.js']
  .map(name => readFileSync(new URL(name, import.meta.url), 'utf8')).join('\n')
const { checkFeeds, due, standardEditions, updatedCatalog, makeSearch } =
  runInThisContext(source + '\n;({checkFeeds, due, standardEditions, updatedCatalog, makeSearch})')
const day = 86400000, now = day * 100
const publisher = {
  owner: {login: 'standardebooks'}, name: 'italo-svevo_confessions-of-zeno_beryl-de-zoete',
  homepage: 'https://standardebooks.org/ebooks/italo-svevo/confessions-of-zeno/beryl-de-zoete',
  description: 'Epub source for the Standard Ebooks edition of Confessions of Zeno, by Italo Svevo. Translated by Beryl De Zoete'
}
const rules = {names: {}, categories: {romance: 'Romance'}, languages: {en: 'English'},
  aliases: {'janeausten|orgulloyprejuicio': 'prideandprejudice'}, lv: [8]}

test('checks each source weekly and retries only failed sources after a day', async () => {
  const state = {checked: {lv: now, film: now}, failed: {}}
  const requested = due(state, now)
  assert.deepEqual(requested, ['pg', 'se'])
  const rows = await checkFeeds(state, {pg: new Set(), se: new Set()}, requested, now,
    async url => url.includes('/orgs/') ? JSON.stringify([publisher]) : 'truncated')
  assert.deepEqual(rows, [['se', 'italo-svevo/confessions-of-zeno/beryl-de-zoete',
    'Confessions of Zeno', 'Italo Svevo', 'Beryl De Zoete']])
  assert.deepEqual(due(state, now + day - 1), [])
  assert.deepEqual(due(state, now + day), ['pg'])
  assert.deepEqual(due(state, now + 7 * day), ['pg', 'lv', 'se', 'film'])
})

test('only accepts recognizable publisher listings and provider URLs', () => {
  const invalid = [{...publisher, homepage:'https://elsewhere.test/ebooks/title'},
    {...publisher, name: 'unrelated'}, {...publisher, owner: {login: 'other'}}]
  assert.throws(() => standardEditions(invalid, new Set()), /format/)
  const known = new Set(['italo-svevo/confessions-of-zeno/beryl-de-zoete'])
  assert.deepEqual(standardEditions([publisher, ...invalid], known), [])
})

test('retains the first ID, alternative languages, credits and categories when an edition matches', () => {
  const books = []
  const catalog = updatedCatalog(books, rules)
  const audio = ['lv', 42, 'recording', 'Pride and Prejudice (Version 2)', 'Jane Austen',
    'English', 'Romance', 600, 3]
  const pg = ['pg', 99000, 'Pride and Prejudice', 'Austen, Jane, 1775-1817; Evans, Ann [Editor]',
    'en', '', 'Love stories', '2027-01-01']
  const spanish = ['lv', 43, 'reading', 'Orgullo y prejuicio', 'Jane Austen', 'Spanish', '', 900, 6]
  const duplicateSlug = [...audio]
  duplicateSlug[1] = 44
  assert.equal(catalog.add([audio]), 1)
  assert.equal(catalog.add([pg, spanish, duplicateSlug, pg]), 2)
  assert.equal(books.length, 1)
  assert.equal(books[0].id, 'lvrecording')
  assert.equal(books[0].editions[0].editor, 'Ann Evans')
  assert.equal(books[0].audio, 2)
  assert.deepEqual(books[0].languages, ['English', 'Spanish'])
  assert.deepEqual(books[0].categories, ['Romance'])
  const find = makeSearch(books)
  assert.equal(find({q: 'Orgullo', language: 'Spanish'}).total, 1)
  assert.equal(find({voice: 'solo'}).total, 0)
  assert.equal(find({voice: 'multi'}).total, 0)
  assert.equal(find({q: 'Ann Evans'}).total, 1)
})

test('separates unknown and distinct authors and orders works by addition', () => {
  const books = []
  const catalog = updatedCatalog(books, rules)
  const row = (id, author) => ['pg', id, 'Stories', author, 'en', '', '', '2026-01-01']
  catalog.add([row(1, 'Anonymous'), row(2, 'Anonymous'), row(3, 'Austen, Jane'), row(4, 'James, Henry')])
  assert.deepEqual(makeSearch(books)({sort:'recent'}).books.map(b => b.id), ['pg4', 'pg3', 'pg2', 'pg1'])
})

function filmFeed(changes) {
  // The feed describes its own column order. Extra columns must be ignored.
  const film = {id: 'dawn_1', year: 1930, director: 'Jane West', title: 'Dawn',
    url: 'https://elsewhere.test/', minutes: 10, votes: 200, contentType: 'silent-film',
    playable: 1, noRecommend: 0, genres: 'Comedy|Romance'}
  const fields = Object.keys(film)
  const row = item => fields.map(key => item[key])
  const items = changes.map(change => row({...film, ...change}))
  const known = row({...film, id: 'known'})
  while (items.length < 30000) items.push(known)
  return {fields, items, count: items.length}
}

test('film updates accept playable early cinema, using only safe archive IDs', async () => {
  const feed = filmFeed([{}, {id: 'known'}, {id: '../other'}, {id: 'url?redirect=other'},
    {year: 1894}, {year: 1931}, {minutes: 9}, {votes: 199}, {votes: '200'}, {director: ' '},
    {playable: 0}, {noRecommend: 1}, {contentType: 'trailer'},
    {id: 'night', title: 'Night', year: 1895, contentType: 'feature-film', genres: null}])
  const state = {checked: {}, failed: {}}
  const rows = await checkFeeds(state, {film: new Set(['known'])}, ['film'], now,
    async () => JSON.stringify(feed))
  assert.deepEqual(state.checked, {film: now})
  assert.deepEqual(rows, [
    ['film', 'dawn_1', 'Dawn', 'Jane West', 1930, 10, true, 'Comedy|Romance'],
    ['film', 'night', 'Night', 'Jane West', 1895, 10, false, '']
  ])
  const books = []
  const catalog = updatedCatalog(books, rules)
  assert.throws(() => catalog.add([...rows, ['film', '../other']]))
  assert.equal(books.length, 0)
  assert.equal(catalog.add(rows), 2)
  assert.equal(books[0].videos[0].url, 'https://archive.org/details/dawn_1')
  assert.equal(books[0].videos[0].seconds, 600)
  assert.equal(books[1].videos[0].label, 'Feature film')
  assert.equal(makeSearch(books)({category: 'Romance', format: 'video'}).total, 1)
})

test('truncated or incompatible film feeds preserve the previous successful check', async () => {
  const feed = filmFeed([{}])
  for (const bad of [{...feed, items: [[], ...feed.items.slice(1)]},
    {...feed, count: feed.count + 1}, {...feed, fields: ['id']}, {...feed, items: [], count: 0}]) {
    const state = {checked: {film: day}, failed: {}}
    const rows = await checkFeeds(state, {film: new Set()}, ['film'], now, async () => JSON.stringify(bad))
    assert.deepEqual(rows, [])
    assert.deepEqual(state, {checked: {film: day}, failed: {film: now}})
  }
})

test('film uploads deduplicate across refreshes while remakes and books stay separate', () => {
  const books = []
  const film = ['film', 'dawn', 'Dawn', 'Jane West', 1928, 60, true, 'Comedy']
  const book = ['pg', 20, 'Dawn', 'West, Jane', 'en', '', '', '2026-01-01']
  const copy = ['film', 'dawn-copy', 'DAWN', 'Jane WEST', ...film.slice(4)]
  const remake = ['film', 'dawn-1930', 'Dawn', 'Jane West', 1930, ...film.slice(5)]
  assert.equal(updatedCatalog(books, rules).add([film, film]), 1)
  const catalog = updatedCatalog(books, rules)
  assert.ok(catalog.known.film.has('dawn'))
  assert.equal(catalog.add([book, film, copy, remake]), 2)
  assert.deepEqual(books.map(b => b.id), ['ia-dawn', 'pg20', 'ia-dawn-1930'])
  assert.deepEqual(books.map(b => b.ebook), [0, 1, 0])
})

test('a newly published book cannot merge with a dataset of the same title and creator', () => {
  const books = [{dataset: {source: 'FRED'}, id: 'fred-gdp', title: 'Production', author: 'Jane West',
    editions: [], recordings: []}]
  const feed = updatedCatalog(books, rules)
  feed.add([['pg', 381, 'Production', 'West, Jane', 'en', '', '', '2026-01-01']])
  assert.equal(books[0].editions.length, 0)
  assert.deepEqual(books.map(b => b.id), ['fred-gdp', 'pg381'])
})

test('weekly book updates leave identically titled works of art separate', () => {
  const books = [{art: {source: 'Museum'}, id: 'met-1', title: 'Portrait', author: 'Jane West',
    editions: [], recordings: []}]
  const feed = updatedCatalog(books, rules)
  feed.add([['pg', 381, 'Portrait', 'West, Jane', 'en', '', '', '2026-01-01']])
  assert.deepEqual(books.map(b => b.id), ['met-1', 'pg381'])
  assert.equal(books[0].editions.length, 0)
})
