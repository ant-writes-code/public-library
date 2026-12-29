import { useEffect, useState } from 'react'

export interface Chart {
  labels: string[]
  series: {name: string; values: number[]}[]
  baseline?: number
  focus?: number
}
export interface Dataset {
  source: string
  start: number
  end: number
  unit: string
  places: string[]
  frequency: string
  url: string
  landing?: string
  variants?: {label: string; url: string}[]
  credits?: string[]
  contexts: {name: string; aliases: string[]; year: number; reason: string}[]
  note: string
  access: string
  chart?: Chart
}
export interface Topic {
  name: string
  kind: string
  years?: [number, number]
  terms?: [number, number][]
  related: string[]
}
export interface Coverage {
  total: number
  counts: Record<string, number>
}
export interface Profile extends Topic, Coverage {
  areas: string[]
  image?: string
  role?: string
  aliases?: string[]
}
export interface Area extends Coverage {
  slug: string
  name: string
  image: string
  intro: string
  tags: string[]
  topics: string[]
  guides: string[]
  picks: string[]
  lead: string
  tools: string[]
}
export interface Artwork {
  source: string
  url: string
  date: string
  medium: string
  movements: string[]
  country?: string
  image?: string
  publicDomain?: boolean
  wikidata?: string
  artistId?: string
  alternate?: { source: string; url: string; date: string }[]
}
export interface Book {
  art?: Artwork
  connection?: string
  dataset?: Dataset
  id: string
  title: string
  author: string
  year?: number
  audio: number
  ebook: number
  downloads?: number
  cover: boolean
  kind?: string
  provider?: string
  seconds?: number
  videoCount?: number
}
interface Edition {
  label: string
  source: string
  language: string
  url: string
  issued?: string
  translator?: string
  based_on?: string[]
}
interface Recording extends Edition {
  seconds: number
  narrators: string[]
  sections: number
  reader_count: number
}
export interface Details extends Book {
  _topics?: [number, number, string][]
  _areas?: string[]
  videos?: (Edition & { rights: string; seconds?: number })[]
  editions: Edition[]
  recordings: Recording[]
  description: string
  languages: string[]
  categories: string[]
  subjects: string[]
  wikipedia?: string
  wikidata?: string
  openlibrary?: string
  summary?: string
  revision?: string
  rating?: number
  ratingsCount?: number
  downloadId?: string
}
export interface Chapter {
  title: string
  intro: string
  date?: string
  prompt?: string
  items: { id: string; note: string; focus?: number }[]
}
export interface Group {
  slug: string
  title: string
  description: string
  intro: string
  subject: string
  mode: 'Discover' | 'Learn'
  style: 'tour' | 'shelf' | 'timeline' | 'data' | 'comparison' | 'exhibition'
  time: 'short' | 'evening' | 'weekend' | 'project'
  hero: Pick<Book, 'id' | 'title' | 'author' | 'year'>
  query: string
  pick: string
  chapters: Chapter[]
  books: Book[]
  next: string[]
}
export interface Info {
  areas: Area[]
  profiles: Profile[]
  sourceCounts: Record<string, number>
  formatCounts: Record<string, number>
  artTotal: number
  artImages: number
  artCovers: number
  artSources: string[]
  artArtists: string[]
  artMovements: string[]
  artMedia: string[]
  artCountries: string[]
  datasetTotal: number
  chartTotal: number
  datasetSources: string[]
  datasetPlaces: string[]
  frequencies: string[]
  videoKinds: string[]
  videoSources: string[]
  videoTotal: number
  languages: string[]
  categories: { name: string; count: number }[]
  collections: Group[]
  total: number
  covers: number
  coverBytes: number
}
export interface Results {
  chartTotal?: number
  topic?: Topic
  groups?: Partial<Record<'books' | 'video' | 'dataset' | 'art', Results>>
  books: Book[]
  total: number
  suggestion?: string
}
export type Filters = Record<string, string>

declare global {
  interface Window {
    portableLibrary?: {
      logo: string
      covers: Record<string, string>
      query: (request: string, signal?: AbortSignal) => Promise<unknown>
      status: {
        automatic: boolean
        decided: boolean
        temporary: boolean
        checking: boolean
        added: number
        checked: Record<string, number>
        failed: Record<string, number>
      }
      check: (force: boolean) => void
      schedule: (enabled: boolean) => void
    }
  }
}

export async function queryCatalog<T>(request: string, signal?: AbortSignal): Promise<T> {
  if (window.portableLibrary) return (await window.portableLibrary.query(request, signal)) as T
  const response = await fetch(request, { signal })
  if (!response.ok) throw Error('Catalog request failed')
  return response.json()
}

export function url(path: string, params: Filters = {}) {
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) if (v) q.set(k, v)
  return path + (q.size ? '?' + q : '')
}

export function useApi<T>(request: string, wait = 0) {
  const [state, setState] = useState<{ request: string; data?: T; error?: boolean }>({ request: '' })
  const [revision, refresh] = useState(0)
  useEffect(() => {
    if (!window.portableLibrary) return
    const invalidate = () => refresh((value) => value + 1)
    window.addEventListener('library-change', invalidate)
    return () => window.removeEventListener('library-change', invalidate)
  }, [])
  useEffect(() => {
    if (!request) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const data = await queryCatalog<T>(request, controller.signal)
        if (!controller.signal.aborted) setState({ request, data })
      } catch {
        if (!controller.signal.aborted) setState({ request, error: true })
      }
    }, wait)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [request, wait, revision])
  return state.request === request ? state : { data: undefined, error: false }
}
export function route() {
  const [page, qs] = location.hash.slice(1).split('?')
  return { page: page || 'discover', params: Object.fromEntries(new URLSearchParams(qs)) }
}

export function go(page: string, p: Filters = {}, replace = false) {
  const hash = url('#' + page, p)
  if (replace) {
    history.replaceState(null, '', hash)
    window.dispatchEvent(new Event('hashchange'))
  } else location.hash = hash
}
export function count(n: number) {
  return n.toLocaleString('en-US')
}
