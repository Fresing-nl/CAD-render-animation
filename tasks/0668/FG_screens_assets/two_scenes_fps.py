"""0668 F: a screen shown in two scenes of one project with different frame rates. Its keys (on the shared material /
objects) can be right for one scene only, and the second scene's stamp is set without writing its keys.
Run: ~/venv/bin/python tasks/0668/FG_screens_assets/two_scenes_fps.py"""
import os, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
import bpy, addon_utils
import fresing_render
from fresing_render.blender import build, ops_import, screens
from fresing_render.core import screens as core
ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
assert bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests/data/test_decals_a.step"), quality="draft") == {"FINISHED"}
A = bpy.context.scene
A.render.fps, A.render.fps_base = 25, 1.0
panel = next(o for o in build.iter_parts(A) if o[build.PROP_NAME] == "PANEL")
it = screens.add(panel, 5, (0.2, 0.15, 0.01), (0, 0, 1), video=os.path.join(ROOT, "tests/data/hmi_720p25.mp4"))
key = it.key
B = bpy.data.scenes.new("Second scene")
B.collection.children.link(A.collection.children[0]) if len(A.collection.children) else None
for o in A.collection.objects:
    B.collection.objects.link(o)
B.render.fps, B.render.fps_base = 50, 1.0          # e.g. a slow-motion scene
B.frame_start, B.frame_end = A.frame_start, A.frame_end
screens.on_depsgraph(B, None)                       # the handler as it runs for scene B
it = screens.find(key)[1]
fc = next(f for f in screens._fcurves(it.material.node_tree) if f.data_path == screens.OFFSET_PATH)

def shown(sc, f):
    off = int(round(fc.evaluate(f)))
    return core._hold(screens.plan_of(sc, it), f - sc.frame_start + off)

for sc in (A, B):
    want = [core.shows_at(screens.plan_of(sc, it), f).video_frame for f in (1, 51, 101)]
    got = [shown(sc, f) for f in (1, 51, 101)]
    print(f"{sc.name}: fps {sc.render.fps}, stamp {list(sc[screens.KEYS_STAMP])}: video frame at film 1/51/101 "
          f"wanted {want}, keyed {got}")
