"""font.py FILE.bin OUT.png [FIRST LAST] [--zoom N]  -- labelled sheet of a font.pak font (hex cell number + advance).

Font file: u32 size-4, u16 w, u16 h, then per glyph u16 advance + 8x8 tiles in reading order (4bpp, low nibble = left pixel).
"""
import argparse
import struct
from pathlib import Path


def parse(data):
    """(w, h, [(advance, [row of pixel values])])"""
    size, w, h = struct.unpack_from("<IHH", data)
    assert size == len(data) - 4, (size, len(data))
    step = 2 + w * h // 2
    assert (len(data) - 8) % step == 0
    out = []
    for o in range(8, len(data), step):
        px = [p for b in data[o + 2:o + step] for p in (b & 15, b >> 4)]
        rows = [sum((px[(y // 8 * (w // 8) + t) * 64 + y % 8 * 8:][:8] for t in range(w // 8)), []) for y in range(h)]
        out.append((struct.unpack_from("<H", data, o)[0], rows))
    return w, h, out


def build(w, h, glyphs):
    """parse() backwards"""
    out = bytearray(struct.pack("<4xHH", w, h))
    for adv, rows in glyphs:
        px = [p for y in range(0, h, 8) for x in range(0, w, 8) for r in rows[y:y + 8] for p in r[x:x + 8]]
        out += struct.pack("<H", adv) + bytes(a | b << 4 for a, b in zip(px[::2], px[1::2]))
    struct.pack_into("<I", out, 0, len(out) - 4)
    return bytes(out)


def sheet(data, first, last, zoom, cols=16):
    from PIL import Image, ImageDraw
    w, h, glyphs = parse(data)
    cw, ch = w * zoom + 14, h * zoom + 16
    glyphs = glyphs[first:last]
    img = Image.new("RGB", (cols * cw, (len(glyphs) + cols - 1) // cols * ch), (60, 60, 90))
    d = ImageDraw.Draw(img)
    for i, (adv, rows) in enumerate(glyphs):
        x0, y0 = i % cols * cw, i // cols * ch
        d.text((x0 + 1, y0), f"{first + i:03X}/{adv}", fill=(255, 255, 0))
        cell = Image.new("L", (w, h))
        cell.putdata([min(255, p * 51) for r in rows for p in r])
        img.paste(cell.resize((w * zoom, h * zoom), Image.NEAREST).convert("RGB"), (x0 + 1, y0 + 12))
    return img


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("out")
    ap.add_argument("first", nargs="?", default="0")
    ap.add_argument("last", nargs="?", default="FFFF")
    ap.add_argument("--zoom", type=int, default=3)
    a = ap.parse_args()
    sheet(Path(a.file).read_bytes(), int(a.first, 16), int(a.last, 16), a.zoom).save(a.out)
