"""gfxcover.py [LOGDIR]  -- which scene of the tour loads each picture of docs/re/graphics.md (default: work/qa/cover).

The logs come from tools/debug/textlog.lua ("PAK <archive> <entry>"). Fails on a picture no scene loads, unless its row
says "never loaded", and on a "never loaded" row that a scene does load.
"""
import re
import struct
import sys
from collections import defaultdict

import nitro
import pak


def rows():
    """{(archive, entry): (name, the row says "never loaded")} for every picture named in the first column"""
    arm9 = pak.load()[1].arm9
    entry = {"bg": lambda n: ("BG_NCGR", struct.unpack_from("<I", arm9, nitro.BG_TABLE + 12 * n)[0]),
             "spr": lambda n: ("SPR_NCER", struct.unpack_from("<I", arm9, nitro.SPR_TABLE + 8 * n)[0]),
             "STG": lambda n: ("STGDATA", n)}
    out = {}
    for line in (pak.ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines():
        cell = line.split("|")[1] if line.startswith("| ") else ""
        kind = re.match(r" (bg|spr|STG)\d", cell)
        if not kind:
            continue
        for a, b in re.findall(r"(\d+)(?:-(\d+))?", cell):
            for n in range(int(a), int(b or a) + 1):
                out[entry[kind[1]](n)] = (f"{kind[1]}{n:03d}", "never loaded" in line)
    return out


def main(logs):
    seen = defaultdict(set)
    for f in logs.rglob("log.txt"):
        scene = "-"
        for line in f.read_text(encoding="utf-8").splitlines():
            if m := re.search(r"JOB \d+ (\S+)", line):
                scene = m[1]
            elif m := re.match(r"PAK (\S+) (\d+)", line):
                seen[m[1], int(m[2])].add(scene)
    bad = 0
    for key, (name, never) in sorted(rows().items(), key=lambda x: x[1]):
        scenes = sorted(seen.get(key, ()))
        if bool(scenes) == never:
            bad += 1
        print(name, "never loaded" if never else "", "NOT SEEN" if not scenes and not never else " ".join(scenes[:4]))
    print(bad, "rows wrong")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main(pak.ROOT / (sys.argv[1] if len(sys.argv) > 1 else "work/qa/cover")))
