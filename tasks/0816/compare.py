"""Task 0816, step 4: 0812's random gear sets rated before (a git revision) and after (this tree), and against their
unshackled twins (the same set without the pieces on top of its legs, those pieces made so strong they never decide).

    ~/venv/bin/python tasks/0816/compare.py [--before <rev>] [--sets 300] [--seed 812]

Exit 1 when a set changed that has no two ways with a shackled leg, when one got milder that is not "one leg shackled,
one not", or when a set is rated milder than its twin."""
import argparse
import collections
import copy
import importlib.util
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("compare_0812", os.path.join(HERE, "..", "0812", "compare.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
NEW = C.NEW


def twin(data):
    """(the set with every piece above a leg of a two-way hook or ring at 1000 t, the same set without those pieces)."""
    strong = copy.deepcopy(data)
    g = NEW.Graph(strong)
    drop = set()
    for n in g.nodes:
        ch = g.children(n["id"])
        if len(ch) != 2 or n["kind"] == "spreader":
            continue
        for c in ch:
            leg, between = NEW._way_leg(g, c)
            if leg is not None:
                drop |= set(between)
    for n in strong["nodes"]:
        if n["id"] in drop:
            n["wll"] = 1000.0
    bare = copy.deepcopy(strong)
    for x in drop:
        up = next(k for k in bare["links"] if k["to"] == x)
        down = next(k for k in bare["links"] if k["from"] == x)
        up["to"] = down["to"]
        bare["links"].remove(down)
    bare["nodes"] = [n for n in bare["nodes"] if n["id"] not in drop]
    return strong, bare


def kind_of(data):
    """What the set has at a hook or ring two ways part at."""
    g = NEW.Graph(data)
    out = set()
    for p, legs, through, _b in NEW._shackled_groups(g):
        if g.kind(p) != "spreader" and len(g.children(p)) == 2:
            out.add("two legs, both shackled" if len(through) == 2 else
                    "two legs, one shackled" if len(legs) == 2 else "a shackled leg beside another way")
    if not out and NEW.two_shackled(data):
        out.add("shackled legs only below another sling or a frame")
    return " + ".join(sorted(out)) or "none of these"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="0cb60c5")
    ap.add_argument("--sets", type=int, default=300)
    ap.add_argument("--seed", type=int, default=812)
    ap.add_argument("--show", action="store_true", help="every milder set")
    a = ap.parse_args()
    old, rng = C.before(a.before), random.Random(a.seed)
    table, tw, bad, done, lo, hi = {}, collections.Counter(), 0, 0, 1.0, 1.0
    while done < a.sets:
        g, angles = C.random_set(rng)
        if NEW.problems(g):
            continue
        done += 1
        multi = rng.choice(NEW.MULTI_MODES)
        x, y = old.rate(g, angles, multi=multi).rating, NEW.rate(g, angles, multi=multi).rating
        assert x and y, g
        what = kind_of(g)
        row = table.setdefault(what, [0, 0, 0, 0])
        row[0] += 1
        same = math.isclose(x, y, rel_tol=1e-9)
        row[1 if same else 2 if y < x else 3] += 1
        lo, hi = min(lo, y / x), max(hi, y / x)
        if not same and (what == "none of these" or (y > x and "one shackled" not in what)):
            bad += 1
            print("NOT EXPECTED:", what, x, "->", y, g, angles)
        elif not same and y > x and a.show:
            print(f"milder: {x:.0f} -> {y:.0f} kg, {g['method']}, {multi}", g, angles)
        s, b = twin(g)
        assert not NEW.problems(b), NEW.problems(b)
        s, b = NEW.rate(s, angles, multi=multi).rating, NEW.rate(b, angles, multi=multi).rating
        t = "same" if math.isclose(s, b, rel_tol=1e-9) else "stricter" if s < b else "milder"
        tw[t] += 1
        if t == "milder":
            bad += 1
            print("MILDER THAN ITS TWIN:", s, b, g, angles)
    print("| at a hook or ring | sets | the same | stricter | milder |\n| --- | --- | --- | --- | --- |")
    for n in sorted(table):
        print(f"| {n} | " + " | ".join(map(str, table[n])) + " |")
    print(f"now / before: {lo:.2f} to {hi:.2f}; against the unshackled twin: {dict(tw)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
