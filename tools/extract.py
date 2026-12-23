"""extract.py  -- write all text of the dump to script/*.json; edits() reads it back for build.py.

script/msgNN.json = MSG.PAK entry NN: {"end": terminator of its strings, "entries": [{"id": "NN:NNN", "jp", "en"}]}.
script/banner.json = the title in the NDS menu (the same text in all 6 language slots).
jp/en use the text form of msg.py without the terminator. An empty en builds the Japanese. Running it again refreshes
everything but en and speaker (who says a line: worked out by hand in phase 6, for the reviewers).

cue (dialogue): every place a script says the line, as "script:offset actor/position", in the order of the script files.
Actor = first argument of the last opcode 0x79 (the sprite that talks), position = second argument of 0x7A. Two
speakers share one actor, one per position, so a cue groups the lines of a talk; it does not name the speaker.
"""
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

from ndspy import _common

sys.path.append(str(Path(__file__).resolve().parent))
import engine
import layout
import msg
import pak
import script_dis

SCRIPT = pak.ROOT / "script"
# scripts whose talks load "the current area's" entry (0x77 with -1): docs/re/scripts.md
AREA = {0: 5, 3: 5, 121: 12, 122: 11, 123: 10, 124: 13, 125: 8, 126: 7, 127: 6, 128: 9, 134: 14, 138: 16}
TITLES = range(0x240, 0x840, 0x100)  # banner: 6 titles, UTF-16, 0x100 bytes each


def cues(script_pak):
    """{(MSG entry, string): [cue]}"""
    out = defaultdict(list)
    for i, (b, _, _) in enumerate(pak.blobs(script_pak)):
        entry, actor = AREA.get(i), "-"
        for off, op, a in script_dis.parse(b):
            if op == 0x77:
                entry, actor = AREA.get(i) if a[1] == 0xFFFFFFFF else a[1], "-"
            elif op == 0x79:
                actor = "-" if a[0] == 0xFFFFFFFF else f"{a[0]:X}"
            elif op == script_dis.TALK:
                assert entry is not None, (i, hex(off))
                out[entry, a[0]].append(f"{i}:{off:X} {actor}/{a[1]}")
    return out


def extract(paks, banner):
    """{file name: doc} with every en empty"""
    docs, said = {}, cues(paks["SCRIPT_DATA.PAK"])
    for i, (b, _, _) in enumerate(pak.blobs(paks["MSG.PAK"])):
        texts = [msg.decode(s) for s in msg.strings(b)]
        end = "{end}" if texts[0].endswith("{end}") else "{END}"
        entries = []
        for k, t in enumerate(texts):
            assert t.endswith(end) and "{end" not in t[:-5].lower(), (i, k)
            entries.append({"id": f"{i:02d}:{k:03d}", "jp": t[:-5], "en": ""})
            if (i, k) in said:
                entries[-1]["cue"] = said.pop((i, k))
        docs[f"msg{i:02d}.json"] = {"end": end, "entries": entries}
    assert not said, said
    titles = {banner[o:o + 0x100].decode("utf-16-le").rstrip("\0").replace("\n", "{n}") for o in TITLES}
    assert len(titles) == 1
    docs["banner.json"] = {"entries": [{"id": "banner", "jp": titles.pop(), "en": ""}]}
    return docs


def pack(doc):
    """MSG.PAK entry bytes: the English where there is some, else the Japanese"""
    strs = [msg.encode((layout.fit(e["id"], e["en"]) if e["en"] else e["jp"]) + doc["end"]) for e in doc["entries"]]
    long = [e["id"] for e, s in zip(doc["entries"], strs) if len(s) > 2 * engine.MAX_CODES]
    assert not long, f"over {engine.MAX_CODES} codes: {long}"
    return msg.build(strs)


def load():
    return {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(SCRIPT.glob("*.json"))}


def edits(docs):
    """build.build() edits: every MSG.PAK entry"""
    return {"MSG.PAK": {int(n[3:5]): pack(d) for n, d in docs.items() if n.startswith("msg")}}


def set_title(banner, docs):
    """banner bytes with the title set and the checksum redone"""
    out, e = bytearray(banner), docs["banner.json"]["entries"][0]
    raw = (e["en"] or e["jp"]).replace("{n}", "\n").encode("utf-16-le")
    assert len(raw) < 0x100, "banner title over 127 characters"
    for o in TITLES:
        out[o:o + 0x100] = raw.ljust(0x100, b"\0")
    struct.pack_into("<H", out, 2, _common.crc16(out[0x20:0x840]))
    return bytes(out)


if __name__ == "__main__":
    paks, rom = pak.load()
    old = {e["id"]: e for d in load().values() for e in d["entries"]}
    SCRIPT.mkdir(exist_ok=True)
    total = 0
    for name, doc in extract(paks, rom.iconBanner).items():
        for e in doc["entries"]:
            if e["id"] in old:
                assert old[e["id"]]["jp"] == e["jp"], e["id"]
                e.update({k: old[e["id"]][k] for k in ("en", "speaker") if k in old[e["id"]]})
        total += len(doc["entries"])
        (SCRIPT / name).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{total} strings in {SCRIPT.relative_to(pak.ROOT)}")
