"""tour.py talk [ENTRY ..] | scenes | sheets [--rom build/marker.nds] [--jobs 4]  -- check the text of a build in the emulator.

talk    the string viewer shows every dialogue line (MSG 5-16) of the build; each page is compared pixel by pixel with the
        page tools/layout.py and tools/engine.py say it must be. Fails on a wrong, missing or extra page.
scenes  runs every scene of tools/debug/scenes.tsv with tools/debug/textlog.lua: work/qa/tour/boxes.txt = which string was drawn
        into which box, in which scene; shots beside the logs.
sheets  after talk and scenes of the English build and scenes --rom jp, all with --every 50: contact sheets for the visual QA.

A run whose ROM did not change since it passed is skipped (pool.py).
"""
import argparse
import hashlib
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import engine
import extract
import layout
import marker
import pak
from charset import CODE
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool

ROOT = pak.ROOT
WINDOW = (8, 192 + 19 * 8)  # top left pixel of the dialogue text in a shot of both screens
W, ROWS = 240, 2
# scene and frame that shows each box of docs/boxes.tsv; the full scene tour copies the shot to work/qa/boxes/<group>.png
SHOTS = {"area": "pause_fight_01000", "pause": "pause_fight_01000", "book_text": "house_book_page_00400",
         "book_home": "house_book_page_00400", "book_name": "house_book_name_00400", "talk": "ch8_00400",
         "drink": "house_bath_item_00500", "ask": "house_bath_item_00500", "file": "file_saved_02400",
         "notice": "house_save_00300", "credits": "credits1_01400", "time": "notice_stage_00200", "board": "board04_00400"}


def pages(text):
    """[[line, line]] as the window shows them: blank lines behind a full page are skipped, a letter opens the next page"""
    out, y = [[""] * ROWS], 0
    for i, line in enumerate(text.split("{n}")):
        y += i > 0
        if line:
            if y >= ROWS:
                out.append([""] * ROWS)
                y = 0
            out[-1][y] = line
    return out


def wrong(shot, page):
    """count of pixels in the window that differ from the page: ink where none belongs, or none where ink belongs"""
    want = [[0] * W for _ in range(16 * ROWS)]
    for k, line in enumerate(page):
        x = 0
        for c in line:
            adv, rows = engine.glyphs(1)[CODE[c]]
            for y, r in enumerate(rows):
                for i, p in enumerate(r):
                    if p and x + i < W:
                        want[16 * k + y][x + i] = p
            x += adv
    px = Image.open(shot).convert("RGB").load()
    bad = 0
    for y, row in enumerate(want):
        for x, p in enumerate(row):
            dark = max(px[WINDOW[0] + x, WINDOW[1] + y]) < 60
            bad += dark != (p == 5) and p in (0, 5)  # the levels between are the soft edges of the game's own symbols
    return bad


def emu(rom, out, *more):
    return [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(rom), "--out", str(out), "--script", "tools/debug/warp.lua",
            "--timeout", "1500", *more]


def report(results):
    failed = {n: r for n, r in results.items() if r.startswith("FAIL")}
    print(f"{len(results)} runs, {len(failed)} failed", failed or "")
    return bool(failed)


def talk(a, key, docs):
    entries = [int(e) for e in a.names] or sorted(layout.TALK)
    out = ROOT / "work/qa/talk" / a.rom.stem

    def run(n):
        d = out / f"{n:02d}"
        for old in d.glob("view_*.png"):
            old.unlink()
        return run_cmd(emu(a.rom, d, "--var", f"VIEW={n}", "--frames", "400000"), out / f"{n:02d}.txt", 1600)

    out.mkdir(parents=True, exist_ok=True)
    bad = report(run_pool(entries, run, a.jobs, lambda n: key, lambda n: out / f"{n:02d}" / "done"))
    total = 0
    for n in entries:
        for e in docs[f"msg{n:02d}.json"]["entries"]:
            if not e["en"]:
                continue
            want, k = pages(layout.fit(e["id"], e["en"])), int(e["id"][3:])
            shots = sorted((out / f"{n:02d}").glob(f"view_{n:02d}_{k:03d}_*.png"), key=lambda p: int(p.stem.split("_")[-1]))
            total += len(want)
            if len(shots) != len(want):
                bad = print(f"{e['id']}: {len(shots)} pages shown, {len(want)} expected") or True
            for i, (s, p) in enumerate(zip(shots, want)):
                if w := wrong(s, p):
                    bad = print(f"{e['id']} page {i + 1}: {w} wrong pixels, {s.relative_to(ROOT)}") or True
    print(f"{total} pages expected")
    return bad


def scene_shots(root):
    """{scene: {frame: shot}} of a scenes run"""
    out = defaultdict(dict)
    for p in root.glob("*/[0-9]*_*_[0-9]*.png"):
        if m := re.fullmatch(r"\d\d_(.+)_(\d{5})", p.stem):
            out[m[1]][int(m[2])] = p
    return {s: dict(sorted(f.items())) for s, f in sorted(out.items())}


def tiles(paths, cols, crop=None, zoom=1):
    ims = [Image.open(p).convert("RGB") if p else None for p in paths]
    ims = [im.crop(crop) if im and crop else im for im in ims]
    w, h = next(im.size for im in ims if im)
    sheet = Image.new("RGB", (cols * (w * zoom + 4) - 4, -(-len(ims) // cols) * (h * zoom + 4) - 4), (64, 0, 64))
    for i, im in enumerate(ims):
        if im:
            sheet.paste(im.resize((w * zoom, h * zoom), Image.NEAREST), (i % cols * (w * zoom + 4), i // cols * (h * zoom + 4)))
    return sheet


# scene: (first frame, least share of changed pixels that makes a new picture); the default skips the fade-in and moving clouds
PICK = {"book_pages": (400, 0), "book_list": (350, .02), "bath_all": (350, .002), "file_load": (2400, .05), "file_erase": (2400, .05),
        "map_right": (350, .02), "map_left": (350, .02), "credits_all": (600, .003), "opening_all": (100, .004),
        "closing_all": (100, .004), "boot": (0, .05), "file_record": (1500, .05), "file_empty": (2400, .05),
        "file_damaged": (1100, .05), "file_damaged1": (1100, .05), "file_unread": (900, .05), "file_unsaved": (1700, .05),
        **{f"board{i:02d}": (200, .08) for i in range(26)}}


def pick(scene, frames):
    """the frames worth a look: not dark, and different from the one before"""
    start, least = PICK.get(scene, (100, .08))
    keep, last = [], None
    for f, p in frames.items():
        im = np.asarray(Image.open(p).convert("L")).astype(int)
        if f < start or (im > 48).mean() < .02:
            continue
        if last is None or (abs(im - last) > 24).mean() >= least:
            keep.append(f)
            last = im
    end = max(frames)
    return keep if keep and keep[-1] == end or scene in PICK else [f for f in keep if f != end] + [end]


def sheets(a, key, docs):
    """the review sheets: work/qa/sheets/en, and the dump's pictures at the same frames in work/qa/sheets/jp; the logs in work/qa/cover"""
    out, tour = ROOT / "work/qa/sheets", ROOT / "work/qa/tour"
    for d in (out, ROOT / "work/qa/cover"):
        shutil.rmtree(d, ignore_errors=True)
    for lang in ("en", "jp"):
        (out / lang).mkdir(parents=True)
    en, jp = scene_shots(tour / a.rom.stem), scene_shots(tour / "jp")
    rooms = [s for s in en if re.fullmatch(r"s(0\d\d|10\d)", s)]
    cols, n = 1, 2  # vqa.py pairs English with Japanese: zoomed x2 below 900 px, but halved (sheet.py's default) when wider
    jobs = {f"rooms_{i // n:02d}": [(s, max(en[s])) for s in rooms[i:i + n]] for i in range(0, len(rooms), n)}
    for s in en.keys() - set(rooms):
        keep = pick(s, en[s])
        for i in range(0, len(keep), n):
            jobs[f"{s}_{i // n + 1:02d}"] = [(s, f) for f in keep[i:i + n]]
    for name, shots in jobs.items():
        tiles([en[s][f] for s, f in shots], cols).save(out / "en" / f"{name}.png")
        twin = [jp.get(s, {}).get(f) for s, f in shots]
        if any(twin):
            tiles(twin, cols).save(out / "jp" / f"{name}.png")
    talks = 0
    for d in sorted((ROOT / "work/qa/talk" / a.rom.stem).glob("[0-9][0-9]")):
        empty = {int(e["id"][3:]) for e in docs[f"msg{d.name}.json"]["entries"] if not e["en"].strip()}  # blank in the dump, or test lines
        shots = sorted((p for p in d.glob("view_*.png") if int(p.stem.split("_")[2]) not in empty), key=lambda p: [int(x) for x in p.stem.split("_")[1:]])
        for i in range(0, len(shots), 20):
            tiles(shots[i:i + 20], 2, (0, 336, 256, 384), 2).save(out / "en" / f"talk_{d.name}_{i // 20 + 1:02d}.png")
            talks += 1
    for log in [*tour.glob(f"{a.rom.stem}*/*/log.txt"),*(ROOT / "work/qa/talk" / a.rom.stem).glob("*/log.txt")]:
        to = ROOT / "work/qa/cover" / f"{log.parts[-4]}_{log.parts[-2]}"
        to.mkdir(parents=True)
        shutil.copy(log, to)
    print(f"{len(jobs)} scene sheets, {talks} dialogue sheets ->", out.relative_to(ROOT))


def scenes(a, key, _):
    out, want = ROOT / "work/qa/tour" / (("jp" if a.rom == pak.ROM else a.rom.stem) + "_debugger" * a.debugger), []
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line and line[0] != "#":
            name, _, frames = line.split("\t")
            if not a.names or name in a.names:
                want.append((name, int(frames)))
    want.sort(key=lambda s: -s[1])
    n = -(-len(want) // 12)
    parts = {s[0]: [s] for s in want} if a.names else {f"{i:02d}": want[i::n] for i in range(n)}
    for old in out.glob("*/") if not a.names else ():  # scenes run by name go to their own directory, until the next full tour
        if old.name not in parts:
            shutil.rmtree(old)
    keys = a.rom.with_suffix(".keys.lua")  # the dump has none: pictures only
    log = ["--script", "tools/debug/textlog.lua", "--var", f"MSGKEYS='{keys.relative_to(ROOT).as_posix()}'"] if keys.is_file() else []

    def run(n):
        for old in (out / n).glob("*.png"):
            old.unlink()
        batch = ";".join(f"{s}||{f}" for s, f in parts[n])
        return run_cmd(emu(a.rom, out / n, *log, "--var", f"BATCH='{batch}'", "--var", f"EVERY={a.every}", "--frames", "400000",
                           *["--debugger"] * a.debugger), out / f"{n}.txt", 1600)

    out.mkdir(parents=True, exist_ok=True)
    bad = report(run_pool(list(parts), run, a.jobs, lambda n: f"{key}{parts[n]}", lambda n: out / n / "done"))
    seen = defaultdict(list)
    for n in parts:
        scene = "-"
        for line in (out / n / "log.txt").read_text(encoding="utf-8").splitlines():
            if m := re.search(r"JOB \d+ (\S+)", line):
                scene = m[1]
            elif m := re.search(r"BOX (.*)", line):
                seen[m[1]].append(scene)
    (out / ("some_boxes.txt" if a.names else "boxes.txt")).write_text("".join(f"{b}\t{' '.join(s)}\n" for b, s in sorted(seen.items())), encoding="utf-8")
    print(len(seen), "string and box pairs ->", out.relative_to(ROOT))
    for g, shot in SHOTS.items() if log and not a.names and not a.debugger else ():
        n, i = next((n, i) for n in parts for i, (s, _) in enumerate(parts[n], 1) if s == shot[:-6])
        (ROOT / "work/qa/boxes").mkdir(exist_ok=True)
        shutil.copy(out / n / f"{i:02d}_{shot}.png", ROOT / f"work/qa/boxes/{g}.png")
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["talk", "scenes", "sheets"])
    ap.add_argument("names", nargs="*")
    default = "build/kitaro_daigekisen_en.nds" if "sheets" in sys.argv else "build/marker.nds"  # sheets are for the reviewers
    ap.add_argument("--rom", type=lambda p: pak.ROM if p == "jp" else (ROOT / p).resolve(), default=default, help="jp: the dump")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--every", type=int, default=100, help="scenes: frames between shots")
    ap.add_argument("--debugger", action="store_true", help="scenes: log strings drawn only once too, 10 times slower")
    a = ap.parse_args()
    docs = extract.load()
    if a.rom.stem == "marker":
        marker.fill(docs)
    code = b"".join(p.read_bytes() for p in sorted((ROOT / "tools/debug").glob("*.lua")))
    sys.exit(globals()[a.what](a, hashlib.sha1(a.rom.read_bytes() + code).hexdigest(), docs))
