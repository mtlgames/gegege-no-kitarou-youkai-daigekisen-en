"""script/ against the original dump: round trip of every string, and no text outside the ranges it covers."""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import extract
import msg
import pak
from charset import CODE

pytestmark = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")


@pytest.fixture(scope="module")
def rom():
    return pak.load()


@pytest.fixture(scope="module")
def japanese():
    """script/ as extracted: no English, no speakers"""
    docs = extract.load()
    for d in docs.values():
        for e in d["entries"]:
            e["en"] = ""
            e.pop("speaker", None)
    return docs


def test_script_is_the_dump(rom, japanese):
    assert japanese == extract.extract(rom[0], rom[1].iconBanner)


def test_roundtrip(rom, japanese):
    entries = [b for b, _, _ in pak.blobs(rom[0]["MSG.PAK"])]
    built = extract.edits(japanese)["MSG.PAK"]
    assert [built[i] for i in range(len(entries))] == entries and len(built) == len(entries)
    assert extract.set_title(rom[1].iconBanner, japanese) == rom[1].iconBanner
    assert build.build(extract.edits(japanese), japanese) == pak.ROM.read_bytes()


def test_english_goes_in(rom, japanese):
    docs = extract.extract(rom[0], rom[1].iconBanner)
    docs["msg14.json"]["entries"][33]["en"] = "Kitaro!{n}Wait for me!"
    docs["banner.json"]["entries"][0]["en"] = "GeGeGe no Kitaro"
    before, after = (msg.strings(extract.edits(d)["MSG.PAK"][14]) for d in (japanese, docs))
    assert msg.decode(after[33]).replace("　", " ") == "Kitaro!{n}Wait for me!{end}"  # one blank cell for both spaces
    assert before[:33] + before[34:] == after[:33] + after[34:]
    title = extract.set_title(rom[1].iconBanner, docs)
    assert title[0x340:0x440].decode("utf-16-le").rstrip("\0") == "GeGeGe no Kitaro"


def words(docs):
    """Japanese runs of 3 or more characters in the script"""
    return {w for d in docs.values() for e in d["entries"] for w in re.findall(r"[ぁ-んァ-ヶー一-鿿]{3,}", e["jp"])}


def cell8(w):
    return bytes(CODE[c] for c in w)


ENCODINGS = {"cells": lambda w: msg.encode(w), "cells, one byte": cell8, "Shift-JIS": lambda w: w.encode("cp932"),
             "UTF-16": lambda w: w.encode("utf-16-le"), "EUC": lambda w: w.encode("euc_jp"), "UTF-8": lambda w: w.encode()}


def patterns(ws):
    """{bytes: (encoding, word)}; words of one repeated character are left out: pixel data is full of them"""
    out = {}
    for name, enc in ENCODINGS.items():
        for w in ws:
            try:
                p = enc(w)
            except (KeyError, ValueError):
                continue
            # shortcut: 1-byte cells under 6 letters turn up in pixels by chance, look at them if a screen stays Japanese
            if len(set(w)) > 2 and len(p) >= 6:
                out[p] = name, w
    return out


def find(data, pats, heads):
    """[(offset, encoding, word)]: every pattern in data, found by its first 4 bytes"""
    a = np.frombuffer(bytes(data) + b"\0" * 3, np.uint8).astype(np.uint32)
    at = a[:-3] | a[1:-2] << 8 | a[2:-1] << 16 | a[3:] << 24
    hits = np.flatnonzero(np.isin(at, np.fromiter(heads, np.uint32, len(heads))))
    return [(int(o), *pats[p]) for o in hits for p in heads[int(at[o])] if data[o:o + len(p)] == p]


def test_no_text_outside_the_script(rom, japanese):
    """No word of the script occurs anywhere else in the ROM, in any likely encoding."""
    paks, nds = rom
    pats = patterns(words(japanese))
    heads = {}
    for p in pats:
        heads.setdefault(int.from_bytes(p[:4], "little"), []).append(p)
    # the scan itself works: in MSG.PAK it finds every word that comes from there
    found = {w for _, enc, w in find(paks["MSG.PAK"], pats, heads) if enc == "cells"}
    in_msg = words({n: d for n, d in japanese.items() if n != "banner.json"})
    assert {w for enc, w in pats.values() if enc == "cells" and w in in_msg} <= found and len(found) > 1000
    blocks = {"arm9": nds.arm9, "arm7": nds.arm7, "sound": nds.getFileByName("sound_kitaro.sdat")}
    for name, data in paks.items():
        if name != "MSG.PAK":
            for i, (b, _, plain) in enumerate(pak.blobs(data)):
                blocks[f"{name}/{i}"] = b if plain else pak.unlz(b)
    assert {b: h for b, d in blocks.items() if (h := find(d, pats, heads))} == {}
