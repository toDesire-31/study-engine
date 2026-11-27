# -*- coding: utf-8 -*-
"""Mastery Study Guide builder (the student's nursing courses).

Turns a content fragment into one study-guide page that matches the Recall Drill look
(white page, black ink, Spectral / IBM Plex, the drill's chip colors).

Lives in the Drill Engine (moved here 2026-11-01): the guide and the drill are built together.
Usual use:  python build-exam.py <config.json>   (builds this exam's guide, then its drill; see README.txt)
Alone:      python build-guide.py <out.html> <content-part1.html> [content-part2.html ...]
            (parts are joined in order; the first one starts with the META line; img/ sits next to out.html)

Content conventions (plain HTML plus a few shortcuts):
  <!-- META title=... | eyebrow=... | sub=... -->   first line, page header
  <section class="unit" id="u1" data-short="Communication" data-week="Week 5"> <h1 class="uh">..</h1> ...
  <h2 id="s1-1">1.1 Title</h2>                      section headings (collected into the contents list;
                                                    the drill's guide-links file points at these ids)
  [[answer]]                                        tap-to-reveal blank
  {flag}  /  {flag:reason}                          instructor-flagged chip
  {fig:file.jpg|caption}                            slide picture (tap to enlarge; every picture has a Whiteout button)
  {fig:file.jpg|caption|wo=x,y,w,h;x,y,w,h}         same, with ready-made whiteout boxes (percent of the picture)
  <td>diphenhydramine (Benadryl) ---- loratadine (Claritin)</td>
                                                    split drug cell: one sub-row per drug in the class, divided by a
                                                    line; cells in that row without ---- span all of them. Every split
                                                    cell in a row needs the same number of parts; one drug = no ----
  Boxes: <div class="box pri|pt|fib|key|mn|trap|out|miss" data-t="Title"> ... </div>
         one "key" box per section (the drill's Fix my misses cards show it); "out" with data-t="Also in your drill"
         holds facts the drill tests that the slides don't cover, with a <p class="src"> line naming the source
"""
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOX = {"pri": "Priority nursing actions", "pt": "Patient example", "fib": "Fill in the blank",
       "key": "Key ideas: what to remember", "mn": "Memory trick: say it out loud", "trap": "Common trap",
       "out": "Beyond the slides", "miss": "You missed this in class"}


def _plain(t):
    return re.sub("<[^>]+>", "", re.sub(r'<span class="flag".*?</span>', "", t)).strip()


def svg_labels(path, wo):
    """Answer text under each ready-made whiteout box of an SVG picture (2026-11-27, for the picture Quiz me):
    the <text> lines whose estimated box centre falls inside the whiteout box, top to bottom, joined with ', '.
    Returns 'label1|label2|...' (one per box, '' when none found) or '' for non-SVG files."""
    if not path.lower().endswith(".svg") or not os.path.exists(path):
        return ""
    s = open(path, encoding="utf-8").read()
    vb = re.search(r'viewBox="([\d.\s-]+)"', s)
    if not vb:
        return ""
    _, _, W, H = map(float, vb.group(1).split())
    texts = []
    for m in re.finditer(r"<text([^>]*)>(.*?)</text>", s, re.S):
        a, t = m.group(1), html.unescape(re.sub("<[^>]+>", "", m.group(2))).strip()
        g = lambda k, d=None: (re.search(r'\b%s="([^"]+)"' % k, a) or [None, d])[1]
        if not t or g("x") is None or g("y") is None:
            continue
        x, y, fs = float(g("x")), float(g("y")), float(g("font-size", "28"))
        w, anc = 0.55 * fs * len(t), g("text-anchor", "start")
        cx = x - w / 2 if anc == "end" else x if anc == "middle" else x + w / 2
        texts.append((y, cx / W * 100, (y - fs * 0.35) / H * 100, t, (fs, "bold" in a)))
    out = []
    for b in wo.split(";"):
        bx, by, bw, bh = map(float, b.split(","))
        lab, prev = "", None
        for y, cx, cy, t, st in sorted(texts):
            if bx - 1 <= cx <= bx + bw + 1 and by - 1 <= cy <= by + bh + 1:
                # a wrapped line (same size + weight, starts lowercase) continues the label; anything else is a new part
                cont = prev is not None and ((st == prev and t[:1].islower()) or t[:1] == "(" or lab.endswith((",", ":"))
                        or lab.rsplit(" ", 1)[-1].lower() in ("with", "of", "and", "to", "the", "a", "on", "into", "around", "out"))
                lab += ("" if prev is None else " " if cont else ", ") + t
                prev = st
        out.append(lab.replace("|", "/"))
    return "|".join(out) if any(out) else ""


def build(out, srcs, readme="", local=None, chains=None):
    """Write the guide page to `out` (publish this, with img/ next to it as files) and, if `local` is given, a
    standalone copy that opens from disk. `readme` = HTML for the Read me dropdown. Returns the stats line."""
    base = os.path.dirname(os.path.abspath(out))
    raw = "\n".join(open(s, encoding="utf-8").read() for s in srcs)

    m = re.match(r"\s*<!--\s*META(.*?)-->", raw, re.S)
    meta = dict(kv.split("=", 1) for kv in [p.strip() for p in m.group(1).split("|")] if "=" in kv)
    meta = {k.strip(): v.strip() for k, v in meta.items()}
    body = raw[m.end():]

    # figures
    missing = []

    def fig(mo):
        f, cap = mo.group(1).strip(), mo.group(2).strip()
        wo = lab = ""                             # ready-made whiteout boxes: caption|wo=x,y,w,h;x,y,w,h (percent)
        m3 = re.search(r"\|lab=([^|]*)$", cap)    # optional Quiz me answers, one per box: |lab=a;b;c (autowo.py writes both)
        if m3:
            cap, lab = cap[:m3.start()].strip(), m3.group(1).replace(";", "|")
        m2 = re.search(r"\|wo=([0-9.,;]+)$", cap)
        if m2:
            cap, wo = cap[:m2.start()].strip(), m2.group(1)
        if not os.path.exists(os.path.join(base, "img", f)):
            missing.append(f)
        if wo and not lab:
            lab = svg_labels(os.path.join(base, "img", f), wo)
        cls = "fig photo" if os.path.basename(f).startswith("photo-") else "fig"   # photos: height-capped (2026-11-27)
        return (('<figure class="%s" data-wo="%s"%s>' % (cls, wo, ' data-lab="%s"' % html.escape(lab, True) if lab else "") if wo else '<figure class="%s">' % cls) + '<button type="button" class="zoom" aria-label="Enlarge slide">'
                '<img src="img/%s" alt="%s" loading="lazy" decoding="async"></button>'
                '<figcaption>%s</figcaption></figure>' % (f, html.escape(re.sub("<[^>]+>", "", cap), True), cap))

    # two or more photo lines in a row sit side by side (2026-11-27 layout test: look-alike photos compare best paired)
    body = re.sub(r"(?:\{fig:photo-[^|}]+\|[^}]*\}\n){2,}", lambda m: '<div class="figrow">\n' + m.group(0) + "</div>\n", body)
    body = re.sub(r"\{fig:([^|}]+)\|([^}]*)\}", fig, body)

    # split drug rows (his ask 2026-11-17, for flashcards): in a table row, a cell written "a ---- b ---- c" becomes
    # one sub-row per drug (divided by a line); cells without ---- span the whole group. One drug = no ----.
    nsplit = 0

    def split_row(mo):
        nonlocal nsplit
        row, last = mo.group(1), mo.group(2) or ""
        cells = re.findall(r"<td([^>]*)>(.*?)</td>", row, re.S)
        parts = [re.split(r"\s*-{4,}\s*", c) for _, c in cells]
        n = max(len(p) for p in parts)
        if n == 1:
            return mo.group(0)
        bad = [p[0][:40] for p in parts if 1 < len(p) != n]
        if bad:
            sys.exit("SPLIT ROW: every split cell in a row needs the same number of ---- parts (%d): %s" % (n, bad))
        nsplit += 1
        lastc = " lastg" if last else ""

        def td(attr, extra, txt, rs=""):
            m3 = re.search(r'class="([^"]*)"', attr)
            cls = ((m3.group(1) + " ") if m3 else "") + extra
            attr = re.sub(r'\s*class="[^"]*"', "", attr)
            return '<td%s%s class="%s">%s</td>' % (attr, rs, cls.strip(), txt)

        rows = []
        for k in range(n):
            out = []
            for (attr, _), p in zip(cells, parts):
                if len(p) == 1:
                    if k == 0:
                        out.append(td(attr, "rs" + lastc, p[0], ' rowspan="%d"' % n))
                else:
                    out.append(td(attr, "sp" + (" spl" if k == n - 1 else ""), p[k]))
            rows.append('<tr%s>%s</tr>' % (' class="sub"' if k else ' class="grp"', "".join(out)))
        return "\n".join(rows) + last

    # the rule is enforced: in a drug table (a "Generic" column), a Generic cell that lists 2+ drugs with commas and
    # no ---- stops the build. "a, b (Trade)" -> "a ---- b (Trade)". One drug with 2 trade names is fine.
    lumped = []
    for t in re.findall(r"<table>(.*?)</table>", body, re.S):
        hdr = re.findall(r"<th[^>]*>(.*?)</th>", t)
        gi = next((i for i, h in enumerate(hdr) if "Generic" in h), None)
        if gi is None:
            continue
        for r in re.findall(r"<tr>(.*?)</tr>", t, re.S):
            c = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
            if len(c) <= gi or re.search(r"-{4,}", c[gi]):
                continue
            g = re.sub(r"\([^)]*\)", "", re.sub("<[^>]+>", "", c[gi]))
            items = [x.strip() for x in g.split(",") if x.strip()]
            if len(items) > 1 and all(re.match(r"^[a-z][A-Za-z0-9 /-]*$", x) for x in items):
                lumped.append(re.sub("<[^>]+>", "", c[gi])[:60])
    if lumped:
        sys.exit("ONE DRUG PER LINE (his rule 2026-11-17): split these Generic cells with ---- : %s" % lumped)

    body = re.sub(r"<tr>((?:(?!</tr>).)*?-{4,}(?:(?!</tr>).)*?)</tr>(\s*</table>)?", split_row, body, flags=re.S)

    # blanks
    nblank = 0

    def blank(mo):
        nonlocal nblank
        nblank += 1
        a = mo.group(1)
        w = max(4, min(26, len(re.sub("<[^>]+>", "", a)) + 2))
        return '<button type="button" class="blank" style="--w:%dch" aria-label="Show answer"><span class="ans">%s</span></button>' % (w, a)

    body = re.sub(r"\[\[(.+?)\]\]", blank, body)

    # flags
    nflag = len(re.findall(r"\{flag(?::[^}]*)?\}", body))
    body = re.sub(r"\{flag:([^}]*)\}", r'<span class="flag" title="\1">&#9733; Flagged: \1</span>', body)
    body = body.replace("{flag}", '<span class="flag">&#9733; Instructor flagged</span>')

    # boxes: inject a title row
    def box(mo):
        kind, title = mo.group(1), mo.group(3) or BOX[mo.group(1)]
        extra = ' <button type="button" class="revall">Show all</button>' if kind == "fib" else ""
        return '<div class="box %s"><div class="bt"><span>%s</span>%s</div>' % (kind, title, extra)

    body = re.sub(r'<div class="box (pri|pt|fib|key|mn|trap|out|miss)"( data-t="([^"]*)")?>', box, body)

    # layer chains (2026-11-16): each chain's 4-row card goes right under the heading of its guide section (gs)
    if chains:
        sys.path.insert(0, HERE)
        import chainlib
        body, _nch = chainlib.guide_inject(body, chains)

    # drug-name case (his rule 2026-11-11): generic names lowercase everywhere, only trade names capitalized
    sys.path.insert(0, HERE)
    import drugcase
    body = drugcase.fix_html(body)

    # contents list from units + h2
    units = re.findall(r'<section class="unit" id="([^"]+)" data-short="([^"]+)" data-week="([^"]+)">.*?<h1 class="uh">(.*?)</h1>', body, re.S)
    toc, tabs = [], []
    for i, (uid, short, week, title) in enumerate(units):
        seg = body.split('id="%s"' % uid, 1)[1]
        nxt = units[i + 1][0] if i + 1 < len(units) else None
        if nxt:
            seg = seg.split('id="%s"' % nxt, 1)[0]
        secs = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', seg)
        toc.append('<li><a href="#%s"><span class="twk">%s</span> %s</a><ol>%s</ol></li>' % (
            uid, week, _plain(title),
            "".join('<li><a href="#%s">%s%s</a></li>' % (sid, _plain(st), ' <span class="star" aria-label="instructor flagged">&#9733;</span>' if 'class="flag"' in st else '') for sid, st in secs)))
        tabs.append('<a href="#%s" data-u="%s">%s</a>' % (uid, uid, short))

    # Read me (2026-11-01; his ask 2026-11-17): how to use this guide and the drill. No longer a tab + section: it sits
    # in the collapsed "Read me" dropdown under Contents (guide-shell.html), with "How to answer a question"
    readme_html = ('<div class="rml">How to use this guide and your drill</div>\n%s' % readme) if readme else ""

    # the "You missed this" legend chip only when the guide has such boxes
    miss_chip = '<span class="chip miss">You missed this</span>' if 'class="box miss"' in body else ''
    TEMPLATE = open(os.path.join(HERE, "guide-shell.html"), encoding="utf-8").read()
    page = (TEMPLATE.replace("{{TITLE}}", meta["title"]).replace("{{EYEBROW}}", meta.get("eyebrow", ""))
            .replace("{{SUB}}", meta.get("sub", "")).replace("{{TABS}}", "".join(tabs))
            .replace("{{TOC}}", "".join(toc)).replace("{{BODY}}", body).replace("{{MISSCHIP}}", miss_chip)
            .replace("{{README}}", readme_html)
            .replace("{{STATS}}", "%d sections &middot; %d fill-in blanks &middot; %d flagged by your instructor" % (
                len(re.findall(r"<h2 id=", body)), nblank, nflag)))
    open(out, "w", encoding="utf-8").write(page)
    if local:
        # a standalone copy for opening from disk (the published page gets its skeleton at publish time)
        open(local, "w", encoding="utf-8").write(
            '<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
            '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
            'body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style></head><body>\n'
            + page + "\n</body></html>\n")
    stats = "units %d | sections %d | blanks %d | flags %d | figures %d | split rows %d | size %d KB" % (
        len(units), len(re.findall(r"<h2 id=", body)), nblank, nflag, len(re.findall(r'class="fig[" ]', body)), nsplit, len(page) // 1024)
    if missing:
        sys.exit("MISSING IMAGES (put them in %s): %s" % (os.path.join(base, "img"), missing))
    return stats


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(build(sys.argv[1], sys.argv[2:]))
