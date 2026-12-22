"""armdump.py [OUT]  -- the original ARM9 as one annotated ARM listing (default work/arm9.s), to grep and read.

Literal loads show the word (and the text it points at); BL targets list their callers above the function.
"""
import re
import struct
import sys
from collections import defaultdict
from pathlib import Path

import capstone

sys.path.append(str(Path(__file__).resolve().parent))
import pak

BASE, CODE_END = 0x02000000, 0x6C000

if __name__ == "__main__":
    data = bytes(pak.load()[1].arm9)
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    md.skipdata = True
    ins = list(md.disasm_lite(data[:CODE_END], BASE))
    callers = defaultdict(list)
    for a, _, m, o in ins:
        if m == "bl" and o.startswith("#"):
            callers[int(o[1:], 16)].append(a)
    lines = []
    for a, _, m, o in ins:
        note = ""
        lit = re.search(r"\[pc(?:, #(-?0x[0-9a-f]+|-?\d+))?\]$", o)
        if lit and m.startswith("ldr"):
            at = a + 8 + int(lit[1] or "0", 0) - BASE
            if 0 <= at < len(data) - 3:
                v = struct.unpack_from("<I", data, at)[0]
                note = f" ; ={v:08X}"
                s = re.match(rb"[\x20-\x7e]{4,40}", data[v - BASE:v - BASE + 40]) if BASE <= v < BASE + len(data) else None
                note += f" {s[0].decode()!r}" if s else ""
        if a in callers:
            c = callers[a]
            lines.append(f"\n== {a:08X}  callers {len(c)}: {' '.join(f'{x:08X}' for x in c[:12])}")
        lines.append(f"{a:08X} {m} {o}{note}")
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "work/arm9.s")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(len(ins), "instructions,", len(callers), "called functions ->", out)
