"""Ready-made whiteout boxes + Quiz me answers for a labeled picture (slide/textbook JPG or PNG), by OCR. 2026-11-27.

    python autowo.py <image> [max_boxes=10] [skip_text;skip_text...]

Prints a fig suffix:  |wo=x,y,w,h;...|lab=label1;label2;...   (percent of the picture; paste after the caption)
Multi-line labels (left-aligned lines close together) merge into one box. Lines under 3 letters, low-confidence
reads and anything in skip_text are left out. Look at the result (guide Quiz me) before shipping: OCR is a draft.
Needs:  pip install rapidocr-onnxruntime   (PyPI)
"""
import sys
from PIL import Image


def _spaces(t):
    """OCR often drops spaces ("Narrowingofcoronaryartery"): split long glued words (needs: pip install wordninja)."""
    try:
        import wordninja
    except ImportError:
        return t
    import re as _re
    return _re.sub(r"[A-Za-z]{11,}", lambda m: m.group(0) if m.group(0).lower() in _KEEP else " ".join(wordninja.split(m.group(0))), t)


_KEEP = {"submandibular", "transverse", "gallbladder", "bronchioles", "atherosclerosis", "subcutaneous", "contraction",
         "osmolality", "infarction", "respiratory", "epithelium", "laryngopharynx", "nasopharynx", "oropharynx",
         "spongiosum", "cavernosum", "bulbourethral", "ejaculatory", "antihistamine", "fibrillation", "intestine"}


def ocr_boxes(path, max_boxes=10, skip=()):
    from rapidocr_onnxruntime import RapidOCR
    W, H = Image.open(path).size
    res, _ = RapidOCR()(path)
    lines = []
    for box, t, s in res or []:
        t = t.strip()
        if s < 0.8 or sum(c.isalpha() for c in t) < 3 or any(k.lower() in t.lower() for k in skip if k):
            continue
        xs = [p[0] for p in box]; ys = [p[1] for p in box]
        lines.append([min(xs) / W * 100, min(ys) / H * 100, max(xs) / W * 100, max(ys) / H * 100, t])
    lines.sort(key=lambda l: (l[1], l[0]))
    groups = []
    for l in lines:                                   # merge a line into a label right above it (same left edge)
        for g in groups:
            h = g[3] - g[1]
            # only a true wrap continues a label (next line starts lowercase / "(" or this one ends with a joiner);
            # stacked one-line labels in a column stay separate boxes (2026-11-27 fix)
            wrap = l[4][:1].islower() or l[4][:1] == "(" or g[4].rstrip().endswith((",", "-", " and", " of", " or", " to", " with"))
            if wrap and abs(g[0] - l[0]) < 4 and 0 <= l[1] - g[3] < max(2.5, h * 0.9 / max(1, g[4].count("\n") + 1)):
                g[0], g[2], g[3] = min(g[0], l[0]), max(g[2], l[2]), l[3]; g[4] += "\n" + l[4]; break
        else:
            groups.append(l[:])
    groups = groups[:max_boxes]
    pad = 0.6
    wo = ";".join("%.1f,%.1f,%.1f,%.1f" % (max(0, g[0] - pad), max(0, g[1] - pad), g[2] - g[0] + 2 * pad, g[3] - g[1] + 2 * pad) for g in groups)
    lab = ";".join(_spaces(g[4]).replace("\n", " ").replace(";", ",").replace("|", "/").replace("}", ")") for g in groups)
    return wo, lab


if __name__ == "__main__":
    mb = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    sk = sys.argv[3].split(";") if len(sys.argv) > 3 else ()
    wo, lab = ocr_boxes(sys.argv[1], mb, sk)
    print("|wo=%s|lab=%s" % (wo, lab))
