import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  ArrowLeft, ArrowRight, ArrowUpRight, Bookmark, BookOpen, ChartLine, ChevronLeft, ChevronRight,
  Clock3, Film, Headphones, Lightbulb, Palette, Shuffle,
} from 'lucide-react'
import { type Area, type Book, type Filters, type Group, type Results, count, go, url, useApi } from './data'
import { Plate } from './Artwork'
import type { Saves, Visit } from './saves'
import './collections.css'

const features = ['moon', 'good-life', 'adventures-at-sea', 'impressionism', 'great-depression', 'cold-war']
const times = { short: 'Five minutes', evening: 'An evening', weekend: 'A weekend', project: 'Long-term project' }
const formats = {
  tour: 'Guided tour', shelf: 'Bookshelf', exhibition: 'Exhibition',
  comparison: 'Side by side', timeline: 'Timeline', data: 'Data story',
}
const day = Math.floor(Date.now() / 86400000)
type Journal = Saves['journal']

function bySlug(groups: Group[], slugs: string[]) {
  return slugs.flatMap(slug => groups.filter(g => g.slug === slug))
}
function rotated<T>(list: T[], start: number) {
  const n = start % list.length
  return list.slice(n).concat(list.slice(0, n))
}
export function featuredGroups(groups: Group[]) {
  return rotated(bySlug(groups, features), day)
}
function filtered(groups: Group[], params: Filters) {
  return groups.filter(g => (!params.mode || params.mode === 'All' || g.mode === params.mode) &&
    (!params.subject || g.subject === params.subject) && (!params.time || g.time === params.time))
}
export function surpriseCollection(groups: Group[], recent: Visit[], params: Filters) {
  const pool = filtered(groups, params).filter(g => g.slug !== params.list)
  const choices = pool.length ? pool : groups
  // Leave at least one option in a small filtered set.
  const avoid = recent.slice(0, Math.min(10, choices.length - 1)).map(v => v.slug)
  const fresh = choices.filter(g => !avoid.includes(g.slug))
  return fresh[Math.floor(Math.random() * fresh.length)]
}

function Illustration({group, eager = false}: {group: Group; eager?: boolean}) {
  const {id, title, author} = group.hero
  return <img alt="" data-cover={id} title={title + ' · ' + author} loading={eager ? 'eager' : 'lazy'}
    src={window.portableLibrary?.covers[id] ?? url('/api/cover', {id})} />
}

function Media({group}: {group: Group}) {
  const types = [
    [BookOpen, 'Ebooks', group.books.some(b => b.ebook)],
    [Headphones, 'Audio', group.books.some(b => b.audio)],
    [Film, 'Video', group.books.some(b => b.kind)],
    [ChartLine, 'Data', group.books.some(b => b.dataset)],
    [Palette, 'Art', group.books.some(b => b.art)],
  ] as const
  return <div className="guide-media">
    {types.map(([Icon, label, show]) => show && <span key={label}><Icon/>{label}</span>)}
  </div>
}

function guideLink(group: Group) {
  return url('#collection', { list: group.slug })
}

export function GuideGrid({groups, from}: {groups: Group[]; from?: Group}) {
  return <div className="guide-grid">{groups.map(g => {
    const shared = from?.books.find(b => g.books.some(other => other.id === b.id))
    return <a href={guideLink(g)} key={g.slug} className="guide-tile">
      <div className="tile-image"><Illustration group={g}/></div>
      <small>{g.subject} <span>·</span> {times[g.time]}</small>
      <h3>{g.title}</h3>
      <p>{g.description}</p>
      {shared && <p className="shared-work">Also features <em>{shared.title}</em></p>}
    </a>
  })}</div>
}

function Spotlight({groups}: {groups: Group[]}) {
  const picks = bySlug(groups, features)
  const [step, move] = useState(0)
  const pick = picks[step]
  return <section className="guide-banner spotlight" aria-label="Featured collections">
    <div className="guide-copy" aria-live="polite">
      <div className="guide-label">Featured collection <span>·</span> {formats[pick.style]}</div>
      <h2><a href={guideLink(pick)}>{pick.title}</a></h2>
      <p>{pick.description}</p>
      <Media group={pick}/>
      <div className="guide-actions">
        <a className="primary" href={guideLink(pick)}>Explore collection <ArrowRight size={17}/></a>
        <div className="controls">
          <button className="circle" aria-label="Previous collection" onClick={() => move((step + picks.length - 1) % picks.length)}><ChevronLeft/></button>
          <span>{step + 1} / {picks.length}</span>
          <button className="circle" aria-label="Next collection" onClick={() => move((step + 1) % picks.length)}><ChevronRight/></button>
        </div>
      </div>
    </div>
    <a className="guide-image" href={guideLink(pick)} aria-label={'Explore ' + pick.title}>
      <Illustration group={pick} eager/>
    </a>
  </section>
}

function Highlights({groups, journal}: {groups: Group[]; journal: Journal}) {
  const [shift, shuffle] = useState(0)
  const subjects = [...new Set(groups.map(g => g.subject))].sort()
  // Mix subjects every day, even when adjacent entries in the catalog are all novels.
  const discoveries = groups.filter(g => g.mode === 'Discover' && !features.includes(g.slug))
  const stories = rotated(discoveries.filter(g => g.subject === 'Imagination'), day + 2 * shift)
  const classics = rotated(discoveries.filter(g => g.subject === 'Literature'), day + shift)
  const ideas = rotated(discoveries.filter(g => !['Literature', 'Imagination'].includes(g.subject)), day + shift)
  const extras = [stories[0], ideas[0], stories[1], classics[0]]
  const recent = bySlug(groups, journal.recent.map(v => v.slug)).slice(0, 3)
  return <>
    <Spotlight groups={groups}/>
    {recent.length > 0 && <section className="shelf">
      <div className="heading"><h2>Continue exploring</h2>
        <button className="view" onClick={journal.clear}>Clear history</button>
      </div>
      <div className="guide-recent">{recent.map(g => {
        const n = Math.min(journal.recent.find(v => v.slug === g.slug)!.chapter, g.chapters.length - 1)
        return <a key={g.slug} href={guideLink(g) + '&resume=1'}>
          <Illustration group={g}/><div><h3>{g.title}</h3>
            <p>Chapter {n + 1} of {g.chapters.length}</p></div><ChevronRight/>
        </a>
      })}</div>
    </section>}
    <section className="shelf">
      <div className="heading"><h2>Something unexpected</h2>
        <button className="view" onClick={() => shuffle(i => i + 1)}><Shuffle/>Shuffle</button>
      </div>
      <GuideGrid groups={extras}/>
    </section>
    <section className="shelf">
      <div className="heading"><h2>Explore by subject</h2></div>
      <div className="guide-index">{subjects.map(subject =>
        <a key={subject} href={url('#collections', {mode: 'All', subject})}>{subject}
          <span>{groups.filter(g => g.subject === subject).length}</span><ChevronRight/>
        </a>
      )}</div>
    </section>
    <section className="shelf">
      <div className="heading"><h2>How much time do you have?</h2></div>
      <div className="guide-index">{Object.entries(times).map(([time, label]) =>
        <a key={time} href={url('#collections', {mode: 'All', time})}><Clock3/>{label}<ChevronRight/></a>
      )}</div>
    </section>
  </>
}

export function Directory({groups, params, journal}: {groups: Group[]; params: Filters; journal: Journal}) {
  const { mode, time = '', subject = '' } = params
  const pool = filtered(groups, {mode})
  const matches = filtered(pool, params).sort((a,b) => a.title.localeCompare(b.title))
  const subjects = [...new Set(pool.map(g => g.subject))].sort()
  return <div className="guide-directory">
    <div className="guide-top">
      <h1>Collections</h1>
      <div className="guide-tabs">{['', 'Discover', 'Learn', 'All'].map(tab =>
        <a key={tab} href={url('#collections', {mode: tab})} aria-current={(mode || '') === tab ? 'page' : undefined}>
          {tab === 'All' ? 'All ' + groups.length : tab || 'Highlights'}
        </a>)}
      </div>
    </div>
    {journal.temporary && <p className="guide-note">Collection history will last until you reload this page.</p>}
    {!mode ? <Highlights groups={groups} journal={journal}/> : <>
      <div className="guide-filters">
        <p>{mode === 'Discover' ? 'Follow your curiosity through stories, oddities and practical ideas.' :
          mode === 'Learn' ? 'Get to know a subject, one chapter at a time.' : 'Browse the full collection directory.'}</p>
        <select aria-label="Collection subject" value={subject}
          onChange={e => go('collections', {mode, subject: e.target.value, time})}>
          <option value="">All subjects</option>
          {subjects.map(s => <option key={s}>{s}</option>)}
        </select>
        <select aria-label="Time to explore" value={time}
          onChange={e => go('collections', {mode, subject, time: e.target.value})}>
          <option value="">Any length</option>
          {Object.entries(times).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select>
      </div>
      <div className="guide-results">
        <span role="status">{matches.length} {matches.length === 1 ? 'collection' : 'collections'}</span>
        <span>Times are for a suggested visit.</span>
        {(time || subject) && <a className="view" href={url('#collections', {mode})}>Clear filters</a>}
      </div>
      <GuideGrid groups={matches}/>
    </>}
  </div>
}

export function MatchingGuide({groups, query}: {groups: Group[]; query: string}) {
  const norm = (value: string) => value.trim().toLowerCase().replace(/^the /, '')
  const guide = groups.find(g => norm(g.title) === norm(query)) ??
    groups.find(g => g.mode === 'Learn' && norm(g.query) === norm(query)) ??
    groups.find(g => norm(g.query) === norm(query))
  return guide ? <a className="matching-guide" href={guideLink(guide)}>
    <Illustration group={guide}/><span>Explore the collection <strong>{guide.title}</strong></span>
    <ArrowRight size={18}/>
  </a> : null
}

type GuideActions = {
  saved: boolean
  toggle: () => void
  lists: ReactNode
  open: (id: string, index?: number) => void
  cover: (book: Book) => ReactNode
  save: (book: Book) => ReactNode
  chart: (book: Book, query: string) => ReactNode
}

function Selection({book, note, query, actions}: {
  book: Book; note: string; query: string; actions: GuideActions
}) {
  if (book.dataset) return <div className={book.dataset.chart ? 'guide-chart' : 'guide-link'} id={book.id} tabIndex={-1}>
    {actions.chart(book, query)}
    <p>{note}</p>
  </div>
  const open = () => actions.open(book.id)
  const media = book.kind || (book.art ? book.art.medium || 'Artwork' :
    [book.ebook && 'Ebook', book.audio && 'Audiobook'].filter(Boolean).join(' & '))
  const length = book.seconds ? Math.max(1, Math.round(book.seconds / 60)) + ' min' : ''
  const year = book.art?.date || book.year
  return <article id={book.id} tabIndex={-1} className={'guide-pick ' + (book.art ? 'picture' : book.kind ? 'movie' : 'reading')}>
    <button className="pick-image" onClick={open} aria-label={'View ' + book.title}>
      {book.art ? <Plate book={book}/> : actions.cover(book)}
    </button>
    <div className="pick-caption">
      <div className="guide-label">{[media, year, length].filter(Boolean).join(' · ')}</div>
      <h3><button onClick={open}>{book.title}</button></h3>
      <p className="pick-credit">{[book.author, book.art?.source].filter(Boolean).join(' · ')}</p>
      <p>{note}</p>
      <div className="guide-actions">
        {book.art && !book.cover ?
          <a className="view" href={book.art.url} rel="noopener noreferrer" target="_blank">View at museum <ArrowUpRight size={16}/></a> :
          <button className="view" onClick={open}>
            {book.art ? 'View artwork' : book.kind ? 'View video links' : !book.ebook ? 'View recordings' : 'View editions'} <ArrowRight/>
          </button>}
        {actions.save(book)}
      </div>
    </div>
  </article>
}

export function Guide({group, groups, journal, actions, resume, areas}: {
  areas: Area[]
  group: Group; groups: Group[]; journal: Journal; actions: GuideActions; resume: boolean
}) {
  const { slug, chapters, query } = group
  const {saved} = actions
  const remembered = journal.recent.find(v => v.slug === slug)?.chapter ?? 0
  const current = Math.min(remembered, chapters.length - 1)
  const {visit} = journal
  const sections = useRef<HTMLElement[]>([])
  const { data } = useApi<Results>(url('/api/books', {q: query, limit: '12'}))
  const works = new Map(group.books.map(b => [b.id, b]))
  const extras = data?.books.filter(b => !works.has(b.id)).slice(0, 3)
  const other = bySlug(groups, group.next)
  const first = useRef(current)

  function highlight() {
    const item = document.getElementById(group.pick)
    item?.focus({preventScroll: true})
    item?.scrollIntoView({block: 'start'})
  }

  function jump(n: number) {
    const element = sections.current[n]
    element?.focus({preventScroll: true})
    element?.scrollIntoView({block: 'start'})
    visit(slug, n)
  }

  useEffect(() => {
    visit(slug, first.current)
    if (resume) jump(first.current)
    // Remember the chapter in view. Opening a source is not proof it was read.
    function track() {
      const index = sections.current.findIndex(section => {
        const rect = section.getBoundingClientRect()
        return rect.top <= innerHeight * .35 && rect.bottom > innerHeight * .35
      })
      if (index !== -1) visit(slug, index)
    }
    window.addEventListener('scroll', track, {passive: true})
    return () => window.removeEventListener('scroll', track)
  }, [slug, visit, resume])

  return <div className={'guide guide-' + group.style}>
    <div className="guide-top">
      <a className="back" href="#collections"><ArrowLeft size={17}/> All collections</a>
      <div className="organize">
        <button className={'full' + (saved ? ' marked' : '')} aria-pressed={saved} onClick={actions.toggle}>
          <Bookmark fill={saved ? 'currentColor' : 'none'}/>{saved ? 'Collection saved' : 'Save collection'}
        </button>
        {actions.lists}
      </div>
    </div>
    {journal.temporary && <p className="guide-note">Collection history will last until you reload this page.</p>}
    <section className="guide-banner">
      <div className="guide-copy">
        <div className="guide-label">{group.mode} <span>·</span> {group.subject} <span>·</span> {formats[group.style]}</div>
        <h1>{group.title}</h1>
        <p>{group.intro}</p>
        <Media group={group}/>
        <div className="guide-actions">
          <button className="primary" onClick={() => jump(current)}>
            {current ? 'Resume chapter ' + (current + 1) : 'Start here'} <ArrowRight/>
          </button>
          <span>{group.books.length} works · {times[group.time]}</span>
        </div>
      </div>
      <button className="guide-image" onClick={() => actions.open(group.hero.id)} aria-label={'View cover art · ' + group.hero.title}>
        <Illustration group={group} eager/>
        <span>Cover art · {group.hero.title} · {group.hero.author}{group.hero.year && ', ' + group.hero.year}</span>
      </button>
    </section>

    <div className="guide-layout">
      <aside>
        <div className="guide-label">In this collection</div>
        <ol>
          {chapters.map((chapter, i) => <li key={i}>
            <button aria-current={current === i ? 'step' : undefined} onClick={() => jump(i)}>
              <span>{String(i + 1).padStart(2,'0')}</span>{chapter.title}
            </button>
          </li>)}
        </ol>
        <button className="guide-recommendation" onClick={highlight}>
          <span className="guide-label">If you pick just one</span>
          <strong>{works.get(group.pick)!.title} <ArrowRight size={15}/></strong>
        </button>
        <a className="view" href={url('#search', {q: query})}>
          {data?.total ? 'Browse all ' + count(data.total) + ' results' : 'Explore the library'} <ArrowRight size={16}/>
        </a>
      </aside>
      <div className="guide-story">
        {chapters.map((chapter, i) =>
          <section key={i} className="chapter" ref={el => { if (el) sections.current[i] = el }}
            tabIndex={-1} aria-labelledby={'chapter-' + i}>
            <div className="guide-label">
              Chapter {i + 1} of {chapters.length}
              {chapter.date && <> · {chapter.date}</>}
            </div>
            <h2 id={'chapter-' + i}>{chapter.title}</h2>
            <p>{chapter.intro}</p>
            <div className="chapter-items">
              {chapter.items.map(item =>
                <Selection key={item.id} book={works.get(item.id)!} note={item.note}
                  actions={actions} query={item.focus ? String(item.focus) : query}/>
              )}
            </div>
            {chapter.prompt && <div className="guide-prompt"><Lightbulb size={21}/>{chapter.prompt}</div>}
          </section>
        )}
        <section className="beyond">
          <h2>Explore the library</h2>
          <div className="subject-links">
            {data?.topic && data.total > 0 && <a href={url('#topic', {q: data.topic.name})}>{data.topic.name}</a>}
            {areas.filter(a => a.guides.includes(slug)).map(a =>
              <a key={a.slug} href={url('#area', {area: a.slug})}>{a.name}</a>)}
          </div>
          {extras?.map(book => <button key={book.id} onClick={() => actions.open(book.id)}>
            {book.title} <ChevronRight/>
          </button>)}
          <a className="view" href={url('#search', {q: query})}>
            {data?.total ? 'See all ' + count(data.total) + ' results for ' : 'Search for '}“{query}” <ArrowRight size={17}/>
          </a>
        </section>
      </div>
    </div>
    <section className="shelf">
      <div className="heading"><h2>Where to next?</h2></div>
      <GuideGrid groups={other} from={group}/>
    </section>
  </div>
}
