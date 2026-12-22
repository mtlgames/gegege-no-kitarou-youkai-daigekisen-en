"""contact.py OUT_PREFIX PNG ..  -- labelled contact sheets, packed at 1x (images taller than --max-h are cropped)."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out")
    ap.add_argument("png", nargs="+")
    ap.add_argument("--width", type=int, default=1040)
    ap.add_argument("--height", type=int, default=1040)
    ap.add_argument("--max-h", type=int, default=400)
    a = ap.parse_args()
    n, x, y, row, sheet = 0, 0, 0, 0, None

    def flush():
        global n
        if sheet:
            sheet.crop((0, 0, a.width, y + row)).save(f"{a.out}{n:02d}.png")
            n += 1

    for f in sorted(a.png):
        im = Image.open(f).convert("RGB")
        im = im.crop((0, 0, min(im.width, a.width), min(im.height, a.max_h)))
        w, h = max(im.width, 40) + 4, im.height + 14
        if x + w > a.width + 4:
            x, y, row = 0, y + row, 0
        if sheet is None or y + h > a.height:
            flush()
            sheet, x, y, row = Image.new("RGB", (a.width, a.height), (20, 20, 20)), 0, 0, 0
        ImageDraw.Draw(sheet).text((x + 1, y), Path(f).stem, fill=(255, 255, 0))
        sheet.paste(im, (x, y + 12))
        x, row = x + w, max(row, h)
    flush()
    print(n, "sheets")
