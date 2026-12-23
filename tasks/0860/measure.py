"""Task 0860a: many numbers per kind through the generator – every check of the app and a builder's own (tests/
workshop_gen_checks.py) on each –, what was left out and why, and the time one takes. No Blender.

    ~/venv/bin/python tasks/0860/measure.py                    # 2,000 numbers per kind, on 4 cores (~1.5 min)
    ~/venv/bin/python tasks/0860/measure.py --numbers 500 --fixed      # … with random wishes of the user on top
"""

from __future__ import annotations

import argparse
import collections
import multiprocessing
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from workshop_gen_checks import complaints  # noqa: E402

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_doors as D  # noqa: E402
from fresing_render.core import workshop_gen as G  # noqa: E402
from fresing_render.core import workshop_kinds as K  # noqa: E402


def random_wishes(kind: str, n: int) -> dict:
    """One to four things a user could type, also silly ones inside the ranges."""
    r, lim = G.Rng(n, "wishes"), K.table()[kind]["limits"]
    out = {}
    for _ in range(1 + r.below(4)):
        w = r.pick(G.WISHES)
        if w.what == "distance" and w.key in lim:
            out[w.key] = r.pick((lim[w.key][0], lim[w.key][1], *(r.stepped(*lim[w.key], 0.1) for _ in range(6))))
        elif w.what == "choice":
            out[w.key] = r.pick(w.choices)[0]
        elif w.what == "tick":
            out[w.key] = r.chance(0.7)
        elif w.what == "crane":
            out[w.key] = r.pick((True, False, 1.0, 5.0, 12.5, 50.0))
        elif w.what == "count":
            out[w.key] = min(max(r.below(5), lim.get(w.key, (0, 9))[0]), lim.get(w.key, (0, 9))[1])
        else:
            out[w.key] = r.stepped(2.0, 45.0, 1.0)
    return out


def run(job) -> dict:
    kind, first, last, fixed = job
    bad, left, ex = collections.Counter(), collections.Counter(), {}
    slow, total, looks = 0.0, 0.0, collections.Counter()
    for n in range(first, last):
        size, wish = K.SIZES[n % 3], random_wishes(kind, n) if fixed else None
        t = time.process_time()
        m = G.make(kind, size, n, fixed=wish)
        t = time.process_time() - t
        slow, total = max(slow, t), total + t
        looks[m.ws.rooms[0].more["looks"]["set"]] += 1
        for x in m.left_out:
            left[x.code] += 1
            ex.setdefault("left " + x.code, f"{size} {n}: {x.sentence()}")
        found = [(p.code, p.sentence()) for p in W.check(m.ws) + D.problems(m.ws)]
        found += [("builder " + a, b) for a, b in complaints(m.ws)]
        if fixed:
            found += [("fixed " + a, b) for a, b in broken_wishes(m, wish)]
        for code, text in found:
            bad[code] += 1
            ex.setdefault(code, f"{size} {n} {wish or ''}: {text}")
    return dict(kind=kind, bad=bad, left=left, ex=ex, slow=slow, total=total, looks=looks)


def broken_wishes(m, wish: dict) -> list:
    """What the user fixed and does not find back – unless ``left_out`` says so."""
    ws, said = m.ws, {x.code for x in m.left_out}
    hall = ws.rooms[0]
    xs, ys = [p[0] for k, p in ws.nodes.items() if k in "ABCD"], [p[1] for k, p in ws.nodes.items() if k in "ABCD"]
    big = [o for o in ws.openings if o.kind in ("roller", "sectional") or (hall.name == "Shed" and o.kind != "window")]
    is_, out = {"length": max(xs) - min(xs), "width": max(ys) - min(ys), "eaves": hall.eaves, "roof": hall.roof}, []
    is_["annex"], is_["mezzanine"] = len(ws.rooms) > 1, any(x["id"] == "m1" for x in ws.mezzanines)
    is_["crane"], is_["doors"] = bool(ws.cranes), len(big)
    is_["looks"] = hall.more["looks"]["set"]
    if hall.roof != "flat":
        is_["pitch"] = hall.pitch
    if hall.roof in ("pitched", "mono"):
        is_["roof_lights"] = hall.roof_lights
    for key, v in wish.items():
        if key not in is_ or key in said or (key == "doors" and "door" in said):
            continue
        want = bool(v) if key == "crane" else v
        same = abs(is_[key] - want) < 1e-6 if G._is_num(want) else is_[key] == want
        if not same:
            out.append((key, f"wanted {v}, got {is_[key]}"))
        if key == "crane" and G._is_num(v) and ws.cranes and ws.cranes[0]["cranes"][0]["capacity_t"] != v:
            out.append((key, f"wanted {v} t, got {ws.cranes[0]['cranes'][0]['capacity_t']} t"))
    if "windows" in wish and (wish["windows"] != "none") != any(
            o.kind == "window" and o.wall in ("wAB", "wCD", "wBC", "wDA") for o in ws.openings) and "windows" not in said:
        out.append(("windows", f"wanted {wish['windows']}"))
    for key, name in (("door_width", "width"), ("door_height", "height")):
        if key in wish and big and not {"door_size", key} & said and any(abs(getattr(o, name) - wish[key]) > 1e-6 for o in big):
            out.append((key, f"wanted {wish[key]}, got {[getattr(o, name) for o in big]}"))
    if "front" in wish and big and any((o.wall == "wDA") != (wish["front"] == "gable") for o in big):
        out.append(("front", f"wanted {wish['front']}, got {[o.wall for o in big]}"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--numbers", type=int, default=2000)
    ap.add_argument("--kinds", default=",".join(K.ORDER))
    ap.add_argument("--fixed", action="store_true")
    a = ap.parse_args()
    step = max(1, a.numbers // 8)
    jobs = [(k, i, min(i + step, a.numbers), a.fixed) for k in a.kinds.split(",") for i in range(0, a.numbers, step)]
    with multiprocessing.Pool(4) as pool:
        got = pool.map(run, jobs, chunksize=1)
    wrong = 0
    for kind in a.kinds.split(","):
        rows = [g for g in got if g["kind"] == kind]
        bad, left = sum((g["bad"] for g in rows), collections.Counter()), sum((g["left"] for g in rows),
                                                                             collections.Counter())
        wrong += sum(bad.values())
        print(f"{kind}: {sum(bad.values())} problems · left out {dict(left)} · looks "
              f"{dict(sum((g['looks'] for g in rows), collections.Counter()))} · {sum(g['total'] for g in rows) / a.numbers * 1000:.1f}"
              f" ms each, the slowest {max(g['slow'] for g in rows) * 1000:.1f} ms")
        seen = {}
        for g in rows:
            for k, v in g["ex"].items():
                seen.setdefault(k, v)
        for k, v in sorted(seen.items()):
            print(f"    {k}{' x' + str(bad[k]) if k in bad else ''}: {v}")
    print("problems in all:", wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
