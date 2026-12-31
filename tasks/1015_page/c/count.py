"""Every thing in every choice drawn at three levels: triangles against the limits, what fails, how long. ``count.py [ids …]``"""
import itertools, os, sys, time, traceback  # noqa: E401
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import bpy  # noqa: E402,F401  (brings mathutils)
import numpy as np  # noqa: E402
from fresing_render.core import garden_things as G  # noqa: E402


def one(tid):
    t = G.things()[tid]
    most, slow, bad = [0, 0, 0], 0.0, ""
    combos = [{}] + [{w: v} for w, vs in t.choices.items() for v in vs[1:]]
    for c in combos:
        for size in {t.size, *(q for q in (t.least, t.most) if q)}:
            for form in range(t.forms):
                for k, lv in enumerate(G.LEVELS):
                    if lv == "close" and (form or size != t.size):
                        continue
                    s = time.time()
                    try:
                        a = G.ask(t.id, size=size, number=form, **c)
                        q = G.draw(a, lv)
                    except Exception as e:
                        bad = f"{c} {size} {lv}: {type(e).__name__} {e} @ {traceback.extract_tb(e.__traceback__)[-1].name}:{traceback.extract_tb(e.__traceback__)[-1].lineno}"
                        continue
                    slow = max(slow, time.time() - s)
                    most[k] = max(most[k], len(q["T"]))
                    i = G.info(a)
                    lo, hi = q["V"].min(0), q["V"].max(0)
                    if lv == "near" and (lo[2] < -i.deep - .02 or hi[2] > i.height + .06 or hi[2] < i.height - .25):
                        bad = bad or f"{c} {size} form {form}: z {lo[2]:.2f} … {hi[2]:.2f}, says {i.height}"
                    if not np.isfinite(q["V"]).all() or not np.isfinite(q["N"]).all():
                        bad = f"{c} {size}: not finite"
    over = [lv for k, lv in enumerate(G.LEVELS) if most[k] > G.LIMITS[t.group][k]]
    return (f"{t.id:16s} {t.group:6s} {most[0]:7d} {most[1]:6d} {most[2]:4d} {slow:5.2f}s {'OVER ' + str(over) if over else ''} {bad}")


if __name__ == "__main__":
    from multiprocessing import Pool
    ids = [i for i in G.things() if len(sys.argv) < 2 or i in sys.argv[1:]]
    with Pool(4) as p:
        for line in p.imap(one, ids, chunksize=1):
            print(line, flush=True)
