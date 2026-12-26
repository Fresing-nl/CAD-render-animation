"""Checks while a machine from modules is being built (task 0891f): its triangles, what stands in what, what hangs loose, how smooth it is.

    ~/venv/bin/python tools/earth_check.py tri wheel_loader 12 [body=loader_old,run=four_old]     triangles and seconds of every piece at three levels; !! = over its budget
    ~/venv/bin/python tools/earth_check.py hits wheel_loader [40] [--with body=loader_old]        every size and look at rest, both ends of every movement, steered; + 40 random ones
    ~/venv/bin/python tools/earth_check.py smooth wheel_loader [5 body=loader_old]                 tools/smooth_check.py at Close-up and Normal, one line per piece's name
"""
from __future__ import annotations

import os
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tools")]


def choices(text):
    return dict(q.split("=") for q in text.split(",")) if text else {}


def tri(kind, size, more=""):
    import bpy  # noqa: F401 - brings mathutils
    from earth_sheet import layout
    from fresing_render.core.vehicles import modular as M
    sp, F = layout(kind, size, **choices(more))
    lay, big, whole = F.FRAME.layout(sp), {}, Counter()
    for c in lay.clashes:
        print("does not go:", c.text)
    for p in lay.pieces():
        big.setdefault((p.module.id, p.kind), []).append(p)
    for (i, k), ps in big.items():
        row = []
        for n, level in enumerate(("close", "near", "light")):
            t = time.time()
            m = M.model_of(ps[0], level, False, {k: (1e9, 1e9, 1e9)})
            got = sum(len(q.T) for q in m.parts)
            whole[level] += got * len(ps)
            row.append(f"{got}{'!!' if got > F.BUDGET[k][n] else ''} ({time.time() - t:.1f}s)")
            if got > F.BUDGET[k][n]:
                c = Counter()
                for q in m.parts:
                    c[q.name] += len(q.T)
                print("   ", i, level, F.BUDGET[k][n], c.most_common(9))
        print(f"{i:22}{k:7}x{len(ps)}", *row)
    print(dict(whole))


KEPT: dict = {}


def keep_shapes():
    """The same shape at the next pose is not drawn again (its solid neither)."""
    import copy
    from fresing_render.core.vehicles import modular as M
    if KEPT:
        return
    make = M.model_of

    def model_of(p, level, split, budget):
        key = p.module.id, level, split, p.mirrored, p.v.key()
        if key not in KEPT:
            KEPT[key] = make(p, level, split, budget)
        m = copy.copy(KEPT[key])
        m.parts = list(m.parts)
        return m
    KEPT["on"] = True
    M.model_of = model_of


def looked(job):
    import bpy  # noqa: F401
    import machine_hits as H
    keep_shapes()
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F
    kind, what = job
    d = V.design("machine_" + kind)
    if isinstance(what, int):
        sp = H.anyone(random.Random(what), [d])
    else:
        sp = V.new(d.kind, design=d.id)
        for k, v in what[0].items():
            sp = V.change(sp, **{k: v})
        for q in F.FRAME.layout(sp).rig.moves:
            if q.id in what[1]:
                sp = {**sp, "to_" + q.id: q.on_step(q.lo + (q.hi - q.lo) * what[1][q.id])}
    lay = F.FRAME.layout(sp)
    said = {k: sp.get(k) for k in ("size", "body", "place", "tool", "run", "arm", "legs", "coupler") if sp.get(k)}
    pose = {k[3:]: round(v, 2) for k, v in sp.items() if k.startswith("to_") and v is not None}
    return said, pose, [c.text for c in lay.clashes], H.hits(lay, nodes=True), H.loose(lay)


def hits(kind, n=0, more=""):
    import bpy  # noqa: F401
    from concurrent.futures import ProcessPoolExecutor
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F
    m, own, jobs = F.module("machine", kind), choices(more), []
    d = V.design("machine_" + kind)
    sets = [{"size": k.id, **own} for k in m.sizes] + [{r: i, **own} for r in ("body", "place", "run", "arm") for i in m.has.get(r, ())[1:] if i and r not in own]
    for c in sets:
        sp = V.new(d.kind, design=d.id)
        for k, v in c.items():
            sp = V.change(sp, **{k: v})
        ids = [q.id for q in F.FRAME.layout(sp).rig.moves]
        jobs += [(kind, (c, p)) for p in [{}, *({q: u} for q in ids for u in (0, .5, 1)), {q: 1 for q in ids}, {q: 0 for q in ids if q not in ("raise",)}]]
    if os.environ.get("EARTH_PART"):                                  # "1/2" = the first half of them
        a, b = map(int, os.environ["EARTH_PART"].split("/"))
        jobs = jobs[a - 1::b]
    print(len(jobs), "to look at", flush=True)
    jobs += [(kind, 1000 + i) for i in range(int(n))]
    bad = defaultdict(list)
    with ProcessPoolExecutor(int(os.environ.get("EARTH_JOBS", "3"))) as pool:
        for said, pose, cl, h, lo in pool.map(looked, jobs, chunksize=2):
            for c in cl:
                bad["DOES NOT GO " + c].append((0, said, pose))
            for a, deep in h:
                bad["IN EACH OTHER " + a].append((deep, said, pose))
            for a, gap in lo:
                bad["LOOSE " + a].append((gap, said, pose))
    print(len(jobs), "machines looked at")
    for k, v in sorted(bad.items(), key=lambda q: -len(q[1])):
        print(len(v), k, *max(v, key=lambda q: q[0]))


def look():
    """The machine ``EARTH_LOOK`` names, for tools/smooth_check.py."""
    from earth_sheet import layout
    kind, size, more, level = os.environ["EARTH_LOOK"].split("|")
    sp, F = layout(kind, size or None, **choices(more))
    return F.make(sp, level)


def smooth(kind, size="", more="", levels="close,near"):
    def run(q):
        env = {**os.environ, "EARTH_LOOK": "|".join((kind, size, more, q)), "PYTHONPATH": os.pathsep.join(sys.path[:3])}
        return subprocess.Popen([sys.executable, os.path.join(ROOT, "tools", "smooth_check.py"), "earth_check:look", "--level", q, "--most", "400"], stdout=subprocess.PIPE, text=True, env=env)
    runs = [(q, run(q)) for q in levels.split(",")]
    for level, p in runs:
        text, got = p.communicate()[0], defaultdict(list)
        for q in text.splitlines():
            m = re.match(r"(steps|dent|light|edge)\s+([\d.]+) \S+\s+([\d.]+) mm\s+(.+?)\s+x (\S+)\s+y (\S+)\s+z (\S+)", q)
            if m:
                got[m[1], m[4]].append((float(m[2]), f"{m[3]} mm", m[5], m[6], m[7]))
        print(text.splitlines()[0] if text else f"{level}: nothing came back")
        for k, v in sorted(got.items(), key=lambda q: -max(x[0] for x in q[1])):
            print("  ", *k, "x", len(v), "worst", *max(v))


if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if q != "--with"]
    if len(a) < 2 or a[0] not in ("tri", "hits", "smooth"):
        sys.exit(__doc__)
    if a[0] == "hits" and "--with" in sys.argv and len(a) == 3:
        a.insert(2, 0)
    {"tri": tri, "hits": hits, "smooth": smooth}[a[0]](*a[1:])
