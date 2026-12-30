"""What is wrong with a forklift or warehouse truck of the frame (task 0891c): size, what does not go together, triangles, parts through each other, loose ones.

    ~/venv/bin/python tools/truck_check.py reach_1_6t[,other] [--ends] [--set size=2,to_lift=3]       --ends = at both ends of every move too
"""
import argparse
import os
import sys

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):                          # one thread each: beside other programs they wait for each other (100 s instead of 8)
    os.environ.setdefault(_k, "1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tests")]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("start")
    p.add_argument("--set", default="")
    p.add_argument("--ends", action="store_true")
    a = p.parse_args(argv)
    import bpy                                                         # noqa: F401 - brings mathutils
    import machine_hits as H
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import kit, machine_frame as F, modular as M
    from truck_sheet import text_of
    bad = 0
    for st in a.start.split(","):
        sp = text_of(st, dict(q.split("=") for q in a.set.split(",") if q))
        lay = F.FRAME.layout(sp)
        s = lay.size()
        print(f"{st}: {s.front - s.rear:.3f} long, {s.width:.3f} wide, {s.height:.3f} high", *[f"\n  DOES NOT FIT: {c}" for c in lay.clashes])
        bad += len(lay.clashes)
        for level in ("close", "near", "light"):
            rows = {}
            for pc in lay.pieces():
                rows[pc.module.id] = rows.get(pc.module.id, 0) + kit.triangles(M.model_of(pc, level, False, F.BUDGET).parts)
            print(f"  {level:5} {sum(rows.values()):7,} triangles:", ", ".join(f"{k} {n:,}" for k, n in sorted(rows.items(), key=lambda q: -q[1])[:7]))
        poses = [("as it drives", sp)]
        if a.ends:
            for q in lay.rig.moves:
                for x in (q.lo, q.hi):
                    poses.append((f"{q.label} {x:g} {q.unit}", V.change(sp, **{"to_" + q.id: x})))
        for name, one in poses:
            L = F.FRAME.layout(one)
            hits, loose = H.hits(L), [q for q in H.loose(L) if q[0] != "BEACON FOOT / BEACON"]          # (a lamp in its dome)
            bad += len(hits) + len(loose)
            print(f"  {name}:", "good" if not hits and not loose else "", *([f"through each other {hits[:8]}"] if hits else []), *([f"loose {loose[:8]}"] if loose else []))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
