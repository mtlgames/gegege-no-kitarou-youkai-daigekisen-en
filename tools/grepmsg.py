"""grepmsg.py REGEX [REGEX ..]  -- script strings whose id, Japanese or English matches: id, jp, en on three lines."""
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import extract  # noqa: E402

for doc in extract.load().values():
    for e in doc["entries"]:
        if any(re.search(p, s) for p in sys.argv[1:] for s in (e["id"], e["jp"], e["en"])):
            print(e["id"], e["jp"], e["en"], sep="\n  ")
