"""stage.py OUTDIR [ARCHIVE ..] [--half]  -- render the tileset + map pairs of STGDATA, OYAJIBATH and CUTINDATA to PNG.

Reads work/unpacked: run pak.py first.

Even entry: u32 tile count, 8 bytes, 256 BGR555 colours, tiles (4bpp, 32 bytes each), 1 byte per tile.
A few tilesets are 8bpp: 64 bytes a tile and no extra byte.
Odd entry: u16 w, u16 h, w * h map entries (tile 0-9, hflip 10, vflip 11, palette 12-15).
STGDATA 660-702 hold something else (no pixels), 703 is a tileset without a map: skipped. Same pictures are written once.
"""
import argparse
import hashlib
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import pak


def render(tiles, tmap):
    n = struct.unpack_from("<I", tiles)[0]
    deep = len(tiles) == 0x20C + 64 * n
    assert deep or len(tiles) == 0x20C + 33 * n
    c = np.frombuffer(tiles, "<u2", 256, 12)
    pal = np.stack([(c >> s & 31) * 255 // 31 for s in (0, 5, 10)], 1).astype(np.uint8)
    raw = np.frombuffer(tiles, np.uint8, (64 if deep else 32) * n, 0x20C)
    px = (raw if deep else np.stack([raw & 15, raw >> 4], 1)).reshape(n, 8, 8)
    px = np.concatenate([px, np.zeros((max(0, 1024 - n), 8, 8), np.uint8)])
    w, h = struct.unpack_from("<HH", tmap)
    e = np.frombuffer(tmap, "<u2", w * h, 4)
    t = px[e & 0x3FF]
    t = np.where((e >> 10 & 1)[:, None, None], t[:, :, ::-1], t)
    t = np.where((e >> 11 & 1)[:, None, None], t[:, ::-1], t)
    rgb = pal[t if deep else t + (e >> 12)[:, None, None] * 16]
    rgb[t == 0] = (90, 60, 90)
    return Image.fromarray(rgb.reshape(h, w, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(h * 8, w * 8, 3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("archive", nargs="*", default=["STGDATA", "OYAJIBATH", "CUTINDATA"])
    ap.add_argument("--half", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seen = set()
    for name in a.archive:
        items = sorted((pak.ROOT / "work" / "unpacked" / name).glob("*.bin"))
        for i in range(0, min(len(items), 660), 2):
            tiles, tmap = (f.read_bytes() for f in items[i:i + 2])
            key = hashlib.md5(tiles[0x20C:] + tmap).digest()  # palette swaps count as the same picture
            if key in seen:
                continue
            seen.add(key)
            im = render(tiles, tmap)
            if a.half:
                im = im.resize((im.width // 2, im.height // 2), Image.BOX)
            im.save(out / f"{name[:3]}{i:03d}.png")
