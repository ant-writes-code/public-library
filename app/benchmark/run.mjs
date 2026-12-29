// Exercise the catalog, configuration and worker actually shipped together.
// Like opening Library.html, this executes code. Use only a trusted local build.
import assert from 'node:assert/strict'
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { gunzipSync } from 'node:zlib'

const cases = JSON.parse(readFileSync(new URL('baseline.json', import.meta.url)))
assert.equal(cases.length, 685)
assert.equal(new Set(cases.map(row => row[0])).size, cases.length)
const file = process.argv[2] || 'Library.html'
const html = readFileSync(file, 'utf8')
function take(id) {
  const tag = html.indexOf('<script id="' + id + '"')
  assert.ok(tag >= 0, 'Missing ' + id)
  const start = html.indexOf('>', tag) + 1
  return html.slice(start, html.indexOf('</script>', start))
}
const { rules, cache } = JSON.parse(take('library-assets'))
// Exercise the actual offline decoder while retaining the original gzip benchmark.
const worker = Function('self', take('library-worker') +
  '\nreturn {makeSearch, readBooks: typeof readBooks === "function" && readBooks}')({})
const books = html.includes('<script id="library-books" type="application/zstd">')
  ? worker.readBooks(take('library-books'))
  : gunzipSync(Buffer.from(take('library-books'), 'base64')).toString()
    .trim().split('\n').map(line => JSON.parse(line))
assert.equal(books.length, cache['/api/info'].total)
const byId = new Map(books.map(b => [b.id, b]))
const find = worker.makeSearch(books, rules.discovery)
const types = {books: 6, video: 4, dataset: 3, art: 4}
// Independently check the totals printed on the snapshot's shelves and source directory.
const info = cache['/api/info']
if (!process.argv.includes('--original') && !process.argv.includes('--review')) assert.equal(info.areas?.length, 12)
if (info.areas) {
  const sources = new Map()
  const empty = () => ({books:0, video:0, dataset:0, art:0, ebook:0, audio:0})
  const totals = empty()
  const areas = new Map(info.areas.map(area => [area.slug, empty()]))
  const profiles = info.profiles.map(empty)
  for (const book of books) {
    const format = book.art ? 'art' : book.dataset ? 'dataset' : book.kind ? 'video' : 'books'
    function count(group) {
      group[format]++
      if (book.ebook) group.ebook++
      if (book.audio) group.audio++
    }
    count(totals)
    for (const slug of book._areas || []) count(areas.get(slug))
    for (const [n] of book._topics || []) count(profiles[n])
    const copies = book.art ? [book.art, ...book.art.alternate || []] : book.dataset ? [book.dataset] :
      book.videos || [...book.editions, ...book.recordings]
    for (const name of new Set(copies.map(v => v.source))) sources.set(name, (sources.get(name) || 0) + 1)
  }
  assert.deepEqual(totals, info.formatCounts)
  assert.deepEqual(Object.fromEntries(sources), info.sourceCounts)
  assert.deepEqual(profiles, info.profiles.map(p => p.counts))
  for (const area of info.areas) {
    assert.deepEqual(areas.get(area.slug), area.counts, area.name)
    const results = find({area: area.slug, group:'1'})
    assert.equal(results.total, area.total, area.name)
    for (const type of Object.keys(types)) {
      assert.equal(results.groups?.[type]?.total ?? 0, area.counts[type], area.name + ' ' + type)
    }
    for (const id of area.picks) assert.ok(byId.get(id)._areas.includes(area.slug), id)
  }
  for (const profile of info.profiles) {
    const results = find({q: profile.name, limit: 1})
    assert.equal(results.total, profile.total, profile.name)
    assert.equal(results.topic?.name, profile.name, profile.name)
  }
  console.log(info.areas.length, 'areas and', info.profiles.length, 'topic counts checked.')
}
const cards = {}
const output = []
function card(b) {
  const {id, title, author, subjects, ebook, audio, year, dataset, art, videos, editions, recordings} = byId.get(b.id)
  const source = art || dataset || videos?.[0] || editions[0] || recordings[0]
  cards[id] = {id, title, author, subjects, ebook, audio, year, source: source.source, url: source.url, art,
    start: dataset?.start, end: dataset?.end, chart: Boolean(dataset?.chart), places: dataset?.places}
  return id
}
for (const [q, group, before, previous, oldTotal] of cases) {
  const r = find({q, group:'1'})
  const first = r.books[0]
  const type = first?.art ? 'art' : first?.dataset ? 'dataset' : first?.kind ? 'video' : 'books'
  const order = type === 'art' ? ['art','books','video','dataset'] :
    type === 'dataset' ? ['dataset','video','books','art'] :
    type === 'video' ? ['video','books','dataset','art'] : ['books','video','dataset','art']
  const raw = r.groups || (r.total ? {[type]:r} : {})
  const groups = order.filter(k => raw[k]).map(key => {
    const {total:n, books:items} = raw[key]
    const split = key === 'dataset' && raw[key].chartTotal != null
    const ids = (split ? items : items.slice(0, types[key])).map(card)
    if (split) {
      const chartCount = Math.min(types.dataset, raw[key].chartTotal)
      assert.equal(ids.length, chartCount + Math.min(types.dataset, n - raw[key].chartTotal), q)
      ids.forEach((id, i) => assert.equal(cards[id].chart, i < chartCount, q + ' / ' + id))
    } else {
      assert.equal(ids.length, Math.min(n, types[key]), q)
    }
    assert.equal(new Set(ids).size, ids.length, q)
    return {key, n, ids}
  })
  assert.equal(groups.reduce((s,g) => s+g.n, 0), r.total, q)
  const lead = groups[0]?.ids[0] ?? null
  output.push({q, group, before, previous, oldTotal, lead, total:r.total, groups, topic:r.topic})
}
mkdirSync('.local', {recursive:true})
writeFileSync('.local/search-results.json', JSON.stringify({output, cards}))
const changed = output.filter(row => row.lead !== row.previous)
console.log(cases.length, 'queries,', changed.length, 'first cards changed since the original baseline,', output.filter(r=>!r.total).length, 'empty.')
console.log('See .local/search-results.json for all cards and counts.')
if (process.argv.includes('--original')) {
  assert.equal(changed.length, 0)
  for (const r of output) assert.equal(r.total, r.oldTotal, r.q)
} else if (!process.argv.includes('--review')) {
  const reviewed = JSON.parse(readFileSync(new URL('reviewed.json', import.meta.url)))
  const grades = {}
  const pending = []
  for (const {q, lead, groups} of output) {
    const [expected, grade] = reviewed[q]
    if (lead !== expected) pending.push({q, expected, lead})
    else grades[grade] = (grades[grade] || 0) + 1
    assert.equal(expected === null, grade === 'Empty', q)
    assert.ok(['Direct','Indirect','Off topic','Empty'].includes(grade))
    // A strong first card should not mask a missing format.
    if (['Civil War','World War I','World War II','Great Depression','Vietnam War','Cold War'].includes(q)) {
      assert.deepEqual(groups.map(g => g.key).sort(), ['art','books','dataset','video'], q)
      const data = groups.find(g => g.key === 'dataset')
      assert.ok(data.ids.some(id => cards[id].chart), q)
      for (const id of data.ids) assert.equal(new URL(cards[id].url).protocol, 'https:', id)
    }
  }
  const byQuery = new Map(output.map(row => [row.q, row]))
  for (const variants of [['World War I','WW1','WWI','First World War','World War 1'],
                          ['World War II','WW2','WWII','Second World War','World War 2'],
                          ['Vietnam War','the Vietnam War','War in Vietnam'],
                          ['JFK','John F Kennedy','Kennedy administration']]) {
    const [first, ...others] = variants.map(q => byQuery.get(q))
    for (const row of others) assert.deepEqual(row.groups, first.groups, row.q)
  }
  for (const row of output) {
    if (!row.topic?.years) continue
    for (const id of row.groups.find(g => g.key === 'dataset')?.ids ?? []) {
      const d = byId.get(id).dataset
      const observed = d.chart?.labels.map(s => Number(s.slice(0, 4))) ?? d.observationYears
      const periods = row.topic.terms ?? [row.topic.years]
      assert.ok(periods.some(([a,b]) => observed ? observed.some(y => y>=a && y<=b) :
        d.start<=b && d.end>=a), row.q + ' / ' + id)
    }
  }
  console.log('Reviewed first cards', grades)
  if (pending.length) {
    console.table(pending.slice(0, 25))
    throw Error(pending.length + ' changed first cards need review. Inspect .local/search-results.json.')
  }
}
