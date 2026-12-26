"""0784: proposed shots on odd models: small, big, long thin, far from the origin."""
from _env import *
import numpy as np
from mathutils import Matrix
from fresing_render.blender import shot_proposals as SP, cameras, props_scale
from fresing_render.core import shot_rules as rules
path = os.path.join(ROOT, "tests/data/test_crane_a.step")
def case(title, scale=(1,1,1), move=(0,0,0), prep=None):
    head(title); SP.forget()
    sc = imported(path)
    root = next(o for o in logic.model_roots(sc)) if hasattr(logic, "model_roots") else next(o for o in sc.objects if o.parent is None and o.type == "EMPTY")
    root.matrix_world = Matrix.Translation(move) @ Matrix.Diagonal((*scale, 1)) @ root.matrix_world
    bpy.context.view_layer.update()
    if prep: prep(sc)
    try: print("propose:", bpy.ops.fresing.propose_shots())
    except Exception as e: print("FAILED", e); return
    rd = SP.Reading(sc); print("size m", [round(float(x),4) for x in rd.model.size], rd.model.shape, "place", rd.model.place, "motion", rd.motion)
    for c in SP.proposals(sc):
        shot, m = SP.shot_of(c)
        dist = float((np.array(c.matrix_world.translation) - (rd.lo+rd.hi)/2) @ -SP.view_of(c, rd.lo)[0])
        near = float(((rd.points - np.array(c.matrix_world.translation)) @ SP.view_of(c, rd.lo)[0]).min())
        far = float(((rd.points - np.array(c.matrix_world.translation)) @ SP.view_of(c, rd.lo)[0]).max())
        sh = SP.shares(sc, c, rd.points)
        bad = rules.check(shot, m) + (rules.check_framing(sh) if shot.kind != "detail" else [])
        hs = (c.location.z - rd.lo[2]) / rd.model.height
        print(f"  {c.name}: fills {sh[0]:.2f} x {sh[1]:.2f} reach {sh[2]:.2f}; wanted height share {shot.height_share:.2f} got {hs:.2f}; machine {near:.3g}..{far:.3g} m, clip {c.data.clip_start:.3g}..{c.data.clip_end:.3g}; broken: {bad}")
if __name__ == "__main__":
    case("as it is")
    case("1/100 (a 60 mm thing)", (.01,)*3)
    case("1/1000", (.001,)*3)
    case("30 mm long", (.00375,)*3)
    case("x 100 (hundreds of metres)", (100,)*3)
    case("long thin (x 30 along X, z 0.05)", (30,1,.05))
    case("tall mast (z x 40)", (.2,.2,40))
    case("5 km off the origin", move=(5000,-3000,0))
    case("below the floor, z -20", move=(0,0,-20))
