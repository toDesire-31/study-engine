"""Build a picture pool for a guide from the course files (slides + textbook chapters).

python extract-figs.py <pool_dir> <file> [<file> ...]
  .pdf slides     -> every page rendered (slide-<stem>-NN.jpg), with that page's text
  .pdf textbook   -> embedded pictures only (book-<stem>-pPP-K.jpg), with the page text (finds 'Fig.' captions)
  .pptx           -> embedded pictures per slide (ppt-<stem>-sNN-K.jpg), with the slide text
Writes <pool_dir>/index.json: [{file, src, where, text}] so pictures can be picked by what is on the slide/page.
Made 2026-11-26 for clinical-manifestation pictures in guides.
"""
import sys, os, json, re, io
import pypdfium2 as pdfium
from PIL import Image

pool = sys.argv[1]
os.makedirs(pool, exist_ok=True)
index = []


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def save(img, name, maxw=1400):
    img = img.convert("RGB")
    if img.width > maxw:
        img = img.resize((maxw, round(img.height * maxw / img.width)))
    img.save(os.path.join(pool, name), "JPEG", quality=82)


for f in sys.argv[2:]:
    stem = slug(os.path.splitext(os.path.basename(f))[0])
    if f.lower().endswith(".pptx"):
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        prs = Presentation(f)
        for n, sl in enumerate(prs.slides, 1):
            text = " ".join(sh.text_frame.text for sh in sl.shapes if sh.has_text_frame).strip()
            k = 0
            for sh in sl.shapes:
                if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    try:
                        im = Image.open(io.BytesIO(sh.image.blob))
                    except Exception:
                        continue
                    if im.width < 200 or im.height < 150:
                        continue
                    k += 1
                    name = "ppt-%s-s%02d-%d.jpg" % (stem, n, k)
                    save(im, name)
                    index.append({"file": name, "src": os.path.basename(f), "where": "slide %d" % n, "text": text[:600]})
        continue
    pdf = pdfium.PdfDocument(f)
    is_book = "textbook" in f.lower().replace("\\", "/")
    for i in range(len(pdf)):
        page = pdf[i]
        text = page.get_textpage().get_text_range().strip()
        if not is_book:
            name = "slide-%s-%02d.jpg" % (stem, i + 1)
            save(page.render(scale=1.6).to_pil(), name)
            index.append({"file": name, "src": os.path.basename(f), "where": "slide %d" % (i + 1), "text": text[:600]})
            continue
        k = 0
        for obj in page.get_objects(filter=[pdfium.raw.FPDF_PAGEOBJ_IMAGE]):
            try:
                im = obj.get_bitmap(render=True).to_pil()
            except Exception:
                continue
            if im.width < 250 or im.height < 180:
                continue
            k += 1
            name = "book-%s-p%03d-%d.jpg" % (stem, i + 1, k)
            save(im, name)
            caps = re.findall(r"(?:Fig\.|Figure|FIG)\s*\d+[.\-]\d+[^\n]{0,200}", text)
            index.append({"file": name, "src": os.path.basename(f), "where": "page %d" % (i + 1),
                          "text": (" | ".join(caps) or text[:400])[:600]})

json.dump(index, open(os.path.join(pool, "index.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(len(index), "pictures ->", pool)
