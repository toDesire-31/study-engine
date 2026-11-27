# -*- coding: utf-8 -*-
"""LAYER CHAINS (his rule 2026-11-16): the builder side. Used by build-drill.py, build-carry.py and build-guide.py.

A chains file (chains-<exam>.py) holds CHAINS, a list of dicts, in APPEND-ONLY order (each chain becomes one item
at the end of the items list, so its id is positional):
    id    unique, short
    u     unit id
    k     "p" pharm (Body > Drug > Effect > Nurse) or "n" non-pharm (Problem > What you see > Priority action > It worked when)
    g     group: chains in the same group are each other's siblings (same drug class / same topic family)
    n     name shown on the card: "lisinopril (Prinivil)" or the concept
    L     4 layers, full sentences (HTML allowed); layer 3 says WHY it follows from layer 2
    S     4 layers, short form, PLAIN TEXT (they fill dropdowns, chips and options)
    kw    words that tag existing questions to this chain (tag-chains.py)
    gs    optional: guide section id(s) that get this chain's card
    D     optional: {layer 0-3: [[distractor, why not], ...]} written by hand
    x     optional: chain ids never used as this chain's distractors (their layer would also be true here)
    nx    optional: a written NCLEX item {"ty":"mc","q","o","c","w","x"} for the strong tier
Every layer needs 4 distractors, each with a why-not line. Hand-written ones come first; the rest are drawn from
SIBLING chains (same group, then same unit and kind, then same kind): the sibling's own short layer, with the
why-not "That is the chain for <sibling>". A sibling whose layer text is the same is skipped.
"""
import html
import re


def _norm(s):
    return re.sub(r"\W+", " ", s.lower()).strip()


def chain_items(chains):
    """Validate CHAINS and return engine items (ty 'chain')."""
    ids = [c["id"] for c in chains]
    assert len(ids) == len(set(ids)), "duplicate chain id"
    by = {c["id"]: c for c in chains}
    for c in chains:
        for f in ("id", "u", "k", "g", "n", "L", "S"):
            assert c.get(f), "chain %s: missing %s" % (c.get("id"), f)
        assert c["k"] in ("p", "n"), c["id"]
        assert len(c["L"]) == 4 and len(c["S"]) == 4, "chain %s: needs 4 layers (L and S)" % c["id"]
        assert all(isinstance(x, str) and x.strip() for x in c["L"] + c["S"]), c["id"]
        assert not any("<" in s for s in c["S"]), "chain %s: S must be plain text" % c["id"]
        assert len({_norm(s) for s in c["S"]}) == 4, "chain %s: two layers have the same short text" % c["id"]
        for x in c.get("x", []):
            assert x in by, "chain %s: x names unknown chain %s" % (c["id"], x)
    out = []
    for c in chains:
        ring = ([s for s in chains if s is not c and s["g"] == c["g"]]
                + [s for s in chains if s is not c and s["g"] != c["g"] and s["u"] == c["u"] and s["k"] == c["k"]]
                + [s for s in chains if s is not c and s["g"] != c["g"] and s["u"] != c["u"] and s["k"] == c["k"]])
        ring = [s for s in ring if s["id"] not in c.get("x", []) and c["id"] not in s.get("x", [])]
        D = []
        for j in range(4):
            ds, seen = [], {_norm(c["S"][j])}
            for t, w in (c.get("D") or {}).get(j, []):
                assert w and _norm(t) not in seen, "chain %s layer %d: bad hand-written distractor %r" % (c["id"], j + 1, t)
                seen.add(_norm(t)); ds.append([t, w])
            for s in ring:
                if len(ds) >= 6:
                    break
                t = s["S"][j]
                if _norm(t) in seen:
                    continue
                seen.add(_norm(t)); ds.append([t, "That is the chain for <b>%s</b>." % s["n"]])
            assert len(ds) >= 4, "chain %s layer %d: only %d distractors" % (c["id"], j + 1, len(ds))
            D.append(ds)
        sib = [[s["n"], "%s: %s, then %s." % (s["n"], s["S"][1], s["S"][2])] for s in ring[:6]]
        fam, seen, tb = [c] + [s for s in chains if s is not c and s["g"] == c["g"]], set(), []
        for s in fam:
            if _norm(s["S"][2]) not in seen:
                seen.add(_norm(s["S"][2])); tb.append([s["n"], s["S"][2]])
        ch = {"id": c["id"], "k": c["k"], "n": c["n"], "L": c["L"], "S": c["S"], "D": D, "sib": sib}
        if len(tb) >= 3:
            ch["tb"] = tb[:5]
        if c.get("nx"):
            ch["nx"] = c["nx"]
        if c.get("gs"):
            ch["gs"] = c["gs"]
        out.append({"u": c["u"], "ty": "chain", "q": "Chain: " + re.sub("<[^>]+>", "", c["n"]), "o": list(c["S"]), "c": [0],
                    "w": " &rarr; ".join(c["L"]), "ch": ch})
    return out


def tag_items(items, tags, chains):
    """tags = {exact stem: (chain id, layer 1-4)}. Sets it['ch'] = [id, layer] on regular questions. Returns the count."""
    ids = {c["id"] for c in chains}
    n = 0
    for it in items:
        t = tags.get(it.get("q")) if it.get("ty") != "chain" else None
        if t:
            assert t[0] in ids and 1 <= t[1] <= 4, "chain tag for %r: %r" % (it["q"][:60], t)
            it["ch"] = [t[0], t[1]]; n += 1
    return n


LAB = {"p": ["Body", "Drug", "Effect", "Nurse"], "n": ["Problem", "What you see", "Priority action", "It worked when"]}


def guide_card(c):
    rows = "".join('<div class="chr"><span class="chn">%d</span><span><b>%s:</b> %s</span></div>' % (j + 1, LAB[c["k"]][j], t)
                   for j, t in enumerate(c["L"]))
    return '<div class="chain" data-chain="%s"><div class="bt"><span>The chain: %s</span></div>%s</div>' % (
        html.escape(c["id"], True), c["n"], rows)


def guide_inject(body, chains):
    """Put each chain's card right under the <h2 id=...> of its guide section(s) (gs). Stops on an unknown section."""
    n = 0
    for c in chains:
        gs = c.get("gs") or []
        for sid in ([gs] if isinstance(gs, str) else gs):
            m = re.search(r'<h2 id="%s">.*?</h2>' % re.escape(sid), body, re.S)
            assert m, "chain %s: guide section %s not found" % (c["id"], sid)
            body = body[:m.end()] + "\n" + guide_card(c) + body[m.end():]; n += 1
    return body, n
