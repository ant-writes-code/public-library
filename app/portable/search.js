// Standalone worker search. No network, persistent storage or external dependencies.
function makeSearch(books, discovery) {
  const fold = s => s.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
  const tokens = s => fold(s).match(/[\p{L}\p{N}]+/gu) || []
  const asciiLower = s => s.replace(/[A-Z]/g, c => c.toLowerCase())
  const compare = (a, b) => a < b ? -1 : a > b ? 1 : 0
  const size = books.length
  const all = Array.from({length: size}, (_, i) => i)
  const titles = books.map(b => asciiLower(b.title))
  const authors = books.map(b => asciiLower(b.author))
  const title = (i, j) => compare(titles[i], titles[j])
  const popular = (i, j) => (books[j].downloads ?? -1) - (books[i].downloads ?? -1) ||
    books[j].audio - books[i].audio || title(i, j)
  const orders = {
    title, popular,
    featured: (i, j) => (books[i].priority ?? 100) - (books[j].priority ?? 100) || title(i, j),
    newest: (i, j) => (books[j].dataset?.end ?? books[j].year ?? -10000) - (books[i].dataset?.end ?? books[i].year ?? -10000) || title(i, j),
    oldest: (i, j) => (books[i].dataset?.start ?? books[i].year ?? 10000) - (books[j].dataset?.start ?? books[j].year ?? 10000) || title(i, j),
    recent: (i, j) => (books[j].recent || 0) - (books[i].recent || 0) || popular(i, j),
    author: (i, j) => compare(authors[i], authors[j]) || title(i, j),
    audio: (i, j) => books[j].audio - books[i].audio || popular(i, j),
    editions: (i, j) => books[j].ebook - books[i].ebook || popular(i, j)
  }
  // A stable sort on the original row order reproduces SQL's rowid tiebreak.
  const ordered = new Map()
  function byOrder(name) {
    if (!ordered.has(name)) ordered.set(name, all.slice().sort(orders[name]))
    return ordered.get(name)
  }

  // Keep a single searchable string per work with field boundaries. Build this
  // on first text search so browsing and the first paint don't wait for it.
  const fields = [10, 7, 2, 5, 2, 1]
  const ends = new Uint32Array(size * fields.length)
  const lengths = new Uint32Array(size)
  const scores = new Float64Array(size)
  let text, average
  function index(b, i) {
    const people = [], aliases = [b.title, b.author, tokens(b.title).join('')]
    for (const version of [...b.editions, ...b.recordings, ...(b.videos || [])]) {
      if (b.kind) aliases.push(version.source)
      people.push(version.translator, version.editor, ...(version.narrators || []))
      aliases.push(version.label)
    }
    if (b.art) {
      const {source, date, medium, country, wikidata, artistId} = b.art
      aliases.push(source, date, medium, country, wikidata, artistId, ...(b.art.alternate || []).map(v => v.source))
    }
    if (b.dataset) {
      const {source, frequency, unit, places, start, end, observationYears, variants} = b.dataset
      aliases.push(source, frequency, unit, ...places, ...(variants || []).map(v => v.label))
      // Mirror dataset_catalog.search_terms, including sparse census years.
      if (observationYears) aliases.push(...observationYears)
      else for (let y = start; y <= end; y++) aliases.push(y)
    }
    const columns = [b.title, b.author, [...b.categories, ...b.subjects].join(' '),
      people.join(' '), aliases.join(' '), b.description || '']
    let end = 0
    return columns.map((column, k) => {
      const terms = tokens(column)
      lengths[i] += terms.length
      const part = ' ' + terms.join(' ')
      end += part.length
      ends[i * fields.length + k] = end
      return part
    }).join('')
  }

  function relevance(i, query, terms, idfs) {
    // BM25 with the same field weights and popularity boost as the SQLite index.
    let score = 0
    const penalty = 1.2 * (.25 + .75 * lengths[i] / average)
    for (let k = 0; k < terms.length; k++) {
      let field = 0, frequency = 0
      for (let pos = text[i].indexOf(terms[k]); pos >= 0; pos = text[i].indexOf(terms[k], pos + 1)) {
        while (pos >= ends[i * fields.length + field]) field++
        frequency += fields[field]
      }
      score += idfs[k] * frequency * 2.2 / (frequency + penalty)
    }
    score *= 1 + Math.min(books[i].downloads || 0, 50000) / 20000
    const phrase = ' ' + query + ' '
    if ((' ' + titles[i] + ' ').includes(phrase) || (' ' + authors[i] + ' ').includes(phrase)) score += 200
    return score + (query === titles[i] ? 2000 : 0) + (query === authors[i] ? 1000 : 0)
  }

  // One spelling correction at a time. Only consider words from records that
  // already match every other prefix, so the suggestion always yields results.
  function suggestion(words) {
    if (words.length > 6) return
    for (let k = 0; k < words.length; k++) {
      const word = words[k]
      if (!/^[a-z0-9]{4,36}$/.test(word)) continue
      const prefix = ' ' + word.slice(0, 2)
      const other = words.filter((_, i) => i !== k).map(s => ' ' + s)
      const counts = new Map()
      for (const line of text) {
        let at = line.indexOf(prefix)
        if (at < 0 || !other.every(s => line.includes(s))) continue
        while (at >= 0) {
          const end = line.indexOf(' ', at + 1)
          const term = line.slice(at + 1, end < 0 ? undefined : end)
          if (Math.abs(term.length - word.length) <= 2)
            counts.set(term, (counts.get(term) || 0) + 1)
          at = line.indexOf(prefix, at + 1)
        }
      }
      let best = '', quality = .75, frequency = 0
      for (const [candidate, count] of counts) {
        // Longest common subsequence ratio tolerates swapped letters.
        const row = new Uint8Array(word.length + 1)
        for (const c of candidate) {
          let left = 0
          for (let j = 1; j <= word.length; j++) {
            const prev = row[j]
            row[j] = word[j - 1] === c ? left + 1 : Math.max(prev, row[j - 1])
            left = prev
          }
        }
        const ratio = 2 * row[word.length] / (candidate.length + word.length)
        if (ratio > quality || (ratio === quality && count > frequency)) {
          best = candidate
          quality = ratio
          frequency = count
        }
      }
      if (best) return words.map((s, i) => i === k ? best : s).join(' ')
    }
  }

  // Precomputed matches share relevance tiers with SQLite. Only newly added
  // works need fresh phrase matching after a weekly catalog refresh.
  const topics = discovery?.topics || []
  const postings = topics.map(() => new Map())
  function addNew(b, i) {
    const normalized = s => tokens(s).join(' ')
    const text = [b.title, ...b.subjects].map(s => ' ' + normalized(s) + ' ').join('|')
    const contains = p => text.includes(' ' + p + ' ')
    const author = normalized(b.author)
    topics.forEach((t, n) => {
      if (postings[n].has(i) || t.exclude.some(contains)) return
      const by = ['Artist', 'US president', 'Person'].includes(t.kind) && t.phrases.includes(author)
      if (!by && !t.phrases.some(contains)) return
      const fiction = b.categories.some(c => /fiction/i.test(c)) && ['History', 'Place', 'US president'].includes(t.kind)
      const score = fiction ? 105 : by ? 630 : 400
      const why = fiction ? 'Fiction' : by && t.kind === 'Person' ? 'By the creator' : ''
      postings[n].set(i, [score, why])
      b._topics ??= []
      b._topics.push([n, score, why])
    })
    const areas = new Set(b._areas)
    for (const a of discovery.areas || []) {
      if (a.tags.some(tag => b.categories.includes(tag)) || a.videoKinds?.includes(b.kind)) areas.add(a.slug)
    }
    for (const [n] of b._topics || []) for (const slug of topics[n].areas || []) areas.add(slug)
    b._areas = [...areas].sort()
  }
  if (discovery) books.forEach((b, i) => {
    for (const [n, score, why] of b._topics || []) postings[n].set(i, [score, why])
    if (b.recent) addNew(b, i)
  })
  // Mirror Dictionary.resolve. Only recognized modifiers can qualify a topic.
  function resolve(words) {
    const {aliases, qualifiers} = discovery
    if (words[0] === 'the') words = words.slice(1)
    for (let size = words.length; size > 0; size--) {
      for (let i = 0; i + size <= words.length; i++) {
        const alias = words.slice(i, i + size).join(' ')
        if (!Object.hasOwn(aliases, alias)) continue
        const n = aliases[alias]
        let rest = [...words.slice(0, i), ...words.slice(i + size)]
        if (topics[n].kind === 'US president')
          rest = rest.filter(w => !['president','presidency','administration','of','s'].includes(w))
        else if (rest[0] === 'history' && rest[1] === 'of') rest.splice(1, 1)
        if (rest.every(w => qualifiers.includes(w) || /^\d{4}$/.test(w))) return {n, rest}
      }
    }
  }

  return function find(params = {}) {
    if (typeof params.entries === 'function') params = Object.fromEntries(params)
    const {q = '', source, language, voice, category, format, picks, skipPicks, sort, kind} = params
    const {frequency, year, place, preview: availability} = params
    const {movement, artist, country, medium, period, rights, illustrated} = params
    const artFilter = movement || artist || country || medium || period || rights || illustrated || format === 'art'
    const span = period && /^(-?[0-9]{1,4})-([0-9]{1,4})$/.exec(period)
    const datasetFilter = frequency || year || place || availability || format === 'dataset'
    const limit = Math.max(1, Math.min(100, Number(params.limit ?? 24)))
    const offset = Math.max(0, Math.min(10000000, Number(params.offset || 0)))
    const ids = params.ids == null ? null : new Set(Array.isArray(params.ids) ? params.ids : JSON.parse(params.ids))
    const query = q.trim().slice(0, 200)
    const words = tokens(query).slice(0, 12)
    if (query && !words.length) return {total: 0, books: []}
    const match = discovery && !params.keywords && resolve(words)
    const subject = match ? topics[match.n] : undefined
    const candidates = match ? postings[match.n] : undefined
    const terms = (match ? match.rest : words).map(word => ' ' + word)
    if (terms.length && !text) {
      text = books.map(index)
      average = lengths.reduce((sum, n) => sum + n, 0) / size || 1
    }
    const versionMatches = v => {
      if (source && source !== v.source) return false
      if (language && !v.language.split(', ').includes(language)) return false
      if (voice && voice !== (v.reader_count === 1 ? 'solo' : v.reader_count > 1 ? 'multi' : '')) return false
      return true
    }
    const filtered = params.area || ids || picks || skipPicks || source || language || voice || category || format || kind || datasetFilter || artFilter
    function matches(b) {
      if (ids && !ids.has(b.id)) return false
      if ((picks && b.pick == null) || (skipPicks && b.pick != null)) return false
      if (params.area && !b._areas?.includes(params.area)) return false
      if (category && !b.categories.includes(category)) return false
      if (kind && b.kind !== kind) return false
      if ((format === 'video' && !b.kind) || (format === 'books' && (b.kind || b.dataset || b.art))) return false
      if ((format === 'ebook' || format === 'both') && !b.ebook) return false
      if ((format === 'audio' || format === 'both') && !b.audio) return false
      if (datasetFilter && !b.dataset) return false
      if (artFilter && !b.art) return false
      if (b.art) {
        const a = b.art
        return !voice && !language && (!source || a.source === source || a.alternate?.some(v => v.source === source)) &&
          (!artist || artist === b.author) && (!country || country === a.country) &&
          (!medium || medium === a.medium) && (!movement || a.movements.includes(movement)) &&
          (rights !== 'public' || a.publicDomain) && (!illustrated || b.cover) &&
          (!period || (span && b.year != null && b.year >= +span[1] && b.year <= +span[2]))
      }
      if (b.dataset) {
        const d = b.dataset
        return !voice && !language && (!source || d.source === source) &&
          (!frequency || d.frequency === frequency) && (!place || d.places.includes(place)) &&
          (!year || (d.observationYears ? d.observationYears.includes(+year) : +year >= d.start && +year <= d.end)) &&
          (!availability || (availability === 'links' ? !d.chart : !!d.chart))
      }
      if (source || language || voice)
        return (format !== 'audio' && b.editions.some(versionMatches)) ||
               (format !== 'ebook' && b.recordings.some(versionMatches)) ||
               Boolean(b.videos?.some(versionMatches))
      return true
    }

    const explicit = Object.hasOwn(orders, sort)
    const rank = (terms.length || match) && !picks && !explicit && sort !== 'random'
    const indices = candidates ? candidates.keys() : !terms.length && !picks && sort !== 'random'
      ? byOrder(explicit ? sort : (format === 'video' || format === 'dataset' || format === 'art') ? 'featured' : 'popular') : all
    const hits = []
    const counts = new Uint32Array(terms.length)
    for (const i of indices) {
      let ok = true
      for (let k = 0; k < terms.length; k++) {
        if (text[i].includes(terms[k])) counts[k]++
        else ok = false
      }
      if (subject?.kind === 'Place' && books[i].dataset && match.rest.includes('history')) continue
      if (ok && (!filtered || matches(books[i]))) hits.push(i)
    }
    if (!hits.length && terms.length && !filtered && !match)
      return {total: 0, books: [], suggestion: suggestion(words)}
    if (sort === 'random') {
      for (let i = hits.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1))
        ;[hits[i], hits[j]] = [hits[j], hits[i]]
      }
    } else if (explicit && (candidates || indices === all)) hits.sort(orders[sort])
    else if (picks) hits.sort((i, j) => books[i].pick - books[j].pick)
    else if (rank && candidates) {
      for (const i of hits) {
        scores[i] = candidates.get(i)[0] + (format === 'video' && titles[i] === asciiLower(query) ? 2000 : 0)
      }
      hits.sort((i, j) => scores[j] - scores[i] || popular(i, j))
    } else if (rank) {
      const idfs = Array.from(counts, n => Math.max(1e-6, Math.log((size - n + .5) / (n + .5))))
      const lower = asciiLower(query)
      const topic = lower.replace(/^the /, '')
      for (const i of hits) {
        const b = books[i]
        scores[i] = relevance(i, lower, terms, idfs)
        if (b.priority && b.dataset?.contexts.some(c =>
          asciiLower(c.name).replace(/^the /, '') === topic || c.aliases?.some(a => asciiLower(a) === topic)))
          scores[i] += 500 - 10 * b.priority
      }
      hits.sort((i, j) => scores[j] - scores[i] || popular(i, j))
    }
    function card(i) {
      const {id, title, author, year, downloads, ebook, audio, cover, kind, videos} = books[i]
      return {id, title, author, year, downloads, ebook, audio, cover: Boolean(cover), kind, dataset: books[i].dataset, art: books[i].art,
        connection: candidates?.get(i)?.[1], provider: videos?.[0]?.source, videoCount: videos?.length, seconds: videos?.[0]?.seconds}
    }
    // Highlight one featured work per type for a matching subject. Keep the
    // full relevance order intact for "View all" and exact-title searches.
    function preview(video) {
      if (subject) return video.slice(0, 4).map(card)
      const normalize = s => fold(s).replace(/^the /, '')
      const topic = normalize(query)
      const picks = video.slice(0, 24).filter(i => books[i].priority != null &&
        books[i].subjects.some(s => normalize(s) === topic))
      picks.sort((i, j) => books[i].priority - books[j].priority)
      const kinds = new Set()
      const selected = []
      for (const i of picks) {
        if (!kinds.has(books[i].kind)) selected.push(i)
        kinds.add(books[i].kind)
      }
      return [...selected, ...video.slice(0, 4).filter(i => !selected.includes(i))].slice(0, 4).map(card)
    }
    // Sample each side of the directory independently, preserving relevance
    // within each. A long run of links must never push a chart off the shelf.
    function datasetShelf(items, size) {
      const charts = items.filter(i => books[i].dataset.chart)
      const links = items.filter(i => !books[i].dataset.chart)
      return {total: items.length, chartTotal: charts.length,
        books: [...charts.slice(0, size), ...links.slice(0, size)].map(card)}
    }
    const result = params.split && format === 'dataset' && !availability
      ? datasetShelf(hits, limit) : {total: hits.length, books: hits.slice(offset, offset + limit).map(card)}
    if (subject) {
      const {name, kind, related, years, terms} = subject
      result.topic = {name, kind, related, years, terms}
    }
    if (params.group && (query || category || params.area) && !format) {
      const featured = list => query ? list : list.sort((i, j) => orders.featured(i, j) || i - j)
      const video = featured(hits.filter(i => books[i].kind))
      const dataset = featured(hits.filter(i => books[i].dataset))
      const art = featured(hits.filter(i => books[i].art))
      const written = hits.length - video.length - dataset.length - art.length
      if (Math.max(video.length, dataset.length, art.length, written) < hits.length) {
        result.groups = {}
        if (art.length) result.groups.art = {total: art.length, books: art.slice(0, 4).map(card)}
        if (video.length) result.groups.video = {total: video.length, books: preview(video)}
        if (dataset.length) result.groups.dataset = datasetShelf(dataset, 3)
        if (written) result.groups.books = {total: written,
          books: hits.filter(i => !books[i].kind && !books[i].dataset && !books[i].art).slice(0, 6).map(card)}
      }
    }
    return result
  }
}
