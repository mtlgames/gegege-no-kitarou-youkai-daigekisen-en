"""gfx.py [--out DIR] [NAME ..]  -- redraw the Japanese graphics text in English (rows of docs/re/graphics.md).

edits() gives build.build() the changed archive entries. Run alone it writes DIR/<name>.jp.png and DIR/<name>.en.png of
every picture it draws (default work/gfx/out), or only the NAMEs (bg029, spr192, stg016).

A picture is opened as RGBA, drawn on with the fonts of fonts/ (docs/fonts.md), and every changed pixel goes back as the
nearest colour of the palette bank its tile already uses. So only drawn pixels change, and no palette or cell does.
"""
import argparse
import json
import math
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.append(str(Path(__file__).resolve().parent))
import engine  # noqa: E402
import nitro  # noqa: E402
import pak  # noqa: E402

FONTS = pak.ROOT / "fonts"
BRUSH, FAT, NARROW, SANS, SCRIPT, TINY = ("Knewave-Regular.ttf", "LilitaOne-Regular.ttf", "LiberationSansNarrow-Bold.ttf",
                                          "LiberationSans-Bold.ttf", "KaushanScript-Regular.ttf", "Tiny5-Regular.ttf")
UP = 4  # letters are drawn this many times larger, then scaled down


# ---------------------------------------------------------------- pictures

class Picture:
    """img: RGBA array; put() writes changed pixels through where(y, x) = [(tile, offset)] and bank(y, x) = first colour"""

    def __init__(self, h, w, px, pal, deep):
        self.px, self.pal, self.deep = px, np.array(pal, np.int32)[:, :3], deep
        self.layers = []  # (ys, xs, index in px, first palette colour), topmost first
        self.old = np.zeros((h, w, 4), np.uint8)

    def ready(self):
        self.old = self.shown()
        self.img = self.old.copy()

    def shown(self):
        """RGBA array of what the game shows with px as it is now"""
        out = np.zeros_like(self.old)
        for ys, xs, at, base in reversed(self.layers):
            v = self.px[at].astype(int)
            m = v > 0
            out[ys[m], xs[m], :3] = self.pal[(base + v)[m]]
            out[ys[m], xs[m], 3] = 255
        return out

    def put(self):
        """write the changed pixels of img to px"""
        change = (self.img != self.old).any(2)
        top, first = np.full(change.shape, -1), np.zeros(change.shape, int)
        for ys, xs, at, base in reversed(self.layers):
            top[ys, xs], first[ys, xs] = at, base
        solid = self.img[..., 3] >= 128
        assert not (change & solid & (top < 0)).any(), "drawn outside the picture's cells"
        v = np.zeros(change.shape, np.uint8)
        for base in np.unique(first[change]):
            m = change & solid & (first == base)
            rgb, back = np.unique(self.img[m][:, :3].astype(int), axis=0, return_inverse=True)
            c = self.pal[base + 1:base + (256 if self.deep else 16)]
            v[m] = (1 + ((rgb[:, None] - c[None]) ** 2).sum(2).argmin(1))[back.ravel()] if len(rgb) else 0
        for ys, xs, at, _ in self.layers:  # what lies below a pixel made transparent goes too
            self.px[at[change[ys, xs] & (v[ys, xs] == 0)]] = 0
        change &= top >= 0
        self.px[top[change]] = v[change]
        self.wrote = top[change], v[change]

    def check(self):
        at, v = self.wrote
        assert (self.px[at] == v).all(), "two different drawings share tiles"


def raw(ncgr, px, deep):
    """NCGR bytes with new pixel values"""
    p = ncgr.index(b"RAHC") + 8
    off = p + struct.unpack_from("<5I", ncgr, p + 4)[4]
    data = bytes(px) if deep else bytes(a | b << 4 for a, b in zip(px[::2], px[1::2]))
    return ncgr[:off] + data + ncgr[off + len(data):]


@lru_cache
def files():
    paks, rom = pak.load()
    return {k: pak.blobs(v) for k, v in paks.items()}, bytes(rom.arm9)


def entry(name, i):
    b, _, plain = files()[0][name][i]
    return b if plain else pak.unlz(b)


class Sprite:
    """all cells of one sprite share px, so a word drawn in one cell shows in every cell that uses its tiles"""

    ncer = None  # new cell file, if it changes

    def __init__(self, n):
        self.c, p = struct.unpack_from("<2I", files()[1], nitro.SPR_TABLE + 8 * n)
        self.ncgr = entry("SPR_NCGR.PAK", self.c)
        px, self.deep, self.shift, self.linear = nitro.chars(self.ncgr)
        self.px = np.frombuffer(px, np.uint8).copy()
        self.pal = nitro.palette(entry("SPR_NCLR.PAK", p))
        self.cells = nitro.cells(entry("SPR_NCER.PAK", self.c))

    def move(self, cells, places):
        """move objects of some cells sideways: {old x: new x}"""
        b = bytearray(self.ncer or entry("SPR_NCER.PAK", self.c))
        start = b.index(b"KBEC") + 8
        n, attr, off = struct.unpack_from("<HHI", b, start)
        step = 16 if attr & 1 else 8
        for i in cells:
            count, _, at = struct.unpack_from("<HHI", b, start + off + i * step)
            for k in range(count):
                p = start + off + n * step + at + 6 * k + 2
                a1 = struct.unpack_from("<H", b, p)[0]
                x = (a1 & 0x1FF) - (a1 & 0x100) * 2
                struct.pack_into("<H", b, p, a1 & ~0x1FF | places.get(x, x) & 0x1FF)
        self.ncer = bytes(b)
        self.cells = nitro.cells(self.ncer)

    def cell(self, n):
        objs, src = self.cells[n]
        x0, y0 = min(o[0] for o in objs), min(o[1] for o in objs)
        pic = Picture(max(o[1] + o[3] for o in objs) - y0, max(o[0] + o[2] for o in objs) - x0, self.px, self.pal, self.deep)
        for x, y, w, h, tile, bank, hf, vf in objs:
            yy, xx = (v.ravel() for v in np.mgrid[:h, :w])
            at = (tile * (32 << self.shift) + src) * (1 if self.deep else 2) + (
                yy * w + xx if self.linear else (yy // 8 * (w // 8) + xx // 8) * 64 + yy % 8 * 8 + xx % 8)
            ok = at < len(self.px)
            pic.layers.append(((y - y0 + (h - 1 - yy if vf else yy))[ok], (x - x0 + (w - 1 - xx if hf else xx))[ok], at[ok],
                               0 if self.deep else bank * 16))
        pic.ready()
        return pic

    def edits(self):
        new = {("SPR_NCER.PAK", self.c): self.ncer} if self.ncer else {}
        return new | {("SPR_NCGR.PAK", self.c): raw(self.ncgr, self.px, self.deep)}


class Tiled(Picture):
    """a tile map: before drawing, every cell of `rects` (pixels) that shares its tile gets a tile of its own"""

    def __init__(self, w, h, tmap, px, pal, deep, rects, grow=0):
        self.map, self.room = list(tmap), grow
        px = bytearray(bytes(px))
        used, fixed = {}, set()
        for i, e in enumerate(self.map):
            used.setdefault(e & 0x3FF, []).append(i)
        for x, y, ww, hh in rects:
            fixed |= {r * (w // 8) + c for r in range(y // 8, (y + hh + 7) // 8) for c in range(x // 8, (x + ww + 7) // 8)}
        free = [t for t in range(len(px) // 64) if t not in used]
        for i in sorted(fixed):
            t = self.map[i] & 0x3FF
            if len(used[t]) > 1:
                if free:
                    new = free.pop(0)
                else:
                    new = len(px) // 64
                    assert new < min(1024, self.room), f"no tile left ({new})"
                    px += bytes(64)
                px[new * 64:new * 64 + 64] = px[t * 64:t * 64 + 64]
                used[t].remove(i)
                used[new] = [i]
                self.map[i] = self.map[i] & ~0x3FF | new
        super().__init__(h, w, np.frombuffer(bytes(px), np.uint8).copy(), pal, deep)
        k = np.arange(64)
        for i in sorted(fixed):
            e = self.map[i]
            x, y = 7 - k % 8 if e & 0x400 else k % 8, 7 - k // 8 if e & 0x800 else k // 8
            if (e & 0x3FF) * 64 < len(px):
                self.layers.append((i // (w // 8) * 8 + y, i % (w // 8) * 8 + x, (e & 0x3FF) * 64 + k, 0 if deep else (e >> 12) * 16))
        self.ready()

    keep_banks = False

    def put(self):
        """as Picture.put(), but a changed tile first takes the palette bank that shows it best (keep_banks: no)"""
        for k, (ys, xs, at, base) in enumerate(self.layers):
            want = self.img[ys, xs]
            if self.keep_banks or self.deep or (want == self.old[ys, xs]).all():
                continue
            rgb = want[want[:, 3] >= 128][:, :3].astype(int)
            if not len(rgb):
                continue
            wrong = [((rgb[:, None] - self.pal[None, b + 1:b + 16]) ** 2).sum(2).min(1).sum() - (b == base)
                     for b in range(0, len(self.pal), 16)]
            best = int(np.argmin(wrong)) * 16
            if best != base:
                self.set_bank(k, best // 16)
        super().put()

    def set_bank(self, k, bank):
        ys, xs, at, _ = self.layers[k]
        i = ys[0] // 8 * (self.old.shape[1] // 8) + xs[0] // 8
        self.map[i] = self.map[i] & 0xFFF | bank << 12
        self.layers[k] = ys, xs, at, bank * 16
        self.old[ys, xs] = (1, 2, 3, 4)  # no pixel of img is this: every one is written again


class Background(Tiled):
    def __init__(self, n):
        self.c, p, self.s = struct.unpack_from("<3I", files()[1], nitro.BG_TABLE + 12 * n)
        self.ncgr, self.nscr = entry("BG_NCGR.PAK", self.c), entry("BG_NSCR.PAK", self.s)
        px, deep, _, _ = nitro.chars(self.ncgr)
        b = nitro.block(self.nscr, b"NRCS")
        w, h, _, size = struct.unpack_from("<HHII", b)
        self.count = len(px) // 64
        super().__init__(w, h, struct.unpack_from(f"<{size // 2}H", b, 12), px, nitro.palette(entry("BG_NCLR.PAK", p)), deep,
                         [(0, 0, w, 192)], grow=1024)
        assert not deep and all(len(la[0]) == 64 for la in self.layers)

    def edits(self):
        tiles, new_map = {}, []  # same tiles once, and not more of them than the original has
        for e in self.map:
            t = self.px[(e & 0x3FF) * 64:(e & 0x3FF) * 64 + 64].tobytes()
            new_map.append(e & ~0x3FF | tiles.setdefault(t, len(tiles)))
        assert len(tiles) <= self.count, f"{len(tiles)} tiles, the original has {self.count}"
        at = self.nscr.index(b"NRCS") + 8 + 12
        new = struct.pack(f"<{len(new_map)}H", *new_map)
        return {("BG_NCGR.PAK", self.c): raw(self.ncgr, b"".join(tiles).ljust(self.count * 64, b"\0"), self.deep),
                ("BG_NSCR.PAK", self.s): self.nscr[:at] + new + self.nscr[at + len(new):]}


class Stage(Tiled):
    """tileset n and map n + 1 of STGDATA (or OYAJIBATH); only `rects` can be drawn on. Format: tools/stage.py"""

    def __init__(self, n, rects, name="STGDATA.PAK"):
        self.name, self.n = name, n
        self.set, tmap = entry(name, n), entry(name, n + 1)
        count = struct.unpack_from("<I", self.set)[0]
        deep = len(self.set) == 0x20C + 64 * count
        c = struct.unpack_from("<256H", self.set, 12)
        body = self.set[0x20C:0x20C + (64 if deep else 32) * count]
        w, h = struct.unpack_from("<HH", tmap)
        super().__init__(w * 8, h * 8, struct.unpack_from(f"<{w * h}H", tmap, 4),
                         body if deep else bytes(p for x in body for p in (x & 15, x >> 4)),
                         [tuple((x >> s & 31) * 255 // 31 for s in (0, 5, 10)) for x in c], deep, rects, grow=1024)
        self.head = tmap[:4]

    def edits(self):
        count = struct.unpack_from("<I", self.set)[0]
        now = len(self.px) // 64
        head = struct.pack("<I", now) + self.set[4:0x20C]
        if self.deep:
            tiles = bytes(self.px)
        else:
            kind = bytearray(self.set[0x20C + 32 * count:]) + bytes(now - count)  # 1 byte a tile: its palette bank
            for _, _, at, base in self.layers:
                kind[at[0] // 64] = base // 16
            tiles = bytes(a | b << 4 for a, b in zip(self.px[::2], self.px[1::2])) + bytes(kind)
        return {(self.name, self.n): head + tiles,
                (self.name, self.n + 1): self.head + struct.pack(f"<{len(self.map)}H", *self.map)}


# ---------------------------------------------------------------- drawing

@lru_cache
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


@lru_cache(4096)
def word(text, name, size, stroke=0, squeeze=1.0):
    """coverage 0-1 of one line, cropped left and right; its height is the font's line, so lines share a baseline"""
    if name.endswith(".bdf"):
        glyphs = engine.bdf(name)
        cols = np.zeros((20, sum(glyphs[c][0] for c in text) + 8))
        x = 2
        for c in text:
            adv, gx, top, rows = glyphs[c]
            for y, r in enumerate(rows):
                for i, b in enumerate(r):
                    if b:
                        cols[14 - top + y, x + gx + i] = 1
            x += adv
        m = cols
        if stroke:
            m = grow(m, stroke)
    else:
        f = font(name, size * UP)
        s = round(stroke * UP)
        up, down = f.getmetrics()
        w = math.ceil(f.getlength(text)) + 2 * s + 2 * size * UP
        im = Image.new("L", (w, up + down + 2 * s))
        ImageDraw.Draw(im).text((size * UP, s), text, 255, f, stroke_width=s)
        im = im.resize((max(1, round(w * squeeze / UP)), max(1, round(im.height / UP))), Image.BOX)
        m = np.asarray(im) / 255
    cols = np.flatnonzero(m.any(0))
    return m[:, cols[0]:cols[-1] + 1]


def grow(m, n=1):
    for _ in range(n):
        p = np.pad(m, 1)
        m = np.max([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0)
    return m


def blend(img, m, x, y, colour, sharp=False):
    """paint colour (RGB, or an array of the same size as m) with coverage m at x, y"""
    h, w = m.shape
    y0, x0, y1, x1 = max(0, -y), max(0, -x), min(h, img.shape[0] - y), min(w, img.shape[1] - x)
    assert not (m[:y0].any() or m[y1:].any() or m[:, :x0].any() or m[:, x1:].any()), "text runs off the picture"
    m = m[y0:y1, x0:x1, None]
    m = (m >= .5) * 1.0 if sharp else m
    part = img[y + y0:y + y1, x + x0:x + x1].astype(float)
    solid = part[..., 3:] / 255
    out = np.where(solid > 0, part[..., :3] * (1 - m) + np.array(colour, float) * m, np.array(colour, float))
    part[..., :3] = np.where(m > 0, out, part[..., :3])
    part[..., 3:] = np.where(solid > 0, 255, (m >= .4) * 255)
    img[y + y0:y + y1, x + x0:x + x1] = part.round().astype(np.uint8)


def ink_rows(ms):
    rows = [np.flatnonzero(m.any(1)) for m in ms]
    return min(r[0] for r in rows), max(r[-1] for r in rows) + 1


def text(pic, rect, lines, name, size, colour, outline=None, width=1, align="c", lead=None, sharp=False, least=.72, shadow=None,
         smallest=None):
    """lines (a list, or one string) centred in rect x, y, w, h: the largest size up to `size` that fits, squeezed to `least` at most"""
    x, y, w, h = rect
    lines = [lines] if isinstance(lines, str) else lines
    edge = width if outline else 0
    for s in range(size, (smallest or (size if name.endswith(".bdf") or name == TINY else 6)) - 1, -1):
        wide = max(word(t, name, s, edge).shape[1] for t in lines)
        sq = 1.0 if name.endswith(".bdf") else min(1.0, w / wide)
        ms = [word(t, name, s, edge, sq) for t in lines]
        step = lead or round(s * 1.05) + edge
        top, bottom = ink_rows(ms)
        tall = step * (len(lines) - 1) + bottom - top
        if sq >= least and tall <= h and max(m.shape[1] for m in ms) <= w:
            break
    else:
        raise ValueError(f"does not fit {rect}: {lines}")
    yy = y + (h - tall) // 2 - top
    for t, big in zip(lines, ms):
        m = word(t, name, s, 0, sq)
        xx = x + {"l": 0, "c": (w - big.shape[1]) // 2, "r": w - big.shape[1]}[align]
        inner = xx + (big.shape[1] - m.shape[1]) // 2
        drop = 0 if name.endswith(".bdf") else edge
        if shadow:
            blend(pic.img, m, inner + 1, yy + drop + 1, shadow, sharp)
        if outline:
            blend(pic.img, big, xx, yy, outline, sharp)
        blend(pic.img, m, inner, yy + drop, colour, sharp)
        yy += step
    return s


def common(pic, rect):
    x, y, w, h = rect
    c, n = np.unique(pic.old[y:y + h, x:x + w].reshape(-1, 4), axis=0, return_counts=True)
    return c[n.argmax()]


def clear(pic, rect, colour=None):
    """fill with a colour (default: the commonest one of the rect); () = transparent"""
    x, y, w, h = rect
    colour = common(pic, rect) if colour is None else colour
    pic.img[y:y + h, x:x + w] = (*colour[:3], 255) if len(colour) else (0, 0, 0, 0)


def patch(pic, rect, is_text, spread=1, seed=1):
    """take text off a texture: every pixel that is_text (and `spread` around it) becomes a random clean pixel of its row"""
    x, y, w, h = rect
    part = pic.img[y:y + h, x:x + w]
    solid = part[..., 3] > 0
    mask = grow(is_text(part[..., :3].astype(int)) & solid, spread).astype(bool)
    rnd, src = np.random.RandomState(seed), part.copy()
    for yy in range(h):
        todo = np.flatnonzero(mask[yy] & solid[yy])
        for reach in range(h):  # the pixel's own row, or the next ones if text fills it
            rows = slice(max(0, yy - reach), yy + reach + 1)
            clean = src[rows][~mask[rows] & solid[rows]]
            if len(clean) >= 12:
                break
        if len(todo):
            part[yy, todo] = clean[rnd.randint(len(clean), size=len(todo))]


def melt(pic, rect, is_text, spread=1, rounds=300):
    """take text off a smooth background: masked pixels are blended from what surrounds them"""
    x, y, w, h = rect
    part = pic.img[y:y + h, x:x + w]
    mask = grow(is_text(part[..., :3].astype(int)), spread).astype(bool)
    a = part[..., :3].astype(float)
    a[mask] = a[~mask].mean(0)
    for _ in range(rounds):
        p = np.pad(a, ((1, 1), (1, 1), (0, 0)), "edge")
        a[mask] = ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4)[mask]
    part[..., :3] = a.round()


def spread_in(pic, rect, is_text, grown=1):
    """take text off flat artwork: masked pixels copy the closest clean pixel, layer by layer, transparent ones too"""
    x, y, w, h = rect
    part = pic.img[y:y + h, x:x + w]
    left = grow(is_text(part[..., :3].astype(int)) & (part[..., 3] > 0), grown).astype(bool)
    while left.any():
        before = left.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.pad(~before, 1)[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx] & left
            ys, xs = np.nonzero(src)
            part[ys, xs] = part[ys + dy, xs + dx]
            left[ys, xs] = False
        assert (before != left).any(), "nothing clean to copy from"


def dark(level):
    return lambda p: p.sum(2) < 3 * level


def light(level):
    return lambda p: p.min(2) > level


# ---------------------------------------------------------------- what is drawn

PLACES = ["GeGeGe Forest", "Warehouse District", "Kumo Island", "Downtown", "Amusement Park", "Demon Warehouse District",
          "Demon Kumo Island", "Demon Downtown", "Demon Amusement Park", "Evil Eye Castle", "Boss Rush", "Non-Stop"]
PLATES = """Ubagabi, Umizato, Wolfman, Odoro-Odoro, Oritatami-Nyudo, Onmoraki, Skeleton Crow, Kamaitachi,
Kijimuna, Kyuso, Kurage no Hinotama, Sazae-Oni, Jakotsu Babaa, Shunobon, Tantanbo, Tenka,
Dodomeki, Dracula, Nuppeppo, Nopperabo, Fish-Man, Wind God, Futakuchi-Onna, Witch,
Momonjii, Yasha, Yuki-Onna, Raiju, Thunder God, Amanojaku, Tenome, Fukikeshi Babaa,
Rakshasa, Miage-Nyudo, Mystery Yokai, Buruburu, Kani-Bozu, Iyami, Kamanari, Kuro-Bozu,
Bat Cat, Gorgon, Shinigami, Daruma, Nobiagari, Funayurei, Belial, Poltergeist,
Makuragaeshi, Wanyudo, Itsumaden, Vampire Elite, Jami, Suiko, Two-Headed Mummy, Chi,
Numagozen, Frankenstein, Yuki-Nyudo, Gashadokuro, Gyuki, Nurarihyon, Omukade, Backbeard,
Backbeard, Kitaro, Medama Oyaji, Neko Musume, Nezumi Otoko, Sunakake Babaa, Konaki Jiji, Ittan Momen,
Nurikabe, Aburasumashi, Obakegarasu, Kasabake, Kawauso, Zashiki-Warashi, Yobuko, Rokurokubi""".replace("\n", " ").split(", ")
BLACK, WHITE = (0, 0, 0), (255, 255, 255)


def two(name):
    """a long name on two lines, split at the space or after the hyphen nearest its middle"""
    cuts = [i + (c == "-") for i, c in enumerate(name) if c in " -"]
    if len(name) < 9 or not cuts:
        return [name]
    i = min(cuts, key=lambda i: abs(i - len(name) / 2))
    return [name[:i].strip(), name[i:].strip()]


def plate(n):
    """the objects of most plates only cover their kanji: every plate takes the layout of spr193, a full 144 x 64 (144 tiles)"""
    def draw():
        s, full = Sprite(192 + n), Sprite(193)
        s.ncgr, s.px, s.cells = full.ncgr, np.zeros_like(full.px), full.cells
        p = s.cell(0)
        lines = two(PLATES[n])
        rect = (0, 0, 118, 64) if len(lines) > 1 else (0, 0, 144, 48)  # clear of the encyclopedia's seal, low on the right
        text(p, rect, lines, BRUSH, 44, BLACK, (180, 180, 180), 1, least=.62,
             lead=31 if len(lines) > 1 else None, smallest=20)
        s.ncer = entry("SPR_NCER.PAK", full.c)
        return s, [p]
    return draw


def cutin(spr, cells):
    """names that slide in: white rim round black brush letters"""
    def draw():
        s, out = Sprite(spr), []
        for cell, name in cells.items():
            p = s.cell(cell)
            clear(p, (0, 0, p.img.shape[1], p.img.shape[0]), ())
            lines = two(name)
            text(p, (9, 2, p.img.shape[1] - 18, p.img.shape[0] - 4), lines, BRUSH, 38, BLACK, WHITE, 2, least=.6,
                 lead=28 if len(lines) > 1 else None, smallest=18)  # as far in as the kanji: Sunakake's cell starts off screen
            out.append(p)
        return s, out
    return draw


def cells(spr, labels, paint):
    """paint(picture, label) for {cell or tuple of cells: label}"""
    def draw():
        s = Sprite(spr) if isinstance(spr, int) else spr
        todo = [(s.cell(k), label) for keys, label in labels.items() for k in (keys if isinstance(keys, tuple) else (keys,))]
        seen = set()
        for p, label in todo:
            tiles = tuple(int(at[0]) for _, _, at, _ in p.layers)
            if tiles not in seen:  # the other states are often the same tiles in another palette
                seen.add(tiles)
                paint(p, label)
        return s, [p for p, _ in todo]
    return draw


def button(p, label):
    """white, yellow or grey button of the file and bath menus: the ink is the button's own darkest colour"""
    h, w = p.img.shape[:2]
    ys, xs = np.nonzero(p.old[..., 3])
    x0, x1, y0, y1 = xs.min() + 4, xs.max() - 3, ys.min() + 4, ys.max() - 3
    box = (x0, y0, x1 - x0, y1 - y0)
    clear(p, box)
    text(p, (x0, y0 + ("," in label), x1 - x0, y1 - y0), label, "helvR12.bdf", 12, BLACK)  # a comma's tail lifts the line


def load_erase():
    """buttons 22-29 share all tiles but one 32 px piece, right of the middle: it moves to the middle and takes the word"""
    def draw():
        s = Sprite(23)
        s.move(range(22, 30), {-80: 16, -48: -80, 16: -16})
        rows = {tuple(range(a, a + 4)): t for a, t in (
            (30, "Yes, Save"), (34, "No, Don't Save"), (38, "Yes, Erase"), (42, "No, Don't Erase"), (46, "Erase the Last File"),
            (50, "Don't Erase It"), (64, "Yes, Go to Title"), (68, "No, Continue Game"), (22, "Load"), (26, "Erase"))}
        return cells(s, rows, button)()
    return draw


def place(p, label):
    """black on a coloured plate"""
    h, w = p.img.shape[:2]
    clear(p, (2, 1, w - 4, 26))
    text(p, (3, 3, w - 6, 22), label, NARROW, 15, BLACK, least=.8)


def travel(p, label):
    h, w = p.img.shape[:2]
    ys, xs = np.nonzero(p.old[..., 3])
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    lum = p.old[y0 + 3:y1 - 3, x0 + 3:x1 - 3, :3].astype(int).sum(2) / 3
    patch(p, (x0 + 3, y0 + 1, x1 - x0 - 6, y1 - y0 - 2), dark(np.percentile(lum, 75) * .8), 1)
    lines = two(label) if len(label) > 13 else [label]
    text(p, (x0 + 4, y0 + 3, x1 - x0 - 8, y1 - y0 - 6), lines, NARROW, 15 if len(lines) == 1 else 13, BLACK, least=.75,
         lead=12 if len(lines) > 1 else None, smallest=11)


def house(p, label):
    """the house menu: big white buttons with a picture on the left, small grey-green tabs"""
    h, w = p.img.shape[:2]
    if h > 32:
        clear(p, (50, 1, w - 51, h - 2), WHITE)
        low = 2 * any(c in "gpy" for t in label for c in t)  # a tail lifts the line
        text(p, (54, 2 + low, w - 60, h - 4), label, BRUSH, 34, BLACK, least=.7, lead=20 if len(label) == 2 else None, smallest=16)
    else:
        clear(p, (1, 1, w - 2, h - 2))
        text(p, (6, 1, w - 12, h - 2), label, BRUSH, 18, (20, 20, 20), least=.8)


def digit(colour, rim=None):
    def paint(p, label):
        h, w = p.img.shape[:2]
        clear(p, (0, 0, w, h), ())
        m = word(label, "helvB12.bdf", 12) if h > 8 else word(label, TINY, 8)
        a, b = ink_rows([m])
        x, y = (w - m.shape[1]) // 2, max(0, (h - b + a) // 2) - a
        if rim:
            blend(p.img, grow(np.pad(m, 1)), x - 1, y - 1, rim, True)
        blend(p.img, m, x, y, colour, True)
    return paint


def sort_key(p, label):
    clear(p, (23, 5, 42, 13))
    text(p, (23, 4, 43, 16), label, NARROW, 13, (16, 16, 16))


def balloons(spr, *words):
    """cell 4 is the same balloon without text"""
    def paint(p, label):
        p.img[:] = Sprite(spr).cell(4).old
        text(p, (2, 3, 28, 21), label, NARROW, 12, (8, 8, 8))
    return cells(spr, dict(zip((5, 6), words)), paint)


def area_map(p, label):
    clear(p, (17, 4, 29, 9))
    text(p, (17, 4, 29, 9), label, TINY, 8, (24, 24, 57), sharp=True, least=1)


def bar(p, label):
    """clear time bars"""
    clear(p, (6, 3, 180, 10))
    text(p, (6, 2, 184, 12), label, "helvB12.bdf", 12, WHITE)


def seal(p, label):
    """red stamp: the ring stays"""
    clear(p, (6, 6, 20, 20), ())
    text(p, (6, 6, 20, 20), label, FAT, 16, (222, 0, 0), sharp=True, least=.7)


def press(p, label):
    h, w = p.img.shape[:2]
    xs = np.flatnonzero(p.old[..., 3].any(0))
    mid = (xs[0] + xs[-1] + 1) // 2  # the line is centred on the screen, not in its cell
    half = min(mid, w - mid)
    clear(p, (0, 0, w, h), ())
    text(p, (mid - half, 0, 2 * half, h), label, BRUSH, 19, (246, 246, 246), BLACK, 2)


def picture(cls, *args, paint, keep_banks=False):
    def draw():
        p = cls(*args)
        if keep_banks:
            p.keep_banks = True
        paint(p)
        return p, [p]
    return draw


def narration(*lines):
    """opening and ending pages, white on black. The game fades them in line by line with one palette bank a line: line k has the
    rows of bank k, so the English has the same number of lines and stays in the same rows"""
    def paint(p):
        wide = p.old.shape[1] // 8
        banks = [max(p.map[r * wide + c] >> 12 for c in range(wide)) for r in range(24)]
        ends = [r * 8 for r in range(1, 24) if banks[r] != banks[r - 1]]
        assert len(ends) == len(lines), (ends, lines)
        step = ends[1] - ends[0]
        p.keep_banks = True
        p.img[:192] = (0, 0, 0, 255)  # not transparent: the backdrop behind it is grey
        for k in range(len(p.layers)):
            r = p.layers[k][0][0] // 8
            if banks[r] and p.layers[k][3] != banks[r] * 16:
                p.set_bank(k, banks[r])
        size = 21
        ink = [0, 256]
        while ink[1] - ink[0] > step or max(m.shape[1] for m in words) > 236:  # ink in the next line's rows shows before that line fades in
            size -= 1
            words = [word(t, SCRIPT, size) for t in lines]
            rows = np.flatnonzero(sum(m.max(1) for m in words) > 0)
            ink = rows[0], rows[-1] + 1
        x = (256 - max(m.shape[1] for m in words)) // 2
        for m, end in zip(words, ends):
            m = m[ink[0]:ink[1]]
            blend(p.img, m, x, end - (step + m.shape[0] + 1) // 2, WHITE)
    return paint


def controls_1(p):
    rects = [(84, 18, 90, 17), (82, 38, 140, 18), (28, 85, 62, 17), (20, 104, 75, 16), (126, 86, 88, 17), (122, 103, 116, 17)]
    for r in rects:
        melt(p, r, light(172), 2)
    for r, t, size in zip([(84, 18, 130, 18), (84, 38, 136, 18), (27, 85, 66, 17), (6, 103, 88, 17), (127, 85, 122, 17), (112, 103, 136, 17)],
                          ["Move Kitaro", "Press Down: crouch", "Hair Needles", "(left or right only)", "Remote-Control Geta",
                           "(fires in 5 directions)"], [16, 16, 14, 13, 14, 13]):
        text(p, r, t, FAT, size, WHITE, align="l" if size > 13 else "c", least=.8)


def controls_2(p):
    for r in [(28, 9, 62, 18), (4, 29, 110, 16), (150, 9, 47, 18), (150, 29, 88, 15), (148, 44, 100, 14), (73, 168, 178, 17)]:
        melt(p, r, light(172), 2)
    for r, t, size in [((30, 9, 60, 18), "Jump", 16), ((4, 29, 108, 16), "(can jump twice)", 13), ((146, 9, 52, 18), "Midair +", 14),
                       ((150, 28, 100, 16), "Parachute", 15), ((142, 44, 110, 14), "(press again to close)", 12),
                       ((76, 167, 176, 18), "Midair + Down (dive kick)", 15)]:
        text(p, r, t, FAT, size, WHITE, align="l" if size > 13 else "c", least=.8)


def contents(p):
    for r in ((20, 3, 216, 5),(14, 8, 230, 15), (30, 25, 60, 20)):  # between the corner ornaments
        clear(p, r, common(p, (100, 24, 100, 16)))
    text(p, (20, 3, 216, 16), "Yokai Encyclopedia: Contents", BRUSH, 17, (255, 238, 0), shadow=(74, 41, 0),
         least=.8)  # the L and R buttons lie over row 20 and below
    text(p, (30, 27, 54, 18), "Sort by", BRUSH, 15, BLACK, least=.8)


def cover(p):
    """the seal pressed into the cloud paper: a grey face with a dark upper and a light lower edge"""
    box = (61, 29, 136, 135)
    part = p.old[29:164, 61:197, 0].astype(float)
    for y, x0, x1, grey in ((27, 69, 77, 172), (28, 66, 186, 208), (164, 62, 190, 165), (165, 62, 76, 170),
                            (166, 62, 76, 170), (167, 62, 76, 172)):  # strokes ran into the frame
        p.img[y, x0:x1, :3] = grey
    flat = np.asarray(Image.fromarray(np.uint8(part)).resize((8, 8), Image.BOX).resize((136, 135), Image.BICUBIC), float)
    face = np.clip(flat * .35 + 206 * .65, 190, 218)
    p.img[29:164, 61:197, :3] =(face + np.random.RandomState(1).randint(-2, 3, face.shape)).round()[..., None]
    for dx, dy, c in ((-1, -1, (168, 168, 168)), (1, 1, (236, 236, 236)), (0, 0, (186, 186, 186))):  # the entries' text lies over it
        text(p, (box[0] + 6 + dx, box[1] + 5 + dy, 124, 124), ["YOKAI", "ENCYCLO-", "PEDIA"], FAT, 38, c, least=.7)


def gate(p):
    """the arch over Yokai Alley: letters follow its curve"""
    melt(p, (88, 35, 98, 18), dark(214), 1, 200)
    for x in range(88, 186):  # only the white band is wiped, and it is curved too
        drop = round(((x - 134) / 46) ** 2 * 4)
        p.img[35:36 + drop, x], p.img[50 + drop:53, x] = p.old[35:36 + drop, x], p.old[50 + drop:53, x]
    t, x = "YOKAI ALLEY", 91
    for c in t:
        if c != " ":
            m = word(c, SANS, 12)
            blend(p.img, m, x, 35 + round(((x - 134) / 46) ** 2 * 4), (57, 65, 131))
            x += m.shape[1] + 1
        else:
            x += 6


def subtitle(p):
    """Yokai Daigekisen, in the colours of the Japanese: violet to pink, white rim, black outline, violet shadow"""
    p.img[60:150] = 0  # one line: "press any button" blinks at y 142-164
    lines, size, y = ["Yokai Daigekisen"], 37, 78
    ramp = [(148, 57, 255), (131, 41, 230), (115, 24, 197), (156, 32, 180), (180, 41, 172), (205, 49, 164), (222, 57, 156),
            (230, 98, 156), (246, 164, 172), (255, 180, 180)]
    for t in lines:
        squeeze = min(1.0, 246 / word(t, BRUSH, size, 4).shape[1])
        rim, black, face = (word(t, BRUSH, size, s, squeeze) for s in (1.5, 4, 0))
        x = (256 - black.shape[1]) // 2
        top, bottom = ink_rows([face])
        shade = np.array([ramp[min(9, max(0, int((r - top) / (bottom - top) * 10)))] for r in range(face.shape[0])], float)
        blend(p.img, black, x + 2, y + 2, (65, 0, 131))
        blend(p.img, black, x, y, BLACK)
        blend(p.img, rim, x + (black.shape[1] - rim.shape[1]) // 2, y + 2, (238, 238, 238))
        blend(p.img, face, x + (black.shape[1] - face.shape[1]) // 2, y + 4, shade[:, None].repeat(face.shape[1], 1))
        y += 34
    p.img[168:192] = 0
    text(p, (2, 170, 252, 20), RIGHTS + "  © 2008 NBGI", NARROW, 12, WHITE, BLACK, 1, least=.8)


RIGHTS = "© Mizuki Pro, Fuji TV, Toei Animation"


def rights(p):
    clear(p, (6, 66, 244, 58), WHITE)
    text(p, (4, 70, 248, 26), RIGHTS, NARROW, 16, WHITE, BLACK, 2, least=.8)
    text(p, (4, 94, 248, 26), "© 2008 NBGI", NARROW, 16, WHITE, BLACK, 2)


def banner(second):
    """victory: red brush letters over the whole screen"""
    def paint(p):
        p.img[:192] = 0
        for t, y in (("Kitaro", 0), (second, 92)):
            text(p, (4, y + 4, 250, 96), t, BRUSH, 96, (106, 0, 0), least=.6, smallest=40)
            text(p, (1, y + 1, 250, 96), t, BRUSH, 96, (238, 0, 8), least=.6, smallest=40)
    return paint


def bath(label, glow, rects, mask):
    def paint(p):
        for r in rects:
            spread_in(p, r, mask, 1)
        text(p, (4, 122, 248, 64), label, FAT, 64, WHITE, glow, 4, least=.7)
    return paint


def sign(rect, lines, name, size, colour, is_text, spread=1, box=None, **how):
    """one text of a stage: the paper is patched in rect, the English goes into box (default: rect)"""
    def paint(p):
        patch(p, rect, is_text, spread)
        text(p, box or rect, lines, name, size, colour, **how)
    return rect, box or rect, paint


def banner_wash():
    """洗い張り (kimono washing) on the hanging banner by Momen's: dark strokes on nothing, the cloth is in stage 16"""
    rect = (240, 127, 8, 37)

    def paint(p):
        clear(p, rect, ())
        text(p, rect, list("WASH"), TINY, 8, (49, 74, 115), lead=9, sharp=True, least=1)
    return rect, rect, paint


def stage(n, *signs, name="STGDATA.PAK"):
    def paint(p):
        for _, _, f in signs:
            f(p)
    return picture(Stage, n, [r for a, b, _ in signs for r in (a, b)], name, paint=paint)


def road(x, y, night=False):
    return sign((x, y, 88, 19), "Kumo Island Coast", NARROW, 13, (49, 49, 49), dark(140 if night else 150),box=(x, y - 1, 83, 20), least=.7)


def shop(night):
    """souvenir shop on Kumo Island (kumo = spider)"""
    return sign((459, 538, 105, 19), "Kumo's Gift Shop", NARROW, 14, (49, 49, 49), dark(120 if night else 165), least=.8)


def flags(night):
    white = light(120 if night else 125)
    ink = (222, 213, 246) if night else (246, 213, 222)
    return [sign(r, list(t), TINY, 8, ink, white, 0, lead=7 if len(t) == 4 else 6, sharp=True, least=1)
            for r, t in (((381, 621, 12, 31), "FISH"), ((445, 614, 12, 31), "SHELL"), ((568, 614, 12, 31), "SHELL"), ((633, 621, 12, 31), "FISH"))]


def expo(green):
    return sign((136, 645, 96, 21), "Haunted World Expo", NARROW, 14, (74, 32, 32), lambda q: q[..., 1] < green, 0,
                box=(139, 645, 90, 21), least=.72)


PICTURES = {f"spr{192 + n}": plate(n) for n in range(len(PLATES))}
PICTURES |= {
    "spr005": cells(5, {(0, 1): "GeGeGe Forest", (2, 3): "Downtown", (4, 5): "Kumo Island", (6, 7): "Warehouse District",
                        (8, 9): "Amusement Park"}, place),
    "spr018": cells(18, {0: "Go Out", 1: "Go Out", 2: "Save", 3: "Save", 4: ["Yokai", "Encyclopedia"], 5: "View Encyclopedia",
                         6: "Power Up", 7: "Teacup Bath", 8: "Quit Game", 9: "Quit Game"}, house),
    "spr019": cells(19, {tuple(range(312 + 4 * i, 316 + 4 * i)): t for i, t in enumerate(PLACES)}, travel),
    "spr020": cells(20, {(24, 25, 26, 27): "OK!", (28, 29, 30, 31): "Quit", (32, 33, 34, 35): "Mix", (36, 37, 38, 39): "Don't Mix"}, button),
    "spr023": load_erase(),
    "spr057": cutin(57, {19: "Kitaro", 33: "Medama Oyaji"}),
    "spr058": cutin(58, {19: "Neko Musume"}),
    "spr059": cutin(59, {19: "Nezumi Otoko"}),
    "spr060": cutin(60, {19: "Konaki Jiji", 33: "Ittan Momen"}),
    "spr061": cutin(61, {19: "Nurikabe"}),
    "spr062": cutin(62, {19: "Sunakake Babaa"}),
    "spr004": cells(4, {13 + i: str(i) for i in range(10)}, digit((255, 255, 255), (49, 74, 164))),
    "spr010": cells(10, {(4, 5): "Number", (6, 7): "Name"} | {k + i: str((i + 1) % 10) for k in (29, 39) for i in range(10)},
                    lambda p, t: (digit((123, 98, 156)) if len(t) == 1 else sort_key)(p, t)),
    "spr028": cells(28, {0: "This Time"}, bar),
    "spr029": cells(29, {0: "Best Time"}, bar),
    "spr045": cells(45, {(1, 2): "AREA", (3, 4): "LINKS"}, area_map),  # "map" does not fit in 29 px; both open a map
    "spr289": cells(289, {0: "OK"}, seal),  # on entries whose finds are complete
    "spr545": cells(545, {1: "Press any button!"}, press),
    "spr379": balloons(379, "Yes,", "Daddy!"),
    "spr380": balloons(380, "Yes,", "Pops!"),
    "bg004": picture(Background, 4, paint=controls_1),
    "bg005": picture(Background, 5, paint=controls_2),
    "bg006": picture(Background, 6, paint=contents),
    "bg019": picture(Background, 19, paint=gate),
    "bg029": picture(Background, 29, paint=narration("Hello there, all you humans.", "I'm GeGeGe no Kitaro.")),
    "bg030": picture(Background, 30, paint=narration(
        "The yokai world is no different", "from the human world. Not all", "yokai get along with each other.")),
    "bg031": picture(Background, 31, paint=narration(
        "This is the story of a", "terrible incident, caused", "by one yokai's scheme.", "Oh, but please don't think it has",
        "nothing to do with you humans.")),
    "bg032": picture(Background, 32, paint=narration("This time around, you'll be", "fighting alongside me, too...")),
    "bg036": picture(Background, 36, paint=rights),
    "bg047": picture(Background, 47, paint=narration(
        "Hello there, all you humans.", "I'm GeGeGe no Kitaro.", "It seems the yokai world", "is at peace once again.")),
    "bg048": picture(Background, 48, paint=narration("First of all, I really must", "thank you, my human friend.")),
    "bg049": picture(Background, 49, paint=narration(
        "But you know, there's more to", "the yokai world than the part", "that humans can see...")),
    "bg050": picture(Background, 50, paint=narration(
        "Yes... In a world you don't know,", "there are also those who are", "plotting no good...")),
    "bg056": picture(Background, 56, paint=cover),
    "bg084": picture(Background, 84, paint=banner("Wins!")),
    "bg085": picture(Background, 85, paint=banner("Bravo!")),
    "bg086": picture(Background, 86, paint=subtitle),
    "oya004": picture(Stage, 4, [(0, 112, 256, 80)], "OYAJIBATH.PAK", paint=bath(
        "Success!", (246, 164, 172), [(8, 122, 240, 64)], lambda q: (q[..., 0] > 235) & (q[..., 2] > q[..., 1] - 3))),
    "oya006": picture(Stage, 6, [(0, 112, 256, 80)], "OYAJIBATH.PAK", paint=bath(  # all but Kitaro's father's pink body
        "Failure...", (123, 90, 123), [(8, 118, 223, 74), (231, 134, 20, 58)],
        lambda q: ~((q[..., 0] > 235) & (q[..., 1] > 165) & (q[..., 1] < 225)))),
    "stg016": stage(16, sign((89, 107, 94, 26), "Momen's", BRUSH, 22, (16, 8, 8), dark(50), least=.8)),
    "stg018": stage(
        18, sign((88, 107, 100, 25), "Momen's", BRUSH, 22, (16, 8, 8), dark(50), least=.8),
        sign((161, 150, 46, 40), "Momen's", BRUSH, 13, (205, 205, 230), light(125), box=(163, 160, 41, 22), least=.7),
        sign((351, 88, 66, 32), "Sumashi's", BRUSH, 18, (41, 32, 32), dark(95), least=.7),
        sign((365, 151, 21, 14), "SAKE", TINY, 8, (213, 222, 238), light(120), sharp=True, least=1),
        sign((456, 152, 16, 13), "OIL", TINY, 8, (24, 8, 8), dark(50), sharp=True, least=1),
        sign((443, 172, 17, 16), "MISO", TINY, 8, (32, 24, 16), dark(75), sharp=True, least=1),
        sign((467, 172, 17, 16), "MISO", TINY, 8, (32, 24, 16), dark(75), sharp=True, least=1),
        banner_wash(),
        sign((654, 114, 22, 64), ["TOP", "100", "KINDS", "OF", "SAND"], TINY, 8, (205, 213, 230), light(125), box=(652, 114, 25, 64), lead=9, sharp=True, least=1),
        sign((688, 165, 16, 32), "SAND", TINY, 8, (205, 213, 238), light(125), box=(684, 174, 23, 12), sharp=True, least=1),
        sign((920, 165, 16, 32), "SAND", TINY, 8, (205, 213, 238), light(125), box=(916, 174, 23, 12), sharp=True, least=1)),
    "stg164": stage(164, road(186, 874)),
    "stg194": stage(194, road(170, 946)),
    "stg224": stage(224, road(610, 874, True)),
    "stg254": stage(254, road(266, 690, True)),
    "stg200": stage(200, shop(False)),
    "stg260": stage(260, shop(True)),
    "stg202": stage(202, shop(False), *flags(False)),
    "stg262": stage(262, shop(True), *flags(True)),
    "stg392": stage(392, expo(140)),
    "stg458": stage(458, expo(110)),
}


def draw(names=()):
    """{name: (pictures drawn, entries changed)}"""
    out = {}
    for name, f in PICTURES.items():
        if not names or name in names:
            try:
                whole, pics = f()
                for p in pics:
                    p.put()
                for p in pics:
                    p.check()
            except (AssertionError, ValueError) as e:
                raise SystemExit(f"{name}: {e}") from e
            out[name] = pics, whole.edits()
    return out


def edits():
    """build.build() edits. An archive entry two pictures change would lose one of them: refused"""
    known = {e["en"] for e in json.loads((pak.ROOT / "script/msg03.json").read_text(encoding="utf-8"))["entries"]}
    assert set(PLATES) <= known, f"name plates not spelled as MSG 3: {set(PLATES) - known}"
    out = {}
    with ProcessPoolExecutor(4) as pool:
        for name, new in zip(PICTURES, pool.map(one, PICTURES, chunksize=8)):
            for (archive, i), b in new.items():
                assert i not in out.setdefault(archive, {}), (name, archive, i)
                out[archive][i] = b
    return out


def one(name):
    return draw([name])[name][1]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=pak.ROOT / "work/gfx/out")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for name, (pics, _) in draw(a.names).items():
        for side in ("jp", "en"):
            nitro.atlas([Image.fromarray(p.old if side == "jp" else p.shown()) for p in pics]).save(a.out / f"{name}.{side}.png")
    print(f"{len(PICTURES if not a.names else a.names)} pictures in {a.out}")
