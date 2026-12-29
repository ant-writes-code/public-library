import { DatasetSections } from './Dataset'
import { Fragment, useState, type ReactNode } from 'react'
import {
  ArrowRight, BookOpen, ChartLine, ChevronLeft, ChevronRight, Film, Headphones, Palette, Search,
} from 'lucide-react'
import { count, url, useApi, type Area, type Book, type Details, type Filters,
  type Info, type Profile, type Results, type Topic } from './data'
import { Atlas } from './Atlas'
import { Indicators, Timeline } from './Explorers'
import './categories.css'

type Card = (book: Book, query?: string, topic?: Topic) => ReactNode
const tabs: Filters = {
  subjects: 'Subjects', places: 'Places', time: 'Timeline', movements: 'Art movements',
  indicators: 'Indicators', people: 'People', formats: 'Formats', sources: 'Sources', az: 'A–Z',
}
const media = [
  ['ebook', 'Ebooks', BookOpen], ['audio', 'Audiobooks', Headphones], ['video', 'Video', Film],
  ['dataset', 'Datasets', ChartLine], ['art', 'Artwork', Palette],
] as const
const shelves = {
  books: { name: 'Books & audiobooks', size: 6, style: '' },
  video: { name: 'Video', size: 4, style: ' cinema' },
  dataset: { name: 'Datasets', size: 3, style: ' data-grid' },
  art: { name: 'Artwork', size: 4, style: ' gallery' },
}
type Shelf = keyof typeof shelves
const areaURL = (area: string) => url('#area', {area})
const topicURL = (q: string) => url('#topic', {q})
const tabURL = (tab: string, filters: Filters = {}) => url('#categories', {tab, ...filters})
const plate = (id: string) => window.portableLibrary?.covers[id] ?? url('/api/cover', {id})
const works = (n: number) => count(n) + (n === 1 ? ' work' : ' works')
const fold = (s: string) => s.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[’']/g, '')
const role = (p: Profile) => p.role ?? (['Artist', 'US president', 'Person'].includes(p.kind) ? p.kind : '')

function SubjectGrid({info}: {info: Info}) {
  return <>
    <div className="subject-grid">
      {info.areas.map(a => <a href={areaURL(a.slug)} key={a.slug} className="subject-tile" data-area={a.slug}>
        <div><img src={plate(a.image)} alt=""/></div>
        <h2>{a.name}<ArrowRight size={19}/></h2>
        <p>{a.intro}</p>
        <div className="subject-stat">
          <span>{works(a.total)}</span>
          {media.map(([id, name, Icon]) => a.counts[id] > 0 &&
            <span key={id} title={name + ' · ' + count(a.counts[id])}><Icon size={16} aria-label={name}/></span>)}
        </div>
      </a>)}
    </div>
    <section className="shelf">
      <div className="heading">
        <h2>More shelves</h2>
        <a className="view" href={tabURL('az')}>Browse A–Z <ArrowRight size={16}/></a>
      </div>
      <div className="subject-links">
        {['Classics', 'Science Fiction', "Children's Literature", 'Mystery', 'Reference', 'Other'].map((category, i) =>
          <a key={category} className={'category tint' + i} href={url('#browse', {category})}>{category}</a>)}
      </div>
    </section>
  </>
}

function Formats({info}: {info: Info}) {
  return <>
    <h2>Browse by format</h2>
    <div className="media-index">
      {media.map(([format, name, Icon]) => <a key={format} href={url('#browse', {format})}>
        <Icon/><strong>{name}</strong><span>{works(info.formatCounts[format])}</span><ChevronRight size={16}/>
      </a>)}
    </div>
    <div className="subject-options">
      <h3>Video types</h3>
      <div className="subject-links">{info.videoKinds.map(kind =>
        <a href={url('#browse', {format:'video', kind})} key={kind}>{kind}</a>)}</div>
      <h3>Art media</h3>
      <div className="subject-links">{info.artMedia.map(medium =>
        <a key={medium} href={url('#browse', {format:'art', medium})}>{medium}</a>)}</div>
      <h3>Ways to explore</h3>
      <div className="subject-links">
        <a href={url('#browse', {format:'both'})}>Read and listen to the same work</a>
        <a href={url('#browse', {format:'audio', voice:'solo'})}>Solo narrations</a>
        <a href={url('#browse', {format:'art', illustrated:'1'})}>Art with local thumbnails</a>
        <a href={url('#browse', {format:'dataset', preview:'1'})}>Interactive charts</a>
      </div>
    </div>
  </>
}

function Sources({info}: {info: Info}) {
  const groups: [string, string[]][] = [
    ['books', ['Project Gutenberg', 'Standard Ebooks', 'LibriVox']],
    ['video', info.videoSources], ['dataset', info.datasetSources], ['art', info.artSources],
  ]
  return <>
    <h2>Browse by source</h2>
    <p className="subject-note">Counts include each work once per source. Select a source to explore its holdings in this library.</p>
    {groups.map(([format, sources]) => <section key={format} className="provider-section">
      <h3>{shelves[format as Shelf].name}</h3>
      <div className="name-list">{sources.map(source =>
        <a key={source} href={url('#browse', {source, format: format === 'books'
          ? source === 'LibriVox' ? 'audio' : 'ebook' : format})}>
          <strong>{source}</strong><span>{count(info.sourceCounts[source])}</span><ChevronRight size={16}/>
        </a>)}</div>
    </section>)}
  </>
}

type Entry = { name: string; title: string; total: number; href: string; aliases?: string[] }
function Index({info, people, params}: {info: Info; people: boolean; params: Filters}) {
  const [search, setSearch] = useState('')
  const [letter, setLetter] = useState('')
  const [filter, setFilter] = useState('')
  const area = info.areas.find(a => a.slug === params.area)
  const topics = info.profiles.filter(p => (!people || role(p)) && (!area || (p.total && p.areas.includes(area.slug))))
  const entries: Entry[] = topics.map(p => ({
    name: p.name, title: role(p) || (p.kind === 'Art' ? 'Art movement' : p.kind),
    aliases: p.aliases, total: p.total, href: topicURL(p.name),
  }))
  if (!people && !area) for (const c of info.categories) entries.push({
    name: c.name, title: 'Shelf', total: c.count, href: url('#browse', {category:c.name}),
  })
  const options = [...new Set(entries.map(e => e.title))].sort()
  const text = fold(search.trim())
  const filtered = entries.filter(e => (!filter || e.title === filter) &&
    [e.name, ...e.aliases || []].some(s => fold(s).includes(text)))
  const initial = (s: string) => /^\d/.test(s) ? '#' : fold(s)[0].toUpperCase()
  const letters = new Set(filtered.map(e => initial(e.name)))
  const rows = filtered.filter(e => !letter || initial(e.name) === letter)
    .sort((a, b) => a.name.localeCompare(b.name, 'en', {sensitivity:'base'}))
  const placeholder = people ? 'Find a person' : 'Find a subject or shelf'
  return <>
    <div className="index-tools">
      <h2>{people && area ? 'People in ' + area.name : people ? 'People' : area?.name || 'All subjects & shelves'}</h2>
      <label><Search size={16}/><input type="search" aria-label={placeholder} placeholder={placeholder} value={search}
        onChange={e => {setSearch(e.target.value); setLetter('')}}/></label>
      <select aria-label={people ? 'Role' : 'Entry type'} value={filter}
        onChange={e => {setFilter(e.target.value); setLetter('')}}>
        <option value="">{people ? 'All roles' : 'All types'}</option>
        {options.map(o => <option key={o}>{o}</option>)}
      </select>
    </div>
    <div className="letter-filter" role="group" aria-label="First letter">
      {['All', ...'#ABCDEFGHIJKLMNOPQRSTUVWXYZ'].map(l => <button key={l}
        disabled={l !== 'All' && !letters.has(l)} aria-pressed={l === (letter || 'All')}
        onClick={() => setLetter(l === 'All' ? '' : l)}>{l}</button>)}
    </div>
    <div className="index-summary">
      <span role="status">{count(rows.length)} {rows.length === 1 ? 'entry' : 'entries'}</span>
      {area && <a href={areaURL(area.slug)}>Back to {area.name}</a>}
      {area && <a href={tabURL(people ? 'people' : 'az')}>{people ? 'All people' : 'Show full index'}</a>}
      {text && <a href={url('#search', {q:search})}>Search all works for “{search}”</a>}
    </div>
    <div className="name-list">
      {rows.map(e => {
        const contents = <><strong>{e.name}<small>{e.title}</small></strong>
          <span>{e.total ? count(e.total) : 'No works'}</span></>
        return e.total ? <a key={e.href} href={e.href}>{contents}<ChevronRight size={16}/></a>
          : <div key={e.href}>{contents}</div>
      })}
    </div>
    {!rows.length && <button className="view" onClick={() => {
      setFilter(''); setLetter(''); setSearch('')
    }}>Clear filters</button>}
  </>
}

// Keep the editorial order of handpicked works. For the rest, introduce a second
// creator, video type or data provider before repeating one from the same source.
function preview(format: Shelf, results: Book[], picks: Book[]) {
  const key = (b: Book) => b.dataset?.source || b.kind || b.author
  // Preserve the best topic match even when a lower-ranked work has a thumbnail.
  if (!picks.length && results.length) picks = [results[0]]
  const selected = new Set(picks.map(b => b.id))
  const seen = new Set(picks.map(key))
  const eligible = results.filter(b => !selected.has(b.id))
  const priority = (b: Book) => Number(!!(b.dataset?.chart || b.art && b.cover))
  const diverse: Book[] = [], rest: Book[] = []
  for (const b of eligible.sort((a, b) => priority(b) - priority(a))) {
    if (seen.has(key(b))) rest.push(b)
    else { diverse.push(b); seen.add(key(b)) }
  }
  return [...picks, ...diverse, ...rest].slice(0, shelves[format].size)
}

function ShelfPreview({format, filters, card, topic, picks}: {
  format: Shelf; filters: Filters; card: Card; topic?: Profile; picks: Book[]
}) {
  const {data, error} = useApi<Results>(url('/api/books', {...filters, format, limit:'24', split:format === 'dataset' ? '1' : ''}))
  const {name, style} = shelves[format]
  const link = url('#browse', {...filters, format})
  const chosen = picks.filter(b => (b.art ? 'art' : b.dataset ? 'dataset' : b.kind ? 'video' : 'books') === format)
  return <section className="shelf subject-shelf" data-format={format}>
    <div className="heading"><h2>{name}</h2>
      <a className="view" href={link}>View all{data && ' ' + count(data.total)} <ArrowRight size={16}/></a>
    </div>
    {format === 'dataset' && topic?.years &&
      <p className="period-note">These series cover part or all of the period. Changes may have many causes.</p>}
    {error ? <p>Unable to load this shelf.</p> : !data ? <p role="status">Loading…</p> :
      format === 'dataset' ?
      <DatasetSections books={[true, false].flatMap(charts => {
        const matches = (book: Book) => !!book.dataset?.chart === charts
        return preview(format, data.books.filter(matches), chosen.filter(matches))
      })} render={book => <Fragment key={book.id}>{card(book, topic?.name, topic)}</Fragment>}/> :
      <div className={'grid' + style}>
        {preview(format, data.books, chosen).map(book =>
          <Fragment key={book.id}>{card(book, topic?.name, topic)}</Fragment>)}
      </div>}
  </section>
}

const companionGuides: Record<string, string[]> = {
  Japan: ['japanese-prints'], 'Space Race': ['moon'], 'Apollo 11': ['moon', 'space-race'],
  'Charles Darwin': ['evolution'], 'Claude Monet': ['impressionism'], 'Silent cinema': ['cinema'],
  'Marcus Aurelius': ['stoicism', 'good-life'], Stoicism: ['stoicism'], 'Great Depression': ['year-1936'],
  GDP: ['economy'], Inflation: ['economy'], 'Adam Smith': ['economy'], 'American Civil War': ['civil-war'],
}
function relatedGuides(info: Info, area?: Area, topic?: Profile) {
  const exact = topic ? info.collections.filter(g => fold(g.query) === fold(topic.name))
    .sort((a,b) => Number(b.mode === 'Learn') - Number(a.mode === 'Learn')).map(g => g.slug) : []
  const slugs = area?.guides ?? [...new Set([...exact, ...companionGuides[topic?.name || ''] || []])]
  return slugs.flatMap(slug => info.collections.filter(g => g.slug === slug))
}

function dateRange(p: Profile) {
  const year = (n: number) => n < 0 ? -n + ' BCE' :
    p.kind === 'US president' && n > new Date().getFullYear() ? 'present' : String(n)
  return (p.terms ?? (p.years ? [p.years] : [])).map(([start, end]) =>
    start === end ? year(start) : year(start) + '–' + year(end)).join(', ')
}

function Subject({area, topic, info, card, open}: {
  area?: Area; topic?: Profile; info: Info; card: Card; open: (id: string) => void
}) {
  const [showGuides, setShowGuides] = useState(false)
  const record = area ?? topic!
  const {name, image, total, counts} = record
  const filters: Filters = area ? {area: area.slug} : {q: name}
  const {data, error} = useApi<Results>(area ? url('/api/books', {ids:JSON.stringify(area.picks), limit:'100'}) : '')
  const selected = area?.picks.flatMap(id => data?.books.filter(b => b.id === id) ?? []) ?? []
  const guides = relatedGuides(info, area, topic)
  const lead = area?.lead ?? (topic?.kind === 'Art' || topic?.kind === 'Artist' && !topic.role ? 'art' :
    topic?.kind === 'History' ? 'video' : topic?.kind === 'Subject' && counts.dataset > counts.books ? 'dataset' : 'books')
  const order = (Object.keys(shelves) as Shelf[]).filter(k => counts[k])
    .sort((a, b) => Number(b === lead) - Number(a === lead))
  const active = info.profiles.filter(p => p.total)
  const available = active.filter(p => area && p.areas.includes(area.slug))
  const context = topic?.kind === 'Place' ? 'places' : topic && role(topic) ? 'people' :
    topic?.kind === 'Art' ? 'movements' : topic?.kind === 'History' ? 'time' : ''
  const indicator: Filters = {science: 'climate', technology: 'industry', life: 'health', economics: 'growth'}
  const topics = area?.topics ?? topic!.related
  const parents = info.areas.filter(a => topic?.areas.includes(a.slug))
  return <>
    <div className="subject-trail">
      <a href="#categories"><ChevronLeft size={15}/> Categories</a>
      {context && <a href={tabURL(context)}>{tabs[context]}</a>}
      {parents.map(a => <a key={a.slug} href={areaURL(a.slug)}>{a.name}</a>)}
    </div>
    <section className="subject-banner" data-area={area?.slug}>
      <div>
        <small className="guide-label">{[topic ? role(topic) || topic.kind : 'Subject area',
          topic && dateRange(topic), works(total)].filter(Boolean).join(' · ')}</small>
        <h1>{name}</h1>
        {area && <p>{area.intro}</p>}
        <div className="media-links">
          {media.map(([format, title, Icon]) => counts[format] > 0 &&
            <a key={format} href={url('#browse', {...filters, format})}>
              <Icon size={16}/>{title} <span>{count(counts[format])}</span>
            </a>)}
          <a href={url('#browse', filters)}>All works <ArrowRight size={15}/></a>
        </div>
      </div>
      {image && <button className="subject-image" aria-label="View featured artwork" onClick={() => open(image)}>
        <img src={plate(image)} alt=""/>
      </button>}
    </section>
    {area && <div className="subject-tools">
      {area.tools.map(tab => <a key={tab} href={tabURL(tab, tab === 'indicators' ? {indicator: indicator[area.slug]} :
          tab === 'people' && area.slug !== 'people' ? {area:area.slug} : {})}>
        {tabs[tab]} <ArrowRight size={15}/></a>)}
    </div>}
    <div className="subject-options">
      {!!topics.length && <><h3>{area ? 'Explore topics' : 'Related topics'}</h3>
        <div className="subject-links">
          {topics.map(q => {
            const target = active.find(p => p.name === q || p.aliases?.includes(q))
            if (area && !target) return null
            return <a key={q} href={target ? topicURL(target.name) : url('#search', {q})}>{q}</a>
          })}
          {area && available.length > topics.length &&
            <a className="more-topics" href={tabURL('az', {area:area.slug})}>All {available.length} topics <ArrowRight size={15}/></a>}
        </div></>}
      {area && <><h3>Shelves</h3>
        <div className="subject-links">{area.tags.map(category =>
          <a key={category} href={url('#browse', {category})}>{category}</a>)}</div></>}
    </div>
    {!!guides.length && <div className="guided-links">
      <strong>Guided collections</strong>
      {guides.slice(0, showGuides ? guides.length : 3).map(g => <a key={g.slug} href={url('#collection', {list:g.slug})}>{g.title}<ChevronRight size={15}/></a>)}
      {guides.length > 3 && <button className="view" aria-expanded={showGuides} onClick={() => setShowGuides(!showGuides)}>
        {showGuides ? 'Show fewer' : '+' + (guides.length - 3) + ' more'}
      </button>}
    </div>}
    {area && !data && !error ? <p role="status">Loading selections…</p> :
      order.map(format => <ShelfPreview key={format} format={format} filters={filters}
        topic={topic} picks={selected} card={card}/>)}
  </>
}

export function WorkLinks({book, info, close}: {book: Details; info: Info; close: () => void}) {
  const topics = [...book._topics || []].sort((a, b) => b[1] - a[1]).map(([n]) => info.profiles[n])
  const parents = info.areas.filter(a => book._areas?.includes(a.slug))
  const guides = info.collections.filter(g => g.books.some(b => b.id === book.id))
  if (!parents.length && !topics.length && !guides.length) return null
  const link = (href: string, label: string) => <a href={href} key={href} onClick={close}>{label}</a>
  return <section className="work-links"><h3>Explore further</h3>
    <div className="subject-links">
      {guides.map(g => link(url('#collection', {list:g.slug}), g.title))}
      {topics.slice(0, 8).map(t => link(topicURL(t.name), t.name))}
      {parents.map(a => link(areaURL(a.slug), a.name))}
    </div>
    {topics.length > 8 && <details><summary>More topics ({topics.length - 8})</summary>
      <div className="subject-links">{topics.slice(8).map(t => link(topicURL(t.name), t.name))}</div>
    </details>}
  </section>
}

export function Categories({info, page, params, card, open}: {
  info: Info; page: string; params: Filters; card: Card; open: (id: string) => void
}) {
  const tab = Object.hasOwn(tabs, params.tab) ? params.tab : 'subjects'
  const area = page === 'area' ? info.areas.find(a => a.slug === params.area) : undefined
  const topic = page === 'topic' ? info.profiles.find(p => p.name === params.q && p.total) : undefined
  if (area || topic) return <Subject key={area?.slug ?? topic?.name} area={area} topic={topic} info={info} card={card} open={open}/>
  return <>
    <h1>Categories</h1>
    <div className="category-tabs" role="navigation" aria-label="Browse categories">
      {Object.entries(tabs).map(([key, title]) =>
        <a key={key} href={key === 'subjects' ? '#categories' : tabURL(key)}
          aria-current={tab === key ? 'page' : undefined}>{title}</a>)}
    </div>
    {page !== 'categories' && <p className="subject-note">That topic is unavailable. Choose another subject below.</p>}
    {tab === 'places' ? <Atlas places={info.profiles.filter(p => p.kind === 'Place')} params={params}/>
      : tab === 'time' || tab === 'movements' ? <Timeline profiles={info.profiles} art={tab === 'movements'} params={params}/>
      : tab === 'indicators' ? <Indicators card={card} params={params}/>
      : tab === 'people' || tab === 'az' ? <Index key={tab + params.area} info={info} params={params} people={tab === 'people'}/>
      : tab === 'formats' ? <Formats info={info}/>
      : tab === 'sources' ? <Sources info={info}/>
      : <SubjectGrid info={info}/>}
  </>
}
