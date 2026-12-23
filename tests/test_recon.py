"""Phase 1: docs/re covers what the later phases build on, and the facts it states hold on the dump."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import msg
import pak

RE = ROOT / "docs" / "re"
dump = pytest.mark.skipif(not pak.ROM.is_file(), reason="no dump")


def test_index_lists_every_note():
    index = (RE / "README.md").read_text(encoding="utf-8")
    notes = {f.name for f in RE.glob("*.md")} - {"README.md"}
    assert {"text.md", "archives.md", "scripts.md", "graphics.md"} <= notes
    assert all(n in index for n in notes)


def test_survey_rows_have_a_state():
    rows = [r for r in (RE / "graphics.md").read_text(encoding="utf-8").splitlines() if re.match(r"\| (bg|spr|STG|\d)", r)]
    assert len(rows) > 50
    assert all(re.search(r"\| (done|keep)", r) or re.match(r"\| spr\d+-\d+ \|", r) for r in rows)  # name plates: one state above the table


@dump
def test_rom_tail_is_free():
    raw = pak.ROM.read_bytes()
    tail = raw[struct.unpack_from("<I", raw, 0x80)[0]:]
    assert len(tail) == 0x954F20 and set(tail) == {0xFF}


@dump
def test_area_table():
    paks, rom = pak.load()
    names = [msg.decode(s) for s in msg.strings(pak.blobs(paks["MSG.PAK"])[0][0])]
    rows = [struct.unpack_from("<3h", rom.arm9, 0x83BCC + 6 * i) for i in range(13)]
    assert [r[0] for r in rows] == [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 15, 15]
    assert names[rows[0][2]] == "ゲゲゲの森{END}" and names[rows[9][2]] == "魔眼城{END}"


@dump
def test_proportional_switch_words():
    arm9 = pak.load()[1].arm9
    for a in (0x34C90, 0x34CEC, 0x34DD0, 0x34E2C, 0x350AC):
        assert arm9[a:a + 4] == bytes.fromhex("020010e3")  # tst r0, #2


@dump
def test_debug_menu_jump():
    script = pak.blobs(pak.load()[0]["SCRIPT_DATA.PAK"])[140][0]
    assert struct.unpack_from("<7I", script, 0x2EC) == (0xA8, 0x308, 0x11, 0x308, 0x100, 0x0A, 0x4B0)
