"""0865b: Add model from project: a part in a group of the user's own ("My trim") that looks like the group this project sorts it into.
In A the scheme Night paints the boom black; what does Night do here? And: a scheme Night that is here already with another look."""
from common import *
def boom(sc): return [o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "BOOM"][-1]
def st(sc): g = sc.fresing.groups[boom(sc)[build.PROP_GROUP]]; return g.name, g.color
for own in (False, True):
    P = tempfile.mkdtemp() + "/A.blend"; sc = fresh("test_crane_a.step"); s = sc.fresing; b = boom(sc)
    if own:
        g0 = s.groups[b[build.PROP_GROUP]]; m, c, gl = g0.material, g0.color, g0.gloss if hasattr(g0, "gloss") else None
        raw = copy._raw(g0); s.groups.add(); g = s.groups[len(s.groups) - 1]; copy._set_raw(g, raw); g["name"] = g["_old_name"] = "My trim"
        s.groups_index = len(s.groups) - 1; [o.select_set(False) for o in sc.objects]; b.select_set(True); print("assign", bpy.ops.fresing.group_assign()); up()
    logic.save_scheme(s, "Standard"); s.groups[boom(sc)[build.PROP_GROUP]].color = "#111111"; logic.save_scheme(s, "Night"); print("own group" if own else "sorted group", "| in A, Night:", st(sc))
    logic.apply_scheme(sc, "Standard"); print("   in A, Standard:", st(sc)); bpy.ops.wm.save_as_mainfile(filepath=P)
    if own: import_keys = copy._look_key(s.groups["My trim"]); print("   look keys: My trim", import_keys, "| sorted group", copy._look_key(s.groups["Welded frames & structures #F9A800"]))
    sc = fresh("test_crane_a.step"); r = copy.bring(sc, P); up(); print("   here:", st(sc), "| notes:", r["notes"], "| schemes:", [(x.name, [l.group for l in x.looks]) for x in sc.fresing.schemes])
    logic.apply_scheme(sc, "Night"); print("   here, Night   :", st(sc), "<- black as in A" if st(sc)[1] == "#111111" else "<- NOT black, nothing was said")
# music that starts after the film's end
from fresing_render.blender import video
sc = fresh("test_crane_a.step"); a = sc.fresing.animations.add(); a.name = "x"; W = tempfile.mkdtemp()
import wave; w = wave.open(W + "/m.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\0\0" * 8000); w.close()
a.music_on = True; a.music_file = W + "/m.wav"; a.music_start = 60.0; a.video = "MP4"
print("film", animation.total_length(sc, a) if hasattr(animation, "total_length") else "without steps (1 s)", "| music starts at 60 s | said in the queue log:", video.warnings_for(sc, a) or "NOTHING")
