"""Task 0852a – Blender as a Python module: "Changed since the check" after reopening a lift project.

The check's fingerprint held Python's ``hash()``, which differs at every program start, so every reopened project was
out of date. Here the project is saved and opened by a second program with another hash seed: no line. Then a camera, a
light and an empty (no obstacles: no line), and a moved obstacle, model root or load (the line)."""

from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

bpy = pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_lifting_rigging as T  # noqa: E402
import test_lifting_zones_app as ZA  # noqa: E402

registered = T.registered

CHILD = r'''
import json, sys
import bpy
import addon_utils
addon_utils.enable("cycles", default_set=True)
import fresing_render
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
from fresing_render.blender import lifting_path as LP
sc = bpy.context.scene

def stale():
    bpy.context.view_layer.update()
    return LP.stale(sc)

def move(name):
    ob = sc.objects[name]
    ob.location.x += 0.5
    out = stale()
    ob.location.x -= 0.5
    return out

got = {"reopened": stale()}
assert bpy.ops.fresing.camera_add() == {"FINISHED"}                   # the app's own button, then it is moved
got["camera_add"] = stale()
sc.camera.location = (12.0, -9.0, 4.0)
got["camera_moved"] = stale()
cam = bpy.data.objects.new("Camera 2", bpy.data.cameras.new("Camera 2"))
sun = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "SUN"))
empty = bpy.data.objects.new("Aim here", None)
for ob in (cam, sun, empty):
    sc.collection.objects.link(ob)
got["added"] = stale()
for ob in (cam, sun, empty):
    ob.location = (3.0, 2.0, 5.0)
got["moved_no_obstacles"] = stale()
for name in json.loads(sys.argv[2]):
    got[name] = move(name)
    got[name + " back"] = stale()
print("GOT " + json.dumps(got))
'''


def _project(tmp_path):
    """The skid on the AT-40 with its path checked, beside a wall, a model (a part under its root) and the quay."""
    BL, RG, LP, LZ = ZA._mods()
    sc, c, ld = ZA._skid_on_at40()
    hook = BL.hook_world(sc, c)
    assert LP.propose(sc, point=(hook[0] + 3.0, hook[1] - 5.0, 0.0)).ok
    ZA._wall(sc, (30.0, 30.0, 0.0), (31.0, 34.0, 3.0))
    root = bpy.data.objects.new("SHED", None)
    sc.collection.objects.link(root)
    ZA._wall(sc, (-30.0, 30.0, 0.0), (-28.0, 31.0, 2.0), name="SHED WALL").parent = root
    sc.fresing.background = "QUAY"
    bpy.context.view_layer.update()
    LP.check(sc)
    assert not LP.stale(sc)
    path = str(tmp_path / "lift.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    loads = [o.name for o in BL.load_parts(ld)]
    return path, ["SITE WALL", "SHED", loads[0]]


def test_the_check_stays_valid_after_reopening(tmp_path):
    path, moved = _project(tmp_path)
    for seed in ("1", "2"):
        env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=os.pathsep.join([os.path.dirname(HERE)]
                   + [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]))
        done = subprocess.run([sys.executable, "-c", CHILD, path, json.dumps(moved)], env=env, capture_output=True,
                              text=True, timeout=600)
        assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
        got = json.loads(next(x for x in done.stdout.splitlines() if x.startswith("GOT "))[4:])
        want = {"reopened": False, "camera_add": False, "camera_moved": False, "added": False, "moved_no_obstacles": False}
        for name in moved:
            want[name], want[name + " back"] = True, False
        assert got == want, got
