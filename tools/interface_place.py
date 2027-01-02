"""Public ship project for measure_interface.py. Run with bpy and a fresh output directory.

    python fresing_render/pccheck/stress_ship.py <folder>/ship.step --size 25k
    python tools/interface_place.py <folder>
"""
import json
import sys
from pathlib import Path

import bpy
import addon_utils
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import fresing_render  # noqa: E402
from fresing_render.blender import build, make_place, ops_real_place as place, workspaces  # noqa: E402
from fresing_render.core import mapdata, place_store  # noqa: E402
import make_test_places as maps  # noqa: E402


def coast(scene):
    lat, lon = place.TEST_AT
    square = place_store.Square.of(lat, lon, 1000)
    a = square.area()
    y, x = np.indices(a.shape) * a.step - 500
    z = 5 + np.maximum(y - 85, 0) * (.58 + .14 * np.sin(x / 83)) + np.minimum(y + 150, 0) * .1
    m = maps.Map(1054)
    m.area(m.box(0, -350, 1050, 300), natural="water", water="lake")
    m.area(m.box(0, 275, 420, 200), natural="wood")
    m.street([(-500, 60), (500, 60)], "residential")
    for i in range(-10, 11):
        m.area(m.box(i * 24, 78, 13, 9), building="house")
    k = place_store.Kept(square, mapdata.read(json.dumps(m.data(lat, lon)).encode()), z, surface=False)
    place.set_at(scene, lat, lon)
    place.set_square(scene, square)
    make_place.make_now(scene, k.make, square, place.country(scene), far=(place.PL.L.Invented(), False))


def main(folder):
    folder.mkdir(exist_ok=True)
    file = folder / "ship.blend"
    if file.exists():
        raise FileExistsError(file)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    path = folder / "ship.step"
    if bpy.ops.fresing.import_step(filepath=str(path), quality="normal") != {"FINISHED"}:
        raise RuntimeError("Import failed")
    sc = bpy.context.scene
    workspaces.use_all(sc)
    print("Imported", len(list(build.iter_parts(sc))), flush=True)
    coast(sc)
    place.put_at(sc, 0, 0)
    bpy.context.view_layer.update()
    print("Objects", len(sc.objects), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(file))
    fresing_render.unregister()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
