"""script_dis.py [N ..] [--text]  -- list SCRIPT_DATA.PAK scripts (default: all) as opcodes; --text: only message opcodes, decoded.

Script = u32 opcode, u32 args; jumps are byte offsets into the script. An arg 0x80000000 + n reads script variable n.
Argument counts were taken from the 186 handlers (table at 0208265C); parse() asserts that every script ends exactly
after a whole instruction.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import msg
import pak

ARGC = [
    0, 0, 1, 1, 1, 3, 3, None, None, 1, 1, 0, 1, 1, 1, 1, 2, 2, 2, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 2, 2,  # 00
    1, 1, 0, 0, 0, 0, 0, 1, 2, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 21, 3, 0,  # 20
    0, 0, 5, 5, 5, 5, 0, 0, 0, 0, 4, 4, 1, 1, 2, 2, 1, 2, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 12, 0, 0,  # 40
    0, 0, 7, 0, 0, 1, 0, 2, 14, 1, 0, 2, 5, 1, 8, 8, 2, 0, 2, 4, 3, 0, 6, 2, 1, 2, 2, 1, 0, 14, 3, 0,  # 60
    6, 0, 4, 3, 2, 1, 4, 1, 1, 1, 2, 1, 5, 1, 1, 3, 1, 1, 2, 1, 2, 0, 2, 1, 4, 1, 1, 1, 2, 2, 0, 1,  # 80
    1, 0, 0, 1, 2, 0, 3, 7, 1, 0, 1, 2, 1, 0, 2, 0, 0, 2, 0, 1, 2, 1, 2, 7, 3, 1]  # A0
SWITCH = (0x07, 0x08)  # target, n, n * (flag, value)
MENU = 0x6D  # 5 args, n, n * (x, y, value)
LOAD = {0x74: 2, 0x7E: 2}  # opcode -> which arg is the MSG.PAK entry
DRAW = {0x76: 4, 0x80: 4}  # opcode -> which arg is the message number
TALK = 0x7A  # arg 0 = message number in the area's own MSG.PAK entry (docs/re/text.md), which the script does not name


def parse(data):
    """[(byte offset, opcode, args)]"""
    w = struct.unpack(f"<{len(data) // 4}I", data)
    out, p = [], 0
    while p < len(w):
        op = w[p]
        n = 2 + 2 * w[p + 2] if op in SWITCH else 6 + 3 * w[p + 6] if op == MENU else ARGC[op]
        assert p + 1 + n <= len(w), (hex(p * 4), hex(op))
        out.append((p * 4, op, w[p + 1:p + 1 + n]))
        p += 1 + n
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("n", nargs="*", type=int)
    ap.add_argument("--text", action="store_true")
    a = ap.parse_args()
    paks, _ = pak.load()
    files = [msg.strings(b) for b, _, _ in pak.blobs(paks["MSG.PAK"])]
    for i, (b, _, _) in enumerate(pak.blobs(paks["SCRIPT_DATA.PAK"])):
        if a.n and i not in a.n:
            continue
        cur = None
        for off, op, args in parse(b):
            note = ""
            if op in LOAD:
                cur = args[LOAD[op]]
            elif op in DRAW and cur is not None and cur < len(files) and args[DRAW[op]] < len(files[cur]):
                note = f"  MSG {cur}:{args[DRAW[op]]} " + msg.decode(files[cur][args[DRAW[op]]])
            elif op == TALK:
                note = f"  area message {args[0]}"
            if not a.text or op in LOAD or op in DRAW or op == TALK:
                print(f"{i:03d} {off:05X} {op:02X} " + " ".join(f"{x:X}" for x in args) + note)
