"""Insert {fig:...} lines into guide part files, right under a section's heading + source line.

python add-figs.py <build_dir> <placements.json>
placements.json: [{"section": "neu-6", "file": "pd-dopamine.jpg", "caption": "<b>...</b> ...", "wo": "x,y,w,h;...", "lab": "a;b;..."}]
A figure whose file is already referenced in that part is skipped, so re-running is safe.
Several figures for one section keep the order given. Made 2026-11-26 (clinical-manifestation pictures).
"""
import sys, os, re, json, glob

build, plist = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
parts = {f: open(f, encoding="utf-8").read() for f in sorted(glob.glob(os.path.join(build, "p*.html")))}
added = 0
for p in plist:
    line = "{fig:%s|%s%s%s}" % (p["file"], p["caption"], ("|wo=" + p["wo"]) if p.get("wo") else "",
                                ("|lab=" + p["lab"]) if p.get("lab") else "")      # lab = Quiz me answers (2026-11-27)
    for f, txt in parts.items():
        m = re.search(r'<h2 id="%s">.*?\n' % re.escape(p["section"]), txt)
        if not m:
            continue
        if "{fig:%s|" % p["file"] in txt:
            print("skip (already in)", p["file"]); break
        pos = m.end()
        s = re.match(r'<p class="src">.*?\n', txt[pos:])
        if s:
            pos += s.end()
        while txt[pos:].startswith("{fig:"):          # keep earlier figures of this section first
            pos += txt[pos:].index("\n") + 1
        parts[f] = txt = txt[:pos] + line + "\n" + txt[pos:]
        added += 1
        break
    else:
        print("NO SECTION", p["section"], p["file"])
for f, txt in parts.items():
    open(f, "w", encoding="utf-8").write(txt)
print(added, "figures added")
