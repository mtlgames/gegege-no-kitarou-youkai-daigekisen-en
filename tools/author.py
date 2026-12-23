"""author.py work/tl/mNN.txt ..  -- a translation written as text becomes a batch for batches.py: work/tl/mNN.tsv (all strings of
MSG entry NN that hold text) and work/tl/mNN.out.tsv (the English), and the speakers go into script/msgNN.json.

One string a line: "NNN S English". S = a code of WHO or "-"; in the English "|" = new page, "/" = new line ("\\/" = a slash).
Then: batches.py merge mNN.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHO = {
    "K": "Kitaro", "M": "Medama Oyaji", "N": "Neko Musume", "Z": "Nezumi Otoko", "S": "Sunakake Babaa", "J": "Konaki Jiji",
    "I": "Ittan Momen", "W": "Nurikabe", "Q": "Zashiki-Warashi", "O": "Obakegarasu", "R": "Kawauso", "U": "Shunobon",
    "Y": "Nurarihyon", "E": "Vampire Elite", "C": "Chi", "T": "Two-Headed Mummy", "F": "Frankenstein", "B": "Backbeard",
    "G": "Gashadokuro", "D": "Gyuki", "P": "Omukade", "X": "Jami", "-": "",
}

for name in sys.argv[1:]:
    src = Path(name)
    n = src.stem[1:]
    path = ROOT / f"script/msg{n}.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    new = {}
    for line in src.read_text(encoding="utf-8").splitlines():
        if line and line[0] != "#":
            num, who, en = line.split(" ", 2)
            assert f"{n}:{num}" not in new, line
            new[f"{n}:{num}"] = WHO[who], re.sub(r"(?<!\\)/", "{n}", en.replace("|", "{p}")).replace("\\/", "/")
    want = [e for e in doc["entries"] if e["jp"].strip("　 ")]
    assert [e["id"] for e in want] == list(new), sorted({e["id"] for e in want} ^ new.keys())
    for e in want:
        if new[e["id"]][0]:
            e["speaker"] = new[e["id"]][0]
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    src.with_suffix(".tsv").write_text("".join(f"{e['id']}\t{new[e['id']][0]}\t\t\t{e['jp']}\n" for e in want),
                                       encoding="utf-8", newline="\n")
    src.with_suffix(".out.tsv").write_text("".join(f"{i}\t{en}\n" for i, (_, en) in new.items()),
                                           encoding="utf-8", newline="\n")
    print(f"{n}: {len(new)}")
