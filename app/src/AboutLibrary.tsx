import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, BookOpen, ChevronDown, X } from 'lucide-react'
import { version } from '../package.json'
import './about.css'

function Notices() {
  const [text, setText] = useState(() => document.querySelector<HTMLTemplateElement>('#notices')?.content.textContent)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    if (text || failed) return
    // A portable file never needs to contact the project or a provider for its credits.
    if (window.portableLibrary) {
      setFailed(true)
      return
    }
    const controller = new AbortController()
    fetch('/api/notices', {signal: controller.signal})
      .then(response => {
        if (!response.ok) throw Error('Unavailable notices')
        return response.text()
      })
      .then(setText)
      .catch(() => {if (!controller.signal.aborted) setFailed(true)})
    return () => controller.abort()
  }, [text, failed])
  return failed ? <p role="alert">Couldn’t open the license text. Check your copy of Library or reopen the local server.</p> :
    text ? <pre tabIndex={0} aria-label="Credits and license text">{text}</pre> : <p role="status">Loading credits…</p>
}

function AboutDialog({close}: {close: () => void}) {
  const ref = useRef<HTMLDialogElement>(null)
  const [showText, setShowText] = useState(false)
  const edition = document.querySelector<HTMLMetaElement>('meta[name="library-edition"]')?.content
  useEffect(() => {
    const dialog = ref.current!
    dialog.showModal()
    return () => dialog.close()
  }, [])
  return <dialog ref={ref} className="about-dialog" aria-labelledby="about-title" onClose={close}
    onClick={event => {if (event.target === ref.current) event.currentTarget.close()}}>
    <div>
      <div className="about-title">
        <h2 id="about-title">About Library</h2>
        <button className="circle" aria-label="Close About Library" onClick={() => ref.current?.close()}><X/></button>
      </div>
      <p className="about-version">Version {version} · {window.portableLibrary ?
        (edition === 'public' ? 'Public edition' : 'Personal edition') : 'Local server'}</p>
      <p>Explore books, recordings, films, datasets and art in one catalog.
        Follow a work’s links to read, listen, watch or download on the provider’s website.</p>
      <h3>Privacy and updates</h3>
      <p>Library has no accounts, ads or analytics. Your browser stores your lists, bookmarks and collection progress.
        Clearing browser data can erase them. Back them up in Saved.</p>
      {window.portableLibrary ?
        <p>This file contains an offline snapshot. Search terms and saves stay on this device.
          For a newer catalog, download Library.html from a future release.</p> :
        <p>Your local server handles searches and requests for items.
          Rebuild the catalog from source to update it.</p>}
      <p>Online art thumbnails are optional. If enabled, image providers can see which images your browser
        requests. External sites have their own privacy policies.</p>
      <h3>Sources and licenses</h3>
      <p>Library’s original code uses the MIT license. Original documentation and collection writing
        use CC BY 4.0. Third-party data, software, images and linked works have their own terms.
        Check each source for rights in your country.</p>
      <details onToggle={event => setShowText(event.currentTarget.open)}>
        <summary>Credits and license text <ChevronDown size={17}/></summary>
        {showText && <Notices/>}
      </details>
      <a className="view" href="https://github.com/ant-writes-code/public-library" target="_blank" rel="noopener noreferrer">
        Source code on GitHub <ArrowUpRight size={16}/>
      </a>
    </div>
  </dialog>
}

export function AboutLibrary() {
  const [open, setOpen] = useState(false)
  return <>
    <button className="view" aria-haspopup="dialog" onClick={() => setOpen(true)}>
      <BookOpen/>About Library
    </button>
    {open && <AboutDialog close={() => setOpen(false)}/>}
  </>
}
