import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInThisContext } from 'node:vm'

const { fetchGutenberg, fetchLibriVox } = runInThisContext(
  readFileSync(new URL('feeds.js', import.meta.url), 'utf8') + '\n;({fetchGutenberg, fetchLibriVox})'
)

const header = 'id,type,issued,title,language,authors,subjects,loc_class,bookshelves\r\n'
const book = id => id + ',Text,2001-11-01,Book,en,Author,,,\n'

test('Gutenberg reads quoted CSV and returns only new published texts', async () => {
  const known = new Set(Array.from({length: 78000}, (_, i) => i + 1))
  const csv = '\uFEFF' + header + Array.from(known, book).join('') +
    '78001,Sound,2002-11-01,Song,en,Author,,,\r\n' +
    '78002,Text,2002-11-01,No title,en,Author,,,\r\n' +
    '78003,Text,2002-11-01,"A ""quote"",\nand more",de,"Müller, A.",Nature,NE,Art\r\n'
  const rows = await fetchGutenberg(async path => {
    assert.equal(path, 'datasets/gutenberg-catalogue/main/data/catalogue.csv')
    return csv
  }, known)
  assert.deepEqual(rows, [[78003, 'A "quote",\nand more', 'Müller, A.', 'de', 'Art', 'Nature', '2002-11-01']])
  assert.equal(known.size, 78000)
})

test('Gutenberg rejects truncated, malformed, duplicate and incompatible input', async () => {
  const pull = text => fetchGutenberg(async () => text, new Set([1]))
  await assert.rejects(pull('wrong header\n' + book(1)), /Incomplete/)
  await assert.rejects(pull(header + book(1)), /Incomplete/)
  await assert.rejects(pull(header + book(1).trim()), /Incomplete/)
  await assert.rejects(pull(header + book(1) + book(1)), /Invalid/)
  await assert.rejects(pull(header + book('1e3')), /Invalid/)
  await assert.rejects(pull(header + book(1).replace('Book', '"Book')), /Malformed/)
  await assert.rejects(pull(header + book(1).replace('Book', 'A,B')), /Malformed/)
})

const root = 'rabiul43/wordtrail-data/main/'
const project = id => [id, 'Story', 'A. Author', 'Author', 'English', '999', 360, 2,
  'archive', 'Fiction|Fantasy', 'https://example.org/']
const detail = id => ({ l: ' https://libriVox.org/story-' + id + '/ ', r: 'https://librivox.org/rss/' + id })
function catalog(projects) {
  const b = Array.from({length: 22000}, (_, i) => project(i + 1))
  return {v: 1, n: b.length + projects.length, b: [...projects, ...b]}
}
const known = new Set(Array.from({length: 22000}, (_, i) => i + 1))

test('LibriVox requests each needed details chunk once and skips unfinished projects', async () => {
  const projects = [24005, 23008, 23003, 25121, 26121, 27121].map(project)
  projects[3][6] = 0
  projects[4][7] = 0
  projects[5][8] = ''
  const requests = []
  const files = {
    'catalog.json': catalog(projects),
    'details/23.json': {v: 1, b: {23008: detail(23008), 23003: detail(23003)}},
    'details/24.json': {v: 1, b: {24005: detail(24005)}}
  }
  const rows = await fetchLibriVox(async path => {
    requests.push(path)
    return JSON.stringify(files[path.slice(root.length)])
  }, known)
  assert.deepEqual(requests, Object.keys(files).map(path => root + path))
  assert.deepEqual(rows, [23003, 23008, 24005].map(id =>
    [id, 'story-' + id, 'Story', 'A. Author', 'English', 'Fiction|Fantasy', 360, 2]))
})

test('LibriVox accepts only public project slugs and matching project IDs', async () => {
  const urls = ['https://librivox.org.attacker.test/title/', 'https://librivox.org@attacker.test/a',
    'https://librivox.org/%2F', 'https://librivox.org/../private', 'http://librivox.org/title',
    'https://forum.librivox.org/title', 'https://librivox.org/title?x', 'https://librivox.org/title#y',
    'https://librivox.org/project-not-available/', 'https://librivox.org/wrong-id/']
  const b = {}
  const projects = urls.map((l, i) => {
    const id = 23001 + i
    b[id] = {...detail(i === urls.length - 1 ? 99 : id), l}
    return project(id)
  })
  const rows = await fetchLibriVox(async path => JSON.stringify(
    path.endsWith('catalog.json') ? catalog(projects) : {v: 1, b}
  ), known)
  assert.deepEqual(rows, [])
})

test('LibriVox fails closed on missing chunks, corrupt counts or duplicate IDs', async () => {
  const pull = data => fetchLibriVox(async path => JSON.stringify(
    path.endsWith('catalog.json') ? data : {v: 1, b: {}}
  ), known)
  await assert.rejects(pull(catalog([project(23001)])), /Incomplete LibriVox details/)
  await assert.rejects(pull({...catalog([]), n: 22001}), /Incomplete/)
  await assert.rejects(pull(catalog([project(1)])), /Invalid/)
  await assert.rejects(pull(catalog([project('../1')])), /Invalid/)
})
