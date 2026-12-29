"""Lossless transport for the single-file catalog and its WebP previews."""
from pathlib import Path
from subprocess import PIPE, run

# Two printable digits hold 13 bits. Exclude the three characters that would
# require escaping inside a JSON string in an HTML script element.
DIGITS = ''.join(chr(i) for i in range(33, 127) if chr(i) not in '"<\\')
PAIRS = tuple(DIGITS[n % 91] + DIGITS[n // 91] for n in range(8192))
VALUES = {char: n for n, char in enumerate(DIGITS)}


def pack_bytes(data):
    result = []
    bits = count = 0
    for byte in data:
        bits |= byte << count
        count += 8
        if count >= 13:
            result.append(PAIRS[bits & 8191])
            bits >>= 13
            count -= 13
    if count:
        result.append(DIGITS[bits] if count <= 6 else PAIRS[bits])
    return ''.join(result)


def unpack_bytes(text):
    """Independently check the portable decoder when packaging a release."""
    result = bytearray()
    bits = count = 0
    for i in range(0, len(text), 2):
        pair = i + 1 < len(text)
        try:
            value = VALUES[text[i]] + (91 * VALUES[text[i + 1]] if pair else 0)
        except KeyError:
            raise ValueError("Invalid character in packed data") from None
        width = 13 if pair else 6
        if value >= 1 << width:
            raise ValueError("Invalid packed data")
        bits |= value << count
        count += width
        while count >= 8:
            result.append(bits & 255)
            bits >>= 8
            count -= 8
    if bits or (len(result) * 16 + 12) // 13 != len(text):
        raise ValueError("Invalid padding in packed data")
    return result


def zstd(operation, data):
    # Use the Node runtime already required for the app build.
    tool = Path(__file__).with_name('zstd.mjs')
    return run(['node', str(tool), operation], input=data, stdout=PIPE, check=True).stdout
