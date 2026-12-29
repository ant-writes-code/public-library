// Counterpart of tools/packing.py. Each pair of printable ASCII digits
// stores 13 bits. A final single digit stores at most six bits.
function unpackBytes(text) {
  const digits = new Int16Array(128).fill(-1)
  let next = 0
  for (let i = 33; i < 127; i++) {
    if (i !== 34 && i !== 60 && i !== 92) digits[i] = next++
  }
  const bytes = new Uint8Array(Math.floor(text.length * 13 / 16))
  let bits = 0, count = 0, dst = 0
  for (let i = 0; i < text.length; i += 2) {
    const pair = i + 1 < text.length
    const low = digits[text.charCodeAt(i)]
    const high = pair ? digits[text.charCodeAt(i + 1)] : 0
    const value = low + 91 * high
    const width = pair ? 13 : 6
    if (!(low >= 0 && high >= 0 && value < (1 << width))) throw Error('Invalid packed data')
    bits |= value << count
    count += width
    while (count >= 8) {
      bytes[dst++] = bits
      bits >>>= 8
      count -= 8
    }
  }
  if (bits || Math.ceil(dst * 16 / 13) !== text.length) throw Error('Invalid packed data length')
  return bytes
}
