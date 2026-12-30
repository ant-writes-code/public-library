import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

// Use the shipping decoder on bytes produced by the real Python builder.
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
const self = {}
const { unpackBytes, readBooks } = runInNewContext([
  read('../node_modules/fzstd/umd/index.js'),
  read('./unpack.js'), read('./worker.js'), ';({ unpackBytes, readBooks })'
].join('\n'), { self, TextDecoder })

function pack(data, compress = false) {
  const source = `
from tools.packing import pack_bytes, zstd
import sys
raw = sys.stdin.buffer.read()
print(pack_bytes(zstd('compress', raw) if sys.argv[1] == 'zstd' else raw), end='')
`
  return execFileSync('python3', ['-c', source, compress ? 'zstd' : 'raw'], {
    cwd: new URL('../', import.meta.url), input: data, encoding: 'utf8',
  })
}

test('unpack every byte and all final bit counts, and reject malformed input', () => {
  const data = Buffer.from(Array.from({length: 269}, (_, i) => i))
  for (let n = 256; n < data.length; n++) {
    const bytes = data.subarray(0, n)
    assert.deepEqual(Buffer.from(unpackBytes(pack(bytes))), bytes)
  }
  for (const bad of ['<', '!', '~~', '!!~', 'é!']) {
    assert.throws(() => unpackBytes(bad), /Invalid packed data/)
  }
})

test('the bundled decoder preserves records and UTF-8 across Zstandard blocks', () => {
  const rows = [{id:'one', title:'あ'.repeat(100_000)}, {id:'two', title:'Été 🌊'}]
  const data = rows.map(row => JSON.stringify(row)).join('\n') + '\n'
  const packed = pack(data, true)
  assert.equal(JSON.stringify(readBooks(packed)), JSON.stringify(rows))
  assert.throws(() => readBooks(packed.slice(0, Math.floor(packed.length / 2))))
  assert.throws(() => readBooks(pack(data.trimEnd(), true)), /Truncated/)
})

test('unpacking reports increasing counts while the catalog is still being read', () => {
  const total = 15000
  const packed = pack('{"title":"A work"}\n'.repeat(total), true)
  const counts = []
  assert.equal(readBooks(packed, n => counts.push(n)).length, total)
  assert.ok(counts.length >= 2)
  assert.ok(counts[0] > 0 && counts[0] < total)
  assert.ok(counts.every((n, i) => n <= total && (!i || n > counts[i - 1])))
})
