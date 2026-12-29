// The standalone file answers every query from its bundled snapshot.
window.portableLibrary = (() => {
  function take(id) {
    const element = document.getElementById(id)
    const value = element.textContent
    element.remove()
    return value
  }
  const {logo,covers: images,cache,rules} = JSON.parse(take('library-assets'))
  // Expand just the requested preview, then cache its original data URL.
  const covers = Object.create(null)
  for (const id of Object.keys(images)) {
    Object.defineProperty(covers, id, {
      enumerable: true, configurable: true,
      get() {
        const bytes = unpackBytes(images[id])
        let encoded
        if (bytes.toBase64) {
          encoded = bytes.toBase64()
        } else {
          let raw = ''
          for (let i = 0; i < bytes.length; i += 16384) {
            raw += String.fromCharCode(...bytes.subarray(i, i + 16384))
          }
          encoded = btoa(raw)
        }
        const value = 'data:image/webp;base64,' + encoded
        Object.defineProperty(covers, id, {value, enumerable: true})
        delete images[id]
        return value
      }
    })
  }
  let worker
  let ready
  let failed
  let serial = 0
  const pending = new Map()

  function initialize() {
    return new Promise((resolve,reject) => {
      const source = new Blob([take('library-worker')],{type:'text/javascript'})
      const src = URL.createObjectURL(source)
      worker = new Worker(src)
      function stop(error) {
        URL.revokeObjectURL(src)
        failed = error
        reject(error)
        for (const entry of pending.values()) entry.reject(error)
        pending.clear()
        worker.terminate()
      }
      worker.onerror = event => stop(Error(event.message))
      worker.onmessage = ({data}) => {
        if (data.ready) {
          URL.revokeObjectURL(src)
          resolve()
        } else if (!data.id) {
          stop(Error(data.error))
        } else {
          const request = pending.get(data.id)
          pending.delete(data.id)
          if (!request) return
          if (data.error) request.reject(Error(data.error))
          else request.resolve(data.result)
        }
      }
      worker.postMessage({payload: take('library-books'), total:cache['/api/info'].total, discovery:rules.discovery})
    })
  }

  async function query(request, signal) {
    if (Object.hasOwn(cache,request)) return cache[request]
    ready ??= initialize()
    await ready
    if (failed) throw failed
    if (signal?.aborted) throw signal.reason
    const [path,qs] = request.split('?')
    const params = Object.fromEntries(new URLSearchParams(qs))
    return new Promise((resolve,reject) => {
      const id = ++serial
      pending.set(id,{resolve,reject})
      signal?.addEventListener('abort',() => {
        pending.delete(id)
        reject(signal.reason)
      },{once:true})
      worker.postMessage({id,path,params})
    })
  }
  // Start indexing in parallel with rendering the precomputed home shelves.
  setTimeout(() => {
    ready ??= initialize()
    ready.catch(error => console.error(error))
  },0)
  return {logo,covers,query}
})()
