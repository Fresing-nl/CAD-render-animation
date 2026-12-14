"""0668 area D – probes for the click / hover ray (0561, 0553a/d) and zoom where the mouse is (0564).

Run: ~/venv/bin/python tasks/0668/D_pick/probe_ray_view.py   (Blender as a Python module, no window)

P1  the near clip after a wheel tick over a far part (view_nav.pivot_step): is a near part cut away?
P2  a part hidden with the eye (hide_set): does the first ray after the hide (boxes stale -> Blender's scene.ray_cast)
    still hit it? (the click would pick a hidden part; the zoom would aim at it)
P3  two parts whose front faces lie at the same depth (0561's tie): the same answer from the boxes and from the
    fallback (Blender's ray, used for the first ray after any change)?
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import addon_utils  # noqa: E402
from mathutils import Vector, Quaternion  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
import fresing_render  # noqa: E402

fresing_render.register()
from fresing_render.blender import build, hover, view_nav  # noqa: E402
from fresing_render.core import view_nav as core  # noqa: E402


def cube(name, loc, size):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
    o = bpy.context.active_object
    o.name = name
    o[build.PROP_KIND] = "part"
    o[build.PROP_NAME] = name
    return o


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    hover.stale()
    view_nav._S.update(size=None, count=None)


# ------------------------------------------------------------------ P1
fresh()
near = cube("NEAR", (1.0, 2.0, 0.0), 0.5)          # 2 m in front of the eye, off to the side
far = cube("FAR", (0.0, 1000.0, 0.0), 20.0)         # 1 km ahead (a turbine, the sea's far side, a quay)
bpy.context.view_layer.update()
# a view at the origin looking along +y: rotation that turns -z (Blender's view direction) to +y
rot = tuple(Vector((0, 0, -1)).rotation_difference(Vector((0, 1, 0))))
view = view_nav.StandIn((0.0, 5.0, 0.0), rot, 5.0)   # eye at the origin, pivot 5 m ahead


class Space:
    clip_start = 0.01                                  # Blender's default near clip
    clip_end = 1000.0


space = Space()
dg = bpy.context.evaluated_depsgraph_get()
eye = Vector(core.eye(view.view_location, rot, view.view_distance))
to_far = (Vector((0, 1000 - 10, 0)) - eye).normalized()
view_nav.pivot_step(bpy.context.scene, dg, view, eye, to_far, zoom_in=True, space=space)
near_depth = core.depth_of(view.view_location, rot, view.view_distance, (1.0, 2.0 - 0.25, 0.0))
print(f"P1 near clip after one wheel tick over the far part: {space.clip_start:.3f} m "
      f"(was 0.010); the near part's front face is {near_depth:.2f} m from the eye -> "
      f"{'CUT AWAY' if near_depth < space.clip_start else 'still drawn'}")
# Shift+middle drag (pan) does the same (kind PAN passes the space too)
space2 = Space()
view2 = view_nav.StandIn((0.0, 5.0, 0.0), rot, 5.0)
view_nav.pivot_step(bpy.context.scene, dg, view2, eye, to_far, zoom_in=False, space=space2)
print(f"P1 pan / zoom out over the far part: near clip {space2.clip_start:.3f} m")

# ------------------------------------------------------------------ P2
fresh()
front = cube("FRONT", (0.0, 3.0, 0.0), 1.0)
back = cube("BACK", (0.0, 6.0, 0.0), 1.0)
bpy.context.view_layer.update()
sc = bpy.context.scene
o, d = Vector((0, 0, 0)), Vector((0, 1, 0))
dg = bpy.context.evaluated_depsgraph_get()
hover.box_index(sc, dg, build_now=True)
print("P2 before the hide, boxes:", hover.ray(sc, dg, o, d)[4].name)
front.hide_set(True)                                   # the eye (H), as Blender's Hide does
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
hover._B["seen"] = None
r1 = hover.ray(sc, dg, o, d)                           # first ray after a change: Blender's scene.ray_cast
r2 = hover.ray(sc, dg, o, d)                           # second: the boxes, made now
print("P2 after the eye-hide: first ray (fallback) ->", r1[4].name if r1[0] else None,
      "| second ray (boxes) ->", r2[4].name if r2[0] else None, "| stats", hover.stats())
hit = hover.cast(sc, dg, o, d)
print("P2 cast() now ->", hit[0].name if hit[0] else None)

# ------------------------------------------------------------------ P3
fresh()
res = []
for flip in (False, True):
    fresh()
    names = ("A_big", "Z_small") if not flip else ("Z_big", "A_small")
    big = cube(names[0], (0.0, 5.0, 0.0), 2.0)          # front face at y = 4
    small = cube(names[1], (0.0, 4.25, 0.0), 0.5)       # front face at y = 4 too (a bolt head flush on a plate)
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    hover.stale()
    hover._B["seen"] = None
    fb = hover.ray(sc, dg, Vector((0.05, 0, 0.07)), Vector((0, 1, 0)))
    bx = hover.ray(sc, dg, Vector((0.05, 0, 0.07)), Vector((0, 1, 0)))
    res.append((names, fb[4].name, bx[4].name, hover.stats()["boxes"], hover.stats()["fallback"]))
for names, fb, bx, nb, nf in res:
    print(f"P3 {names}: first ray after a change (Blender's) -> {fb}; next ray (boxes, 0561's tie rule) -> {bx}"
          f"{'   DIFFERENT' if fb != bx else ''}")
fresing_render.unregister()
