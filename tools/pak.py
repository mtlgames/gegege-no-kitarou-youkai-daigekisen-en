"""pak.py [OUTDIR]  -- unpack the original ROM's 14 PAK archives to OUTDIR (default work/unpacked/<archive>/<nnnn>.bin).

Layout (docs/re/README.md): u32 count, "2.01", 8 zero bytes, count * (u32 offset, unpacked, stored, flag).
"""
import struct
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Gegege no Kitarou - Youkai Daigekisen (J)(Caravan).nds"
PLAIN = 0x80000000


def entries(data):
    """[(offset, unpacked size, stored size, flag)]"""
    n = struct.unpack_from("<I", data)[0]
    assert data[4:8] == b"2.01", data[:8]
    return [struct.unpack_from("<4I", data, 16 + 16 * i) for i in range(n)]


def pack(items):
    """Archive from blobs()-style items; blocks and the end are zero-padded to 4 bytes, as in the originals."""
    head, body = struct.pack("<I4s8x", len(items), b"2.01"), bytearray()
    start = 16 + 16 * len(items)
    for b, size, plain in items:
        head += struct.pack("<4I", start + len(body), size, len(b), PLAIN if plain else 0)
        body += b + bytes(-len(b) % 4)
    return head + body


def unlz(b):
    """Okumura LZSS: u32 length of the rest, then flag bytes (LSB first, 1 = literal); 4 KiB ring of zeros from 0xFEE."""
    end = 4 + struct.unpack_from("<I", b)[0]
    assert end == len(b), (end, len(b))
    out, p = bytearray(4096), 4  # the ring is the last 4096 bytes; ring index of out[k] = (k + 0xFEE) & 4095
    while p < end:
        flags = b[p]
        p += 1
        for bit in range(8):
            if p >= end:
                break
            if flags >> bit & 1:
                out.append(b[p])
                p += 1
            else:
                src, n = b[p] | (b[p + 1] & 0xF0) << 4, (b[p + 1] & 15) + 3
                p += 2
                dist = (len(out) + 0xFEE - src - 1 & 4095) + 1
                run = out[len(out) - dist:len(out) - dist + n]  # shorter than n when the match overlaps itself
                out += (run * (n // dist + 1))[:n]
    return bytes(out[4096:])


def lz(data):
    """Greedy packer for unlz (hash chains; matches only inside the data, never the zeroed ring)."""
    out, last, prev, i, n = bytearray(4), {}, [-1] * len(data), 0, len(data)

    def add(j):
        key = data[j:j + 3]
        prev[j] = last.get(key, -1)
        last[key] = j

    while i < n:
        at, flags = len(out), 0
        out.append(0)
        for bit in range(8):
            if i >= n:
                break
            best, pos, j = 0, 0, last.get(data[i:i + 3], -1) if i + 3 <= n else -1
            while j >= 0 and i - j <= 4096 - 18:
                m = 3
                while m < 18 and i + m < n and data[j + m] == data[i + m]:
                    m += 1
                if m > best:
                    best, pos = m, j
                    if m == 18 or i + m == n:
                        break  # no later match can be longer
                j = prev[j]
            if best:
                src = (pos + 0xFEE) & 4095
                out += bytes((src & 255, src >> 4 & 0xF0 | best - 3))
            else:
                flags |= 1 << bit
                out.append(data[i])
                best = 1
            for j in range(i, min(i + best, n - 2)):
                add(j)
            i += best
        out[at] = flags
    struct.pack_into("<I", out, 0, len(out) - 4)
    return bytes(out)


def load(path=ROM):
    """{archive name: bytes} plus the ndspy rom"""
    rom = ndspy.rom.NintendoDSRom(Path(path).read_bytes())
    return {rom.filenames.filenameOf(i): bytes(f) for i, f in enumerate(rom.files) if f[4:8] == b"2.01"}, rom


def blobs(data):
    """[(stored bytes, unpacked size, is plain)]"""
    return [(data[o:o + s], u, f == PLAIN) for o, u, s, f in entries(data)]


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work" / "unpacked"
    paks, rom = load()
    for name, data in paks.items():
        d = out / name.split(".")[0]
        d.mkdir(parents=True, exist_ok=True)
        for i, (b, u, plain) in enumerate(blobs(data)):
            (d / f"{i:04d}.bin").write_bytes(b if plain else unlz(b))
    (out / "arm9.bin").write_bytes(rom.arm9)
    (out / "arm7.bin").write_bytes(rom.arm7)
