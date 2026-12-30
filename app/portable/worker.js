// fzstd emits blocks synchronously in this worker. Decode UTF-8 and JSON
// Lines incrementally, since a block can end inside a character or a record.
function readBooks(payload, report) {
  const books = []
  let last = 0
  const utf8 = new TextDecoder('utf-8', {fatal: true})
  let rest = ''
  const decoder = new self.fzstd.Decompress((chunk, final) => {
    const lines = (rest + utf8.decode(chunk, {stream: !final})).split('\n')
    rest = lines.pop()
    for (const line of lines) books.push(JSON.parse(line))
    // Keep the UI informed without posting a message for every decoded block.
    if (report && books.length - last >= 4096) {
      last = books.length
      report(last)
    }
  })
  decoder.push(unpackBytes(payload), true)
  if (rest) throw Error('Truncated catalog record')
  return books
}

async function start({payload, total, discovery}) {
  const books = readBooks(payload, progress => self.postMessage({progress}))
  if (books.length !== total) throw Error('Incomplete book catalog')
  self.postMessage({progress: total})
  const byId = new Map(books.map(book => [book.id, book]))
  const find = makeSearch(books, discovery)
  self.onmessage = ({data}) => {
    const {id, path, params} = data
    try {
      const result = path === '/api/book' ? byId.get(params.id) : find(params)
      if (!result) throw Error('Unknown work')
      self.postMessage({id, result})
    } catch (error) {
      self.postMessage({id, error: String(error)})
    }
  }
  self.postMessage({ready: true})
}

self.onmessage = ({data}) => start(data).catch(error => self.postMessage({error: String(error)}))
