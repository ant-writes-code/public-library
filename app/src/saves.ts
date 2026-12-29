import { useCallback, useEffect, useRef, useState } from 'react'
import { queryCatalog, url, type Book, type Results } from './data'

export type Shelf = {name: string; ids: string[]}
type Bookmarks = {ids: string[]; lists: Shelf[]}
export type Visit = {slug: string; chapter: number}
export type PersonalData = Bookmarks & {recent: Visit[]}
type Notice = {message: string; label?: string; action?: () => void}
type Target = {id: string; title: string}

const key = 'library.saved.v2'
const legacyTrail = 'library.collections.v1'
export const guideId = (slug: string) => 'collection:' + slug
export const unlisted = ':unlisted:'

// Older saved shelves may reference a recording now grouped with its text.
const mergedIds = new Map([
  ['lvthe-fireside-chats-by-franklin-d-roosevelt', 'pg5767'],
  ['lvstate-of-the-union-addresses-by-united-states-presidents-1934-1945-by-franklin-d-roosevelt', 'pg5038'],
])
export function currentIds(ids: unknown): string[] {
  if (!Array.isArray(ids)) return []
  return [...new Set(ids.filter(id => typeof id === 'string').map(id => mergedIds.get(id) ?? id))]
}

function read(name: string) {
  try {
    return JSON.parse(localStorage.getItem(name) || 'null')
  } catch {
    return null
  }
}

function restore(): PersonalData {
  const data = read(key)
  const legacy = !Array.isArray(data?.ids)
  const trail = Array.isArray(data?.recent) ? data : read(legacyTrail)
  const visits: unknown = trail?.recent
  const recent = Array.isArray(visits) ? visits.filter(v => typeof v?.slug === 'string' &&
    Number.isSafeInteger(v.chapter) && v.chapter >= 0).slice(0, 40).map(v => ({slug:v.slug, chapter:v.chapter})) : []
  const raw = legacy ? read('library.saved.v1.lists') : data.lists
  // Old versions allowed names now reserved for filters and duplicates differing
  // only by case. Keep both lists accessible and their backups restorable.
  const lists: Shelf[] = []
  const names = new Set<string>()
  for (const shelf of Array.isArray(raw) ? raw : []) {
    if (typeof shelf?.name !== 'string' || !shelf.name.trim()) continue
    const original = shelf.name.trim()
    let name = original
    for (let i = 2; nameError(name, []) || names.has(name.toLowerCase()); i++) {
      const suffix = ' (' + i + ')'
      name = original.slice(0, 40 - suffix.length).trimEnd() + suffix
    }
    names.add(name.toLowerCase())
    lists.push({name, ids:currentIds(shelf.ids)})
  }
  // The previous version kept two independent newest-first sequences with no timestamps.
  const saved = legacy ? [...currentIds(read('library.saved.v1')),
    ...currentIds(trail?.saved).map(guideId)] : currentIds(data.ids)
  return {ids: [...new Set([...saved, ...lists.flatMap(l => l.ids)])], lists, recent}
}

export function nameError(value: string, lists: Shelf[], original?: string) {
  const name = value.trim()
  if (!name) return value ? 'Enter a list name.' : ''
  const normalized = name.toLowerCase()
  if (['all saves', 'not in a list', unlisted].includes(normalized)) return 'Choose a different list name.'
  if (lists.some(l => l.name !== original && l.name.toLowerCase() === normalized)) {
    return 'A list with that name already exists.'
  }
  return ''
}

export function useSaved() {
  const [state, setState] = useState(restore)
  const [temporary, setTemporary] = useState(false)
  const [organizing, setOrganizing] = useState<Target>()
  const [notice, notify] = useState<Notice>()
  const current = useRef(state)
  const {ids, lists, recent} = state
  function organize(item?: Target) {
    if (item) notify(undefined)
    setOrganizing(item)
  }
  useEffect(() => {
    if (!notice) return
    const timer = setTimeout(() => notify(undefined), notice.action ? 5500 : 2400)
    return () => clearTimeout(timer)
  }, [notice])
  useEffect(() => {
    function sync(e: StorageEvent) {
      if (e.key === key || e.key === null) {
        // A storage event may arrive after a newer write in this tab.
        const latest = restore()
        current.current = latest
        setState(latest)
        setTemporary(false)
        notify(undefined)
      }
    }
    window.addEventListener('storage', sync)
    return () => window.removeEventListener('storage', sync)
  }, [])

  // One atomic write restores both lists and reading positions. Ordinary edits
  // can still be used and exported when storage is full or unavailable.
  const write = useCallback((next: PersonalData, restoring = false) => {
    let temporary = false
    try {
      localStorage.setItem(key, JSON.stringify(next))
    } catch {
      if (restoring) return false
      temporary = true
    }
    current.current = next
    setState(next)
    setTemporary(temporary)
    return !temporary
  }, [])
  const visit = useCallback((slug: string, chapter: number) => {
    const data = current.current
    if (data.recent[0]?.slug === slug && data.recent[0].chapter === chapter) return
    write({...data, recent:[{slug, chapter}, ...data.recent.filter(v => v.slug !== slug)].slice(0, 40)})
  }, [write])
  function clear() {
    if (write({...current.current, recent:[]})) localStorage.removeItem(legacyTrail)
  }
  function restoreBackup(next: PersonalData) {
    if (!write(next, true)) return false
    notify({message:'Backup restored'})
    return true
  }
  function commit(next: Bookmarks, message?: Notice) {
    const saved = write({...next, recent:current.current.recent})
    notify(saved ? message : {message:'Changes are temporary in this browser'})
  }
  function undo(message: string): Notice {
    return {message, label:'Undo', action:() => commit({ids, lists}, {message:'Restored'})}
  }
  function toggle(item: Target) {
    const {id} = item
    if (ids.includes(id)) {
      commit({ids: ids.filter(i => i !== id), lists: lists.map(l => ({...l, ids:l.ids.filter(i => i !== id)}))},
        undo('Removed from saved'))
    } else {
      commit({ids:[id, ...ids], lists}, {
        message:'Saved', label:'Add to list', action:() => organize(item),
      })
    }
  }
  function create(name: string, id?: string) {
    commit({
      ids: id && !ids.includes(id) ? [id, ...ids] : ids,
      lists:[...lists, {name, ids:id ? [id] : []}],
    }, id ? undefined : {message:'List created'})
  }
  function rename(list: Shelf, name: string) {
    commit({ids, lists:lists.map(l => l === list ? {...l, name} : l)}, {message:'List renamed'})
  }
  function remove(list: Shelf) {
    commit({ids, lists:lists.filter(l => l !== list)}, undo('List deleted'))
  }
  function assign(list: Shelf, id: string, fromList = false) {
    const member = list.ids.includes(id)
    const members = member ? list.ids.filter(i => i !== id) : [id, ...list.ids]
    commit({
      ids: ids.includes(id) ? ids : [id, ...ids],
      lists:lists.map(l => l === list ? {...l, ids:members} : l),
    }, fromList ? undo('Removed from list') : undefined)
  }

  const journal = {recent, temporary, visit, clear}
  return {ids, lists, toggle, create, rename, remove, assign, temporary, organizing, organize, notice, notify,
    journal, restoreBackup}
}
export type Saves = ReturnType<typeof useSaved>

// Resolve the entire saved set before filtering. Both catalogs cap a response at 100.
export function useSavedBooks(ids: string[]) {
  const [books, setBooks] = useState<Map<string, Book>>()
  const [error, setError] = useState(false)
  const [revision, refresh] = useState(0)
  useEffect(() => {
    const reload = () => refresh(r => r + 1)
    window.addEventListener('library-change', reload)
    return () => window.removeEventListener('library-change', reload)
  }, [])
  useEffect(() => {
    const controller = new AbortController()
    const {signal} = controller
    async function load() {
      const works = ids.filter(id => !id.startsWith(guideId('')))
      const next = new Map<string, Book>()
      for (let start = 0; start < works.length; start += 100) {
        const path = url('/api/books', {ids:JSON.stringify(works.slice(start, start + 100)), limit:'100'})
        const result = await queryCatalog<Results>(path, signal)
        if (signal.aborted) return
        for (const book of result.books) next.set(book.id, book)
      }
      setBooks(next)
    }
    setError(false)
    load().catch(() => { if (!signal.aborted) setError(true) })
    return () => controller.abort()
  }, [ids, revision])
  return {books, error, retry:() => refresh(r => r + 1)}
}
