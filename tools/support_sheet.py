"""Pictures of a load on a heavy transporter (task 0889d): made with the button's own function (``vehicle_supports.carry``).

    ~/venv/bin/python tools/support_sheet.py --load monopile --cam "30,-22,2 0,0,3 30 .6" --out /tmp/x
    … --load step:test_mill --set tonnes=14,top=rubber --size long=40 --stands --grey --men

``--cam`` = "from to lens shape", from and to counted from the middle of the bed on the ground, x along it. ``--near stool`` / ``chain`` = close at the first one of that kind."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_sheet as S                                                                        # noqa: E402

NEAR = {"stool": ((1.9, 2.6, .25), 38), "saddle": ((3.4, 4.2, .5), 34), "chain": ((1.5, 2.4, .3), 40), "tower": ((4, 5, .6), 34), "beam": ((2.2, 3.4, .4), 36)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--load", required=True)
    p.add_argument("--size", default="")
    p.add_argument("--set", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--near", action="append", default=[], help="stool, saddle, chain … (:2 = the third one)")
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="")
    p.add_argument("--width", type=int, default=800)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--grey", action="store_true")
    p.add_argument("--stands", action="store_true")
    p.add_argument("--stairs", action="store_true")
    p.add_argument("--then", default="", help="a Python file run on the carried load (SU, scene, top, supports = its list): what the user changed by hand")
    p.add_argument("--men", action="store_true")
    p.add_argument("--behind", action="store_true")
    a = p.parse_args(argv)
    scene, cam, sun = S.ready(a.samples)
    import bpy
    from mathutils import Matrix, Vector
    from fresing_render.blender import build, transporter as T, vehicle_supports as SU, vehicles as V
    pairs = lambda t: {k: (v if not v.replace(".", "").isdigit() else float(v)) for k, v in (w.split("=") for w in t.split(",") if w)}      # noqa: E731
    if a.load.startswith("step:"):
        have = set(scene.objects)
        keep = {k: getattr(scene.view_settings, k) for k in ("view_transform", "look", "exposure", "gamma")}
        world = scene.world
        bpy.ops.fresing.import_step(filepath=os.path.join(S.ROOT, "tests", "data", a.load[5:] + ".step"), quality="fine")
        root = build.model_roots(scene)[0]
        for o in [o for o in scene.objects if o not in have and (o.type in ("LIGHT", "CAMERA") or o.is_shadow_catcher)]:
            bpy.data.objects.remove(o)
        scene.world, scene.camera, scene.render.film_transparent = world, cam, False
        for k, v in keep.items():
            setattr(scene.view_settings, k, v)
        bpy.context.view_layer.update()
        from fresing_render.blender import ground_drag as GD                      # its lowest point onto the yard
        root.matrix_world = Matrix.Translation((0, 0, -min(min((M @ Vector(c)).z for c in o.bound_box) for o, M, _a, _b, _e in GD._shapes(scene, GD.members(scene, [root]).values())))) @ root.matrix_world
        bpy.context.view_layer.update()
    else:
        root = SU.add_load(scene, a.load, **pairs(a.size))
    more = pairs(a.set)
    for k in ("lines",):
        if k in more:
            more[k] = int(more[k])
    t = time.time()
    top = SU.carry(scene, root, **more)
    it = SU.item_of(scene, top)
    lay = T.machine(it.top)[0]
    print(f"carried in {time.time() - t:.1f} s: {len(SU.pieces_of(top))} pieces, {len(SU.ties_of(top))} lines, {SU.kept(top)['line']} t a line, {SU.kept(top)['said']}", flush=True)
    if a.then:
        exec(compile(open(a.then).read(), a.then, "exec"), {"SU": SU, "scene": scene, "top": top, "listed": lambda: SU.listed(top), "math": math})
    for title, _ob, q in SU.listed(top):
        print(f"  {title}{' (yours)' if q['mine'] else ''} at {[round(v, 2) for v in q['at']]}: {q['share']} of {q['can']} t {q['said']}", flush=True)
    if a.stands:
        SU.stands(scene, top)
        it.height = T.machine(it.top)[1].t.low + .16
    if a.stairs:
        SU.add_piece(scene, top, "stairs", lay.x1 - 2.0, -5)
    M = it.top.matrix_world @ Matrix.Translation(((lay.x0 + lay.x1) / 2, 0, 0))
    if a.men or a.behind:
        import spmt_proof as P
        x, y = lay.x1 - lay.middle[0] + lay.pack_long, lay.wide / 2
        if a.men:
            c = M.translation
            P.people(scene, [(c.x + x + 1.4, c.y - y - 1.3, 60, "PANEL", 0, True), (c.x + 1.0, c.y - y - 2.6, 120, "POINTING", 1, False)])
        if a.behind:
            P.behind(scene)
    V.set_level(it.top, "NEAR")
    bpy.context.view_layer.update()
    S.grey(scene, a.grey)
    for ob in scene.objects:                                                     # a lamp's helper shape has no colour of its own to hide it
        if a.grey and ob.type == "MESH" and "FR lamp" in ob.name:
            ob.hide_render = True
    os.makedirs(a.out, exist_ok=True)
    shots = [(f"cam{k + 1}", S.cam_text(c), M) for k, c in enumerate(a.cam)]
    for n in a.near:
        kind, _, i = n.partition(":")
        rows = [ob for ob, q in SU.ties_of(top) if q.what == kind] or [ob for ob, q in SU.pieces_of(top) if q.kind == ("cross" if kind == "beam" else kind)]
        rows.sort(key=lambda o: (round(o.matrix_world.translation.y, 1), -o.matrix_world.translation.x))
        ob = rows[int(i or 0)]
        (dx, dy, dz), lens = NEAR[kind]
        box = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        mid = sum(box, Vector()) / 8
        if kind == "chain":
            mid = ob.matrix_world.translation + (mid - ob.matrix_world.translation) * .6
        shots.append((n.replace(":", ""), ((mid.x + dx, mid.y - dy, mid.z + dz), tuple(mid), lens, .7), Matrix()))
    for name, (at, to, lens, shape), R in shots:
        t = time.time()
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.name or a.load.replace('step:', '')}_{name}.jpg"), tuple(R @ Vector(at)), tuple(R @ Vector(to)), lens, shape, a.width, low=a.grey, turn=30)
        print(f"{name}: {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
