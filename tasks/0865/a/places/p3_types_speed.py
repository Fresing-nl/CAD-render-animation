"""0407: every ocean type (not only the three the tests take) – the app's own evaluated sea mesh against the page's surface; the ship's motion on the page against the app's rig, also under way (0839a / vessel at work)."""
from common import *
import test_web3d_sea_blender as T
from fresing_render.core import sea_types as ST, web3d_sea as W, web3d_env as env
from fresing_render.blender import web3d_env, world
sc = T.at_sea("NORTH_SEA"); s = sc.fresing; fps = sc.render.fps / sc.render.fps_base
def check(tag):
    cam = sc.camera; sc.camera = None; up(); _c, b, v = T.blocks(sc); sea = VM._sea_object(); rest = np.empty(len(sea.data.vertices) * 3); sea.data.vertices.foreach_get("co", rest); rest = rest.reshape(-1, 3); at = np.array(sea.matrix_world.translation); r = np.hypot(rest[:, 0], rest[:, 1]); pick = np.nonzero((r > .3) & (r < 1.5 * b["near"]))[0]; pick = pick[:: max(1, len(pick) // 200)][:200]; wz = vm = 0
    for f in (1, 140, 2000):
        sc.frame_set(f); ev = sea.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); ev.to_mesh_clear(); g = co.reshape(-1, 3)[pick] + at - np.array([*b["origin"], b["level"]]); x, y, z = W.surface(b, rest[pick, 0] + at[0] - b["origin"][0], rest[pick, 1] + at[1] - b["origin"][1], f / fps); wz = max(wz, np.abs(g - np.stack([x, y, z], 1)).max())
        if v: vm = max(vm, np.abs(np.array(env.vessel_matrix(v, f / fps)) - np.array(VM.rig("pivot").matrix_world)).max())
    print(f"{tag}: water worst {wz*1000:.1f} mm, ship's place worst {vm*1000:.1f} mm; rows {len(b['rows'])}, caps {bool(b['caps'])}"); sc.camera = cam; sc.frame_set(1)
for t in ST.TYPES: s.sea.type = t; up(); world.apply(sc, s); check(t)
s.sea.type = "STORM"; s.sea.hs = 9.0 if hasattr(s.sea, "hs") else 0; world.apply(sc, s); check("STORM, own Hs 9")
print("speed settings:", [k for k in s.vessel.bl_rna.properties.keys() if "speed" in k or "work" in k or "ahead" in k], [k for k in s.weather.bl_rna.properties.keys() if "speed" in k])
s.weather.enabled = True; s.weather.vessel_speed = 10.0; world.apply(sc, s); up(); print("rig now", np.round(VM.rig("pivot").matrix_world.translation, 3), "page has a vessel", bool(T.blocks(sc)[2])); check("STORM at 10 kn")
r = build.model_roots(sc)[0]; place.move(sc, [r], Matrix.Translation((30, 12, 0)) @ Matrix.Rotation(.7, 4, "Z")); world.apply(sc, s); up(); check("model moved and turned by Place")
