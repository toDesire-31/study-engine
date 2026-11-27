# -*- coding: utf-8 -*-
"""
Generic builder for the recall drill engine.

    python build-drill.py my-config.json

Reads a tab-separated Quizlet-style deck (front<TAB>back), optionally merges
hand-written items from Python files, applies deck and item overrides, and
writes a self-contained HTML drill. See README.txt for the config fields and
the item formats.
"""
import html as _h, json, os, re, sys, importlib.util
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TYPES = ("mc", "sata", "cloze", "fill", "order", "tf", "blanks")
# NGN item types (2026-11-17). The builder turns them into what the template draws: grid -> fill (gr), bowtie and
# highlight -> sata (bt / hl), case -> case. Every NGN item gets ng = 1 (kept out of exam mode and the pre-test).
NGN_TYPES = ("grid", "bowtie", "highlight", "case")
BOWTIE_LABELS = ["Actions to take", "Condition most likely experiencing", "Parameters to monitor"]


def _module(path):
    if not os.path.isabs(path):
        path = os.path.join(HERE, path)
    spec = importlib.util.spec_from_file_location("drill_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, path


def _as_list(paths):
    if not paths:
        return []
    return [paths] if isinstance(paths, str) else list(paths)


def load_items(paths):
    """Import one .py file (or a list of them) and return every ITEMS* list, merged."""
    out = []
    for path in _as_list(paths):
        mod, path = _module(path)
        found = []
        for name in sorted(dir(mod)):
            if name.startswith("_") or not name.isupper() or "ITEMS" not in name:
                continue
            val = getattr(mod, name)
            if isinstance(val, (list, tuple)):
                found.extend(val)
        if not found:
            sys.exit("no items found in %s - the list must be a module-level UPPERCASE "
                     "name containing 'ITEMS', e.g. ITEMS, ITEMS2, PITEMS" % path)
        out.extend(found)
    return out


def load_dicts(paths, name):
    """Merge the module-level dict called `name` from each file (later files win)."""
    merged = {}
    for path in _as_list(paths):
        mod, path = _module(path)
        d = getattr(mod, name, None)
        if not isinstance(d, dict):
            sys.exit("%s must define a module-level dict called %s" % (path, name))
        merged.update(d)
    return merged


def _plain(s):
    """Guide/card HTML -> lower-case text for matching: no tags, entities, flags or blank brackets."""
    s = re.sub(r"\{flag(?::[^}]*)?\}|\{fig:[^}]*\}", " ", s)
    s = _h.unescape(re.sub(r"<[^>]+>", " ", s.replace("[[", " ").replace("]]", " ")))
    for a, b in (("\u2013", "-"), ("\u2014", "-"), ("\u2212", "-"), ("\u2019", "'"), ("\u2018", "'"),
                 ("\u201c", '"'), ("\u201d", '"'), ("\u00a0", " "), ("\u2082", "2"), ("\u2083", "3")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip().lower()


_STOP = set("the and for with not are was but its can has have that this from into than then them they their "
            "you your who what when how one all any each".split())


def _missing_words(fact, words):
    """Key words of a bolded card fact that its guide sections never use (matched on the first 5 letters, so
    inhibits ~ inhibiting; numbers must match exactly). Empty = the guide backs the fact."""
    out = []
    for w in re.findall(r"[a-z0-9]+", _plain(fact)):
        if w in _STOP or (len(w) < 3 and not w.isdigit()):
            continue
        if w.isdigit() or len(w) <= 5:
            ok = w in words
        else:
            ok = any(x.startswith(w[:5]) for x in words)
        if not ok:
            out.append(w)
    return out


def readme_html(cfg, here):
    """The shared Read me (readme-study-system.html) for one page: here = "drill" or "guide". The other tool's
    name becomes a link to its artifact (config "url" = the drill's, "guide"."url" = the guide's)."""
    txt = open(os.path.join(HERE, "readme-study-system.html"), encoding="utf-8").read()
    txt = re.sub(r"<!--.*?-->\s*", "", txt, count=1, flags=re.S)
    g = cfg.get("guide") or {}

    def name(kind, label, url):
        if kind == here:
            return "<b>%s</b> (this page)" % label
        return '<a href="%s" target="_blank" rel="noopener"><b>%s</b></a>' % (url, label) if url else "<b>%s</b>" % label
    return (txt.replace("{{DRILL}}", name("drill", cfg["title"], cfg.get("url", "")))
               .replace("{{GUIDE}}", name("guide", g.get("name", "Study Guide"), g.get("url", ""))))


def load_guide(g):
    """The exam's Mastery Study Guide sources -> {section id: {"n": "5.3 Antihistamines", "key": [html], "txt": plain}}.
    A section runs from its <h2 id> to the next <h2 id> or unit; its Key ideas box (if it has its own) comes along."""
    raw = "\n".join(open(p if os.path.isabs(p) else os.path.join(HERE, p), encoding="utf-8").read() for p in g["src"])
    parts = re.split(r'(<h2 id="[^"]+">.*?</h2>|<section class="unit")', raw)
    secs, cur = {}, None
    for part in parts:
        mo = re.match(r'<h2 id="([^"]+)">(.*?)</h2>', part or "")
        if mo:
            title = re.sub(r"<[^>]+>|\{flag(?::[^}]*)?\}", "", mo.group(2))
            cur = secs[mo.group(1)] = {"n": re.sub(r"\s+", " ", _h.unescape(title)).strip(), "html": ""}
        elif part and part.startswith("<section"):
            cur = None
        elif cur is not None and part:
            cur["html"] += part
    for s in secs.values():
        k = re.search(r'<div class="box key"[^>]*>(.*?)</div>', s["html"], re.S)
        lis = re.findall(r"<li>(.*?)</li>", k.group(1), re.S) if k else []
        s["key"] = [re.sub(r"\[\[(.+?)\]\]", r"<b>\1</b>", re.sub(r"\{flag(?::[^}]*)?\}", "", x)).strip() for x in lis]
        s["txt"] = _plain(s["n"] + " " + s.pop("html"))
    return secs


def unit_assigner(cfg):
    """Return f(line_number, front, back) -> unit id."""
    ranges = cfg.get("unit_ranges")
    keywords = cfg.get("unit_keywords")
    default = cfg.get("default_unit") or cfg["units"][0]["id"]

    if ranges:
        def by_range(n, front, back):
            for a, b, u in ranges:
                if a <= n <= b:
                    return u
            return default
        return by_range

    if keywords:
        pairs = [(u, [w.lower() for w in ws]) for u, ws in keywords.items()]
        def by_keyword(n, front, back):
            t = (front + " " + back).lower()
            best, score = default, 0
            for u, ws in pairs:
                s = sum(1 for w in ws if w in t)
                if s > score:
                    best, score = u, s
            return best
        return by_keyword

    return lambda n, front, back: default


def validate_item(u, ty, q, o, c, w, valid, remap, where="", extra=None):
    """Check one item and return it as the dict the template uses. Exits with a clear message on error."""
    tag = (where + ": " if where else "") + str(q)[:60]
    u = remap.get(u, u)
    if u not in valid:
        sys.exit("item uses unit %r which is not in config units %s (%s)" % (u, sorted(valid), tag))
    extra = dict(extra or {})
    if ty in NGN_TYPES:
        return validate_ngn(u, ty, q, o, c, w, extra, tag)
    if extra:
        sys.exit("only NGN items (grid, bowtie, highlight, case) take a 7th field: " + tag)
    if ty not in TYPES:
        sys.exit("unknown item type %r (use %s): %s" % (ty, ", ".join(TYPES), tag))
    if ty == "tf":
        if len(c) != 1 or not (c[0] is True or c[0] is False or c[0] in (0, 1)):
            sys.exit("tf item correct must be [True] or [False]: " + tag)
        c = [bool(c[0])]
        o = []
    elif ty == "blanks":
        n = q.count("______")
        if not (2 <= n <= 4):
            sys.exit("blanks item needs 2-4 blanks (six underscores each), found %d: %s" % (n, tag))
        if len(c) != n:
            sys.exit("blanks item has %d blanks but %d correct indices: %s" % (n, len(c), tag))
        if any(not isinstance(i, int) or not (0 <= i < len(o)) for i in c):
            sys.exit("blanks item correct index out of range: " + tag)
        if len(o) < n + 2 or len(set(o)) != len(o):
            sys.exit("blanks item needs a word bank of distinct entries, at least 2 more than blanks: " + tag)
    elif ty == "order":
        if not (3 <= len(o) <= 8):
            sys.exit("order item needs 3-8 steps, got %d: %s" % (len(o), tag))
    elif ty == "fill":
        if len(o) != 2 or not isinstance(o[0], list) or not isinstance(o[1], list):
            sys.exit("fill item options must be [rowPrompts, sharedOptions]: " + tag)
        if not (3 <= len(o[0]) <= 4):
            sys.exit("fill item needs 3-4 rows, got %d: %s" % (len(o[0]), tag))
        if len(c) != len(o[0]) or any(not (0 <= i < len(o[1])) for i in c):
            sys.exit("fill item correct-index list is wrong: " + tag)
    else:
        if not c or any(not (0 <= i < len(o)) for i in c):
            sys.exit("item correct index out of range: " + tag)
        if len(set(o)) != len(o):
            sys.exit("item has duplicate options: " + tag)
        if ty == "sata" and len(c) < 2:
            sys.exit("sata item needs 2+ correct answers: " + tag)
    return {"u": u, "ty": ty, "q": q, "o": o, "c": c, "w": w}


def _ex(ex, tag):
    """Exhibit tabs: [[tab name, html], ...]."""
    if ex is None:
        return None
    if not isinstance(ex, (list, tuple)) or not all(isinstance(t, (list, tuple)) and len(t) == 2 for t in ex):
        sys.exit("ex must be a list of [tab name, html] pairs: " + tag)
    return [[str(a), str(b)] for a, b in ex]


def validate_ngn(u, ty, q, o, c, w, extra, tag):
    """NGN items (his ask 2026-11-17). Formats (7th tuple field = extras dict, optional):
      grid       o = [rows (3-6), columns (2-4)], c = column index per row          extras: ex
      bowtie     o = [left (actions, 3+), middle (conditions, 3+), right (3+)],
                 c = [[2 left], [1 middle], [2 right]] indices in each list         extras: ex, L (3 column labels)
      highlight  o = passage with [[phrase]] marks, c = the right phrases (text or index)   extras: ex
      case       o = [part, ...] (3-6), each {"s": step, "q", "o": 4 options, "c": index, "x": {wrong: why},
                 "ex": [[tab, html]] added at that part}; c = []                    extras: ex (start data)"""
    out = {"u": u, "q": q, "w": w, "ng": 1}
    ex = _ex(extra.pop("ex", None), tag)
    if ex:
        out["ex"] = ex
    xw = extra.pop("x", None)          # bowtie / highlight: {wrong option: why not}, same as an EXPLAIN entry
    if ty == "grid":
        if len(o) != 2 or not isinstance(o[0], list) or not isinstance(o[1], list):
            sys.exit("grid options must be [rows, columns]: " + tag)
        if not (3 <= len(o[0]) <= 6) or not (2 <= len(o[1]) <= 4):
            sys.exit("grid needs 3-6 rows and 2-4 columns: " + tag)
        if len(c) != len(o[0]) or any(not isinstance(i, int) or not (0 <= i < len(o[1])) for i in c):
            sys.exit("grid correct must give one column index per row: " + tag)
        out.update(ty="fill", o=[list(o[0]), list(o[1])], c=list(c), gr=1)
    elif ty == "bowtie":
        if len(o) != 3 or any(not isinstance(g, list) or len(g) < 3 for g in o):
            sys.exit("bowtie options must be [left list, middle list, right list], 3+ each: " + tag)
        if len(c) != 3 or [len(x) for x in c] != [2, 1, 2]:
            sys.exit("bowtie correct must be [[2 left], [1 middle], [2 right]]: " + tag)
        flat, fc, off = [], [], 0
        for g, picks in zip(o, c):
            if any(not (0 <= i < len(g)) for i in picks) or len(set(picks)) != len(picks):
                sys.exit("bowtie correct index out of range: " + tag)
            fc += [off + i for i in picks]
            flat += list(g)
            off += len(g)
        if len(set(flat)) != len(flat):
            sys.exit("bowtie has duplicate options: " + tag)
        L = extra.pop("L", BOWTIE_LABELS)
        if len(L) != 3:
            sys.exit("bowtie L must be 3 column labels: " + tag)
        out.update(ty="sata", o=flat, c=fc, bt={"L": list(L), "n": [len(g) for g in o]})
    elif ty == "highlight":
        ph = re.findall(r"\[\[(.+?)\]\]", o if isinstance(o, str) else "")
        if len(ph) < 4:
            sys.exit("highlight needs a passage with 4+ [[phrases]]: " + tag)
        if len(set(ph)) != len(ph):
            sys.exit("highlight phrases must be different from each other: " + tag)
        ci = []
        for x in c:
            i = x if isinstance(x, int) else (ph.index(x) if x in ph else -1)
            if not (0 <= i < len(ph)):
                sys.exit("highlight answer %r is not a [[phrase]] in the passage: %s" % (x, tag))
            ci.append(i)
        if not ci or len(ci) == len(ph):
            sys.exit("highlight needs some right and some wrong phrases: " + tag)
        out.update(ty="sata", o=ph, c=sorted(set(ci)), hl=o)
    else:  # case
        if not isinstance(o, list) or not (3 <= len(o) <= 6):
            sys.exit("case needs 3-6 parts: " + tag)
        parts = []
        for k, pt in enumerate(o):
            pq, po, pc = pt.get("q"), pt.get("o"), pt.get("c")
            if not pq or not isinstance(po, list) or len(po) != 4 or len(set(po)) != 4:
                sys.exit("case part %d needs q and exactly 4 different options: %s" % (k + 1, tag))
            if not isinstance(pc, int) or not (0 <= pc < 4):
                sys.exit("case part %d correct must be an index 0-3: %s" % (k + 1, tag))
            x = dict(pt.get("x") or {})
            bad = [t for t in x if t not in po or po.index(t) == pc]
            if bad:
                sys.exit("case part %d: why-not given for something that is not a wrong option: %s" % (k + 1, bad))
            p2 = {"s": pt.get("s", ""), "q": pq, "o": list(po), "c": pc, "x": x}
            pex = _ex(pt.get("ex"), tag)
            if pex:
                p2["ex"] = pex
            parts.append(p2)
        out.update(ty="case", o=parts, c=[])
    if xw:
        if out["ty"] != "sata":
            sys.exit("x (why-not lines) in extras only for bowtie / highlight; a case part keeps its own x: " + tag)
        wrong = [t for k, t in enumerate(out["o"]) if k not in out["c"]]
        bad = [t for t in xw if t not in wrong]
        if bad:
            sys.exit("NGN x given for something that is not a wrong option: %s -> %s" % (tag, bad))
        out["x"] = dict(xw)
    if extra:
        sys.exit("unknown NGN extras %s: %s" % (sorted(extra), tag))
    return out


def embed_images(x, base):
    """{img:path} anywhere in the text -> an embedded picture (his ask 2026-11-17: slide figures, whiteouts made with
    whiteout.py, simple diagrams). Paths are relative to the engine folder unless absolute."""
    import base64, mimetypes
    def one(m):
        p = m.group(1).strip()
        f = p if os.path.isabs(p) else os.path.join(base, p)
        if not os.path.exists(f):
            sys.exit("image not found: %s" % f)
        data = open(f, "rb").read()
        if len(data) > 600_000:
            print("WARNING image over 600 KB (shrink it): %s" % p)
        mt = mimetypes.guess_type(f)[0] or "image/png"
        return '<img class="qimg" alt="" src="data:%s;base64,%s">' % (mt, base64.b64encode(data).decode())
    if isinstance(x, str):
        return re.sub(r"\{img:([^}]+)\}", one, x) if "{img:" in x else x
    if isinstance(x, list):
        return [embed_images(v, base) for v in x]
    if isinstance(x, tuple):
        return tuple(embed_images(v, base) for v in x)
    if isinstance(x, dict):
        return {k: embed_images(v, base) for k, v in x.items()}
    return x


def apply_item_override(t, ov):
    """Item override: {"q": new stem, "right": new correct text (mc/cloze), "wrong": [new wrong options]}.
    For mc/cloze the result is [correct] + wrong; for sata the correct options are kept and the wrong ones
    replaced. The engine re-places the correct answer on every draw, so order here does not matter."""
    u, ty, q, o, c, w = t
    if ty not in ("mc", "cloze", "sata"):
        sys.exit("item override only applies to mc, cloze and sata: " + q[:60])
    rights = [o[i] for i in c]
    if "right" in ov:
        if ty == "sata":
            sys.exit("'right' cannot be used on a sata override: " + q[:60])
        rights = [ov["right"]]
    wrong = list(ov.get("wrong", [x for i, x in enumerate(o) if i not in c]))
    clash = set(wrong) & set(rights)
    if clash:
        sys.exit("override lists a correct answer as wrong (%s): %s" % (sorted(clash), q[:60]))
    if ty in ("mc", "cloze") and "wrong" in ov and len(wrong) < 3:
        sys.exit("mc override needs at least 3 wrong options: " + q[:60])
    o2 = rights + wrong
    c2 = list(range(len(rights)))
    return (u, ty, ov.get("q", q), o2, c2, ov.get("w", w))


def render_html(cfg, cards, qcards, items, concepts_out, guide_out, pretest, high_roi, readme):
    """Fill drill-template.html. build-carry.py uses this too."""
    # QUESTION RULES (2026-11-17): every finished question goes through qrules.py (stops the build on a broken rule,
    # adds "Select all that apply." where missing). Runs here so build-drill and build-carry both get it.
    sys.path.insert(0, HERE)
    import qrules
    qrules.enforce(items, cfg)
    tpl = open(os.path.join(HERE, "drill-template.html"), encoding="utf-8").read()
    html = (tpl
            .replace("/*__HIGHROI__*/[]", json.dumps(high_roi, ensure_ascii=False))
            .replace("/*__SPACEDAYS__*/[1,3,7]", json.dumps(cfg.get("space_days", [1, 3, 7])))
            .replace("/*__DAILYCAP__*/0", json.dumps(cfg.get("daily_cap", 0)))
            .replace("/*__SIDEUNITS__*/[]", json.dumps(cfg.get("side_units", [])))
            .replace("/*__SIDEEXAM__*/0", json.dumps(cfg.get("side_exam", 0)))
            .replace("/*__SIDENOTE__*/''", json.dumps(cfg.get("side_note", ""), ensure_ascii=False))
            .replace("/*__TRADE__*/{}", json.dumps(load_dicts(cfg.get("trade_names"), "TRADE"), ensure_ascii=False))   # speed round
            .replace("/*__LPNOTE__*/''", json.dumps(cfg.get("last_pass_note", ""), ensure_ascii=False))
            .replace("/*__EXAMDATE__*/''", json.dumps(cfg.get("exam_date", ""), ensure_ascii=False))
            .replace("/*__REVIEWDAYS__*/null", json.dumps(cfg.get("review_days")))
            .replace("/*__REVIEWMODE__*/''", json.dumps(cfg.get("review_mode", "")))
            .replace("/*__PRETEST__*/{}", json.dumps(pretest, ensure_ascii=False))
            .replace("/*__CARDS__*/",  json.dumps(cards,  ensure_ascii=False))
            .replace("/*__QCARDS__*/", json.dumps(qcards, ensure_ascii=False))
            .replace("/*__ITEMS__*/",  json.dumps(items,  ensure_ascii=False))
            .replace("/*__UNITS__*/",  json.dumps(cfg["units"], ensure_ascii=False))
            .replace("/*__CONCEPTS__*/[]", json.dumps(concepts_out, ensure_ascii=False))
            .replace("/*__GUIDE__*/null", json.dumps(guide_out, ensure_ascii=False))
            .replace("/*__README__*/''", json.dumps(readme, ensure_ascii=False))
            .replace("<title>Skills Exam 2 Recall Drill</title>",
                     "<title>%s</title>" % cfg["title"])
            .replace("Skills · Exam 2 · Active recall",
                     cfg.get("eyebrow", cfg["title"]))
            .replace("const KEY='skills-exam2-drill-v1'",
                     "const KEY='%s'" % cfg["storage_key"]))

    for leftover in ("/*__CARDS__*/", "/*__QCARDS__*/", "/*__ITEMS__*/", "/*__UNITS__*/"):
        if leftover in html:
            sys.exit("template placeholder was not replaced: " + leftover)
    return html


def main(cfg_path):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    for required in ("title", "storage_key", "units", "out"):
        if required not in cfg:
            sys.exit("config is missing required field: " + required)

    unit_of = unit_assigner(cfg)
    mode = cfg.get("deck_mode", "term")          # "term" or "qa"
    max_opt = int(cfg.get("max_answer_len", 170))
    max_recall = int(cfg.get("max_recall_len", 260))
    remap = cfg.get("unit_remap", {})
    valid = {u["id"] for u in cfg["units"]}

    # deck overrides: front text -> None (leave out: a hand-written item already covers it)
    #                              or an item tuple (unit or None, type, question, options, correct, why)
    # A card that is left out or converted KEEPS its position, so saved progress stays attached to it.
    deck_ov = load_dicts(cfg.get("deck_overrides"), "DECK")
    used_deck = set()

    def deck_fix(entry, front):
        if front not in deck_ov:
            return entry
        used_deck.add(front)
        spec = deck_ov[front]
        if spec is None:
            entry["x"] = 1
            return entry
        if len(spec) != 6:
            sys.exit("deck override must be None or a 6-tuple (unit, type, question, options, correct, why): " + front[:60])
        u, ty, q, o, c, w = spec
        entry["it"] = validate_item(u or entry["u"], ty, q, o, c, w, valid, remap, "deck override")
        entry["u"] = entry["it"]["u"]
        return entry

    cards, qcards = [], []
    deck = cfg.get("deck")
    if deck:
        lines = [l for l in open(deck, encoding="utf-8").read().splitlines() if l.strip()]
        expected = cfg.get("expect_lines")
        if expected and len(lines) != expected:
            sys.exit("deck has %d rows but config expects %d — fix the deck or the "
                     "unit_ranges before building" % (len(lines), expected))
        for n, line in enumerate(lines, 1):
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            front, back = parts[0], parts[1]
            rationale = parts[2] if len(parts) > 2 else ""
            u = unit_of(n, front, back)
            if mode == "term" and front.rstrip().endswith("?"):
                if len(back) <= max_recall:
                    qcards.append(deck_fix({"q": front, "a": back, "u": u}, front))
                continue
            if len(back) > max_opt:
                continue
            kind = "qa" if mode == "qa" else (
                "affix" if (front.startswith("-") or front.endswith("-")) else "word")
            card = {"t": front, "d": back, "u": u, "k": kind}
            if rationale:
                card["r"] = rationale[:400]
            cards.append(deck_fix(card, front))
    unused = set(deck_ov) - used_deck
    if unused:
        sys.exit("deck overrides that match no deck card (check the exact front text):\n  " +
                 "\n  ".join(sorted(k[:80] for k in unused)))

    # item overrides: exact question stem -> {"q", "right", "wrong", "w"} (see apply_item_override)
    item_ov = load_dicts(cfg.get("item_overrides"), "OVERRIDES")
    used_items = Counter()
    raw_items = load_items(cfg.get("items_module"))
    items = []
    for t in raw_items:
        if len(t) not in (6, 7):
            sys.exit("item tuple must have 6 fields (unit, type, question, options, "
                     "correct, why), or 7 for an NGN item (+ extras); got %d in: %r" % (len(t), t[:2]))
        extra = t[6] if len(t) == 7 else None
        t = tuple(t[:6])
        if t[2] in item_ov:
            used_items[t[2]] += 1
            t = apply_item_override(t, item_ov[t[2]])
        items.append(validate_item(*t, valid=valid, remap=remap, extra=extra))
    unused = set(item_ov) - set(used_items)
    if unused:
        sys.exit("item overrides that match no question (check the exact stem):\n  " +
                 "\n  ".join(sorted(k[:80] for k in unused)))
    twice = [k for k, n in used_items.items() if n > 1]
    if twice:
        sys.exit("item overrides that match more than one question:\n  " + "\n  ".join(k[:80] for k in twice))

    # explanations: exact question stem -> {wrong option text: why THAT option is wrong}
    # Shown when that option is picked, above the question's general explanation.
    expl = load_dicts(cfg.get("explanations"), "EXPLAIN")
    used_expl = set()
    explained = total_wrong = 0

    def attach(it):
        nonlocal explained, total_wrong
        if it["ty"] not in ("mc", "cloze", "sata"):
            return
        wrong = [o for k, o in enumerate(it["o"]) if k not in it["c"]]
        total_wrong += len(wrong)
        if it["q"] not in expl:
            return
        used_expl.add(it["q"])
        m = expl[it["q"]]
        bad = [k for k in m if k not in wrong]
        if bad:
            sys.exit("explanation given for something that is not a wrong option of this question:\n  %s\n  -> %s"
                     % (it["q"][:70], bad))
        it["x"] = dict(m)
        explained += len(m)

    for it in items:
        attach(it)
    for x in cards + qcards:
        if x.get("it") and not x.get("x"):
            attach(x["it"])
    unused = set(expl) - used_expl
    if unused:
        sys.exit("explanations that match no question (check the exact stem):\n  " +
                 "\n  ".join(sorted(k[:80] for k in unused)))

    # repaired rationales: WHY = {exact question text: full rationale}, replacing the item's "why"
    why_fix = load_dicts(cfg.get("rationales"), "WHY")
    all_items = items + [x["it"] for x in cards + qcards if x.get("it") and not x.get("x")]
    for stem, w in why_fix.items():
        hits = [it for it in all_items if it["q"] == stem]
        if len(hits) != 1:
            sys.exit("rationales: entry matches %d question(s), must match exactly one:\n  %s" % (len(hits), stem[:90]))
        hits[0]["w"] = w

    # one-question rows of a matching table: ROW_STEMS = {exact table question: {row prompt: "one self-contained question"}}
    # A row is only ever asked on its own when it has one of these; otherwise the full table is shown.
    row_stems = load_dicts(cfg.get("row_stems"), "ROW_STEMS")
    n_rows = 0
    for stem, m in row_stems.items():
        hits = [it for it in all_items if it["q"] == stem and it["ty"] == "fill"]
        if len(hits) != 1:
            sys.exit("row_stems: entry matches %d matching table(s), must match exactly one:\n  %s" % (len(hits), stem[:90]))
        prompts = hits[0]["o"][0]
        bad = [k for k in m if k not in prompts]
        if bad:
            sys.exit("row_stems: row prompt not in this table:\n  %s\n  -> %s" % (stem[:70], bad))
        hits[0]["rs"] = [m.get(p) for p in prompts]
        n_rows += len(m)

    # typed numeric answers (dosage calculation): NUMERIC = {exact question text: {"answer", "unit", "accept", "near"}}
    def to_num(s):
        s = str(s).replace(",", "").strip()
        m = re.match(r"^(\d*)\s*([\u00bd\u00bc\u00be])", s)
        if m:
            return (float(m.group(1)) if m.group(1) else 0.0) + {"\u00bd": .5, "\u00bc": .25, "\u00be": .75}[m.group(2)]
        m = re.match(r"^(\d+(?:\.\d+)?|\.\d+)", s)
        return float(m.group(1)) if m else None
    numeric = load_dicts(cfg.get("numeric"), "NUMERIC")
    for stem, spec in numeric.items():
        hits = [it for it in all_items if it["q"] == stem and it["ty"] in ("mc", "cloze")]
        if len(hits) != 1:
            sys.exit("numeric: entry matches %d multiple-choice question(s), must match exactly one:\n  %s" % (len(hits), stem[:90]))
        it = hits[0]
        keyed = to_num(it["o"][it["c"][0]])
        if keyed is None or abs(keyed - float(spec["answer"])) > 1e-9:
            sys.exit("numeric: answer %r does not match the keyed option %r:\n  %s" % (spec["answer"], it["o"][it["c"][0]], stem[:90]))
        xv = {}
        for k, o in enumerate(it["o"]):
            if k in it["c"]:
                continue
            v = to_num(o)
            if v is not None and it.get("x", {}).get(o):
                xv["%g" % v] = it["x"][o]
        it["n"] = {"a": float(spec["answer"]), "u": spec.get("unit", ""),
                   "acc": {("%g" % float(k)): v for k, v in spec.get("accept", {}).items()},
                   "near": {("%g" % float(k)): v for k, v in spec.get("near", {}).items()}, "xv": xv}
        it["ty"] = "num"

    # last pass: the highest-yield questions for THIS exam, shown as their own section on the setup screen.
    #   last_pass       .py files with LAST_PASS = [exact question text, or a deck card's front]
    #   last_pass_tags  strings found in a question's rationale, e.g. "(SI tutor deck)"
    #   last_pass_note  one sentence on the setup screen saying where the set comes from
    lp_list = []
    for path in _as_list(cfg.get("last_pass")):
        mod, path = _module(path)
        v = getattr(mod, "LAST_PASS", None)
        if not isinstance(v, (list, tuple)):
            sys.exit("%s must define a module-level list called LAST_PASS" % path)
        lp_list.extend(v)
    lp_tags = cfg.get("last_pass_tags", [])
    entries = [(it["q"], it.get("w", ""), it) for it in items]
    for x in cards + qcards:
        if x.get("x"):
            continue
        if x.get("it"):
            entries.append((x["it"]["q"], x["it"].get("w", ""), x))
        else:
            entries.append((x.get("t", x.get("q", "")), x.get("r", ""), x))
    for s in lp_list:
        hits = [e for e in entries if e[0] == s]
        if len(hits) != 1:
            sys.exit("last pass entry matches %s question(s) - it must match exactly one (check the exact text):\n  %s"
                     % (len(hits), s[:90]))
        hits[0][2]["lp"] = 1
    by_tag = 0
    for tag in lp_tags:
        hits = [e for e in entries if tag in e[1]]
        if not hits:
            sys.exit("last_pass_tags: no question's rationale contains %r" % tag)
        for e in hits:
            if not e[2].get("lp"):
                by_tag += 1
            e[2]["lp"] = 1
    # retire (his request 2026-11-07): .py files with RETIRE = [exact question text]. A retired question keeps its
    # slot in ITEMS (ids are positional, so saved progress stays on the right questions) but never enters the pool.
    n_ret = 0
    for path in _as_list(cfg.get("retire")):
        mod, path = _module(path)
        v = getattr(mod, "RETIRE", None)
        if not isinstance(v, (list, tuple)):
            sys.exit("%s must define a module-level list called RETIRE" % path)
        for s in v:
            hits = [it for it in items if it["q"] == s]
            if len(hits) != 1:
                sys.exit("retire entry matches %s question(s) - it must match exactly one:\n  %s" % (len(hits), s[:90]))
            hits[0]["ret"] = 1; hits[0].pop("lp", None); n_ret += 1
    if n_ret:
        print("retired    %d question(s): kept in place for saved progress, never asked" % n_ret)

    # answer proof (2026-11-17): proof = .py files with PROOF = {exact question text: "the line from his materials
    #   that proves the keyed answer (source)"}. written_items = the items files Claude wrote; every live question in
    #   them needs a PROOF line or the build stops. Copied instructor/textbook questions need none.
    proof = load_dicts(cfg.get("proof"), "PROOF")
    for stem, line in proof.items():
        hits = [it for it in all_items if it["q"] == stem]
        if len(hits) != 1:
            sys.exit("proof: entry matches %d question(s), must match exactly one:\n  %s" % (len(hits), stem[:90]))
        if not str(line).strip():
            sys.exit("proof: empty line for:\n  %s" % stem[:90])
    if cfg.get("written_items"):
        wstems = {t[2] for t in load_items(cfg["written_items"])}
        need = [it for it in items if it["q"] in wstems and not it.get("ret")]
        lack = [it["q"] for it in need if it["q"] not in proof]
        if lack:
            sys.exit("ANSWER PROOF missing for %d written question(s): add the line from his materials that proves the "
                     "answer to the config's \"proof\" file (PROOF = {question: line}):\n  " % len(lack) +
                     "\n  ".join(q[:90] for q in lack))
        print("answer proof %d of %d written questions" % (len(need), len(need)))
    elif proof:
        print("answer proof %d question(s) (no written_items set, so nothing is required)" % len(proof))
    lp_total = sum(1 for e in entries if e[2].get("lp"))

    # concepts (Fix my misses): .py files with CONCEPTS = [{"id", "unit", "title", "points": [...],
    #   "source", "items": [exact question text, ...]}], in teaching order. Each question can belong to one concept;
    #   a missed question is followed later in the session by another question from its concept.
    # misconceptions: .py files with MISC = {exact question text: {wrong option text: "short misconception label"}}
    concepts = []
    for path in _as_list(cfg.get("concepts")):
        mod, path = _module(path)
        v = getattr(mod, "CONCEPTS", None)
        if not isinstance(v, (list, tuple)):
            sys.exit("%s must define a module-level list called CONCEPTS" % path)
        concepts.extend(v)
    seen_cp = set()
    for cp in concepts:
        for k in ("id", "unit", "title", "points"):
            if not cp.get(k):
                sys.exit("concept is missing %r: %r" % (k, cp.get("id") or cp.get("title")))
        if cp["id"] in seen_cp:
            sys.exit("two concepts share the id %r" % cp["id"])
        seen_cp.add(cp["id"])
        if cp["unit"] not in valid:
            sys.exit("concept %r names unit %r, which is not in the config" % (cp["id"], cp["unit"]))
        for s in cp.get("items", []):
            hits = [e for e in entries if e[0] == s]
            if len(hits) != 1:
                sys.exit("concept %r: item matches %d question(s), must match exactly one:\n  %s" % (cp["id"], len(hits), s[:90]))
            tgt = hits[0][2]
            if tgt.get("cp") and tgt["cp"] != cp["id"]:
                sys.exit("question is in two concepts (%s, %s):\n  %s" % (tgt["cp"], cp["id"], s[:90]))
            tgt["cp"] = cp["id"]
    concepts_out = [{"id": c["id"], "u": c["unit"], "t": c["title"], "pts": list(c["points"]),
                     "src": c.get("source", "")} for c in concepts]

    # study guide (2026-11-01, his rule): Fix my misses is corroborated by the exam's Mastery Guide, not separate
    #   from it. Config "guide": {"name", "url", "src": [guide part files], "links": "guide-links-<exam>.py"} where
    #   LINKS = {concept id: "guide-section-id guide-section-id"}. Every concept must link to real sections, and
    #   every key word of each <b>fact</b> on a card must appear in its linked sections, or the build stops.
    gcfg, guide_out, unbacked = cfg.get("guide"), None, []
    if gcfg:
        secs = load_guide(gcfg)
        links = load_dicts(gcfg["links"], "LINKS")
        for c, co in zip(concepts, concepts_out):
            ids = (links.get(c["id"]) or "").split()
            if not ids:
                sys.exit("guide: concept %r has no study-guide section in %s" % (c["id"], gcfg["links"]))
            bad = [i for i in ids if i not in secs]
            if bad:
                sys.exit("guide: concept %r links to sections that are not in the guide: %s" % (c["id"], bad))
            words = set(re.findall(r"[a-z0-9]+", " ".join(secs[i]["txt"] for i in ids)))
            for p in c["points"]:
                for b in re.findall(r"<b>(.*?)</b>", p, re.S):
                    miss = _missing_words(b, words)
                    if miss:
                        unbacked.append((c["id"], " ".join(ids), "%s  (not in guide: %s)" % (_plain(b), ", ".join(miss))))
            co["g"] = [{"id": i, "n": secs[i]["n"], "key": secs[i]["key"]} for i in ids]
        extra = set(links) - {c["id"] for c in concepts}
        if extra:
            sys.exit("guide: %s links concepts that do not exist: %s" % (gcfg["links"], sorted(extra)))
        if unbacked:
            print("GUIDE CHECK: %d fact(s) on concept cards are not in the linked study-guide section(s):" % len(unbacked))
            for cid, ids, b in unbacked:
                print("  %-22s [%s]  %s" % (cid, ids, b))
            sys.exit("Fix my misses must agree with the study guide: reword the card to the guide's words, link the "
                     "section that teaches it, or add the fact to the guide (then rebuild the guide).")
        guide_out = {"name": gcfg.get("name", "Study guide"), "url": gcfg.get("url", "")}
    tagged = sum(1 for e in entries if e[2].get("cp"))

    # forecast (2026-11-06): config "forecast" = .py with TIERS = {concept id: {"likely": 1-3, "core": bool, "why": str}}.
    # Tiers order study and feed the carry-forward drill. They never remove a question.
    tiers = load_dicts(cfg.get("forecast"), "TIERS") if cfg.get("forecast") else {}
    if tiers:
        ids = {c["id"] for c in concepts_out}
        if set(tiers) != ids:
            sys.exit("forecast must cover every concept once. Missing: %s  Unknown: %s" % (sorted(ids - set(tiers)), sorted(set(tiers) - ids)))
        for c in concepts_out:
            t = tiers[c["id"]]
            if t.get("likely") not in (1, 2, 3) or not isinstance(t.get("core"), bool) or not t.get("why"):
                sys.exit("forecast entry needs likely 1-3, core true/false and why: %s" % c["id"])
            c["tl"], c["core"] = t["likely"], t["core"]

    misc = load_dicts(cfg.get("misconceptions"), "MISC")
    for stem, m in misc.items():
        hits = [it for it in all_items if it["q"] == stem]
        if len(hits) != 1:
            sys.exit("misconceptions: entry matches %d question(s), must match exactly one:\n  %s" % (len(hits), stem[:90]))
        it = hits[0]
        wrong = [o for k, o in enumerate(it["o"]) if k not in it["c"]] if it["ty"] in ("mc", "cloze", "sata", "num") else []
        bad = [k for k in m if k not in wrong]
        if bad:
            sys.exit("misconception given for something that is not a wrong option:\n  %s\n  -> %s" % (stem[:70], bad))
        it["mx"] = dict(m)

    # side_priority: .py files with SIDE_PRIORITY = {exact question: score}; higher comes first in past-exam sessions
    for stem, v in load_dicts(cfg.get("side_priority"), "SIDE_PRIORITY").items():
        hits = [it for it in all_items if it["q"] == stem]
        if len(hits) != 1:
            sys.exit("side_priority: entry matches %d question(s):\n  %s" % (len(hits), stem[:90]))
        hits[0]["pm"] = v

    # trade_names: .py files with TRADE = {generic: trade}. Explanations show generic (Trade) the first time a drug
    # is named. Stems stay word for word.
    trade = load_dicts(cfg.get("trade_names"), "TRADE")
    for it in all_items:
        for g, t in trade.items():
            it["w"] = re.sub(r"\b(%s)\b(?! ?\()" % re.escape(g), lambda m: "%s (%s)" % (m.group(1), t), it.get("w", ""), count=1, flags=re.I)

    # high-ROI units come back about twice as often (starred questions always do)
    high_roi = cfg.get("high_roi_units", [])
    bad_roi = [u for u in high_roi if u not in valid]
    if bad_roi:
        sys.exit("high_roi_units names units that are not in the config: %s" % bad_roi)

    # pre-test size per topic (his request 2026-11-02 for pharm): {unit: 3, 5 or 7}; unset = 3 per topic
    pretest = cfg.get("pretest_counts", {})
    bad_pt = [u for u in pretest if u not in valid] + [u for u, n in pretest.items() if not (isinstance(n, int) and 1 <= n <= 10)]
    if bad_pt:
        sys.exit("pretest_counts: unknown unit or a count outside 1-10: %s" % bad_pt)

    # ---- RULES THE BUILDER ENFORCES (2026-10-31, DRILL PROMPT.txt) ----
    # 1. Wait for materials: every unit must have questions built from uploaded material. A unit with none
    #    stops the build unless the config lists it in "awaiting_material" (then it is left out and named).
    # 2. Every drill gets concept cards + misconception labels (Fix my misses). Missing either stops
    #    the build unless the config says why in "concepts_pending" (then a loud warning prints on every build).
    live_u = Counter(c["u"] for c in cards + qcards if not c.get("x")) + Counter(i["u"] for i in items)
    waiting = cfg.get("awaiting_material", [])
    bad_wait = [u for u in waiting if u not in valid]
    if bad_wait:
        sys.exit("awaiting_material names units that are not in the config: %s" % bad_wait)
    empty = [u["id"] for u in cfg["units"] if not live_u.get(u["id"]) and u["id"] not in waiting]
    if empty:
        sys.exit("NO MATERIAL YET for unit(s) %s: no questions were built for them.\n"
                 "Upload that topic's study guide, slides, textbook chapters or in-class quizzes and build from them.\n"
                 "Never fill the gap from general knowledge. To build the rest now, list the unit(s) in "
                 "\"awaiting_material\" in the config." % ", ".join(empty))
    pending = cfg.get("concepts_pending", "")
    missing = [k for k, v in (("concepts", concepts), ("misconceptions", misc)) if not v]
    if missing and not pending:
        sys.exit("every drill needs concept cards and misconception labels; missing: %s.\n"
                 "Write concepts-<exam>.py (CONCEPTS) and misconceptions-<exam>.py (MISC) and add them to the config.\n"
                 "Only if they truly cannot be written yet, set \"concepts_pending\": \"<reason>\" in the config." % ", ".join(missing))

    # drug-name case (his rule 2026-11-11): generic names lowercase everywhere, only trade names capitalized.
    # Done last, on the finished data, so exact-stem keys above matched the source wording.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import drugcase
    items = embed_images(items, HERE)
    n_ng = sum(1 for it in items if it.get("ng") and not it.get("ret"))
    if n_ng:
        print("NGN        %d item(s): %s" % (n_ng, dict(Counter("grid" if it.get("gr") else "bowtie" if it.get("bt") else
              "highlight" if it.get("hl") else it["ty"] for it in items if it.get("ng") and not it.get("ret")))))
    cards, qcards, items, concepts_out, guide_out = drugcase.deep([cards, qcards, items, concepts_out, guide_out], trade.keys())

    # LAYER CHAINS (2026-11-16): config "chains" = chains-<exam>.py, "chain_tags" = chain-tags-<exam>.py. See chainlib.py.
    # The chain items are appended at the END of the items list (positional ids), after everything else is checked.
    if cfg.get("chains"):
        import runpy, chainlib
        CH = runpy.run_path(os.path.join(HERE, cfg["chains"]))["CHAINS"]
        tp = os.path.join(HERE, cfg.get("chain_tags", ""))
        ntag = chainlib.tag_items(items, runpy.run_path(tp)["TAGS"] if cfg.get("chain_tags") and os.path.exists(tp) else {}, CH)
        items = items + chainlib.chain_items(CH)
        print("layer chains %d (%d links) | questions tagged to a chain %d" % (len(CH), len(CH) * 3, ntag))
    html = render_html(cfg, cards, qcards, items, concepts_out, guide_out, pretest, high_roi, readme_html(cfg, "drill"))

    out = cfg["out"]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(html)

    live = lambda xs: [x for x in xs if not x.get("x")]
    conv = Counter(x["it"]["ty"] for x in cards + qcards if x.get("it"))
    print("cards  %4d  %s" % (len(live(cards)), dict(Counter(c["u"] for c in live(cards)))))
    print("recall %4d  %s" % (len(live(qcards)), dict(Counter(q["u"] for q in live(qcards)))))
    if deck_ov:
        print("deck   left out %d (covered elsewhere), converted %d %s" % (
            sum(1 for x in cards + qcards if x.get("x")), sum(conv.values()), dict(conv)))
    print("items  %4d  %s" % (len(items), dict(Counter(i["ty"] for i in items))))
    if item_ov:
        print("overrides applied to %d questions" % len(used_items))
    print("explained %d of %d wrong options on written multiple choice / fill-blank / select-all" % (explained, total_wrong))
    pool = len(live(cards)) + len(live(qcards)) + len(items)
    print("POOL   %4d" % pool)
    print("high-ROI units (back ~2x as often, plus anything starred): %s" % (", ".join(high_roi) or "none"))
    print("last pass  %d questions (%d listed, %d more by tag)" % (lp_total, len(lp_list), by_tag))
    print("row stems  %d matching rows can be asked as their own question" % n_rows)
    print("concepts   %d (Fix my misses), %d questions tagged to one; misconception labels on %d questions"
          % (len(concepts_out), tagged, len(misc)))
    if tiers:
        cq = Counter(c["tl"] for c in concepts_out)
        print("forecast   likely 1/2/3 = %d/%d/%d concepts, core %d" % (cq[1], cq[2], cq[3], sum(1 for c in concepts_out if c["core"])))
    if guide_out:
        print("guide      %s: all %d concept cards link to its sections, every bolded fact found there"
              % (guide_out["name"], len(concepts_out)))
    print("wrote  %s  (%.1f KB)" % (out, len(html) / 1024))
    if waiting:
        print("\nAWAITING MATERIAL (left out, no questions yet): %s - upload it, build, then remove from awaiting_material"
              % ", ".join(waiting))
    if missing:
        print("\n" + "!" * 72)
        print("WARNING: no %s yet (concepts_pending: %s)." % (" or ".join(missing), pending))
        print("Fix my misses has no concept cards or labels. Write them, add them to the config, rebuild.")
        print("!" * 72)
    if pool == 0:
        print("\nWARNING: the pool is empty. Check `deck` path and `expect_lines`.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python build-drill.py <config.json>")
    main(sys.argv[1])
