"""Area E: form_window.WINDOWS / POPUPS after register, in the checkout on PYTHONPATH. Writes JSON to argv[1]."""
import json, os, sys, tempfile
import bpy
import fresing_render
d = tempfile.mkdtemp()
os.environ["FRESING_WORKSPACES_DIR"] = os.path.join(d, "Workspaces")
os.environ["FRESING_USAGE_FILE"] = os.path.join(d, "usage.json")
fresing_render.register()
from fresing_render.blender import form_window as fw
json.dump({"WINDOWS": sorted(fw.WINDOWS), "POPUPS": sorted(fw.POPUPS)}, open(sys.argv[1], "w"))
print(len(fw.WINDOWS), "windows,", len(fw.POPUPS), "popups")
