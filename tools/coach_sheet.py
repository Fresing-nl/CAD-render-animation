"""Pictures of whole passenger trains (task 0905d1): the cars of a row on the track, drawn as the app draws them.

    ~/venv/bin/python tools/coach_sheet.py rail_regional_end rail_regional_mid -rail_regional_end --cam "30,9,3 20,0,2 50 .5" --out /tmp/look --tag t

A name with a minus in front stands the other way round. ``--each`` = the choices for every car, ``--set 1:{…}`` for one (both JSON). x = 0 is the front of the first car, the row reaches to
minus its length. Cameras, dusk, paint, dirt, level as in ``train_sheet.py``."""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def street(scene, half=100.0):
    """Asphalt up to the rails with a groove beside each, stones between them, a kerb and a pavement on each side."""
    import bpy
    looks = {"asphalt": ((.060, .061, .064), (.095, .096, .098), .85, 60.0), "setts": ((.085, .080, .076), (.150, .142, .132), .8, 14.0), "kerb": ((.30, .30, .29), (.36, .36, .35), .8, 8.0), "paving": ((.19, .185, .18), (.25, .245, .24), .85, 5.0)}
    for i, (name, y0, y1, z) in enumerate((("setts", -.645, .645, -.006), ("asphalt", .795, 3.30, -.006), ("asphalt", -3.30, -.795, -.006), ("kerb", 3.30, 3.45, .11), ("kerb", -3.45, -3.30, .11), ("paving", 3.45, 16.0, .105), ("paving", -16.0, -3.45, .105))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (y0 + y1) / 2, z - .10))
        ob = bpy.context.object
        ob.name, ob.scale = f"street {i}", (2 * half, y1 - y0, .20)
        c0, c1, rough, fine = looks[name]
        m = bpy.data.materials.new("street " + name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(q for q in nt.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
        noise, ramp, co = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeNewGeometry")
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = fine, 6.0
        nt.links.new(co.outputs["Position"], noise.inputs["Vector"])
        nt.links.new(noise.outputs[0], ramp.inputs[0])
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .35, .65
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*c0, 1), (*c1, 1)
        nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        ob.data.materials.append(m)


def pit(scene, half=100.0):
    """The inspection pit instead of stones and sleepers: only the rails stay; a concrete floor 1.45 m under them, walls under the rails, a row of lamps along each."""
    import bpy
    for ob in list(scene.objects):
        if ob.type == "MESH" and ob.name.split(".")[0] in ("stones", "sleepers", "bed", "floor", "clips"):
            bpy.data.objects.remove(ob)
    looks = bpy.data.materials.new("pit")
    looks.use_nodes = True
    b = next(q for q in looks.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.32, .32, .31, 1), .8
    for y0, y1, z0, z1 in ((-.62, .62, -1.60, -1.45), (.62, .90, -1.60, -.16), (-.90, -.62, -1.60, -.16), (.90, 16.0, -.90, -.75), (-16.0, -.90, -.90, -.75)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, (y0 + y1) / 2, (z0 + z1) / 2))
        ob = bpy.context.object
        ob.name, ob.scale = "pit", (2 * half, y1 - y0, z1 - z0)
        ob.data.materials.append(looks)
    for y in (1, -1):                                              # in the walls, and beside the car near the ground
        for at, tilt, size, watt in (((-9.0, y * .60, -.55), 40, .16, 650), ((-9.0, y * 2.6, -.45), 60, .5, 900)):
            lamp = bpy.data.objects.new("pit lamp", bpy.data.lights.new("pit lamp", "AREA"))
            lamp.data.shape, lamp.data.size, lamp.data.size_y, lamp.data.energy, lamp.data.color = "RECTANGLE", 26.0, size, watt, (1.0, .95, .88)
            lamp.location, lamp.rotation_euler, lamp.visible_camera = at, (math.radians(180 + y * tilt), 0, 0), False
            scene.collection.objects.link(lamp)


def main():
    argv = [("=" + a[1:]) if a.startswith("-rail_") else a for a in sys.argv[1:]]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cars", nargs="+")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--tag", default="row")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--each", default="{}")
    p.add_argument("--set", action="append", default=[])
    p.add_argument("--paint", default="{}")
    p.add_argument("--colour", default="")
    p.add_argument("--dirt", type=float, default=0.0)
    p.add_argument("--turn", type=float, default=42.0)
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--lit", action="store_true", help="by day with the light inside on, as metro trains and trams drive")
    p.add_argument("--street", action="store_true", help="the rails lie in a street")
    p.add_argument("--pit", action="store_true", help="no floor and no sleepers: the rails over an inspection pit with lamps in its walls")
    p.add_argument("--ev", type=float, default=0.0, help="brighter by so many stops: a camera inside a car")
    p.add_argument("--grey", action="store_true")
    a = p.parse_args(argv)
    import bpy  # noqa: F401  (first: the package needs its mathutils)
    import machine_sheet as S
    import train_sheet as T
    from fresing_render.core.vehicles import train_frame as F
    T.DIRT[0] = a.dirt
    T.PAINT.update(json.loads(a.paint))
    own = {int(k): json.loads(v) for k, v in (q.split(":", 1) for q in a.set)}
    t, scene = time.time(), S.ready(a.samples)
    cam, sun = S.stage(scene, a.dusk, a.grey)
    scene.view_settings.exposure += a.ev
    scene.objects["floor"].location.z = -.75
    T.track(scene, 100.0)
    if a.street:
        street(scene)
    if a.pit:
        pit(scene)
    x, L = 0.0, F.LAMPS
    for i, n in enumerate(a.cars):
        turned, n = n[0] == "=", n.lstrip("=")
        choices = {**json.loads(a.each), **own.get(i, {})}
        sp, _m = T.model(n, "light", "body", **choices)
        long = F.FRAME.layout(sp).length
        ob = T.put(scene, n, a.level, a.colour, "DRIVING" if a.dusk or a.lit else "OFF", a.grey, "", **choices)
        for e, c in L:                                             # white only at the very front, red only at the very end
            here = (e == "front") != turned
            ob["fr_lamp_" + L[e, c]] = float((a.dusk or a.lit) and (i == 0 and here and c == "white" or i == len(a.cars) - 1 and not here and c == "red"))
        ob.location.x = x - long / 2
        ob.rotation_euler.z = math.pi if turned else 0
        for q in scene.objects:                                    # what stands on its sides goes with it
            if q.name.startswith(("mark", "texts")) and q.parent is None:
                q.parent = ob
        x -= long
    os.makedirs(a.out, exist_ok=True)
    for i, c in enumerate(a.cam):
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.tag}{i + 1}{'_grey' if a.grey else ''}{'_dusk' if a.dusk else ''}.jpg"), *S.cam_text(c), a.width, turn=a.turn)
    print(f"{x:.1f} m, {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
