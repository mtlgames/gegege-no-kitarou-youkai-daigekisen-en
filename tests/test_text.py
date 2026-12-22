"""MSG.PAK and script formats, on the original dump."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import msg
import pak
import script_dis

pytestmark = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")


@pytest.fixture(scope="module")
def paks():
    return pak.load()[0]


def test_messages_roundtrip(paks):
    total = 0
    for b, _, _ in pak.blobs(paks["MSG.PAK"]):
        strs = msg.strings(b)
        total += len(strs)
        assert [msg.encode(msg.decode(s)) for s in strs] == strs
        assert msg.build(strs) == b
        assert all(msg.decode(s).endswith(("{end}", "{END}")) for s in strs)
    assert total == 1454


def test_known_string(paks):
    """The file select screen of the boot route shows this line."""
    text = [msg.decode(s) for b, _, _ in pak.blobs(paks["MSG.PAK"]) for s in msg.strings(b)]
    assert any("おぬしのファイルを{n}つくるとするかのう" in t for t in text)


def test_every_script_parses(paks):
    for b, _, _ in pak.blobs(paks["SCRIPT_DATA.PAK"]):
        ins = script_dis.parse(b)
        starts = {o for o, _, _ in ins} | {len(b)}
        assert all(a[0] in starts for _, op, a in ins if op in script_dis.SWITCH)
