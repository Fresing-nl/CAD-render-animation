"""0762: cable length and lowest distance with the pulley reached later, against plain geometry (two tangents + arc), as is and with the model turned/tilted."""
from common import *
import numpy as np
import test_paths_free_end as F
from fresing_render.blender import paths
L = F.L
class TP:  # load(tmp_path)
    pass
def hand(deg):
    c = np.array([1.5 + 3 * math.cos(math.radians(deg)), 3.9 + 3 * math.sin(math.radians(deg))]); R = F.PULLEY_R; tot = 0; ang = []
    for p in (np.array([8.46, 4.5]), np.array([-0.46, 4.5])):
        v = p - c; d = np.hypot(*v); t = math.sqrt(d*d - R*R); tot += t; ang.append(math.atan2(v[1], v[0]) + (-1 if v[0] < 0 else 1) * math.acos(R / d))
    a = (ang[1] - ang[0]) % (2*math.pi); return tot + R*a, math.degrees(a)
fn = getattr(F.later, "__wrapped__", None) or F.later.__pytest_wrapped__.obj
for lab, T in (("as is", None), ("turned 40 deg", Matrix.Translation((4, 3, 2)) @ Matrix.Rotation(math.radians(40), 4, "Z"))):
    fresh("test_later.step"); sc = fn(TMP); paths.set_reaches_later(sc, F.wire(sc), F.pulley_index(sc), True)
    if T is not None: r = build.model_roots(sc)[0]; r.matrix_basis = T; up(); paths.refresh(sc, force=True)
    for deg in (0, 3, 5, 10, 14, 5, 0):
        F.tilt(sc, deg); pts = np.asarray(paths.shape_now(sc, F.wire(sc)), float); ln = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
        h, a = hand(deg); met = math.sin(math.radians(deg))*3 + 3.9 + F.PULLEY_R > 4.5
        print(lab, deg, "deg: drawn", round(ln, 4), "by hand", round(h if met else 8.92, 4), "wrap", round(math.degrees(F.wire(sc).contacts[F.pulley_index(sc)].wrap), 2), "by hand", round(a, 2) if met else 0)
