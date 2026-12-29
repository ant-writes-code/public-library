import { useState, type KeyboardEvent } from 'react'
import { ChevronRight, Globe2, Search } from 'lucide-react'
import { count, go, url, type Profile } from './data'
import world from './world.json'
import './atlas.css'

// Natural Earth I, projected once at build preparation. See docs/atlas.md.
const regions = {
  Africa: { color: '#c98b64', view: '440 126 330 293' },
  Asia: { color: '#c7a252', view: '610 64 399 268' },
  Europe: { color: '#7795af', view: '485 23 196 144' },
  'North America': { color: '#72a298', view: '58 -8 388 272' },
  Oceania: { color: '#aa819c', view: '852 227 336 231' },
  'South America': { color: '#8ca46b', view: '277 219 190 273' },
}
type Region = keyof typeof regions
const keys = Object.keys(regions) as Region[]
const regionOf = new Map(keys.flatMap(r => world.regions[r].map(name => [name, r] as const)))
const outlines: Record<string, string> = world.borders
const dots: Record<string, number[]> = world.dots
const historic = new Set(['East Germany', 'West Germany', 'Soviet Union', 'Yugoslavia', 'Persia'])

function normalized(name: string) {
  return name.normalize('NFD').toLowerCase().replace(/[^\p{Letter}\p{Number}]/gu, '')
}

function totals(place: Profile) {
  const labels = { books: 'book or audiobook', video: 'video', dataset: 'dataset', art: 'artwork' }
  return Object.entries(labels).flatMap(([format, label]) => {
    const n = place.counts[format]
    if (!n) return []
    const text = n === 1 ? label : format === 'books' ? 'books & audio' : label + 's'
    return [count(n) + ' ' + text]
  }).join(' · ')
}

function shape(name: string, pacific: boolean) {
  const point = dots[name]
  if (!point) return <path d={outlines[name]} />
  const [x, y] = point
  return <circle cx={pacific && x < 80 ? x + 1100 : x} cy={y} r={2.2} />
}

function MapPanel({ matches, active, region, preview }: {
  matches: Profile[]
  active?: Profile
  region?: Region
  preview: (name: string) => void
}) {
  const mapped = matches.filter(p => p.total && regionOf.has(p.name) && (outlines[p.name] || dots[p.name]))
  const names = new Set(mapped.map(p => p.name))
  const pacific = region === 'Oceania'
  const [cursor, setCursor] = useState('')
  const tabStop = names.has(cursor) ? cursor : mapped[0]?.name
  // Draw markers above surrounding countries, keeping keyboard order alphabetical.
  const paintOrder = [...mapped.filter(p => !dots[p.name]), ...mapped.filter(p => dots[p.name])]

  function navigate(event: KeyboardEvent<SVGSVGElement>) {
    const i = mapped.findIndex(p => p.name === tabStop)
    if (i < 0) return
    let next: number
    switch (event.key) {
      case 'ArrowLeft': case 'ArrowUp': next = (i + mapped.length - 1) % mapped.length; break
      case 'ArrowRight': case 'ArrowDown': next = (i + 1) % mapped.length; break
      case 'Home': next = 0; break
      case 'End': next = mapped.length - 1; break
      default: return
    }
    event.preventDefault()
    const target = url('#topic', {q: mapped[next].name})
    event.currentTarget.querySelector<SVGAElement>(`a[href="${target}"]`)?.focus({ preventScroll: true })
  }

  return <div className="atlas-panel">
    <svg className="atlas-map" viewBox={region ? regions[region].view : '-20 -22 1140 525'}
      aria-label="World map. Use arrow keys to move between places alphabetically, then Enter to explore."
      role="group" onKeyDown={navigate}>
      <path className="atlas-lines" d={world.graticule}/>
      <g className="atlas-muted" aria-hidden="true">
        {Object.keys(outlines).filter(name => !names.has(name)).map(name =>
          <path d={outlines[name]} key={name}/>)}
      </g>
      {!region && <g className="atlas-oceans" aria-hidden="true">
        <text x="144" y="274">Pacific</text>
        <text x="440" y="202">Atlantic</text>
        <text x="782" y="360">Indian</text>
      </g>}
      {paintOrder.map(({name, total}) =>
        <a key={name} className={name === active?.name ? 'atlas-hot' : ''} href={url('#topic', {q: name})}
          tabIndex={name === tabStop ? 0 : -1} aria-label={name + ', ' + count(total)}
          style={{color: regions[regionOf.get(name)!].color}}
          onFocus={() => {setCursor(name); preview(name)}} onBlur={() => preview('')}
          onMouseEnter={() => preview(name)} onMouseLeave={() => preview('')}>
          <title>{name} · {count(total)} {total === 1 ? 'work' : 'works'}</title>
          {shape(name, pacific)}
        </a>
      )}
    </svg>
    <div className="atlas-readout">
      {active ? <>
        <strong>{active.name}</strong>
        <span>{totals(active) || 'No direct matches'}</span>
      </> : <><Globe2 size={19}/><span>{matches.length
        ? 'Choose a place on the map or in the directory to explore its works.'
        : 'No matching places. Try another name or region.'}</span></>}
    </div>
  </div>
}

export function Atlas({places, params}: {places: Profile[]; params: Record<string, string>}) {
  const [search, setSearch] = useState('')
  const [hover, preview] = useState('')
  const region = keys.find(r => r === params.region)
  const term = normalized(search)
  const matches = places.filter(({name, aliases}) => {
    if (region && regionOf.get(name) !== region) return false
    return !term || [name, regionOf.get(name) || '', ...(aliases ?? [])].some(s => normalized(s).includes(term))
  }).sort((a,b) => a.name.localeCompare(b.name, 'en'))
  const active = matches.find(p => p.name === hover) || (matches.length === 1 ? matches[0] : undefined)

  function choose(value: string) {
    setSearch('')
    preview('')
    go('categories', {tab:'places', region:value})
  }

  return <section className="atlas">
    <h2>World atlas</h2>
    <div className="atlas-regions" role="group" aria-label="Filter by region">
      <button aria-pressed={!region} onClick={() => choose('')}>All places</button>
      {keys.map(r => <button key={r} aria-pressed={region === r} onClick={() => choose(r)}>
        <i style={{backgroundColor: regions[r].color}}/>{r}
      </button>)}
    </div>
    <div className="atlas-body">
      <MapPanel region={region} matches={matches} preview={preview} active={active}/>
      <div className="atlas-directory">
        <label>
          <Search size={17}/>
          <input type="search" placeholder="Find a place" aria-label="Find a place" value={search}
            onChange={e => setSearch(e.target.value)}/>
        </label>
        <div className="atlas-count"><span role="status">{matches.length} {matches.length === 1 ? 'place' : 'places'}</span><span>Works</span></div>
        <div className="atlas-list" key={region + term}>
          {matches.map(({name, total}) => {
            const r = regionOf.get(name)
            const row = <>
              {r && <i style={{backgroundColor: regions[r].color}}/>}
              <span>{name}{historic.has(name) && <small>Historical</small>}</span>
              <span>{total ? count(total) : 'No works'}</span>
            </>
            return total ?
              <a key={name} className={active?.name === name ? 'atlas-hot' : ''} href={url('#topic', {q: name})}
                onMouseEnter={() => preview(name)} onMouseLeave={() => preview('')}
                onFocus={() => preview(name)} onBlur={() => preview('')}>{row}<ChevronRight size={15}/></a> :
              <div key={name}>{row}</div>
          })}
          {!matches.length && <p>No places found{region && ' in ' + region}. <button className="view" onClick={() => choose('')}>Show all places</button></p>}
        </div>
      </div>
    </div>
    <p className="atlas-caption">Natural Earth · Approximate modern boundaries. The directory includes historical places and islands too small to show.</p>
  </section>
}
