"""msg.py [N ..]  -- print the decoded strings of MSG.PAK entries (default: all).

Entry = u32 offset table (its first word / 4 = string count), then u16 strings, stored back to back in table order.
A code is a font cell (charset.py). Text form: {n} = newline FFFD, {v0}..{v7} = variable FFF0..FFF7, {end} = FFFE,
{END} = FFFF (which one ends a string is fixed per file).
"""
import re
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import pak
from charset import CHARS, CODE

CTRL = {0xFFFD: "{n}", 0xFFFE: "{end}", 0xFFFF: "{END}", **{0xFFF0 + i: f"{{v{i}}}" for i in range(8)}}
UNCTRL = {v: k for k, v in CTRL.items()}


def strings(data):
    """[bytes of each string]"""
    n = struct.unpack_from("<I", data)[0] // 4
    off = [*struct.unpack_from(f"<{n}I", data), len(data)]
    assert off[0] == 4 * n and off == sorted(off)
    return [data[a:b] for a, b in zip(off, off[1:])]


def build(strs):
    off, table = 4 * len(strs), []
    for s in strs:
        table.append(off)
        off += len(s)
    return struct.pack(f"<{len(table)}I", *table) + b"".join(strs)


def decode(raw):
    return "".join(CTRL.get(c) or CHARS[c] for c in struct.unpack(f"<{len(raw) // 2}H", raw))


def encode(text):
    codes = [UNCTRL[t] if t[0] == "{" else CODE[t] for t in re.findall(r"\{\w+\}|.", text)]
    return struct.pack(f"<{len(codes)}H", *codes)


if __name__ == "__main__":
    want = [int(x) for x in sys.argv[1:]]
    for i, (b, _, _) in enumerate(pak.blobs(pak.load()[0]["MSG.PAK"])):
        if not want or i in want:
            for k, s in enumerate(strings(b)):
                print(f"{i:02d}:{k:03d} {decode(s)}")
