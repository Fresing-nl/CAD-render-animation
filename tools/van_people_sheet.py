"""Pictures of the vans for people (task 0887g): the parts of ``van_people/`` in a van put together by the frame.

    ~/venv/bin/python tools/van_people_sheet.py --van "design='van_new_large', form='glazed', length='l5', wall='none', floor=['minibus']" --cam "3.4,-6.2,1.7 -2.4,0,1.2 40 .6" --out /tmp/look

``van_new_large`` = 0887b's finished large van, measured from a drawing, dressed as a type of the frame until 0887b puts it there itself (part 2 of
its task): its side windows are made by ``van_people/_windows.py``, its sizes are the drawing's. The first picture of a size takes about a minute; the
shape is kept in ``--keep`` for the next one. Several vans: ``--van`` more than once, ``--apart`` metres from one to the next.
"""
from __future__ import annotations

import argparse
import os
import pickle
import sys
import tempfile
import time
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
KEEP = os.path.join(tempfile.gettempdir(), "van_people_sheet")


def drawn(size, level, opens):
    """0887b's van as parts, kept on disk."""
    from fresing_render.core.vehicles import van_kit
    os.makedirs(KEEP, exist_ok=True)
    f = os.path.join(KEEP, "_".join([size, level, *opens]) + ".pkl")
    if not os.path.exists(f):
        m = van_kit.van("large", size, level, open_doors=opens)
        with open(f + ".new", "wb") as h:
            pickle.dump((m.parts, m.lamps, m.size), h)
        os.replace(f + ".new", f)
    with open(f, "rb") as h:
        return pickle.load(h)


def take_in():
    """``van_new_large`` as a type of the frame, for this run only."""
    from fresing_render.core import vehicles as V                                    # noqa: F401 - loads every module
    from fresing_render.core.vehicles import kit, spec, van_frame as F
    from fresing_render.core.vehicles.van_people import _windows as W
    old = F.module("van", "large")


    def make(v):
        size = {3.64: "medium", 4.49: "long"}[round(v.wheelbase, 2)]
        size = "longest" if v.rear < -6.0 else size
        parts, lamps, _s = drawn(size + ("_high" if v.roof != "low" else ""), "close" if v.close else "near" if v.near else "light", ())
        parts = [p for p in parts if not p.node.startswith("wheel") and p.name not in ("REAR AXLE",) and (v.wall != "none" or not p.name.startswith("BULKHEAD"))]
        x0, x1 = {"crew": (-1.62, -2.90), "half": (-1.62, -2.90)}.get(v.form, (-1.62, -2.90))
        ws = []
        if v.form in F.GLAZED:
            rows = [(x0, x1)] + (W.row(-3.17, v.rear + .36) if v.form == "glazed" else [])
            ws = [W.Window(W.pane_outline(a, b, 1.33, 2.02), s, "slide" if v.vents == "slide" and k == 0 else "fixed", W.TINTS[v.glass or "clear"]) for s in (1, -1) for k, (a, b) in enumerate(rows)]

        parts = W.glaze(parts, ws, v.near, v.close)
        return kit.Model(parts, None, list(lamps))

    def seam(v):
        s = old.seam(v)
        back = -1.59 - (.90 if v.form == "crew" else 0)
        row = dict(second=(back + .63 - .10, (-.5, 0.0, .5), 1.13)) if v.form == "crew" else {}
        return replace(s, front=1.0145, floor=.62, back=back, half=.86, half_top=.80, ceiling=.045, driver=(-.985, .50, 1.10), beside=(-.30, -.62), wheel=(-.555, .50, 1.41, .72, .20), side=(-1.47, -3.04), **row)
    F.add(replace(old, id="new_large", roofs={k: replace(r, high={"low": 2.305, "high": 2.53}.get(k, r.high)) for k, r in old.roofs.items()}, label="Large van", make=make, seam=seam, opens=("rear",), colour="RAL 9016", often=0))
    for d in F.designs():
        if d.id == "van_new_large":
            spec.register_design(d)


def put(scene, sp, level="close", at=(0, 0, 0), state="OFF", colour="", blue=False):
    """The van in the scene -> (object, triangles)."""
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core.vehicles import bake, modular, van_frame as F
    lay = F.FRAME.layout(sp)
    if lay.clashes:
        raise SystemExit("; ".join(c.text for c in lay.clashes))
    m = modular.joined(lay.pieces(), lay.axle_list(), level, False, {**F.BUDGET, "cab": (10 ** 6,) * 3})
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh(f"van {len(bpy.data.meshes)}", a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    sp = {**sp, "paint": {**sp["paint"], "scheme": "one", "c1": colour or "RAL 9016"}}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    L.add(scene, ob, state, lights=state != "OFF" or blue)
    if blue:
        ob["fr_lamp_blue"] = 1.0
    return ob, {}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--van", action="append", required=True)
    p.add_argument("--cam", action="append", required=True)
    p.add_argument("--out", required=True, help="the pictures' first part: /tmp/look/shuttle")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--level", default="close")
    p.add_argument("--apart", type=float, default=3.4)
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--blue", action="store_true")
    a = p.parse_args(argv)
    t = time.time()
    import van_sheet as S
    scene = S.ready(a.samples)
    cam, sun = S.stage(scene, a.dusk)
    from fresing_render.core import vehicles as V
    take_in()
    for k, q in enumerate(a.van):
        kw = eval(f"dict({q})")                                                       # noqa: S307 - the caller's own words
        colour = kw.pop("colour", "")
        put(scene, V.new("van", dirt=0.0, seed=3 + k, **kw), a.level, (0, -k * a.apart, 0), "DRIVING" if a.dusk else "OFF", colour, a.blue)
    print("ready", round(time.time() - t, 1), "s", flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    for i, c in enumerate(a.cam):
        S.shoot(scene, cam, sun, f"{a.out}{i + 1 if len(a.cam) > 1 else ''}.jpg", *S.cam_text(c), a.width)
    print("done", round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
