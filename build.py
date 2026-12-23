"""Build build/kitaro_daigekisen_en.nds from the checked dump: unpack, put in the English of script/ and the
redrawn pictures of tools/gfx.py, repack.

    python -X utf8 build.py [--marker]     --marker: build/marker.nds instead, every string shows its id (tools/marker.py)

With no edits, or no English in script/, the result is the dump, byte for byte (tests/test_identity.py, test_extract.py).
Beside the ROM goes <name>.keys.lua, the message tables' sizes and a hash per string, for tools/debug/textlog.lua.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import engine  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import layout  # noqa: E402
import marker  # noqa: E402
import ndsrom  # noqa: E402
import pak  # noqa: E402

OUT = ROOT / "build" / "kitaro_daigekisen_en.nds"


def build(edits, docs=None):
    """ROM bytes with edits = {archive name: {entry number: new unpacked bytes}} applied; other entries keep their stored
    bytes. docs (extract.load()): the NDS menu title comes from there; any English in it adds the fonts and patches of engine.py."""
    paks, rom = pak.load()
    if docs:
        rom.iconBanner = extract.set_title(rom.iconBanner, docs)
        if any(e["en"] for d in docs.values() for e in d["entries"]):
            edits = {**engine.edits(), **edits}
            rom.arm9 = engine.patch_arm9(rom.arm9)
    assert edits.keys() <= paks.keys(), edits.keys() - paks.keys()
    for name, data in paks.items():
        items = pak.blobs(data)
        for i, raw in edits.get(name, {}).items():
            plain = items[i][2]
            items[i] = (raw if plain else pak.lz(raw), len(raw), plain)
        rom.setFileByName(name, pak.pack(items))
    rom.arm9 = rom.loadArm9().save()
    return ndsrom.save(rom, pak.ROM.read_bytes())


def keys(messages):
    """Lua table {"strings:last offset" = MSG.PAK entry}: tells which entry a loaded message table is"""
    out = {}
    for i, b in messages.items():
        n = struct.unpack_from("<I", b)[0] // 4
        k = out.setdefault(f"{n}:{struct.unpack_from('<I', b, 4 * n - 4)[0]}", i)
        assert messages[k] == b, f"message tables {k} and {i} look the same"  # 17 = 3 once the names are in English
        at = struct.unpack_from(f"<{n}I", b)
        for j, p in enumerate(at):  # and "h" + hash of a string's codes = its ids, the way textlog.lua hashes them
            h = 0
            while (c := struct.unpack_from("<H", b, p)[0]) < 0xFFFE:
                h, p = (h * 65599 + c) % 0xFFFFFFFB, p + 2
            if h:
                out[f"h{h}"] = f"{out[f'h{h}'][:-1]} {i:02X}{j:02X}'" if f"h{h}" in out else f"'{i:02X}{j:02X}'"
    return "return {" + ",".join(f'["{k}"]={i}' for k, i in out.items()) + "}\n"


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    docs, out = extract.load(), OUT
    if "--marker" in sys.argv[1:]:
        docs, out = marker.fill(docs), OUT.with_name("marker.nds")
    edits = extract.edits(docs)
    data = build(edits if out != OUT else {**gfx.edits(), **edits}, docs)
    if not out.is_file() or out.read_bytes() != data:  # an unchanged ROM keeps its date, so scene states stay valid
        out.write_bytes(data)
    out.with_suffix(".keys.lua").write_text(keys(edits["MSG.PAK"]), encoding="utf-8")
    if out == OUT:  # for textcover.py: the logs of textlog.lua name a string by its id in hex
        never = layout.unshown()  # here only its whole entries; single ids are textcover's --waive
        (OUT.parent / "strings.tsv").write_text("".join(
            f"{e['id']}\t{int(e['id'][:2]):02X}{int(e['id'][3:]):02X}\n" for n, d in docs.items() if n.startswith("msg")
            for e in d["entries"] if e["en"] and e["id"][:2] not in never), encoding="utf-8")
    print(f"built {out.relative_to(ROOT)}")
