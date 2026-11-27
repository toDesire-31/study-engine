# -*- coding: utf-8 -*-
"""Whiteout a slide picture for a label-the-diagram question (his ask 2026-11-17).

    python whiteout.py <slide.png> <out.png> "x,y,w,h,A" "x,y,w,h,B" ...

Each box (pixels from the top-left of the picture) is painted white with a thin black border and its letter in
the middle, covering the label underneath. Put the result in a question with {img:out.png} (path relative to the
Drill Engine folder) and ask for the letters with a matching table (fill) or blanks:
    ("PH3", "fill", "{img:img/heart-whiteout.png}Name each lettered structure.", [["A", "B", "C"], [...]], [..], why)
Only pictures from his course files; leave out slides with yellow highlighter on them (guide rule).
Shrinks the picture to 1000 px wide at most so the drill stays small.
"""
import sys
from PIL import Image, ImageDraw, ImageFont

def main(src, out, boxes):
    im = Image.open(src).convert("RGB")
    d = ImageDraw.Draw(im)
    for b in boxes:
        x, y, w, h, lab = b.split(",", 4)
        x, y, w, h = int(x), int(y), int(w), int(h)
        d.rectangle([x, y, x + w, y + h], fill="white", outline="black", width=2)
        size = max(12, int(h * 0.7))
        try:
            f = ImageFont.truetype("arialbd.ttf", size)
        except OSError:
            f = ImageFont.load_default()
        tw, th = d.textbbox((0, 0), lab, font=f)[2:]
        d.text((x + (w - tw) / 2, y + (h - th) / 2 - 2), lab, fill="black", font=f)
    if im.width > 1000:
        im = im.resize((1000, round(im.height * 1000 / im.width)))
    im.save(out, optimize=True)
    print("wrote %s (%d boxes)" % (out, len(boxes)))

if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
