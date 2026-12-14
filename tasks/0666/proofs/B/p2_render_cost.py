"""0666 B – render cost of the workshop looks on CURRENT main (all of 0621b–e real at once), against the plain colours.

Every family's report measured its own looks with the OTHER families still stubs (0621b: "with 0621c/d/e still
stubs"; 0621c: "walls / openings / floors are still 0621a's stubs"). This measures them together. Uses 0621a's
``tasks/0621/look_sheet.py`` (build + render), interleaved pairs plain / looks (gate on), after one warm-up render, the
middle of N. Cycles on the CPU, no denoising.

    ~/venv/bin/python tasks/0666/proofs/B/p2_render_cost.py --sets hall,metal --cams out,corner,in --res 480 --samples 32 --n 3
"""
import argparse, json, os, statistics, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tasks", "0621"))
sys.path.insert(0, ROOT)
import look_sheet as LS  # noqa: E402
import time  # noqa: E402

_render = LS.render


def cpu_render(*a, **k):
    """The machine is shared (load 4-8 from other sessions): wall time wandered 3x between equal renders. Count the
    render's CPU seconds of this process (all of Cycles' threads) – what the look costs, whatever else runs."""
    c = time.process_time()
    wall = _render(*a, **k)
    return round(time.process_time() - c, 2), wall

ap = argparse.ArgumentParser()
ap.add_argument("--sets", default="hall")
ap.add_argument("--cams", default="out,corner,in")
ap.add_argument("--res", type=int, default=480)
ap.add_argument("--samples", type=int, default=32)
ap.add_argument("--n", type=int, default=3)
ap.add_argument("--out", default="/tmp/0666B_render")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
rows = []
for s in a.sets.split(","):
    for cam in a.cams.split(","):
        t = {True: [], False: []}
        LS.build(LS.SETS[s], True, True, "used")
        cpu_render(os.path.join(a.out, "warm.png"), cam, a.res, a.samples, False)      # warm-up
        walls = {True: [], False: []}
        for i in range(a.n):
            for plain in (True, False):
                info = LS.build(LS.SETS[s], plain, True, "used")
                c, w = cpu_render(os.path.join(a.out, f"{s}_{cam}_{'plain' if plain else 'looks'}.png"),
                                  cam, a.res, a.samples, False)
                t[plain].append(c)
                walls[plain].append(w)
        p, l = statistics.median(t[True]), statistics.median(t[False])
        row = dict(set=s, cam=cam, plain_s=p, looks_s=l, ratio=round(l / p, 2), plain_all=t[True], looks_all=t[False],
                   wall_plain=walls[True], wall_looks=walls[False],
                   materials=info["materials"], nodes=info["nodes"])
        rows.append(row)
        print(json.dumps(row), flush=True)
print("\nset      cam     plain CPU s  looks CPU s  ratio")
for r in rows:
    print(f"{r['set']:8} {r['cam']:7} {r['plain_s']:7} {r['looks_s']:8} {r['ratio']:6}")
