"""0666 B – the workshop's doors in Blender (bpy module). Prints one line per check.

  A  Weather (New · Used · Old, ``maker_looks.set_weather``) – does it reach the doors' parts?
  B  A door the user opened (joint) – kept through a wall / corner change and a size change?
  C  A sectional / roller door made lower: do the joint's limits follow?
  D  Which way does "Hinges: Left" hang the leaf when "Other side" is ticked (tooltip: "seen from inside the room")?
"""
import math, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

fresing_render.register()
from fresing_render.blender import joints, maker_doors as MD, maker_workshop as MW, maker_looks as ML, workspaces  # noqa

bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
MW.new_from(sc, W.example())
bpy.context.view_layer.update()


def door_ages():
    out = set()
    for d in MD.doors(sc):
        for ob in MD.objects(sc, d[MD.DOOR_TAG]).values():
            if ob.type != "MESH":
                continue
            idx = {p.material_index for p in ob.data.polygons}
            out |= {ob.data.materials[i].get("fr_ws_age", "stand-in") for i in idx if ob.data.materials[i]}
    return out


def ws_ages():
    out = set()
    for ob in MW.objects(sc).values():
        if ob.type != "MESH":
            continue
        idx = {p.material_index for p in ob.data.polygons}
        out |= {ob.data.materials[i].get("fr_ws_age", "stand-in") for i in idx if ob.data.materials[i]}
    return out


print("A  weather now:", MW.get(sc).weather, "| workshop parts' ages", ws_ages(), "| doors' ages", door_ages())
ML.set_weather(sc, "old")
print("A  after set_weather('old'): workshop parts' ages", ws_ages(), "| doors' ages", door_ages())

# B: the user opens the roller door o1 half way and the personnel door o2 to 60°
j1, j2 = MD.joint(sc, "o1"), MD.joint(sc, "o2")
joints.set_value(j1, 2.0)
joints.set_value(j2, math.radians(60))
n1, n2 = j1.name, j2.name
ws = MW.get(sc)
o1 = ws.opening("o1")
wall = ws.wall(o1.wall)
a = ws.nodes[wall.a]
MW.move_corner(sc, wall.a, a[0] - 0.5, a[1])           # the wall of o1 and o2 gets longer
v1, v2 = joints.get_value(joints.find(sc, n1)), joints.get_value(joints.find(sc, n2))
print(f"B  after a corner move: roller o1 {v1:.3f} m (was 2.000), door o2 {math.degrees(v2):.1f}° (was 60.0)")
MW.set_opening(sc, "o1", width=4.5)
v1 = joints.get_value(joints.find(sc, n1))
print(f"B  after o1 width 5.0 -> 4.5: roller o1 {v1:.3f} m (was 2.000)")

# C: limits follow a lower door
for oid, h in (("o3", 3.0), ("o1", 3.0)):
    j = MD.joint(sc, oid)
    before = joints.limits(j)
    MW.set_opening(sc, oid, height=h)
    j = MD.joint(sc, oid)
    ws = MW.get(sc)
    from fresing_render.core import workshop_doors as D
    m = D.model(W.opening_spec(ws, oid), D.door_of(ws.opening(oid)))
    print(f"C  {oid} {ws.opening(oid).kind}: height -> {h} m: joint limits {tuple(round(x, 3) for x in before)} -> "
          f"{tuple(round(x, 3) for x in joints.limits(j))}; the model's {tuple(round(x, 3) for x in m.joints[0].limits)}")

# D: which side the hinge is on, as seen from inside the room, with and without "Other side"
for flip in (False, True):
    MW.set_opening(sc, "o2", flip=flip)
    MD.set_choices(sc, "o2", hand="left")
    bpy.context.view_layer.update()
    ws = MW.get(sc)
    spec = W.opening_spec(ws, "o2")
    hinge = MD.objects(sc, "o2")["hinge 1"].matrix_world.translation
    c = Vector((*spec["centre"], 0.0))
    # the room's inside: the example's front wall wAB runs along y = 0 and the hall lies at y > 0
    room_in = Vector((0.0, 1.0, 0.0))
    # standing inside the room looking at the wall (looking -y): your left is +x
    left = Vector((1.0, 0.0, 0.0))
    side = "left" if (hinge - c).dot(left) > 0 else "right"
    leaf_side = "inside" if Vector((*spec["inner"], 0)).dot(room_in) > 0 else "outside"
    print(f"D  Other side={flip}: Hinges=Left puts the hinge on the {side}, seen from INSIDE the room "
          f"(the leaf opens to the {leaf_side})")
