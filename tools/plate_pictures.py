"""Task 0287: the owner's pictures of the plain steel plate look – an invented boom (a box girder of 12 mm plates,
4 m long, its lugs with a bore) in bare "Steel, Mild" and a C45 pin, imported with the app's defaults.

    ~/venv/bin/python tools/plate_pictures.py --out tasks/img [--qualities preview,final] [--res 960]
    (the owner's set, 3 Dec: --qualities final --res 2560 --close 1,0.3 --suffix -2560 --only boom)

Writes ``0287-boom-<before|after>-<quality>.png`` (the whole boom; before = its group set to "Steel, machined", today's
look for plain steel; after = the new default "Steel plate, bare"), ``0287-boom-closeup-<before|after>.png`` (1 m from
the web, final) and ``0287-pin-machined.png`` (the pin keeps its milled marks). Blender as a Python module, Cycles on
the processor, the app's Outdoor sun light (``--light``), the import at detail Normal. Generic and invented: nothing of the owner's."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

STEEL = (223, 224, 219)          # Inventor 2027's S355J2 / mild steel: its own colour (bare)


def boom():
    """A box girder 4000 x 400 x 500 mm of 12 mm plates, with two lugs at its foot (bore Ø82): one welded body."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    t = 12.0
    outer = BRepPrimAPI_MakeBox(gp_Pnt(0.0, -200.0, -250.0), 4000.0, 400.0, 500.0).Shape()
    inner = BRepPrimAPI_MakeBox(gp_Pnt(-1.0, -200.0 + t, -250.0 + t), 4002.0, 400.0 - 2 * t, 500.0 - 2 * t).Shape()
    body = BRepAlgoAPI_Cut(outer, inner).Shape()
    for y in (-200.0 + t, 200.0 - 2 * t - 20.0):            # two 32 mm lugs inside the end, reaching out 250 mm
        lug = BRepPrimAPI_MakeBox(gp_Pnt(-250.0, y, -150.0), 400.0, 32.0, 300.0).Shape()
        body = BRepAlgoAPI_Fuse(body, lug).Shape()
    bore = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(-130.0, -300.0, 0.0), gp_Dir(0, 1, 0)), 41.0, 600.0).Shape()
    return BRepAlgoAPI_Cut(body, bore).Shape()


def pin():
    """A Ø80 x 600 pin with a 5 mm chamfer-like collar (a turned / machined shaft)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    shaft = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 40.0, 600.0).Shape()
    head = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 60.0, 30.0).Shape()
    return BRepAlgoAPI_Fuse(shaft, head).Shape()


def make_step(path: str) -> None:
    import make_test_painted as P
    P.write(path, [(boom(), "BOOM", STEEL, "Steel, Mild", None), (pin(), "BOOM PIN", STEEL, "C45", None)],
            name="TEST BOOM")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tasks/img")
    ap.add_argument("--qualities", default="preview,final")
    ap.add_argument("--res", type=int, default=960)
    ap.add_argument("--only", default="", help="'pin': only the pin's picture; 'boom': no pin")
    ap.add_argument("--light", default="SUN", help="the app's light look (SUN: outdoors, where a boom stands)")
    ap.add_argument("--suffix", default="", help="added to every file name, e.g. '-2560'")
    ap.add_argument("--close", default="1", help="close-up distances in m, e.g. '1,0.3' (1 m keeps the old name)")
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="fr_0287_")
    step = os.path.join(tmp, "test_boom.step")
    make_step(step)

    import bpy
    import addon_utils
    from mathutils import Vector

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import build, cameras, logic, render, tour
    sc = bpy.context.scene
    sc.fresing.out_folder = tmp
    assert bpy.ops.fresing.import_step(filepath=step, quality="normal") == {"FINISHED"}
    tour._look(a.light)
    parts = {ob.get(build.PROP_NAME, ""): ob for ob in build.iter_parts(sc)}
    s = sc.fresing
    bg = s.groups[parts["BOOM"][build.PROP_GROUP]]
    pg = s.groups[parts["BOOM PIN"][build.PROP_GROUP]]
    print(f"boom: group {bg.name!r} {bg.material}; pin: group {pg.name!r} {pg.material}", flush=True)
    new_look = bg.material

    cam = bpy.data.objects.new("Shot cam", bpy.data.cameras.new("Shot cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_start = 0.01
    r = sc.render
    r.resolution_x, r.resolution_y = a.res, int(a.res * 9 / 16)

    def shoot(name, ob, eye, target, lens, quality):
        for o in build.iter_parts(sc):
            o.hide_render = o is not ob
        cam.data.lens = lens
        cam.matrix_world = tour.Matrix_look(eye, target)
        render.apply_quality(sc, quality, use_gpu=False)
        r.resolution_percentage = 100
        cameras.update_pixel_angle(sc)
        r.filepath = os.path.join(out, name.replace(".png", a.suffix + ".png"))
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"{name}: {time.time() - t0:.0f} s", flush=True)

    b = parts["BOOM"]
    mn, mx = build.world_bounds([b])
    c = (Vector(mn) + Vector(mx)) / 2
    ext = Vector(mx) - Vector(mn)
    long = Vector((1, 0, 0)) if ext.x >= ext.y else Vector((0, 1, 0))      # the boom's length (x or y)
    side = Vector((0, -1, 0)) if ext.x >= ext.y else Vector((1, 0, 0))      # the side the camera looks at
    half_w = (ext.y if ext.x >= ext.y else ext.x) / 2
    whole_eye = c + long * -2.2 + side * 4.2 + Vector((0, 0, 1.8))
    web = c + long * 0.3 + Vector((0, 0, ext.z / 2))                      # a point on the top plate
    close_dir = long * -0.85 + side * 0.25 + Vector((0, 0, 0.45))         # ~1 m from it: the plate mirrors the sky
    close_dir.normalize()
    for label, look in () if a.only == "pin" else (("before", "steel_machined"), ("after", new_look)):
        bg.material = look
        logic.refresh_group_materials(sc)
        for q in [x for x in a.qualities.split(",") if x]:
            shoot(f"0287-boom-{label}-{q}.png", b, whole_eye, c, 35.0, q)
        for d in [float(x) for x in a.close.split(",") if x]:
            tag = "" if d == 1.0 else f"-{round(d * 100)}cm"
            shoot(f"0287-boom-closeup{tag}-{label}.png", b, web + close_dir * d, web, 35.0, "final")
    bg.material = new_look
    logic.refresh_group_materials(sc)
    p = parts["BOOM PIN"]
    mn, mx = build.world_bounds([p])
    pc = (Vector(mn) + Vector(mx)) / 2
    if a.only != "boom":
        shoot("0287-pin-machined.png", p, pc + Vector((1.1, -1.3, 0.35)), pc, 50.0, "final")
    print("look:", new_look, "pin:", pg.material)
    return 0


if __name__ == "__main__":
    sys.exit(main())
