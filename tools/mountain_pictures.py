"""Pictures of the kinds of mountain on made-up land (task 1035a): ``tests/mountain_places`` drawn with ``core/mountain_shape``,
``core/mountain_walls`` and ``blender/mountain_pieces``, with the app's own plants for a wood.

    ~/venv/bin/python tools/mountain_pictures.py <out folder> --kind high_alps --view valley [--grey] [--width 1280]

Views: valley (eye height on the valley's floor), slope (eye height on the slope), close (5 m from a wall), air (from above),
low (the valley with a low sun). ``--fast``: half the size, few samples, coarser. ``--save``: the .blend beside it."""

from __future__ import annotations

import argparse
import math
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import numpy as np

VIEWS = ("valley", "slope", "close", "air", "low", "ice", "up30")
HALF = 1024.0
SUN = {"up30": (31.0, 66.0), "ice": (36.0, 65.0), "valley": (30.0, 66.0), "slope": (33.0, 68.0), "close": (40.0, 55.0), "air": (28.0, 72.0), "low": (9.0, 75.0)}      # height, degrees from straight behind the eye
AIR = {"desert_table": (0.92, 0.93, 1.0), "tropical": (0.80, 0.90, 1.0)}


def window(pl, kind, ice=False):
    """The 2 x 2 km of the place with the most height in it, well inside its edge."""
    n, step = pl.z.shape[0], pl.step
    w, best = int(2 * HALF / step), None
    lo = 25 if kind != "volcano" else 5
    for j in range(lo, n - w - lo, 6):
        for i in range(lo, n - w - lo, 6):
            q = pl.z[j:j + w, i:i + w]
            wet = 0.0 if pl.sea is None else float((q < pl.sea).mean())
            v = float(np.percentile(q, 99.5) - max(np.percentile(q, 2), -1e9 if pl.sea is None else pl.sea)) * (1.0 - 2.0 * max(wet - 0.35, 0))
            if ice:                                                             # the most of a glacier that lies in a valley
                gy, gx = np.gradient(q, step)
                v = float((pl.ice[j:j + w, i:i + w] & (np.hypot(gx, gy) < 0.3)).mean())
            if best is None or v > best[0]:
                best = (v, pl.x0 + i * step, pl.y0 + j * step)
    x, y = (round(v / 2) * 2.0 for v in best[1:])
    return x, y, x + 2 * HALF, y + 2 * HALF


def seen_up(m, x, y, z, a, out=3200.0):
    """(steepest look up in deg, how far that is, how steep the ground there) in direction ``a`` over the measured land."""
    r = np.arange(60.0, out, 30.0)
    X, Y = x + r * np.cos(a), y + r * np.sin(a)
    ok = (X > m.rect[0]) & (X < m.rect[2]) & (Y > m.rect[1]) & (Y < m.rect[3])
    if ok.sum() < 5:
        return 0.0, 0.0
    r = r[ok]
    e = np.degrees(np.arctan2(m.grid(m.z, X[ok], Y[ok], "line") - z, r))
    i = int(np.argmax(e))
    return float(e[i]), float(r[i])


def camera(view, shape, square, seed=1):
    """(eye, looks at, mm of lens) for a view."""
    m = shape.m
    x, y = square.xy
    H = square.h
    rng = np.random.default_rng(seed)
    jj, ii = (rng.integers(60, len(v) - 60, 4000) for v in (y, x))
    X, Y, Z = x[ii], y[jj], H[jj, ii]
    deg, wall = square.slope[jj, ii], square.wall[jj, ii]
    dry = np.ones(len(X), bool) if shape.sea is None else Z > shape.sea + 1.5
    if view in ("valley", "low", "up30") and shape.k.id == "volcano":                  # from its foot: the whole cone
        ny, nx = m.z.shape
        j, i = np.unravel_index(int(np.argmax(m.z)), m.z.shape)
        P = np.array([m.x0 + i * m.step, m.y0 + j * m.step])
        best = None
        for a in np.linspace(0, 2 * math.pi, 48, endpoint=False):
            for d in (2300.0, 2700.0, 3100.0, 3500.0):
                q = P + d * np.array([math.cos(a), math.sin(a)])
                if not (m.rect[0] + 200 < q[0] < m.rect[2] - 200 and m.rect[1] + 200 < q[1] < m.rect[3] - 200):
                    continue
                g = float(m.grid(m.z, q[:1], q[1:2])[0]) + 1.7
                r = np.arange(60.0, d - 700, 30.0)
                e = np.degrees(np.arctan2(m.grid(m.z, q[0] - r * math.cos(a), q[1] - r * math.sin(a), "line") - g, r))
                h = m.grid(m.z, q[0] - np.array([0.0, 60.0]) * math.cos(a), q[1] - np.array([0.0, 60.0]) * math.sin(a), "line")
                s = m.grid(m.z, q[0] + np.array([-30.0, 30.0]) * math.sin(a), q[1] + np.array([30.0, -30.0]) * math.cos(a), "line")
                score = -float(np.maximum(e, 0).max()) - d / 1500.0 - 12.0 * abs(h[1] - h[0]) / 60.0 - 25.0 * abs(s[1] - s[0]) / 60.0       # (on level ground)
                if best is None or score > best[0]:
                    best = (score, q, g, a)
        _s, q, g, a = best
        return np.array([*q, g]), np.array([*q, g]) + 100.0 * np.array([-math.cos(a), -math.sin(a), math.tan(math.radians(9.5))]), 25.0
    if view in ("valley", "low", "up30") and shape.k.id == "fjord_wall":               # from a boat, along the water: one side close, the other behind it
        best = None
        for i in np.flatnonzero(Z < shape.sea - 12)[::3][:160]:
            for a in np.linspace(0, 2 * math.pi, 24, endpoint=False):
                got = [seen_up(m, X[i], Y[i], shape.sea + 2.5, a + d) for d in np.linspace(-0.55, 0.55, 7)]
                e, r = np.array([g[0] for g in got]), np.array([g[1] for g in got])
                near = max(seen_up(m, X[i], Y[i], shape.sea + 2.5, a + d, 420.0)[0] for d in (-0.5, -0.2, 0.2, 0.5))
                on = [(x[0] < X[i] + u * math.cos(a + d) < x[-1]) and (y[0] < Y[i] + u * math.sin(a + d) < y[-1]) for u, d in zip(r, np.linspace(-0.55, 0.55, 7))]
                score = min(e.mean(), 19.0) + 0.5 * min(e.max() - e.min(), 16.0) - 1.0 * max(near - 6.0, 0) - 0.8 * max(e.max() - 30.0, 0) + 8.0 * np.mean(on) + 3.0 * math.sin(a)
                if best is None or score > best[0]:
                    best = (score, i, a, e)
        _s, i, a, e = best
        eye = np.array([X[i], Y[i], shape.sea + 2.5])
        return eye, eye + 100.0 * np.array([math.cos(a), math.sin(a), math.tan(math.radians(float(np.clip(0.45 * e.max(), 4.0, 11.0))))]), 24.0
    if view in ("valley", "low", "up30"):
        lo = Z < np.percentile(Z[dry], 22)
        w = np.flatnonzero(dry & lo & (deg < 14))
        if shape.sea is not None and shape.k.id == "fjord_wall":                # from a boat
            w = np.flatnonzero(Z < shape.sea - 12)
            Z = np.maximum(Z, shape.sea + 0.8)
        best = None
        for i in w[:70]:
            for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                e, r = seen_up(m, X[i], Y[i], Z[i] + 1.7, a)
                near = seen_up(m, X[i], Y[i], Z[i] + 1.7, a, 260.0)[0]
                side = [seen_up(m, X[i], Y[i], Z[i] + 1.7, a + d)[0] for d in (-0.4, 0.4)]
                score = min(e, 24.0) - 1.3 * max(near - 5.0, 0) - 0.4 * abs(r - 1300.0) / 300.0 - 0.3 * max(max(side) - e, 0) + 2.0 * (abs(side[0] - side[1]) > 2)
                q = [(X[i] + r * math.cos(a + d), Y[i] + r * math.sin(a + d)) for d in (-0.35, 0.0, 0.35)]         # … on the square, where the rock is
                sunny = math.sin(a) * (1 if shape.lat >= 0 else -1)                                                     # … and the sun on it
                score += 3.5 * sunny - 5.0 * sum(not (x[0] < u < x[-1] and y[0] < v < y[-1]) for u, v in q)
                if best is None or score > best[0]:
                    best = (score, i, a, e, r)
        _s, i, a, e, r = best
        eye = np.array([X[i], Y[i], Z[i] + 1.7])
        up = math.radians(min(max(e * 0.45, 3.0), 13.0))
        return eye, eye + 100.0 * np.array([math.cos(a), math.sin(a), math.tan(up)]), 26.0
    if view == "slope" and shape.k.woods > 0.85 and shape.k.wood and not shape.k.bush:               # out over the wood: backs one behind the other
        w = np.flatnonzero(dry & (Z > np.percentile(Z, 55)) & (deg < 40))
        best = None
        for i in w[:160]:
            for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                r = np.arange(130.0, 4200.0, 35.0)
                got = []
                for d in (-0.4, -0.15, 0.1, 0.35):
                    P, Q = X[i] + r * np.cos(a + d), Y[i] + r * np.sin(a + d)
                    ok = (P > m.rect[0]) & (P < m.rect[2]) & (Q > m.rect[1]) & (Q < m.rect[3])
                    if ok.sum() < 40:
                        got.append(0.0)
                        continue
                    e = np.degrees(np.arctan2(m.grid(m.z, P[ok], Q[ok], "line") - Z[i] - 8.0, r[ok]))
                    vis = e >= np.maximum.accumulate(e) - 1e-9
                    n = np.flatnonzero(vis)
                    backs = int((np.diff(n) > 6).sum())
                    got.append(min(backs, 4) + 0.5 * min(max(-e[:8].max(), 0), 12.0) / 6.0 - 0.3 * max(e.max() - 8.0, 0) + ok.sum() / 60.0)
                r = np.arange(12.0, 120.0, 12.0)                                # … and the slope in front falls away under the eye
                P, Q = X[i] + r * math.cos(a), Y[i] + r * math.sin(a)
                ok = (P > x[0]) & (P < x[-1]) & (Q > y[0]) & (Q < y[-1])
                fall = float(np.degrees(np.arctan2(square.at(H, P[ok], Q[ok]) - Z[i] - 1.7, r[ok]))[2:].max()) if ok.sum() > 4 else 0.0
                score = float(np.mean(got)) + 0.4 * math.sin(a) - 0.25 * max(fall + 16.0, 0.0)
                if best is None or score > best[0]:
                    best = (score, i, a)
        _s, i, a = best
        eye = np.array([X[i], Y[i], Z[i] + 1.7])
        return eye, eye + 100.0 * np.array([math.cos(a), math.sin(a), -0.10]), 30.0
    if view == "slope":
        face = square.wall if not shape.k.bush else (square.slope > 45.0) * 1.0       # (its walls are green)
        w = np.flatnonzero(dry & (Z > np.percentile(Z, 45)) & (Z < np.percentile(Z, 85)) & (deg > 18) & (deg < 34))
        best = None
        for i in w[:90]:
            for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                r = np.arange(30.0, 700.0, 20.0)
                P, Q = X[i] + r * np.cos(a), Y[i] + r * np.sin(a)
                if P.min() < x[0] or P.max() > x[-1] or Q.min() < y[0] or Q.max() > y[-1]:
                    continue
                h = square.at(H, P, Q)
                e = np.degrees(np.arctan2(h - Z[i] - 1.7, r))
                vis = e >= np.maximum.accumulate(e) - 0.5
                score = (vis * square.at(face, P, Q)).mean() * 40 - 1.2 * max(e[:6].max() - 4.0, 0) - 0.4 * max(-e.max() - 2, 0) - max(e.max() - 32.0, 0) + 4.0 * math.sin(a) * (1 if shape.lat >= 0 else -1)
                if best is None or score > best[0]:
                    best = (score, i, a, e)
        _s, i, a, e = best
        eye = np.array([X[i], Y[i], Z[i] + 1.7])
        up = math.radians(np.clip(0.5 * e.max() - 1.0, -8.0, 12.0))
        return eye, eye + 100.0 * np.array([math.cos(a), math.sin(a), math.tan(up)]), 28.0
    if view == "ice":                                                           # from the slope beside a glacier, up along it
        ice = square.cover["ice"] * (square.slope < 24)
        w = np.flatnonzero((square.cover["ice"][jj, ii] < 0.02) & (square.cover["snow"][jj, ii] < 0.1) & (deg < 42))
        best = None
        for i in w[:260]:
            for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                r = np.arange(60.0, 1500.0, 25.0)
                got = []
                for d in (-0.35, -0.15, 0.05, 0.25):
                    P, Q = X[i] + r * np.cos(a + d), Y[i] + r * np.sin(a + d)
                    ok = (P > x[0]) & (P < x[-1]) & (Q > y[0]) & (Q < y[-1])
                    if ok.sum() < 20:
                        got.append(0.0)
                        continue
                    e = np.arctan2(square.at(H, P[ok], Q[ok]) - Z[i] - 1.7, r[ok])
                    step = np.maximum(np.diff(np.maximum.accumulate(e), prepend=e[0]), 0)
                    got.append(float((step * square.at(ice, P[ok], Q[ok])).sum()) if e[:4].max() < -0.1 else 0.0)
                far_ = np.array([X[i] + 900 * math.cos(a), Y[i] + 900 * math.sin(a)])
                rise = float(m.grid(m.z, far_[:1], far_[1:], "line")[0]) - Z[i] if m.rect[0] < far_[0] < m.rect[2] and m.rect[1] < far_[1] < m.rect[3] else -300.0
                score = float(np.mean(got)) + 0.4 * float(np.min(got)) + 0.04 * math.sin(a) + 0.10 * min(max(rise, -300.0), 60.0) / 100.0
                if best is None or score > best[0]:
                    best = (score, i, a)
        _s, i, a = best
        eye = np.array([X[i], Y[i], Z[i] + 1.7])
        return eye, eye + 100.0 * np.array([math.cos(a), math.sin(a), -0.13]), 26.0
    if view == "close":
        if (dry & (wall > 0.9)).sum() <= 5:                                     # no crag of its own: its blocks in the wood
            from fresing_render.core import mountain_walls as MW
            st = MW.stones(shape, square)
            q = st.at[:, :2]
            ok = (q > np.array([x[0], y[0]]) + 60).all(1) & (q < np.array([x[-1], y[-1]]) - 60).all(1)
            near = np.array([(st.size[np.hypot(*(q - c).T) < 14.0]).sum() if o else 0.0 for c, o in zip(q, ok)])
            i = int(np.argmax(near + 0.5 * st.size * ok))
            c = q[i]
            g = float(square.at(H, c[:1], c[1:])[0])
            eye = np.array([c[0] - 2.5, c[1] - 5.5, g + 1.7])
            return eye, np.array([*c, g + 0.45 - 0.6]), 30.0
        gy, gx = np.gradient(H, square.step)
        best = None
        steep = wall if (dry & (wall > 0.9)).sum() > 5 else np.where(dry, deg, 0) / max(deg[dry].max(), 1.0) + 0.02
        for i in np.flatnonzero(dry & (steep > 0.9))[:900]:
            j, k = jj[i], ii[i]
            s = math.hypot(gx[j, k], gy[j, k])
            dx, dy = -gx[j, k] / s, -gy[j, k] / s
            for off in (6.0, 9.0):
                ex, ey = X[i] + dx * off, Y[i] + dy * off
                ez = float(square.at(H, np.array([ex]), np.array([ey]))[0])
                foot = float(square.at(square.slope, np.array([ex]), np.array([ey]))[0])
                h = np.array([float(square.at(H, np.array([X[i] - dx * q]), np.array([Y[i] - dy * q]))[0]) for q in (2.0, 6.0, 12.0)])
                rise = []                                                       # how high the land stands where the sun would be
                for turn in (-55.0, -30.0, 30.0, 55.0):
                    u, v = math.cos(math.radians(turn)), math.sin(math.radians(turn))
                    t = np.linspace(6.0, 1500.0, 60)
                    px, py = ex + t * (dx * u - dy * v), ey + t * (dx * v + dy * u)
                    on = (px > x[0]) & (px < x[-1]) & (py > y[0]) & (py < y[-1])
                    rise.append(float(np.degrees(np.arctan2(square.at(H, px[on], py[on]) - ez, t[on])).max()) if on.any() else 0.0)
                score = -0.6 * max(min(rise) - 28.0, 0.0) + min(h[1] - ez, 14.0) - 0.35 * max(foot - 25.0, 0) - 5.0 * dy * (1 if shape.lat >= 0 else -1)
                r, seen = np.arange(1.5, 24.0, 1.0), []                          # … and it is the wall that fills the picture, no hump before it
                for turn in (-24.0, -8.0, 8.0, 24.0):
                    v = math.atan2(-dy * 0.86 + dx * 0.5, -dx * 0.86 - dy * 0.5) + math.radians(turn)
                    P, Q = ex + r * math.cos(v), ey + r * math.sin(v)
                    e = np.degrees(np.arctan2(square.at(H, P, Q) - ez - 2.7, r))
                    on = square.at(square.wall, P, Q) > 0.6
                    for up in (-4.0, 6.0, 18.0):
                        hit = np.flatnonzero(e >= up)
                        seen.append(bool(len(hit) and on[hit[0]]))
                score += 14.0 * float(np.mean(seen))
                if best is None or score > best[0]:
                    best = (score, ex, ey, ez, dx, dy)
        _s, ex, ey, ez, dx, dy = best
        eye = np.array([ex, ey, ez + 1.7 + 1.0])
        t = np.array([-dx * 0.86 - dy * 0.5, -dy * 0.86 + dx * 0.5, 0.18])
        return eye, eye + 10 * t, 30.0
    top = np.unravel_index(int(np.argmax(H[80:-80, 80:-80])), H[80:-80, 80:-80].shape)
    P = np.array([x[top[1] + 80], y[top[0] + 80], H.max()])
    best = None
    for a in np.linspace(0, 2 * math.pi, 24, endpoint=False):                   # look down on it, the horizon just out of the picture
        q = P[:2] + min(1500.0, 0.42 * (m.rect[2] - m.rect[0])) * np.array([math.cos(a), math.sin(a)])
        if (q < np.array(m.rect[:2]) + 40).any() or (q > np.array(m.rect[2:]) - 40).any():
            continue
        r = np.arange(100.0, 1400.0, 50.0)
        on = [(x[0] < P[0] + u * math.cos(a) < x[-1]) and (y[0] < P[1] + u * math.sin(a) < y[-1]) for u in r]
        drop = P[2] - float(m.grid(m.z, P[:1] + 1000 * math.cos(a), P[1:2] + 1000 * math.sin(a))[0])
        score = np.mean(on) * 3 + drop / 300.0
        if best is None or score > best[0]:
            best = (score, q, a)
    _s, q, a = best
    eye = np.array([*q, max(P[2] + 330.0, float(m.grid(m.z, q[:1], q[1:2])[0]) + 300.0)])
    aim = eye + 100.0 * np.array([-math.cos(a), -math.sin(a), -math.tan(math.radians(24.0))])
    return eye, aim, 27.0


def sun_side(shape, eye, way, half, high, beside, lat, least=25.0, square=None):
    """The sun's direction (rad from east) that lights what the picture shows, from the side: a photographer waits for it."""
    m = shape.m
    a0, up = math.atan2(way[1], way[0]), math.atan2(way[2], math.hypot(way[0], way[1]))
    got, spots = [], []
    for a in np.linspace(-0.8, 0.8, 9) * half:
        r = np.geomspace(min(8.0, least), 5000.0, 240)
        X, Y = eye[0] + r * math.cos(a0 + a), eye[1] + r * math.sin(a0 + a)
        ok = (X > m.rect[0]) & (X < m.rect[2]) & (Y > m.rect[1]) & (Y < m.rect[3])
        z, gx, gy, *_ = m.grid(m.z, X[ok], Y[ok], "soft")
        e = np.arctan2(z - eye[2], r[ok])
        for v in np.linspace(-0.3, 0.45, 7) * half:
            hit = np.flatnonzero(e >= up + v)
            if len(hit) and r[ok][hit[0]] > least:
                n = np.array([-gx[hit[0]], -gy[hit[0]], 1.0])
                got.append(n / np.linalg.norm(n))
                spots.append((X[ok][hit[0]], Y[ok][hit[0]], z[hit[0]]))
    n = np.array(got) if got else np.array([[0, 0, 1.0]])
    best = None
    for d in np.radians(np.arange(-100, 101, 10)):
        az = a0 + math.pi + d
        s = np.array([math.cos(az) * math.cos(high), math.sin(az) * math.cos(high), math.sin(high)])
        lit = n @ s
        if spots:                                                               # … and no other mountain in the way
            Q = np.array(spots)
            t = np.arange(40.0, 2600.0, 35.0)[None]
            U, V = Q[:, :1] + t * s[0], Q[:, 1:2] + t * s[1]
            on = (U > m.rect[0]) & (U < m.rect[2]) & (V > m.rect[1]) & (V < m.rect[3])
            h = m.grid(m.z, np.clip(U, m.rect[0], m.rect[2]).ravel(), np.clip(V, m.rect[1], m.rect[3]).ravel(), "line").reshape(U.shape)
            lit = np.where((on & (h > Q[:, 2:] + 6.0 + t * s[2])).any(1), 0.0, lit)
        score = np.clip(lit, 0, 0.75).mean() + 0.25 * (lit > 0.08).mean() - 0.16 * abs(abs(d) - math.radians(beside)) + 0.06 * -math.sin(az) * (1 if lat >= 0 else -1)
        if square is not None:                                                  # close by: the eye itself stands in the sun, on the land as it is drawn
            t = np.geomspace(3.0, 1500.0, 120)
            U, V = eye[0] + t * s[0], eye[1] + t * s[1]
            on = (U > square.rect[0]) & (U < square.rect[2]) & (V > square.rect[1]) & (V < square.rect[3])
            score -= 0.6 * float((square.at(square.h, U[on], V[on]) > eye[2] + 2.0 + t[on] * s[2]).any())
        if best is None or score > best[0]:
            best = (score, az)
    return best[1]


def haze(bpy, colour, reach, glow, sun):
    """Air between the eye and everything, as one step before every material's output (the pictures' own; the app has its weather)."""
    from fresing_render.blender.ground_looks import Nodes
    ng = bpy.data.node_groups.new("picture air", "ShaderNodeTree")
    ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    b = Nodes(ng)
    gi, go = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    d = b.new("ShaderNodeCameraData").outputs["View Distance"]
    f = b.math("SUBTRACT", 1.0, b.math("EXPONENT", b.math("MULTIPLY", d, -1.0 / reach)))
    f = b.math("MULTIPLY", f, b.new("ShaderNodeLightPath").outputs["Is Camera Ray"])
    inc = b.new("ShaderNodeNewGeometry").outputs["Incoming"]
    to = b.math("MAXIMUM", b.math("MULTIPLY", b.vec("DOT_PRODUCT", inc, tuple(float(v) for v in sun)), -1.0), 0.0)
    e = b.new("ShaderNodeEmission")
    b.links.new(b.mix("RGBA", b.math("MULTIPLY", b.math("POWER", to, 5.0), 0.8), (*colour, 1), (*glow, 1)), e.inputs[0])
    m = b.new("ShaderNodeMixShader")
    b.links.new(f, m.inputs[0])
    b.links.new(gi.outputs[0], m.inputs[1])
    b.links.new(e.outputs[0], m.inputs[2])
    b.links.new(m.outputs[0], go.inputs[0])
    for mat in bpy.data.materials:
        for o in [n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL"] if mat.node_tree else []:
            if o.inputs[0].is_linked:
                n = mat.node_tree.nodes.new("ShaderNodeGroup")
                n.node_tree = ng
                src = o.inputs[0].links[0].from_socket
                mat.node_tree.links.new(src, n.inputs[0])
                mat.node_tree.links.new(n.outputs[0], o.inputs[0])


def horizon(bpy, world, way, out):
    """The sky's own colour just over the horizon where the eye looks: what far land fades into."""
    sc = bpy.data.scenes.new("horizon")
    sc.world = world
    cam = bpy.data.objects.new("horizon", bpy.data.cameras.new("horizon"))
    from mathutils import Vector
    cam.rotation_euler = Vector((way[0], way[1], 0.03 * math.hypot(way[0], way[1]))).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 60.0
    sc.collection.objects.link(cam)
    sc.camera, r = cam, sc.render
    r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", 16, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 32, 4, 100
    r.image_settings.file_format = "OPEN_EXR"
    r.filepath = out + "_horizon.exr"
    bpy.ops.render.render(write_still=True, scene=sc.name)
    im = bpy.data.images.load(r.filepath)
    c = np.array(im.pixels[:]).reshape(-1, 4)[:, :3].mean(0)
    bpy.data.images.remove(im)
    bpy.data.scenes.remove(sc)
    os.remove(out + "_horizon.exr")
    return c


def plants(bpy, sc, shape, square, land, eye, way, half, rng, fast, valley=False, rock=None):
    """A wood, low shrubs and grass by the shares the shape gives, as copies of the app's plants. How many."""
    from fresing_render.blender import maker_scatter as S
    from fresing_render.blender import mountain_pieces as MP
    from fresing_render.core import plant_sets
    known = plant_sets.plants()
    k = shape.k
    put: dict = {}

    def add(pid, lod, at, size):
        put.setdefault((pid, lod), []).append(np.column_stack([at, size]))

    def height(p):
        return shape.height(p[:, 0], p[:, 1], 2.0)

    def on_rock(p, z):
        """Near the eye the ground is a piece of its own: plants stand on that; and its steepness there (cosine)."""
        up = np.ones(len(p))
        if rock is None or not len(p):
            return z, up
        for n in np.flatnonzero(np.hypot(*(p - eye[:2]).T) < 58.0):
            hit, normal, _i, _d = rock.ray_cast((p[n, 0], p[n, 1], z[n] + 6.0), (0.0, 0.0, -1.0), 14.0)
            if hit is not None:
                z[n], up[n] = hit.z, abs(normal.z)
        return z, up

    def inside(p, margin=1.12):
        v = p[:, :2] - eye[:2]
        d = np.hypot(*v.T)
        w = way[:2] / np.linalg.norm(way[:2])
        return (v @ w > math.cos(min(half * margin, 1.5)) * d) | (d < 25.0)
    x0, y0, x1, y1 = shape.m.rect
    # ---- trees: one per 6 … 7 m, thinner in the belt under the tree line and smaller
    if k.wood:
        c = 6.4 if not fast else 7.5
        i, j = np.meshgrid(np.arange(int((x1 - x0) / c)), np.arange(int((y1 - y0) / c)))
        p = np.column_stack([x0 + (i.ravel() + rng.random(i.size)) * c, y0 + (j.ravel() + rng.random(i.size)) * c])
        p = p[inside(p)]
        d = np.hypot(*(p - eye[:2]).T)
        free = (110.0 if k.id != "tropical" else 85.0 if valley else 150.0) if k.woods > 0.55 and (valley or k.woods > 0.85) else 45.0           # (seen from a clearing)
        p = p[(d > free) & (d < 5200.0)]
        gz = shape.m.grid(shape.m.z, p[:, 0], p[:, 1], "soft")
        rough = shape.cover(p[:, 0], p[:, 1], gz[0], gz[1], gz[2])["wood"]
        p, share = p[rough > 0.04], rough[rough > 0.04]
        e = 2.0
        z = height(p)
        gx, gy = (height(p + [e, 0]) - z) / e, (height(p + [0, e]) - z) / e
        own = shape.cover(p[:, 0], p[:, 1], z, gx, gy)
        flat = 1.0 - _smooth(4.0, 14.0, np.degrees(np.arctan(np.hypot(gx, gy))))           # (meadows on the valley's floor)
        keep = rng.random(len(p)) < own["wood"] ** 1.3 * (1.0 - 0.8 * flat)
        d = np.hypot(*(p - eye[:2]).T)
        keep &= d > free + 26 * rng.random(len(p))
        p, z, share, d = p[keep], z[keep], own["wood"][keep], d[keep]
        pick = rng.random(len(p))
        size = (0.62 + 0.55 * rng.random(len(p))) * (0.40 + 0.60 * share)
        at = 0.0
        for pid, s in k.wood:
            w = (pick >= at) & (pick < at + s)
            at += s
            if pid not in known:
                continue
            for lod, a, b in (("LIGHT", 0, 90.0), ("FAR", 90.0, 1e9)):
                q = w & (d >= a) & (d < b)
                if q.any():
                    add(pid, lod, np.column_stack([p[q], z[q] - 0.15]), size[q])
    # ---- the same shrubs farther out, coarser and fewer
    if k.dwarf and k.id != "tropical":
        n = 60000 if not fast else 15000
        r = np.sqrt(rng.uniform(120.0 ** 2, 1300.0 ** 2, n))
        a = rng.random(n) * 6.2832
        p = eye[:2] + np.column_stack([r * np.cos(a), r * np.sin(a)])
        p = p[inside(p) & (p[:, 0] > x0 + 5) & (p[:, 0] < x1 - 5) & (p[:, 1] > y0 + 5) & (p[:, 1] < y1 - 5)]
        z = height(p)
        own = shape.cover(p[:, 0], p[:, 1], z, (height(p + [2.0, 0]) - z) / 2, (height(p + [0, 2.0]) - z) / 2)
        w = rng.random(len(p)) < own["dwarf"] * own["turf"] * {"desert_table": 0.9, "volcano": 0.25, "british_hills": 0.0}.get(k.id, 0.45) * np.clip(0.4 + 2.0 * _noise(p, 60.0, 5), 0, 1.4)
        if shape.sea is not None:
            w &= z > shape.sea + 0.5
        pick, at = rng.random(len(p)), 0.0
        for pid, s in k.dwarf:
            q = w & (pick >= at) & (pick < at + s)
            at += s
            if pid in known and q.any():
                add(pid, "FAR", np.column_stack([p[q], z[q] - 0.03]), 0.6 + 0.5 * rng.random(int(q.sum())))
    # ---- shrubs and tufts near the eye
    n = 240000 if not fast else 60000
    r = 130.0 * rng.random(n) ** 2.1
    a = rng.random(n) * 6.2832
    p = eye[:2] + np.column_stack([r * np.cos(a), r * np.sin(a)])
    p = p[inside(p) & (p[:, 0] > x0 + 5) & (p[:, 0] < x1 - 5) & (p[:, 1] > y0 + 5) & (p[:, 1] < y1 - 5)]
    z = height(p)
    gx, gy = (height(p + [1.0, 0]) - z), (height(p + [0, 1.0]) - z)
    own = shape.cover(p[:, 0], p[:, 1], z, gx, gy)
    z, up = on_rock(p, z)
    own = {q: v * (up > 0.72) for q, v in own.items()}
    d = np.hypot(*(p - eye[:2]).T)
    if shape.sea is not None:
        w = z > shape.sea + 0.5
        p, z, d, own = p[w], z[w], d[w], {q: v[w] for q, v in own.items()}
    grass = [q for q in (GRASS.get(k.id) or ("sedge", "feather_grass", "dry_grass")) if q in known]
    if k.dwarf:
        w = (rng.random(len(p)) < own["dwarf"] * own["turf"] * {"volcano": 0.012, "desert_table": 0.05, "tropical": 0.10, "british_hills": 0.02}.get(k.id, 0.06) * np.clip(0.3 + 2.0 * _noise(p, 9.0, 3), 0, 1.5)) & (d > (9.0 if valley else 16.0 if not k.bush else 55.0) + 22.0 * rng.random(len(p)) ** 2)
        pick, at = rng.random(len(p)), 0.0
        for pid, s in k.dwarf:
            q = w & (pick >= at) & (pick < at + s)
            at += s
            if pid in known and q.any():
                add(pid, "LIGHT", np.column_stack([p[q], z[q] - 0.03]), 0.6 + 0.5 * rng.random(int(q.sum())))
    w = (rng.random(len(p)) < own["turf"] * (0.8 if k.id != "desert_table" else 0.03) * (1.2 - r_(d))) & (d > 1.6)
    for n_, pid in enumerate(grass):
        q = w & ((np.arange(len(p)) % len(grass)) == n_)
        if q.any():
            add(pid, "LIGHT", np.column_stack([p[q], z[q]]), 0.16 + 0.22 * rng.random(int(q.sum())))
    total = 0
    for (pid, lod), rows in put.items():
        rows = np.concatenate(rows)
        col = bpy.data.collections.new(f"plants {pid} {lod}")
        for v in range(4):
            me = S.mesh_from(f"{pid} {lod} {v}", plant_sets.shape(pid, v, lod))
            col.objects.link(bpy.data.objects.new(me.name, me))
        me = bpy.data.meshes.new(f"at {pid} {lod}")
        me.vertices.add(len(rows))
        me.vertices.foreach_set("co", rows[:, :3].astype(np.float32).ravel())
        turn = np.zeros((len(rows), 3), np.float32)
        turn[:, 2] = rng.random(len(rows)) * 6.2832
        for key, t, f, v in (("fr_turn", "FLOAT_VECTOR", "vector", turn), ("fr_size", "FLOAT", "value", rows[:, 3].astype(np.float32)),
                             ("fr_shape", "INT", "value", rng.integers(0, 4, len(rows)).astype(np.int32))):
            me.attributes.new(key, t, "POINT").data.foreach_set(f, v.ravel())
        ob = bpy.data.objects.new(me.name, me)
        sc.collection.objects.link(ob)
        mod = ob.modifiers.new("plants", "NODES")
        mod.node_group = MP._stone_group()
        S.set_input(mod, "Shapes", col)
        total += len(rows)
    return total


GRASS = {"tropical": ("elephant_grass", "sedge"), "desert_table": ("dry_grass",), "south_limestone": ("dry_grass", "feather_grass"), "british_hills": ("sedge", "dry_grass"), "volcano": ("dry_grass",)}


def r_(d):
    return _smooth(20.0, 120.0, d)


def _smooth(a, b, v):
    t = np.clip((np.asarray(v, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _noise(p, size, seed):
    from fresing_render.core import mountain_shape as M
    return M.noise(p[:, 0], p[:, 1], size, seed, 3)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--kind", default="high_alps")
    ap.add_argument("--view", default="valley", choices=VIEWS)
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cam", type=int, default=1)
    ap.add_argument("--month", type=float, default=0.0)
    ap.add_argument("--up", type=float, default=0.0, help="m the whole land lies higher (for a glacier)")
    ap.add_argument("--grey", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--bare", action="store_true", help="no plants")
    ap.add_argument("--plain", action="store_true", help="only the measured heights, round between the points: what was there before")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--name", default="")
    a = ap.parse_args()
    import bpy
    import mountain_places as P

    import fresing_render
    fresing_render.register()
    from fresing_render.blender import mountain_pieces as MP
    from fresing_render.core import mountain_shape as MS
    from fresing_render.core import mountain_walls as MW
    t0 = time.time()

    def say(*w):
        with open("/proc/self/status", encoding="ascii", errors="ignore") as f:
            m = {q.split(":")[0]: int(q.split()[1]) / 1e6 for q in f if q.startswith(("VmRSS", "VmHWM"))}
        print(f"[{time.time() - t0:6.1f} s]", *w, f"({m.get('VmRSS', 0):.1f} GB now, {m.get('VmHWM', 0):.1f} most)", flush=True)
    pl = P.make(a.kind, a.seed or 1 + P.KINDS.index(a.kind), up=a.up)
    month = a.month or {"high_alps": 6.2, "fjord_wall": 6.5, "british_hills": 9.0, "desert_table": 4.0}.get(a.kind, 7.0)
    m = MS.Measured(pl.z, pl.x0, pl.y0, pl.step, pl.ice)
    shape = MS.Shape(m, a.kind, pl.lat, month, 1, sea=pl.sea, strength=0.0 if a.plain else 1.0)
    square = shape.square(window(pl, a.kind, a.view == "ice"), 2.0)
    say("shape", int(square.h.min()), int(square.h.max()), "tree", int(shape.tree), "snow", shape.snow)
    eye, aim, lens = camera(a.view, shape, square, a.cam)
    if a.view != "air":
        aim = aim - eye                                                         # (up30: as from a mast on the same spot, looking a little lower)
        eye[2] = max(float(shape.height(eye[:1], eye[1:2], 0.5)[0]), -1e9 if pl.sea is None else pl.sea + 0.8) + (1.7 if a.view != "up30" else 30.0)
        aim = eye + aim - (0.0, 0.0, 0.0 if a.view != "up30" else 5.0)
    way = (aim - eye) / np.linalg.norm(aim - eye)
    if a.fast:
        a.width, a.samples = a.width // 2, max(a.samples // 3, 8)
    half = math.atan(18.0 / lens)
    pixel = 36.0 / lens / a.width
    fine = MW.Fine(base=14.0, eyes=(tuple(eye),), per_m=pixel * (2.7 if not a.fast else 3.0), least=0.035, views=((tuple(eye), tuple(way), math.degrees(half) * 1.15),), behind=8.0)
    near = 70.0 if a.view != "air" else 0.0
    sc = bpy.context.scene
    for o in list(sc.objects):
        bpy.data.objects.remove(o)
    under = close_by = st = None
    n = 0
    if not a.plain:
        for _try in range(8):
            try:
                rock = MW.skin(shape, square, fine, near=near, bare=True, most=3_800_000)
                break
            except MS.MountainError:
                fine.per_m, fine.base = fine.per_m * 1.25, fine.base * 1.25
        if rock is not None:
            under = rock.under
            MP.mesh("rock", rock, a.kind)
            n += rock.triangles
            say("rock", rock.triangles)
        ice = MW.glacier(shape, square, 1.5)
        if ice is not None:
            under = ice.under if under is None else np.maximum(under, ice.under)
            MP.mesh("ice", ice, a.kind)
            n += ice.triangles
            say("ice", ice.triangles)
        st = MW.stones(shape, square, eyes=(tuple(eye),) if a.view != "air" else ())
        st = MW.settle(st, rock, square)
        d = np.sqrt(((st.at - eye) ** 2).sum(1))
        st = st.some(d > 0.8 * st.size + 1.2)
        MP.stones("stones", st, a.kind, near=a.view != "air")
        say("stones", len(st))
        if a.view != "air" and rock is not None:                                 # (what the plants near the eye stand on)
            from mathutils.bvhtree import BVHTree
            f = rock.f[(((rock.v[rock.f[:, 0], :2] - eye[:2]) ** 2).sum(1) < 62.0 ** 2)]
            used, f = np.unique(f, return_inverse=True)
            close_by = BVHTree.FromPolygons(rock.v[used].tolist(), f.reshape(-1, 3).tolist()) if len(used) else None
        rock = ice = None
    g = MW.ground(shape, square, under)
    if under is not None:                                                       # what lies wholly under the rock is not needed in a picture
        g.f = g.f[(under.ravel()[g.f] < 0.5).any(1)] if len(g.v) == under.size else g.f
    MP.mesh("ground", g, a.kind)
    far = MW.far(shape, square, MW.Fine(base=40.0, eyes=(tuple(eye),), per_m=pixel * 4.0, least=0.25 if not (square.rect[0] < eye[0] < square.rect[2] and square.rect[1] < eye[1] < square.rect[3]) else 3.0, views=((tuple(eye), tuple(way), math.degrees(half) * 1.15),), behind=5.0))
    MP.mesh("far", far, a.kind)
    n += g.triangles + far.triangles
    g = far = None
    say("land", n)
    if a.plain:
        for me in bpy.data.meshes:
            if me.name in ("ground", "far"):
                me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    else:
        for name in ("ground", "far", "ice"):
            me = bpy.data.meshes.get(name)
            if me:
                me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if not a.bare and not a.plain:
        say("plants", plants(bpy, sc, shape, square, square, eye, way, half, np.random.default_rng(7), a.fast, a.view in ("valley", "low", "up30"), close_by))
    if pl.sea is not None:
        me = bpy.data.meshes.new("sea")
        r = 60000.0
        me.from_pydata([(-r, -r, pl.sea), (r, -r, pl.sea), (r, r, pl.sea), (-r, r, pl.sea)], [], [(0, 1, 2, 3)])
        mat = bpy.data.materials.new("sea")
        p = mat.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (0.004, 0.018, 0.022, 1) if a.kind != "tropical" else (0.003, 0.05, 0.07, 1)
        p.inputs["Roughness"].default_value = 0.08
        nz, bu = mat.node_tree.nodes.new("ShaderNodeTexNoise"), mat.node_tree.nodes.new("ShaderNodeBump")
        ge = mat.node_tree.nodes.new("ShaderNodeNewGeometry")
        mat.node_tree.links.new(ge.outputs["Position"], nz.inputs["Vector"])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 0.35, 6.0
        bu.inputs["Distance"].default_value = 0.25
        mat.node_tree.links.new(nz.outputs[0], bu.inputs["Height"])
        mat.node_tree.links.new(bu.outputs[0], p.inputs["Normal"])
        me.materials.append(mat)
        sc.collection.objects.link(bpy.data.objects.new("sea", me))
    # ---- the plain on from the measured land's edge
    if pl.sea is None:
        edge = float(pl.z.min()) + 40.0                                        # (under all of it: else it lies over a valley as a lid)
        me = bpy.data.meshes.new("plain")
        q = 500000.0
        me.from_pydata([(-q, -q, edge - 60), (q, -q, edge - 60), (q, q, edge - 60), (-q, q, edge - 60)], [], [(0, 1, 2, 3)])
        mat = bpy.data.materials.new("plain")
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*shape.k.turf[1], 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
        me.materials.append(mat)
        sc.collection.objects.link(bpy.data.objects.new("plain", me))
    # ---- light: the physical sky and its sun
    high, beside = SUN[a.view]
    if a.kind in ("south_limestone", "tropical") and a.view != "low":
        high += 14.0 if a.kind != "tropical" else 24.0                                                            # (a gorge gets its light at noon)
    az = sun_side(shape, eye, way, half, math.radians(high), beside, pl.lat, 2.0 if a.view == "close" else 25.0, square if a.view in ("close", "valley", "slope") else None)
    sun = np.array([math.cos(az) * math.cos(math.radians(high)), math.sin(az) * math.cos(math.radians(high)), math.sin(math.radians(high))])
    w = bpy.data.worlds.new("sky")
    sc.world = w
    sky = w.node_tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(high)
    sky.sun_rotation = math.pi / 2 - az
    w.node_tree.links.new(sky.outputs[0], w.node_tree.nodes["Background"].inputs[0])
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.10
    li = bpy.data.lights.new("sun", "SUN")
    li.energy, li.angle = (4.4 if a.view != "low" else 2.4), math.radians(0.53)
    li.color = (1.0, 0.95, 0.88) if a.view != "low" else (1.0, 0.70, 0.42)
    so = bpy.data.objects.new("sun", li)
    from mathutils import Vector
    so.rotation_euler = Vector(sun).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(so)
    if a.grey:
        mat = bpy.data.materials.new("grey")
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.20, 0.20, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
        bpy.context.view_layer.material_override = mat
    else:
        os.makedirs(a.out, exist_ok=True)
        c = horizon(bpy, w, way, os.path.join(os.path.abspath(a.out), f"{a.kind}_{a.view}"))
        say("air", c.round(3))
        if a.view == "air" and "plain" in bpy.data.materials:                   # the made-up land ends in the air, not on a floor with its shadow
            t = bpy.data.materials["plain"].node_tree
            e = t.nodes.new("ShaderNodeEmission")
            e.inputs[0].default_value = (*(float(v) for v in c), 1)
            t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
        haze(bpy, tuple(float(v) for v in c), {"desert_table": 30000.0, "tropical": 27000.0, "wooded_range": 13000.0, "volcano": 32000.0, "fjord_wall": 30000.0}.get(a.kind, 28000.0) * (1.6 if a.view in ("air", "ice") else 1.0),
             tuple(float(v) for v in c * (1.0 if a.view != "low" else 1.2)), sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lens, 0.05, 900000.0
    cam.location = eye
    cam.rotation_euler = Vector(way).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    r = sc.render
    r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", a.samples, True
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.use_adaptive_sampling = 4, 2, True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.debug_use_compact_bvh, sc.cycles.debug_bvh_type = True, "DYNAMIC_BVH"      # (half the memory)
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.width, int(a.width * 9 / 16), 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = {"desert_table": 0.05, "volcano": 0.75, "south_limestone": 0.05, "fjord_wall": 0.3, "british_hills": 0.25, "tropical": 0.75}.get(a.kind, 0.4) + (0.3 if a.view == "close" and a.kind != "desert_table" else 0.0) - (0.45 if a.view == "ice" else 0.0) + ({"south_limestone": 1.3, "tropical": 1.1, "desert_table": 0.0, "volcano": 0.2}.get(a.kind, 0.7) if a.view == "low" else 0.0)
    if a.grey:
        sc.view_settings.exposure = 0.1
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    os.makedirs(a.out, exist_ok=True)
    name = a.name or f"{a.kind}_{a.view}" + ("_grey" if a.grey else "") + ("_plain" if a.plain else "")
    r.filepath = os.path.join(os.path.abspath(a.out), name + ".jpg")
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=r.filepath[:-4] + ".blend")
    import gc
    del square, shape, close_by, st, under
    gc.collect()
    say("render")
    import fcntl
    with open(os.path.join(tempfile.gettempdir(), "mountain_pictures.lock"), "w") as lock:       # several may get ready side by side, one renders
        fcntl.flock(lock, fcntl.LOCK_EX)
        bpy.ops.render.render(write_still=True)
    say("done", r.filepath, "eye", [round(float(v), 1) for v in eye])


if __name__ == "__main__":
    main()
