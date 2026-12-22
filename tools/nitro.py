"""nitro.py bg|spr OUTDIR [N ..]  -- render the game's backgrounds / sprite cells to PNG (from the original dump).

bg:  one PNG per row of the background table at 0207BC6C: (NCGR, NCLR, NSCR) entry numbers. --raw: NSCR files outside it.
spr: one PNG per sprite id: every distinct cell of SPR_NCER[cell], drawn with SPR_NCGR[cell] and SPR_NCLR[palette];
     (cell, palette) come from the table at 0207E368.
"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import pak

BG_TABLE, BG_ROWS = 0x7BC6C, 89
SPR_TABLE, SPR_ROWS = 0x7E368, 546
SIZES = [[(8, 8), (16, 16), (32, 32), (64, 64)], [(16, 8), (32, 8), (32, 16), (64, 32)], [(8, 16), (8, 32), (16, 32), (32, 64)]]


def block(data, magic):
    """bytes of a nitro file's block, after its 8-byte header"""
    p = struct.unpack_from("<H", data, 12)[0]
    while p < len(data):
        size = struct.unpack_from("<I", data, p + 4)[0]
        if data[p:p + 4] == magic:
            return data[p + 8:p + size]
        p += size
    raise ValueError(magic)


def palette(nclr):
    b = block(nclr, b"TTLP")
    size, off = struct.unpack_from("<II", b, 8)
    c = struct.unpack_from(f"<{(len(b) - off) // 2}H", b, off)
    return [((x & 31) * 255 // 31, (x >> 5 & 31) * 255 // 31, (x >> 10 & 31) * 255 // 31, 255) for x in c]


def chars(ncgr):
    """(pixel values one per byte, is 8bpp, 1D mapping shift, linear flag)"""
    b = block(ncgr, b"RAHC")
    depth, mapping, flag, size, off = struct.unpack_from("<IIIII", b, 4)
    raw = b[off:off + size]
    px = raw if depth == 4 else bytes(p for x in raw for p in (x & 15, x >> 4))
    return px, depth == 4, mapping >> 20 & 3, flag & 0xFF


def screen(ncgr, nclr, nscr):
    px, deep, _, _ = chars(ncgr)
    pal = palette(nclr)
    b = block(nscr, b"NRCS")
    w, h, mode, size = struct.unpack_from("<HHII", b)
    img = Image.new("RGBA", (w, h), (255, 0, 255, 255))
    out = img.load()
    for i in range(min(size // 2, w * h // 64)):
        e = struct.unpack_from("<H", b, 12 + 2 * i)[0]
        t, base = (e & 0x3FF) * 64, 0 if deep else (e >> 12) * 16
        tile = px[t:t + 64]
        if len(tile) < 64:
            continue
        for k, p in enumerate(tile):
            x, y = k % 8, k // 8
            if e & 0x400:
                x = 7 - x
            if e & 0x800:
                y = 7 - y
            if p and base + p < len(pal):
                out[i % (w // 8) * 8 + x, i // (w // 8) * 8 + y] = pal[base + p]
    return img


def cells(ncer):
    """[([(x, y, w, h, tile, palette, hflip, vflip)], byte offset of the cell's tiles: some files stream them per cell)]"""
    b = block(ncer, b"KBEC")
    n, attr, off, _, move = struct.unpack_from("<HHIII", b)
    move += struct.unpack_from("<I", b, move + 4)[0] if move else 0
    step = 16 if attr & 1 else 8
    base = off + n * step
    out = []
    for i in range(n):
        cnt, _, at = struct.unpack_from("<HHI", b, off + i * step)
        objs = []
        for k in range(cnt):
            a0, a1, a2 = struct.unpack_from("<HHH", b, base + at + 6 * k)
            y, x = (a0 & 0xFF) - (a0 & 0x80) * 2, (a1 & 0x1FF) - (a1 & 0x100) * 2
            affine = a0 & 0x100
            if not affine and a0 & 0x200:
                continue
            w, h = SIZES[a0 >> 14][a1 >> 14]
            objs.append((x, y, w, h, a2 & 0x3FF, a2 >> 12, not affine and a1 >> 12 & 1, not affine and a1 >> 13 & 1))
        out.append((objs, struct.unpack_from("<I", b, move + 8 * i)[0] if move else 0))
    return out


def draw_cell(cell, px, deep, shift, linear, pal):
    objs, src = cell
    if not objs:
        return None
    x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
    x1, y1 = max(o[0] + o[2] for o in objs), max(o[1] + o[3] for o in objs)
    img = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    out = img.load()
    for x, y, w, h, tile, p, hf, vf in reversed(objs):
        start = (tile * (32 << shift) + src) * (1 if deep else 2)
        base = 0 if deep else p * 16
        for yy in range(h):
            for xx in range(w):
                at = start + (yy * w + xx if linear else (yy // 8 * (w // 8) + xx // 8) * 64 + yy % 8 * 8 + xx % 8)
                v = px[at] if at < len(px) else 0
                if v and base + v < len(pal):
                    out[x - x0 + (w - 1 - xx if hf else xx), y - y0 + (h - 1 - yy if vf else yy)] = pal[base + v]
    return img


def atlas(images, width=1000, bg=(70, 70, 100, 255)):
    x = y = row = 0
    spots = []
    for im in images:
        if x and x + im.width > width:
            x, y, row = 0, y + row + 3, 0
        spots.append((x, y))
        x, row = x + im.width + 3, max(row, im.height)
    sheet = Image.new("RGBA", (max(sx + im.width for (sx, _), im in zip(spots, images)), y + row), bg)
    for s, im in zip(spots, images):
        sheet.alpha_composite(im, s)
    return sheet.convert("RGB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=["bg", "spr"])
    ap.add_argument("out")
    ap.add_argument("n", nargs="*", type=int)
    a = ap.parse_args()
    paks, rom = pak.load()
    f = {k.split(".")[0]: [b for b, _, _ in pak.blobs(v)] for k, v in paks.items() if k[:3] in ("BG_", "SPR")}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i in a.n or range(BG_ROWS if a.kind == "bg" else SPR_ROWS):
        if a.kind == "bg":
            c, p, s = struct.unpack_from("<3I", rom.arm9, BG_TABLE + 12 * i)
            screen(f["BG_NCGR"][c], f["BG_NCLR"][p], f["BG_NSCR"][s]).convert("RGB").save(out / f"bg{i:03d}.png")
            continue
        c, p = struct.unpack_from("<2I", rom.arm9, SPR_TABLE + 8 * i)
        px, deep, shift, linear = chars(f["SPR_NCGR"][c])
        pal, seen = palette(f["SPR_NCLR"][p]), {}
        for objs in cells(f["SPR_NCER"][c]):
            im = draw_cell(objs, px, deep, shift, linear, pal)
            if im:
                seen.setdefault((im.size, im.tobytes()), im)
        if seen:
            atlas(list(seen.values())).save(out / f"spr{i:03d}.png")
