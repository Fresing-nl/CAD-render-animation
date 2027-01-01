"""Pictures of the inside of the buses (task 0888e), with the stage and the light of ``tools/van_sheet.py``.

    ~/venv/bin/python tools/bus_inside_sheet.py city --size "people=half" --shots aisle,cab --out /tmp/look          (from inside)
    ~/venv/bin/python tools/bus_inside_sheet.py city --cut roof,right --cam "2,-9,6 -3,0,1 40 .6" --out …            (the roof and the door side taken off)
    ~/venv/bin/python tools/bus_inside_sheet.py city --only seat,person …                                            (these shapes alone)
    … --light 40  (its lights on by day: watts for each strip of the ceiling)  --grey  --dusk  --level near  --exposure 1.2
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import van_sheet as S  # noqa: E402

SHOTS = {"aisle": ((-7.6, .05, 1.95), (1.5, -.05, 1.35), 20, .66), "back": ((1.4, .0, 1.95), (-8, 0, 1.25), 20, .66), "cab": ((-.35, -.75, 1.85), (2.0, .75, 1.10), 24, .72)}
CUT, ONLY = [], []


def spec_of(kind, size="", **more):
    from fresing_render.core import vehicles as V
    for t in size.split():
        k, _, v = t.rpartition("=")
        more[k or "length"] = tuple(v.split("+")) if k == "inside" else v
    sp = V.new("bus", design="bus_" + kind, dirt=0.0, seed=3)
    return V.change(sp, **more) if more else sp


def kept(p) -> bool:
    if ONLY:
        return p.module.id in ONLY or p.kind in ONLY
    y = p.turn[1] if p.kind in ("side", "door") else 0
    return not ("roof" in CUT and (p.kind == "roof" or p.at[2] > 2.5 and p.kind == "thing" or p.module.id == "aisle") or "right" in CUT and y < 0 or "left" in CUT and y > 0 or p.module.id in CUT)


def made(kind, size, level, keep="", **more):
    """The bus as the app shows it, without what is cut away."""
    from fresing_render.core.vehicles import bus_frame as F, kit, modular
    lay = F.FRAME.layout(spec_of(kind, size, **more))
    shapes, parts, lamps, doors = {}, [], [], {}
    for p in modular.pieces_at(lay, level):
        if p.kind == "hull" or not kept(p):
            continue
        if p.key not in shapes:
            shapes[p.key] = modular.model_of(p, level, False, F.BUDGET)
        m = modular.placed(shapes[p.key], p)
        new = modular.renamed([q.name for q in lamps], [q.name for q in m.lamps])
        for q in m.parts:
            a, _, b = q.lamp.rpartition(":")
            if a:
                q.lamp = f"{new.get(a, a)}:{b}"
        parts += m.parts
        lamps += [replace(q, name=new[q.name]) for q in m.lamps]
        doors.update(m.doors)
    return kit.Model(parts, None, lamps, lay.axle_list(), doors=doors)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    for name, to in (("--cut", CUT), ("--only", ONLY)):
        if name in argv:
            i = argv.index(name)
            to[:] = argv[i + 1].split(",")
            del argv[i:i + 2]
    ev = None
    if "--exposure" in argv:
        i = argv.index("--exposure")
        ev = float(argv[i + 1])
        del argv[i:i + 2]
    watts = 0.0
    if "--light" in argv:
        i = argv.index("--light")
        watts = float(argv[i + 1])
        del argv[i:i + 2]
    ready, put = S.ready, S.put

    def lit(scene, kind, size="", *a, **more):
        """The strips of the ceiling as lamps of the picture."""
        import bpy
        from fresing_render.core.vehicles import bus_frame as F
        ob = put(scene, kind, size, *a, **more)
        from fresing_render.core.vehicles import modular
        pieces = modular.pieces_at(F.FRAME.layout(spec_of(kind, size)), a[0] if a else "close")
        for k, p in enumerate(p for p in pieces if p.module.id == "aisle" and watts):
            for y in (-.72, .72):
                q = bpy.data.lights.new(f"strip {k}", "AREA")
                q.shape, q.size, q.size_y, q.energy, q.color = "RECTANGLE", p.v.length * .95, .12, watts, (1.0, .96, .90)
                o = bpy.data.objects.new(q.name, q)
                o.location = (p.at[0] - p.v.length / 2, y * (.75 if p.v.style == "coach" else 1), p.v.floor_z + p.v.ceiling - .10)
                scene.collection.objects.link(o)
        return ob

    def brighter(samples=24):
        scene = ready(samples)
        if ev is not None:
            scene.view_settings.exposure = ev
        scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 12, 6
        return scene
    S.SHOTS, S.spec_of, S.made, S.ready, S.put = SHOTS, spec_of, made, brighter, lit
    try:
        return S.main(argv)
    finally:
        S.ready, S.put = ready, put


if __name__ == "__main__":
    sys.exit(main())
