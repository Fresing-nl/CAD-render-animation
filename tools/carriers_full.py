"""1042f owner pictures with Blender. Run with ~/venv/bin/python tools/carriers_full.py OUT [pot|port].

Use --old for the joined Close-up comparison. Existing files are kept.
"""
from pathlib import Path
import argparse

import carrier_sheet as C
from carrier_sheet import S


def draw(out, choice, old):
    import bpy
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, modular, parts
    from fresing_render.blender import vehicles as B

    scene, cam, sun = S.ready(4)
    scene.render.use_persistent_data = True
    out.mkdir(exist_ok=True, parents=True)
    for name, kind, kw in [("pot", "pot_carrier", dict(tonnes="80", load="pot")),
                           ("port", "straddle_container", dict(over="two", load="box20", lift=1.6))]:
        if choice and choice != name:
            continue
        port = name == "port"
        sp = V.new(kind, **kw)
        level = "close" if old else "full"
        root, lay = C.put(scene, sp, level)
        center = (-3.85, 0, 6.25) if port else (-4, 0, 2.1)

        fill = bpy.data.objects.new("Inspection light", bpy.data.lights.new("Cab light", "POINT"))
        scene.collection.objects.link(fill)
        fill.data.shadow_soft_size = .22
        fill.location = (.84, -1.92, 9.62) if port else (.80, 1.65, 3.64)

        def render(tag, eye, target=center, lens=45, aspect=.72):
            path = out / f"{name}-{tag}.jpg"
            if not path.exists():
                fill.data.energy = 32 if tag in ("driver", "detail", "door") else 0
                S.shoot(scene, cam, sun, str(path), eye, target, lens, aspect, 680)

        eye = (11, -14, 8) if port else (8, 11, 5)
        render("quarter", eye, aspect=1 if port else .72)
        render("cab", (3.7, -4.1, 9.3) if port else (4, 4, 3.8), (.5, -2, 9.1) if port else (.85, 1.5, 3.1), 38, .85)
        render("plant", (-10, -4.4, 13.3) if port else (3, -4.7, 4.7), (-7, 0, 11.8) if port else (0, -.55, 2.7), 42, .79)
        if not old:
            cam.data.clip_start = .016
            render("driver", (.87, -2.104, 9.33) if port else (.61, 1.545, 3.39),
                   (.9, -1.32, 8.82) if port else (1.51, 1.51, 2.91), 17, .78)
            render("detail", (.86, -1.866, 9.321) if port else (1.024, 1.545, 3.383),
                   (.86, -1.421, 9.065) if port else (1.475, 1.545, 3.127), 35, .75)
        for tag, view in [("left", (-4, 23, 1.5)), ("right", (-4, -23, 1.5)), ("front", (18, 0, 1.5)),
                          ("rear", (-26, 0, 1.5)), ("roof", (-4, -.01, 30)), ("under", (-4, .01, -19))]:
            bpy.data.objects["yard"].hide_render = tag == "under"
            render(tag, view, lens=43 if port else 53, aspect=1 if port or tag in ("roof", "under") else .61)
        bpy.data.objects["yard"].hide_render = False
        if not old:
            if port:
                render("landing", (-1.36, -4.64, 10.02), (.04, -1.91, 9.40), 28, 1.10)
                render("flight", (-.06, -1.30, 11.59), (-.47, -1.56, 9.23), 17, 1.05)
                render("wheel", (1.51, 5.57, 1.07), (-.70, 2.08, 1.56), 31)
                render("supply", (-2.62, 4.65, 7.42), (-4.04, 1.13, 7.72), 19, 1.20)
                render("return", (-1.20, -1.51, 5.86), (-2.10, -.62, 5.30), 42)
                render("spreader", (-.41, -1.32, 6.37), (-2.96, -.35, 4.92), 26)
            if not port:
                render("shield", (-11.6, 1.99, 2.15), (-8.58, 2.69, 1.77), 25)
                render("drive", (-9.57, 3.93, 3.91), (-8.42, 2.26, 2.85), 44)
                render("lift", (-8.3, 6.7, 4.31), (-6.35, 2.45, 2.63), 36)
            S.grey(scene)
            render("grey", eye, aspect=1 if port else .72)
            S.grey(scene, False)
            for p in lay.pieces():
                if p.module.id not in ("straddle_frame", "straddle_cab", "head"):
                    continue
                m = modular.model_of(p, level, False, V.design_of(sp).frame.limits[0])
                m.parts = parts.opened(m.parts, m.doors, {k: 1. for k in m.doors if not k.startswith("fold")})
                arrays, names = bake._arrays(m.parts, m, {})
                ob = next(o for o in root.children if o.data.name.split(".")[0] == f"full {p.module.id}")
                ob.data = B._mesh(p.module.label, arrays, names, m.lamps)
            if port:
                render("switch", (2.37, .88, 12.65), (-.15, .12, 11.63), 36, .86)
            render("service", (-9.1, -3.4, 14.4) if port else (1.91, -3.4, 5.3),
                   (-7, 0, 12.22) if port else (0, -.53, 3.14), 36, .86)
            render("door", (-.39, -2.15, 9.31) if port else (-1.11, 2.08, 3.37),
                   (.89, -1.89, 8.82) if port else (1.13, 1.45, 2.946), 19, .9)
        for ob in [*root.children, root, fill]:
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("choice", nargs="?", choices=("port", "pot"))
    parser.add_argument("--old", action="store_true")
    args = parser.parse_args()
    draw(args.out, args.choice, args.old)
