"""layout.py [OUT.tsv]  -- the box of every string, and the line breaks of the English. As a program: list every string with
its box (id, group, jp, en as drawn) for boxes.py, default work/text.tsv.

In script/ an `en` holds only the breaks that mean something: {n} = new line, {p} = new page (talk only). fit() adds the
breaks the box needs; the game itself breaks lines in the middle of a word. Sizes: docs/boxes.tsv, measured in the game.
"""
import re
import sys
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import engine

# group: (line width in px, lines, breaks lines by itself). Every width is ink that shows: frames and buttons are clear of it
BOX = {
    "area": (184, 1, False),
    "pause": (208, 3, False),
    "book_text": (240, 4, True),
    "book_home": (120, 1, False),
    "book_name": (160, 1, False),
    "talk": (240, 2, True),
    "drink": (128, 1, False),
    "ask": (240, 1, False),
    "file": (192, 3, True),
    "notice": (240, 1, False),
    "credits": (256, 12, False),
    "time": (64, 1, False),
    "board": (224, 10, True),
    "debug": (256, 12, False),
}
TALK = {*range(5, 15), 15, 16}


def group(sid):
    m, n = map(int, sid.split(":"))
    if m == 0:
        return "book_name" if n == 20 else "pause" if n >= 16 else "area"
    if m == 18:
        return "ask" if 20 <= n <= 22 else "drink"
    if m == 19:
        return "notice" if n in (27, 28, 34) else "file"
    return "talk" if m in TALK else {1: "book_text", 2: "book_home", 3: "book_name", 17: "book_name", 4: "debug",
                                      20: "credits", 21: "time", 22: "board"}[m]


def box(sid):
    """BOX of a string; every board has its own, beside its pictures"""
    px, rows, wraps = BOX[g := group(sid)]
    if g == "board":
        px, rows = engine.BOARDS[int(sid[3:])][2] * 8, engine.BOARDS[int(sid[3:])][3]
    return px, rows, wraps


VAR = "000"  # a variable is a number: hours of play and percent have at most 3 digits


def width(line):
    return engine.width(re.sub(r"\{v\d\}", VAR, line))


def unshown():
    """ids and whole MSG entries of docs/text_unshown.tsv: strings the game never draws"""
    rows = (engine.pak.ROOT / "docs/text_unshown.tsv").read_text(encoding="utf-8").splitlines()
    return {r.split("\t")[0] for r in rows if r[:1] != "#"}


@cache
def names():
    """the names of two or more words in glossary.md, as one pattern"""
    import batches  # it imports this module
    found = {e for _, ens, _ in batches.glossary() for e in ens if " " in e and not e.islower()}
    found.add("Control Pad")
    return re.compile(rf"\b(?:{'|'.join(map(re.escape, sorted(found, key=len, reverse=True)))})\b")


def wrap(par, px):
    """the fewest lines, then the fewest names cut in two, then lines of even length"""
    inside = {i for m in names().finditer(par) for i in range(*m.span())}
    words, cut, at = par.split(" "), [], 0
    for word in words:
        cut.append(at - 1 in inside and at in inside)
        at += len(word) + 1
    best = [(0, 0, 0, [])]  # of the first j words: lines, names cut, sum of squared widths, the lines
    for j in range(1, len(words) + 1):
        options = []
        for i in range(j - 1, -1, -1):
            line = " ".join(words[i:j])
            w = width(line)
            if w > px and options:
                break
            n, cuts, squares, lines = best[i]
            options.append((n + 1, cuts + cut[i], squares + w * w, [*lines, line]))
        best.append(min(options))
    return best[-1][3]


def drawn(sid, en):
    """[(line, goes on from the line before)] as the box shows en; an error when it cannot fit"""
    g = group(sid)
    px, rows, wraps = box(sid)
    assert g == "talk" or "{p}" not in en, f"{sid}: {{p}} works in talks only"
    out = []
    for page in en.split("{p}"):
        out += [("", False)] * (-len(out) % rows)
        for par in page.split("{n}"):
            out += [(line, i > 0) for i, line in enumerate(wrap(par, px) if wraps else [par])]
    if g == "board" and len(out) > rows:
        out = [row for row in out if row[0]]  # no room for the empty line under the title
    for line, _ in out:
        assert width(line) <= px, f"{sid} ({g}): {width(line)} px in {px}: {line}"
    assert g == "talk" or len(out) <= rows, f"{sid} ({g}): {len(out)} lines in {rows}"
    return out


def fit(sid, en):
    """en with the line breaks of its box"""
    return "{n}".join(line for line, _ in drawn(sid, en))


if __name__ == "__main__":
    import extract
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "work/text.tsv")
    rows, skip = [], unshown()
    for name, doc in extract.load().items():
        for e in doc["entries"] if name.startswith("msg") else []:
            if not e["jp"] or {e["id"], e["id"][:2]} & skip:
                continue
            en = fit(e["id"], e["en"]) if e["en"] else ""
            rows.append("\t".join([e["id"], group(e["id"]), *(t.replace("{n}", "\\n") for t in (e["jp"], en))]))
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(len(rows), "strings ->", out)
