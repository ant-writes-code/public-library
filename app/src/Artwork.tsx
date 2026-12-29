import { createContext, useContext, useState, type ReactNode } from 'react'
import { ArrowUpRight, Image, Landmark } from 'lucide-react'
import { go, url, type Book, type Details, type Topic } from './data'
import './artwork.css'

// Keep network permission in memory. Opening the catalog, saving a work or
// restoring a URL never opts someone into requests to image providers.
export const ArtImages = createContext({ enabled: false, setEnabled: (_value: boolean) => {} })

export function ImagePreference() {
  const { enabled, setEnabled } = useContext(ArtImages)
  return (
    <label className="chart-filter" title="Request available images from museums until you reload this page">
      <input type="checkbox" checked={enabled} onChange={e => setEnabled(e.target.checked)} />
      Load online thumbnails
    </label>
  )
}

function dateOf(book: Book) {
  if (book.art!.date) return book.art!.date
  return book.year ? (book.year < 0 ? -book.year + ' BCE' : String(book.year)) : ''
}

// A catalog label, deliberately distinct from the artwork itself. It stays
// visible while the optional image loads and on network or image errors.
export function Plate({ book, detail = false }: { book: Book; detail?: boolean }) {
  const art = book.art!
  const { enabled } = useContext(ArtImages)
  const [requested, setRequested] = useState(false)
  const [status, setStatus] = useState<'loading' | 'visible' | 'failed'>('loading')
  const local = window.portableLibrary
    ? window.portableLibrary.covers[book.id]
    : book.cover ? url('/api/cover', { id: book.id }) : ''
  const src = local || ((requested || enabled) && art.image) || ''
  const color = Array.from(book.id).reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 0) % 6
  const text = dateOf(book) || art.movements[0] || art.medium || 'Artwork'
  return (
    <div className="art-preview">
      <div className={'cover art-plate tint' + color}>
        {(!src || status !== 'visible') && (
          <div className="art-label" aria-hidden="true">
            <Landmark />
            <strong className={text.length > 10 ? 'long-date' : ''}>{text}</strong>
            <span>{art.medium && art.medium !== text ? art.medium : 'Collection record'}</span>
          </div>
        )}
        {src && (
          <img
            src={src}
            referrerPolicy="no-referrer"
            alt={detail ? book.title : ''}
            loading={detail ? 'eager' : 'lazy'}
            className={status === 'visible' ? 'visible' : ''}
            onLoad={() => setStatus('visible')}
            onError={() => setStatus('failed')}
          />
        )}
      </div>
      {detail && art.image && !src && (
        <button className="reset" onClick={() => setRequested(true)}>
          <Image /> Load museum image
        </button>
      )}
      {detail && !!src && status !== 'visible' && (
        <p role="status" className="note">{status === 'failed' ? 'Preview unavailable' : 'Loading image…'}</p>
      )}
    </div>
  )
}

export function ArtworkCard({ book, open, save, topic }: {
  book: Book; open: () => void; save: ReactNode; topic?: Topic
}) {
  const art = book.art!
  const context = book.connection === 'Origin or culture' ? art.country :
    topic && art.movements.includes(topic.name) ? topic.name : art.movements[0] || art.country
  return (
    <article className="card art-card">
      <button className="card-main" onClick={open} title={book.title + ' · ' + book.author}>
        <Plate book={book} />
        <div className="caption">
          <h3>{book.title}</h3>
          <p>{[book.author, dateOf(book)].filter(Boolean).join(' · ')}</p>
          <p className="art-style">{[art.medium, context].filter(Boolean).join(' · ')}</p>
          <p className="art-source"><Landmark size={14} />{[art.source, ...(art.alternate || []).map(a => a.source)].join(' · ')}</p>
        </div>
      </button>
      {save}
    </article>
  )
}

function ExternalLink({ href, children, primary }: { href: string; children: ReactNode; primary?: boolean }) {
  return (
    <a className={primary ? 'primary' : ''} href={href} rel="noopener noreferrer" target="_blank">
      {children} <ArrowUpRight size={16}/>
    </a>
  )
}

export function ArtworkDetail({ book, actions, close }: { book: Details; actions: ReactNode; close: () => void }) {
  const art = book.art!
  const related = book.subjects.filter(s =>
    ![...art.movements, art.medium, art.country, book.author, art.source, 'Art', 'Artwork'].includes(s))
  function explore(q: string) {
    close()
    go('search', { q })
  }
  return (
    <div className="art-detail">
      <span className="source-label"><Landmark size={17}/>{art.source}</span>
      <div className="intro">
        <Plate book={book} detail />
        <div>
          <h2 id="modal-title">{book.title}</h2>
          <div className="byline">
            <button onClick={() => explore(book.author)}>{book.author}</button>
            {dateOf(book) && <span>· {dateOf(book)}</span>}
          </div>
          <p>{[art.medium, art.country].filter(Boolean).join(' · ')}</p>
          {!!art.movements.length && <div className="tags">
            {art.movements.map(q => <button key={q} onClick={() => explore(q)}>{q}</button>)}
          </div>}
          <div className="organize">{actions}</div>
        </div>
      </div>
      {book.description && <p className="summary">{book.description}</p>}
      <div className="outbound">
        <ExternalLink primary href={art.url}>View at museum</ExternalLink>
        {art.alternate?.map(record =>
          <ExternalLink key={record.url} href={record.url}>{record.source} · {record.date}</ExternalLink>)}
        {art.wikidata && <ExternalLink href={'https://www.wikidata.org/wiki/' + art.wikidata}>Work on Wikidata</ExternalLink>}
        {art.artistId && <ExternalLink href={'https://www.wikidata.org/wiki/' + art.artistId}>Artist on Wikidata</ExternalLink>}
      </div>
      <p className="note">
        {art.publicDomain && 'Public domain. '}Check the museum’s image availability and terms of use.
      </p>
      {!!related.length && (
        <div className="topics">
          <span>Explore across formats</span>
          {related.slice(0, 8).map(q => <button key={q} onClick={() => explore(q)}>{q}</button>)}
        </div>
      )}
    </div>
  )
}
