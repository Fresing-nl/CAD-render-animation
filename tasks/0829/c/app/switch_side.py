"""0829c: 0809's rule in "Switch side" (4 Motion > Cables and paths, a grip row): the contact is read after its list was
emptied and filled again. Usage: ~/venv/bin/python switch_side.py"""
import os, sys, tempfile, pathlib
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
import bpy, fresing_render
bpy.ops.wm.read_factory_settings(use_empty=True)
fresing_render.register()
import test_grips as T
from fresing_render.blender import ops_paths
got = T.lay_line(pathlib.Path(tempfile.mkdtemp()))
sc = bpy.context.scene
item = sc.fresing.cables[0]
sc.fresing.cables_index = 0
n = [i for i, c in enumerate(item.contacts) if c.kind == "GRIP"][0]
said = []
ops_paths._say = lambda ctx, op, text: said.append(text)
for k in range(6):
    item = sc.fresing.cables[0]
    item.contacts_index = n
    name = item.contacts[n].name
    was = item.contacts[n].closes
    r = bpy.ops.fresing.cable_grip_closes()
    now = sc.fresing.cables[0].contacts[n]
    print(f"[0829c] press {k + 1} on {name!r}: {r}, closes {was!r} -> {now.closes!r}; the app says {said[-1:]!r}", flush=True)
