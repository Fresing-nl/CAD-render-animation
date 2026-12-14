"""Task 0646: the mean of the Spec light pattern I = min(1 / max(|det(I + beta D H)|, 0.18), 5) at the sheet, by
depth D, for a sea type – the shader divides by it so the bottom gets the same light on average as without the pattern
(the sun's energy kept). Prints a table and the fit used by proto._spec_light."""
import json, math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from fresing_render.core import sea as S, sea_types as T


def spec_of(type_id):
    v = T.type_values(type_id)
    return T.spec_of(v) if hasattr(T, "spec_of") else None


def main(type_id="NORTH_SEA"):
    import proto_rows
    spec = spec_of(type_id)
    rows = list(S.sines(spec)) + proto_rows.short_rows(spec)
    r = np.random.default_rng(1)
    x, y, t = r.uniform(0, 500, 40000), r.uniform(0, 500, 40000), r.uniform(0, 300, 40000)
    hxx = np.zeros_like(x); hxy = np.zeros_like(x); hyy = np.zeros_like(x)
    for a, dx, dy, k, ph, w in rows:
        s = np.sin(k * (dx * x + dy * y) + ph - w * t) * (-a * k * k)
        hxx += s * dx * dx; hxy += s * dx * dy; hyy += s * dy * dy
    out = {}
    beta = 1 - 1 / 1.333
    for D in (0.5, 1, 2, 3, 4, 6, 8, 12, 20, 30):
        bd = beta * D
        det = np.abs((1 + bd * hxx) * (1 + bd * hyy) - (bd * hxy) ** 2)
        I = np.minimum(1 / np.maximum(det, 0.18), 5.0)
        out[D] = (round(float(I.mean()), 3), round(float((I > 2).mean()), 3), round(float(I.std()), 3))
    print(type_id, json.dumps(out))
    return out


if __name__ == "__main__":
    for tid in sys.argv[1:] or ["NORTH_SEA"]:
        main(tid)
