// The standalone page supplies the same records as the Python server, in gzip JSON Lines.
function unpack(payload) {
  let bytes
  if (Uint8Array.fromBase64) {
    bytes = Uint8Array.fromBase64(payload)
  } else {
    const raw = atob(payload)
    bytes = new Uint8Array(raw.length)
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i)
  }
  return new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
}

async function readBooks(payload) {
  const stream = unpack(payload).pipeThrough(new TextDecoderStream()).getReader()
  const books = []
  let rest = ''
  while (true) {
    const {done, value} = await stream.read()
    if (done) break
    const lines = (rest + value).split('\n')
    rest = lines.pop()
    for (const line of lines) books.push(JSON.parse(line))
  }
  if (rest) books.push(JSON.parse(rest))
  return books
}

async function pack(state) {
  const gzip = new Blob([JSON.stringify(state)]).stream().pipeThrough(new CompressionStream('gzip'))
  const bytes = new Uint8Array(await new Response(gzip).arrayBuffer())
  if (bytes.toBase64) return bytes.toBase64()
  let text = ''
  for (let i = 0; i < bytes.length; i += 8192)
    text += String.fromCharCode(...bytes.subarray(i, i + 8192))
  return btoa(text)
}

function recount(books, info, byId) {
  const categories = new Map(), languages = new Set()
  const areas = new Map(info.areas.map(a => [a.slug, a]))
  for (const group of [info, ...info.areas, ...info.profiles]) {
    group.total = 0
    const counts = group === info ? info.formatCounts : group.counts
    for (const key of Object.keys(counts)) counts[key] = 0
  }
  const sources = new Map()
  for (const book of books) {
    const format = book.art ? 'art' : book.dataset ? 'dataset' : book.kind ? 'video' : 'books'
    function tally(group) {
      group.total++
      const counts = group === info ? info.formatCounts : group.counts
      counts[format]++
      if (book.ebook) counts.ebook++
      if (book.audio) counts.audio++
    }
    tally(info)
    for (const slug of book._areas || []) tally(areas.get(slug))
    for (const [n] of book._topics || []) tally(info.profiles[n])
    const copies = book.art ? [book.art, ...book.art.alternate || []] : book.dataset ? [book.dataset] :
      book.videos || [...book.editions, ...book.recordings]
    for (const name of new Set(copies.map(v => v.source))) sources.set(name, (sources.get(name) || 0) + 1)
    for (const name of book.categories) categories.set(name, (categories.get(name) || 0) + 1)
    for (const lang of book.languages) if (lang) languages.add(lang)
  }
  info.categories = [...categories.keys()].sort().map(name => ({name, count: categories.get(name)}))
  info.languages = [...languages].sort()
  info.sourceCounts = Object.fromEntries(sources)
  info.videoTotal = info.formatCounts.video
  for (const group of info.collections) {
    for (const item of group.books) {
      const book = byId.get(item.id)
      item.audio = book.audio
      item.ebook = book.ebook
    }
  }
  return info
}

async function start({payload, info, rules, saved}) {
  const books = await readBooks(payload)
  if (books.length !== info.total) throw Error('Incomplete book catalog')
  const catalog = updatedCatalog(books, rules)
  let state = {checked: {}, failed: {}, rows: []}
  let added = 0
  if (saved) {
    try {
      const cached = await new Response(unpack(saved)).json()
      if (cached.checked && cached.failed && Array.isArray(cached.rows)) {
        added = catalog.add(cached.rows)
        state = cached
      }
    } catch { /* Keep the original download usable if the local cache is unreadable. */ }
  }
  let byId, find, checking = false
  function index() {
    byId = new Map(books.map(book => [book.id, book]))
    find = makeSearch(books, rules.discovery)
  }
  index()
  function report(changed, extra = {}) {
    self.postMessage({status: {checking, checked: state.checked, failed: state.failed, added},
      info: changed ? recount(books, info, byId) : undefined, ...extra})
  }
  async function check(force) {
    if (checking) return
    const now = Date.now()
    const requested = force ? sources : due(state, now)
    if (!requested.length) return
    checking = true
    report(false)
    let changed = 0, snapshot
    try {
      const rows = await checkFeeds(state, catalog.known, requested, now)
      changed = catalog.add(rows)
      if (changed) {
        added += changed
        index()
      }
      state.rows = state.rows.concat(rows)
      snapshot = await pack(state)
    } catch {
      for (const name of requested) state.failed[name] = now
    } finally {
      checking = false
      report(changed, {snapshot})
    }
  }

  self.onmessage = ({data}) => {
    if (data.check) return check(data.force)
    const {id, path, params} = data
    try {
      const result = path === '/api/book' ? byId.get(params.id) : find(params)
      if (!result) throw Error('Unknown work')
      self.postMessage({id, result})
    } catch (error) {
      self.postMessage({id, error: String(error)})
    }
  }
  report(added, {ready: true})
}

self.onmessage = ({data}) => start(data).catch(error => self.postMessage({error: String(error)}))
