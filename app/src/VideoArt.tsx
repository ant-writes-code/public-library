import { Film } from 'lucide-react'
import type { Book } from './data'

// Reusable artwork for the catalog. No requests for film stills or cover images.
function Landscape({ river }: { river: boolean }) {
  return (
    <>
      <circle cx="231" cy="75" r="47" fill="var(--paper)" />
      <path fill="var(--middle)" d="M0 95 40 80 62 84 96 69 130 85 150 81 203 95 240 85 268 89 320 72V180H0Z" />
      <path fill="var(--ink)" d="M0 116 Q110 91 216 104 L320 89V180H0Z" />
      <g stroke="var(--middle)" fill="none">
        {Array.from({length: 18}, (_, i) => (
          <path key={i} d={'M210 104 Q' + (i * 15) + ' 122 ' + (i * 26 - 35) + ' 188'} strokeWidth="3" />
        ))}
      </g>
      {river && <path d="M230 95C60 115 357 112 172 141Q117 149 94 180H293C192 146 284 132 260 119Q251 115 208 111Q161 106 230 95Z" fill="var(--paper)" />}
      <path fill="var(--ink)" d="M12 108V86L24 72 42 84V110M38 87 58 86V111H38M64 106V80Q71 61 78 80V108Z" />
      <g transform="translate(100 56)" stroke="var(--ink)" strokeWidth="3" fill="none">
        <path d="M-9 105 0 0 9 105 M-6 60 6 81 M6 60-6 81" />
        {Array.from({length: 12}, (_, i) =>
          <path key={i} d="M0 0 3 -20H-2Z" transform={'rotate(' + 30*i + ')'} />)}
      </g>
    </>
  )
}
function City() {
  return (
    <>
      <circle cx="234" cy="69" r="43" fill="var(--paper)" />
      {Array.from({length: 18}, (_, i) => {
        const y = 50 + (i * 76) % 61
        return <path key={i} fill="var(--middle)" d={'M'+(i * 19)+' 150V'+y+'h14v100Z'} />
      })}
      <g fill="var(--ink)">
        <path d="M0 180V107H58V92H77V113H106V64H111V49H118L121 29 124 49H130V64H137V113H156V89H194V126H269V81H277V73H291V81H301V112H320V180Z" />
        <path d="M0 120 174 110 320 86V103L195 127 0 132Z" fill="var(--paper)" />
        <path d="M0 107Q113 130 169 49 233 103 320 44M167 180V35" stroke="var(--ink)" strokeWidth="5" fill="none" />
        {Array.from({length: 18}, (_, i) => <path key={i} stroke="var(--middle)" strokeWidth="2" d={'M'+(i*20)+' 148v28'} />)}
      </g>
    </>
  )
}
function Campus() {
  return (
    <g transform="translate(20 0)">
      <path d="M90 104V62L174 29 258 62V104M157 46Q174 -8 191 46" fill="var(--middle)" />
      <path d="M-20 180V116H54V88L174 43 292 88V180Z" fill="var(--ink)" />
      <g stroke="var(--paper)" strokeWidth="3" fill="none">
        <path d="M53 89 174 45 293 89ZM75 83H274L174 52Z M130 35H218M170 16V4M57 96H289M53 162H295M43 169H305M30 176H315" />
        {Array.from({length: 9}, (_, i) => <path key={i} d={'M'+(72+25*i)+' 156v-54h10v54Z'} strokeWidth="4" />)}
      </g>
    </g>
  )
}
function Orbit() {
  return (
    <>
      {Array.from({length: 40}, (_, i) => <circle key={i} cx={(i*93)%320} cy={(i*i*11)%175} r={i%5===0?1.7:0.8} fill="var(--paper)" />)}
      <circle cx="207" cy="93" r="68" fill="var(--paper)" />
      <circle cx="229" cy="86" r="64" fill="var(--ink)" />
      <g transform="rotate(-22 205 97)" stroke="var(--middle)" fill="none">
        <ellipse cx="205" cy="97" rx="144" ry="17" strokeWidth="4" />
        <ellipse cx="205" cy="97" rx="138" ry="11" />
      </g>
      <circle cx="72" cy="92" r="12" fill="var(--middle)" />
    </>
  )
}
function Projector() {
  return (
    <>
      <path d="M175 119 320 39V180L175 128Z" fill="var(--paper)" />
      <g fill="var(--ink)">
        <path d="M73 92H176V151H73ZM169 117 203 95V145L169 129ZM100 180 119 144H132L110 180ZM146 180 125 144H135L156 180Z" />
        {[85, 159].map((x) => <g key={x} transform={'translate('+x+' 62)'}>
          <circle r="36" />
          <circle r="31" fill="none" stroke="var(--middle)" />
          {Array.from({length: 5}, (_, i) => <circle key={i} cy="-18" r="8.5" transform={'rotate(' + 72*i + ')'} fill="var(--middle)" />)}
        </g>)}
      </g>
    </>
  )
}
export function VideoArt({ book }: { book: Book }) {
  const space = book.provider === 'NASA' || book.provider === 'Wikimedia Commons'
  const code = Array.from(book.id).reduce((s, ch) => (s * 31 + ch.charCodeAt(0)) >>> 0, 0)
  const scene = space ? 'space' : book.kind === 'Course' ? 'campus'
    : book.kind === 'Film' ? 'cinema' : book.kind === 'Documentary' ? 'land' : 'city'
  return (
    <div className={'cover frame frame-' + scene + ' tone-' + (code % 4)} aria-hidden="true">
      <svg viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice">
        {scene === 'space' ? <Orbit /> : scene === 'campus' ? <Campus /> :
          scene === 'cinema' ? <Projector /> : scene === 'city' ? <City /> :
          <Landscape river={/river|water|flood/i.test(book.title) || !!(code%2)} />}
      </svg>
      <span><Film size={13} />{book.provider}</span>
    </div>
  )
}
