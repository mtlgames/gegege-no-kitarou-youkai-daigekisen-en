"""Fonts, code patches and line breaks of the English build (tools/engine.py, layout.py, marker.py)."""
import string
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import engine
import extract
import font
import layout
import marker
import msg
import pak
import tour
from charset import CHARS, CODE, LATIN

pytestmark = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")


@pytest.fixture(scope="module")
def rom():
    return pak.load()


def test_font_roundtrip(rom):
    for i in (1, 3, 5, 7, 9):
        data = pak.blobs(rom[0]["font.pak"])[i][0]
        assert font.build(*font.parse(data)) == data


def test_every_ascii_character_has_a_glyph():
    for entry in (1, 7, 9):
        g = engine.glyphs(entry)
        assert len(g) == max(LATIN.values()) + 1 > len(CHARS)
        for c in string.printable[:94] + "é—":
            adv, rows = g[CODE[c]]
            ink = [i for r in rows for i, p in enumerate(r) if p]
            assert ink and max(ink) < adv <= 16, (entry, c, adv)  # no letter touches the next one
        assert len({str(g[CODE[c]][1]) for c in string.printable[:94]}) == 94 - (entry != 7)  # Helvetica's I and l: one bar
        assert not any(map(any, g[0][1])) and 3 <= g[0][0] <= 5  # the space


def test_patches_change_their_words_only(rom):
    old, new = bytes(rom[1].arm9), engine.patch_arm9(rom[1].arm9)
    words = {engine.BASE + o for o in range(0, len(old) - 3, 4) if old[o:o + 4] != new[o:o + 4]}
    assert len(old) == len(new) and words == {a for a, _, _ in engine.PATCHES}


def test_the_dashes_of_an_unknown_yokai_end(rom):
    """the one string in ARM9: nine dashes and an end code (it had none: garbage behind it in proportional text)"""
    arm9, dash = engine.patch_arm9(rom[1].arm9), 0x18
    assert struct.unpack_from("<10H", arm9, 0x0208299C - engine.BASE) == (*[dash] * 9, 0xFFFF)


def test_line_breaks():
    assert layout.fit("05:000", "Hey!{p}Ho{n}ho") == "Hey!{n}{n}Ho{n}ho"
    assert layout.fit("05:000", "a{n}b{n}c{p}d") == "a{n}b{n}c{n}{n}d"
    long = layout.fit("05:000", "word " * 40 + "end").split("{n}")
    assert len(long) > 3 and all(layout.width(x) <= 240 and x == x.strip() for x in long)
    assert " ".join(long) == "word " * 40 + "end"
    for bad in ("W" * 40, "a{n}b{n}c{n}d{n}e", "a{p}b"):
        with pytest.raises(AssertionError):
            layout.fit("01:003", bad)


def test_wrap_is_even_and_keeps_names_whole(monkeypatch):
    script = batches.index()
    # greedy breaks left "District!" alone on a second page, "foe." on a last line, and cut "Hair / Needles"
    ids = "10:036", "01:028", "01:041"
    assert [batches.wrap_problems(script[i], script[i]["en"]) for i in ids] == [[], [], []]

    def greedy(par, px):
        lines = [""]
        for word in par.split(" "):
            new = f"{lines[-1]} {word}".strip()
            lines[-1:] = [new] if layout.width(new) <= px else [lines[-1], word]
        return lines

    for e in script.values():
        if e["en"] and e["id"] != "banner" and layout.BOX[layout.group(e["id"])][2]:
            px = layout.BOX[layout.group(e["id"])][0]
            for par in e["en"].replace("{p}", "{n}").split("{n}"):
                assert len(layout.wrap(par, px)) == len(greedy(par, px)), e["id"]
    monkeypatch.setattr(layout, "wrap", greedy)  # the lint must see the lines as drawn
    full = "m" * (240 // layout.width("m"))  # one word as wide as the box
    part = "m" * ((240 - layout.width(" Warehouse")) // layout.width("m"))
    assert batches.wrap_problems({"id": "10:036"}, f"{full} {part} Warehouse District!") == [
        "name cut in two: Warehouse District", "page with one word: 'District!'"]
    assert batches.wrap_problems({"id": "01:028"}, f"{full} foe.") == ["stub last line 'foe.'"]
    assert batches.wrap_problems({"id": "10:036"}, f"{full}{{p}}District!") == []  # the author's own page


def test_pages():
    assert tour.pages("a{n}b{n}c") == [["a", "b"], ["c", ""]]
    assert tour.pages("a{n}{n}{n}{n}b") == [["a", ""], ["b", ""]]


def test_marker_fits_every_box():
    docs = marker.fill(extract.load())
    left = [e["id"] for n, d in docs.items() if n.startswith("msg") for e in d["entries"] if e["jp"] and not e["en"]]
    assert left == ["21:000", "21:001", "21:002"]
    built = extract.edits(docs)["MSG.PAK"]
    lengths = [len(s) // 2 for b in built.values() for s in msg.strings(b)]
    assert 900 < max(lengths) <= engine.MAX_CODES
    assert built[17] == built[3]  # the sort key of the encyclopedia


def test_boxes_table_is_what_layout_uses():
    rows = [r.split("\t") for r in (pak.ROOT / "docs/boxes.tsv").read_text(encoding="utf-8").splitlines() if r[:1] != "#"]
    assert {r[0]: int(r[2]) for r in rows} == {g: b[0] for g, b in layout.BOX.items() if g != "debug"}
    assert {r[0] for r in rows} == tour.SHOTS.keys()


def test_every_line_nobody_says_is_listed():
    lines = [e for n, d in extract.load().items() if n[3:5].isdigit() and int(n[3:5]) in layout.TALK for e in d["entries"]]
    silent = {e["id"] for e in lines if e["jp"] and "cue" not in e}
    skip = layout.unshown()
    assert silent == {e["id"] for e in lines if e["jp"] and {e["id"], e["id"][:2]} & skip}
