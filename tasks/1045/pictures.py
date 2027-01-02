"""Run from the root with the venv Python and one or more city names."""
import math
import sys
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bpy
import machine_sheet as S
import train_sheet as T
from fresing_render.core.vehicles import city_fleet, train_frame, train_row


def guideway(scene):
    import bpy
    import numpy as np
    from fresing_render.core import rail_beside_shapes as shapes
    from fresing_render.core import rail_side_shapes  # register
    a = shapes.shape("tyre_strip").arrays()
    mesh = bpy.data.meshes.new("running strip")
    faces = np.split(a["loops"], np.cumsum(a["counts"])[:-1])
    mesh.from_pydata(a["co"].tolist(), [], [f.tolist() for f in faces])
    mesh.materials.append(scene.objects["rail head"].data.materials[0])
    for sg in (-1, 1):
        for x in range(-22, 6):
            obj = bpy.data.objects.new("guide", mesh)
            scene.collection.objects.link(obj)
            obj.location.x = x
            obj.rotation_euler.z = math.pi if sg < 0 else 0.


def side(key, grey=False):
    started = time.monotonic()
    f = city_fleet.FLEETS[key]
    cars = train_row.cars(f.train())
    if f.use == "metro":
        cars = cars[:2 if f.power == "wire" else 1]
    scene = S.ready(5)
    cam, sun = S.stage(scene, False, grey)
    scene.objects["floor"].location.z = -.75
    T.track(scene, 65)
    if f.kind == "rubber":
        guideway(scene)
    T.PAINT.clear()
    T.PAINT.update(cars[0]["v"]["paint"])
    x = 0.
    for car in cars:
        v = car["v"]
        length = train_frame.FRAME.layout(v).length
        obj = T.put(scene, v["design"], "near", "", "DRIVING", grey, "", **f.choices(v["design"], car["turned"]))
        obj.location.x = x - length / 2
        obj.rotation_euler.z = math.pi if car["turned"] else 0
        for q in scene.objects:
            if q.name.startswith(("mark", "texts")) and q.parent is None:
                q.parent = obj
        x -= length
    centre = x / 2
    path = OUT / (key + ("_grey" if grey else "") + ".jpg")
    S.shoot(scene, cam, sun, str(path), (centre - .06*x, -x*2.15, 3.2), (centre, 0, 2.), 70,
            max(.17, 5.2/-x), 1240)
    print(key, -x, time.monotonic()-started, flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        side(key.removesuffix("_grey"), key.endswith("_grey"))
