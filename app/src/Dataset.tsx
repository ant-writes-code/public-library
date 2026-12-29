import { useMemo, useRef, useState, type ReactNode } from 'react'
import { ArrowRight, ArrowUpRight, ChartLine, Database, Table2 } from 'lucide-react'
import { type Book, type Chart, type Dataset, type Details, type Topic, count, go } from './data'
import './dataset.css'

const inks = ['#126653', '#bb4d22', '#5c59a0', '#946718']
const value = (n: number) => n.toLocaleString('en-US', { maximumSignificantDigits: 7 })
const tick = (n: number) => n.toLocaleString('en-US', { notation: 'compact', maximumSignificantDigits: 3 })
const month = new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric' })
function date(label: string) {
  if (/^\d{4}-\d\d$/.test(label)) return month.format(new Date(+label.slice(0, 4), +label.slice(5)-1, 1))
  return label.replace('-Q', ' Q')
}
function topicName(s: string) {
  return s.toLowerCase().trim().replace(/^the /, '')
}
function position(data: Dataset, query: string) {
  const chart = data.chart!
  const year = query.match(/\b(1\d{3}|20\d{2})\b/)?.[0]
  const context = data.contexts.find(c => [c.name, ...c.aliases].some(n => topicName(n) === topicName(query)))
  const idx = chart.labels.findIndex(s => s.startsWith(year ?? String(context?.year)))
  if (year && idx >= 0) return idx
  if (idx >= 0 && !['The Great Depression', 'Dust Bowl'].includes(context?.name ?? '')) return idx
  return chart.focus ?? (idx >= 0 ? idx : chart.labels.length - 1)
}
function diff(series: number[], i: number, base: number) {
  const a = series[base], b = series[i]
  const change = a > 0 ? (b - a) * 100 / a : b - a
  return (change > 0 ? '+' : '') + (a > 0 ? change.toFixed(1) + '%' : value(change))
}

function geometry(chart: Chart, small: boolean) {
  const all = chart.series.flatMap(s => s.values)
  const top = Math.max(...all), low = Math.min(...all)
  const gap = top === low ? Math.abs(top) * .05 || 1 : 0
  const height = small ? 80 : 172
  const width = small ? 320 : 560
  const pad = small ? 6 : 60
  const y = (n: number) => 10 + (top + gap - n) / (top-low + gap*2) * height
  const x = (i: number) => pad + (width - pad - 6) * i / (chart.labels.length - 1)
  const ticks = Array.from({ length: small ? 3 : 5 }, (_, i) =>
    top + gap - i * (top-low + 2*gap) / (small ? 2 : 4))
  const paths = chart.series.map(s => s.values.map((v,i) => x(i).toFixed(2) + ',' + y(v).toFixed(2)).join(' '))
  return { x, y, ticks, paths, pad, width, height }
}

export function ChartThumbnail({chart}: {chart: Chart}) {
  const {paths, width, height} = useMemo(() => geometry(chart, true), [chart])
  return <svg className="chart-thumbnail" aria-hidden="true" viewBox={'0 0 ' + width + ' ' + (height + 20)} preserveAspectRatio="none">
    {paths.map((line, i) => <polyline key={i} points={line} fill="none" stroke={inks[i]}
      strokeWidth="1.8" strokeLinejoin="round" vectorEffect="non-scaling-stroke"/>)}
  </svg>
}

function Plot({data, query, small = false, initial, onChange}: {
  data: Dataset; query: string; small?: boolean; initial?: number; onChange?: (index: number) => void
}) {
  const chart = data.chart!
  const {labels, series} = chart
  const [index, setIndex] = useState(() => initial ?? position(data, query))
  function select(i: number) {
    setIndex(i)
    onChange?.(i)
  }
  // A topic can open decades before the default comparison for this series.
  const [base, compare] = useState(chart.baseline != null && chart.baseline < index ? chart.baseline : undefined)
  const { x, y, ticks, paths, pad, width, height } = useMemo(() => geometry(chart, small), [chart, small])
  const label = date(labels[index])
  const last = labels.length - 1
  const readout = series.map(s => s.name + ' ' + value(s.values[index])).join(', ')
  return (
    <div className={small ? 'data-plot small' : 'data-plot'}>
      <div className="plot-title"><span title={data.unit}>{data.unit}</span><strong>{label}</strong></div>
      <svg viewBox={'0 0 ' + width + ' ' + (height + 20)}
        aria-label={data.unit + ', ' + date(labels[0]) + ' to ' + date(labels[last])} role="img"
        onPointerMove={e => {
          if (e.pointerType !== 'mouse') return
          const rect = e.currentTarget.getBoundingClientRect()
          const t = ((e.clientX - rect.left) / rect.width * width - pad) / (x(last) - pad)
          select(Math.max(0, Math.min(last, Math.round(t*last))))
        }}>
        {ticks.map((v, i) => <g key={i}>
          <line x1={pad} x2={x(last)} y1={y(v)} y2={y(v)} stroke="#d9dfd6" strokeDasharray="3 3"/>
          {!small && <text x={pad-8} y={y(v)+4} fontSize="12" fill="#495c54" textAnchor="end">{tick(v)}</text>}
        </g>)}
        {paths.map((line, i) => <polyline key={i} points={line} fill="none" stroke={inks[i]}
          strokeWidth="2.3" strokeLinejoin="round" strokeLinecap="round" strokeDasharray={i === 1 ? '6 3' : undefined}/>)}
        {!small && base != null && <line x1={x(base)} x2={x(base)} y1={2} y2={height+17} stroke="#a67741" strokeDasharray="3 3"/>}
        <line x1={x(index)} x2={x(index)} y1={2} y2={height+17} stroke="#60766b" strokeWidth="1"/>
        {series.map((s,i) => <circle key={i} cx={x(index)} cy={y(s.values[index])} r={small ? 4 : 5}
          fill={inks[i]} stroke="#fff" strokeWidth="1.4"/>)}
      </svg>
      <input type="range" min={0} max={last} value={index} onChange={e => select(+e.target.value)}
        aria-label="Chart date" aria-valuetext={label + ', ' + readout + ', ' + data.unit} />
      <div className="plot-axis"><span>{date(labels[0])}</span><span>{date(labels[last])}</span></div>
      <div className="observations">
        {series.map((s,i) => <div key={i} title={s.name}>
          <i style={{backgroundColor: inks[i]}}/><span>{s.name}</span>
          <strong>{value(s.values[index])}</strong>
          {!small && base != null && <span>{diff(s.values,index,base)}</span>}
        </div>)}
      </div>
      {!small && <div className="comparison">
        {base == null ? <button onClick={() => compare(index)}>Compare from {label}</button> :
          <><span>{index < base ? 'Compared with' : 'Change since'} {date(labels[base])}{series.some(s => s.values[base] <= 0) && ' · absolute for nonpositive baselines'}</span>
            <button onClick={() => compare(undefined)}>Clear comparison</button></>}
      </div>}
      {!small && <details className="data-table">
        <summary><Table2 size={16}/> View values</summary>
        <div tabIndex={0} role="region" aria-label="Scrollable observations">
          <table><caption>Values in {data.unit}</caption>
          <thead><tr><th scope="col">Date</th>{series.map((s,i) => <th scope="col" key={i}>{s.name}</th>)}</tr></thead>
          <tbody>{labels.map((d,j) => <tr key={d}><th scope="row">{date(d)}</th>
            {series.map((s,i) => <td key={i}>{value(s.values[j])}</td>)}</tr>)}</tbody>
        </table></div>
      </details>}
    </div>
  )
}

function Coverage({data}: {data: Dataset}) {
  return <span className="coverage">{data.start}–{data.end} · {data.frequency} · {data.places.slice(0, 2).join(', ')}
    {data.places.length > 2 ? ' +' + (data.places.length-2) : ''}</span>
}

export function DatasetRow({book, open, children}: {
  book: Book; open: () => void; children: ReactNode
}) {
  const d = book.dataset!
  return <article className="dataset-row">
    <button className="dataset-info" onClick={open} aria-label={'Dataset details · ' + book.title}>
      <span>{book.title}</span>
      <small>{d.source} · {d.start}–{d.end} · {d.frequency}{d.places.length === 1 && ' · ' + d.places[0]}</small>
    </button>
    <a href={d.url} target="_blank" rel="noopener noreferrer" aria-label={'Open dataset · ' + book.title}
      title={'Open at ' + new URL(d.url).hostname}>Open <ArrowUpRight size={16}/></a>
    {children}
  </article>
}

export function DatasetSections({books, render, view = 'grid', totals, showAll}: {
  books: Book[]; render: (book: Book) => ReactNode; view?: string
  totals?: {chartTotal?: number; total: number}; showAll?: (mode: string) => void
}) {
  const charts = books.filter(b => b.dataset?.chart)
  const links = books.filter(b => b.dataset && !b.dataset.chart)
  const chartCount = totals?.chartTotal ?? charts.length
  const linkCount = totals ? totals.total - chartCount : links.length
  function heading(label: string, n: number, shown: number, mode: string) {
    return <div className="dataset-heading">
      <h3>{label}</h3>
      {showAll && n > shown && <button className="view" onClick={() => showAll(mode)}>
        View all {count(n)} <ArrowRight size={16}/>
      </button>}
    </div>
  }
  return <div className="dataset-sections">
    {!!charts.length && <>
      {showAll && heading('Interactive charts', chartCount, charts.length, '1')}
      <div className={view + ' data-grid'}>{charts.map(render)}</div>
    </>}
    {!!links.length && <div className="dataset-links">
      {heading(charts.length || showAll ? 'More datasets' : 'Datasets at the source', linkCount, links.length, 'links')}
      {links.map(render)}
    </div>}
  </div>
}

export function DatasetCard({book, query, open, save, topic}: {
  book: Book; query: string; topic?: Topic; open: (index?: number) => void; save: ReactNode
}) {
  const d = book.dataset!
  const selection = useRef<number | undefined>(undefined)
  // Keep the point opened in the detail view consistent with the preview.
  // Existing curated comparisons (e.g. the 1929 crash) have their own focus.
  const name = topic?.name ?? query
  const spans = topic?.terms ?? (topic?.years ? [topic.years] : [])
  if (!d.chart) return <DatasetRow book={book} open={() => open()}>{save}</DatasetRow>
  const labels = d.chart.labels
  const requested = query.match(/\b(1\d{3}|20\d{2})\b/)?.[0]
  const exact = requested ? labels.findIndex(s => s.startsWith(requested)) : -1
  const existing = d.contexts.some(c => [c.name, ...c.aliases].some(n => topicName(n) === topicName(name)))
  const covered = labels.findIndex(s => spans.some(([a, b]) => +s.slice(0, 4) >= a && +s.slice(0, 4) <= b))
  const initial = exact >= 0 ? exact : !existing && covered >= 0 ? covered : position(d, name)
  const explore = () => open(selection.current ?? initial)
  return (
    <article className="card dataset-card">
      <button className="card-main" onClick={explore} title={book.title}>
        <span className="source-label"><ChartLine/>{d.source}</span>
        <h3>{book.title}</h3>
        <Coverage data={d}/>
      </button>
      {save}
      <Plot data={d} query={query} initial={initial} onChange={i => {selection.current = i}} small/>
      <button onClick={explore} className="view-data">
        Explore chart <ArrowUpRight/>
      </button>
    </article>
  )
}

export function DatasetDetail({book, query, actions, initial}: {book: Details; query: string; actions: ReactNode; initial?: number}) {
  const d = book.dataset!
  const context = d.contexts.find(c => [c.name, ...c.aliases].some(n => topicName(query).includes(topicName(n))))
  return <div className="dataset-detail">
    <span className="source-label"><Database size={17}/>{d.source} · {d.frequency}</span>
    <h2 id="modal-title">{book.title}</h2>
    <p className="data-subtitle">{book.author} · {d.start}–{d.end}</p>
    <p>{book.description}</p>
    {context && <p className="data-context"><strong>{context.name}</strong> · {context.reason}</p>}
    {d.chart && <Plot data={d} query={query} initial={initial}/>}
    <div className="data-actions">
      <a className="primary" href={d.url} target="_blank" rel="noopener noreferrer">Open dataset <ArrowUpRight size={16}/></a>
      {actions}
    </div>
    <dl>
      <dt>Geography</dt><dd>{d.places.join(', ')}</dd>
      <dt>Units</dt><dd>{d.unit}</dd>
      <dt>Notes</dt><dd>{d.note}</dd>
      <dt>Access</dt><dd>{d.access}</dd>
    </dl>
    {d.landing && <a href={d.landing} target="_blank" rel="noopener noreferrer">
      {new URL(d.landing).hostname === 'github.com' ? 'Archived source' : 'Provider catalog'} <ArrowUpRight size={16}/></a>}
    {!!d.variants?.length && <details>
      <summary>Related series ({d.variants.length})</summary>
      {d.variants.map(v => <div key={v.url}><a href={v.url} target="_blank" rel="noopener noreferrer">{v.label}<ArrowUpRight size={15}/></a></div>)}
    </details>}
    {!!d.credits?.length && <details><summary>Data credits</summary>
      {d.credits.map((credit,i) => <p key={i}>{credit}</p>)}</details>}
    {!!d.contexts.length && <div className="topics">
      <span>Explore across formats</span>{d.contexts.map(c =>
        <button key={c.name} onClick={() => go('search', {q:c.name})}>{c.name}</button>)}
    </div>}
  </div>
}
