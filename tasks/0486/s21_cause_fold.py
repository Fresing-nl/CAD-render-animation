"""Task 0486 (after the findings): what the sea solve says at the frames the cable folds (F5)."""
from h import *
from fresing_render.blender import paths, paths_sea, animation, cameras
from fresing_render.core import catenary as C
sc = fresh("test_moving.step"); s = sc.fresing
s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
s.water_level = 2.0; s.sea_depth = 15.0; upd()
made = paths.set_up_moving_model(sc)
a = s.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 30.0, "v")
animation.bake(sc, a)
it = paths.find(sc, made["cable"])
print("LAY", it.get(paths.LAY), "LET_GO", it.get(paths.LET_GO), "settle", getattr(it, "sea_settle", None))
kinds = {v: k for k, v in vars(C).items() if k.isupper() and isinstance(v, int)}
for f in (250, 262, 266, 270, 275, 281, 289):
    sc.frame_set(f)
    n = paths_sea.numbers(sc, it)
    P = np.asarray(paths.shape_now(sc, it), float)
    ln = np.linalg.norm(np.diff(P, axis=0), axis=1)
    print(f, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in n.items() if k in
              ("kind", "laid", "hanging", "layback", "height", "hang_off")}, "kind name", kinds.get(n.get("kind")),
          "| short segs", int((ln < 1e-3).sum()), "of", len(ln), "| length", round(float(ln.sum()), 3))
