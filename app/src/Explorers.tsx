import { Fragment, type ReactNode, useState } from 'react'
import { DatasetSections } from './Dataset'
import { ArrowRight, ChevronLeft, ChevronRight } from 'lucide-react'
import { count, url, useApi, type Book, type Filters, type Profile, type Results } from './data'
import './explorers.css'

type Era = { start: number; end: number; focus: number; label: string }
type Dated = Profile & { years: [number, number] }

const historyEras: Era[] = [
  { start: -3100, end: 499, focus: -27, label: 'Ancient world' },
  { start: 500, end: 1499, focus: 1215, label: 'Middle Ages' },
  { start: 1500, end: 1799, focus: 1776, label: 'Early modern' },
  { start: 1800, end: 1899, focus: 1863, label: '19th century' },
  { start: 1900, end: 1944, focus: 1936, label: 'Early 20th' },
  { start: 1945, end: 1999, focus: 1969, label: 'Postwar' },
  { start: 2000, end: 2026, focus: 2008, label: 'Since 2000' },
]
const artEras: Era[] = [
  { start: 1100, end: 1599, focus: 1495, label: 'Before 1600' },
  { start: 1600, end: 1799, focus: 1740, label: '17th & 18th' },
  { start: 1800, end: 1859, focus: 1848, label: 'Early 19th' },
  { start: 1860, end: 1899, focus: 1886, label: 'Late 19th' },
  { start: 1900, end: 1939, focus: 1920, label: 'Early 20th' },
  { start: 1940, end: 1970, focus: 1960, label: 'Mid-century' },
]

// Approximate windows for the ancient world only. They describe the topics,
// never the dates of the catalog records linked from them.
const ancient = new Map<string, [number, number]>([
  ['Ancient Egypt', [-3100, -30]],
  ['Ancient Rome', [-753, 476]],
  ['Roman Empire', [-27, 476]],
])

function dates(start: number, end = start) {
  const year = (n: number) => n < 0 ? -n + ' BCE' : String(n)
  if (start === end) return year(start)
  return (end < 0 ? -start : year(start)) + '–' + year(end)
}

function active(topic: Dated, year: number) {
  return topic.years[0] <= year && topic.years[1] >= year
}

function topicLink(topic: Profile) {
  return url('#topic', { q: topic.name })
}

function topicLinks(topics: Profile[]) {
  return topics.map(t => <a key={t.name} href={topicLink(t)}>{t.name}</a>)
}

function MovementGallery({ topics }: { topics: Dated[] }) {
  // Some objects feature in more than one movement. Show each plate once.
  const picks = topics.flatMap((topic, i) => {
    const id = topic.image
    if (!id || topics.findIndex(t => t.image === id) !== i) return []
    const src = window.portableLibrary ? window.portableLibrary.covers[id] : url('/api/cover', { id })
    return src ? [{ topic, src }] : []
  })
  if (!picks.length) return null
  return <div className="movement-gallery">
    {picks.map(({ topic, src }) => <a key={topic.name} href={topicLink(topic)}>
      <img alt="" src={src} />
      <span>{topic.name}</span>
    </a>)}
  </div>
}

function YearChart({ era, topics, alongside }: { era: Era; topics: Dated[]; alongside: Dated[] }) {
  const [cursor, move] = useState(era.focus)
  // A chronological axis has no year zero. Include both endpoints so that
  // single-year events and events crossing the end of an era stay visible.
  const ordinal = (n: number) => n > 0 ? n - 1 : n
  const year = (n: number) => n >= 0 ? n + 1 : n
  const first = ordinal(era.start)
  const last = ordinal(era.end)
  const percent = (n: number) => 100 * (ordinal(n) - first) / (last - first)
  const also = alongside.filter(t => active(t, cursor))
  const highlights = topics.filter(t => active(t, cursor))
  // Single-year events are hard to hit with a thumb on a centuries-long scale.
  const stops = topics.flatMap(t => t.years).filter(n => n >= era.start && n <= era.end)
  const previous = Math.max(era.start, ...stops.filter(n => n < cursor))
  const next = Math.min(era.end, ...stops.filter(n => n > cursor))

  return <div className="year-chart">
    <div className="year-chart-row year-chart-axis">
      <div className="year-caption">
        <button aria-label={'Previous date, ' + dates(previous)} disabled={cursor === previous}
          onClick={() => move(previous)}><ChevronLeft/></button>
        <div aria-live="polite">
          <strong>{dates(cursor)}</strong>
          <span>{highlights.length ? highlights.length + ' highlighted' : 'Between topics'}</span>
        </div>
        <button aria-label={'Next date, ' + dates(next)} disabled={cursor === next}
          onClick={() => move(next)}><ChevronRight/></button>
      </div>
      <div>
        <input aria-label="Highlight a year" type="range" min={first} max={last}
          value={ordinal(cursor)} aria-valuetext={dates(cursor) + '. ' + highlights.map(t => t.name).join(', ')}
          onChange={e => move(year(e.target.valueAsNumber))} />
        <div className="year-chart-ticks">
          <span>{dates(era.start)}</span><span>{dates(year(Math.round((first + last) / 2)))}</span><span>{dates(era.end)}</span>
        </div>
      </div>
    </div>
    {topics.map(t => {
      const [start, end] = t.years
      const left = percent(Math.max(start, era.start))
      const right = 100 - percent(Math.min(end, era.end))
      return <a key={t.name} className="year-chart-row year-chart-topic" href={topicLink(t)}
        data-active={active(t, cursor)} title={t.name + ' · ' + count(t.total) + ' works'}>
        <div><strong>{t.name}</strong><small>{dates(start, end)}</small></div>
        <div className="year-track" aria-hidden="true">
          <span style={{ left: left + '%', right: right + '%' }}/>
          <i style={{ left: percent(cursor) + '%' }}/>
        </div>
        <ChevronRight size={16}/>
      </a>
    })}
    {!!also.length && <div className="era-links">
      <strong>Also in {dates(cursor)}</strong>
      {topicLinks(also)}
    </div>}
  </div>
}

export function Timeline({ profiles, art, params = {} }: { profiles: Profile[]; art: boolean; params?: Filters }) {
  const tab = art ? 'movements' : 'time'
  const eras = art ? artEras : historyEras
  const era = eras.find(e => e.start === Number(params.era)) ?? eras[art ? 3 : 4]
  const dated: Dated[] = [], alongside: Dated[] = [], broader: Profile[] = []
  for (const t of profiles) {
    if (!t.total) continue
    const isArt = t.kind === 'Art'
    if (!isArt && t.kind !== 'History' && !ancient.has(t.name) && t.name !== 'COVID-19') continue
    const years = t.years ?? ancient.get(t.name)
    if (!years) {
      if (isArt === art) broader.push(t)
    } else if (years[0] <= era.end && years[1] >= era.start) {
      const list = isArt === art ? dated : alongside
      list.push({ ...t, years })
    }
  }
  dated.sort((a, b) => a.years[0] - b.years[0] || a.years[1] - b.years[1] || a.name.localeCompare(b.name))
  broader.sort((a, b) => a.name.localeCompare(b.name))

  return <section className="category-explorer">
    <h2>{art ? 'Art movements' : 'History timeline'}</h2>
    <p>Choose a period and move the slider to see what overlapped. Select a topic to explore its works.</p>
    <div className="era-switch" role="group" aria-label="Choose a period">
      {eras.map(e => <a key={e.start} href={url('#categories', { tab, era: String(e.start) })}
        aria-current={e === era ? 'true' : undefined}>
        {e.label}<small>{dates(e.start, e.end)}</small>
      </a>)}
    </div>
    {art && <MovementGallery topics={dated}/>}
    {dated.length ? <YearChart key={tab + era.start} era={era} topics={dated} alongside={alongside}/> :
      <p role="status">There are no dated topics for this period in the current catalog.</p>}
    <p className="era-note">
      {art ? 'Movement dates are approximate. A movement can appear in several periods.' :
        era.start < 0 ? 'Dates are approximate. The Roman timelines end with the fall of the Western Empire.' :
        'Dates show the years covered by each topic or a person’s lifespan. Accounts and studies may have been published much later.'}
    </p>
    {!!broader.length && <div className="era-more">
      <h3>{art ? 'More traditions and themes' : 'Across the centuries'}</h3>
      <div className="era-links">{topicLinks(broader)}</div>
    </div>}
  </section>
}

// Each comparison uses the same saved catalog previews as search. Different
// sources cover different periods and can use different units and frequencies.
const indicators = [
  {
    slug: 'growth', name: 'Growth', topic: 'GDP', year: 1960,
    question: 'How did living standards change after World War II?',
    note: 'Compare output per person in the US, Britain and Japan. The estimates use the same inflation-adjusted dollars, but averages can hide differences in who benefited.',
    ids: ['maddison-usa', 'maddison-gbr', 'maddison-jpn'],
  },
  {
    slug: 'prices', name: 'Prices', topic: 'Inflation', year: 1933,
    question: 'Did falling prices make food more affordable?',
    note: 'Compare US consumer prices and world grain prices with the share of disposable income Americans spent on food. Watch what happens when incomes fall too.',
    ids: ['fred-cpiaucns', 'owid-699', 'owid-2659'],
  },
  {
    slug: 'jobs', name: 'Jobs & wages', topic: 'Unemployment', year: 2020,
    question: 'What happened to work in the spring of 2020?',
    note: 'Compare unemployment with the share of women in the labor force. Then look at inflation-adjusted hourly compensation. Average pay can rise when lower-paid workers lose their jobs.',
    ids: ['fred-unrate', 'fred-lns11300002', 'fred-comprnfb'],
  },
  {
    slug: 'rates', name: 'Interest rates', topic: 'Great Recession', year: 2008,
    question: 'How quickly did borrowing costs fall in 2008?',
    note: 'Compare the overnight federal funds rate with yields on ten-year Treasury notes and three-month bills. Watch which rates moved before the others.',
    ids: ['fred-fedfunds', 'treasury-yield-curve', 'treasury-bill-rates'],
  },
  {
    slug: 'housing', name: 'Housing', topic: 'Great Recession', year: 2008,
    question: 'When did the housing market start to slow?',
    note: 'Compare the pace of new building across the US. Did construction of single-family homes slow before construction of buildings with five or more units?',
    ids: ['fred-houst', 'fred-houst1f', 'fred-houst5f'],
  },
  {
    slug: 'trade', name: 'Trade', topic: 'Great Recession', year: 2009,
    question: 'How far did trade fall during the financial crisis?',
    note: 'Trace annual US exports and imports in constant dollars. Compare the timing with the annual share of world output traded across borders.',
    ids: ['fred-expgsca', 'fred-impgsca', 'owid-2845'],
  },
  {
    slug: 'industry', name: 'Industry', topic: 'World War II', year: 1943,
    question: 'How did wartime production change the working week?',
    note: 'Compare changes in US industrial output and steel production with estimates of weekly factory hours. Did the peaks coincide?',
    ids: ['fred-indpro', 'usgs-steel', 'owid-2825'],
  },
  {
    slug: 'spending', name: 'Public spending', topic: 'Military spending', year: 1945,
    question: 'How much of the economy went to war?',
    note: 'Compare total US federal spending with American and British defense budgets. Each is expressed as a share of the country’s economic output.',
    ids: ['owid-306', 'omb-defense', 'owid-126'],
  },
  {
    slug: 'markets', name: 'Financial crises', topic: 'Great Depression', year: 1932,
    question: 'What followed the Wall Street crash?',
    note: 'Follow US stocks, bank suspensions and unemployment from 1929. Look for the delay between the market crash and the worst years for workers.',
    ids: ['board-bank-suspensions', 'nber-m11025a', 'nber-m08292a'],
  },
  {
    slug: 'climate', name: 'Climate', topic: 'Climate change', year: 1936,
    question: 'Was a hot year in America a hot year everywhere?',
    note: 'Compare US and global departures from average temperatures with annual readings for the contiguous US. The first two series use different baseline periods. Follow the direction of change over several years.',
    ids: ['owid-959', 'owid-1902', 'noaa-us-tavg'],
  },
  {
    slug: 'health', name: 'Health', topic: 'Public health', year: 2014,
    question: 'As public spending rose, did more Americans have health insurance?',
    note: 'Track public health spending as a share of GDP alongside insurance coverage and life expectancy. Many factors influence how long people live, so a shared trend alone cannot explain the changes.',
    ids: ['owid-478', 'owid-204', 'owid-2855'],
  },
]

type IndicatorCard = (book: Book, query?: string) => ReactNode

function Comparison({ indicator, card }: { indicator: typeof indicators[number]; card: IndicatorCard }) {
  const { ids } = indicator
  const { data, error } = useApi<Results>(url('/api/books', { ids: JSON.stringify(ids), limit: String(ids.length) }))
  const [focus, setFocus] = useState(String(indicator.year))
  if (error) return <p role="alert">Couldn’t load these datasets. Try another indicator or reopen the library.</p>
  if (!data) return <p role="status">Loading datasets…</p>

  const books = data.books.filter(b => b.dataset).sort((a, b) => ids.indexOf(a.id) - ids.indexOf(b.id))
  const coverage = books.flatMap(b => b.dataset?.chart
    ? [new Set(b.dataset.chart.labels.map(label => label.slice(0, 4)))]
    : [])
  const years = coverage.length ? [...coverage[0]].filter(y => coverage.every(set => set.has(y))) : []
  const year = years.includes(focus) ? focus : (years[0] ?? '')

  return <>
    <div className="indicator-question">
      <div>
        <h3>{indicator.question}</h3>
        <p>{indicator.note}</p>
      </div>
      {!!years.length && <label>Jump charts to
        <select value={year} onChange={e => setFocus(e.target.value)}>
          {years.map(y => <option key={y}>{y}</option>)}
        </select>
      </label>}
    </div>
    {books.length < ids.length && <p role="status">Some datasets are unavailable in this catalog.</p>}
    <DatasetSections key={year} books={books} render={book => <Fragment key={book.id}>{card(book, year)}</Fragment>}/>
    {!!years.length && <p className="era-note">Each chart starts at its first observation in {year}. Move the sliders independently. Check dates and units before comparing values.</p>}
  </>
}

export function Indicators({ card, params = {} }: { card: IndicatorCard; params?: Filters }) {
  const active = indicators.find(i => i.slug === params.indicator) ?? indicators[0]
  return <section className="category-explorer">
    <h2>Indicator explorer</h2>
    <p>Follow a question across three datasets. Choose a year to line up the charts, or open a source for more detail.</p>
    <div className="era-links" role="group" aria-label="Choose an indicator">
      {indicators.map(i => <a key={i.slug} href={url('#categories', { tab: 'indicators', indicator: i.slug })}
        aria-current={i === active ? 'true' : undefined}>{i.name}</a>)}
    </div>
    <Comparison key={active.slug} indicator={active} card={card}/>
    <div className="indicator-more">
      <a href={url('#topic', { q: active.topic })}>Explore {active.topic}<ArrowRight size={16}/></a>
      {active.slug !== 'climate' && active.slug !== 'health' && (
        <a href={url('#collection', { list: 'economy' })}>Understanding the economy<ArrowRight size={16}/></a>
      )}
      <a href={url('#browse', { format: 'dataset', preview: '1' })}>All datasets with charts<ArrowRight size={16}/></a>
    </div>
  </section>
}
