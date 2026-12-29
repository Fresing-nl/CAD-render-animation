"""Task 0928: lifting plans made at random – one or two cranes, on land and at sea – and everything the plan says of them at a
frame of a built film, as plain numbers.

    ~/venv/bin/python tests/still_scenes.py <first> <last>      # those plans, with None, Calm and Lively: what differs
"""

from __future__ import annotations

import json
import math
import os
import random
import re
import sys

import numpy as np

if __name__ == "__main__":
    sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
os.environ.setdefault("FRESING_LIFTING_UNDERSTOOD", "1")

import bpy  # noqa: E402

import sea_winch_scenes as W  # noqa: E402
import swing_scenes as S  # noqa: E402

STYLES = ("NONE", "CALM", "LIVELY")
SAME = 0.0005                    # m
SAY_WINCH = bool(os.environ.get("SAY_WINCH"))     # print what the winch's line is made from


def plate(sc, name, z, at=(0.0, 0.0), half=60.0):
    x, y = at
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x - half, y - half, z), (x + half, y - half, z), (x + half, y + half, z), (x - half, y + half, z)], [],
                   [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    W.update()
    return ob


def on_hook(sc, crane, size=(1.0, 1.0, 1.0), mass=0.5, sling=2.0, name="Cube"):
    """A box hung on the crane's hook where that is now."""
    from fresing_render.blender import lifting, lifting_rig as RG
    with lifting.on_still_sea(sc):
        h = lifting.hook_world(sc, crane)
        ld = lifting.new_box(sc, size, mass, location=(h[0], h[1], h[2] - 4.0 - sling - size[2]), name=name)
        W.update()
        P = RG.load_points(ld)
        lo, hi = P.min(0), P.max(0)
        for x in (lo[0] + 0.1, hi[0] - 0.1):
            for y in (lo[1] + 0.1, hi[1] - 0.1):
                RG.add_point(sc, ld, ld.box, (x, y, hi[2]))
    ld.sling_length = ld.leg_length = sling
    lifting.hang(sc, crane, ld)
    W.update()
    return next(x for x in lifting.plan(sc).loads if x.hung_on == crane.name)


def land(r):
    """The AT-40's lift; often a second one whose load hangs over, beside or under the first one's way."""
    from fresing_render.blender import lifting
    sc = W.new()
    _c, _ld, a, _h = S.mobile(sc, "NONE", slew=r.uniform(20.0, 75.0), seconds=r.uniform(3.0, 6.0), rest=0.5)
    if r.random() < 0.7:
        c2 = lifting.place(bpy.context, os.path.join(lifting.LL.BUILTIN_DIR, "AT-40"), (r.uniform(-14, -8), r.uniform(15, 18), 0),
                           r.uniform(0, 6))
        lifting.apply_pose(sc, c2, "Set up")
        lifting._update()
        size, sling = [r.uniform(0.6, 3.0) for _ in range(3)], r.uniform(1.5, 3.0)
        way = math.atan2(8.0, 5.5) + math.radians(r.uniform(15.0, 75.0))      # (over the first load's way)
        x, y = 9.7 * math.cos(way) + r.uniform(-1, 1), 9.7 * math.sin(way) + r.uniform(-1, 1)
        got = lifting.hook_to(sc, c2, (x, y, r.uniform(3.35, 3.7) + size[2] + sling + 0.7))
        assert got.ok, got.reason
        lifting._update()
        on_hook(sc, c2, size, 1.0, sling, "Other")
        j = J(sc, c2, "slew")
        from fresing_render.blender import joints
        S.step(a, j, r.uniform(0, 2), r.uniform(3, 5), joints.get_value(j) + math.radians(r.uniform(-50, 50)))
    if r.random() < 0.5:                             # (something the loads pass over)
        plate(sc, "Bed", r.uniform(0.3, 1.9), (r.uniform(-4, 6), r.uniform(6, 10)), 2.5)
    return sc, a


def J(sc, crane, role):
    from fresing_render.blender import joints, lifting
    return joints.find(sc, lifting.prefix(crane) + lifting.rig_of(crane).role[role])


def sea(r, modes=None):
    """The two test cranes on the app's own vessel in the waves, each with its winch mode."""
    from fresing_render.blender import deck_example as DE
    sc = W.on_deck(r.choice(("WIND", "ROUGH")), strong=r.random() < 0.7)
    both = r.random() < 0.5
    DE.set_to(sc, W.crane(sc), Hoist=r.uniform(500.0, 3000.0), Slew=r.uniform(-10, 20))
    for n in (W.P, W.A):
        w = W.crane(sc, n).winch
        w.delay_known = True
        if n == W.A:
            w.speed, w.accel, w.delay = r.uniform(0.5, 3.0), r.uniform(0.5, 2.0), 0.2
        w.unit_stroke, w.unit_period, w.unit_min, w.unit_max = 4.0, 20.0, 0.1, 50.0
        for m in ("active", "passive", "tension"):
            w.modes = w.modes | {m}
    names = (W.P, W.A) if both else (W.P,)
    modes = modes or [r.choice(("OFF", "PASSIVE", "ACTIVE", "TENSION")) for _ in names]
    for n, m in zip(names, modes):
        on_hook(sc, W.crane(sc, n), [r.uniform(0.6, 1.5) for _ in range(3)], 0.5, r.uniform(1.5, 2.5), "Load " + n[5:9])
    quay = plate(sc, "Quay", r.uniform(-1.0, 0.5), (0, 0), 80.0)
    from fresing_render.blender import winch_sea
    for n, m in zip(names, modes):
        if m == "TENSION" or r.random() < 0.3:
            W.crane(sc, n).sea_on_name, W.crane(sc, n).sea_on = "Quay", winch_sea.key_of(quay)
        W.mode(sc, m, n)
    s = r.uniform(0.3, 1.0)
    a = W.film(sc, 5.0, [(W.P, "Slew", s, r.uniform(1.5, 3.0), r.uniform(25, 50)),
                         (W.P, "Hoist", s + 1.0, 2.0, r.uniform(800.0, 3000.0))])
    return sc, a


def moving_text(text: str) -> tuple:
    """(the words, the numbers in them)."""
    n = r"-?\d+(?:\.\d+)?(?:e-?\d+)?"
    return re.sub(n, "#", text), [float(x) for x in re.findall(n, text)]


def rating(inp) -> tuple:
    r = inp.rate()
    return r.rating, r.words, inp.kg, repr(inp.angles), repr(inp.lean), inp.off_level


def winch(sc, c) -> tuple:
    from fresing_render.blender import winch_sea
    winch_sea.line(sc, c)                          # (asks for the numbers that are not there)
    winch_sea.sync(sc)
    return winch_sea.line(sc, c)


def said(sc) -> dict:
    """What the plan says of every crane with its load at the frame shown."""
    from fresing_render.blender import gear_rating as GRT, lifting, lifting_landing, lifting_path as LP, lifting_rig as RG, \
        lifting_zones as LZ, ui_lifting
    import test_lifting_swing as T
    out = {}
    for c in lifting.plan(sc).cranes:
        ld = next((x for x in lifting.plan(sc).loads if x.hung_on == c.name), None)
        if ld is None:
            continue
        lifting.forget()
        LP.forget()
        lifting.plan(sc).crane_index = list(lifting.plan(sc).cranes).index(c)
        lifting.plan(sc).load_index = list(lifting.plan(sc).loads).index(ld)
        g = RG.ground_gap(sc, ld)
        few = RG.ground_gap(sc, ld, base=(RG.load_points(ld, rest=True), RG.ignored(sc, ld), RG.on_other_hooks(sc, RG.ignored(sc, ld))), most=RG.LIVE_MOST)
        rows = LP.live_rows(sc, c, ld, force=True)
        words = T.Texts()
        ui_lifting.FRESING_PT_lifting_load.draw(type("P", (), {"layout": words})(), bpy.context)
        view = LZ.view_data(sc, c, ld)
        one = {"gap": (g["gap"], g["what"]), "live gap": (few["gap"], few["what"]), "bottom": LP.load_bottom(ld),
               "target": LP.hook_target(sc, c, ld, (3.0, 3.0, 0.0)).tolist(), "problem": RG.ground_problem(sc, ld),
               "radius": LZ.load_radius(ld), "zone": repr(view["zone"]), "hook": view["hook"],
               "cog": (RG.to_still(ld) @ np.append(lifting.cog_world(ld), 1.0))[:3].tolist(),
               "readout": repr(lifting.readout(sc, c, ld)), "bar": repr(LP.bar_numbers(sc)), "words": words.out,
               "stale": RG.stale(sc, ld), "rating": rating(GRT.of(ld)), "winch": winch(sc, c),
               "standing": lifting_landing.standing(ld)}
        for x in rows:
            one["row " + x.id] = (x.status, x.value, x.limit, x.words, x.measure)
            if x.id == "CLR" and x.measure is not None and abs(x.measure) < SAME and " (machine)" in x.words:
                # (a load through two parts of a crane touches both: which one is named is a toss of the last digit)
                one["row CLR"] = (x.status, x.value, x.limit, x.measure)
        out[c.name] = one
    return out


def differ(p, q, same=SAME) -> bool:
    """Not the same: other words, or a number further off than ``same`` (a rounded one: than its last digit)."""
    if isinstance(p, bool) or isinstance(q, bool) or p is None or q is None:
        return p != q
    if isinstance(p, (int, float)):
        return not abs(p - q) <= same
    if isinstance(p, str):
        if p == q:
            return False
        (a, x), (b, y) = moving_text(p), moving_text(q)
        return a != b or len(x) != len(y) or any(abs(u - v) > 0.0105 for u, v in zip(x, y))
    if isinstance(p, dict):
        return p.keys() != q.keys() or any(differ(p[k], q[k], same) for k in p)
    return len(p) != len(q) or any(differ(u, v, same) for u, v in zip(p, q))


def compare(sc, a, styles=STYLES, looks=13) -> tuple:
    """([what differs from None: (style, frame, crane, what, None's, the style's)], the furthest a load swung, m)."""
    from fresing_render.blender import animation, lifting, lifting_rig as RG, winch_sea
    cranes = list(range(len(lifting.plan(sc).cranes)))
    ref, out, most = {}, [], 0.0
    for style in styles:
        for i in cranes:
            lifting.plan(sc).cranes[i].load_swing = style
        n = animation.bake(sc, a)["frames"]
        for f in range(1, n + 1, max(1, n // looks)):
            sc.frame_set(f)
            now = said(sc)
            if SAY_WINCH and f == 1:
                print("WINCH", style, [json.loads(j.motion[winch_sea.SAID])["hook"] for j in sc.fresing.joints
                                       if j.motion is not None and winch_sea.SAID in j.motion], flush=True)
            for ld in lifting.plan(sc).loads:
                if ld.rig_state == "HUNG":
                    most = max(most, float(np.linalg.norm((RG.still_matrix(ld) - RG.rest_matrix(ld))[:2, 3])))
            if style == styles[0]:
                ref[f] = now
                continue
            for c, one in now.items():
                for k in sorted(set(one) | set(ref[f][c])):
                    p, q = ref[f][c].get(k), one.get(k)
                    if differ(p, q):
                        out.append((style, f, c, k, p, q))
        animation.clear_keys(sc, forget=True)
        W.update()
    return out, most


def plan(seed: int):
    r = random.Random(928000 + seed)
    return land(r) if seed % 2 == 0 else sea(r)


if __name__ == "__main__":
    import time
    from collections import Counter

    import fresing_render
    fresing_render.register()
    bad = 0
    for seed in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        t = time.time()
        sc, a = plan(seed)
        from fresing_render.blender import lifting
        modes = [c.sea_mode for c in lifting.plan(sc).cranes]
        got, most = compare(sc, a)
        bad += bool(got)
        print(f"PLAN {seed} {'land' if seed % 2 == 0 else 'sea ' + '/'.join(modes)} loads {len(lifting.plan(sc).loads)} swung "
              f"{most * 1000:.0f} mm {'SAME' if not got else 'DIFFERS ' + str(dict(Counter(g[3] for g in got)))} "
              f"{time.time() - t:.0f} s", flush=True)
        for g in got[:int(os.environ.get("SHOW", 4))]:
            print("   ", str(g)[:700], flush=True)
    print("DIFFERENT", bad)
    os._exit(0)
