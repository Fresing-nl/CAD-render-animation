"""0865a: the lesson's film "The second end over the quadrant" (0532g), made with the app's own buttons, saved once for the
other scripts here. Run: ~/venv/bin/python make_base.py <out folder>"""
import os, sys, time
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); sys.path[:0] = [R]
import bpy, addon_utils
import fresing_render
out = os.path.abspath(sys.argv[1]); os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
from fresing_render.blender import lesson, paths
from fresing_render.blender.lessons import second_end as L
lesson.lessons_folder = lambda: out
sc = lesson.new_project("second_end")
t = time.time()
for st in lesson.LESSONS["second_end"].steps[:-1]:
    if not lesson.is_done(sc, st):
        lesson.do(sc, st)
    print(st.title, round(time.time() - t, 1), flush=True)
t = time.time(); print("Build", bpy.ops.fresing.anim_build(), round(time.time() - t, 1), "s")
f = sc.fresing
print("joints", [(j.name, j.kind) for j in f.joints])
for it in f.cables:
    print("cable", it.name, "off", it.a_off_at, "let go", it.a_let_go_frame, "note", it.note if hasattr(it, "note") else "")
    print("  wheels", [(c.name, c.kind, round(c.holds_at, 3), c.joint) for c in it.contacts])
print("blocks", [(b.name, b.kind, round(b.start, 2), round(b.duration, 2)) for b in f.animations[0].blocks] if hasattr(f.animations[0], "blocks") else "")
print("frames", sc.frame_start, sc.frame_end, sc.render.fps)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "base.blend"))
