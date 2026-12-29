// Only used by the double-click build. Queries stay local even during an update.
window.portableLibrary = (() => {
  function take(id) {
    const element = document.getElementById(id)
    const value = element.textContent
    element.remove()
    return value
  }
  const {logo,covers,cache,rules} = JSON.parse(take('library-assets'))
  const updateKey = 'library.catalog.v1'
  const preferenceKey = updateKey + '.paused'
  // Earlier builds wrote this key only when the user changed the checkbox.
  // A cached catalog or a missing preference is not permission to go online.
  let saved, preference = null, temporary = false, preferenceUnsaved = false
  try {
    preference = localStorage.getItem(preferenceKey)
    saved = localStorage.getItem(updateKey)
  } catch { temporary = true }
  function permission() {
    return {automatic: preference === 'no', decided: preference === 'no' || preference === 'yes'}
  }
  let status = {...permission(), temporary, checking:false, added:0, checked:{}, failed:{}}
  function updateStatus(next) {
    status = {...status, ...next, ...permission(), temporary:temporary || preferenceUnsaved}
    window.dispatchEvent(new Event('library-status'))
  }
  function check(force = false) {
    // The user can pause checks while the catalog is still being indexed.
    ready?.then(() => {
      if (navigator.onLine && (force || status.automatic)) worker.postMessage({check:true, force})
    }).catch(() => {})
  }
  function schedule(enabled) {
    preference = enabled ? 'no' : 'yes'
    try {
      localStorage.setItem(preferenceKey, preference)
      preferenceUnsaved = false
    } catch { preferenceUnsaved = true }
    updateStatus({})
    if (enabled) check()
  }
  window.addEventListener('storage', event => {
    if (event.key === preferenceKey || event.key === null) {
      // Another tab may already have written a newer value.
      try {
        if (event.storageArea !== localStorage) return
        preference = localStorage.getItem(preferenceKey)
        preferenceUnsaved = false
      } catch { preference = null; preferenceUnsaved = true }
      updateStatus({})
    }
  })
  window.addEventListener('online', () => check())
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
        failed = error
        reject(error)
        for (const entry of pending.values()) entry.reject(error)
        pending.clear()
        worker.terminate()
      }
      worker.onerror = event => stop(Error(event.message))
      worker.onmessage = ({data}) => {
        if (data.status) {
          if (data.snapshot) {
            try {
              // Keep space available for personal lists and bookmarks.
              if (data.snapshot.length > 2000000) throw Error('Catalog cache is full')
              localStorage.setItem(updateKey, data.snapshot)
              temporary = false
            } catch { temporary = true }
          }
          if (data.info) {
            for (const key of Object.keys(cache)) delete cache[key]
            cache['/api/info'] = data.info
            window.dispatchEvent(new Event('library-change'))
          }
          updateStatus(data.status)
          if (data.ready) {
            URL.revokeObjectURL(src)
            resolve()
            check()
          }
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
      worker.postMessage({payload: take('library-books'), info:cache['/api/info'], rules, saved})
      saved = null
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
  return {logo,covers,query,schedule,check,get status() { return status }}
})()
