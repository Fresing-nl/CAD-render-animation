"""Study 0598 – variants tried on the way and dropped (numbers quoted in the report). Not a candidate list.

    ~/venv/bin/python tasks/0598/curves/tried_variants.py      (about 5 s)

1. The local quintic with other first / second derivatives at a click: the Catmull-Rom tangent ("cr") or an
   Akima-style tangent whose weights favour the straighter side ("akima"); the second derivative from the parabola
   through the neighbours, the mean of the two cubic pieces' second derivatives, or their weighted mean.
2. The C2 spline with knot spacing chord ** alpha between centripetal (0.5) and chord length (1.0).
3. Helper points on long spans (``curves.guards``): how many per end, with each curve kind.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import curves as C                                       # noqa: E402
import measure as M                                      # noqa: E402
from spec import CAR                                     # noqa: E402


def quintic_variant(points, tangent="cr", second="parabola", eps=0.1, samples=None):
    P = C.clean(points)
    samples = samples or C.samples_for(P)
    n = len(P)
    c0, c1 = np.linalg.norm(P[1] - P[0]), np.linalg.norm(P[-1] - P[-2])
    d0, d1 = C._unit(P[1] - P[0]), C._unit(P[-1] - P[-2])
    E = np.vstack([P[0] - 2 * c0 * d0, P[0] - c0 * d0, P, P[-1] + c1 * d1, P[-1] + 2 * c1 * d1])
    ch = np.linalg.norm(np.diff(E, axis=0), axis=1)
    h = np.sqrt(np.maximum(ch, 1e-9))
    m = np.diff(E, axis=0) / h[:, None]
    i = np.arange(2, n + 2)
    wl, wr = h[i], h[i - 1]                              # Catmull-Rom's weights of the span before / after
    if tangent == "akima":
        e = np.diff(E, axis=0) / ch[:, None]
        turn = np.arccos(np.clip((e[:-1] * e[1:]).sum(1), -1, 1))
        kap = 2 * turn / (ch[:-1] + ch[1:])              # the bend at each point of E (from its two chords)
        kl, kr, k0 = kap[i - 2], kap[i], kap[i - 1]
        e_ = eps * np.maximum(np.maximum(kl, kr), k0) + 1e-12
        wl, wr = wl * (kr + e_), wr * (kl + e_)          # a straight side counts most
    D = (wl[:, None] * m[i - 1] + wr[:, None] * m[i]) / (wl + wr)[:, None]
    hs = h[2:-2]
    dP = np.diff(P, axis=0)
    a0 = (6 * dP / hs[:, None] - 4 * D[:-1] - 2 * D[1:]) / hs[:, None]
    a1 = (-6 * dP / hs[:, None] + 2 * D[:-1] + 4 * D[1:]) / hs[:, None]
    A = np.zeros_like(P)
    if second == "mean":
        A[1:-1] = 0.5 * (a1[:-1] + a0[1:])
        A[0], A[-1] = a0[0], a1[-1]
    elif second == "weighted":
        A[1:-1] = (wl[1:-1, None] * a1[:-1] + wr[1:-1, None] * a0[1:]) / (wl + wr)[1:-1, None]
    else:
        t = np.concatenate([[0], np.cumsum(h)])
        _, A = C._parabola(E[i - 1], E[i], E[i + 1], t[i - 1], t[i], t[i + 1], t[i])
    return C._quintic_pieces(P, D, A, hs, samples)


def c2_alpha(alpha):
    def f(points, start_dir=None, end_dir=None, samples=None):
        P = C.clean(points)
        samples = samples or C.samples_for(P)
        h = np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-9) ** alpha
        return C._c2_knots(P, h, samples, start_dir, end_dir)
    return f


def _line(dense, knots, clicks):
    smp = C.samples_for(knots)
    ln = C.Line(dense, smp)
    ln.clicks = C.clean(clicks)
    ln.click_s = ln.at_click[[int(np.argmin(np.linalg.norm(knots - p, axis=1))) for p in ln.clicks]]
    return ln


def main():
    ang = np.radians(np.arange(0, 181, 30))
    circle = np.column_stack([20 * np.cos(ang), 20 * np.sin(ang)])
    print("1. quintic variants: car's steering jump within 10 cm (deg) | rate at 30 km/h (deg/s) | curvature range"
          " (a circle of R 20 m has 0.05)")
    for set_name, pts in (("0306 clicks", M.CLICKS_0306), ("nasty corner", M.NASTY), ("half circle R 20, 7 clicks", circle)):
        print(f"  {set_name}")
        for tg in ("cr", "akima"):
            for sec in ("parabola", "mean", "weighted"):
                P = C.clean(pts)
                ln = _line(quintic_variant(P, tg, sec), P, P)
                st = M.steer_numbers(ln, CAR)
                inner = (ln.ss > ln.click_s[1]) & (ln.ss < ln.click_s[-2])
                print(f"    {tg:5s} {sec:8s} {st['jump_10cm_deg']:6.2f} | {st['rate_deg_s']:7.1f} |"
                      f" {ln.kappa[inner].min():.4f} … {ln.kappa[inner].max():.4f} between the 2nd and the 2nd last click")
    print("2. C2 spline, knot spacing chord ** alpha: overshoot on the nasty set's straights | 0306 clicks' jump |"
          " recorded drives: points, steering rate at the driven speed")
    recs = M.record_drives()
    for alpha in (0.5, 0.67, 0.75, 0.85, 1.0):
        nm = f"alpha {alpha}"
        C.CURVES[nm] = c2_alpha(alpha)
        a = M.straight_overshoot(C.line(nm, M.NASTY), 0)
        s2 = M.steer_numbers(C.line(nm, M.CLICKS_0306), CAR)
        row = f"    {nm}: {a['max_m'] * 100:5.1f} cm | {s2['jump_10cm_deg']:.2f} deg |"
        for veh, name, smp in recs:
            tol, tot, rate = (0.05 if veh is CAR else 0.08), 0, 0.0
            for p in M.pieces_of(smp):
                pts, _dev, ln = M.reduce_path(p["rs"], tol, nm, r_min=veh.min_radius, ends=p["ends"])
                v = np.maximum(np.interp(ln.ss / ln.length, p["share"], p["speed"]), 0.15)
                tot += len(pts)
                rate = max(rate, M.steer_numbers(ln, veh, v)["rate_deg_s"])
            row += f" {name}: {tot} points, {rate:.0f} deg/s |"
        print(row)
    print("3. helper points per end of a long span, nasty set: off the straights (cm) | metres more than 5 cm off |"
          " tightest radius (m) | jump within 10 cm (deg)")
    for base in ("c2", "c2_centripetal", "clothoid", "catmull", "quintic"):
        for count in (0, 1, 2, 3):
            K = C.guards(M.NASTY, count) if count else C.clean(M.NASTY)
            ln = _line(C.CURVES[base](K, samples=C.samples_for(K)), K, M.NASTY)
            a, b = M.straight_overshoot(ln, 0), M.straight_overshoot(ln, 3)
            st = M.steer_numbers(ln, CAR)
            print(f"    {base:15s} {count}: {max(a['max_m'], b['max_m']) * 100:6.1f} |"
                  f" {max(a['over_5cm_m'], b['over_5cm_m']):5.1f} | {st['min_radius_m']:.2f} | {st['jump_10cm_deg']:.2f}")


if __name__ == "__main__":
    main()
