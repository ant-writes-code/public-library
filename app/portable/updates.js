// Catalog updates are append-only. The download and the user's saved shelf are never rewritten.
const WEEK = 7 * 86400000
const sources = ['pg', 'lv', 'se', 'film']
const publisher = 'https://api.github.com/orgs/standardebooks/repos?sort=created&direction=desc&per_page=100'

async function download(url, maximum) {
  const response = await fetch(url, {
    credentials: 'omit', referrerPolicy: 'no-referrer', redirect: 'error',
    signal: AbortSignal.timeout(45000)
  })
  if (!response.ok || !response.body) throw Error('Catalog unavailable')
  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8', {fatal: true})
  let text = ''
  while (true) {
    const {value, done} = await reader.read()
    if (done) return text + decoder.decode()
    maximum -= value.byteLength
    if (maximum < 0) {
      await reader.cancel()
      throw Error('Catalog too large')
    }
    text += decoder.decode(value, {stream: true})
  }
}

const standardPath = /^[a-z0-9_-]+(?:\/[a-z0-9_-]+){1,5}$/
function standardEditions(repos, known) {
  if (!Array.isArray(repos) || !repos.length) throw Error('Missing publisher list')
  const rows = []
  let recognized = false
  for (const repo of repos) {
    const path = repo.homepage?.split('https://standardebooks.org/ebooks/')[1]
    if (repo.owner?.login !== 'standardebooks' || !path || !standardPath.test(path) ||
        repo.homepage !== 'https://standardebooks.org/ebooks/' + path ||
        path.replaceAll('/', '_') !== repo.name) continue
    const match = /^Epub source for the Standard Ebooks edition of (.+), by (.+)$/.exec(repo.description)
    if (!match) continue
    recognized = true
    if (known.has(path)) continue
    const [author, translator = ''] = match[2].split('. Translated by ')
    rows.push([path, match[1], author, translator])
  }
  if (!recognized) throw Error('Unknown publisher format')
  return rows.reverse() // publisher list is newest first
}

function due(state, now) {
  return sources.filter(source => {
    const last = state.checked[source] || 0
    const retry = state.failed[source] || 0
    if (retry) return now < retry || now - retry >= WEEK / 7
    return !last || now < last || now - last >= WEEK
  })
}

// Isolate provider failures. A partial response never replaces a successful snapshot.
async function checkFeeds(state, known, requested, now, load = download) {
  const raw = path => load('https://raw.githubusercontent.com/' + path,
    path.endsWith('.csv') ? 40000000 : path.endsWith('catalog-index.json') ? 18000000 : 8000000)
  const fetchers = {
    film: () => fetchFilms(raw, known.film),
    pg: () => fetchGutenberg(raw, known.pg),
    lv: () => fetchLibriVox(raw, known.lv),
    se: async () => standardEditions(JSON.parse(await load(publisher, 3000000)), known.se)
  }
  const results = await Promise.allSettled(requested.map(name => fetchers[name]()))
  const additions = []
  for (const [index, result] of results.entries()) {
    const name = requested[index]
    if (result.status === 'rejected') {
      state.failed[name] = now
      continue
    }
    for (const row of result.value) additions.push([name, ...row])
    state.checked[name] = now
    delete state.failed[name]
  }
  return additions
}

function credits(people) {
  const names = new Map()
  for (const person of people.split('; ')) {
    if (!person) continue
    const [raw, role = 'Author'] = person.split(' [')
    const name = raw.replace(/, (?:active |ca\. |approximately |[?\d-]).*$/, '').replace(/ \([^)]*\)/g, '')
    const parts = name.split(', ')
    const key = role.replace(/\]$/, '')
    if (!names.has(key)) names.set(key, [])
    names.get(key).push(parts.length === 2 ? parts[1] + ' ' + parts[0] : name)
  }
  const list = key => (names.get(key) || []).join(', ')
  return [list('Author') || 'Unknown', list('Translator'), list('Editor')]
}

function publication(row, languages) {
  const [source, number] = row
  let id, title, author, tags = [], subjects = [], version
  if (source === 'film' && /^[a-zA-Z0-9_][a-zA-Z0-9._-]{0,128}$/.test(number)) {
    const [, , name, director, year, minutes, silent, genres] = row
    const label = silent ? 'Silent film' : 'Feature film'
    return {source, number, id: 'ia-' + number, title: name, author: director, year,
      tags: ['Classics'], subjects: ['Film', label, ...genres.split('|').filter(Boolean)],
      version: {source: 'Internet Archive', label, language: 'Unknown', seconds: Math.round(minutes * 60),
        url: 'https://archive.org/details/' + number, rights: 'Check item rights'}}
  } else if (source === 'pg' && Number.isSafeInteger(number) && number > 0) {
    const [, , raw, people, codes, shelves, topics, issued] = row
    const [writer, translator, editor] = credits(people)
    id = 'pg' + number
    title = raw.replaceAll(' : $b ', ': ').replaceAll('$b ', '').trim()
    author = writer
    tags = shelves.split('; ').filter(Boolean)
    subjects = topics.split('; ').filter(Boolean)
    const language = codes.split('; ').map(c => Object.hasOwn(languages, c) ? languages[c] : c).join(', ')
    version = {source: 'Project Gutenberg', language, issued, translator, editor,
      url: 'https://www.gutenberg.org/ebooks/' + number, label: title + ' · eBook #' + number}
  } else if (source === 'lv' && Number.isSafeInteger(number) && number > 0 && /^[a-z0-9_-]+$/i.test(row[2])) {
    const [, , slug, name, writer, language, genres, seconds, sections] = row
    id = 'lv' + slug
    title = name
    author = writer || 'Unknown'
    subjects = tags = genres.split('|').map(x => x.trim()).filter(Boolean)
    version = {source: 'LibriVox', language, seconds, sections, narrators: [], reader_count: 0,
      url: 'https://librivox.org/' + slug + '/', label: title}
  } else if (source === 'se' && standardPath.test(number)) {
    id = 'se-' + number.replaceAll('/', '_')
    title = row[2]
    author = row[3]
    version = {source: 'Standard Ebooks', language: 'English', translator: row[4],
      url: 'https://standardebooks.org/ebooks/' + number, label: title}
  } else throw Error('Unknown publication')
  return {source, number, id, title, author, tags, subjects, version}
}

function updatedCatalog(books, rules) {
  const known = {film: new Set(), pg: new Set(), lv: new Set(rules.lv), se: new Set()}
  const filmKeys = new Set()
  const filmKey = b => JSON.stringify([b.title.toLowerCase(), b.author.toLowerCase(), b.year])
  const slugs = new Set()
  for (const book of books) {
    if (book.dataset || book.art) continue
    if (book.kind) {
      filmKeys.add(filmKey(book))
      for (const v of book.videos) {
        if (v.url.startsWith('https://archive.org/details/')) known.film.add(v.url.split('/').pop())
      }
      continue
    }
    for (const e of book.editions) {
      if (e.source === 'Project Gutenberg') known.pg.add(Number(e.url.split('/').pop()))
      else if (e.source === 'Standard Ebooks') known.se.add(e.url.split('/ebooks/')[1])
    }
    for (const r of book.recordings) slugs.add(r.url)
  }
  const stripVersion = s => s.replace(/(?:\s*\((?:version\b|dramatic reading|abridged|unabridged|edition \d{4}|\d{4})[^()]*\)|, version \d+)$/i, '')
  const fold = s => s.normalize('NFKD').toLowerCase().replace(/[^\p{L}\p{N}]/gu, '')
  function key(title, author) {
    if (/^(anonymous|various( authors)?|unknown( author)?)$/i.test(author)) return
    const writer = fold(Object.hasOwn(rules.names, author) ? rules.names[author] : author)
    const text = fold(stripVersion(title).replace(/^(?:the|an|a)\s+/i, ''))
    if (writer && text) return writer + '|' + (rules.aliases[writer + '|' + text] || text)
  }

  let matches, serial = 0
  function add(rows) {
    if (!rows.length) return 0
    // Finish decoding before changing the working catalog. Never merge ambiguous matches.
    const records = rows.map(row => publication(row, rules.languages))
    if (!matches) {
      matches = new Map()
      for (const b of books) {
        if (b.kind || b.dataset || b.art) continue
        const k = key(b.title, b.author)
        if (k) matches.set(k, matches.has(k) ? null : b)
      }
    }
    let count = 0
    for (const {source, number, id, title, author, tags, subjects, version, year} of records) {
      if (known[source].has(number)) continue
      known[source].add(number)
      if (source === 'lv') {
        if (slugs.has(version.url)) continue
        slugs.add(version.url)
      }
      // Adaptations stay separate from their books. Avoid alternate uploads of known films.
      const film = source === 'film'
      if (film) {
        const key = filmKey({title, author, year})
        if (filmKeys.has(key)) continue
        filmKeys.add(key)
      }
      const k = film ? undefined : key(title, author)
      let book = matches.get(k)
      if (!book) {
        book = {id, title: stripVersion(title) || title, author, subjects: [], categories: [],
          description: '', languages: [], editions: [], recordings: [], cover: false}
        books.push(book)
        if (k && !matches.has(k)) matches.set(k, book)
      }
      const categories = new Set(book.categories)
      for (const tag of [...tags, ...subjects]) {
        const name = tag.replace(/^Category: /, '').toLowerCase()
        if (Object.hasOwn(rules.categories, name)) categories.add(rules.categories[name])
        else if (name.startsWith('history - ')) categories.add('History')
        else if (name.startsWith('science - ')) categories.add('Science')
      }
      if (categories.size > 1) categories.delete('Other')
      book.categories = categories.size ? [...categories] : ['Other']
      book.subjects = [...new Set([...book.subjects, ...subjects])]
      book.languages = [...new Set([...book.languages, ...version.language.split(', ')])]
      if (film) Object.assign(book, {kind: 'Film', year, videos: [version]})
      else if (source === 'lv') book.recordings.push(version)
      else book.editions.push(version)
      book.ebook = book.editions.length
      book.audio = book.recordings.length
      book.recent = ++serial
      count++
    }
    return count
  }
  return {known, add}
}
