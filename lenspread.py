# -*- coding: utf-8 -*-
"""Answer-length spread for one items file (his rule 2026-11-21: the right answer can be the longest option,
but only about 1 in 4 times per topic).   python lenspread.py items-<exam>-<unit>.py [-v]
Prints how many multiple-choice questions have the right answer as the single longest option, the target (25%),
how many to change, and with -v every such question (stem start, right-answer length, longest distractor length)."""
import re, runpy, sys
f = sys.argv[1]
m = runpy.run_path(f)
items = [t for k, v in m.items() if "ITEMS" in k and isinstance(v, list) for t in v]
tag = lambda s: re.sub(r"<[^>]*>", "", str(s))
hits, n = [], 0
for t in items:
    if t[1] != "mc" or not t[4]:
        continue
    ln = [len(tag(o)) for o in t[3]]
    n += 1
    c = t[4][0]
    if ln[c] == max(ln) and ln.count(max(ln)) == 1:
        hits.append((t[2], ln[c], max(l for i, l in enumerate(ln) if i != c)))
print("%s: right answer longest in %d of %d MC (%.0f%%); target ~25%% = %d; change %d"
      % (f, len(hits), n, 100 * len(hits) / max(n, 1), round(.25 * n), max(0, len(hits) - round(.25 * n))))
if "-v" in sys.argv:
    for q, a, b in hits:
        print("  right %3d vs next %3d | %s" % (a, b, q[:110]))
