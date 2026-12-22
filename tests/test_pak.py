"""Archive layout and LZSS, on every entry of the original dump."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pak

pytestmark = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")


def test_every_entry_unpacks_to_its_size():
    paks, _ = pak.load()
    assert len(paks) == 14
    for name, data in paks.items():
        for i, (b, size, plain) in enumerate(pak.blobs(data)):
            assert len(b if plain else pak.unlz(b)) == size, (name, i)


def test_pack_is_identical():
    paks, _ = pak.load()
    for name, data in paks.items():
        assert pak.pack(pak.blobs(data)) == data, name


def test_recompress_roundtrip():
    paks, _ = pak.load()
    for name in ("CUTINDATA.PAK", "OYAJIBATH.PAK"):
        for b, _, _ in pak.blobs(paks[name]):
            raw = pak.unlz(b)
            again = pak.lz(raw)
            assert pak.unlz(again) == raw
            assert len(again) <= len(b) * 1.05
    for raw in (b"", b"a", b"aaaa" * 50, bytes(range(256)) * 40):
        assert pak.unlz(pak.lz(raw)) == raw
