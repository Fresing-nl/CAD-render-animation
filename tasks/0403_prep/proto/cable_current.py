"""Prep 0403 – a sea cable's hang in a current (throw-away; no Blender).

The suspended span under a load per metre that does not depend on its direction: weight w (N/m, in water) down and a
current's drag q (N/m) along the current. From the touch-down (s = 0, the cable lies on the bed, its tension H0
horizontal) the tension is A(s) = H0 + p s, p = (-q_x, -q_y, w), and the cable runs along A / |A|:

    r(s) = H0 I0(s) + p I1(s),   I0 = (asinh((a s + b) / D) - asinh(b / D)) / sqrt(a),
                                 I1 = (sqrt(Q(s)) - sqrt(c)) / a - b / a * I0,
    a = |p|^2, b = H0 . p, c = |H0|^2, D = |H0 x p|, Q = c + 2 b s + a s^2.

With q = 0 it is today's catenary (a = H / w). Unknowns: |H0|, its direction on the bed beta, the suspended length;
equations: the top lands on the hang-off point (3). Newton with a numerical Jacobian from today's answer.

Drag: q = 0.5 rho Cd D U^2 (rho 1025, Cd 1.2 – a cylinder across the flow at the Reynolds numbers of a cable), the
whole current taken as across the cable. Checked against the honest load – only the part of the current across the
cable drags (Morison normal drag, |U_n| U_n), integrated along the cable from the same touch-down – in ``check``.

Run: ~/venv/bin/python tasks/0403_prep/proto/cable_current.py   → results/cable_current.json
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

RHO, CD, G = 1025.0, 1.2, 9.81


def shape(h0, p, s):
    h0, p, s = np.asarray(h0, float), np.asarray(p, float), np.asarray(s, float)
    a, b, c = p @ p, h0 @ p, h0 @ h0
    d = np.linalg.norm(np.cross(h0, p))
    i0 = (np.arcsinh((a * s + b) / d) - np.arcsinh(b / d)) / math.sqrt(a)
    q = np.sqrt(c + 2 * b * s + a * s * s)
    i1 = (q - math.sqrt(c)) / a - b / a * i0
    return np.outer(i0, h0) + np.outer(i1, p) if s.ndim else h0 * i0 + p * i1


def drag(diam, u):
    return 0.5 * RHO * CD * diam * u * abs(u)


def solve(top, length, w, q_vec, guess=(20.0, 0.0, None)):
    """Touch-down on the line y = 0, z = 0 (the laid cable lies along -x); ``top`` the hang-off (x > 0, z > 0);
    ``length`` = the cable from the start of the laid line (x = -50) to the top. Returns h, beta, x_td, s_len."""
    p = np.array([-q_vec[0], -q_vec[1], w])
    top = np.asarray(top, float)

    def resid(v):
        h, beta, xtd = v
        s_len = length - (xtd + 50.0)             # what is not lying on the bed hangs
        h0 = h * w * np.array([math.cos(beta), math.sin(beta), 0.0])
        end = np.array([xtd, 0.0, 0.0]) + shape(h0, p, s_len)
        return end - top

    v = np.array([guess[0], guess[1], guess[2] if guess[2] is not None else top[0] * 0.3])
    for _ in range(60):
        r = resid(v)
        if np.linalg.norm(r) < 1e-9:
            break
        jac = np.zeros((3, 3))
        for i in range(3):
            dv = np.zeros(3); dv[i] = 1e-6 * max(1.0, abs(v[i]))
            jac[:, i] = (resid(v + dv) - r) / dv[i]
        step = np.linalg.solve(jac, -r)
        lim = max(1.0, np.abs(step).max() / (0.3 * max(1.0, abs(v[0]))))
        v = v + step / lim
    return v, np.linalg.norm(resid(v))


def honest(h0, w, cur, diam, s_len, n=4000):
    """The same start, integrated with only the across-the-cable drag: where its top lands."""
    a = np.array(h0, float)
    r = np.zeros(3)
    ds = s_len / n
    for _ in range(n):
        t = a / np.linalg.norm(a)
        un = cur - (cur @ t) * t
        f = 0.5 * RHO * CD * diam * np.linalg.norm(un) * un      # drag per metre on the cable
        r += t * ds
        a = a + (np.array([0.0, 0.0, w]) - f) * ds               # the tension's change: -(weight + drag)
    return r


def shoot(h0, w, cur, diam, s_len, n=200):
    """The honest hang by RK4 in ``n`` steps: A' = (0, 0, w) - normal drag(A / |A|), r' = A / |A|."""
    up = np.array([0.0, 0.0, w])

    def f(a):
        t = a / np.linalg.norm(a)
        un = cur - (cur @ t) * t
        return up - 0.5 * RHO * CD * diam * np.linalg.norm(un) * un, t

    a, r, ds = np.array(h0, float), np.zeros(3), s_len / n
    for _ in range(n):
        k1, v1 = f(a)
        k2, v2 = f(a + 0.5 * ds * k1)
        k3, v3 = f(a + 0.5 * ds * k2)
        k4, v4 = f(a + ds * k3)
        r += ds / 6 * (v1 + 2 * v2 + 2 * v3 + v4)
        a += ds / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return r


def solve_honest(top, length, w, cur, diam, guess, n=200):
    """Newton on (h, beta, touch-down x) with the honest hang (``shoot``), from the closed form's answer."""
    top = np.asarray(top, float)

    def resid(v):
        h, beta, xtd = v
        h0 = h * w * np.array([math.cos(beta), math.sin(beta), 0.0])
        return np.array([xtd, 0.0, 0.0]) + shoot(h0, w, cur, diam, length - (xtd + 50.0), n) - top

    v = np.array(guess, float)
    for it in range(30):
        r = resid(v)
        if np.linalg.norm(r) < 1e-6:
            break
        jac = np.zeros((3, 3))
        for i in range(3):
            dv = np.zeros(3); dv[i] = 1e-6 * max(1.0, abs(v[i]))
            jac[:, i] = (resid(v + dv) - r) / dv[i]
        step = np.linalg.solve(jac, -r)
        lim = max(1.0, np.abs(step).max() / (0.3 * max(1.0, abs(v[0]))))
        v = v + step / lim
    return v, float(np.linalg.norm(resid(v))), it


def main():
    diam = 0.2
    w = 38.0 * G                                   # the app's 200 mm cable: 38 kg/m in water (core/catenary.WET_200)
    depth, chute = 35.0, 6.0                       # North Sea type: 35 m of water; a chute 6 m over the water
    top = np.array([60.0, 0.0, depth + chute])     # 60 m layback with no current
    v0, err0 = solve(top, 50.0 + 0.0 + 60.0 + 30.0, w, (0.0, 0.0))
    length = 50.0 + v0[2] + (v0[2] * 0 + 0)        # (keep the cable length of the still case)
    s0 = 50.0 + 60.0 + 30.0 - (v0[2] + 50.0)
    out = {"still": {"h_over_w": round(float(v0[0]), 3), "touchdown_x": round(float(v0[2]), 3),
                     "susp": round(float(s0), 3)}}
    L = 50.0 + 60.0 + 30.0
    rows = []
    for u in (0.3, 0.6, 1.0, 1.5):
        q = drag(diam, u)
        for name, qv, cur in (("across", (0.0, q), np.array([0.0, u, 0.0])),
                              ("with the lay", (q, 0.0), np.array([u, 0.0, 0.0])),
                              ("against", (-q, 0.0), np.array([-u, 0.0, 0.0]))):
            v, err = solve(top, L, w, qv, (v0[0], 0.0, v0[2]))
            h, beta, xtd = v
            s_len = L - (xtd + 50.0)
            h0 = h * w * np.array([math.cos(beta), math.sin(beta), 0.0])
            pts = np.array([xtd, 0, 0]) + shape(h0, np.array([-qv[0], -qv[1], w]), np.linspace(0, s_len, 101))
            side = float(np.abs(pts[:, 1]).max())
            top_h = np.array([xtd, 0, 0]) + honest(h0, w, cur, diam, s_len)
            rows.append({"current_ms": u, "dir": name, "q_N_per_m": round(q, 1), "lean_deg": round(math.degrees(
                math.atan2(q, w)), 1), "touchdown_moves_m": round(xtd - v0[2], 2), "span_sideways_m": round(side, 2),
                "beta_deg": round(math.degrees(beta), 1), "solve_err": float(err),
                "honest_drag_top_off_m": round(float(np.linalg.norm(top_h - top)), 2)})
            import time
            t0 = time.perf_counter()
            vh, errh, its = solve_honest(top, L, w, cur, diam, (v[0], v[1], v[2]))
            rows[-1]["honest_touchdown_moves_m"] = round(float(vh[2] - v0[2]), 2)
            rows[-1]["honest_beta_deg"] = round(math.degrees(vh[1]), 1)
            rows[-1]["honest_err"] = errh
            rows[-1]["honest_newton_steps"] = its
            rows[-1]["honest_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            rows[-1] = {k: (float(x) if isinstance(x, (np.floating,)) else x) for k, x in rows[-1].items()}
            print(rows[-1])
    out["cases"] = rows
    out["setup"] = {"diam_m": diam, "wet_kg_m": 38.0, "depth_m": depth, "chute_over_water_m": chute,
                    "layback_still_m": 60.0}
    with open(os.path.join(os.path.dirname(__file__), "..", "results", "cable_current.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(out["still"])


if __name__ == "__main__":
    main()
