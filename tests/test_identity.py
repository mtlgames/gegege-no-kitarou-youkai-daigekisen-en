"""Unpack and repack: no edits give the dump back; an edit changes its own entry and nothing else."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build
import pak

pytestmark = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")


def test_identity_build():
    assert build.build({}) == pak.ROM.read_bytes()


def test_edits_land_and_nothing_else_moves(tmp_path):
    def raw(paks):
        return {(n, i): b if plain else pak.unlz(b) for n, d in paks.items() for i, (b, _, plain) in enumerate(pak.blobs(d))}

    paks, rom = pak.load()
    before = raw(paks)
    # one plain and one compressed entry, both longer than the original
    new = {k: before[k] + b"longer than before" for k in (("MSG.PAK", 14), ("OYAJIBATH.PAK", 0))}
    out = tmp_path / "edited.nds"
    out.write_bytes(build.build({n: {i: b} for (n, i), b in new.items()}))
    paks2, rom2 = pak.load(out)
    assert raw(paks2) == before | new
    assert (rom2.arm9, rom2.arm7) == (rom.arm9, rom.arm7)
    assert rom2.getFileByName("sound_kitaro.sdat") == rom.getFileByName("sound_kitaro.sdat")
    assert out.stat().st_size == pak.ROM.stat().st_size


def test_unknown_archive_is_refused():
    with pytest.raises(AssertionError):
        build.build({"NOPE.PAK": {0: b""}})
