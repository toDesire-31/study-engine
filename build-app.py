#!/usr/bin/env python3
"""Build the Nursing School Study App (multi-file artifact) into ../Study App/.
Reads app-exams.json + app-shell.html. Never touches the source drills/guides. Idempotent.
Usage: python build-app.py
"""
import json, os, re, shutil, sys
from html import unescape

ENGINE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(ENGINE)                       # .../Nursing School
OUT = os.path.join(ROOT, "Study App")
MAX_FILES, MAX_BYTES = 255, 60 * 1024 * 1024

THEME_JS = ("window.NSApplyTheme=function(){try{var p=parent.StudyApp,css=p.themeCSS(),f=p.themeFont(),d=document,h=d.head||d.documentElement,s=d.getElementById('app-theme'),l=d.getElementById('app-theme-font');"
            "if(!s){s=d.createElement('style');s.id='app-theme';h.appendChild(s)}if(s.textContent!==css)s.textContent=css;"
            "if(f){if(!l){l=d.createElement('link');l.id='app-theme-font';l.rel='stylesheet';h.appendChild(l)}if(l.getAttribute('href')!==f)l.setAttribute('href',f)}else if(l)l.parentNode.removeChild(l)}catch(e){}};NSApplyTheme();")
BRIDGE = ("<script>try{if(!window.claude&&window.parent!==window&&window.parent.claude)window.claude=window.parent.claude}catch(e){}" + THEME_JS +
          "document.addEventListener('click',function(e){try{var a=e.target&&e.target.closest&&e.target.closest('a[href^=\"app:\"]');"
          "if(!a)return;e.preventDefault();var h=a.getAttribute('href').slice(4),i=h.indexOf('#'),hash=i<0?'':h.slice(i+1),p=(i<0?h:h.slice(0,i)).split(':'),"
          "v=p.length>1?p[1]:p[0],ex=p.length>1?p[0]:null;parent.StudyApp.open(v,decodeURIComponent(hash),ex)}catch(_){}},true)</script>")
HEAD_FIX = ('<!doctype html>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n')

def die(msg):
    print("ERROR: " + msg); sys.exit(1)

def rd(path):
    if not os.path.isfile(path): die("missing source file: " + path)
    with open(path, "rb") as f:
        return f.read().decode("utf-8", errors="surrogateescape")

def wr(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(text.encode("utf-8", errors="surrogateescape"))

def inject_bridge(html):
    m = re.match(r"\s*<!doctype html>\s*", html, re.I)
    if m:
        rest = html[m.end():]
        mc = re.match(r"\s*<meta charset=[^>]*>\s*", rest, re.I)
        if mc:
            return html[:m.end()] + rest[:mc.end()] + BRIDGE + "\n" + rest[mc.end():]
        return html[:m.end()] + '<meta charset="utf-8">\n' + BRIDGE + "\n" + rest
    return HEAD_FIX + BRIDGE + "\n" + html

def rewrite_links(html, own, exams):
    def rep(m):
        url = m.group(0)
        for e in exams:
            for view, key in (("guide", "guide_old_url"), ("drill", "drill_old_url")):
                if e.get(key) == url:
                    return "app:" + view if e["id"] == own["id"] else "app:%s:%s" % (e["id"], view)
        return url
    return re.sub(r"https://claude\.ai/artifact/[A-Za-z0-9]+(?![A-Za-z0-9])", rep, html)

def _txt(h):
    h = re.sub(r"<span class=\"flag\".*?</span>", "", h, flags=re.S)
    h = re.sub(r"<[^>]+>", "", h)
    return re.sub(r"\s+", " ", unescape(h)).strip()

def build_search(html):
    """Compact search index of a guide: sections [id,text], drugs [name,sectionId], terms [term,sectionId]."""
    toks = [(m.start(), "s", m.group(1), m.group(2)) for m in re.finditer(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', html, re.S)]
    toks += [(m.start(), "u", m.group(1), m.group(2)) for m in re.finditer(r'<section class="unit" id="([^"]+)".*?<h1 class="uh">(.*?)</h1>', html, re.S)]
    toks.sort()
    def sec_at(pos):
        cur = None
        for t in toks:
            if t[0] <= pos: cur = t[2]
            else: break
        return cur
    secs = [[t[2], _txt(t[3])] for t in toks]
    drugs, terms, seen = [], [], set()
    for m in re.finditer(r"<table.*?</table>", html, re.S):
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(0), re.S)
        if not rows: continue
        hdr = [_txt(c) for c in re.findall(r"<th[^>]*>(.*?)</th>", rows[0], re.S)]
        if not any(re.match(r"(?:generic|drug)(?![a-z])", c, re.I) for c in hdr): continue
        col = [i for i, c in enumerate(hdr) if re.match(r"(?:generic|drug)(?![a-z])", c, re.I)][0]
        for r in rows[1:]:
            cells = re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)
            if len(cells) == len(hdr): c = cells[col]
            else:   # rowspan rows: drug is the first bold cell
                c = next((x for x in cells if "<b>" in x), "")
            if "<b>" not in c: continue
            name = _txt(re.sub(r"<(?:b|strong)>", "<b>", c).split("</b>")[0] + "</b>")
            full = _txt(c)
            if full.startswith(name) and len(full) < 70 and "(" in full: name = full
            if not (2 < len(name) < 60 and name[0].isalpha() and len(name.split()) <= 5): continue
            base = re.sub(r"\s*\(.*", "", name).lower()
            if base in seen: continue
            seen.add(base)
            hs = [(t[2], _txt(t[3]).lower()) for t in toks if t[1] == "s"]
            sid = (next((i for i, h in hs if base in h), None) or next((i for i, h in hs if base.split()[0] in h), None) or sec_at(m.start()))
            drugs.append([name, sid])
    for m in re.finditer(r"<dt>(.*?)</dt>", html, re.S):
        t = _txt(m.group(1))
        tb = re.sub(r"\s*\(.*", "", t).lower()
        if 2 < len(t) < 60 and tb not in seen: seen.add(tb); terms.append([t, sec_at(m.start())])
    return {"s": secs, "d": drugs, "t": terms}

def count_questions(html):
    dec = json.JSONDecoder(); n = 0; found = False
    for name in ("CARDS", "QCARDS", "ITEMS"):
        m = re.search(r"const %s\s*=\s*" % name, html)
        if not m: continue
        try: arr, _ = dec.raw_decode(html, m.end())
        except Exception: return None
        found = True
        n += len(arr) if name == "ITEMS" else sum(1 for c in arr if isinstance(c, dict) and not c.get("x"))
    return n if found else None

def main():
    cfg = json.loads(rd(os.path.join(ENGINE, "app-exams.json")))
    exams = cfg["exams"]
    shell = rd(os.path.join(ENGINE, "app-shell.html"))
    if "__MANIFEST__" not in shell: die("app-shell.html has no __MANIFEST__ placeholder")
    if "__THEMES__" not in shell: die("app-shell.html has no __THEMES__ placeholder")
    shell = shell.replace("__THEMES__", rd(os.path.join(ENGINE, "app-themes.js")))
    # verify every source first (fail loudly before touching output)
    for e in exams:
        if e.get("drill"): rd(os.path.join(ROOT, e["drill"]))
        if e.get("guide_dir"): rd(os.path.join(ROOT, e["guide_dir"], "index.html"))
    if os.path.basename(OUT) != "Study App": die("unsafe output path")
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)

    manifest = {"classes": cfg["classes"], "exams": []}
    for e in exams:
        rec = {k: e.get(k) for k in ("id", "class", "title", "sub", "date", "key")}
        if e.get("pin"): rec["pin"] = True
        if e.get("final"): rec["final"] = True
        if e.get("label"): rec["label"] = e["label"]
        rec["drill"] = bool(e.get("drill")); rec["guide"] = bool(e.get("guide_dir")); rec["questions"] = None
        base = os.path.join(OUT, "exams", e["id"])
        if rec["drill"]:
            html = rd(os.path.join(ROOT, e["drill"]))
            rec["questions"] = count_questions(html)
            if e.get("key") and ("KEY='%s'" % e["key"]) not in html: print("WARN: key %s not found in %s" % (e["key"], e["drill"]))
            wr(os.path.join(base, "drill.html"), inject_bridge(rewrite_links(html, e, exams)))
        if rec["guide"]:
            gdir = os.path.join(ROOT, e["guide_dir"])
            html = rd(os.path.join(gdir, "index.html"))
            for s in set(re.findall(r'(?:src|href)="([A-Za-z0-9_./-]+)"', html)):
                if not s.startswith("img/"): print("WARN: %s guide references %s" % (e["id"], s))
            rec["search"] = build_search(html)
            wr(os.path.join(base, "guide.html"), inject_bridge(rewrite_links(html, e, exams)))
            img = os.path.join(gdir, "img")
            if os.path.isdir(img) and os.listdir(img):
                shutil.copytree(img, os.path.join(base, "img"))
        manifest["exams"].append(rec)

    mj = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).replace("<", "\u003c")
    print("search index: %.0f KB inline" % (len(mj.encode("utf-8")) / 1024))
    wr(os.path.join(OUT, "exams.json"), json.dumps(manifest, ensure_ascii=False, indent=1))
    wr(os.path.join(OUT, "index.html"), shell.replace("__MANIFEST__", mj))

    files = {}; total = 0; count = 0
    for dp, _, fn in os.walk(OUT):
        for f in fn:
            p = os.path.join(dp, f); rel = os.path.relpath(p, OUT).replace("\\", "/")
            total += os.path.getsize(p); count += 1
            if rel != "index.html": files[rel] = p.replace("\\", "/")
    wr(os.path.join(OUT, "publish-files.json"), json.dumps(files, indent=1))
    print("files: %d (incl. index.html; publish-files.json not counted in map)  size: %.1f MB" % (count, total / 1048576))
    for r in manifest["exams"]:
        print("  %-18s drill=%-5s guide=%-5s questions=%s" % (r["id"], r["drill"], r["guide"], r["questions"]))
    if count > MAX_FILES or total > MAX_BYTES: die("over publish limits (255 files / 60 MB)")

main()
