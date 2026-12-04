"""Task 0489: 0486's drum sweep with the numbers per layer – the closest point (0486's chk, >= 0.75 turn away, every
d/8), the largest corner beyond the curve's own turn away from the flanges (> 1.5 d from both, climbs left out; and
at d/32 to tell a corner from a bend), the climbs' corner, pieces and wind time. Pure, no Blender.
   ~/venv/bin/python tasks/0489/sweep.py [quick]"""
import sys, os, math, time, json
ROOT = os.environ.get("FR_ROOT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "0486"))
import numpy as np
from fresing_render.core import spool as S
import chk


def corners(path, step):
    L, phi, a, r, k = chk.sample(S, path, step)
    i = np.clip(np.searchsorted(path.L1, L, side="right"), 0, len(path.L1) - 1)
    P = np.asarray(S.xyz(phi, a, r), float)
    v = np.diff(P, axis=0); ln = np.linalg.norm(v, axis=1); u = v / ln[:, None]
    ang = np.degrees(np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1))) - np.degrees(ln[1:] / r[1:-1])
    sp = path.spool
    away = (np.minimum(a - sp.a_lo, sp.a_hi - a) > 1.5 * sp.d)
    own = path.kind[i] != S.CLIMB
    sel = away[1:-1] & own[1:-1] & own[:-2] & own[2:]
    out = {}
    for kk in np.unique(k):
        m = sel & (k[1:-1] == kk)
        out[int(kk) + 1] = round(float(ang[m].max()), 2) if m.any() else None
    climb = ~own[1:-1]
    return out, (round(float(ang[climb].max()), 1) if climb.any() else None)


def one(groove, d, tpl, layers, cross=35.0, pitch_d=1.06, r1=None):
    pitch = pitch_d * d
    width = tpl * pitch + d
    sp = S.Spool("DRUM", d, r1=r1 if r1 else max(8 * d, 0.16), a_lo=-width / 2, a_hi=width / 2, pitch=pitch,
                 groove=groove, layers=layers, crossover=math.radians(cross))
    t = time.perf_counter(); path = S.wind(sp); tw = time.perf_counter() - t
    L, phi, a, r, k = chk.sample(S, path, d / 8)
    P = np.asarray(S.xyz(phi, a, r), float)
    turns = np.cumsum(np.r_[0.0, np.abs(np.diff(phi))]) / (2 * math.pi)
    g = chk.closest(P, turns, d) / d
    gaps = {int(kk) + 1: round(float(g[k == kk].min()), 4) for kk in np.unique(k)}
    c8, climb8 = corners(path, d / 8)
    c32, _ = corners(path, d / 32)
    return dict(groove=groove, d=d, tpl=tpl, layers=layers, cross=cross, pitch_d=pitch_d, gap=gaps,
                gap_min=min(gaps.values()), corner8=c8, corner8_max=max(v for v in c8.values() if v is not None),
                corner32_max=max(v for v in c32.values() if v is not None), climb_corner=climb8,
                pieces=len(path.L0), wind_s=round(tw, 2), total=round(path.total, 2))


if __name__ == "__main__":
    quick = "quick" in sys.argv
    cases = []
    for groove in ("SPIRAL", "LEBUS"):
        for d in ((0.064,) if quick else (0.020, 0.064, 0.150, 0.300)):
            for tpl in ((12,) if quick else (4, 12)):
                for layers in ((8,) if quick else (1, 3, 8)):
                    for cross in ((35.0,) if groove == "SPIRAL" else (20.0, 30.0, 35.0, 40.0)):
                        cases.append((groove, d, tpl, layers, cross))
    rows = []
    for c in cases:
        row = one(*c)
        rows.append(row)
        print(json.dumps(row), flush=True)
    print("SUMMARY gap_min %.4f d, corner (d/8, away from flanges) max %.2f°, at d/32 %.2f°" % (
        min(r["gap_min"] for r in rows), max(r["corner8_max"] for r in rows), max(r["corner32_max"] for r in rows)))
