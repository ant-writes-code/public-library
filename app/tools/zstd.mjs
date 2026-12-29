// The Python builder and verifier use Node's native codec. Readers need only
// the small JavaScript decoder bundled in the offline worker.
import { readFileSync } from 'node:fs'
import { constants, zstdCompressSync, zstdDecompressSync } from 'node:zlib'

const input = readFileSync(0)
switch (process.argv[2]) {
  case 'compress':
    process.stdout.write(zstdCompressSync(input, {
      params: {
        [constants.ZSTD_c_compressionLevel]: 19,
        // Bound the history buffer in the streaming browser decoder to 8 MiB.
        [constants.ZSTD_c_windowLog]: 23,
        [constants.ZSTD_c_checksumFlag]: 1,
      },
    }))
    break
  case 'decompress':
    process.stdout.write(zstdDecompressSync(input))
    break
  default:
    throw Error('Expected compress or decompress')
}
