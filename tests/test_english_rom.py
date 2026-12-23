"""The English ROM against the dump, unpacked: only what the build means to write differs, and no Japanese is left in the text.

The archives are compressed again, so a byte diff of the two ROMs says nothing: this compares files, archive entries and code.
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import engine
import extract
import gfx
import layout
import msg
import pak

pytestmark = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")
# header fields that follow the file system's layout: FNT to ARM7 overlay offsets and sizes, banner offset, used size, two CRC fillers
LAYOUT = [(0x20, 0x24), (0x30, 0x34), (0x40, 0x60), (0x68, 0x6C), (0x80, 0x84), (0xBE, 0xC0)]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    docs = extract.load()
    parts = [engine.edits(), gfx.edits(), extract.edits(docs)]
    wanted = {name: new for p in parts for name, new in p.items()}
    assert sum(map(len, parts)) == len(wanted), "two steps write the same archive: one would undo the other"
    out = tmp_path_factory.mktemp("rom") / "en.nds"
    out.write_bytes(build.build({**parts[1], **parts[2]}, docs))
    return wanted, pak.load(), pak.load(out), pak.ROM.read_bytes(), out.read_bytes()


def test_only_wanted_archive_entries_change(built):
    wanted, (old, _), (new, _), _, _ = built
    assert old.keys() == new.keys()
    for name in old:
        a, b = pak.blobs(old[name]), pak.blobs(new[name])
        assert len(a) == len(b), name
        assert wanted.get(name, {}).keys() <= set(range(len(a))), name
        for i, (x, y) in enumerate(zip(a, b)):
            if i in wanted.get(name, {}):
                raw = y[0] if y[2] else pak.unlz(y[0])
                assert raw == wanted[name][i] and y[1] == len(raw) and x[2] == y[2], (name, i)
            else:
                assert x == y, (name, i)


def test_other_files_and_code_stay(built):
    _, (paks, old), (_, new), a, b = built
    assert len(old.files) == len(new.files) and str(old.filenames) == str(new.filenames)
    archives = {old.filenames.idOf(n) for n in paks}
    assert [i for i, (x, y) in enumerate(zip(old.files, new.files)) if x != y and i not in archives] == []
    assert new.arm9 == engine.patch_arm9(old.arm9)
    assert (new.arm7, new.arm9OverlayTable, new.arm7OverlayTable) == (old.arm7, old.arm9OverlayTable, old.arm7OverlayTable)
    assert new.iconBanner[0x20:0x240] == old.iconBanner[0x20:0x240]  # icon and palette
    assert len(a) == len(b)
    bad = [hex(i) for i in range(0x200) if a[i] != b[i] and not any(lo <= i < hi for lo, hi in LAYOUT)]
    assert not bad, bad


def test_no_japanese_in_the_built_text(built):
    skip = layout.unshown()
    left = []
    for i, (b, _, plain) in enumerate(pak.blobs(built[2][0]["MSG.PAK"])):
        for k, s in enumerate(msg.strings(b if plain else pak.unlz(b))):
            assert len(s) // 2 <= engine.MAX_CODES, (i, k)
            if re.search(r"[ぁ-ゖァ-ヺ一-鿿]", msg.decode(s)) and not {f"{i:02d}", f"{i:02d}:{k:03d}"} & skip:
                left.append(f"{i:02d}:{k:03d} {msg.decode(s)}")
    assert not left, left
