// fzstd emits blocks synchronously in this worker. Decode UTF-8 and JSON
// Lines incrementally, since a block can end inside a character or a record.
function readBooks(payload) {
  const books = []
  const utf8 = new TextDecoder('utf-8', {fatal: true})
  let rest = ''
  const decoder = new self.fzstd.Decompress((chunk, final) => {
    const lines = (rest + utf8.decode(chunk, {stream: !final})).split('\n')
    rest = lines.pop()
    for (const line of lines) books.push(JSON.parse(line))
  })
  decoder.push(unpackBytes(payload), true)
  if (rest) throw Error('Truncated catalog record')
  return books
}

async function start({payload, total, discovery}) {
  const books = readBooks(payload)
  if (books.length !== total) throw Error('Incomplete book catalog')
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
