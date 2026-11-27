# -*- coding: utf-8 -*-
"""Exam miss list (2026-11-06): python miss-list.py <built drill.html> <progress.json> <out.txt>
Lists every question missed or guessed, most-missed first, by topic, with the right answer and explanation.
Get progress.json with the ArtifactData tool: list data/users/me with out_dir carry-progress."""
import json, re, sys
sys.stdout.reconfigure(encoding="utf-8")
html = open(sys.argv[1], encoding="utf-8").read()
items = json.loads(re.search(r"const ITEMS\s*=\s*(\[.*?\]);\n", html, re.S).group(1))
units = {u["id"]: u["name"] for u in json.loads(re.search(r"const UNITS\s*=\s*(\[.*?\]);\n", html, re.S).group(1))}
box = json.load(open(sys.argv[2], encoding="utf-8"))["box"]
tag = lambda s: re.sub(r"<[^>]*>", "", str(s))


def answer(it):
    o, c, t = it["o"], it["c"], it["ty"]
    if t == "fill":
        return "; ".join("%s = %s" % (r, o[1][k]) for r, k in zip(o[0], c))
    if t == "order":
        return " > ".join(o)
    if t == "tf":
        return "True" if c[0] in (True, 1) else "False"
    if t == "blanks":
        return ", ".join(o[k] for k in c)
    return " / ".join(str(o[k]) for k in c)


rows = []
for n, it in enumerate(items):
    c = box.get("i%d" % n, {})
    m = c.get("m", 0) + (c.get("g") or 0)
    if m:
        rows.append((units.get(it["u"], it["u"]), -m, c.get("w") == 1, it))
rows.sort(key=lambda r: (r[0], r[1]))
out, last = ["MISS LIST: %d questions" % len(rows)], None
for u, m, still, it in rows:
    if u != last:
        out += ["", "=" * 60, u, "=" * 60]
        last = u
    out += ["", "%s (missed %d%s)" % (tag(it["q"]), -m, ", still shaky" if still else ""), "  Answer: " + tag(answer(it)), "  Why: " + tag(it.get("w", ""))]
open(sys.argv[3], "w", encoding="utf-8").write("\n".join(out) + "\n")
print("wrote %d questions" % len(rows))
