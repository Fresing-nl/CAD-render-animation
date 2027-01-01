"""Cable stayed bridge: slanting cables from one or two pylons hold the road directly; as a fan, a harp or between."""

import numpy as np

from .. import bridge_close as close
from .. import bridge_deck as D
from .. import bridge_members as B
from .. import bridge_plan as BP
from ..bridge_members import X, Z, rect, tube, unit
from ..bridge_plan import Number
from .row import Kind

STEEL = 450e3                    # kN/m2 the strands are pulled with
KIND = Kind("stayed", "Cable stayed bridge", "Slanting cables from one or two pylons hold the road.", 60, 1100, share=0.54, around=1.0, paint="light", order=70)
NUMBERS = [
    Number("pylons", "Pylons", lambda p: 1 if _one(p) else 2, lambda p: 1, lambda p: 2, "one up to about 190 m (guess)", "", True),
    Number("high", "Height of the pylon over the road", lambda p: p.span * (0.22 if p.v["pylons"] == 2 else 0.42), lambda p: p.span * (0.14 if p.v["pylons"] == 2 else 0.26),
           lambda p: p.span * (0.36 if p.v["pylons"] == 2 else 0.75), "0.22 of the span with two, 0.42 with one (guides: 0.20 to 0.25)"),
    Number("side", "Side span, as a share of the great one", lambda p: _side(p), lambda p: 0.25, lambda p: 1.0, "0.42 (guide)", ""),
    Number("fan", "Fan (1) or harp (0)", lambda p: 0.85 if p.seed % 4 else 0.0, lambda p: 0.0, lambda p: 1.0, "guess", ""),
    Number("step", "Distance of the cables at the road", lambda p: float(np.clip(p.span / 32, 6.0, 16.0)), lambda p: 4.0, lambda p: 30.0, "guess"),
    Number("depth", "Depth of the deck", lambda p: float(np.clip(p.span / 160, 1.7, 3.6)), lambda p: p.span / 330 + 0.5, lambda p: p.span / 50 + 1.0, "span / 160 (guides: 1/100 to 1/250)"),
    Number("lean", "How far the pylon leans back", lambda p: 0.0, lambda p: 0.0, lambda p: 32.0 if p.v["pylons"] == 1 else 0.0, "upright", "degrees"),
]


def _one(p):
    return int(p.edits.get("pylons", 1 if p.span < 190 else 2)) == 1


def _side(p):
    q = min(p.a, p.L - p.b) if not _one(p) else max(p.a, p.L - p.b)
    return float(np.clip(min(0.42 if not _one(p) else 0.5, q / p.span), 0.25, 1.0))


def room(p):
    q = max(float(p.edits.get("side", 0.40 if _one(p) else 0.36)), 0.25) * p.span
    if not _one(p):
        return (q, q)
    left = p.edits.get("pylon", "left" if p.mid <= 0.5 * p.L + 1.0 else "right") != "right"
    return (q, 0.0) if left else (0.0, q)


def span(p, need, wet):
    s = max(0.56 * p.L if wet < 60 else min(0.62 * wet, 0.56 * p.L), 0.0)
    return min(s, 0.68 * p.L) if not _one(p) else min(max(s, 0.6 * p.L), 0.7 * p.L)


def depth(p):
    return p.v["depth"] + 0.1


def _left(p):
    if "pylon" in p.edits:
        return p.edits["pylon"] != "right"
    return p.a >= p.L - p.b


def lay(p):
    q = p.v["side"] * p.span
    if p.v["pylons"] == 2:
        if p.a - q < -0.01 or p.b + q > p.L + 0.01:
            return f"Its side spans need {q:.0f} m on both sides."
        p.supports = [p.a - q, p.a, p.b, p.b + q]
    elif _left(p):
        if p.a - q < -0.01:
            return f"Its back span needs {q:.0f} m behind the pylon."
        p.supports = [p.a - q, p.a, p.b]
    else:
        if p.b + q > p.L + 0.01:
            return f"Its back span needs {q:.0f} m behind the pylon."
        p.supports = [p.a, p.b, p.b + q]
    p.supports = [min(max(x, 0.0), p.L) for x in p.supports]
    return BP.sides(p, p.supports[0], p.supports[-1])


def pylons(p):
    """[(x, the way the great span lies, its length there, the back span's)]."""
    S = p.supports
    if p.v["pylons"] == 2:
        return [(S[1], 1.0, 0.5 * p.span, S[1] - S[0]), (S[2], -1.0, 0.5 * p.span, S[3] - S[2])]
    return [(S[1], 1.0, p.span, S[1] - S[0])] if _left(p) else [(S[1], -1.0, p.span, S[2] - S[1])]


def build(w):
    p, m = w.p, w.m()
    S = p.supports
    d = p.deck
    k = D.FALL * 0.5 * d.road
    dp = p.v["depth"]
    mat = "concrete" if p.span < 320 or p.edits.get("concrete") else "steel"
    g = 0.05
    x = D.xs(w, S[0] + g, S[-1] - g, (60.0, 20.0, 12.0)[w.fine])
    D.slim_box(w, m, x, dp, mat=mat)
    doors = [q[0] for q in pylons(p)] if w.fine == 2 and 6 < p.v["high"] and p.span <= 600 else []
    D.roadway(w, m, S[0] + g, S[-1] - g, lamps=True, access=doors)
    if p.span > 600:
        for q, *_ in pylons(p):
            D.shields(w, m, q - 24.0, q + 24.0)
    for q in pylons(p):
        _pylon(w, m, *q)
    for c in (S[0], S[-1]):
        D.expansion(w, m, c, True)
        if 1.0 < c < p.L - 1.0:                            # the pier that holds the last cables down
            D.footing(w, m, c, dp, (-0.4 * d.half, 0.4 * d.half), thick=float(np.clip(p.span / 90, 1.8, 4.0)), half=0.6 * d.half)
    D.approaches(w, m, S[0] if S[0] > 1 else 0.0, S[-1] if S[-1] < p.L - 1 else p.L, end=dp)
    if p.ships is not None:
        z = float(w.z(p.mid))
        D.marks(w, m, p.mid, z - dp, z, y=d.half)
    if p.span > 180:
        D.cradle(w, m, p.mid + 0.13 * p.span, dp)
    del k


def _pylon(w, m, x, way, main, back):
    p = w.p
    d = p.deck
    s = p.span
    road = float(w.z(x))
    H = p.v["high"]
    top = road + H
    one = p.v["pylons"] == 1
    a = float(np.clip(s / 110.0, 1.0, 3.6)) * (1.25 if one else 1.0)          # half sides of a leg
    b = float(np.clip(s / 210.0, 0.7, 2.2)) * (1.15 if one else 1.0)
    shape = p.edits.get("shape") or ("A" if one else ("Y" if s > 500 else "A" if s > 280 or p.seed % 3 == 0 else "H"))
    yd = d.half + 0.6 + b
    lean = np.tan(np.radians(p.v["lean"]))
    split = road + (0.56 if shape == "Y" else 0.985) * H                       # where the legs meet
    x_at = lambda z: x - way * lean * np.maximum(np.asarray(z, float) - road, 0.0)                      # noqa: E731
    if shape == "H":
        y_at = lambda z: yd - 0.55 * b * np.clip((np.asarray(z, float) - road) / H, -1.0, 1.0)            # noqa: E731
    else:
        y_at = lambda z: np.maximum(yd * (split - np.asarray(z, float)) / (split - road), 0.0)            # noqa: E731
    wl = p.water(x)
    bot = wl + 3.6 if wl is not None else w.g(x) + 1.0
    if shape != "H" and road - bot > 6:                    # under the road the legs come together again a little
        y0 = y_at
        y_at = lambda z: np.where(np.asarray(z, float) >= road - 1.0, y0(np.maximum(z, road - 1.0)), y0(road - 1.0) - 0.22 * (road - 1.0 - np.asarray(z, float)))      # noqa: E731
        lowest = float(y_at(bot))
        if lowest < b + 1.0:
            y1 = y_at
            y_at = lambda z: np.maximum(y1(z), np.where(np.asarray(z, float) < road, b + 1.0, 0.0))        # noqa: E731
    yb = float(y_at(bot))
    D.plinth(w, m, x, yb + b + 0.6, 1.2 * a)
    mat = "bright" if p.edits.get("white", p.v["lean"] > 0) else "cast"
    n = (4, 8, 14)[w.fine]
    legs = np.unique(np.concatenate([np.linspace(bot - 0.4, road - 1.0, 4), np.linspace(road - 1.0, split if shape == "Y" else top, n)]))
    for side in (-1.0, 1.0):
        rows = []
        for z in legs:
            u = np.clip((z - bot) / (top - bot), 0, 1)
            rows.append(B.ring(float(x_at(z)), side * float(y_at(z) if shape == "H" else max(float(y_at(z)), 0.42 * b if z > road else 0.0)), z, a * (1.2 - 0.45 * u), b * (1.08 - 0.2 * u), cut=0.28 * b))
        B.loft(m, rows, mat)
        if w.fine == 2 and H > 6 and s <= 600:
            # Follow the actual inner face, including its batter and lean.
            face = np.mean(np.array(rows)[:, [7, 0] if side > 0 else [3, 4]], axis=1)
            level = road + .22 - D.FALL * .5 * d.road
            sill, head = np.array([np.interp([level, level + 2.06], legs, column) for column in face.T]).T
            up = unit(head - sill)
            normal = side * unit(np.cross(X, up))
            close.tower_door(m, sill, up, normal)
            # Bridge the gap from the opening in the parapet to the threshold.
            rail_y, wall_y = side * (d.half - .15), sill[1] + side * .06
            B.block(m, (x - .68, rail_y, level - .12), (x + .68, wall_y, level), "steel", .012)
            for e in (-1, 1):
                ends = np.array([[x + e * .64, y, level] for y in (rail_y, wall_y)])
                m.bars(ends, ends + Z * 1.1, rect(.04, .04), X, "zinc")
                for h in (.48, 1.1):
                    m.bars([ends[0] + h * Z], [ends[1] + h * Z], tube(.027), X, "zinc")
    if shape == "Y":
        z = np.linspace(split - 0.6 * b, top, 4)
        B.loft(m, [B.ring(float(x_at(q)), 0.0, q, a * 0.98, 1.55 * b, cut=0.35 * b) for q in z], mat)
    # beams: under the road, over it for an H, near the top for an A
    u = road - p.v["depth"] - 0.55
    dbeam = float(np.clip(d.half / 5.0, 1.4, 3.6))
    y = float(y_at(u)) - 0.2 * b
    B.block(m, (x - 0.75 * a, -y, u - dbeam), (x + 0.75 * a, y, u), mat, 0.1)
    B.bearings(m, x, (-0.45 * d.half, 0.45 * d.half), u, u + 0.55)
    if shape == "H":
        for f in (0.52, 0.985):
            z = road + f * H
            if z - dbeam > road + 6.0:
                q = float(y_at(z)) - 0.2 * b
                c = float(x_at(z))
                B.block(m, (c - 0.7 * a, -q, z - dbeam), (c + 0.7 * a, q, z), mat, 0.1)
    elif shape == "A" and H > 30:
        z = road + 0.62 * H
        q = float(y_at(z)) - 0.1 * b
        c = float(x_at(z))
        B.block(m, (c - 0.6 * a, -q, z - 0.7 * dbeam), (c + 0.6 * a, q, z), mat, 0.1)
    # the cables
    step = p.v["step"]
    nm = max(2, int((main - (0.5 * step if not one else 1.5 * step)) / step))
    xm = x + way * (np.arange(1, nm + 1) * step + 0.4 * step)
    if not one:
        xm = x + way * (np.arange(1, nm + 1) - 0.0) * (main - 0.45 * step) / nm
    nb = nm
    xb = x - way * np.linspace(back / nb * 1.05, back - 0.8, nb)
    keep = np.arange(nm) if w.fine else np.arange(nm)[::-1][::3]
    f = p.v["fan"]
    i = np.arange(1, nm + 1)
    zt = road + 0.955 * H
    dz = min(0.40 * H / nm, 2.2) if shape != "Y" else min((0.955 * H - (split - road) - 1.5 * b) / nm, 2.6)
    fan = zt - (nm - i) * dz
    harp = road + H * (0.12 + 0.835 * i / nm)
    if shape == "Y":
        harp = fan
    za = f * fan + (1 - f) * harp
    q_load = 5.2 * 2 * d.half * step                        # kN of deck and lorries for one pair of cables
    for side in (-1.0, 1.0):
        for xs_, sg in ((xm, way), (xb, -way)):
            for j in keep:
                xd = float(xs_[j])
                zd = float(w.z(xd)) - D.FALL * 0.5 * d.road - 0.30
                E = np.array([xd, side * (d.half + 0.16), zd])
                zz = float(za[j])
                yy = float(y_at(zz)) if shape != "Y" else 0.75 * b
                yy = max(yy, 0.45 * b)
                T = np.array([float(x_at(zz)) + sg * 0.55 * a, side * yy, zz])
                v = T - E
                long = float(np.linalg.norm(v))
                pull = 0.5 * q_load * long / max(v[2], 1.0)
                area = pull / STEEL
                r = float(np.clip(np.sqrt(area / 0.55 / np.pi), 0.075, 0.14))
                _stay(w, m, E, T, r, sg)
    if w.fine:
        for side in ((-1.0, 1.0) if shape == "H" else (0.0,)):
            c = np.array([float(x_at(top)), side * float(y_at(top)), top])
            m.bars([c], [c + Z * 2.2], tube(0.05, 8), X, "zinc")
            B.loft(m, [B.ring(c[0], c[1], top + 1.6 + h, q, q, 10) for h, q in ((0, 0.17), (0.45, 0.17), (0.6, 0.06))], "redlamp")
        if wl is not None and p.ships is not None:
            D.scale_board(w, m, x + way * (1.2 * a + 2.35), 0.0, way, wl, 3.2, way)
        B.ladder(m, x - way * 1.2 * a, yb, bot + 0.2, bot + 7.0, (-way, 0.0), cage=True)


def _stay(w, m, E, T, r, sg):
    """One cable in its true curve with what holds it at both ends: a steel tube at the road with a damper in it, a sleeve in the pylon."""
    v = T - E
    flat = np.hypot(v[0], v[1])
    n = (1, 5, 9)[w.fine]
    own = 78.5 * 0.55 * np.pi * r * r
    pull = STEEL * 0.55 * np.pi * r * r * flat / np.linalg.norm(v)
    s, z = B.hanging(0.0, 0.0, flat, v[2], 0.0, own, pull, n * 4)
    s, z = s[::4], z[::4]
    P = np.column_stack([E[0] + v[0] * s / flat, E[1] + v[1] * s / flat, E[2] + z])
    if w.fine == 0:
        m.bars([E], [T], tube(1.6 * r, 4), Z, "sheath")
        return
    # The bundle terminates inside the sealed damper. At the tower the
    # bearing plate must reach back into even a tapered, leaning leg.
    t = unit(P[1] - P[0])
    if w.fine == 1 or np.linalg.norm(v) <= 4.0:
        B.cable(m, P, r, "sheath", k=6 if w.fine == 1 else 12)
    else:
        # Keep the flared boot and jacket on one surface. Equal-radius
        # overlapping shells made a jagged dark ring in grazing light.
        boot = E + np.array([3.48, 3.64, 3.67, 3.68, 3.72, 3.92, 3.96])[:, None] * t
        tail = P[np.linalg.norm(P - E, axis=1) > 3.97]
        radii = np.r_[.94, .94, .94, 1.32, 1.32, 1., 1., np.ones(len(tail))]
        B.cable(m, np.vstack((boot, tail)), radii * r, "sheath", k=16, side=unit(np.cross(t, Z)))
    k = 8 if w.fine == 1 else 20
    m.bars([E - t * 0.5], [E + t * 3.3], tube(1.35 * r + 0.02, k), Z, "zinc", smooth=True)
    if w.fine > 1:
        m.bars([E + t * 3.3, E + t * 0.4], [E + t * 3.55, E + t * 0.62], tube(1.65 * r + 0.035, k), Z, "dark", smooth=True)
        u = unit(P[-1] - P[-2])
        m.bars([T - u * 1.0], [T + u * 0.4], tube(1.5 * r + 0.03, k), Z, "zinc", smooth=True)
        m.boxes([E - t * 0.1], X * .55, (0, .30, 0), Z * .26, "steel", .025)
        outward = np.sign(E[1]) * np.array([0., 1., 0.])
        seat = E - t * .1 + outward * .30
        m.boxes([seat], X * .51, outward * .022, Z * .23, "paint", .009)
        m.bolts([seat + outward * .022 + i * .415 * X + j * .15 * Z
                 for i in (-1, 1) for j in (-1, 1)], outward, .034, .032, "zinc")
        axis = unit(np.cross(t, Z))
        up = np.cross(t, axis)
        # Recessed strands inside the flared boot, between the seal and jacket.
        theta = np.arange(12) * np.pi / 6
        spokes = np.cos(theta[:, None]) * axis + np.sin(theta[:, None]) * up
        core = E + 3.48 * t + spokes * r
        m.bars(core, core + .24 * t, tube(.16 * r, 6), axis, "strand", smooth=True)
        flange = E + 3.29 * t
        m.bars([flange - .045 * t], [flange + .045 * t], tube(1.65 * r + .09, 24), axis, "steel")
        m.bolts(flange + .045 * t + spokes[::2] * (1.65 * r + .061), t, .018, .024, "zinc")
        m.boxes([T - sg * X * .36], X * .47, (0, .36, 0), Z * .38, "steel", .03)
        q = E + t * 3.4                                    # the damper's two struts down to the deck
        feet = q + np.array([-.4, .4])[:, None] * X
        feet[:, 1] = np.sign(E[1]) * (w.p.deck.half - .06)
        feet[:, 2] = w.z(feet[:, 0]) - .5 * D.FALL * w.p.deck.road + .22
        m.bars([q, q], feet, rect(.05, .05), X, "zinc")
        m.boxes(feet, X * .10, (0, .06, 0), Z * .018, "steel")
        m.bolts(np.vstack((feet + .07 * X, feet - .07 * X)) + Z * .018, Z, mat="zinc")
