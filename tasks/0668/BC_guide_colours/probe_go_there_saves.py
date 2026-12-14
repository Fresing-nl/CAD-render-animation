"""0668 B+C: "Go there" on an explanatory row runs its menu button – three rows SAVE the project.

    ~/venv/bin/python tasks/0668/BC_guide_colours/probe_go_there_saves.py
"""
import os, sys, tempfile
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
d = tempfile.mkdtemp()
os.environ["FRESING_WORKSPACES_DIR"] = os.path.join(d, "W"); os.environ["FRESING_NO_USAGE"] = "1"
import bpy
import fresing_render
fresing_render.register()
bpy.ops.wm.read_homefile(use_empty=True)
from fresing_render.blender import search_window as S
from fresing_render.core import functions as F
p = os.path.join(d, "proj.blend")
bpy.ops.wm.save_as_mainfile(filepath=p)
for fid in ("help.newer_project", "help.save_in_use", "help.project_names"):
    bpy.data.objects.new("x" + fid, None)            # a change
    m0 = os.path.getmtime(p); dirty0 = bpy.data.is_dirty
    import time; time.sleep(1.1)
    why = S.go_there(bpy.context, fid)
    print(f"{fid}: title {F.FUNCTIONS[fid].title[:60]!r} | dirty before {dirty0} -> after {bpy.data.is_dirty}, "
          f"file rewritten: {os.path.getmtime(p) != m0}, message {why!r}")
