# -*- coding: utf-8 -*-
"""Build one exam's Mastery Study Guide AND its Recall Drill together (his rule, 2026-11-01).

    python build-exam.py config-<exam>.json

1. Guide: joins the config's "guide"."src" part files into "guide"."out" (publish this, img/ next to it as files)
   and "guide"."local" (opens from disk), with the shared Read me tab.
2. Drill: build-drill.py on the same config. Its Fix my misses cards link to the guide's sections, and the build stops
   if a card says something the guide doesn't (see README.txt, "CORROBORATED BY THE STUDY GUIDE").
Both pages get the same Read me (readme-study-system.html), each linking to the other.

After any content change to either one, run this (not just one builder) and republish BOTH artifacts:
the guide to "guide"."url", the drill to "url".
"""
import importlib.util
import json
import os
import sys

# Windows consoles default to cp1252: a failing card's message (with arrows etc.) would crash the print itself
try:
    sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(cfg_path):
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    drill, guide = _load("build-drill"), _load("build-guide")
    g = cfg.get("guide")
    if g and g.get("out"):
        print("== GUIDE  %s" % g.get("name", ""))
        print(guide.build(g["out"], g["src"], readme=drill.readme_html(cfg, "guide"), local=g.get("local"),
                          chains=(__import__("runpy").run_path(os.path.join(HERE, cfg["chains"]))["CHAINS"] if cfg.get("chains") else None)))
        print("wrote  %s%s" % (g["out"], "  +  " + g["local"] if g.get("local") else ""))
    else:
        print("== GUIDE  none in this config yet: build the Mastery Guide too (config \"guide\", README.txt)")
    print("== DRILL  %s" % cfg["title"])
    drill.main(cfg_path)
    print("\nRepublish BOTH: drill -> %s ; guide -> %s" % (cfg.get("url", "(new artifact)"),
                                                          (g or {}).get("url", "(new artifact)")))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
