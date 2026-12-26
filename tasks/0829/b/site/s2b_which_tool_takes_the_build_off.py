"""Which Places tool takes a built animation off, and does it say so? Then: the hall made first, the animation built
round it, the hall moved with the machine: do the hose ends stay on their fittings?"""
from common import *
import test_flex as T, tempfile
from fresing_render.blender import flex, animation
def fresh(hall=False):
    sc = T.load(tempfile.mkdtemp(), T.HOSES_A); mod("workspaces").use_all(sc); flex.set_up_test_hoses(sc); T.update()
    b = MS.add(sc, "hall", 0., 0.) if hall else None
    T.built(sc, (("Luff", 0.0, 1.0, math.radians(18)), ("Slide", 0.0, 1.0, 0.3))); return sc, b
def ends(sc):
    out = []
    for f in (1, 9, 26): sc.frame_set(f); T.update(); out.append(round(mod("tour").flex_errors(sc)[0] * 1000, 2))
    return out
if __name__ == "__main__":
    print("A machine alone, animation built, then one tool:")
    for name, f in (("Add building: hall", lambda sc: MS.add(sc, "hall", 0., 0.)), ("Add building: store", lambda sc: MS.add(sc, "store", 40., 0.)),
                    ("make the terrain", lambda sc: hills(sc)), ("draw a yard", lambda sc: (hills(sc), MS.draw_yard(sc, [(30, 20), (50, 20), (50, 40), (30, 40)])))):
        sc, _ = fresh(); a = animation.has_keys(sc); r = f(sc); T.update()
        print(f"  {name:22s} built before {a} -> after {animation.has_keys(sc)} | returned {r!r:.60} | problems {MS.problems(sc)[:2]}", flush=True)
    print("B hall made first, animation built, hall moved 5 m, 3 m, 30 degrees with the machine:")
    sc, b = fresh(True); print("  before: built", animation.has_keys(sc), "ends off, mm (frames 1 9 26)", ends(sc)); sc.frame_set(1); T.update()
    w = MS.move(sc, b, 5., 3., 30.); T.update()
    print("  after:  built", animation.has_keys(sc), "ends off, mm", ends(sc), "| said:", repr(w), MS.problems(sc)[:2])
    print("C hall and store made first, animation built, then a change of the store only:")
    for what in ("moved", "floor level", "removed"):
        sc, b = fresh(True); s = MS.add(sc, "store", 40., 0.); T.built(sc, (("Luff", 0.0, 1.0, math.radians(18)),)); a = animation.has_keys(sc)
        w = MS.move(sc, s, 2., 0.) if what == "moved" else MS.set_level(sc, s, .5) if what == "floor level" else MS.remove(sc, s)
        print(f"  store {what}: built before {a} -> after {animation.has_keys(sc)} | returned {w!r:.60}", flush=True)
    print("D as B, then Build animation pressed again:")
    sc, b = fresh(True); MS.move(sc, b, 5., 3., 30.); T.update(); print("  moved:", ends(sc)); sc.frame_set(1); T.update(); animation.bake(sc, sc.fresing.animations[0]); T.update(); print("  built again:", ends(sc))
