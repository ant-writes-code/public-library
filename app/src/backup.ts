import { currentIds, nameError, type PersonalData } from './saves'

const format = 'library-backup'
const version = 1

export function downloadBackup({ids, lists, recent}: PersonalData) {
  const created = new Date().toISOString()
  const file = new Blob([JSON.stringify({format, version, created, ids, lists, recent})], {type:'application/json'})
  const link = document.createElement('a')
  link.href = URL.createObjectURL(file)
  link.download = 'Library-backup-' + created.slice(0, 10) + '.json'
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(link.href), 30_000)
}

function check(valid: unknown): asserts valid {
  if (!valid) throw new Error('This file isn’t a valid Library backup. Choose a JSON file downloaded from Saved.')
}

function parseIds(value: unknown): string[] {
  // Keep unknown catalog IDs. A newer catalog or weekly update can resolve them later.
  check(Array.isArray(value) && value.every(id => typeof id === 'string' &&
    /^(?:collection:)?[\w.-]{1,512}$/.test(id)))
  check(new Set(value).size === value.length)
  return currentIds(value)
}

export type Backup = {created: Date; data: PersonalData}

export async function readBackup(file: File): Promise<Backup> {
  if (file.size > 16 * 1024 * 1024) throw new Error('This file exceeds the 16 MB backup limit.')
  let raw: Record<string, unknown>
  try {
    raw = JSON.parse(await file.text())
  } catch {
    throw new Error('Couldn’t read that file. Choose the original JSON backup.')
  }
  check(raw?.format === format)
  if (raw.version !== version) throw new Error('This backup needs a different version of Library.')
  check(typeof raw.created === 'string' && Number.isFinite(Date.parse(raw.created)))
  const ids = parseIds(raw.ids)
  const saved = new Set(ids)
  check(Array.isArray(raw.lists))
  const names = new Set<string>()
  const lists = raw.lists.map(list => {
    const name = list?.name
    check(typeof name === 'string' && name.trim() && name === name.trim() && name.length <= 40 &&
      !nameError(name, []) && !names.has(name.toLowerCase()))
    names.add(name.toLowerCase())
    const members = parseIds(list.ids)
    check(members.every(id => saved.has(id)))
    return {name, ids:members}
  })
  check(Array.isArray(raw.recent) && raw.recent.length <= 40)
  const slugs = new Set<string>()
  const recent = raw.recent.map(entry => {
    const slug = entry?.slug
    check(typeof slug === 'string' && /^[a-z0-9-]{1,128}$/.test(slug) && !slugs.has(slug))
    check(Number.isSafeInteger(entry.chapter) && entry.chapter >= 0)
    slugs.add(slug)
    return {slug, chapter:entry.chapter}
  })
  return {created:new Date(raw.created), data:{ids, lists, recent}}
}
