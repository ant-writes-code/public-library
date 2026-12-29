// Feed readers for the portable worker. Only the caller does network I/O.
async function fetchGutenberg(load, known) {
  const csv = await load('datasets/gutenberg-catalogue/main/data/catalogue.csv')
  const header = /^\uFEFF?id,type,issued,title,language,authors,subjects,loc_class,bookshelves\r?\n/.exec(csv)
  if (!header || !csv.endsWith('\n') || csv.includes('\0')) throw Error('Incomplete Gutenberg catalog')

  // Consume one complete CSV field at a time, including its delimiter. Quoted
  // fields can contain commas, doubled quotes or even embedded line breaks.
  const field = /(?:"((?:[^"]|"")*)"|([^",\r\n]*))(,|\r?\n)/y
  field.lastIndex = header[0].length
  const seen = new Set(), additions = []
  let texts = 0
  while (field.lastIndex < csv.length) {
    const row = []
    for (let i = 0; i < 9; i++) {
      const match = field.exec(csv)
      if (!match || (match[3] === ',') !== (i < 8) || match[0].length > 8192) {
        throw Error('Malformed Gutenberg catalog')
      }
      row.push(match[2] ?? match[1].replace(/""/g, '"'))
    }
    const [key, type, issued, title, language, authors, subjects, , tags] = row
    const id = Number(key)
    if (!/^[1-9]\d{0,8}$/.test(key) || seen.has(id) || !type || !language ||
        !/^\d{4}-(0[1-9]|1[012])-(0[1-9]|[12]\d|3[01])$/.test(issued)) throw Error('Invalid Gutenberg record')
    seen.add(id)
    if (type !== 'Text' || !title.trim() || title === 'No title') continue
    texts++
    if (!known.has(id)) additions.push([id, title, authors, language, tags, subjects, issued])
  }
  if (texts < 78000) throw Error('Incomplete Gutenberg catalog')
  return additions
}

async function fetchLibriVox(load, known) {
  const root = 'rabiul43/wordtrail-data/main/'
  const catalog = JSON.parse(await load(root + 'catalog.json'))
  if (catalog?.v !== 1 || !Array.isArray(catalog.b) ||
      catalog.n !== catalog.b.length || catalog.n < 22000) throw Error('Incomplete LibriVox catalog')

  const seen = new Set(), pending = []
  for (const row of catalog.b) {
    if (!Array.isArray(row) || row.length !== 11) throw Error('Malformed LibriVox catalog')
    // Ignore the mirror's inferred Gutenberg IDs and external media links.
    const [id, title, author, , language, , seconds, sections, archiveId, genres] = row
    if (!Number.isInteger(id) || id < 1 || id > 99999 || seen.has(id) ||
        !Number.isSafeInteger(seconds) || !Number.isSafeInteger(sections) ||
        ![title, author, language, archiveId, genres].every(s => typeof s === 'string' && s.length <= 4096)) {
      throw Error('Invalid LibriVox record')
    }
    seen.add(id)
    if (known.has(id) || seconds < 1 || sections < 1 || !archiveId.trim() ||
        !title.trim() || !language.trim()) continue
    pending.push([id, title.trim(), author.trim(), language.trim(), genres.trim(), seconds, sections])
  }

  // Each details file covers a thousand project numbers. Work in ID order
  // to fetch each required file just once and keep only one chunk in memory.
  const additions = []
  let chunk, details
  for (const [id, ...fields] of pending.sort((a, b) => a[0] - b[0])) {
    const number = Math.floor(id / 1000)
    if (number !== chunk) {
      chunk = number
      details = JSON.parse(await load(root + 'details/' + chunk + '.json'))
      if (details?.v !== 1 || !details.b) throw Error('Invalid LibriVox details')
    }
    const item = details.b[id]
    if (!item) throw Error('Incomplete LibriVox details')
    if (typeof item.l !== 'string' || typeof item.r !== 'string') continue
    const slug = /^https:\/\/librivox\.org\/([a-z0-9_-]+)\/?$/i.exec(item.l.trim())?.[1]
    const rss = item.r.trim().replace(/\/$/, '')
    if (slug && slug !== 'project-not-available' && rss === 'https://librivox.org/rss/' + id) {
      additions.push([id, slug, ...fields])
    }
  }
  return additions
}

// Only import early cinema with a year, director, running time and a substantial
// vote sample. No external artwork, media URLs or HTML are copied from the index.
async function fetchFilms(load, known) {
  const doc = JSON.parse(await load('bhwilkoff/Archive-Watch/main/catalog-index.json'))
  const fields = ['id', 'title', 'year', 'director', 'minutes', 'votes', 'contentType',
    'playable', 'noRecommend', 'genres']
  if (!Array.isArray(doc.fields) || !fields.every(key => doc.fields.includes(key)) ||
      !Array.isArray(doc.items) || doc.count !== doc.items.length || doc.count < 30000)
    throw Error('Incomplete film catalog')
  const indices = fields.map(key => doc.fields.indexOf(key))
  const rows = []
  for (const item of doc.items) {
    if (!Array.isArray(item) || !item.length) throw Error('Malformed film row')
    const [id, title, year, director, minutes, votes, type, playable, blocked, genres] =
      indices.map(index => item[index])
    if (known.has(id) || playable !== 1 || blocked || !['silent-film', 'feature-film'].includes(type) ||
        !Number.isInteger(year) || year < 1895 || year > 1930 || !Number.isFinite(votes) || votes < 200 ||
        !Number.isFinite(minutes) || minutes < 10 || minutes > 1440 ||
        ![id, title, director].every(x => typeof x === 'string' && x.trim() && x.length <= 400) ||
        !/^[a-zA-Z0-9_][a-zA-Z0-9._-]{0,128}$/.test(id)) continue
    rows.push([id, title.trim(), director.trim(), year, minutes, type === 'silent-film',
      typeof genres === 'string' ? genres.slice(0, 300) : ''])
  }
  return rows
}
