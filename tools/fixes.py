"""fixes.py FILE [--since none]  -- put review fixes into script/: lines "NN:NNN English" ("|" = new page), any MSG entry.

Splits FILE into work/review/fix_mNN.tsv and runs `batches.py fix` on each, so a line edited after its review is skipped.
"""
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = defaultdict(list)
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if line and line[0] != "#":
        sid, en = line.split(" ", 1)
        rows[sid[:2]].append(f"{sid}\t{en.replace('|', '{p}')}\n")
bad = 0
for n, lines in rows.items():
    out = ROOT / f"work/review/fix_m{n}.tsv"
    out.write_text("".join(lines), encoding="utf-8", newline="\n")
    bad |= subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "fix", str(out.relative_to(ROOT)), *sys.argv[2:]],
                          cwd=ROOT).returncode
sys.exit(bad)
