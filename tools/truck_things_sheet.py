"""Pictures of the things on a truck (task 0883f): bull bars, lamps, signs and gear on 0883b's cabs, and the page the owner ticks.

    ~/venv/bin/python tools/truck_things_sheet.py shot --cab long_round --size high --with '{"front": [["bull_bar", {"lamps": 4}]]}' --view front --out /tmp/look
    ~/venv/bin/python tools/truck_things_sheet.py shot … --cam "5,-3,1.4 1.4,0,1 60 .7" --grey --dusk --level near
    ~/venv/bin/python tools/truck_things_sheet.py page --out tasks/0883_page/f [--only 0/3]                (what is missing only; three programs at once: 0/3, 1/3, 2/3)

``adapt`` puts 0883b's cabs into the truck's frame, their places measured on the shape; a cab that has its own ``MODULE`` there already stays.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pickle
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import bpy                                                                               # noqa: E402,F401
import numpy as np                                                                       # noqa: E402

# view: camera, what it looks at, lens (mm), height by width
VIEWS = {
    "corner": ((6.6, 4.4, 1.75), (.35, 0, 1.75), 52, .78), "front": ((5.6, 2.7, 1.35), (1.25, -.05, 1.02), 58, .66), "face": ((6.4, 1.5, 2.0), (1.0, 0, 1.75), 48, .95),
    "low": ((4.4, 2.1, .75), (1.4, .30, .72), 55, .62), "roof": ((5.4, 3.4, 4.4), (.35, 0, 3.55), 55, .52), "roof_rear": ((-3.6, 3.6, 4.9), (-.30, 0, 3.72), 55, .56), "screen": ((4.6, 1.5, 2.5), (1.0, 0, 2.75), 48, .55),
    "side": ((1.7, 6.2, 1.8), (-.9, 1.0, 1.75), 50, .70), "along": ((3.4, 9.6, 1.5), (-2.2, .6, 1.25), 50, .50), "behind": ((-3.6, 3.3, 2.6), (-1.05, 0, 1.75), 45, .72), "rear": ((-9.6, 3.6, 1.7), (-5.2, 0, .95), 55, .62),
    "pane": ((4.2, 1.2, 2.55), (1.0, 0, 2.35), 55, .60),
}


# --------------------------------------------------------------------------------------------- 0883b's cabs in the frame
def _rays(parts):
    from mathutils.bvhtree import BVHTree
    V, T, n = [], [], 0
    for p in parts:
        V.append(p.V), T.append(p.T + n)
        n += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(T).tolist())


def _first(tree, at, look):
    hit = tree.ray_cast(at, look)[0]
    return None if hit is None else tuple(hit)


def _front(tree, y, zs):
    got = [h[0] for z in zs if (h := _first(tree, (5.0, y, z), (-1, 0, 0)))]
    return max(got) if got else None


def _bend(tree, half, zs, at=None):
    mid = _front(tree, 0.0, zs)
    ys = [q for q in (0.0, .2, .4, .55, .7, .8, .9, .98, 1.05, 1.12, 1.18) if q <= half + .05]
    out, last = [], 0.0
    for y in ys:
        x = _front(tree, y, zs)
        last = min(.02, x - mid) if x is not None else last - .05
        out.append((y, round(last, 3)))
    return mid, tuple(out)


SIZES = {("long_round", "sleeper"): "sleeper", ("long_round", "high"): "high", ("long_round", "extra_high"): "extra_high", ("site", "day"): "day", ("site", "short_day"): "short_day", ("site", "sleeper"): "sleeper_low"}
OWN = ("BEACON", "ANTENNA")                                                              # what 0883b still draws on the cab itself and is a choice here


def adapt():
    """The cabs of ``cabs/`` that are not in the frame yet, with their places measured on the shape."""
    from functools import lru_cache
    from fresing_render.core.vehicles import cab_kit, truck_frame as F
    from fresing_render.core.vehicles.kit import Model
    if any(getattr(sys.modules.get(f"fresing_render.core.vehicles.cabs.{i}"), "MODULE", None) for i in ("long_round", "site")):
        return
    kept = {}

    here = os.path.dirname(cab_kit.__file__)
    code = hashlib.sha256(b"".join(open(os.path.join(here, f), "rb").read() for f in ("cab_kit.py", "kit.py", "parts.py", "cabs/long_round.py", "cabs/site.py")) + open(__file__, "rb").read()).hexdigest()[:12]

    def on_disk(name, work):
        """What takes long, kept beside the pictures of one session (a cab takes 15 - 30 s)."""
        f = os.path.join(tempfile.gettempdir(), f"fr_things_{code}_{name}.pickle")
        if not os.path.exists(f):
            got = work()
            with open(f + str(os.getpid()), "wb") as h:
                pickle.dump(got, h)
            os.replace(f + str(os.getpid()), f)
        with open(f, "rb") as h:
            return pickle.load(h)

    def model(kind, size, level):
        k = (kind, size, level)
        if k not in kept:
            def work():
                c = cab_kit.cab(kind, SIZES[kind, size], level)
                c.skin = None
                return c
            kept[k] = on_disk("_".join(k), work)
        return kept[k]

    @lru_cache(None)
    def seam(kind, size):
        return on_disk(f"seam_{kind}_{size}", lambda: measured(kind, size))

    def measured(kind, size):
        c, M = model(kind, size, "close"), F.Mount
        own = [p for p in c.cab + c.fixed if not p.name.startswith(("MIRROR", "NUMBER PLATE", "BEACON", "ANTENNA", "DOOR HANDLE", "HANDLE"))]
        tree = _rays([p for p in own if p.name != "SUN VISOR"])
        with_visor = _rays(own)
        up, left, fore = (0.0, 0.0, 1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)
        out, at = {}, {k: v[0] for k, v in c.mounts.items()}
        x, bend = _bend(tree, 1.15, np.linspace(.40, .85, 7))
        out["bumper"] = M((round(x, 3), 0.0, .62), fore, 1.10, .32, bend)
        z = at["grille"][2] + (.05 if kind == "long_round" else -.20)
        x, bend = _bend(tree, 1.10, np.linspace(z - .20, z + .20, 7))
        out["grille"] = M((round(x, 3), 0.0, round(z, 3)), fore, 1.05, .30, bend)
        for n, x0, half, deep in (("roof_front", at["roof_front"][0], 1.0, .14), ("roof_rear", (c.back + at["roof_front"][0] - .16) / 2, 1.05, min(.40, (at["roof_front"][0] - .16 - c.back) / 2))):
            zs = []
            for y in (0.0, .3, .5, .65, .8, .9, 1.0, 1.06):
                h = [q[2] for d in ((-.05, 0.0, .05) if n == "roof_front" else (-deep * .7, 0.0, deep * .7)) if (q := _first(tree, (x0 + d, y, 6.0), (0, 0, -1)))]
                zs.append((y, max(h) if n != "roof_front" else h[1]))
            mid = max(q for _y, q in zs)
            out[n] = M((round(x0, 3), 0.0, round(mid, 3)), up, half, round(deep, 3), tuple((y, round(q - mid, 3)) for y, q in zs))
        zv = at["over_screen"][2]
        x, bend = _bend(with_visor, 1.0, np.linspace(zv - .10, zv + .10, 9))
        out["screen"] = M((round(x, 3), 0.0, round(zv, 3)), fore, 1.0, .10, bend)
        xd = c.back + (.17 if kind == "long_round" else .12)
        y = max(h[1] for zz in np.linspace(1.6, 2.7, 6) if (h := _first(tree, (xd, 4.0, zz), (0, -1, 0))))
        out["door"] = M((round(xd, 3), round(y, 3), 2.1), left, .15 if kind == "long_round" else .11, .85)
        y = max(h[1] for zz in (1.13, 1.16, 1.2) if (h := _first(tree, (.95, 4.0, zz), (0, -1, 0))))
        ys = {zz: h[1] for zz in np.arange(1.10, .55, -.02) if (h := _first(tree, (.95, 4.0, float(zz)), (0, -1, 0)))}
        top = next((float(zz) for zz, q in ys.items() if q < y - .15), .92)            # the steps' pocket begins here: the lamps hang from its upper edge
        out["step"] = M((.95, round(y - .02, 3), round(top - .005, 3)), left, .22, .10)
        out["back"] = M((round(c.back, 3), 0.0, round(c.roof - .40, 3)), (-1.0, 0.0, 0.0), 1.0, .30)
        pane = _rays([p for p in c.cab if p.name == "WINDSCREEN"])
        zs = [z for z in np.arange(1.5, 3.3, .02) if _first(pane, (5, 0, float(z)), (-1, 0, 0))]
        for n, z in (("pane", zs[-1] - .02), ("dash", zs[0] + .02)):
            mid = _first(pane, (5, 0, float(z)), (-1, 0, 0))[0]
            bend = tuple((y, round(h[0] - mid, 3)) for y in (0, .3, .5, .7, .8, .9, 1.0) if (h := _first(pane, (5, y, float(z) if n == "pane" else float(z) + .03), (-1, 0, 0))))
            out[n] = M((round(mid - .03, 3), 0.0, round(float(z), 3)), fore, min(1.0, bend[-1][0]), .30, bend)
        t = cab_kit.cabs()[kind]
        return F.Seam(back=round(c.back, 3), roof=round(c.high, 3) if kind == "long_round" else round(c.roof, 3), front=round(c.nose, 3), width=round(min(c.width, 2.55), 3), frame=t.frame, under=round(c.under - t.frame, 3), side=-.95 if kind == "long_round" else -.90, mounts=out)

    def make(kind):
        def run(v):
            c = model(kind, v.cab_size, v.level)
            return Model([p for p in c.cab + c.fixed + c.ties if not p.name.startswith(OWN)], c.skin, [q for q in c.lamps if not q.name.startswith("beacon")], steer=c.steer, logo=list(c.logo))
        return run
    from dataclasses import replace
    for kind in ("long_round", "site"):
        old = F.module("cab", kind)
        if old is None or getattr(old, "sheet", False):
            continue
        sizes = tuple(s for k, s in SIZES if k == kind)
        F.drop("cab", kind)
        F.add(replace(old, make=make(kind), seam=lambda v, kind=kind: seam(kind, v.cab_size), sizes=sizes, close=True, asks=("cab_size",)))


# --------------------------------------------------------------------------------------------- the truck in the scene
class Set:
    """One scene with a camera; the shapes are kept, so the next truck with the same cab stands there at once."""
    def __init__(self, samples=16, dusk=False, grey=False, exposure=None):
        import cab_sheet as C
        self.C, self.dusk, self.is_grey, self.kept, self.there = C, dusk, grey, {}, []
        if hasattr(bpy.types.Scene, "fresing"):                       # a second scene in this program
            import fresing_render
            fresing_render.unregister()
        self.scene = C.ready(samples)
        self.cam, self.sun = C.stage(self.scene, dusk, .42 if grey else 1.0)
        C.grey(self.scene, grey)
        adapt()

    def truck(self, design="long_round", level="close", state=None, colour="", at=(0, 0, 0), keep=False, on=(), **choices):
        from fresing_render.core import vehicles as V
        from fresing_render.core.vehicles import modular, truck_frame as F, bake
        from fresing_render.blender import vehicles as B, lamps as L
        from mathutils import Matrix
        sp = V.new("truck", design="truck_" + design, dirt=0.0, seed=3)
        sp, said = V.change(sp, **choices), []
        sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour or F.module("cab", design).colour}
        state = state or ("DRIVING" if self.dusk else "OFF")
        if not keep:
            for ob in self.there:
                ob.hide_render = True
                ob.hide_viewport = True
            self.there = []
        lay, numbers, seen = F.FRAME.layout(sp), B.numbers(sp), {}
        for text in V.problems(sp):
            said.append(text)
        for p in lay.pieces():
            k = (p.key, level, tuple(p.turn), state, tuple(on))
            n = seen[k] = seen.get(k, -1) + 1
            have = self.kept.setdefault(k, [])
            if n >= len(have):
                m = modular.placed(modular.model_of(p, level, False, F.BUDGET), modular.replace(p, at=(0.0, 0.0, 0.0)))
                parts = [q for q in m.parts if not (self.is_grey and q.mat in ("clear", "glass", "lens_glass"))]
                if not parts:
                    continue
                a, names = bake._arrays(parts, m, {})
                me = B._mesh(p.module.id, a, names, m.lamps)
                ob = bpy.data.objects.new(p.module.id, me)
                self.scene.collection.objects.link(ob)
                ob["fr_far"] = 0
                if not self.is_grey and m.lamps:
                    L.add(self.scene, ob, state, lights=self.dusk)
                    for q in ({"pos", "low", *on} if self.dusk else on):        # the state asks the app's sun for dusk; this scene has none
                        L.set_function(ob, q, 1.0)
                have.append(ob)
            ob = have[n]
            for w in [ob, *ob.children_recursive]:
                w.hide_render = w.hide_viewport = False
            ob.matrix_world = Matrix.Translation([a + b for a, b in zip(p.at, at)])
            for q, x in numbers.items():
                ob[q] = x
            self.there += [ob, *ob.children_recursive]
        self.lay, self.sp = lay, sp
        return said

    def shoot(self, path, view, width=640, cam=None):
        at, to, lens, shape = cam or VIEWS[view]
        self.C.shoot(self.scene, self.cam, self.sun, path, at, to, lens, shape, width, self.is_grey)


def moved(view, lay):
    """A view made for the long-distance cab, shifted to where this truck has the same place."""
    at, to, lens, shape = VIEWS[view]
    d = [0.0, 0.0, 0.0]
    s = lay.seam
    if view in ("roof", "roof_rear"):
        d[2] = s.mounts["roof_rear"].at[2] + lay.drop - 3.68
        d[0] = s.mounts["roof_front" if view == "roof" else "roof_rear"].at[0] - (.82 if view == "roof" else -.09)
    elif view in ("screen", "pane"):
        d[2] = s.mounts["screen"].at[2] + lay.drop - 3.08
    elif view == "behind":
        d[0] = s.back + .85
    elif view == "rear":
        d[0] = lay.end + 5.2
    return tuple(a + b for a, b in zip(at, d)), tuple(a + b for a, b in zip(to, d)), lens, shape


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("shot", "page"))
    p.add_argument("--cab", default="long_round")
    p.add_argument("--size", default="")
    p.add_argument("--with", dest="more", action="append", default=[], help="choices as JSON; several: a picture each")
    p.add_argument("--view", action="append", default=[])
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="look")
    p.add_argument("--width", type=int, default=560)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--state", default="")
    p.add_argument("--colour", default="")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--on", default="", help="lamps on beside the state's: high,cab,work,beacon,fogf")
    p.add_argument("--only", default="0/1")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if a.what == "page":
        import truck_things_page
        return truck_things_page.make(a.out, a.only, a.samples)
    t = time.time()
    s = Set(a.samples, a.dusk, a.grey)
    import cab_sheet as C
    for k, more in enumerate(a.more or ["{}"]):
        said = s.truck(a.cab, a.level, a.state or None, a.colour, on=tuple(q for q in a.on.split(",") if q), **{**({"cab": a.size} if a.size else {}), **json.loads(more)})
        print("made", round(time.time() - t, 1), "s", *said, *s.lay.notes(), flush=True)
        for v in a.view or ([] if a.cam else ["front"]):
            f = os.path.join(a.out, f"{a.name}{k}_{v}.jpg")
            s.shoot(f, v, a.width, moved(v, s.lay))
            print(f, round(time.time() - t, 1), flush=True)
        for i, c in enumerate(a.cam):
            s.shoot(os.path.join(a.out, f"{a.name}{k}_cam{i}.jpg"), "", a.width, C.cam_text(c))
    return 0


if __name__ == "__main__":
    sys.exit(main())
