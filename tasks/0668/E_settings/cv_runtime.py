"""Area E: every registered fresing.* operator and whether the Client view's lock lets it through, in the code of the
folder this runs from (PYTHONPATH=<checkout>). Writes a JSON {idname: allowed} to argv[1]."""
import json, os, sys, tempfile
import bpy
import fresing_render
d = tempfile.mkdtemp()
os.environ["FRESING_WORKSPACES_DIR"] = os.path.join(d, "Workspaces")
os.environ["FRESING_USAGE_FILE"] = os.path.join(d, "usage.json")
fresing_render.register()
from fresing_render.blender import lock
ops = sorted("fresing." + n for n in dir(bpy.ops.fresing))
out = {o: bool(lock.allowed(o)) for o in ops}
json.dump(out, open(sys.argv[1], "w"), indent=0)
print(len(ops), "operators,", sum(out.values()), "allowed")
