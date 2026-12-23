"""The code and font changes the English text needs. build.py applies them as soon as script/ holds any English.

Why each patch is there: docs/re/text.md, "Engine patches". Every write checks the instruction it replaces.
"""
import struct
import sys
from functools import lru_cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import font
import pak
import script_dis
from charset import CHARS, CODE, LATIN

BASE = 0x02000000
NOP = 0xE1A00000
MAX_CODES = 0x400  # longest string with its terminator: the copy limit below and the dialogue buffer


def _b(at, to):
    return 0xEA000000 | (to - at - 8 >> 2) & 0xFFFFFF


PATCHES = [  # address, original word, new word
    # proportional text everywhere: the "fixed advance" flag test never matches
    *[(a, 0xE3100002, 0xE3100000) for a in (0x02034C90, 0x02034CEC, 0x02034DD0, 0x02034E2C, 0x020350AC)],
    # strings of up to MAX_CODES codes instead of 0x101 (copy with the variables filled in) and 0x200 (dialogue buffer)
    (0x020355F8, 0x00000101, MAX_CODES),
    (0x02043E28, 0xE3A01B01, 0xE3A01B02),
    # encyclopedia text shows one line more per meeting: look for the line ends in 512 codes, not in 60
    (0x0202F244, 0xE35C003C, 0xE35C0C02),
    # encyclopedia list: the description is copied to the stack: room for 320 codes instead of 64
    (0x02031134, 0xE24DD0B8, 0xE24DDFAE),
    (0x020312F4, 0xE28DD0B8, 0xE28DDFAE),
    (0x02031300, 0xE28DD0B8, 0xE28DDFAE),
    # home of a yokai, list and page: draw the string itself, without the copy to 16 codes and the added 出身 ("from")
    (0x0203121C, 0xE28D1018, 0xE58D0010),
    (0x02031220, 0xEB0010CF, _b(0x02031220, 0x0203123C)),
    (0x0203125C, 0xE58D0010, NOP),
    (0x0202E8C4, 0xE28D1018, 0xE1A01000),
    (0x0202E8C8, 0xEB001B25, _b(0x0202E8C8, 0x0202E8E8)),
    # encyclopedia list: numbers in digits (001:), not in kanji
    (0x0203100C, 0xE3A03007, 0xE3A0300F),
    # and the dashes for a yokai not met yet end after 9: they have no end code, the box cut them after 10 fixed 16 px cells
    (0x020829AC, 0x00180018, 0xFFFF0018),
    # and centred in their box: digits are narrower than kanji and began under the flames at the left edge
    (0x0203102C, 0xE3A00002, 0xE3A00006),
]


def patch_arm9(arm9):
    out = bytearray(arm9)
    for at, old, new in PATCHES:
        assert struct.unpack_from("<I", out, at - BASE)[0] == old, hex(at)
        struct.pack_into("<I", out, at - BASE, new)
    return bytes(out)


@lru_cache
def bdf(name):
    """{character: (advance, x of the bitmap, top row above the baseline, [row of 0/1])}"""
    out, g = {}, {}
    for line in (pak.ROOT / "fonts" / name).read_text(encoding="latin-1").splitlines():
        key, _, val = line.partition(" ")
        if key == "BITMAP":
            g["rows"] = []
        elif key == "ENDCHAR":
            w, h, x, y = map(int, g["BBX"].split())
            out[chr(max(int(g["ENCODING"]), 0))] = (int(g["DWIDTH"].split()[0]), x, y + h, [
                [int(r, 16) >> (len(r) * 4 - 1 - i) & 1 for i in range(w)] for r in g["rows"]])
            g = {}
        elif "rows" in g:
            g["rows"].append(line.strip())
        else:
            g[key] = val
    return out


BASELINE = 13  # rows 0-12 above it, 3 below


def letter(c, outline):
    """(advance, 16 x 16 rows) of a Latin character: value 5 (the darkest or brightest of its palette), or 1 with an outline of 2"""
    adv, x, top, rows = bdf("helvB12.bdf" if outline else "helvR12.bdf")[c]
    edge = 1 if outline else 0
    x = max(x, 0) + edge
    ink = {(x + i, BASELINE - top + y) for y, r in enumerate(rows) for i, b in enumerate(r) if b}
    out = [[0] * 16 for _ in range(16)]
    if outline:
        for px, py in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= py + dy < 16:
                        out[py + dy][px + dx] = 2
    for px, py in ink:
        out[py][px] = 1 if outline else 5
    right = max((px for px, _ in ink), default=0) + edge
    return max(adv + edge, right + (1 if outline else 2)), out  # f and a few others would touch the next letter


def fit(rows):
    """(advance, rows) of a game glyph moved to the left edge: the cells hold them centred"""
    cols = [i for r in rows for i, p in enumerate(r) if p]
    if not cols:
        return 8, rows
    a, b = min(cols), max(cols) + 1
    return min(b - a + 1, 16), [r[a:] + [0] * a for r in rows]


@lru_cache
def glyphs(entry):
    """[(advance, rows)] of font.pak entry 1, 7 or 9 as the English build has it; LATIN's own cells are added at the end"""
    game = font.parse(pak.blobs(pak.load()[0]["font.pak"])[entry][0])[2]
    out = [fit(rows) for _, rows in game]
    out += [None] * (max(LATIN.values()) + 1 - len(out))
    for c, cell in LATIN.items():
        out[cell] = letter(c, entry == 7)
    return out


# Tutorial boards (MSG 22): string = x, y, width in tiles, lines of 16 px. The room its pictures leave free, read off the
# Japanese boards (scenes board00-25)
BOARDS = {0: (2, 2, 28, 6), 1: (2, 2, 28, 5), 2: (2, 2, 28, 5), 3: (2, 2, 28, 3), 4: (2, 2, 28, 3), 5: (2, 2, 28, 5),
          6: (2, 2, 28, 4), 7: (2, 2, 28, 4), 8: (2, 2, 15, 9), 9: (2, 2, 28, 4), 10: (2, 2, 11, 9), 11: (2, 2, 28, 6),
          12: (2, 2, 28, 5), 13: (2, 2, 28, 6), 14: (2, 2, 28, 6), 15: (2, 2, 15, 9), 16: (2, 2, 28, 3), 17: (2, 2, 28, 5),
          18: (2, 2, 16, 9), 19: (2, 2, 28, 4), 20: (2, 2, 28, 7), 21: (2, 2, 28, 6), 22: (15, 2, 15, 7), 23: (2, 2, 28, 4),
          24: (2, 2, 15, 9), 25: (2, 1, 28, 4)}


def centred(script):
    """a script with every text it draws from MSG 20 (credits) and 22 (boards) centred, the Japanese pads some with spaces;
    boards in their box of BOARDS"""
    out, entry = bytearray(script), None
    for off, op, a in script_dis.parse(script):
        if op == 0x74:
            entry = a[2]
        elif op == 0x76 and entry in (20, 22):
            struct.pack_into("<I", out, off + 4 + 4 * 5, 6)  # flags: 2 = fixed advance (off, see above), 4 = centre
            if entry == 22:
                struct.pack_into("<3I", out, off + 4, *BOARDS[a[4]][:3])
    return bytes(out)


def edits():
    """build.build() edits: the three 16 px fonts, and the scripts that draw credits and boards"""
    scripts = {i: (b, centred(b)) for i, (b, _, _) in enumerate(pak.blobs(pak.load()[0]["SCRIPT_DATA.PAK"]))}
    return {"font.pak": {i: font.build(16, 16, glyphs(i)) for i in (1, 7, 9)},
            "SCRIPT_DATA.PAK": {i: new for i, (old, new) in scripts.items() if new != old}}


def width(text, entry=1):
    """pixels of a line without control codes"""
    return sum(glyphs(entry)[CODE[c]][0] for c in text)


assert len(CHARS) == 716
