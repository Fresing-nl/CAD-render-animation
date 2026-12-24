"""By the way (copy.py, task 0551c, not one of my merges): a project with a paint scheme cannot be pasted into / added to another project."""
from _env import *
from fresing_render.blender import build, clip_file, copy as cp
from fresing_render.core import clip_file as cc
clipdir = tempfile.mkdtemp(dir=TMP); cc.folder = lambda: clipdir
for scheme in (False, True):
    head("with a paint scheme saved" if scheme else "no paint scheme")
    sc = imported(os.path.join(ROOT, "tests/data/test_crane_a.step")); root = build.model_roots(sc)[0]
    if scheme: print("  3 Looks > save scheme:", bpy.ops.fresing.scheme_save(), [s.name for s in sc.fresing.schemes])
    bpy.ops.wm.save_mainfile(); saved = bpy.data.filepath
    bpy.ops.fresing.copy(names=root.name)
    bpy.ops.wm.read_homefile(use_empty=True, load_ui=False); workspaces.use_all(bpy.context.scene)
    try: print("  Paste in another project:", bpy.ops.fresing.paste(open_place=False), len(bpy.context.scene.objects), "objects")
    except RuntimeError as e: print("  Paste in another project FAILED:", str(e)[:200])
    try: cp.bring(bpy.context.scene, saved); print("  Add model from project: ok")
    except Exception as e: print("  Add model from project FAILED:", type(e).__name__, str(e)[:200])
