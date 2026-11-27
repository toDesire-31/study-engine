# -*- coding: utf-8 -*-
"""QUESTION RULES, enforced by the builder (his ask 2026-11-17: "apply question making rules to drill engine").

build-drill.py and build-carry.py run every finished question through check() inside render_html, so no drill can be
written that breaks the question rules in DRILL PROMPT.txt ("THE QUESTIONS"). Chain items (ty 'chain') are checked by
chainlib.py instead.

  fix(items)          applied first, changes only wording the rules dictate:
                        select-all stem without "Select all" -> " Select all that apply." appended (NCLEX wording)
  check(items, cfg)   returns (stops, warns). The builder STOPS on any stop:
                        source wording in a stem ("in the study guide", "from class", "the lecture"...)
                        a "From:" headline in a stem (every question is one section)
                        a wrong multiple-choice / select-all / cloze option with no "Why not" line
                        "all of the above" / "none of the above"
                        a sequence ("in order", "earliest first", "sequence") asked as select-all / multiple choice with
                          every option keyed right (it must be a put-in-order question)
                        a stem that asks for a trade / brand name (trade names are drilled only in the Speed round)
                      and only WARNS (verbatim source questions keep their options, so these can be legitimate):
                        right answer noticeably the longest option (over 1.5x the median)
                        per topic, right answer the single longest in over 35% / under 10% of MC (2026-11-21)
                        a drug-class label in an option, e.g. "omeprazole (proton pump inhibitor)"
                        multiple choice with fewer than 4 options (5 expected when 4 real distractors exist)
                        a typed dosage stem that does not state the rounding rule (2026-11-17)
                        select-all with every option right
                        two stems that differ only in case or punctuation
  A stop that is truly right for one question (an instructor's own wording) goes in the config's "rule_exempt":
  a list of exact stems. Use it rarely; never for a question you wrote.

  python qrules.py "<built drill.html>"   checks an already-built drill without rebuilding it.
"""
import json
import re
import statistics
import sys
from collections import Counter

_tag = lambda s: re.sub(r"<[^>]*>", "", str(s))
_norm = lambda s: re.sub(r"\W+", " ", _tag(s).lower()).strip()

SRC = re.compile(r"in your course|from class|the lecture|on your slide|as the course defines|the reading|the article"
                 r"|the worksheet|in-class activity|study guide|the textbook says|according to the (?:text|slides?|statement)"
                 r"|as described in|based on the (?:ranges|chart|table|slides?) in|from the comparison", re.I)
FROM = re.compile(r"(^|<br\s*/?>|\n)\s*(<[^>]+>\s*)*From:", re.I)
ALLNONE = re.compile(r"\b(all|none|both) of the (above|these|options)\b", re.I)
SEQ = re.compile(r"\bin (the correct |the right )?order\b|\bearliest first\b|\bput (these|the)\b.*\border\b|\bsequence\b", re.I)
TRADE = re.compile(r"\b(trade|brand)[- ]name\b", re.I)
CLASS = re.compile(r"\([^)]*\b(inhibitors?|blockers?|agonists?|antagonists?|diuretics?|statins?|glycosides?|"
                   r"antiarrhythmics?|anticoagulants?|benzodiazepines?|antihistamines?|bronchodilators?|"
                   r"corticosteroids?|nitrates?|vasodilators?)\b[^)]*\)", re.I)


def fix(items):
    """Wording the rules dictate. Returns how many stems were changed."""
    n = 0
    for it in items:
        if it.get("ty") == "sata" and not it.get("bt") and not it.get("hl") and "select all" not in _tag(it["q"]).lower():
            it["q"] = it["q"].rstrip() + " Select all that apply."
            n += 1
    return n


def check(items, cfg=None):
    exempt = set((cfg or {}).get("rule_exempt") or [])
    stops, warns = [], []
    seen = Counter(_norm(it["q"]) for it in items if it.get("ty") != "chain" and not it.get("ret"))
    dup = set()
    for n, it in enumerate(items):
        ty, q = it.get("ty"), it.get("q", "")
        if ty == "chain" or it.get("ret"):
            continue
        tag = "i%d %s: %s" % (n, ty, _tag(q)[:70])
        S = (lambda m: stops.append("%s\n      -> %s" % (tag, m))) if q not in exempt else (lambda m: None)
        W = lambda m: warns.append("%s\n      -> %s" % (tag, m))
        if SRC.search(_tag(q)):
            S("source wording in the stem (ask about the content itself; the source goes at the end of the explanation)")
        if FROM.search(q):
            S('a "From:" line in the stem (one section: scenario and ask together)')
        if TRADE.search(_tag(q)):
            S("the stem asks for a trade/brand name (trade names are drilled only in the Speed round)")
        if ty == "case":                                   # NGN case study: every part follows the same rules
            for k, pt in enumerate(it.get("o") or []):
                po, pc, px = pt.get("o") or [], pt.get("c"), pt.get("x") or {}
                miss = [t for i, t in enumerate(po) if i != pc and not str(px.get(t, "")).strip()]
                if miss:
                    S("case part %d: wrong option(s) with no Why-not line: %s" % (k + 1, "; ".join(_tag(t)[:40] for t in miss)))
                if SRC.search(_tag(pt.get("q", ""))):
                    S("case part %d: source wording in the question" % (k + 1))
                if any(ALLNONE.search(_tag(t)) for t in po):
                    S('case part %d: "all/none of the above" option' % (k + 1))
        if ty == "num" and not re.search(r"\bround", _tag(q), re.I):
            W("typed dosage stem does not state the rounding rule (add e.g. 'Round to the nearest tenth.' if you wrote it)")
        o, c = it.get("o") or [], it.get("c") or []
        if ty in ("mc", "sata", "cloze"):
            x = it.get("x") or {}
            miss = [t for k, t in enumerate(o) if k not in c and not str(x.get(t, "")).strip()]
            if miss:
                S("wrong option(s) with no Why-not line: " + "; ".join(_tag(t)[:40] for t in miss))
            if any(ALLNONE.search(_tag(t)) for t in o):
                S('"all/none of the above" option')
            if SEQ.search(_tag(q)) and len(c) == len(o):
                S("a sequence asked as %s with every option right: make it a put-in-order question" % ty)
            elif ty == "sata" and len(c) == len(o):
                W("select-all with every option right (no distractor)")
            if ty == "mc":
                if len(o) < 4:
                    W("multiple choice with only %d options" % len(o))
                ln = [len(_tag(t)) for t in o]
                m = statistics.median(ln) if ln else 0
                if m and c and ln[c[0]] == max(ln) and ln[c[0]] / m > 1.5:
                    W("right answer is the long one (%.1fx the median): lengthen the distractors if you wrote it" % (ln[c[0]] / m))
            if any(CLASS.search(_tag(t)) for t in o) and not CLASS.search(_tag(q)):
                W("drug-class label in an option (only when the source question shows it)")
        k = _norm(q)
        if seen[k] > 1 and k not in dup:
            dup.add(k)
            W("same stem as another question (differs only in case/punctuation)")
    # LENGTH SPREAD (his rule 2026-11-21): the right answer may be the longest option, just not most of the time.
    # Per topic, the right answer should be the single longest option about as often as any other option
    # (~1 in 4 with 4 options). Warn when a topic is over 35% (longest = a giveaway) or under 10% (never longest is a
    # tell too). The per-question 1.5x warning above still flags a right answer that stands far out from the rest.
    per = {}
    for it in items:
        o, c = it.get("o") or [], it.get("c") or []
        if it.get("ty") != "mc" or not c or len(o) < 3:
            continue
        ln = [len(_tag(t)) for t in o]
        p = per.setdefault(it.get("u", "?"), [0, 0])
        p[1] += 1
        p[0] += ln[c[0]] == max(ln) and ln.count(max(ln)) == 1
    for u, (a, n) in sorted(per.items()):
        if n >= 8 and (a / n > .35 or a / n < .10):
            warns.append("topic %s\n      -> right answer is the longest option in %d of %d multiple choice (%.0f%%; aim for about 25%%): %s"
                         % (u, a, n, 100 * a / n, "shorten some right answers or lengthen distractors" if a / n > .35
                            else "let the right answer be the longest now and then"))
    return stops, warns


def enforce(items, cfg=None, label="drill"):
    """fix + check; exits on any stop. Used by build-drill.render_html."""
    nfix = fix(items)
    stops, warns = check(items, cfg)
    if stops:
        sys.exit("QUESTION RULES: %d question(s) break a rule (fix them, or list a verbatim instructor stem in the "
                 "config's \"rule_exempt\"):\n  " % len(stops) + "\n  ".join(stops))
    kinds = Counter(w.split("-> ")[-1].split(" (")[0].split(":")[0] for w in warns)
    print("question rules: all pass%s; %d warning(s)%s" % (
        (", 'Select all that apply.' added to %d stem(s)" % nfix) if nfix else "", len(warns),
        (" " + json.dumps(dict(kinds), ensure_ascii=False)) if warns else ""))
    return nfix, warns


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    h = open(sys.argv[1], encoding="utf-8").read()
    I, _ = json.JSONDecoder().raw_decode(h[re.search(r"const ITEMS\s*=\s*", h).end():])
    nfix = fix(I)
    stops, warns = check(I)
    print("%d items | would add 'Select all that apply.' to %d | %d stop(s), %d warning(s)" % (len(I), nfix, len(stops), len(warns)))
    for s in stops:
        print("STOP " + s)
    if "-v" in sys.argv:
        for w in warns:
            print("warn " + w)
    else:
        print("warnings by kind:", dict(Counter(w.split("-> ")[-1].split(" (")[0].split(":")[0] for w in warns)))
