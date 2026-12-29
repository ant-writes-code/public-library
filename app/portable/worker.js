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

async function start({payload, total, discovery}) {
  const books = await readBooks(payload)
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
