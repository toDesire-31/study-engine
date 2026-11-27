"""Pull pictures out of pptx/ppsx (per slide, via rels) and PDFs (per page) into OUT, then build contact sheets."""
import io, os, re, sys, zipfile
from PIL import Image, ImageDraw
from pypdf import PdfReader

OUT = sys.argv[1]
SRC = sys.argv[2:]
os.makedirs(OUT, exist_ok=True)
rows = []

def keep(data, tag):
    try:
        im = Image.open(io.BytesIO(data)); im.load()
    except Exception:
        return
    w, h = im.size
    if w < 180 or h < 120 or len(data) < 6000:
        return
    im = im.convert("RGB")
    if im.width > 1100:
        im = im.resize((1100, round(im.height * 1100 / im.width)))
    p = os.path.join(OUT, tag + ".jpg")
    im.save(p, quality=82)
    rows.append((tag, w, h))

for src in SR<local-path>deck = re.sub(r"[^A-Za-z0-9]+", "", os.path.splitext(os.path.basename(src))[0])[:14]
    if src.lower().endswith((".pptx", ".ppsx")):
        z = zipfile.ZipFile(src)
        seen = set()
        slides = sorted([n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)], key=lambda n: int(re.findall(r"\d+", n)[0]))
        for s in slides:
            num = int(re.findall(r"\d+", s)[0])
            rel = s.replace("slides/", "slides/_rels/") + ".rels"
            if rel not in z.namelist():
                continue
            targets = re.findall(r'Target="\.\./media/([^"]+)"', z.read(rel).decode("utf8", "ignore"))
            for k, t in enumerate(targets):
                if t in seen or not re.search(r"\.(png|jpe?g|gif|bmp|tiff?)$", t, re.I):
                    continue
                seen.add(t)
                keep(z.read("ppt/media/" + t), "%s_s%02d_%d" % (deck, num, k))
    elif src.lower().endswith(".pdf"):
        r = PdfReader(src)
        seen = set()
        for i, pg in enumerate(r.pages):
            try:
                ims = list(pg.images)
            except Exception:
                continue
            for k, im in enumerate(ims):
                d = im.data
                if (len(d), d[:64]) in seen:
                    continue
                seen.add((len(d), d[:64]))
                keep(d, "%s_p%02d_%d" % (deck, i + 1, k))

# contact sheets, 20 per sheet
tags = [r[0] for r in rows]
for sheet in range(0, len(tags), 20):
    chunk = tags[sheet:sheet + 20]
    S = Image.new("RGB", (5 * 260, 4 * 220), "white")
    d = ImageDraw.Draw(S)
    for j, t in enumerate(chunk):
        im = Image.open(os.path.join(OUT, t + ".jpg")); im.thumbnail((250, 185))
        x, y = (j % 5) * 260 + 5, (j // 5) * 220 + 5
        S.paste(im, (x, y)); d.text((x, y + 190), t, fill="black")
    S.save(os.path.join(OUT, "_sheet%02d.jpg" % (sheet // 20)), quality=70)
for r in rows:
    print(*r)
print(len(rows), "images")
