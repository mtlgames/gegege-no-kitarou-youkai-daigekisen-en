"""Build build/kitaro_daigekisen_en.nds from the checked dump: unpack, apply edits, repack.

With no edits the result is the dump, byte for byte (tests/test_identity.py).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import ndsrom  # noqa: E402
import pak  # noqa: E402

OUT = ROOT / "build" / "kitaro_daigekisen_en.nds"


def build(edits):
    """ROM bytes with edits = {archive name: {entry number: new unpacked bytes}} applied; other entries keep their stored bytes."""
    paks, rom = pak.load()
    assert edits.keys() <= paks.keys(), edits.keys() - paks.keys()
    for name, data in paks.items():
        items = pak.blobs(data)
        for i, raw in edits.get(name, {}).items():
            plain = items[i][2]
            items[i] = (raw if plain else pak.lz(raw), len(raw), plain)
        rom.setFileByName(name, pak.pack(items))
    rom.arm9 = rom.loadArm9().save()
    return ndsrom.save(rom, pak.ROM.read_bytes())


if __name__ == "__main__":
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    data = build({})
    if not OUT.is_file() or OUT.read_bytes() != data:  # an unchanged ROM keeps its date, so scene states stay valid
        OUT.write_bytes(data)
    print(f"built {OUT.relative_to(ROOT)}")
