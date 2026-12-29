import { useLayoutEffect, useRef, useState, type ReactNode } from 'react'
import {
  ArchiveRestore, ArrowUpRight, Bookmark, BookOpen, Download, Upload, ChartLine, Check, ChevronDown, CircleMinus, Film, Folder, FolderOpen,
  FolderPlus, Headphones, Inbox, LayoutGrid, LibraryBig, List, ListPlus, Palette, Pencil,
  Plus, Search, Trash2, X,
} from 'lucide-react'
import { count, go, url, type Book, type Group } from './data'
import { Plate } from './Artwork'
import { ChartThumbnail, DatasetRow } from './Dataset'
import { downloadBackup, readBackup, type Backup } from './backup'
import { guideId, nameError, unlisted, useSavedBooks, type PersonalData, type Saves, type Shelf } from './saves'
import './saved.css'

type SavedItem = {id: string; series?: string; title: string; credit: string; book?: Book; guide?: Group}
type Editor = 'new' | 'rename' | 'delete' | 'members' | 'backup'
const pageSize = 24
const fold = (value: string) => value.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/[’']/g,'')
const quantity = (n: number, label: string) => count(n) + ' ' + label + (n === 1 ? '' : 's')

function Dialog({title, children, close}: {title: string; children: ReactNode; close: () => void}) {
  const ref = useRef<HTMLDialogElement>(null)
  useLayoutEffect(() => {
    const element = ref.current!
    element.showModal()
    element.querySelector<HTMLInputElement>('[data-select-name]')?.select()
    return () => element.close()
  }, [])
  return <dialog className="saves-dialog" ref={ref} aria-labelledby="list-dialog-title"
    onCancel={close} onClick={e => {if (e.target === ref.current) close()}}>
    <div>
      <div className="saved-line">
        <h2 id="list-dialog-title">{title}</h2>
        <button className="circle" aria-label="Close dialog" onClick={close}><X/></button>
      </div>
      {children}
    </div>
  </dialog>
}

function backupSummary({ids, lists, recent}: PersonalData) {
  return [quantity(ids.length, 'item'), quantity(lists.length, 'list'), quantity(recent.length, 'collection') + ' visited'].join(' · ')
}

function Backups({saves, close, restored}: {saves: Saves; close: () => void; restored: () => void}) {
  const [preview, setPreview] = useState<Backup>()
  const [error, setError] = useState('')
  const [reading, setReading] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const {ids, lists, journal:{recent}} = saves
  const current = {ids, lists, recent}
  const empty = !ids.length && !lists.length && !recent.length
  async function inspect(file: File) {
    setError('')
    setReading(true)
    try {
      setPreview(await readBackup(file))
    } catch (error) {
      setError(error instanceof Error ? error.message : 'Couldn’t read this backup.')
    } finally {
      setReading(false)
    }
  }
  function restore() {
    if (!preview) return
    if (saves.restoreBackup(preview.data)) restored()
    else setError('Couldn’t save the backup. Your current data is unchanged. Check that browser storage is enabled and has space.')
  }
  function download() {
    setError('')
    try {
      downloadBackup(current)
    } catch {
      setError('Couldn’t create a backup file. Check your browser’s download settings.')
    }
  }

  return <Dialog title="Backup & restore" close={close}>
    <div className="backup-body">
      <p>Transfer your saved items, lists and collection progress between browsers or devices.</p>
      <div className="backup-counts">
        <strong>In this browser</strong>
        <span>{backupSummary(current)}</span>
        {!empty && <button className="view" onClick={download}><Download/>Download backup</button>}
      </div>
      {preview ? <>
        <div className="backup-counts incoming" role="status">
          <strong>Backup from {preview.created.toLocaleDateString()}</strong>
          <span>{backupSummary(preview.data)}</span>
        </div>
        <p>Restoring will replace all your saved items, lists and collection progress in this browser.
          {!empty && ' Download your current backup first to keep a copy.'}</p>
        <div className="list-actions">
          <button className="full" onClick={close}>Cancel</button>
          <button className="primary" onClick={restore}>Restore backup</button>
        </div>
      </> : <>
        <h3>Restore from a file</h3>
        <p>Choose a Library JSON backup to review before restoring. The file stays on your device. Keep it private.</p>
        <input type="file" hidden ref={fileInput} accept=".json,application/json" aria-label="Library backup file"
          onChange={e => {
            const file = e.target.files?.[0]
            e.target.value = ''
            if (file) inspect(file)
          }}/>
        <button className="full choose-backup" onClick={() => fileInput.current?.click()} disabled={reading}>
          <Upload/>{reading ? 'Checking file…' : 'Choose backup'}
        </button>
      </>}
      {error && <p role="alert">{error}</p>}
    </div>
  </Dialog>
}

function NameForm({lists, original, submit, cancel}: {
  lists: Shelf[]; original?: string; submit: (name: string) => void; cancel?: () => void
}) {
  const [value, setValue] = useState(original ?? '')
  const name = value.trim()
  const error = nameError(value, lists, original)
  const valid = name && !error && name !== original
  const label = original ? 'Save changes' : cancel ? 'Create list' : 'Create & add'
  return <form className={cancel ? 'list-name' : 'list-name inline-create'} onSubmit={event => {
    event.preventDefault()
    if (valid) {
      submit(name)
      setValue('')
    }
  }}>
    <label>{cancel ? 'List name' : 'New list name'}
      <input type="text" data-select-name={cancel ? true : undefined} maxLength={40} placeholder="e.g. Weekend reading" value={value}
        onChange={e => setValue(e.target.value)} aria-invalid={!!error} aria-describedby={error ? 'name-error' : undefined}/>
    </label>
    {error && <p role="alert" id="name-error">{error}</p>}
    <div className="list-actions">
      {cancel && <button type="button" className="full" onClick={cancel}>Cancel</button>}
      <button className="primary" disabled={!valid}>{label}</button>
    </div>
  </form>
}

export function Organizer({saves}: {saves: Saves}) {
  const item = saves.organizing!
  const close = () => saves.organize(undefined)
  return <Dialog title="My lists" close={close}>
    <p className="organizing-title">{item.title}</p>
    <p>Check a list to save this item there. Uncheck it to remove it from that list only.</p>
    {saves.temporary && <p role="alert">Changes are temporary in this browser.</p>}
    {saves.lists.length > 0 && <div className="list-choices">
      {saves.lists.map(list => <label key={list.name}>
        <input type="checkbox" checked={list.ids.includes(item.id)}
          onChange={() => saves.assign(list, item.id)}/>{list.name}
      </label>)}
    </div>}
    <NameForm lists={saves.lists} submit={name => saves.create(name, item.id)}/>
    <div className="list-actions"><button className="primary" onClick={close}><Check/>Done</button></div>
  </Dialog>
}

function SearchBox({query, change}: {query: string; change: (q: string) => void}) {
  return <label className="saved-search">
    <Search size={17}/>
    <input aria-label="Search saved items" placeholder="Search saved items" type="search" value={query}
      onChange={e => change(e.target.value)}/>
  </label>
}

function matches(item: SavedItem, query: string) {
  const {title, credit, book, guide} = item
  const fields = [title, credit, book?.year, book?.kind, book?.provider, book?.art?.source,
    book?.art?.movements.join(' '), book?.dataset?.source, guide?.description, guide?.subject]
  const text = fold(fields.join(' '))
  return fold(query.trim()).split(/\s+/).every(word => text.includes(word))
}

function ListMembers({items, saves, list, close}: {
  items: SavedItem[]; saves: Saves; list: Shelf; close: () => void
}) {
  const [query, change] = useState('')
  const results = items.filter(item => matches(item, query))
  return <Dialog title="Manage items" close={close}>
    <p className="organizing-title">{list.name} · {quantity(list.ids.length, 'item')}</p>
    <SearchBox query={query} change={change}/>
    <div className="list-choices">
      {results.map(item => <label key={item.id}>
        <input type="checkbox" checked={list.ids.includes(item.id)} onChange={() => saves.assign(list, item.id)}/>
        <span>{item.title}<small>{item.credit}</small></span>
      </label>)}
      {!results.length && <p>No matching saves.</p>}
    </div>
    <p>Changes apply immediately. Removing items from this list keeps them in All saves.</p>
    <div className="list-actions"><button className="primary" onClick={close}><Check/>Done</button></div>
  </Dialog>
}

function Thumbnail({item, cover}: {item: SavedItem; cover: (book: Book) => ReactNode}) {
  const {book, guide} = item
  if (guide) return <img alt="" src={window.portableLibrary?.covers[guide.hero.id] ?? url('/api/cover',{id:guide.hero.id})}/>
  if (book?.art) return <Plate book={book}/>
  if (book?.dataset?.chart) return <ChartThumbnail chart={book.dataset.chart}/>
  if (book?.dataset || !book) return <span className="saved-symbol">{book ? <ChartLine/> : <Bookmark/>}</span>
  return cover(book)
}

const media = [
  ['ebook', 'Ebooks', BookOpen], ['audio', 'Audiobooks', Headphones], ['video', 'Video', Film],
  ['dataset', 'Datasets', ChartLine], ['art', 'Artwork', Palette], ['collection', 'Collections', LibraryBig],
] as const
function formats(item: SavedItem) {
  const {book, guide} = item
  if (guide) return ['collection']
  if (book?.dataset || item.series) return ['dataset']
  if (book?.art) return ['art']
  if (book?.kind) return ['video']
  return [book?.ebook && 'ebook', book?.audio && 'audio'].filter(Boolean)
}
function SavedCard({item, saves, list, open, cover, choose}: {
  item: SavedItem; saves: Saves; list?: Shelf; open: (id: string) => void
  cover: (book: Book) => ReactNode; choose: (name: string) => void
}) {
  const {book, guide, id, title, credit} = item
  const types = formats(item)
  const otherLists = saves.lists.filter(l => l !== list && l.ids.includes(id))
  const style = guide ? 'saved-guides' : book?.dataset ? 'dataset-card' :
    book?.art ? 'art-card' : book?.kind ? 'video-card' : 'book-card'
  const content = <>
    <div className="saved-image" aria-hidden="true"><Thumbnail item={item} cover={cover}/></div>
    <div className="saved-caption">
      <div className="saved-media">
        {media.map(([key, label, Icon]) => types.includes(key) &&
          <span key={key}><Icon/>{key === 'video' ? book?.kind : label.replace(/s$/, '')}</span>)}
      </div>
      <h3>{title}</h3>
      <p>{credit}</p>
    </div>
  </>
  const controls = <div className="saved-controls">
      {otherLists.length > 0 && <div className="saved-membership">
        {otherLists.slice(0,2).map(l => <button key={l.name} title={l.name} aria-label={'Open list · ' + l.name}
          onClick={() => choose(l.name)}>{l.name}</button>)}
        {otherLists.length > 2 && <span>+{otherLists.length - 2}</span>}
      </div>}
      <button className="organize" aria-label={'Manage lists · ' + title} onClick={() => saves.organize({id,title})}>
        <ListPlus/>{list || otherLists.length ? 'My lists' : 'Add to list'}
      </button>
      {list && <button className="saved-minus" title="Remove from this list" aria-label={'Remove from list · ' + title}
        onClick={() => saves.assign(list,id,true)}><CircleMinus/></button>}
      <button className="saved-bookmark" aria-pressed="true" title="Remove from saved"
        aria-label={'Remove from saved · ' + title} onClick={() => saves.toggle({id,title})}>
        <Bookmark fill="currentColor"/>
      </button>
    </div>
  if (item.series) return <article className="dataset-row">
    <div className="dataset-info"><span>{title}</span><small>{credit}</small></div>
    <a href={'https://fred.stlouisfed.org/series/' + item.series} target="_blank" rel="noopener noreferrer"
      aria-label={'Open ' + title}>Open <ArrowUpRight size={16}/></a>
    {controls}
  </article>
  if (book?.dataset && !book.dataset.chart) return <DatasetRow book={book} open={() => open(id)}>{controls}</DatasetRow>
  return <article className={'saved-item card ' + style}>
    {guide ? <a href={url('#collection', {list:guide.slug})} className="card-main">{content}</a> :
      <button className="card-main" onClick={() => open(id)} disabled={!book} title={title}>{content}</button>}
    {controls}
  </article>
}

export function Saved({saves, groups, open, cover}: {
  saves: Saves; groups: Group[]; open: (id: string) => void; cover: (book: Book) => ReactNode
}) {
  const {ids, lists} = saves
  const {books, error, retry} = useSavedBooks(ids)
  const [selection, setSelection] = useState('')
  const [editor, edit] = useState<Editor>()
  const [query, setQuery] = useState('')
  const [format, setFormat] = useState('')
  const [sort, setSort] = useState('newest')
  const [grid, setGrid] = useState(false)
  const [page, setPage] = useState(0)
  const top = useRef<HTMLDivElement>(null)
  const list = lists.find(l => l.name === selection)
  const assigned = new Set(lists.flatMap(l => l.ids))
  const loose = ids.filter(id => !assigned.has(id))
  const scope = selection === unlisted ? unlisted : list?.name ?? ''
  const visible = new Set(scope === unlisted ? loose : list?.ids ?? ids)
  const collections = new Map(groups.map(g => [guideId(g.slug), g]))
  const items = ids.map((id): SavedItem => {
    const guide = collections.get(id)
    if (guide) return {id, title: guide.title, credit: guide.subject + ' · ' + quantity(guide.books.length,'work'), guide}
    const book = books?.get(id)
    // Older backups can still open a retired series using only their own bookmark ID.
    const series = !book && /^fred-([a-z0-9]+)$/.exec(id)?.[1].toUpperCase()
    if (series) return {id, series, title:'FRED series ' + series, credit:'Saved from an earlier edition'}
    if (!book) return {id, title:'Unavailable item', credit:id}
    const credit = book.dataset ? [book.dataset.source, book.dataset.start + '–' + book.dataset.end] :
      [book.author, book.art?.date || book.year, book.provider]
    return {id, book, title:book.title, credit:credit.filter(Boolean).join(' · ')}
  })
  const rows = items.filter(item => visible.has(item.id) &&
    (!format || formats(item).includes(format)) && (!query || matches(item,query)))
  if (sort === 'title') rows.sort((a,b) => a.title.localeCompare(b.title, 'en', {sensitivity:'base'}))
  if (sort === 'oldest') rows.reverse()
  const offset = Math.max(0, Math.min(page, Math.ceil(rows.length / pageSize) - 1)) * pageSize
  const filters = !!(format || query)
  function clearFilters() { setQuery(''); setFormat(''); setPage(0) }
  function choose(name: string) {
    clearFilters()
    setSelection(name)
    edit(undefined)
    top.current?.scrollIntoView({block:'start'})
  }
  const close = () => edit(undefined)
  const scopes = [
    {name:'All saves', value:'', size:ids.length, Icon:Bookmark},
    {name:'Not in a list', value:unlisted, size:loose.length, Icon:Inbox},
    ...lists.map(l => ({name:l.name, value:l.name, size:l.ids.length, Icon: l === list ? FolderOpen : Folder})),
  ]
  const title = list?.name || (scope === unlisted ? 'Not in a list' : 'All saves')
  return <div className="saved-page" ref={top}>
    <div className="saved-line saved-title">
      <div><h1>Saved</h1>
        <p>{quantity(ids.length,'item')} · {quantity(lists.length,'list')} · {saves.temporary ? 'Temporary' : 'In this browser'}</p>
      </div>
      <button className="view backup-link" onClick={() => edit('backup')}><ArchiveRestore/>Backup &amp; restore</button>
      <button className="primary" onClick={() => edit('new')}><Plus/>New list</button>
    </div>
    {saves.temporary && <p role="alert">Browser storage is unavailable. These changes will last until you reload.</p>}
    <div className="saved-layout">
      <aside className="saved-sidebar" aria-label="Saved lists">
        {scopes.map(({name, value, size, Icon}, i) => <div key={value}>
          {i === 2 && <h2>My lists</h2>}
          <button aria-pressed={scope === value} onClick={() => choose(value)}>
            <Icon/><span>{name}</span><small aria-hidden="true">{count(size)}</small>
          </button>
        </div>)}
        {!lists.length && <p>Create a list to group items you want to revisit together.</p>}
      </aside>
      <label className="saved-picker">
        <FolderOpen size={18}/><select aria-label="Saved list" value={scope} onChange={e => choose(e.target.value)}>
          {scopes.map(s => <option key={s.value} value={s.value}>{s.name} ({s.size})</option>)}
        </select><ChevronDown size={16}/>
      </label>
      <section className="saved-content">
        <div className="saved-line saved-current">
          <h2>{title}</h2>
          {list && <div className="saved-tools">
            {ids.length > 0 && <button onClick={() => edit('members')} disabled={!books}><ListPlus/>Manage items</button>}
            <button onClick={() => edit('rename')}><Pencil/>Rename</button>
            <button className="danger" onClick={() => edit('delete')}><Trash2/>Delete</button>
          </div>}
        </div>
        {!!visible.size && <div className="saved-filters">
          <SearchBox query={query} change={value => {setQuery(value); setPage(0)}}/>
          <select aria-label="Saved format" value={format} onChange={e => {setFormat(e.target.value); setPage(0)}}>
            <option value="">All formats</option>
            {media.map(([value,label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <select aria-label="Sort saved items" value={sort} onChange={e => {setSort(e.target.value); setPage(0)}}>
            <option value="newest">Newest saved</option>
            <option value="oldest">Oldest saved</option>
            <option value="title">Title A–Z</option>
          </select>
          <div className="view-switch">
            <button aria-pressed={!grid} aria-label="List view" onClick={() => setGrid(false)}><List/></button>
            <button aria-pressed={grid} aria-label="Grid view" onClick={() => setGrid(true)}><LayoutGrid/></button>
          </div>
        </div>}
        {filters && !!visible.size && <div className="saved-line saved-summary">
          <span role="status">{count(rows.length)} of {quantity(visible.size,'item')}</span>
          <button className="view" onClick={clearFilters}><X/> Clear filters</button>
        </div>}
        {error ? <div className="empty"><p>Couldn’t load your saves.</p><button className="primary" onClick={retry}>Try again</button></div> :
          !books ? <p className="loading" role="status">Loading saves…</p> :
          !rows.length ? <div className="empty saved-empty">
            {visible.size ? <><Search/><h3>No matching saves</h3><p>Try another search or format.</p></> :
              list ? <><FolderPlus/><h3>This list is empty</h3>
                <p>Choose items from All saves or use My lists on any work or collection.</p></> :
              scope === unlisted && ids.length ? <><Check/><h3>Everything has a list</h3>
                <p>All your saved items belong to at least one list.</p></> :
              <><Bookmark/><h3>Your shelf is empty</h3><p>Bookmark a work or save a collection to find it here.</p></>}
            {!visible.size && (list && ids.length ?
              <button className="primary" onClick={() => edit('members')}>Add saved items</button> :
              <button className="primary" onClick={() => go('discover')}>Explore the library</button>)}
          </div> :
          <div className={grid ? 'saved-grid' : 'saved-rows'}>
            {rows.slice(offset,offset+pageSize).map(item => <SavedCard key={item.id} item={item} list={list}
              saves={saves} open={open} cover={cover} choose={choose}/>)}
          </div>}
        {rows.length > pageSize && <div className="pages">
          <button disabled={!offset} onClick={() => {setPage(offset / pageSize - 1); top.current?.scrollIntoView()}}>Previous</button>
          <span>{offset+1}–{Math.min(offset+pageSize, rows.length)} of {count(rows.length)}</span>
          <button disabled={offset + pageSize >= rows.length}
            onClick={() => {setPage(offset / pageSize + 1); top.current?.scrollIntoView()}}>Next</button>
        </div>}
      </section>
    </div>
    {editor === 'backup' && <Backups saves={saves} close={close} restored={() => choose('')}/>}
    {editor === 'new' && <Dialog title="New list" close={close}>
      <NameForm lists={lists} submit={name => {saves.create(name); choose(name)}} cancel={close}/>
    </Dialog>}
    {editor === 'rename' && list && <Dialog title="Rename list" close={close}>
      <NameForm lists={lists} original={list.name} submit={name => {saves.rename(list,name); choose(name)}} cancel={close}/>
    </Dialog>}
    {editor === 'delete' && list && <Dialog title="Delete list?" close={close}>
      <p>Delete “{list.name}”? All saved items will stay in All saves and any other lists.</p>
      <div className="list-actions">
        <button className="full" onClick={close}>Cancel</button>
        <button className="primary danger" onClick={() => {saves.remove(list); choose('')}}>Delete list</button>
      </div>
    </Dialog>}
    {editor === 'members' && list && <ListMembers items={items} saves={saves} list={list} close={close}/>}
  </div>
}
