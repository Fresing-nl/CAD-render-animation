"""Task 0812, step 3: random gear sets rated by ``lifting_set.rate`` before (a git revision) and after (this tree).

    ~/venv/bin/python tasks/0812/compare.py [--before <rev>] [--sets 300] [--seed 812]

Prints a table by the most ways that part at one node: how many sets, unchanged, stricter, milder; exit 1 when a set
got milder or one with at most two ways everywhere changed."""
import argparse
import importlib.util
import math
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from fresing_render.core import lifting_set as NEW  # noqa: E402


def before(rev):
    text = subprocess.run(["git", "show", f"{rev}:fresing_render/core/lifting_set.py"], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "old.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        spec = importlib.util.spec_from_file_location("fresing_render.core.lifting_set_before", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
    return mod


def random_set(rng, deep=2):
    """A hook, then ways down: pieces, slings, rings, quad sets and spreaders, up to ``deep`` partings."""
    nodes, links = [{"id": "h", "kind": "crane_hook"}], []

    def add(up, port, kind, **k):
        nid = f"n{len(nodes)}"
        nodes.append({"id": nid, "kind": kind, **k})
        links.append({"from": up, "to": nid, **({} if port is None else {"port": port})})
        return nid

    def pieces(up, port):
        for _ in range(rng.choice((0, 0, 1, 1, 2))):
            up, port = add(up, port, rng.choice(("shackle", "hook", "swivel", "hoist")),
                           wll=rng.choice((1.0, 2.0, 4.75, 50.0))), None
        return up, port

    def way(up, port, left):
        up, port = pieces(up, port)
        if rng.random() < 0.85:
            up = add(up, port, rng.choice(("chain", "round_sling", "wire")), wll=rng.choice((1.0, 2.0, 3.0)), length=2.0)
            up, port = pieces(up, None)
        if left and rng.random() < 0.45:
            part(up, port, left - 1)
        else:
            add(up, port, "lift_point")

    def part(up, port, left):
        kind = rng.choice(("master_link", "quad_set", "spreader", "spreader"))
        n = rng.randint(1, 2) if kind == "master_link" else rng.randint(2, 4)
        x = add(up, port, kind, wll=rng.choice((5.0, 50.0)),
                **({"bottom": [[i, 0, 0] for i in range(n)]} if kind == "spreader" else {}))
        for i in range(n):
            way(x, i, left)

    part("h", 0, deep - 1)
    g = {"method": rng.choice(("uniform", "uniform", "trig")), "nodes": nodes, "links": links}
    return g, {n["id"]: rng.choice((0.0, 20.0, 45.0, 55.0)) for n in nodes}


def ways(g):
    G = NEW.as_graph(g)
    return max(len(G.children(n["id"])) for n in G.nodes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="1eb4987")
    ap.add_argument("--sets", type=int, default=300)
    ap.add_argument("--seed", type=int, default=812)
    a = ap.parse_args()
    old, rng = before(a.before), random.Random(a.seed)
    table, worst, bad, done = {}, 1.0, 0, 0
    while done < a.sets:
        g, angles = random_set(rng)
        if NEW.problems(g):
            continue
        done += 1
        multi = rng.choice(NEW.MULTI_MODES)
        x, y = old.rate(g, angles, multi=multi), NEW.rate(g, angles, multi=multi)
        assert (x.rating is None) == (y.rating is None), g
        n = ways(g)
        row = table.setdefault(min(n, 3), [0, 0, 0, 0])
        row[0] += 1
        if x.rating is None or math.isclose(x.rating, y.rating, rel_tol=1e-9):
            row[1] += 1
        elif y.rating < x.rating:
            row[2] += 1
            worst = min(worst, y.rating / x.rating)
            bad += n < 3
        else:
            row[3] += 1
            bad += 1
            print("milder:", x.rating, "->", y.rating, x.words, "|", y.words)
    print("| most ways at one node | sets | the same | stricter | milder |\n| --- | --- | --- | --- | --- |")
    for n in sorted(table):
        print(f"| {n if n < 3 else '3 or 4'} | " + " | ".join(map(str, table[n])) + " |")
    print(f"the largest change: to {worst:.0%} of the old rating")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
