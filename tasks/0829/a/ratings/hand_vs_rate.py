"""0829a: random gear sets, the app's rating (core/lifting_set.rate) against forces worked out here by hand rules.

    ~/venv/bin/python tasks/0829/a/ratings/hand_vs_rate.py [sets]

Hand rules (rigid load): one way down carries all, two carry half each, of three or more any two must carry (half each).
A leg at angle b to the vertical pulls its share / cos b, and so does every piece in line with it, down to the next
place where ways part. Drops of a spreader and a single way hang plumb. A set is TOO GOOD when, loaded to the app's
rating, some piece carries more than its WLL. Gear masses are left out here (see own_mass.py)."""
import collections, importlib.util, math, os, random, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sp = importlib.util.spec_from_file_location("c0812", os.path.join(ROOT, "tasks/0812/compare.py"))
C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
from fresing_render.core import lifting_set as LS

SL = ("chain", "wire", "round_sling", "web_sling")


def hand(d, ang):
    """{node: pull per kg of load}, {node: number of slings above it in the same line}"""
    kids = collections.defaultdict(list)
    kind = {n["id"]: n["kind"] for n in d["nodes"]}
    for l in d["links"]:
        kids[l["from"]].append(l["to"])
    pull, line = {}, {}

    def down(x, share, cosb, above, plumb):
        if kind[x] in SL and not plumb and above == 0:
            cosb = math.cos(math.radians(ang[x]))
        pull[x] = share / cosb
        line[x] = above
        k = kids[x]
        if len(k) == 1 and kind[x] != "spreader":
            down(k[0], share, cosb, above + (kind[x] in SL), plumb)
        else:
            for c in k:
                part = 1.0 if len(k) == 1 else 0.5
                down(c, share * part, first_cos(c) if kind[x] != "spreader" and len(k) > 1 else 1.0, 0,
                     kind[x] == "spreader" or len(k) == 1)

    def first_cos(c):                       # pieces above the leg pull along it too
        while kind[c] not in SL:
            if len(kids[c]) != 1 or kind[c] == "spreader":
                return 1.0
            c = kids[c][0]
        return math.cos(math.radians(ang[c]))
    down(next(i for i, k in kind.items() if k == "crane_hook"), 1.0, 1.0, 0, True)
    return pull, line


def main(n):
    rng, tally, worst = random.Random(829), collections.Counter(), {}
    done = 0
    while done < n:
        d, ang = C.random_set(rng)
        if LS.problems(d):
            continue
        done += 1
        r = LS.rate(d, ang, multi="rigid")
        pull, line = hand(d, ang)
        over = []
        for nd in d["nodes"]:
            if nd.get("wll") and nd["kind"] != "crane_hook":
                u = r.rating * pull[nd["id"]] / (nd["wll"] * 1000)
                if u > 1.001:
                    over.append((u, nd["id"], nd["kind"], line[nd["id"]]))
        if not over:
            tally["not too good"] += 1
            continue
        u, nid, k, ln = max(over)
        what = "too good: below a sling in the same line (0824, known)" if all(o[3] for o in over) else "too good: OTHER"
        tally[what] += 1
        if "OTHER" in what and u > worst.get(what, (0,))[0]:
            worst[what] = (u, nid, k, d, {x["id"]: ang[x["id"]] for x in d["nodes"] if x["kind"] in SL}, r.rating, r.words)
    print(done, "sets", dict(tally))
    for w, x in worst.items():
        print("WORST", w, "%.2f x WLL" % x[0], *x[1:], sep="\n  ")


main(int(sys.argv[1]) if len(sys.argv) > 1 else 5000)
