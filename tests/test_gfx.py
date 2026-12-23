"""The redrawn pictures (tools/gfx.py) go in without changing any file's size limits."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gfx  # noqa: E402


def test_pictures_keep_to_the_games_limits():
    edits = gfx.edits()
    assert len(gfx.PICTURES) == 80 + 51
    for archive, entries in edits.items():
        for i, new in entries.items():
            old = gfx.entry(archive, i)
            assert new != old or "NCER" in archive, (archive, i)  # plate 191's cells are the ones the others get
            if archive[:3] == "BG_":
                assert len(new) == len(old), (archive, i)
            elif archive == "SPR_NCGR.PAK":  # name plates grow to the largest plate's size (144 tiles), nothing else grows
                assert len(new) == len(old) or len(new) == len(gfx.entry(archive, 191)), i
            elif archive in ("STGDATA.PAK", "OYAJIBATH.PAK"):
                assert len(new) == len(old) if i % 2 else struct.unpack_from("<I", new)[0] <= 1024, (archive, i)
