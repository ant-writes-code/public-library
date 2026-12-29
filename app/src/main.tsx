import { createRoot } from 'react-dom/client'
import { useState, useEffect, useRef, useContext, createContext, type ReactNode } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Bookmark,
  Compass,
  House,
  LayoutGrid,
  LibraryBig,
  Dices,
  Headphones,
  Film,
  ChartLine,
  Play,
  Search,
  X,
  ChevronRight,
  ChevronLeft,
  ChevronDown,
  Check,
  Layers,
  List,
  Landmark,
  ScrollText,
  Brain,
  Palette,
  Globe2,
  Microscope,
  Settings2,
  Info as InfoIcon,
} from 'lucide-react'
import {
  type Book,
  type Details,
  type Filters,
  type Info,
  type Results,
  type Topic,
  useApi,
  queryCatalog,
  route,
  url,
  go,
  count,
} from './data'
import './styles.css'
import {
  Directory, Guide, GuideGrid, MatchingGuide, featuredGroups,
  surpriseCollection,
} from './Collections'
import { AboutLibrary, UpdateChoice } from './AboutLibrary'
import { Saved, Organizer } from './Saved'
import { guideId, useSaved, type Saves } from './saves'
import { Categories, WorkLinks } from './Categories'
import { VideoArt } from './VideoArt'
import { DatasetCard, DatasetDetail, DatasetSections } from './Dataset'
import { ArtImages, ArtworkCard, ArtworkDetail, ImagePreference } from './Artwork'

const navigation = [
  ['discover', 'Home', House],
  ['categories', 'Categories', LayoutGrid],
  ['collections', 'Collections', LibraryBig],
  ['saved', 'Saved', Bookmark],
] as const
const formats = [
  ['', 'All formats', Layers],
  ['ebook', 'Ebooks', BookOpen],
  ['audio', 'Audiobooks', Headphones],
  ['video', 'Video', Film],
  ['dataset', 'Datasets', ChartLine],
  ['art', 'Artwork', Palette],
] as const
const gridClass: Record<string, string> = { video: ' cinema', dataset: ' data-grid', art: ' gallery' }
const groupTitles = { books: 'Books & audiobooks', video: 'Video', dataset: 'Datasets', art: 'Artwork' }
const suggestedTopics: Record<string, string[]> = {
  video: ['Great Depression', 'Astronomy', 'World War II', 'Sherlock Holmes'],
  dataset: ['Great Depression', 'Dust Bowl', 'World War II', 'Global financial crisis'],
  art: ['Impressionism', 'Bauhaus', 'Pop Art', 'Great Depression'],
}

function groupOrder(first: Book, lead?: string): (keyof typeof groupTitles)[] {
  if (lead === 'art' || (!lead && first.art)) return ['art', 'books', 'video', 'dataset']
  if (lead === 'dataset' || (!lead && first.dataset)) return ['dataset', 'video', 'books', 'art']
  if (lead === 'video' || (!lead && first.kind)) return ['video', 'books', 'dataset', 'art']
  return ['books', 'video', 'dataset', 'art']
}
function workType(book?: Book) {
  return book?.art ? 'artwork' : book?.dataset ? 'dataset' : book?.kind ? 'video' : 'book'
}
const shortcuts = [
  ['literature', BookOpen], ['history', ScrollText], ['science', Microscope],
  ['art', Palette], ['economics', ChartLine], ['philosophy', Brain],
] as const
const library = createContext<{
  saves: Saves
  open: (id: string, index?: number) => void
} | null>(null)

function Failure() {
  return (
    <div className="empty">
      <h2>Couldn’t reach the catalog</h2>
      <p>{window.portableLibrary
        ? 'Open the downloaded HTML file in a current version of Chrome, Edge, Firefox, or Safari.'
        : 'Check that the local Library server is running.'}</p>
      <button className="primary" onClick={() => location.reload()}>
        Try again
      </button>
    </div>
  )
}
function Loading() {
  return (
    <p role="status" className="loading">
      Loading library…
    </p>
  )
}
function Placeholder({ book }: { book: Book }) {
  const hash = Array.from(book.id).reduce((h, c) => (Math.imul(h, 31) + c.charCodeAt(0)) | 0, 0)
  return (
    <div className={'typographic shade' + (Math.abs(hash) % 7)} aria-hidden="true">
      <span>✧</span>
      <strong style={{ fontSize: book.title.length > 45 ? '10cqw' : '13cqw' }}>{book.title}</strong>
      <small>{book.author}</small>
    </div>
  )
}
function Cover({ book }: { book: Book }) {
  const [broken, setBroken] = useState(false)
  if (book.kind) return <VideoArt book={book} />
  return (
    <div className="cover">
      {book.cover && !broken ? (
        <img
          src={window.portableLibrary?.covers[book.id] ?? url('/api/cover', { id: book.id })}
          alt=""
          loading="lazy"
          onError={() => setBroken(true)}
        />
      ) : (
        <Placeholder book={book} />
      )}
    </div>
  )
}
function Save({ book, full = false }: { book: Book; full?: boolean }) {
  const { saves } = useContext(library)!
  const on = saves.ids.includes(book.id)
  const label = on ? 'Remove from saved' : 'Save ' + workType(book)
  return (
    <button
      className={'save ' + (full ? 'full ' : '') + (on ? 'marked' : '')}
      title={label}
      aria-pressed={on}
      aria-label={label + ' · ' + book.title}
      onClick={() => saves.toggle({id:book.id, title:book.title})}
    >
      <Bookmark size={full ? 18 : 19} fill={on ? 'currentColor' : 'none'} />
      {full && (on ? 'Saved' : 'Save')}
    </button>
  )
}
function Card({ book, query = '', topic }: { book: Book; query?: string; topic?: Topic }) {
  const { open } = useContext(library)!
  if (book.art) return <ArtworkCard book={book} topic={topic} open={() => open(book.id)} save={<Save book={book}/>}/>
  if (book.dataset) return (
    <DatasetCard book={book} query={query} topic={topic} open={index => open(book.id, index)} save={<Save book={book}/>}/>
  )
  return (
    <article className={'card' + (book.kind ? ' video-card' : '')}>
      <button
        className="card-main"
        onClick={() => open(book.id)}
        title={book.title + ' · ' + book.author}
      >
        <Cover book={book} />
        <div className="caption">
          <h3>{book.title}</h3>
          <p>{book.author}</p>
          {book.connection && <span className="connection">{book.connection}</span>}
          <div className="availability">
            {book.kind && (
              <span>
                <Film /> {[book.kind, book.year, book.videoCount && book.videoCount > 1
                  ? count(book.videoCount) + ' links' : duration(book.seconds || 0)].filter(Boolean).join(' · ')}
              </span>
            )}
            {!!book.ebook && (
              <span>
                <BookOpen />
                {book.ebook} {book.ebook === 1 ? 'ebook' : 'ebooks'}
              </span>
            )}
            {!!book.audio && (
              <span>
                <Headphones />
                {book.audio} audio
              </span>
            )}
          </div>
        </div>
      </button>
      <Save book={book} />
    </article>
  )
}

function Section({
  title,
  more,
  children,
  actions,
}: {
  title: string
  more?: () => void
  children: ReactNode
  actions?: ReactNode
}) {
  return (
    <section className="shelf">
      <div className="heading">
        <h2>{title}</h2>
        {more && (
          <button className="view" onClick={more}>
            View all <ArrowRight size={17} />
          </button>
        )}
        {actions}
      </div>
      {children}
    </section>
  )
}
function Bookshelf({ name, query, more }: { name: string; query: Filters; more: () => void }) {
  const { data, error } = useApi<Results>(url('/api/books', query))
  const rail = useRef<HTMLDivElement>(null)
  const [edges, setEdges] = useState([true, false])
  function check() {
    const r = rail.current
    if (!r) return
    setEdges([r.scrollLeft < 2, r.scrollLeft + r.clientWidth >= r.scrollWidth - 2])
  }
  useEffect(() => {
    if (!rail.current) return
    rail.current.scrollLeft = 0
    const o = new ResizeObserver(check)
    o.observe(rail.current)
    return () => o.disconnect()
  }, [data])
  function move(dir: number) {
    const r = rail.current
    if (!r || r.children.length < 2) return
    const step = r.children[1].getBoundingClientRect().left - r.children[0].getBoundingClientRect().left
    r.scrollBy({ left: dir * Math.max(1, Math.round(r.clientWidth / step)) * step, behavior: 'smooth' })
  }
  const actions = (
    <div className="controls">
      <button
        className="circle"
        aria-label={'Previous ' + name}
        disabled={!data || edges[0]}
        onClick={() => move(-1)}
      >
        <ChevronLeft />
      </button>
      <button
        className="circle"
        aria-label={'Next ' + name}
        disabled={!data || edges[1]}
        onClick={() => move(1)}
      >
        <ChevronRight />
      </button>
    </div>
  )
  return (
    <Section title={name} more={more} actions={actions}>
      {error ? (
        <Failure />
      ) : data ? (
        <div className={'rail' + (gridClass[query.format] || '')} ref={rail} onScroll={check}>
          {data.books.map((book) => (
            <Card book={book} key={book.id} />
          ))}
        </div>
      ) : (
        <Loading />
      )}
    </Section>
  )
}
function CategoryGrid({info}: {info: Info}) {
  return <div className="categories">
    {shortcuts.map(([slug, Icon], i) => {
      const area = info.areas.find(a => a.slug === slug)
      return area && <a className={'category tint' + i} key={slug} href={url('#area', {area:slug})}>
        <Icon/><span>{area.name}</span>
      </a>
    })}
  </div>
}
function Home({ info, format }: { info: Info; format: string }) {
  if (format) return <Browse info={info} params={{ format }} />
  return (
    <>
      <Bookshelf
        name="Popular picks"
        query={{ picks: '1', format }}
        more={() => go('browse', { format, sort: 'popular' })}
      />
      <Section title="Curated collections" more={() => go('collections')}>
        <GuideGrid groups={featuredGroups(info.collections).slice(0, 4)} />
      </Section>
      {!!info.videoTotal && (
        <Bookshelf
          name="Featured video"
          query={{ format: 'video', sort: 'featured' }}
          more={() => go('browse', { format: 'video' })}
        />
      )}
      {!!info.chartTotal && (
        <Bookshelf
          name="Featured charts"
          query={{ format: 'dataset', sort: 'featured', preview: '1' }}
          more={() => go('browse', { format: 'dataset' })}
        />
      )}
      {!!info.artTotal && (
        <Bookshelf
          name="Featured artwork"
          query={{ format: 'art', sort: 'featured' }}
          more={() => go('browse', { format: 'art' })}
        />
      )}
      <Section title="Browse by category" more={() => go('categories')}>
        <CategoryGrid info={info} />
      </Section>
      <Bookshelf
        name={format === 'ebook' ? 'More popular ebooks' : 'Most recorded'}
        query={{
          format: format || 'audio',
          sort: format === 'ebook' ? 'popular' : 'audio',
          skipPicks: '1',
        }}
        more={() =>
          go('browse', { format: format || 'audio', sort: format === 'ebook' ? 'popular' : 'audio' })
        }
      />
    </>
  )
}
function Hero({ params, page }: { params: Filters; page: string }) {
  const input = useRef<HTMLInputElement>(null)
  const q = params.q || ''
  const format = params.format || ''
  function change(value: string) {
    const next = { ...params, q: value, keywords: '', offset: '', sort: !q || !value ? '' : params.sort }
    go(
      page === 'discover' && value ? 'search' : page === 'search' && !value ? 'discover' : page,
      next,
      page === 'search' || page === 'browse',
    )
  }
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (
        e.key === '/' &&
        !document.querySelector('dialog[open]') &&
        document.activeElement !== input.current
      ) {
        e.preventDefault()
        input.current?.focus()
      }
    }
    window.addEventListener('keydown', shortcut)
    return () => window.removeEventListener('keydown', shortcut)
  }, [])
  return (
    <div className="hero">
      <div className="container">
        <h1>Explore the library</h1>
        <form
          className="search"
          role="search"
          onSubmit={(e) => {
            e.preventDefault()
            if (!q) go('browse', { format })
            input.current?.blur()
          }}
        >
          <button aria-label="Search">
            <Search />
          </button>
          <input
            ref={input}
            placeholder={format === 'art' ? 'Search artists, works or movements' : 'Search books, videos, datasets or artwork'}
            aria-label="Search library"
            autoComplete="off"
            maxLength={200}
            value={q}
            onChange={(e) => change(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                change('')
                input.current?.blur()
              }
            }}
          />
          {q ? (
            <button
              type="button"
              onClick={() => {
                change('')
                input.current?.focus()
              }}
              aria-label="Clear search"
            >
              <X />
            </button>
          ) : (
            <kbd>/</kbd>
          )}
        </form>
        <div className="formats">
          {formats.map(([id, title, Icon]) => (
            <button
              key={id}
              aria-label={title}
              aria-pressed={format === id}
              onClick={() =>
                go(page === 'discover' ? 'browse' : page, {
                  ...params,
                  format: id,
                  source: '',
                  voice: '',
                  kind: '',
                  frequency: '', place: '', preview: '', year: '',
                  artist: '', medium: '', movement: '', country: '', period: '', rights: '', illustrated: '',
                  language: id === 'dataset' || id === 'art' ? '' : params.language,
                  sort: '',
                  offset: '',
                })
              }
            >
              <Icon />
              <span className="format-long">{title}</span>
              <span className="format-short">{id === 'audio' ? 'Audio' : id === '' ? 'All' : title}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

function Select({
  label,
  value,
  options,
  onChange,
}: {
  label: string
  value: string
  options: ([string, string] | string)[]
  onChange: (v: string) => void
}) {
  return (
    <label className={'select ' + (value ? 'chosen' : '')}>
      <select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((opt) => {
          const [id, text] = typeof opt === 'string' ? [opt, opt] : opt
          return (
            <option key={id} value={id}>
              {text}
            </option>
          )
        })}
      </select>
      <ChevronDown size={15} />
    </label>
  )
}
function TopicGuide({ topic, onKeywords }: { topic: Topic; onKeywords: () => void }) {
  const { kind, name, years, terms, related } = topic
  const Icon = kind === 'Place' ? Globe2 : kind === 'US president' ? Landmark
    : kind === 'Art' || kind === 'Artist' ? Palette : Compass
  const periods = terms ?? (years ? [years] : [])
  const dates = periods.map(([a, b]) => a === b ? String(a) :
    a + '–' + (kind === 'US president' && b > new Date().getFullYear() ? 'present' : b)).join(', ')
  return (
    <section className="topic-guide" aria-label="Search topic">
      <div className="topic-title">
        <Icon size={20} />
        <strong>{name}</strong>
        <span>{kind}{dates && ' · ' + (kind === 'Art' ? 'c. ' : '') + dates}</span>
        <a className="view" href={url('#topic', {q:name})}>Explore topic <ArrowRight size={15}/></a>
        <button className="reset" onClick={onKeywords}>Search as keywords</button>
      </div>
      {!!related.length && <div className="topics">
        <span>Explore related</span>
        {related.map(q => <button key={q} onClick={() => go('search', { q })}>{q}</button>)}
      </div>}
    </section>
  )
}

function ArtFilters({ params: p, info, update }: { params: Filters; info: Info; update: (changes: Filters) => void }) {
  return (
    <>
      <Select label="Movement" value={p.movement || ''} onChange={movement => update({ movement })}
        options={[['', 'All movements'], ...info.artMovements]} />
      <Select label="Artist" value={p.artist || ''} onChange={artist => update({ artist })}
        options={[['', 'All artists'], ...info.artArtists]} />
      <Select label="Medium" value={p.medium || ''} onChange={medium => update({ medium })}
        options={[['', 'All media'], ...info.artMedia]} />
      <Select label="Country" value={p.country || ''} onChange={country => update({ country })}
        options={[['', 'All countries'], ...info.artCountries]} />
      <Select label="Period" value={p.period || ''} onChange={period => update({ period })}
        options={[
          ['', 'All periods'], ['-9999-1499', 'Before 1500'], ['1500-1599', '1500–1599'],
          ['1600-1699', '1600–1699'], ['1700-1799', '1700–1799'], ['1800-1899', '1800–1899'],
          ['1900-1949', '1900–1949'], ['1950-1999', '1950–1999'], ['2000-2099', 'Since 2000'],
        ]} />
      <div className="art-options">
        <label className="chart-filter">
          <input type="checkbox" checked={p.rights === 'public'}
            onChange={e => update({ rights: e.target.checked ? 'public' : '' })} />
          Public domain only
        </label>
        <label className="chart-filter">
          <input type="checkbox" checked={p.illustrated === '1'}
            onChange={e => update({ illustrated: e.target.checked ? '1' : '' })} />
          Offline previews only
        </label>
        {!!info.artImages && <ImagePreference />}
      </div>
    </>
  )
}

function Browse({ params: p, info }: { params: Filters; info: Info }) {
  const [view, setView] = useState('grid')
  const area = info.areas.find(a => a.slug === p.area)
  const subject = !p.q && (p.area || p.category) && !p.format
  const lead = !p.q ? (area ?? info.areas.find(a => a.tags.includes(p.category)))?.lead : undefined
  const group = (p.q || subject) && !p.format && !p.sort && !p.offset && view === 'grid' ? '1' : ''
  const overview = p.format === 'dataset' && !p.preview
  const { data, error } = useApi<Results>(url('/api/books', { ...p, group,
    ...(overview ? {split: '1', limit: '6'} : {}) }), p.q ? 190 : 0)
  const offset = Number(p.offset) || 0
  function update(changes: Filters) {
    go('browse', { ...p, offset: '', ...changes })
  }
  const video = p.format === 'video' || info.videoSources.includes(p.source)
  const dataset = p.format === 'dataset' || info.datasetSources.includes(p.source)
  const art = p.format === 'art' || info.artSources.includes(p.source)
  const sort = p.sort || (p.q || subject && view === 'grid' && !offset ? '' : video || dataset || art ? 'featured' : 'popular')
  const audio = p.format === 'audio' || p.voice
  const ebook = p.format === 'ebook' || (p.source && p.source !== 'LibriVox' && !video)
  const filtered = p.area || p.category || p.language || p.voice || p.source || p.skipPicks || p.kind || p.place || p.frequency || p.preview || p.year ||
    p.artist || p.movement || p.medium || p.country || p.period || p.rights || p.illustrated
  const isVideoGrid = video || data?.books.every((b) => b.kind)
  const isDatasetGrid = dataset || data?.books.every(b => b.dataset)
  const isArtGrid = art || data?.books.every(b => b.art)
  const renderDataset = (book: Book) => <Card key={book.id} book={book} query={p.year || p.q} topic={data?.topic}/>
  const heading = p.q
    ? p.format === 'books' ? 'Books & audiobooks' : 'Search results'
    : p.category || ({ audio: 'Audiobooks', ebook: 'Ebooks', both: 'Read & listen', ...groupTitles } as Filters)[p.format] || area?.name || 'All works'

  function chooseSource(source: string) {
    if (info.artSources.includes(source)) {
      update({ source, format: 'art', voice: '', language: '', sort: art ? p.sort : '' })
    } else if (info.datasetSources.includes(source)) {
      update({ source, format: 'dataset', voice: '', language: '', sort: dataset ? p.sort : '' })
    } else if (info.videoSources.includes(source)) {
      update({ source, format: 'video', voice: '', sort: video ? p.sort : '' })
    } else update({ source })
  }
  return (
    <section className="shelf browse">
      {area && <a className="back" href={url('#area', {area: area.slug})}><ChevronLeft size={16}/>{area.name}</a>}
      <div className="heading">
        <h2>{heading}</h2>
        <span className="counter" aria-live="polite">
          {data ? count(data.total) + ' ' + (dataset ? 'dataset' : 'work') + (data.total === 1 ? '' : 's') : ''}
        </span>
        <div className="view-switch">
          <button aria-label="Grid view" aria-pressed={view === 'grid'} onClick={() => setView('grid')}>
            <LayoutGrid />
          </button>
          <button aria-label="List view" aria-pressed={view === 'list'} onClick={() => setView('list')}>
            <List />
          </button>
        </div>
      </div>
      {Object.hasOwn(suggestedTopics, p.format) && !filtered && !p.q && (
        <div className="topics">
          <span>Explore across formats</span>
          {suggestedTopics[p.format].map(q => (
            <button key={q} onClick={() => go('search', { q })}>{q}</button>
          ))}
        </div>
      )}
      <div className={art ? 'filters art-filters' : 'filters'}>
        <Settings2 size={18} />
        {video && (
          <Select
            label="Video type"
            value={p.kind || ''}
            onChange={(kind) => update({ kind })}
            options={[['', 'All video types'], ...info.videoKinds]}
          />
        )}
        {(!art || p.category) && <Select
          label="Category"
          value={p.category || ''}
          onChange={(category) => update({ category })}
          options={[['', 'All categories'], ...info.categories.map((c) => c.name)]}
        />}
        {!dataset && !art && <Select
          label="Language"
          value={p.language || ''}
          onChange={(language) => update({ language })}
          options={[['', 'All languages'], ...info.languages]}
        />}
        <Select
          label="Source"
          value={p.source || ''}
          onChange={chooseSource}
          options={[
            ['', art ? 'All museums' : 'All sources'],
            ...(!audio && !dataset && !art && p.format !== 'video' ? ['Project Gutenberg', 'Standard Ebooks'] : []),
            ...(!dataset && !art && p.format !== 'ebook' && p.format !== 'video' ? ['LibriVox'] : []),
            ...((!p.format || p.format === 'video') && !p.voice ? info.videoSources : []),
            ...((!p.format || dataset) && !p.voice ? info.datasetSources : []),
            ...((!p.format || art) && !p.voice ? info.artSources : []),
          ]}
        />
        {art && <ArtFilters params={p} info={info} update={update}/>}
        {dataset && <>
          <Select label="Geography" value={p.place || ''} onChange={place => update({place})}
            options={[['', 'All places'], ...info.datasetPlaces]} />
          <Select label="Frequency" value={p.frequency || ''} onChange={frequency => update({frequency})}
            options={[['', 'All frequencies'], ...info.frequencies]} />
          <input className="data-year" aria-label="Coverage year" inputMode="numeric" placeholder="Year"
            maxLength={4} value={p.year || ''} onChange={e => update({year: e.target.value.replace(/[^0-9]/g,'')})}/>
        </>}
        {!ebook && !video && !dataset && !art && (
          <Select
            label="Readers"
            value={p.voice || ''}
            onChange={(voice) => update({ voice })}
            options={[
              ['', 'All readers'],
              ['solo', 'Solo reader'],
              ['multi', 'Multiple readers'],
            ]}
          />
        )}
        {filtered && (
          <button className="reset" onClick={() => go('browse', { q: p.q, format: p.format })}>
            Reset
          </button>
        )}
        <div className="sorting">
          <span>Sort by</span>
          <Select
            label="Sort by"
            value={sort}
            onChange={(sort) => update({ sort })}
            options={[
              ...(subject && view === 'grid' && !offset ? [['', 'By format'] as [string, string]] : []),
              ...(p.q ? [['', 'Relevance'] as [string, string]] : []),
              ...(video || dataset || art ? [
                ['featured', art ? 'Most significant' : 'Featured'],
                ['newest', dataset ? 'Latest coverage' : 'Newest first'],
                ['oldest', dataset ? 'Earliest coverage' : 'Oldest first'],
              ] as [string, string][] : [['popular', 'Popularity'] as [string, string]]),
              ...(!dataset && !art && window.portableLibrary?.status.added || sort === 'recent'
                ? [['recent', 'Recently added'] as [string, string]]
                : []),
              ['title', 'Title A–Z'],
              ['author', art ? 'Artist A–Z' : dataset ? 'Publisher A–Z' : video ? 'Creator A–Z' : 'Author A–Z'],
              ...(!dataset && !video && !art ? [['editions', 'Most editions'], ['audio', 'Most recordings']] as [string, string][] : []),
            ]}
          />
        </div>
      </div>
      {dataset && <div className="dataset-modes" role="group" aria-label="Dataset views">
        {[['', 'Overview'], ['1', 'Interactive charts'], ['links', 'More datasets']].map(([preview, label]) =>
          <button key={label} aria-pressed={(p.preview || '') === preview}
            onClick={() => update({preview})}>{label}</button>)}
      </div>}
      {p.q && data && !p.keywords && !offset && !p.format && !filtered &&
        <MatchingGuide groups={info.collections} query={data.topic?.name || p.q}/>}
      {p.keywords && p.q ? (
        <div className="topics">
          <span>Matching keywords</span>
          <button onClick={() => update({ keywords: '' })}>Use topic search</button>
        </div>
      ) : data?.topic && (
        <TopicGuide topic={data.topic} onKeywords={() => update({ keywords: '1' })} />
      )}
      {error ? (
        <Failure />
      ) : !data ? (
        <Loading />
      ) : !data.books.length ? (
        <div className="empty">
          <Search />
          <h2>{dataset && p.preview ? p.preview === 'links' ? 'No matching external datasets' : 'No matching charts' : 'No matching works'}</h2>
          <p>
            {data.suggestion ? (
              <>
                Did you mean{' '}
                <button className="reset" onClick={() => update({ q: data.suggestion! })}>
                  {data.suggestion}
                </button>
                ?
              </>
            ) : (
              data.topic && !p.format && !filtered
                ? 'No direct matches in this catalog. Try a related search or search as keywords.'
                : 'Try fewer words or a different format.'
            )}
          </p>
          {dataset && p.preview ? <button className="primary" onClick={() => update({preview: ''})}>
            Search all datasets
          </button> : <button className="primary" onClick={() => go('discover')}>
            Clear search and filters
          </button>}
        </div>
      ) : data.groups ? (
        groupOrder(data.books[0], lead).map((format) => {
          const results = data.groups![format]
          if (!results) return null
          return (
            <section key={format} className="format-group">
              <div className="heading">
                <h3>{groupTitles[format]}</h3>
                <span className="counter">{count(results.total)}</span>
                {results.total > results.books.length && (
                  <button className="view" onClick={() => update({ format })}>
                    View all <ArrowRight size={17} />
                  </button>
                )}
              </div>
              {format === 'dataset' && data.topic?.years && (
                <p className="period-note">These series cover part or all of the period. Changes may have many causes.</p>
              )}
              {format === 'dataset' ? <DatasetSections books={results.books} render={renderDataset}/> :
              <div className={'grid' + (gridClass[format] || '')}>
                {results.books.map((book) => <Card key={book.id} book={book} query={p.year || p.q} topic={data.topic} />)}
              </div>}
            </section>
          )
        })
      ) : (
        <>
          {isDatasetGrid ? <DatasetSections books={data.books} view={view} render={renderDataset}
            totals={overview ? data : undefined} showAll={overview ? preview => update({preview}) : undefined}/> :
          <div className={view + (isVideoGrid ? ' cinema' : isArtGrid ? ' gallery' : '')}>
            {data.books.map((b) => (
              <Card book={b} key={b.id} query={p.year || p.q} topic={data.topic} />
            ))}
          </div>}
          {!overview && data.total > 24 && (
            <div className="pages">
              <button
                disabled={!offset}
                className="circle"
                aria-label="Previous page"
                onClick={() => update({ offset: String(offset - 24) })}
              >
                <ChevronLeft />
              </button>
              {count(offset + 1)}–{count(offset + data.books.length)} of {count(data.total)}
              <button
                disabled={offset + 24 >= data.total}
                className="circle"
                aria-label="Next page"
                onClick={() => update({ offset: String(offset + 24) })}
              >
                <ChevronRight />
              </button>
            </div>
          )}
          {sort === 'featured' && (
            <p className="note">{art ? 'The most significant works are a curated selection. Works of equal rank appear in title order.' :
              'Hand-picked ' + (dataset ? 'datasets' : 'videos') + ' appear first, followed by other titles in alphabetical order.'}</p>
          )}
          {((!sort && !p.q) || sort === 'popular') && (
            <p className="note">
              Popularity uses the most downloaded Gutenberg edition of each work in the March 2026
              snapshot. Works without download data appear last.
            </p>
          )}
        </>
      )}
    </section>
  )
}

function Link({ href, children }: { href?: string; children: ReactNode }) {
  return href && /^https?:\/\//.test(href) ? (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
      <ArrowUpRight size={16} />
    </a>
  ) : null
}
function duration(seconds: number) {
  if (!seconds) return ''
  const mins = Math.max(1, Math.round(seconds / 60))
  return (mins >= 60 ? Math.floor(mins / 60) + 'h ' : '') + (mins % 60) + 'm'
}
function AddToList({book}: {book: Pick<Book, 'id' | 'title'>}) {
  const {saves} = useContext(library)!
  const n = saves.lists.filter(l => l.ids.includes(book.id)).length
  return <button className="view" onClick={() => saves.organize({id:book.id, title:book.title})}>
    My lists{n ? ' (' + n + ')' : ''} <ChevronDown size={15}/>
  </button>
}
function VideoLinks({ book, query, source, language }: {
  book: Details; query: string; source?: string; language?: string
}) {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean)
  const videos = book.videos!
  const course = book.kind === 'Course'
  const score = (v: typeof videos[number]) =>
    Number(v.source === source) * 3 + Number(v.language === language) * 2 +
    Number(terms.length > 0 && terms.every(t => v.label.toLowerCase().includes(t)))
  const items = [...videos].sort((a, b) => score(b) - score(a))
  return (
    <>
      <h3 className="video-heading"><Play size={17} />
        {course ? 'Lectures & course links' : videos.length > 1 ? 'Versions & parts' : 'Where to watch'}
      </h3>
      <div className="versions">
        {items.map((v) => (
          <div className="version" key={v.url}>
            <div>
              <strong>{v.label}</strong>
              <p>{[v.source, v.language !== 'Unknown' && v.language, duration(v.seconds || 0)].filter(Boolean).join(' · ')}</p>
              <p>{v.rights}</p>
            </div>
            <Link href={v.url}>{v.url.includes('youtube.com') ? 'YouTube' : 'View source'}</Link>
          </div>
        ))}
      </div>
    </>
  )
}
function Work({
  book: b,
  format,
  language,
  query,
  source,
  close,
}: {
  book: Details
  format: string
  language: string
  query: string
  source?: string
  close: () => void
}) {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean)
  const readerMatch = (r: Details['recordings'][number]) =>
    terms.length > 0 &&
    r.narrators.some((reader) => terms.every((t) => reader.toLowerCase().includes(t)))
  const audioOnly =
    language &&
    !b.editions.some((e) => e.language.split(', ').includes(language)) &&
    b.recordings.some((r) => r.language === language)
  const preferAudio = format === 'audio' || (!format && (!!audioOnly || b.recordings.some(readerMatch)))
  const [audio, setAudio] = useState(!b.ebook || (!!b.audio && preferAudio))
  const [lang, setLang] = useState(b.languages.includes(language) ? language : '')
  const matches = (l: string) => !lang || l.split(', ').includes(lang)
  const editions = b.editions.filter((e) => matches(e.language))
  const recordings = b.recordings
    .filter((r) => matches(r.language))
    .sort((a, c) => {
      const priority = (l: string) => (l === 'English' ? 0 : 1)
      return (
        Number(readerMatch(c)) - Number(readerMatch(a)) ||
        priority(a.language) - priority(c.language) ||
        a.language.localeCompare(c.language) ||
        a.label.localeCompare(c.label, undefined, { numeric: true })
      )
    })
  function browse(filters: Filters) {
    close()
    go('browse', filters)
  }
  const signals = b.downloads != null || b.rating
  return (
    <>
      <div className={'intro' + (b.kind ? ' intro-video' : '')}>
        <Cover book={b} />
        <div>
          <h2 id="modal-title">{b.title}</h2>
          <div className="byline">
            <button onClick={() => browse({ q: b.author })}>{b.author}</button>
            {!!b.year && ' · ' + (b.year < 0 ? -b.year + ' BCE' : b.year)}
          </div>
          <div className="tags">
            {b.categories.slice(0, 4).map((c) => (
              <button key={c} onClick={() => browse({ category: c, format: b.kind ? 'video' : '' })}>
                {c}
              </button>
            ))}
          </div>
          <div className="organize">
            <Save full book={b} />
            <AddToList book={b} />
          </div>
        </div>
      </div>
      {b.description && <p className="summary">{b.description}</p>}
      {!b.description && !!b.subjects.length && (
        <p className="summary">{b.subjects.slice(0, 4).join(' · ')}</p>
      )}
      {b.summary && b.revision && (
        <p className="summary">
          {b.summary} <Link href={b.revision}>Wikipedia contributors</Link> ·{' '}
          <Link href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</Link>
        </p>
      )}
      {signals && (
        <div className="stats">
          {b.downloads != null && (
            <span>
              {count(b.downloads)} downloads · Gutenberg #{b.downloadId} · 30-day count, March 2026
            </span>
          )}
          {!!b.rating && (
            <span>
              {' '}
              ★ {b.rating.toFixed(1)} on Open Library ({b.ratingsCount} ratings)
            </span>
          )}
        </div>
      )}
      <div className="outbound">
        <Link href={b.wikipedia}>Wikipedia</Link>
        <Link href={b.openlibrary}>Open Library</Link>
        <Link href={b.wikidata}>Wikidata</Link>
      </div>
      {b.videos ? (
        <VideoLinks book={b} query={query} source={source} language={language} />
      ) : <>
      <div className="tabs">
        {!!b.ebook && (
          <button aria-pressed={!audio} onClick={() => setAudio(false)}>
            <BookOpen />
            Ebooks ({editions.length})
          </button>
        )}
        {!!b.audio && (
          <button aria-pressed={audio} onClick={() => setAudio(true)}>
            <Headphones />
            Audiobooks ({recordings.length})
          </button>
        )}
        {b.languages.length > 1 && (
          <Select
            label="Filter editions by language"
            value={lang}
            options={[['', 'All languages'], ...b.languages]}
            onChange={setLang}
          />
        )}
      </div>
      <div className="versions">
        {!(audio ? recordings : editions).length && (
          <p>
            No {audio ? 'recordings' : 'editions'} in {lang}.{' '}
            <button className="reset" onClick={() => setLang('')}>
              Show all languages
            </button>
          </p>
        )}
        {audio
          ? recordings.map((r) => (
              <div className="version" key={r.url}>
                <div>
                  <strong>
                    {r.narrators.length
                      ? r.narrators.slice(0, 3).join(', ') +
                        (r.narrators.length > 3 || r.reader_count > r.narrators.length
                          ? ' and others'
                          : '')
                      : r.reader_count > 1
                        ? r.reader_count + ' readers'
                        : 'LibriVox volunteers'}
                  </strong>
                  <p>
                    {[
                      r.language,
                      duration(r.seconds),
                      r.reader_count === 1
                        ? 'Solo reader'
                        : r.reader_count > 1
                          ? 'Multiple readers'
                          : '',
                      r.sections + ' sections',
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </p>
                  {r.label !== b.title && <p>{r.label}</p>}
                </div>
                <Link href={r.url}>LibriVox</Link>
              </div>
            ))
          : editions.map((e) => (
              <div className="version" key={e.url}>
                <div>
                  <strong>{e.source}</strong>
                  <p>
                    {e.language} · {e.label}
                    {e.issued ? ' · Released ' + e.issued.slice(0, 4) : ''}
                  </p>
                  {e.translator && <p>Translated by {e.translator}</p>}
                  {!!e.based_on?.length && <p>Based on Gutenberg #{e.based_on.join(', #')}</p>}
                </div>
                <Link href={e.url}>View ebook</Link>
              </div>
            ))}
      </div>
      </>}
      <p className="note">
        Links open on the provider’s website. Check availability and copyright in your country.
      </p>
    </>
  )
}
function SavedNotice() {
  const {notice} = useContext(library)!.saves
  return notice && <div className="toast" role="status">
    <Check size={17} /> {notice.message}
    {notice.action && <button onClick={notice.action}>{notice.label}</button>}
  </div>
}
function Modal({ id, index, params, close, info }: { info: Info; id: string; index?: number; params: Filters; close: () => void }) {
  const ref = useRef<HTMLDialogElement>(null)
  const { data, error } = useApi<Details>(url('/api/book', { id }))
  useEffect(() => {
    const el = ref.current!
    el.showModal()
    document.body.style.overflow = 'hidden'
    return () => {
      el.close()
      document.body.style.overflow = ''
    }
  }, [])
  return (
    <dialog
      aria-labelledby="modal-title"
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <div className="modal">
        <button className="circle close" aria-label={'Close ' + workType(data)} onClick={close}>
          <X />
        </button>
        {error ? (
          <Failure />
        ) : data?.art ? (
          <ArtworkDetail book={data} close={close}
            actions={<><Save full book={data}/><AddToList book={data}/></>}/>
        ) : data?.dataset ? (
          <DatasetDetail book={data} initial={index} query={params.q || params.year || ''}
            actions={<><Save full book={data}/><AddToList book={data}/></>}/>
        ) : data ? (
          <Work
            book={data}
            query={params.q || ''}
            source={params.source}
            format={
              params.voice || params.source === 'LibriVox'
                ? 'audio'
                : params.source
                  ? 'ebook'
                  : params.format
            }
            language={params.language}
            close={close}
          />
        ) : (
          <Loading />
        )}
        {data && <WorkLinks book={data} info={info} close={close}/>}
      </div>
      <SavedNotice/>
    </dialog>
  )
}

function CatalogUpdates() {
  const portable = window.portableLibrary!
  const [status, setStatus] = useState(portable.status)
  const [online, setOnline] = useState(navigator.onLine)
  useEffect(() => {
    const sync = () => {
      setStatus(portable.status)
      setOnline(navigator.onLine)
    }
    sync()
    const events = ['library-status', 'online', 'offline']
    events.forEach((name) => window.addEventListener(name, sync))
    return () => events.forEach((name) => window.removeEventListener(name, sync))
  }, [portable])
  const names: Filters = { pg: 'Project Gutenberg', lv: 'LibriVox', se: 'Standard Ebooks', film: 'Archive Watch' }
  const failed = Object.keys(status.failed).map((key) => names[key])
  const last = Math.max(0, ...Object.values(status.checked))
  return (
    <div className="updates">
      <div>
        <label>
          <input
            type="checkbox"
            checked={status.automatic}
            onChange={(event) => portable.schedule(event.target.checked)}
          />
          Check weekly for new books and films
        </label>
        <button disabled={!online || status.checking} onClick={() => portable.check(true)}>
          Check now
        </button>
      </div>
      <p role="status">
        {!online ? 'Offline. ' : status.checking ? 'Checking catalogs… ' : ''}
        {last > 0 && 'Last checked ' + new Date(last).toLocaleDateString() + '. '}
        {failed.length > 0 && 'Couldn’t update ' + failed.join(', ') + '. Previous listings are still available. '}
        {status.temporary && 'Your browser couldn’t save the catalog or update preference. '}
        {status.added > 0 && (
          <a href="#browse?sort=recent">Browse recent additions</a>
        )}
      </p>
      <p>
        Checks download listings from GitHub (about 36 MB before compression, plus LibriVox details).
        A weekly check runs when Library is open and online. Check now runs once and leaves the weekly setting unchanged.
        Searches, bookmarks and lists stay on your device.
      </p>
    </div>
  )
}

function App() {
  const content = useRef<HTMLElement>(null)
  const [{ page, params }, setRoute] = useState(route)
  const [images, setImages] = useState(false)
  const { data: info, error } = useApi<Info>('/api/info')
  const saves = useSaved()
  const journal = saves.journal
  const {organize} = saves
  const [modal, setModal] = useState<{id: string; index?: number}>()
  function open(id: string, index?: number) {
    setModal(id ? {id, index} : undefined)
  }
  useEffect(() => {
    function change() {
      const next = route()
      setRoute(next)
      open('')
      organize(undefined)
      if (
        next.page !== page ||
        next.params.list !== params.list ||
        next.params.mode !== params.mode ||
        next.params.offset !== params.offset ||
        next.params.preview !== params.preview ||
        next.params.format !== params.format ||
        next.params.category !== params.category ||
        next.params.area !== params.area ||
        next.params.tab !== params.tab ||
        (page === 'topic' && next.params.q !== params.q)
      )
        window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', change)
    return () => window.removeEventListener('hashchange', change)
  }, [page, params.offset, params.preview, params.format, params.category, params.list, params.mode, params.tab, params.area, params.q])
  async function surprise() {
    if (info && (page === 'collections' || page === 'collection')) {
      const pick = surpriseCollection(info.collections, journal.recent, params)
      go('collection', { list: pick.slug })
      return
    }
    try {
      const res = await queryCatalog<Results>(
        url('/api/books', { format: params.format, limit: '1', sort: 'random',
          area: params.area, category: params.category, q: page === 'topic' ? params.q : '' }),
      )
      open(res.books[0].id)
    } catch {
      saves.notify({message:'Couldn’t load this item'})
    }
  }
  const group = page === 'collection' && info?.collections.find((g) => g.slug === params.list)
  const savedCount = saves.ids.length
  const discovery = ['discover', 'browse', 'search'].includes(page)
  return (
    <ArtImages.Provider value={{ enabled: images, setEnabled: setImages }}>
    <library.Provider value={{ saves, open }}>
      <button className="skip-main primary" onClick={() => {
        content.current?.focus({preventScroll: true})
        content.current?.scrollIntoView()
      }}>Skip to main content</button>
      <header>
        <div className="container bar">
          <a className="brand" href="#discover">
            <img src={window.portableLibrary?.logo ?? '/book.svg'} alt="" />
            Library
          </a>
          <nav aria-label="Main">
            {navigation.map(([to, title, Icon]) => (
              <a
                key={to}
                href={'#' + to}
                aria-current={
                  to === page ||
                  (to === 'discover' && discovery) ||
                  (to === 'categories' && ['area', 'topic'].includes(page)) ||
                  (to === 'collections' && page === 'collection')
                    ? 'page'
                    : undefined
                }
              >
                <Icon />
                {title}
                {to === 'saved' && savedCount > 0 && <span className="pill">{savedCount}</span>}
              </a>
            ))}
          </nav>
          <button className="random" onClick={surprise}
            title={page === 'collections' || group ? 'Pick a surprise collection' : 'Pick a surprise work'}>
            <Dices />
            Surprise me
          </button>
        </div>
      </header>
      {discovery && <Hero params={params} page={page} />}
      <main ref={content} tabIndex={-1} className={'container ' + (!discovery ? 'interior' : '')}>
        {page === 'discover' && window.portableLibrary && <UpdateChoice/>}
        {error ? (
          <Failure />
        ) : !info ? (
          <Loading />
        ) : page === 'discover' ? (
          <Home info={info} format={params.format || ''} />
        ) : discovery ? (
          <Browse info={info} params={params} />
        ) : ['categories', 'area', 'topic'].includes(page) ? (
          <Categories page={page} info={info} params={params} open={open}
            card={(book, query, topic) => <Card book={book} query={query} topic={topic}/>}/>
        ) : page === 'saved' ? (
          <Saved saves={saves} groups={info.collections} open={open} cover={book => <Cover book={book}/>}/>
        ) : group ? (
          <Guide areas={info.areas} key={group.slug} group={group} groups={info.collections} journal={journal}
            resume={!!params.resume} actions={{
              open,
              saved: saves.ids.includes(guideId(group.slug)),
              toggle: () => saves.toggle({id:guideId(group.slug), title:group.title}),
              lists: <AddToList book={{id:guideId(group.slug), title:group.title}}/>,
              cover: book => <Cover book={book}/>,
              save: book => <Save book={book} full/>,
              chart: (book, query) => <Card book={book} query={query}/>,
            }}/>
        ) : (
          <Directory groups={info.collections} journal={journal} params={params}/>
        )}
      </main>
      {info && (
        <footer className="container">
          <div className="library-identity">
            <span>Library · {count(info.total)} works</span>
            <AboutLibrary/>
          </div>
          <details>
            <summary>
              <InfoIcon size={16} /> Catalog information
            </summary>
            {window.portableLibrary && <CatalogUpdates />}
            <p>
              Search runs locally across Project Gutenberg, LibriVox, selected Standard Ebooks editions
              and {count(info.videoTotal)} films, courses and other video works. Featured videos are
              hand-picked. Topic previews highlight different types of video. Lectures and alternate copies
              are grouped under their respective titles.
              Popularity uses Gutenberg download counts from March 2026. Listings may have changed since
              import.
            </p>
            <p>
              Library groups likely matches by creator, title and selected aliases. Check the edition and
              reader details on the provider’s site. Covers illustrate works and may differ from
              individual editions.
            </p>
            <p>
              {count(info.datasetTotal)} datasets · {count(info.chartTotal)} offline charts. Search uses times,
              places and related topics. Previews can cover part of a series. Dataset snapshots update with
              new releases of Library. Check the source for revisions.
            </p>
            <p>
              {count(info.artTotal)} artworks from {info.artSources.length} museum collections · {count(info.artCovers)} offline previews.
              Museum selections and Wikidata links update with new releases of Library. Open a museum record to check
              the current attribution and image rights.
            </p>
            {!!info.artImages && params.format !== 'art' && (
              <div className="art-settings">
                <ImagePreference />
                <p>Online thumbnails request available previews from image providers until the page reloads.
                  A catalog label appears when no image is available.</p>
              </div>
            )}
            <p>
              {info.covers} thumbnails · {(info.coverBytes / 1000000).toFixed(1)} MB · Top 100 per
              category where artwork is available.
            </p>
          </details>
        </footer>
      )}
      {modal && info && <Modal info={info} id={modal.id} index={modal.index} params={group ? {q: group.query} : params} close={() => open('')} />}
      {saves.organizing && <Organizer saves={saves}/>}
      {!modal && !saves.organizing && <SavedNotice/>}
    </library.Provider>
    </ArtImages.Provider>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
