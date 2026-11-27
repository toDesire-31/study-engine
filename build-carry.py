# -*- coding: utf-8 -*-
"""Carry-forward drill (2026-11-06): keeps finished exams alive for finals and NCLEX.

    python build-carry.py config-carry.json

From each source drill whose exam is over ("after" date passed) it takes:
  - every question he missed or guessed (from that drill's progress export), and
  - up to per_concept questions from each core concept (forecast core; without a forecast, last-pass concepts),
    instructor-sourced last-pass questions first.
Questions are copied from the built drill, so their explanations come along unchanged. The source drill keeps them.

carry-set.json is append-only: new questions go at the END and nothing is ever dropped or reordered, because question
ids are positional and his saved progress depends on them. Refresh a progress export with the ArtifactData tool
(list data/users/me, out_dir carry-progress) before adding a new exam.
"""
import importlib.util, json, os, re, sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("build_drill", os.path.join(HERE, "build-drill.py"))
bd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bd)


def grab(html, name):
    m = re.search(r"const %s\s*=\s*(\[.*?\]);\n" % name, html, re.S)
    return json.loads(m.group(1)) if m else []


def source_pool(src):
    """id -> item for every real question in a built drill (deck cards converted to a question format count too).
    A source with "items" instead of "drill" (2026-11-16, the Unit 1 exams from before the engine) is a JSON list of
    engine items (exam1-convert.py); only the ones whose "u" equals the source's unit, and ALL of them are carried."""
    if src.get("items"):
        its = [i for i in json.load(open(os.path.join(HERE, src["items"]), encoding="utf-8")) if i.get("u") == src["unit"]]
        return {"x%d" % n: it for n, it in enumerate(its)}, {}
    html = open(src["drill"], encoding="utf-8").read()
    pool = {"i%d" % n: it for n, it in enumerate(grab(html, "ITEMS"))}
    for pre, name in (("c", "CARDS"), ("q", "QCARDS")):
        for n, c in enumerate(grab(html, name)):
            if c.get("it") and not c.get("x"):
                pool["%s%d" % (pre, n)] = dict(c["it"], u=c["u"], cp=c.get("cp"), lp=c.get("lp"))
    return pool, {c["id"]: c for c in grab(html, "CONCEPTS")}


def pick(src, pool, concepts, per):
    box = json.load(open(src["progress"], encoding="utf-8"))["box"] if src.get("progress") else {}
    missed = [i for i, it in pool.items() if (box.get(i, {}).get("m", 0) + (box.get(i, {}).get("g") or 0)) > 0]
    tiered = any("core" in c for c in concepts.values())
    keep = {c for c, v in concepts.items() if v.get("core")} if tiered else {it.get("cp") for it in pool.values() if it.get("lp")}
    by = {}
    for i, it in pool.items():
        if it.get("cp") and it["cp"] in keep:
            by.setdefault(it["cp"], []).append(i)
    core = []
    for cp, ids in by.items():
        core += sorted(ids, key=lambda i: (not pool[i].get("lp"), int(i[1:])))[:per]
    # a question with no concept that was on the last pass still counts when the drill has no concepts at all
    if not concepts:
        core = [i for i, it in pool.items() if it.get("lp")]
    return missed, core


def _norm(q):
    # 11/26: a source drill rebuilt after drugcase.py / qrules.py gained rules differs from the snapshot only by generic-name case
    # and an appended "Select all that apply."; match on that-insensitive wording and keep the snapshot's stem downstream.
    q = (q or "").strip().lower()
    return q[:-len(" select all that apply.")].rstrip() if q.endswith(" select all that apply.") else q


def main(path):
    cfg = json.load(open(path, encoding="utf-8"))
    setp = os.path.join(HERE, cfg["snapshot"])
    snap = json.load(open(setp, encoding="utf-8")) if os.path.exists(setp) else []
    have = {_norm(s["q"]) for s in snap}   # by wording, so a question copied into a later drill isn't added twice
    today = cfg.get("today") or __import__("datetime").date.today().isoformat()
    pools, report = {}, []
    for src in cfg["sources"]:
        pool, concepts = source_pool(src)
        pools[src["unit"]] = (pool, concepts)
        if src.get("after", "") >= today:
            report.append("%s: waits until after %s" % (src["unit"], src["after"]))
            continue
        missed, core = (list(pool), []) if src.get("items") else pick(src, pool, concepts, cfg.get("per_concept", 3))
        new = 0
        for i in missed + [c for c in core if c not in missed]:
            k = _norm(pool[i]["q"])
            if k not in have:
                have.add(k); snap.append({"src": src["unit"], "q": pool[i]["q"]}); new += 1
        report.append("%s: %d missed, %d core, %d new" % (src["unit"], len(missed), len(core), new))
    items, concepts_out, seen = [], [], set()
    for s in snap:
        pool, concepts = pools[s["src"]]
        hits = [it for it in pool.values() if it["q"] == s["q"]]
        if not hits:
            hits = [dict(it, q=s["q"]) for it in pool.values() if _norm(it["q"]) == _norm(s["q"])]
        if not hits:
            sys.exit("carry-set question is gone from %s (never remove one): %s" % (s["src"], s["q"][:80]))
        # "relabel" (2026-11-16, his ask: label everything by its basic unit): a source's own topic id -> a carry unit,
        # e.g. the past-exam topics PEX1 / PEX2 inside the Pharm Exam 3 drill go back to Pharm Unit 1 / Unit 2
        unit = (cfg.get("relabel", {}).get(s["src"], {})).get(hits[0].get("u"), s["src"])
        it = dict(hits[0], u=unit); it.pop("lp", None)
        if it.get("cp"):
            cid = s["src"] + ":" + it["cp"]
            if it["cp"] in concepts and cid not in seen:
                seen.add(cid)
                c = concepts[it["cp"]]
                concepts_out.append({"id": cid, "u": unit, "t": c["t"], "pts": c["pts"], "src": c.get("src", "")})
            it["cp"] = cid if cid in seen else None
        items.append(it)
    # retire (his call 2026-11-17): config "retire" = retire-carry.py, RETIRE = [exact original stem]. Keeps the slot.
    nret = 0
    if cfg.get("retire"):
        import runpy
        for s in runpy.run_path(os.path.join(HERE, cfg["retire"]))["RETIRE"]:
            hits = [it for it in items if it["q"] == s]
            if len(hits) != 1:
                sys.exit("retire entry matches %d carried question(s), must match exactly one:\n  %s" % (len(hits), s[:90]))
            hits[0]["ret"] = 1; nret += 1
        print("retired %d question(s): kept in place for saved progress, never asked" % nret)
    json.dump(snap, open(setp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    names = {s["unit"]: s["name"] for s in cfg["sources"]}
    order = cfg.get("unit_order") or [s["unit"] for s in cfg["sources"]]
    cfg["units"] = [{"id": u, "name": names[u]} for u in order if any(i["u"] == u for i in items)]
    assert all(i["u"] in names for i in items), "an item's unit has no source name"
    # LAYER CHAINS (2026-11-16): config "chains" = chains-carry.py (CHAINS, append-only), "chain_tags" = chain-tags-carry.py
    # (TAGS: exact stem -> (chain id, layer), written by tag-chains.py). Chain items go at the very END, after every
    # carried question, so no existing id moves.
    nchain = ntag = 0
    if cfg.get("chains"):
        import runpy, chainlib
        CH = runpy.run_path(os.path.join(HERE, cfg["chains"]))["CHAINS"]
        tp = os.path.join(HERE, cfg.get("chain_tags", ""))
        ntag = chainlib.tag_items(items, runpy.run_path(tp)["TAGS"] if cfg.get("chain_tags") and os.path.exists(tp) else {}, CH)
        citems = chainlib.chain_items(CH)
        assert all(c["u"] in names for c in citems), "a chain's unit has no source name"
        items += citems; nchain = len(citems)
    # NGN (his ask 2026-11-17: basic practice with the new question types now): config "ngn_items" = .py files of NGN
    # item tuples (formats in build-drill.validate_ngn), "ngn_proof" = PROOF {stem: line from his materials}. They go
    # at the very END, after the chains, so no existing id moves; append new ones at the end of the file.
    nng = 0
    if cfg.get("ngn_items"):
        proof = bd.load_dicts(cfg.get("ngn_proof"), "PROOF")
        for t in bd.load_items(cfg["ngn_items"]):
            it = bd.validate_item(*t[:6], valid=set(names), remap={}, where="ngn_items", extra=t[6] if len(t) == 7 else None)
            if it["q"] not in proof:
                sys.exit("NGN item has no PROOF line (ngn_proof): " + it["q"][:90])
            items.append(it); nng += 1
        items = bd.embed_images(items, HERE)
        print("NGN items %d (all with answer proof)" % nng)
    # QUESTION RULES (2026-11-17): rewording of carried stems we wrote (config "reword" = reword-carry.py, REWORD =
    # {original stem: new stem}), applied after every lookup and tag, then the drug-name case rule (generics lowercase;
    # questions from drills built before drugcase.py existed still had "Ivabradine ..."). render_html then runs qrules.
    nrw = 0
    if cfg.get("reword"):
        import runpy
        RW = runpy.run_path(os.path.join(HERE, cfg["reword"]))["REWORD"]
        for it in items:
            if it["q"] in RW:
                it["q"] = RW[it["q"]]; nrw += 1
        if nrw != len(RW):
            sys.exit("reword: %d of %d entries matched no carried question (check the exact original stem)" % (len(RW) - nrw, len(RW)))
    sys.path.insert(0, HERE)
    import drugcase
    items, concepts_out = drugcase.deep([items, concepts_out])
    print("reworded %d stem(s) (question rules)" % nrw)
    # FINALS (his ask 2026-11-26): one Final drill per class from the same carry-set. config "only_units" keeps only those
    # units; relative order is unchanged and new carry questions append at the end, so each Final's ids stay stable.
    if cfg.get("only_units"):
        keep = set(cfg["only_units"])
        items = [i for i in items if i["u"] in keep]
        concepts_out = [c for c in concepts_out if c["u"] in keep]
        cfg["units"] = [u for u in cfg["units"] if u["id"] in keep]
        print("final: kept units %s" % sorted(keep))
    html = bd.render_html(cfg, [], [], items, concepts_out, None, {}, [], "")
    open(cfg["out"], "w", encoding="utf-8").write(html)
    print("\n".join(report))
    print("layer chains %d (%d links) | questions tagged to a chain %d" % (nchain, nchain * 3, ntag))
    print("items %d %s | by source %s | concepts %d" % (len(items), dict(Counter(i["ty"] for i in items)), dict(Counter(i["u"] for i in items)), len(concepts_out)))
    print("wrote %s (%.0f KB)" % (cfg["out"], len(html) / 1024))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
