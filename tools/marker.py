"""Marker text for `build.py --marker`: every string becomes its id plus filler that fills its box to the last pixel.

Talks get 2.2 times the codes of the Japanese (a stress test for buffers). Left out: MSG 21 (digits only) and 17 (the
sort key: gets the text of 3).
"""
import re
from itertools import cycle

import layout

WORDS = "The quick brown fox jumps over the lazy dog while Wally Quimby mixes 6 jugs of vodka, 8 pizzas & \"hot\" tea!".split()
# every printable character plus double spaces; goes into 05:000, the first talk (scene ch1)
TORTURE = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ{n}abcdefghijklmnopqrstuvwxyz{p}0123456789 .,!?:;'\"-—()[]<>{n}/%&#$*+=@_^~… é I'll "
           "can't{p}Two  spaces  here.   Three.{n}♥ ♪ ★ → ← ↑ ↓ 『 』 ・{p}")


def full(start, px):
    """start plus words and then single letters, as wide as fits in px"""
    line, words = start, cycle(WORDS)
    while layout.width(new := f"{line} {next(words)}".strip()) <= px:
        line = new
    for c in " Wmao1il.":
        while layout.width(line + c) <= px and not (c == " " and line.endswith(" ")):
            line += c
    return line


def text(sid, jp):
    g = layout.group(sid)
    px, rows, _ = layout.box(sid)
    names = "".join(re.findall(r"\{v\d\}", jp))
    tag = f"[{sid}]{names}"
    if g != "talk":
        n = min(jp.rstrip("　").count("{n}") + 1, rows) if g not in ("board", "book_text") else rows
        return "{n}".join(full(tag if i == 0 else f"{i + 1}", px) for i in range(n))
    codes = len(re.sub(r"\{\w+\}", "x", jp))
    size = 950 if codes > 240 else 2.2 * codes  # the longest string of the game goes up to the limit of engine.py
    lines, k = [full(tag, px)], 1
    while len(lines) < 2 or sum(map(len, lines)) + len(lines) < size:
        k += 1
        lines.append(full(f"{k}", px))
    return (TORTURE if sid == "05:000" else "") + "{n}".join(lines)


def fill(docs):
    jp = {e["id"]: e["jp"] for d in docs.values() for e in d["entries"]}
    for name, d in docs.items():
        for e in d["entries"]:
            if name.startswith("msg") and name != "msg21.json" and e["jp"]:
                sid = e["id"].replace("17:", "03:")
                e["en"] = text(sid, jp[sid])
    return docs
