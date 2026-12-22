"""Prep 0532g probe 1: how far today's functions carry the second end of the ONE lay-line cable over the quadrant.
Prints JSON lines. Run: ~/venv/bin/python tasks/0532g_prep/probe_today.py"""
import json, math, os, sys, tempfile, time
import numpy as np
import bpy, addon_utils
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import fresing_render
from fresing_render.blender import paths, paths_sea, spool, build, joints, animation


def say(k, v):
    print(json.dumps({k: v}, default=float), flush=True)


def tried(k, f):
    t = time.perf_counter()
    try:
        got = f()
        say(k, {"ok": True, "said": str(got)[:400], "s": round(time.perf_counter() - t, 2)})
        return got
    except Exception as exc:                    # noqa: BLE001
        say(k, {"ok": False, "refused": f"{type(exc).__name__}: {exc}"})


bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
sc = bpy.context.scene
sc.fresing.out_folder = tempfile.mkdtemp()
assert bpy.ops.fresing.import_step(filepath=ROOT + "/tests/data/test_lay.step", quality="draft") == {"FINISHED"}
made = paths.set_up_lay_line(sc, sea=True, tracks=False)
name = made["cable"]


def it():
    return paths.find(sc, name)


def part(n):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == n)


say("contacts", [(c.name, c.kind, round(math.degrees(c.wrap), 1), round(c.s, 2)) for c in it().contacts])
sp = next(s for s in sc.fresing.spools if s.cable == name)
say("spool", {"on": sp.on_spool, "capacity": getattr(sp, "capacity", None)})

# 1: let the start go (the cable comes off a carousel)
tried("let go of the start on the carousel", lambda: paths.let_go(sc, it(), "a", 100))

# 2: the quadrant clicked into the route where it stands (stowed beside the chute): on its rim, on top, half way, aft
from fresing_render.blender import hover
dg = bpy.context.evaluated_depsgraph_get()
index = None
for deg in (10.0, 45.0, 80.0):
    a = math.radians(deg)
    r = 2.6
    o = Vector((1.2 - r * math.sin(a), 2.0, 3.7 + r * math.cos(a)))
    d = Vector((math.sin(a), 0.0, -math.cos(a)))
    ob, _i, loc, _n = hover.cast(sc, dg, o, d)
    say(f"click at {deg:g} deg", {"hit": ob.get(build.PROP_NAME) if ob else None})
    got = tried(f"add contact, clicked at {deg:g} deg", lambda: paths.add_contact(sc, it(), ob, loc))
    if got is not None:
        index = got
        say("contacts then", [(c.name, c.kind, round(math.degrees(c.wrap), 1)) for c in it().contacts])
        say("problem", it().problem)
        tried("Only when the cable reaches it", lambda: paths.set_reaches_later(sc, it(), index, True))
        break
# 3: the same with the quadrant moved in line, over the stern, before the click (a pose, not the CAD place)
q = part("QUADRANT.ASM")
for nm, ax in (("Quadrant across", (0, -1, 0)), ("Quadrant aft", (-1, 0, 0)), ("Quadrant up", (0, 0, 1))):
    joints.create(sc, "SLIDE", [q], Vector((1.2, 2.0, 3.7)), Vector(ax), name=nm)
bpy.context.view_layer.update()


def pose(across, aft, up):
    for nm, v in (("Quadrant across", across), ("Quadrant aft", aft), ("Quadrant up", up)):
        joints.set_value(joints.find(sc, nm), v)
    bpy.context.view_layer.update()


pose(2.0, 3.6, 0.0)
say("quadrant at", [round(v, 3) for v in part("QUADRANT").matrix_world.translation])
if index is None:
    for deg in (10.0, 45.0, 80.0):
        a = math.radians(deg)
        c = part("QUADRANT").matrix_world.translation
        o = c + Vector((-2.6 * math.sin(a), 0.0, 2.6 * math.cos(a)))
        d = Vector((math.sin(a), 0.0, -math.cos(a)))
        dg = bpy.context.evaluated_depsgraph_get()
        ob, _i, loc, _n = hover.cast(sc, dg, o, d)
        say(f"posed: click at {deg:g} deg", {"hit": ob.get(build.PROP_NAME) if ob else None})
        got = tried(f"posed: add contact at {deg:g} deg", lambda: paths.add_contact(sc, it(), ob, loc))
        if got is not None:
            index = got
            break
say("contacts", [(c.name, c.kind, round(math.degrees(c.wrap), 1)) for c in it().contacts])
say("problem", it().problem)
