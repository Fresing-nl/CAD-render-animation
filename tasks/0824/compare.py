"""Task 0824, step 4: 0816's comparison before / after, sorted by what 0824 touches.

    ~/venv/bin/python tasks/0824/compare.py [--before 3dd65d4] [--sets 300] [--seed 812]

``same angle``: every sling of a leg gets the leg's angle, as they hang (0816's sets give each sling an angle of its own).
Exit 1 when a set got milder, or one without slings in line changed, or one is not as its twin: the same set with the slings
of each leg joined to one sling of the smallest WLL (not compared: a leg that is a drop of a spreader beside a drop that is
no sling straight on it – there one sling counts as if it carried everything, an older and stricter rule)."""
import argparse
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


def line_angles(data, angles):
    g, out = NEW.Graph(data), dict(angles)
    for top, below in NEW._in_line(g).items():
        out.update({x: out[top] for x in below})
    return out


def twin(data):
    """Each leg of slings in line as ONE sling: the top one, at the smallest WLL of the leg; the pieces stay under it."""
    g = NEW.Graph(copy.deepcopy(data))
    wll = {}
    for top, below in NEW._in_line(g).items():
        wll[top] = min(NEW.numbers(g.node(x)).wll for x in [top] + below) / 1000.0
        for x in below:
            up, down = g.ins(x)[0], g.outs(x)[0]
            up["to"] = down["to"]
            g.links.remove(down)
            g.nodes.remove(g.node(x))
            g.touch()
    for x, w in wll.items():
        g.node(x)["wll"] = w
    return g


def odd_drop(g):
    for top in NEW._in_line(g):
        p = g.parent(top)
        if g.kind(p) == "spreader" and any(g.kind(c) not in NEW.SLINGS for c in g.children(p)):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="3dd65d4")
    ap.add_argument("--sets", type=int, default=300)
    ap.add_argument("--seed", type=int, default=812)
    ap.add_argument("--line", action="store_true", help="only sets with slings in line")
    a = ap.parse_args()
    old, rng = C.before(a.before), random.Random(a.seed)
    table, bad, done, lo, twins = {}, 0, 0, 1.0, 0
    while done < a.sets:
        g, angles = C.random_set(rng)
        if NEW.problems(g) or (a.line and not NEW._in_line(NEW.Graph(g))):
            continue
        done += 1
        multi = rng.choice(NEW.MULTI_MODES)
        angles = line_angles(g, angles)
        x, y = old.rate(g, angles, multi=multi).rating, NEW.rate(g, angles, multi=multi).rating
        G = NEW.Graph(g)
        line = NEW._in_line(G)
        what = ("none in line" if not line else "slings in line, hung again" if NEW.two_shackled(g) else
                "slings in line, straight")
        row = table.setdefault(what, [0, 0, 0, 0])
        same = math.isclose(x, y, rel_tol=1e-9)
        row[0] += 1
        row[1 if same else 2 if y < x else 3] += 1
        lo = min(lo, y / x)
        if y > x * (1 + 1e-9) or (not same and what != "slings in line, hung again"):
            bad += 1
            print("NOT EXPECTED:", what, x, "->", y, g, angles)
        if line and not odd_drop(G):
            twins += 1
            t = NEW.rate(twin(g), angles, multi=multi).rating
            if not math.isclose(t, y, rel_tol=1e-9):
                bad += 1
                print("NOT AS ITS TWIN:", t, y, g, angles)
    print("| the set has | sets | the same | stricter | milder |\n| --- | --- | --- | --- | --- |")
    for n in sorted(table):
        print(f"| {n} | " + " | ".join(map(str, table[n])) + " |")
    print(f"the largest change: to {lo:.0%}; {twins} sets with slings in line compared with their twin")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
