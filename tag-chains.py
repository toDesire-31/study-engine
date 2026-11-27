# -*- coding: utf-8 -*-
"""Tag existing questions to layer chains (2026-11-16).   python tag-chains.py config-carry.json
Reads the questions from the config's built drill and writes the config's "chain_tags" file:
    TAGS = {exact stem: (chain id, layer 1-4)}
A question goes to the chain whose key words (kw in the chains file) appear in its stem or its correct answer;
pharm chains only tag pharm units and non-pharm chains only their own course. The layer is a first guess from the
wording of the stem (mechanism = 2, effect / finding = 3, nurse action / teaching = 4, body = 1). The file is plain
and can be corrected by hand: a line edited there wins, because re-running this script keeps existing entries
(pass --fresh to start over).
"""
import json, os, re, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
CH = runpy.run_path(os.path.join(HERE, cfg["chains"]))["CHAINS"]
h = open(cfg["out"], encoding="utf-8").read()
ITEMS = json.JSONDecoder().raw_decode(h[re.search(r"const ITEMS\s*=\s*", h).end():])[0]
out_p = os.path.join(HERE, cfg["chain_tags"])
old = runpy.run_path(out_p)["TAGS"] if os.path.exists(out_p) and "--fresh" not in sys.argv else {}
plain = lambda s: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", str(s))).lower()
course = lambda u: re.match(r"[A-Za-z]+", u).group(0)


def layer(stem, k):
    s = plain(stem)
    if k == "p":
        if re.search(r"mechanism|how does|works? by|blocks?\b|inhibit|classif|action of|describes the action", s): return 2
        if re.search(r"nurse|teach|instruct|priority|first|report|hold|notify|monitor|administer|question|intervention|understanding|action", s): return 4
        if re.search(r"adverse|side effect|expect|finding|indicat|effect|toxic|risk|sign|symptom|response|result", s): return 3
        return 1 if re.search(r"normal|function|hormone|physiolog", s) else 3
    if re.search(r"evaluat|effective|understanding|goal was met|outcome was", s): return 4
    if re.search(r"action|first|best|should the nurse|response|priority|next", s): return 3
    if re.search(r"finding|statement by|assess|observ|notes|reports", s): return 2
    return 1


TAGS, by = dict(old), {}
for it in ITEMS:
    if it.get("ty") == "chain" or it.get("ret") or it["q"] in TAGS: continue
    cor = it.get("o") if it.get("ty") in ("mc", "cloze", "sata") else []
    text = plain(it["q"]) + " | " + plain(" ".join(str(cor[i]) for i in it.get("c", []) if isinstance(i, int) and i < len(cor)))
    best = None
    for c in CH:
        if (c["k"] == "p") != (course(it["u"]) == "PH") or (c["k"] == "n" and course(c["u"]) != course(it["u"])): continue
        n = sum(len(re.findall(r"(?<![a-z])" + re.escape(k.lower()), text)) for k in c["kw"])
        pos = min([text.find(k.lower()) for k in c["kw"] if k.lower() in text] or [10 ** 6])
        if n and (best is None or (n, -pos) > (best[0], -best[1])): best = (n, pos, c)
    if best:
        TAGS[it["q"]] = (best[2]["id"], layer(it["q"], best[2]["k"]))
for cid, l in TAGS.values(): by[cid] = by.get(cid, 0) + 1
with open(out_p, "w", encoding="utf-8") as f:
    f.write('# -*- coding: utf-8 -*-\n"""Questions tagged to layer chains: exact stem -> (chain id, layer 1-4). Written by tag-chains.py;\nedit a line by hand to correct it (re-running keeps what is here)."""\nTAGS = {\n')
    for q, t in TAGS.items(): f.write("    %s: %r,\n" % (json.dumps(q, ensure_ascii=False), tuple(t)))
    f.write("}\n")
nq = sum(1 for i in ITEMS if i.get("ty") != "chain" and not i.get("ret"))
print("tagged %d of %d questions | by layer %s | chains with no question: %s" % (
    len(TAGS), nq, {l: sum(1 for t in TAGS.values() if t[1] == l) for l in (1, 2, 3, 4)}, [c["id"] for c in CH if c["id"] not in by]))
