"""Close roof fittings (1018k). Dimensions in metres, references in tasks/1018/close/REF-k.md."""
from __future__ import annotations

import math
import random

from .. import building as B, building_styles as ST
from . import looks
from .mesh import Mesh, normal as face_normal
from .shell import cells, clip, free

ZINC = ("gutter", "zinc grey")
STEEL = ("frame", "steel dark")
DARK = ("dark", "")
RUST = ("gutter", "iron #724832")
STONE = ("sill", "stone grey")
CAPS = (True, True)


def varied(b):
    """Choose the first numbered roof catalogue on a new house. Leave the input and existing recipes alone."""
    from dataclasses import replace

    if "growth" in b.more:
        # Keep the original numbered house inside the dated recipe in step with its drawing.
        from .. import building_grow

        base, options = building_grow._source(b)
        return building_grow.grow(varied(base), **options)
    return replace(b, more={**b.more, "roof_set": 1})


def enabled(b):
    return b.more.get("roof_set") == 1


def _pick(b, slot, choices, *, design=False):
    """An uninterrupted row shares a covering. A replacement fitting belongs to one address."""
    if not enabled(b):
        return None
    n = B.number_of(b)
    if design:
        n = b.made.get("design", n)
    draw = B.place_number(n, "roof/" + slot)
    for name, rate in choices:
        draw -= rate
        if draw < 0:
            return name
    return None


def covering(b, kind):
    if "looks/roof" in b.edits or "main/looks/roof" in b.edits:
        return None
    choices = {
        "tiles_flat": (("T01", 0.15), ("T02", 0.15), ("T05", 0.07)),
        "slate": (("T02", 0.15), ("T05", 0.07)),
        "tiles_barrel": (("T03", 0.15),),
        "tiles_interlock": (("T04", 0.15),),
        "tiles_concrete": (("T04", 0.15),),
        "tiles_pan": (("T04", 0.15),),
    }
    return _pick(b, "course", choices.get(kind, ()), design=True)


def trough(b):
    if "details/eaves" in b.edits:
        return None
    if ST.details(b).get("eaves") == "box_gutter":
        return _pick(b, "liner", (("G03", 0.15),), design=True)
    return _pick(b, "trough", (("G01", 0.15), ("G02", 0.15), ("G04", 0.07), ("G10", 0.05)), design=True)


def drop(b, wall):
    if "details/downpipes" in b.edits:
        return None
    return _pick(b, f"outlet/{wall}", (("P01", 0.15), ("P02", 0.15), ("P03", 0.15), ("P04", 0.07)))


def terminal(b, slot):
    if "details/chimney_top" in b.edits or b.made.get("shared_stack"):
        return None
    word = ST.details(b).get("chimney_top")
    if word == "hood":
        choices = (("C03", 0.15), ("C08", 0.07), ("D47", 0.07))
    elif word in ("pots", "tall_pots"):
        choices = (("C01", 0.15), ("C02", 0.15), ("C04", 0.12))
    else:
        choices = (("C04", 0.15), ("C05", 0.1), ("C10", 0.07), ("C03", 0.08), ("C08", 0.05), ("D47", 0.05))
    return _pick(b, slot, choices)


def brow(b, d, k):
    if d.get("form", "flat") != "flat" or any("dormer" in v for v in b.edits):
        return None
    choices = [("M01", 0.15), ("M02", 0.15), ("M04", 0.07)]
    if d["w"] >= 1.5:
        choices.append(("M03", 0.08))
    p = b.parts[0]
    if p.roof.type == "gable" and len(p.roof.dormers) == 1 and not p.roof.chimneys and d["h"] > 0.8:
        length = math.dist(*B.wall_edges(p)[d["wall"]])
        if min(d["at"], length - d["at"]) > d["w"] / 2 + 0.85:
            choices.append(("M08", 0.10))
    return _pick(b, f"dormer/{k}", choices)


def light(b):
    return _pick(b, "light", (("L01", 0.15), ("L02", 0.15), ("L04", 0.07)))


def mount(b):
    if b.parts[0].roof.chimneys and b.parts[0].roof.chimneys[0][4] >= 0.85 and not b.made.get("shared_stack"):
        return _pick(b, "mast", (("stack", 0.45),))
    return None


def choice(sh, fn, *args):
    if sh.p.id == "main" and enabled(sh.b):
        return fn(sh.b, *args)
    return None


def old(sh):
    return sh.b.care in ("old", "run down")


def outlet(sh, i):
    """Same location for the hole and the pipe. Keep the shoe and clamps clear of openings."""
    if sh.p.on or sh.p.body != "walls" or sh.det.get("downpipes") == "none" or sh.n[i] < 2.2:
        return None
    blocked = [(a - .13, b + .13) for a, b, _, _ in sh.blocked[i]]
    for x in (.14, sh.n[i] - .14, .3, sh.n[i] - .3):
        if not any(a < x < b for a, b in blocked):
            return x
    gaps = free(.18, sh.n[i] - .18, blocked)
    if not gaps:
        return None
    return gaps[0][0] if sh.house.number(f"{sh.p.id}/{i}/drain") < .65 else gaps[-1][1]


def supports(a, b, x):
    """Allow room for the drop outlet, itself clamped to the fascia."""
    for lo, hi in ([(a, b)] if x is None else [(a, x - .11), (x + .11, b)]):
        if hi <= lo:
            continue
        n = math.ceil((hi - lo) / .60)
        step = (hi - lo) / n
        # The two nearest hooks must be within 300 mm of the outlet,
        # even when the pipe is halfway along the wall.
        shift = 0 if x is None else math.copysign(max(0, .5 * step - .19), x - hi)
        for k in range(n):
            yield lo + step * (k + .5) + shift


def band(sh, i, a, b, profile, look):
    sh.sweep(i, [*profile, profile[0]], look, a, b)


# Outside section in mm, measured from the back and the invert.
_SECTIONS = {
    "G01": [(0, 90), (0, 0), (80, 0), (90, 5), (96, 17), (97, 44), (101, 57), (112, 64), (118, 74), (118, 90)],
    "G02": [(0, 90), (0, 0), (56, 0), (78, 4), (97, 17), (111, 38), (116, 60), (116, 90)],
    "G04": [(0, 90), (53, 0), (77, 0), (130, 90)],
    "G10": [(0, 90), (0, 65), (9, 32), (33, 9), (65, 0), (97, 9), (121, 32), (130, 65), (130, 90)],
}


def _formed(sh, i, E, z, left, right, look, form):
    """Fold a sheet around a real outlet. Both high ends share their mitre datum."""
    x = outlet(sh, i)
    n = sh.n[i]
    section = _SECTIONS[form]
    centre = {"G01": 45, "G02": 44}.get(form, 65)
    o = E + 0.006 + centre / 1000
    z -= 0.09
    fall = min(0.022, n / 500) if x is not None else 0
    low = z - fall
    outer = [(E + 0.006 + a / 1000, z + h / 1000) for a, h in section]

    def offset(d):
        return [(v + (o - v) * d / 0.065, h + (z + 0.09 - h) * d / 0.09) for v, h in outer]

    def at(v, h, u):
        if u is None:
            u = sh.past(i, False, v, v if left == "mitre" else left)
        elif u == n:
            u += sh.past(i, True, v, v if right == "mitre" else right)
        elif x is not None:
            h -= fall
        return sh.on(i, u, -v, h)

    inner = offset(0.003)
    # Both banks stop at the neck. Continue only the sides across its width.
    for row in (outer, inner[::-1]):
        for a, b in zip(row, row[1:]):
            spans = [(None, n)] if x is None else [(None, x - 0.032), (x + 0.032, n)]
            if x is not None and min(a[1], b[1]) > z + 0.011:
                spans.append((x - 0.032, x + 0.032))
            elif x is not None:
                # Trim the sole exactly, including where the hole crosses a fold.
                for side in (-1, 1):
                    edge = o + side * 0.032
                    if max((a[0] - edge) * side, (b[0] - edge) * side) <= 0:
                        continue
                    p, q = a, b
                    if (a[0] - edge) * (b[0] - edge) < 0:
                        cut_at = edge, a[1] + (b[1] - a[1]) * (edge - a[0]) / (b[0] - a[0])
                        p, q = (a, cut_at) if (a[0] - edge) * side > 0 else (cut_at, b)
                    sh.m.face([at(*p, x - 0.032), at(*p, x + 0.032), at(*q, x + 0.032), at(*q, x - 0.032)], look)
            for u, v in spans:
                sh.m.face([at(*a, u), at(*a, v), at(*b, v), at(*b, u)], look)
    if x is not None:
        # Return the four banks down to the socket, including the side cuts of the V.
        for sign in (-1, 1):
            u = x + sign * 0.032
            v = o + sign * 0.032
            for (p, h), (q, k) in zip(outer, outer[1:]):
                if q <= p or p > o + 0.032 or q < o - 0.032:
                    continue

                def bed(t):
                    return h + (k - h) * (t - p) / (q - p)

                a, b = max(o - 0.032, p), min(o + 0.032, q)
                if b - a > 1e-6:
                    sh.m.face([at(a, bed(a), u), at(b, bed(b), u), at(b, z - 0.034, u), at(a, z - 0.034, u)], look)
                if p <= v < q:
                    band(
                        sh,
                        i,
                        x - 0.032,
                        x + 0.032,
                        [
                            (v, bed(v) - fall),
                            (v + sign * 0.003, bed(v) - fall),
                            (v + sign * 0.003, low - 0.034),
                            (v, low - 0.034),
                        ],
                        look,
                    )
        # A formed boss bridges the rectangular hole and the pipe's socket.
        for sign in (-1, 1):
            a, b = sorted((o + sign * 0.032, o + sign * 0.046))
            band(
                sh, i, x - 0.046, x + 0.046, [(a, low - 0.035), (b, low - 0.035), (b, low - 0.024), (a, low - 0.024)], look
            )
            l, r = sorted((x + sign * 0.032, x + sign * 0.046))
            band(
                sh,
                i,
                l,
                r,
                [(o - 0.032, low - 0.035), (o + 0.032, low - 0.035), (o + 0.032, low - 0.024), (o - 0.032, low - 0.024)],
                look,
            )
    sh.tag("eaves")
    cuts = [p for p in supports(0.035, n - 0.035, x) if 1 < p < n - 1]
    joints = cuts[4::5]
    for a, b in zip([None, *(p + 0.0015 for p in joints)], [*(p - 0.0015 for p in joints), None]):
        sh.sweep(
            i,
            [
                (E - 0.023, z - 0.026),
                (E + 0.003, z - 0.026),
                (E + 0.003, z + 0.126),
                (E - 0.023, z + 0.126),
                (E - 0.023, z - 0.026),
            ],
            ("frame", "{trim}"),
            a,
            b,
            left,
            right,
        )
    sh.tag("gutter")
    drip = [
        (E - 0.005, z + 0.13),
        (E + 0.024, z + 0.10),
        (E + 0.024, z + 0.055),
        (E + 0.027, z + 0.055),
        (E + 0.027, z + 0.101),
        (E - 0.005, z + 0.134),
    ]
    sh.sweep(i, drip + drip[:1], ZINC, left=left, right=right)
    for idx in (0, -1):
        a, h = outer[idx]
        path = [at(a, h, None), *([at(a, h, x)] if x is not None else []), at(a, h, n)]
        sh.m.tube(path, 0.006, look, 8, CAPS)
    if form == "G10":
        for v, h in outer[-4:-1]:
            sh.m.tube([at(v, h, None), *([at(v, h, x)] if x is not None else []), at(v, h, n)], 0.006, look, 7, CAPS)
    for end, way in enumerate((left, right)):
        if way == "mitre":
            continue
        u = n * end + sh.past(i, end, o, way)
        band(sh, i, u - 0.006, u + 0.006, outer, look)
        band(
            sh,
            i,
            u - 0.006,
            u + 0.006,
            [(outer[0][0], z + 0.09), (outer[-1][0], z + 0.09), (outer[-1][0], z + 0.096), (outer[0][0], z + 0.096)],
            look,
        )

    def collar(u, width, metal):
        dip = 0 if x is None else fall * (u / x if u < x else (n - u) / (n - x))
        skin = [(v, h - dip) for v, h in offset(-0.006) + offset(0.001)[::-1]]
        # One quad per fold at each end, so no fan spans the open channel.
        for j in range(len(outer) - 1):
            band(sh, i, u - width, u + width, [skin[j], skin[j + 1], skin[-j - 2], skin[-j - 1]], metal)
        for v, h in outer[:: len(outer) - 1]:
            d = math.copysign(0.012, o - v)
            band(
                sh,
                i,
                u - 0.0085,
                u + 0.0085,
                [(v - d / 2, h - dip), (v + d, h - dip), (v + d, h - dip + 0.01), (v - d / 2, h - dip + 0.01)],
                metal,
            )

    for j, u in enumerate(supports(0.035, n - 0.035, x)):
        metal = RUST if old(sh) and j % 7 == 3 else look
        collar(u, 0.013, metal)
        band(
            sh,
            i,
            u - 0.015,
            u + 0.015,
            [(E, z - 0.02), (E + 0.011, z - 0.02), (E + 0.011, z + 0.08), (E, z + 0.08)],
            metal,
        )
        sh.m.tube([sh.on(i, u, -v, z + 0.046) for v in (E - 0.02, E + 0.019)], 0.005, STEEL, 6, CAPS)
        sh.m.tube([sh.on(i, u, -v, z + 0.046) for v in (E + 0.012, E + 0.021)], 0.009, STEEL, 6, CAPS)
    for u in [*joints, *([0.1] if left == "mitre" else []), *([n - 0.1] if right == "mitre" else [])]:
        if x is None or abs(x - u) > 0.09:
            collar(u, 0.045 if u in joints else 0.035, ZINC)
    return o, low


def gutter(sh, i, E, o, z, left, right, look):
    """Rolled bead, open drop, stopped or mitred ends. Work outwards from the fascia."""
    sh.tag("gutter", sh.p.id)
    form = choice(sh, trough)
    if form in _SECTIONS and sh.n[i] > 1:
        return _formed(sh, i, E, z, left, right, look, form)
    x = outlet(sh, i)
    n = 12

    def arc(r):
        return [(o - r * math.cos(j * math.pi / n), z - r * math.sin(j * math.pi / n)) for j in range(n + 1)]

    outer, inner = arc(.062), arc(.059)
    for row in (outer, inner[::-1]):
        for j, (a, b) in enumerate(zip(row, row[1:])):
            spans = [(None, None)] if x is None or not 4 <= j < 8 else [(None, x - .033), (x + .033, None)]
            for lo, hi in spans:
                sh.sweep(i, [a, b], look, lo, hi, left, right, closed=False, smooth=True)
    for end, way in enumerate((left, right)):
        edge = outer[-1 if end else 0][0]
        bead = [(edge + .006 * math.cos(j * math.pi / 4), z + .006 * math.sin(j * math.pi / 4)) for j in range(9)]
        sh.sweep(i, bead, look, left=left, right=right, smooth=True)
        if way != "mitre":
            u = end * sh.n[i] + sh.past(i, end, o, way)
            band(sh, i, u - .005 * end, u + .005 * (1 - end), arc(.064), look)
    sh.tag("eaves")
    sh.sweep(i, [(E - .023, z - .084), (E + .003, z - .084), (E + .003, z + .036), (E - .023, z + .036), (E - .023, z - .084)],
             ("frame", "{trim}"), left=left, right=right)
    sh.tag("gutter")
    # Fold the drip over the back lip. Water running under the first
    # course falls inside the trough, clear of the board.
    drip = [(E - .005, z + .04), (E + .023, z + .01), (E + .023, z - .012),
            (E + .026, z - .012), (E + .026, z + .011), (E - .005, z + .044)]
    sh.sweep(i, drip + drip[:1], ZINC, left=left, right=right)
    # Collars bridge the lengths, hooks return behind the fascia.
    a = max(.035, sh.past(i, False, o, o if left == "mitre" else left) + .04)
    b = sh.n[i] + min(-.035, sh.past(i, True, o, o if right == "mitre" else right) - .04)
    if x is not None:
        # Sediment collects along the invert up to the drop. Keep the bore open.
        if old(sh):
            for sign in (-1, 1):
                reach = min(.38, x if sign < 0 else sh.n[i] - x)
                if reach > .065:
                    lo, hi = sorted((x + sign * .036, x + sign * reach))
                    band(sh, i, lo, hi, arc(.059)[5:8] + arc(.056)[5:8][::-1], ("gutter", "iron #56473b"))
        # Split the saddle round the open neck. Neither lip closes the slot.
        for sign in (-1, 1):
            u = x + sign * .081
            band(sh, i, u - .008, u + .008, arc(.071) + arc(.061)[::-1], look)
        for lo, hi in ((0, 5), (8, 13)):
            band(sh, i, x - .078, x + .078, arc(.066)[lo:hi] + arc(.061)[lo:hi][::-1], look)
    for j in range(1, math.ceil((b - a) / 3)):
        u = a + 3 * j
        if u < b and (x is None or abs(x - u) > .13):
            band(sh, i, u - .035, u + .035, arc(.067) + arc(.061)[::-1], look)
    for j, u in enumerate(supports(a, b, x)):
        colour = RUST if old(sh) and sh.house.number(f"{sh.p.id}/{i}/hook{j}") < .18 else look
        band(sh, i, u - .013, u + .013, arc(.069) + arc(.062)[::-1], colour)
        band(sh, i, u - .015, u + .015, [(E, z - .078), (E + .009, z - .078), (E + .009, z + .02), (E, z + .02)], colour)
        for h in (.009, -.065):
            sh.m.tube([sh.on(i, u, -v, z + h) for v in (E + .008, E + .015)], .006, STEEL, 6, CAPS)


def tray(sh, i, prof, board, left, right):
    """Cut through the lining and soffit together. Turn the lining down into the socket."""
    x = outlet(sh, i)
    centre = (prof[-1][0] + prof[-2][0]) / 2
    r = 0.032
    chamfer = choice(sh, trough) == "G03"
    for a, b, look in ((prof[0], prof[1], board), (prof[-2], prof[-1], ZINC)):
        if x is None:
            sh.sweep(i, [a, b], look, left=left, right=right)
            continue
        h = a[1]
        if chamfer and look == ZINC:
            # Line the box from the two high ends down to the mouth.
            for end, way in enumerate((left, right)):
                u = x + r if end else x - r
                high = min(0.022, sh.n[i] / 500)
                q = []
                for v in (a[0], b[0]):
                    limit = sh.n[i] * end + sh.past(i, end, v, v if way == "mitre" else way)
                    q += [sh.on(i, limit, -v, h + high), sh.on(i, u, -v, h)]
                face = [q[0], q[1], q[3], q[2]]
                sh.m.face(face[::-1] if end else face, ZINC)
        else:
            sh.sweep(i, [a, b], look, u1=x - r, left=left)
            sh.sweep(i, [a, b], look, u0=x + r, right=right)
        for v in (a, b):
            p = (centre + math.copysign(r, v[0] - centre), h)
            sh.sweep(i, [a, p] if v == a else [p, b], look, x - r, x + r)
    if x is not None:
        corners = [(x - r, centre - r), (x + r, centre - r), (x + r, centre + r), (x - r, centre + r)]
        for a, b in zip(corners, corners[1:] + corners[:1]):
            sh.m.face(
                [
                    sh.on(i, u, -v, z)
                    for (u, v), z in ((a, prof[0][1]), (b, prof[0][1]), (b, prof[-1][1]), (a, prof[-1][1]))
                ],
                ZINC,
            )


def box_details(sh, c, i, E, o, z, zb):
    """Dutch timber tray with metal lining, seams and supporting blocks."""
    x = outlet(sh, i)
    c.gutter[i] = ((E + o - 0.05) / 2, zb)
    sh.tag("gutter")
    if choice(sh, trough) == "G03":
        # The chamfered liner sits on the old bed. Keep the 100 mm centre clear.
        mid = c.gutter[i][0]
        for sign in (-1, 1):
            a = mid + sign * 0.05
            side = E if sign < 0 else o - 0.05
            b = mid + sign * min(0.085, abs(side - mid))
            bed = z - 0.09

            def corner(u):
                lift = (
                    0 if x is None else min(0.022, sh.n[i] / 500) * abs(u - x) / max(0.001, x if u <= x else sh.n[i] - x)
                )
                edge = bed + lift + 0.035
                top = [(a, bed + lift), (b, edge)]
                if abs(b - side) > 0.001:
                    top.append((side, edge + 0.12 * abs(side - b)))
                return top + [(side, bed - 0.003), (a, bed - 0.003)]

            spans = [(0, sh.n[i])] if x is None else [(0, x), (x, sh.n[i])]
            for start, end in spans:
                points = [[sh.on(i, u, -v, h) for v, h in corner(u)] for u in (start, end)]
                for k in range(len(points[0])):
                    face = [points[0][k - 1], points[1][k - 1], points[1][k], points[0][k]]
                    sh.m.face(face if sign < 0 else face[::-1], ZINC)
        sh.m.tube([sh.on(i, u, -o, z) for u in (0, sh.n[i])], 0.0125, ZINC, 10, CAPS)
    for j, u in enumerate(supports(0.035, sh.n[i] - 0.035, x)):
        band(
            sh,
            i,
            u - 0.03,
            u + 0.03,
            [
                (0, zb - 0.14),
                (0.043, zb - 0.14),
                (0.062, zb - 0.119),
                (0.067, zb - 0.09),
                (0.092, zb - 0.065),
                (0.12, zb - 0.052),
                (o - 0.085, zb - 0.052),
                (o - 0.085, zb - 0.065),
                (o - 0.058, zb - 0.065),
                (o - 0.046, zb - 0.043),
                (o - 0.046, zb),
                (0, zb),
            ],
            ("frame", "{trim}"),
        )
        if j % 4 == 2:
            band(
                sh,
                i,
                u - 0.009,
                u + 0.009,
                [
                    (E, z - 0.091),
                    (o - 0.05, z - 0.091),
                    (o - 0.035, z),
                    (o - 0.04, z),
                    (o - 0.056, z - 0.082),
                    (E, z - 0.082),
                ],
                ZINC,
            )


def _hopper(m, o, z, look):
    """Fold a square throat down from the hem. All four faces continue inside."""

    def ring(w, d, h):
        return [(a * w, b * d - o, z + h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    rows = [
        ring(*p)
        for p in (
            (0.0425, 0.0425, -0.145),
            (0.0425, 0.0425, -0.126),
            (0.12, 0.0825, -0.011),
            (0.12, 0.0825, 0.005),
            (0.113, 0.0755, 0.005),
            (0.113, 0.0755, -0.008),
            (0.037, 0.037, -0.123),
            (0.037, 0.037, -0.18),
        )
    ]
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        for k in range(4):
            m.face([a[k - 1], a[k], b[k], b[k - 1]], look if j < 5 else DARK)


def _swan(o, y, high):
    """Two tangent bends of radius 130 mm and a diagonal straight between them."""
    r = 0.13
    span = abs(o - y)
    if span < 0.005:
        return [(0, -o, high), (0, -y, high - 0.12)]
    angle = min(math.pi / 4, math.acos(max(0, 1 - span / (3 * r))))
    d = math.copysign(1, o - y)
    reach = (span - 2 * r * (1 - math.cos(angle))) / math.tan(angle) + 2 * r * math.sin(angle)
    bend = [(d * r * (1 - math.cos(angle * j / 5)), r * math.sin(angle * j / 5)) for j in range(6)]
    return [(0, -o + v, high - h) for v, h in bend] + [(0, -y - v, high - reach + h) for v, h in reversed(bend)]


def _grate(m, y, trapped):
    """Removable bars around a clear throat. A trapped vertical drop replaces the open shoe."""
    centre = -y if trapped else -y - 0.115
    if trapped:
        m.lathe(
            [(0.065, 0), (0.065, 0.065), (0.072, 0.067), (0.072, 0.085), (0.054, 0.085), (0.054, 0.012)],
            STEEL,
            (0, centre),
            16,
            caps=(False, False),
        )
    else:
        m.lathe([(0.062, 0), (0.062, 0.014), (0.055, 0.014), (0.055, 0)], STEEL, (0, centre), 16, caps=(False, False))
    m.box(-0.11, 0.11, centre - 0.11, centre + 0.11, 0, 0.004, DARK)
    for sign in (-1, 1):
        a, b = sorted((sign * 0.1, sign * 0.125))
        m.box(a, b, centre - 0.125, centre + 0.125, 0, 0.021, STONE)
        m.box(-0.1, 0.1, centre + a, centre + b, 0, 0.021, STONE)
    for j in range(-4, 5):
        u = 0.021 * j
        gap = math.sqrt(max(0, 0.074**2 - max(abs(u) - 0.006, 0) ** 2)) if trapped else 0
        for a, b in ([(-0.101, -gap), (gap, 0.101)] if gap else [(-0.101, 0.101)]):
            m.box(u - 0.006, u + 0.006, centre + a, centre + b, 0.009, 0.019, STEEL)


def _shoe_lip(m, start, end, r):
    """Flare the open end to 105 by 75 in the plane normal to the shoe."""
    _, y, z = end
    length = math.hypot(0.11, 0.09)
    a, b = 0.11 / length, 0.09 / length
    for j in range(start, len(m.V)):
        u, v, w = m.V[j]
        run = (v - y) * a + (w - z) * b
        if run > 0.033:
            continue
        across = (w - z) * a - (v - y) * b
        stretch = max(0, 1 - run / 0.033)
        delta = across * (0.0375 / (1.10 * r) - 1) * stretch
        m.V[j] = u * (1 + (0.0525 / (1.10 * r) - 1) * stretch), v - b * delta, w + a * delta


def pipe(sh, i, x, o, z, look, square):
    """A local frame lets the square pipe turn with its wall. The shoe opens above the grate."""
    m = Mesh(sh.m.tag)
    form = choice(sh, drop, i)
    square = form == "P01" if form else square
    r, n = (0.054, 4) if square else (0.04, 14)
    if form:
        r = {"P01": 0.0425 * math.sqrt(2), "P02": 0.0425, "P03": 0.0475, "P04": 0.0325}[form]
    y = 0.095 if sh.det.get("corners") == "pilasters" else 0.075
    if form:
        y = max(y, 0.145 if form == "P03" else 0.085)
        if sh.det.get("corners") == "pilasters":
            y = max(y, 0.11 + 0.03 + r)
    if choice(sh, trough) in _SECTIONS and sh.n[i] > 1:
        z -= 0.037 if form == "P01" else 0.051
    high = z - (0.23 if form == "P01" else 0.16)
    bends = _swan(o, y, high) if form == "P02" else [(0, -o, high), (0, -y, high - max(0.115, abs(o - y)))]
    low = bends[-1][2]
    if low < 0.42:
        return
    if form == "P01":
        _hopper(m, o, z, look)
    else:
        m.tube([(0, -o, z + 0.019), (0, -o, z - 0.025), (0, -o, z - 0.096)], [r * 1.53, r * 1.42, r * 1.08], look, n)
        m.lathe([(0.034, z + 0.018), (0.032, z - 0.08), (0, z - 0.08)], DARK, (0, -o), 12, caps=(False, False))
    path = [(0, -o, z - (0.142 if form == "P01" else 0.09)), *bends]
    if form == "P03":
        m.tube([*path, (0, -y, 0.018)], r, look, n)
    else:
        path.extend([(0, -y, 0.183), (0, -y - 0.11, 0.093)])
        shoe = len(m.V)
        m.tube(path, r, look, n)
        m.tube([path[-1], (0, -y - 0.088, 0.111)], r * 0.88, DARK, n, caps=(False, True))
        m.tube([(0, -y - 0.085, 0.113), path[-1]], [r * 1.12, r * 1.10], look, n)
        m.tube([path[-1], (0, -y - 0.109, 0.09382)], [r * 1.10, r * 0.87], look, n)
        if form == "P02":
            _shoe_lip(m, shoe, path[-1], r)
        if form:
            m.tube([(0, -y - r, 0.22), (0, -y - r, 0.165), (0, -y - 0.128, 0.12)], 0.007, look, 6, CAPS)
    for v, h in [(o, high + 0.052), (y, low - 0.06), (y, 0.25)] + [
        (y, 0.25 + 3 * k) for k in range(1, math.ceil((low - 0.45) / 3))
    ]:
        m.tube(
            [(0, -v, h + dz) for dz in (-0.04, -0.03, 0.025, 0.032, 0.04)],
            [r, r + 0.005, r + 0.005, r + 0.009, r],
            look,
            n,
        )
    if form == "P04":
        m.V = [(x0 * 0.0575 / r, y0, z0) for x0, y0, z0 in m.V]
    count = max(1, math.ceil((low - 0.25) / 1.8))
    for j in range(count):
        h = 0.32 + (low - 0.46) * (j + 0.25) / count
        metal = RUST if old(sh) and j == 0 else STEEL
        m.box(-0.034, 0.034, -0.009, 0, h - 0.043, h + 0.043, metal)
        m.tube([(0, -0.009, h), (0, -y + (r * 0.85 if form else 0.04), h)], 0.011, metal, 8)
        start = len(m.V)
        m.tube([(0, -y, h + dz) for dz in (-0.014, -0.012, 0.012, 0.014)], [r, r + 0.005, r + 0.005, r], metal, n)
        if form == "P04":
            m.V[start:] = [(x0 * 0.0575 / r, y0, z0) for x0, y0, z0 in m.V[start:]]
        for sign in (-1, 1):
            u = (0.068 if form == "P04" else 0.054) * sign
            if form:
                m.tube([(u, -y, h), (sign * 0.082, -0.009, h)], 0.009, metal, 6, CAPS)
                m.tube([(sign * 0.082, 0.025, h), (sign * 0.082, -0.015, h)], 0.014, metal, 8, CAPS)
            m.box(u - 0.016, u + 0.016, -y - 0.005, -y + 0.005, h - 0.012, h + 0.012, metal)
            m.tube([(u, -y + 0.009, h), (u, -y - 0.012, h)], 0.007, ZINC, 6, CAPS)
    if form:
        # Bring the removable top above the 26 mm paving or loose chips.
        start = len(m.V)
        _grate(m, y, form == "P03")
        m.V[start:] = [(a, b, h + 0.03 if h > 0 else h) for a, b, h in m.V[start:]]
        sh.m.add(m, sh.on(i, x, 0, 0), sh.d[i])
        return
    m.box(-0.115, 0.115, -y - 0.23, -y, 0, 0.005, STONE)
    m.box(-0.098, 0.098, -y - 0.213, -y - 0.017, 0.005, 0.006, DARK)
    for j in range(-4, 5):
        u = 0.021 * j
        m.box(u - 0.006, u + 0.006, -y - 0.214, -y - 0.016, 0.006, 0.011, STEEL)
    sh.m.add(m, sh.on(i, x, 0, 0), sh.d[i])


# Cover widths and exposed lengths agree with the style shaders. Give each
# real tile the plain ceramic of a ridge, so the shader cannot add a second grid.
COURSES = {"tiles_flat": (.165, .10), "tiles_pan": (.20, .30), "tiles_barrel": (.23, .36),
           "tiles_concrete": (.30, .335), "tiles_interlock": (.30, .335), "slate": (.25, .21)}


def profile(kind, form=None):
    if form == "T03":
        return [(0, 0), (0.75, 0), (0.78, 0.019), (0.85, 0.031), (0.90, 0.032), (0.97, 0.019), (1, 0)]
    if form == "T04":
        # Two channels, centre spine, twin side ribs and the drainage way between.
        return [
            (0, 0.025),
            (0.03, 0.025),
            (0.04, 0.006),
            (0.093, 0.006),
            (0.103, 0.025),
            (0.133, 0.025),
            (0.18, 0),
            (0.405, 0),
            (0.50, 0.023),
            (0.59, 0),
            (0.815, 0),
            (0.94, 0.025),
            (1, 0.025),
        ]
    if kind == "tiles_pan":
        return [(0, .04), (.14, .034), (.35, .005), (.51, 0), (.67, .003), (.9, .036), (1, .04)]
    if kind == "tiles_barrel":
        return [(0, .066), (.16, .055), (.27, .031), (.33, .004), (.5, 0),
                (.67, .004), (.73, .031), (.84, .055), (1, .066)]
    if kind in ("tiles_concrete", "tiles_interlock"):
        return [(0, .026), (.08, .022), (.18, 0), (.32, 0), (.44, .024), (.5, .026),
                (.56, .024), (.68, 0), (.82, 0), (.92, .022), (1, .026)]
    return [(0, 0), (1, 0)]


def cut(poly, a, b, inset):
    """Clip to the left of the directed slope edge, measured on the slope."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    threshold = inset * math.hypot(dx, dy)
    heights = [(y - a[1]) * dx - (x - a[0]) * dy - threshold for x, y in poly]
    out = []
    for j, p in enumerate(poly):
        u, v = heights[j - 1], heights[j]
        if u * v < 0:
            t = v / (v - u)
            q = poly[j - 1]
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        if v >= 0:
            out.append(p)
    return out


def _nose(poly, cut_id, x, y, w):
    """Trim in tile coordinates, after the slope, hip and aperture cuts."""
    if cut_id == "T01":
        arc = [(w / 2 * (1 - math.cos(j * math.pi / 8)), w / 2 * (1 - math.sin(j * math.pi / 8))) for j in range(9)]
    elif cut_id == "T02":
        arc = [(0, 0.038), (0.038, 0), (w - 0.038, 0), (w, 0.038)]
    elif cut_id == "T05":
        arc = [
            (0, 0.078),
            (0.06 * w, 0.056),
            (0.21 * w, 0.038),
            (0.5 * w, 0),
            (0.79 * w, 0.038),
            (0.94 * w, 0.056),
            (w, 0.078),
        ]
    else:
        return poly
    for (u, v), (a, b) in zip(arc, arc[1:]):
        poly = cut(poly, (x + u, y + v), (x + a, y + b), 0)
    return poly


def _tile(m, at, shape, x, y, w, gauge, wave, look, thin, form=None, variant=0):
    """A sloping web. Its drop in one gauge equals its thickness at the lap."""
    shape = _nose(shape, form, x, y, w)
    # Keep within the mortar-free U interval, but sample a different part of
    # the wear texture on each unit. A clipped tile retains its original phase.
    phase = ((x * 13.715 + y * 31.71 + variant * 0.618034) % 1) * 0.52 if form else 0
    for (a, h), (b, k) in zip(wave, wave[1:]):
        l, r = x + a * w, x + b * w
        q = clip(clip(shape, 0, l, False), 0, r, True)
        if not q:
            continue
        top, bottom, uv = [], [], []
        for u, v in q:
            t = (v - y) / gauge
            lift = h + (k - h) * (u - l) / (r - l) + thin * ((3.24 if form == "T01" else 2.24) - t)
            top.append(at(u, v, lift))
            bottom.append(at(u, v, lift - thin))
            uv.append((.035 + .28 * (u - x) / w, v + phase))
        m.face(top, look, uv)
        m.face(bottom[::-1], look, uv[::-1])
        for j, (u, v) in enumerate(q):
            # Leave out the internal walls between strips of a wave.
            if abs(u - q[j - 1][0]) < 1e-7 and (a and abs(u - l) < 1e-7 or b < 1 and abs(u - r) < 1e-7):
                continue
            m.face([bottom[j - 1], bottom[j], top[j], top[j - 1]], look,
                   [uv[j - 1], uv[j], (uv[j][0], v + phase + thin), (uv[j - 1][0], uv[j - 1][1] + thin)])


def _palette(name, kind, care, form=None):
    colour = looks.hex_of(looks.choice("roof", name)[1]) or "#655e59"
    rgb = [int(colour[k:k + 2], 16) for k in (1, 3, 5)]
    # A slate roof normally has a metal ridge. These faces are individual slates.
    # Keep their slate colour on the plain non-metallic tile surface.
    surface = "tiles_flat" if form and kind == "slate" else kind

    def shade(amount):
        hex_ = "".join(f"{min(255, round(v * amount)):02x}" for v in rgb)
        return ("ridge", f"{surface} #{hex_}")
    spread = .13 if care in ("old", "run down") else .028 if care == "new" else .075
    batch = [shade(1 + i * spread / 2) for i in range(-2, 3)]
    fresh = shade(1.31)
    return batch, fresh


def _strip(op, kind, name, care, rise, gauge, variant, count, form=None):
    """Only whole tiles. Cut ends and pieces around openings stay in the house mesh."""
    if not op.close:
        return
    op.tag("tiles")
    width = _module(kind, form)[0]
    wave = profile(kind, form)
    thin = thickness(kind)
    batch, _ = _palette(name, kind, care, form)
    rng = random.Random(variant)
    run = math.sqrt(max(0, 1 - rise * rise))

    def at(x, y, h):
        return x, y * run, y * rise + h / run

    for j in range(count):
        x = j * width
        y = 0 if care == "new" else rng.uniform(-.003, .003)
        high = gauge * (2.24 if form == "T01" else 1.24)
        l, r = x + .001, x + width - .001
        shape = [(l, y), (r, y), (r, high), (l, high)]
        _tile(op.shared, at, shape, x, y, width, gauge, wave, rng.choice(batch), thin, form, variant)


PIECES = {"roof/course": _strip}


def _module(kind, form):
    return {"T01": (.17, .15), "T03": (.275, .36), "T04": (.30, .335)}.get(form, COURSES.get(kind, (.2, .3)))


def thickness(kind):
    return .007 if kind == "slate" else .011 if kind == "tiles_flat" else .014


def _whole_strip(shape, left, right, low, high):
    """For a re-entrant slope, exclude every boundary segment crossing the strip.

    Testing corners alone would bridge a notch. Clip each edge to the height
    of the course, then check the remaining horizontal span. One interior point
    is sufficient once there is no crossing.
    """
    from ..building_shape import inside

    for j, (x, y) in enumerate(shape):
        u, v = shape[j - 1]
        if max(y, v) <= low or min(y, v) >= high:
            continue
        if abs(v - y) > 1e-10:
            dx = (u - x) / (v - y)
            u += dx * (min(high, max(low, v)) - v)
            x += dx * (min(high, max(low, y)) - y)
        if max(x, u) > left and min(x, u) < right:
            return False
    return inside(((left + right) / 2, (low + high) / 2), shape)


def courses(sh, c, f, pts, uv, u, up, normal, valleys):
    """Lay in true slope coordinates. The vertical offset preserves the plan cut at each hip."""
    name = sh.house.look(sh.p, "roof")
    kind = name.split()[0]
    if kind not in COURSES or f.kind != "slope" or normal[2] < .24 or sh.p.body == "round":
        return
    form = choice(sh, covering, kind) or ("standard" if enabled(sh.b) else None)
    width, gauge = _module(kind, form)
    wave = profile(kind, form)
    lap = 2.24 if form == "T01" else 1.24
    thin = thickness(kind)
    ux, vy = uv[0]
    ax, ay, az = pts[0]
    slope = 1 / normal[2]

    def at(x, y, h):
        return (ax + (x - ux) * u[0] + (y - vy) * up[0], ay + (x - ux) * u[1] + (y - vy) * up[1],
                az + (y - vy) * up[2] + c.lift + h * slope)

    shape = list(uv)
    for j, b in enumerate(uv):
        a = uv[j - 1]
        if (pts[j - 1], pts[j]) in valleys:
            shape = cut(shape, a, b, .078)
        elif (pts[j - 1], pts[j]) in c.hips:
            shape = cut(shape, a, b, .067)
    if len(shape) < 3:
        return
    # Carry the first noses beyond the fascia into the gutter.
    if f.stage == 0 and f.edge in c.gutter_edges:
        shape = [(x, y - .035 * slope if y < 1e-5 else y) for x, y in shape]
    holes = []
    for x, y, w, d, _ in sh.p.roof.chimneys:
        corners = [(ux + (x + dx - ax) * u[0] + (y + dy - ay) * u[1],
                    vy + ((x + dx - ax) * up[0] + (y + dy - ay) * up[1]) * slope ** 2)
                   for dx in (-w / 2, w / 2) for dy in (-d / 2, d / 2)]
        xs, ys = zip(*corners)
        holes.append((min(xs) - .01, max(xs) + .01, min(ys) - .01, max(ys) + .01))
    if f.edge >= 0 and not f.stage:
        for i, x, _ in c.lights:
            if i == f.edge:
                start = c.E[i] * slope + 1.10
                holes.append((sh.run[i] + x, sh.run[i] + x + .78, start, start + 1.18))
        for d in sh.p.roof.dormers:
            if d["wall"] == f.edge:
                start = (c.E[f.edge] + .35 / c.tan[f.edge]) * slope
                mid = sh.run[f.edge] + d["at"]
                holes.append((mid - d["w"] / 2 - .028, mid + d["w"] / 2 + .028, start - .068,
                              start + (d["h"] + .065) / up[2]))
    sh.tag("tiles")
    rng = random.Random(sh.house.number(f"{sh.p.id}/course/{f.edge}/{f.stage}"))
    worn = old(sh)
    repair = 0 if sh.b.care == "new" else .008 if worn else .003
    batch, fresh = _palette(name, kind, sh.b.care, form)
    x0 = min(p[0] for p in shape)
    if f.stage == 0 and f.edge >= 0:
        c.first_tile[f.edge] = x0 - sh.run[f.edge]
    y0, last = min(p[1] for p in shape), max(p[1] for p in shape)
    count = max(1, round((last - y0) / gauge))
    gauge = (last - y0) / count
    if gauge < .03:
        return
    # A straight, unbroken run on the wall's own slope is an instance. Eight tiles
    # per piece keeps the point count down even on a school or an entire block.
    i = f.edge
    share = (i >= 0 and sh.p.taper == 1 and math.dist(sh.d[i], u[:2]) < 1e-6 and len(shape) <= 8)
    # The half-plane test rejects usable rectangles in an L-shaped corner shop.
    corner = share and form and len(sh.p.outline) > 4
    patch = worn and enabled(sh.b) and sh.house.number(f"{sh.p.id}/repair/{i}") < 1 / 6
    for j in range(count):
        y = y0 + j * gauge
        row = clip(clip(shape, 1, y - .025, False), 1, y + gauge * lap, True)
        if not row:
            continue
        left, right = min(a for a, _ in row), max(a for a, _ in row)
        start = x0 - (width / 2 if len(wave) == 2 and j % 2 else 0)
        k = math.floor((left - start) / width)
        while k < math.ceil((right - start) / width):
            x = start + k * width
            fix = patch and j in (2, 3) and 2 <= k <= 3
            if share and j and j + 1 < count and not (patch and j in (2, 3) and k <= 3):
                # A rectangle lies within a convex face if its least favourable
                # corner is on the inside of every edge. Check a corner shop's
                # re-entrant slope separately before cutting individual tiles.
                for size in ((8, 4, 2) if corner else (8, 4)):
                    end = x + size * width
                    if end > right or any(h[0] < end and h[1] > x and h[2] < y + gauge * lap and h[3] > y - .005 for h in holes):
                        continue
                    fits = all(
                        (b - a) * ((y - .005 if b > a else y + gauge * lap) - v) >= (w - v) * ((end if w > v else x) - a)
                        for (a, v), (b, w) in zip(shape, shape[1:] + shape[:1])
                    )
                    if fits or (corner and _whole_strip(shape, x, end, y - .005, y + gauge * lap)):
                        px, py, pz = at(x, y, 0)
                        a, b = sh.edges[i][0]
                        sh.house.one(
                            sh,
                            i,
                            "roof/course",
                            kind,
                            name,
                            sh.b.care,
                            round(up[2], 7),
                            round(gauge, 7),
                            rng.randrange(16),
                            size,
                            *((form,) if form else ()),
                            x=x - sh.run[i],
                            z=pz,
                            y=(a - px) * sh.out[i][0] + (b - py) * sh.out[i][1],
                            slot=sh.p.id,
                        )
                        k += size
                        break
                else:
                    size = 0
                if size:
                    continue
            k += 1
            chance = rng.random()
            slip = 0.020 if worn and chance < 0.004 else rng.uniform(-0.003, 0.003) if sh.b.care != "new" else 0
            # A double lap can expose a little of the older head and still shed water.
            reveal = fix and j == 2 and form == "T01" and gauge > 0.12
            toe = y + 0.025 if reveal else y - (0.015 if fix and j == 2 else slip)
            tile = clip(clip(clip(row, 1, toe, False), 0, x + 0.001, False), 0, x + width - 0.001, True)
            if not tile:
                continue
            cross = [h for h in holes if h[0] < x + width and h[1] > x and h[2] < y + gauge * lap and h[3] > toe]
            tone = fresh if fix or 0.004 <= chance < 0.004 + repair else rng.choice(batch)
            if reveal and not cross and min(t[0] for t in tile) < x + 0.02 and max(t[0] for t in tile) > x + width - 0.02:
                # The nib lies on the underlying half-bonded tile, clear of the joint.
                nib = x + width * 0.25
                corners = [
                    (nib - 0.012, y + 0.004),
                    (nib + 0.012, y + 0.004),
                    (nib + 0.012, y + 0.019),
                    (nib - 0.012, y + 0.019),
                ]
                lower = [at(a, b, thin * (2.24 - (b - y) / gauge) - 0.001) for a, b in corners]
                upper = [(a, b, h + 0.009 * slope) for a, b, h in lower]
                sh.m.face(upper, batch[0])
                for n in range(4):
                    sh.m.face([lower[n - 1], lower[n], upper[n], upper[n - 1]], batch[0])
            for piece in cells(tile, cross) if cross else [tile]:
                _tile(sh.m, at, piece, x, toe, width, gauge, wave, tone, thin, form)


def valley(m, a, b, side, normal):
    """Lead laps point downhill. Turn the outer edge up behind the cut tiles."""
    if a[2] > b[2]:
        a, b = b, a
    length = math.dist(a, b)

    def at(u, v, h):
        return tuple(lo + (hi - lo) * u / length + s * v + n * h for lo, hi, s, n in zip(a, b, side, normal))

    n = math.ceil(length / 1.5)
    for k in range(n):
        low, high = max(0, length * k / n - 0.15), length * (k + 1) / n
        z = 0.009 + k * 0.001
        pts = [at(low, 0, z), at(high, 0, z), at(high, 0.11, z), at(low, 0.11, z)]
        if sum(u * v for u, v in zip(face_normal(pts), normal)) < 0:
            pts.reverse()
        m.face(pts, ZINC)
        m.face([at(low, 0.11, z), at(high, 0.11, z), at(high, 0.11, z + 0.028), at(low, 0.11, z + 0.028)], ZINC)
        if k:
            m.tube([at(low, 0, z), at(low, 0.11, z)], 0.003, ZINC, 6, CAPS)
        for u in (low + 0.025, high - 0.025):
            m.tube([at(u, 0.085, z + 0.004), at(u, 0.11, z + 0.028), at(u, 0.14, z + 0.006)], 0.012, STEEL, 4, CAPS)


def end_plate(m, points, inward, look):
    """Return a half-round end 25 mm inside the rim."""
    middle = tuple(sum(axis) / len(points) for axis in zip(*points))
    a = [tuple(0.85 * v + 0.15 * c for v, c in zip(p, middle)) for p in points]
    b = [tuple(v + 0.025 * d for v, d in zip(p, inward)) for p in a]
    for outer, inner in ((points, a), (a, b)):
        for j in range(len(points)):
            m.face([outer[j - 1], outer[j], inner[j], inner[j - 1]], look)
    m.face(b, STONE)


def saddle(sh, arms, look):
    """Moulded three-way cap. Run the skirt 80 mm down each branch."""
    x, y, z = arms[0][0]
    kind = sh.house.look(sh.p, "roof").split()[0]
    h = {"tiles_barrel": 0.105, "tiles_pan": 0.084, "tiles_flat": 0.039, "slate": 0.03}.get(kind, 0.068)
    sh.m.lathe(
        [(0.147, z + h - 0.042), (0.137, z + h + 0.054), (0.08, z + h + 0.105), (0, z + h + 0.12)], look, (x, y), 12
    )
    for p, q in arms:
        length = math.dist(p, q)
        d = [(v - u) / length for u, v in zip(p, q)]
        sh.m.tube(
            [(x + d[0] * t, y + d[1] * t, z + d[2] * t + h - 0.028) for t in (0, min(0.21, length * 0.45))],
            [0.134, 0.124],
            look,
            12,
            CAPS,
        )


def ridge_spans(sh, p, q):
    """Clip the ridge centreline to the exposed runs between chimney aprons."""
    gaps = []
    for x, y, w, d, _ in sh.p.roof.chimneys:
        lo, hi = 0., 1.
        for a, b, mid, half in ((p[0], q[0], x, w / 2), (p[1], q[1], y, d / 2)):
            half += .13 if p[2] != q[2] else .045  # allow for the width of a diagonal hip
            if abs(a - b) < 1e-8:
                if abs(a - mid) > half:
                    hi = -1.
                continue
            t0, t1 = sorted(((mid - half - a) / (b - a), (mid + half - a) / (b - a)))
            lo, hi = max(lo, t0), min(hi, t1)
        if hi > lo:
            gaps.append((lo, hi))
    for a, b in free(0, 1, gaps):
        if (b - a) * math.dist(p, q) > .05:
            yield [tuple(x + t * (y - x) for x, y in zip(p, q)) for t in (a, b)]


def flashing(sh, c, corners, slot):
    """Fold into horizontal bed joints. Sample along each side so a stack straddling a ridge has two aprons."""
    sh.tag("flashing", slot)
    m = sh.m
    for a, b in zip(corners, corners[1:] + corners[:1]):
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

        def point(u, v, h):
            return a[0] + dx * u + dy * v, a[1] + dy * u - dx * v, h

        def level(u, v):
            return c.z(*point(u, v, 0)[:2])

        n = max(2, math.ceil(length / .14))
        for j in range(n):
            l, r = length * j / n, length * (j + 1) / n
            za, zb = level(l, 0), level(r, 0)
            if za is None or zb is None:
                continue
            hi = sh.eaves + .075 * math.ceil((max(za, zb) - sh.eaves + .17) / .075)
            offset = .007 + (j % 2) * .002
            first, last = l - .010, r + .010
            # Close the cut ends of each stepped return. The lead runs back
            # into the joint even where the next step finishes lower.
            for u, z, flip in ((first, za, False), (last, zb, True)):
                side = [
                    point(u, offset, z + 0.015),
                    point(u, offset, hi),
                    point(u, -0.002, hi),
                    point(u, -0.002, z + 0.015),
                ]
                m.face(side if flip else side[::-1], ZINC)
            m.face(
                [
                    point(first, offset, za + 0.015),
                    point(last, offset, zb + 0.015),
                    point(last, offset, hi),
                    point(first, offset, hi),
                ],
                ZINC,
            )
            depth = -0.025 if enabled(sh.b) else -0.015
            m.face(
                [point(first, offset, hi), point(last, offset, hi), point(last, depth, hi), point(first, depth, hi)], ZINC
            )
            if enabled(sh.b):
                m.tube([point(first, offset, hi), point(last, offset, hi)], 0.005, STONE, 4, CAPS)
                if j % 3 == 0:
                    m.tube(
                        [point(l + 0.01, depth, hi), point(l + 0.01, offset + 0.006, hi - 0.005)], 0.006, STEEL, 4, CAPS
                    )
            # Turn down over the tiles. Flare the two end pieces across the corners.
            rim = []
            for u, z in ((l, za), (r, zb)):
                v = -.13 if u == 0 else length + .13 if u == length else u
                toe = level(v, .13)
                rim.append([point(u, .003, z + .119), point(v, .13, (toe if toe is not None else z) + .088),
                            point(v, .13, (toe if toe is not None else z) - .003)])
            for k in range(2):
                m.face([rim[0][k], rim[0][k + 1], rim[1][k + 1], rim[1][k]], ZINC)


def _rim(m, bounds, z, h, lip, width, look):
    """Continuous hollow masonry, including the return into the throat."""
    x0, x1, y0, y1 = bounds
    a, b, c, d = x0 - lip, x1 + lip, y0 - lip, y1 + lip
    for x, y in ((a, x0 + width), (x1 - width, b)):
        m.box(x, y, c, d, z, z + h, look)
    for x, y in ((c, y0 + width), (y1 - width, d)):
        m.box(x0 + width, x1 - width, x, y, z, z + h, look)


def _tee(m, x, y, z):
    """Two equal bores meet on the diagonal planes z = -abs(x), without a partition."""
    for r, look in ((0.08, STEEL), (0.073, DARK)):
        for sign in (-1, 1):
            # Sweep upper and lower halves of the crossbar separately. The lower
            # seam also forms the top of the upright on this side of the centre.
            def link(a, b, c, d):
                pts = [a, b, c, d]
                if (sign < 0) != (look == DARK):
                    pts.reverse()
                m.face(pts, look, smooth=True)

            for k in range(12):
                rows = []
                for j in (k, k + 1):
                    a = math.pi * j / 12
                    u, v = r * math.sin(a), y - r * math.cos(a)
                    rows.append(
                        [
                            (x + sign * u, v, z - 0.19),
                            (x + sign * u, v, z - u),
                            (x + sign * 0.19, v, z - u),
                            (x, v, z + u),
                            (x + sign * 0.19, v, z + u),
                        ]
                    )
                p, q = rows
                link(p[0], q[0], q[1], p[1])
                link(p[1], q[1], q[2], p[2])
                link(p[3], p[4], q[4], q[3])
    for sign in (-1, 1):
        a, b = x + sign * 0.19, x + sign * 0.177
        m.tube([(b, y, z), (a, y, z)], 0.084, STEEL, 24)
        m.tube([(a, y, z), (a + sign * 0.001, y, z)], [0.084, 0.072], STEEL, 24)


def stack(sh, slot, bounds, z, form, brick):
    """Alternative stack heads. Keep the smoke passage open through the coping."""
    m = sh.m
    x0, x1, y0, y1 = bounds
    w, d = x1 - x0, y1 - y0
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    width = min(0.085, 0.2 * w, 0.2 * d)
    if form == "C04":
        for j in range(3):
            _rim(m, bounds, z + j * 0.075, 0.075, 0.028 * (j + 1), width, brick)
        _rim(m, bounds, z + 0.225, 0.05, 0.092, width, STONE)
        return
    sh.tag("pot", slot)
    if form in ("C03", "C08", "D47"):
        _rim(m, bounds, z, 0.042, 0.024, width, STONE)
        base = z + 0.042
        if form == "C03":
            for a in (x0, x1 - 0.06):
                m.box(a, a + 0.06, y0, y1, base, base + 0.18, brick)
            m.box(x0 - 0.045, x1 + 0.045, y0 - 0.045, y1 + 0.045, base + 0.18, base + 0.245, STONE)
        elif form == "C08":
            for sign in (-1, 1):
                edge = x + sign * (w / 2 + 0.055)
                tri = [
                    (edge, base + 0.18),
                    (x, base + 0.18 + 0.32 * w),
                    (x, base + 0.215 + 0.32 * w),
                    (edge, base + 0.215),
                ]
                m.slab(tri if sign < 0 else tri[::-1], y0 - 0.05, y1 + 0.05, ("ridge", "tiles_flat red"), back=True)

                def underside(u):
                    return base + 0.18 + 0.32 * w * (u - edge) / (x - edge)

                a = x0 if sign < 0 else x1 - 0.065
                pier = [(a, base), (a + 0.065, base), (a + 0.065, underside(a + 0.065)), (a, underside(a))]
                for b in (y0, y1 - 0.065):
                    m.slab(pier, b, b + 0.065, brick, back=True)
        else:
            # Two open courses and a lid. The piers stop at each bearing face.
            for j in range(2):
                start = base + 0.09 * j
                _rim(m, bounds, start, 0.035, 0.045, width, STONE)
                for a in (x0, x1 - 0.04):
                    for b in (y0, y1 - 0.04):
                        m.box(a, a + 0.04, b, b + 0.04, start + 0.035, start + 0.09, brick)
            m.box(x0 - 0.045, x1 + 0.045, y0 - 0.045, y1 + 0.045, base + 0.18, base + 0.215, STONE)
        return

    # One square bed per flue. Local rings never overhang a neighbouring opening.
    count = 1 if form in ("C05", "C10") else max(1, round(max(w, d) / 0.32))
    size = min(w, d, max(w, d) / count)
    r = min(0.095, 0.32 * size)
    for j in range(count):
        a, b = (j / count, (j + 1) / count)
        cell = (x0 + a * w, x0 + b * w, y0, y1) if w >= d else (x0, x1, y0 + a * d, y0 + b * d)
        u, v = (cell[0] + cell[1]) / 2, (cell[2] + cell[3]) / 2
        aperture = 0.475 * r
        a0, a1, b0, b1 = cell
        for l, h0 in ((a0, u - aperture), (u + aperture, a1)):
            m.box(l, h0, b0, b1, z, z + 0.065, STONE)
        for l, h0 in ((b0, v - aperture), (v + aperture, b1)):
            m.box(u - aperture, u + aperture, l, h0, z, z + 0.065, STONE)
        h = z + 0.065
        clay = ("ridge", "tiles_flat orange" if sh.house.number(f"{slot}/pot{j}") < 0.75 else "tiles_flat yellow")
        if form in ("C05", "C10"):
            rad = 0.08 if form == "C05" else 0.085
            end = h + (0.10 if form == "C05" else 0.29)
            m.lathe(
                [(0.125, h), (0.109, h + 0.028), (rad, h + 0.056), (rad, end), (rad - 0.007, end), (rad - 0.007, h)],
                STEEL,
                (u, v),
                24,
                caps=(False, False),
            )
            if form == "C05":
                _tee(m, u, v, h + 0.29)
            else:
                for side in (-1, 1):
                    m.box(u + side * rad - 0.006, u + side * rad + 0.006, v - 0.01, v + 0.01, h + 0.26, h + 0.398, STEEL)
                m.lathe([(0.13, h + 0.36), (0.13, h + 0.37), (0.015, h + 0.44)], ZINC, (u, v), 16, caps=CAPS)
            continue
        top = h + 0.42 + 0.08 * sh.house.number(f"{slot}/pot{j}")
        if form == "C02":
            half = min(0.16, 0.49 * size)
            _rim(m, (u - half, u + half, v - half, v + half), h, 0.022, 0, half - aperture, clay)
            h += 0.022
        # Mortar fillet sheds water onto the coping without closing the flue.
        m.lathe(
            [(1.5 * r, h), (1.42 * r, h + 0.009), (1.24 * r, h + 0.019), (0.99 * r, h + 0.024)],
            STONE,
            (u, v),
            16,
            caps=(False, False),
        )
        if form == "C01":
            prof = [
                (1.26 * r, h),
                (1.26 * r, h + 0.028),
                (r, h + 0.028),
                (r, top - 0.084),
                (1.22 * r, top - 0.055),
                (1.22 * r, top),
                (0.76 * r, top),
            ]
        else:
            m.lathe(
                [
                    (1.16 * r, h),
                    (1.16 * r, h + 0.028),
                    (1.33 * r, h + 0.038),
                    (1.33 * r, h + 0.057),
                    (1.09 * r, h + 0.078),
                    (1.09 * r, top - 0.095),
                    (1.18 * r, top - 0.086),
                ],
                clay,
                (u, v),
                8,
                False,
                (False, False),
            )
            prof = [
                (r, top - 0.1),
                (1.25 * r, top - 0.09),
                (1.25 * r, top - 0.074),
                (0.92 * r, top - 0.065),
                (0.92 * r, top - 0.03),
                (1.25 * r, top - 0.016),
                (1.25 * r, top),
                (0.75 * r, top),
            ]
        m.lathe(prof, clay, (u, v), 24, caps=(False, False))
        m.lathe(
            [
                (1.22 * r if form == "C01" else 1.25 * r, top - 0.007),
                (1.23 * r if form == "C01" else 1.26 * r, top + 0.001),
                (0.75 * r, top + 0.001),
            ],
            ("ridge", "tiles_flat #593c31"),
            (u, v),
            24,
            caps=(False, False),
        )
        m.lathe([prof[-1], (0.74 * r, h), (0.46 * r, h - 0.065)], DARK, (u, v), 24, caps=(False, False))


def pots(sh, slot, x0, x1, y0, y1, z, word, brick):
    """Flaunching, hollow flues and a ventilated rain cap. UK stacks keep their tall, varied pots."""
    m = sh.m
    w, d = x1 - x0, y1 - y0
    tall = word in ("pots", "tall_pots")
    if word in ("band", "tall_pots"):
        for t, lo, hi in ((.025, -.37, -.29), (.024, -.16, -.08), (.049, -.08, 0)):
            m.box(x0 - t, x1 + t, y0 - t, y1 + t, z + lo, z + hi, brick)
    m.box(x0 - .033, x1 + .033, y0 - .033, y1 + .033, z, z + .052, STONE)
    m.box(x0 - .047, x1 + .047, y0 - .047, y1 + .047, z + .052, z + .075, STONE)
    sh.tag("pot", slot)
    n = max(1, round(max(w, d) / .32))
    r = min(.105, .35 * min(w, d, max(w, d) / n))
    for j in range(n):
        seed = sh.house.number(f"{slot}/pot{j}")
        t = (j + .5) / n
        x, y = x0 + w * (t if w >= d else .5), y0 + d * (t if w < d else .5)
        g = z + .075
        top = g + (.39 + .19 * seed if tall else .19 + .06 * seed)
        clay = ("ridge", "tiles_flat orange" if seed < .75 else "tiles_flat yellow")
        m.lathe([(1.31*r, g), (1.21*r, g + .026), (r, g + .051)], STONE, (x, y), 16, caps=(False, False))
        m.lathe([(1.05*r, g + .039), (1.014*r, g + .069), (.84*r, top - .072), (1.04*r, top - .054),
                 (1.04*r, top - .038), (.96*r, top - .029), (.96*r, top - .012), (1.05*r, top),
                 (.77*r, top)], clay, (x, y), 20, caps=(False, False))
        m.lathe([(.77*r, top), (.73*r, top - .10), (0, top - .10)], DARK, (x, y), 20, caps=(False, False))
        if old(sh):
            m.lathe([(1.053*r, top - .008), (1.06*r, top + .002), (.76*r, top + .002)], STEEL, (x, y), 20, caps=(False, False))
        if j == 0 and (tall or seed > .6):
            m.lathe([(1.06*r, top - .043), (1.08*r, top - .024)], STEEL, (x, y), 20, caps=(False, False))
            for sign in (-1, 1):
                u = x + sign * .98*r
                m.box(u - .008, u + .008, y - .014, y + .014, top - .037, top + .096, STEEL)
            m.lathe([(1.31*r, top + .073), (1.31*r, top + .088), (1.15*r, top + .10),
                     (.24*r, top + .147)], STEEL, (x, y), 20, caps=CAPS)


def dormer(sh, c, i, x0, x1, y, top, front, over, slot):
    """A sill tray tucked under the frame and a turned edge on the brow."""
    sh.tag("flashing", slot)
    t = c.tan[i]
    m = sh.m
    a = sh.eaves + y * t + c.lift
    # Dress the foot of the apron to the pans. The rise above the roof
    # is vertical here, while tile relief is measured normal to the slope.
    slope = math.hypot(1, t)
    kind = sh.house.look(sh.p, "roof").split()[0]
    form = choice(sh, covering, kind)
    width = _module(kind, form)[0]
    wave = profile(kind, form)
    crest = (max(h for _, h in wave) + .052) * slope
    f = y - .155
    left, right = x0 - .09, x1 + .09
    rows = []
    origin = c.first_tile.get(i, 0)
    for j in range(math.floor((left - origin) / width), math.ceil((right - origin) / width)):
        for u, h in wave[:-1]:
            x = origin + (j + u) * width
            if left < x < right:
                rows.append((x, h))
    lip = []
    for x, h in [(left, wave[0][1]), *rows, (right, wave[-1][1])]:
        z = a - .155 * t + (h + .048) * slope
        lip.append([sh.on(i, x, f, z - .04 * slope), sh.on(i, x, f, z),
                    sh.on(i, x, y - .045, a - .045 * t + crest), sh.on(i, x, y, a + crest)])
    for p, q in zip(lip, lip[1:]):
        for k in range(3):
            m.face([p[k], q[k], q[k+1], p[k+1]], ZINC)
    # Fold the lead into the sill, including the two outside corners.
    m.face([sh.on(i, x, v, h) for x, v, h in ((left, y, a + crest), (right, y, a + crest),
            (right, y + .009, a + crest + .024), (left, y + .009, a + crest + .024))], ZINC)
    for x, sign in ((x0, -1), (x1, 1)):
        far = max(y + .01, y + (top - a - .04) / t)
        strip = [(x, crest + .024), (x + .012 * sign, crest + .024), (x + .012 * sign, crest),
                 (x + .09 * sign, crest), (x + .09 * sign, .003)]
        for p, q in zip(strip, strip[1:]):
            pts = [sh.on(i, u, v, a + (v - y) * t + h) for (u, h), v in ((p, y), (q, y), (q, far), (p, far))]
            m.face(pts if sign > 0 else pts[::-1], ZINC)
    for p, q in zip(over, over[1:]):
        path = [sh.on(i, x, front, h) for x, h in (p, q)]
        m.tube(path, .015, ZINC, 8, CAPS)


def roof_lights(sh, c, seed):
    """Use the same bays as life.on_slope, keeping the side channels clear of a hip."""
    from .life import _best_slope, _spot, _taken
    for f in _best_slope(sh, c, seed):
        i = f.edge
        positions = []
        for j in range(1, 6):
            x = sh.n[i] * ((j * .37 + seed) % 1)
            if x < .5 or x + .78 > sh.n[i] - .5 or _taken(sh, i, x, x + .78):
                continue
            if any(
                d["wall"] == i
                and x < d["at"] + d["w"] / 2 + 0.85
                and x + 0.78 > d["at"] - d["w"] / 2 - 0.85
                and choice(sh, brow, d, k) == "M08"
                for k, d in enumerate(sh.p.roof.dormers)
            ):
                continue
            if _spot(sh, c, i, x - .09, x + .87, .96, 2.42) and all(abs(x - p) > .98 for p in positions):
                positions.append(x)
            if len(positions) > int(seed * 10) % 2:
                break
        if positions:
            return [(i, x, seed) for x in positions]
    return []


def roof_light(sh, c, i, x, seed):
    """Kerb, glazing recess, side channels and roller shutter, in the frame of the roof."""
    from .life import _spot

    sh.tag("roof window", f"{sh.p.id}/roof window")
    m = sh.m

    def panel(a, b, low, high, z, t, look):
        base, lid = [_spot(sh, c, i, x + a, x + b, 1.10 + low, 1.10 + high, h) for h in (z, z + t)]
        if base and lid:
            m.face(lid, look)
            m.face(base[::-1], look)
            for k in range(4):
                m.face([base[k - 1], base[k], lid[k], lid[k - 1]], look)

    # Head and side flanges slip under the adjacent courses.
    panel(-0.085, 0.865, 0, 1.26, 0.005, 0.006, ZINC)
    for a in (-0.03, 0.78):
        panel(a, a + 0.03, -0.018, 1.184, 0.011, 0.062, ZINC)
    panel(-0.055, 0.835, -0.14, 0.01, 0.069, 0.006, ZINC)
    panel(-0.055, 0.835, -0.143, -0.14, 0.008, 0.067, ZINC)
    form = choice(sh, light)
    if enabled(sh.b):
        # Lap each individual soaker over the next one down the slope.
        kind = sh.house.look(sh.p, "roof").split()[0]
        gauge = _module(kind, choice(sh, covering, kind))[1]
        for j in range(math.ceil(1.18 / gauge)):
            start = j * gauge
            stop = min(1.26, start + gauge + 0.04)
            for a, b in ((-0.10, 0), (0.78, 0.88)):
                panel(a, b, start, stop, 0.002 + 0.001 * (j % 2), 0.002, ZINC)
                edge = -0.006 if a < 0 else 0.78
                panel(edge, edge + 0.006, start, stop, 0.015, 0.075, ZINC)
    if form:
        # Keep the existing opening. The twin has two separate rebates and a 110 mm lined channel.
        if form == "L02":
            panel(0.335, 0.445, 0, 1.18, 0.018, 0.02, ZINC)
            for a in (0.335, 0.435):
                panel(a, a + 0.01, 0, 1.18, 0.038, 0.079, ZINC)
        spans = ((0, 0.335), (0.445, 0.78)) if form == "L02" else ((0, 0.78),)
        for a, b in spans:
            panel(a, b, 0, 1.18, -0.005, 0.106, STEEL)
            for l, r in ((a, a + 0.041), (b - 0.041, b)):
                panel(l, r, 0, 1.18, 0.101, 0.025, ZINC)
            for h in (0, 1.135):
                panel(a + 0.041, b - 0.041, h, h + 0.045, 0.101, 0.025, ZINC)
            q = _spot(sh, c, i, x + a + 0.041, x + b - 0.041, 1.145, 2.235, 0.108)
            if q:
                width = b - a - 0.082
                uv = [(0, 0), (width, 0), (width, 1.09), (0, 1.09)]
                m.face(q, ("glass", sh.house.use), uv, pane=uv, window=(width, 1.09, seed))
            if form == "L01":
                panel(0.374, 0.406, 0.045, 1.135, 0.108, 0.018, STEEL)
            if form == "L04":
                for u in (0.247, 0.507):
                    panel(u, u + 0.026, 0.045, 1.135, 0.108, 0.021, STEEL)
                panel(0.041, 0.739, 0.577, 0.603, 0.108, 0.018, STEEL)
        return
    panel(0, 0.78, 0, 1.18, -0.005, 0.103, STEEL)
    panel(0.048, 0.732, 0.048, 1.132, 0.098, 0.011, DARK)
    q = _spot(sh, c, i, x + 0.07, x + 0.71, 1.17, 2.21, 0.113)
    uv = [(0, 0), (0.64, 0), (0.64, 1.04), (0, 1.04)]
    if q:
        m.face(q, ("glass", sh.house.use), uv, pane=uv, window=(0.64, 1.04, seed))
    for a in (0, 0.715):
        panel(a, a + 0.065, 0.002, 1.178, 0.098, 0.049, STEEL)
        panel(a + 0.014, a + 0.051, 0.012, 1.17, 0.147, 0.009, ZINC)
    for h in (0, 1.115):
        panel(0.065, 0.715, h, h + 0.065, 0.098, 0.045, STEEL)
    panel(-0.012, 0.792, 1.104, 1.243, 0.145, 0.092, STEEL)
    panel(-0.014, 0.794, 1.093, 1.246, 0.229, 0.013, ZINC)
    amount = sh.house.number(f"{sh.p.id}/blind/{i}/{x:.2f}")
    for j in range(int(18 * amount**2) + 5):
        h = 1.104 - (j + 1) * 0.043
        panel(0.064, 0.716, h, h + 0.041, 0.133, 0.010, ZINC)


def guard(sh, c, i):
    """Two rails on hooked feet. Only use slopes with space above the eaves."""
    from .life import _spot
    a, b = .75, sh.n[i] - .75
    if b - a < 1 or not _spot(sh, c, i, a, b, .34, .54):
        return
    sh.tag("rail", sh.p.id)
    t = c.tan[i]
    s = math.hypot(1, t)

    def at(x, u, h):
        return sh.on(i, x, (u - t * h) / s, sh.eaves + c.lift + (u * t + h) / s)
    for h in (.145, .245):
        sh.m.tube([at(x, .41, h) for x in (a, b)], .014, STEEL, 10, CAPS)
    n = math.ceil((b - a) / .8)
    for j in range(n + 1):
        x = a + .055 + (b - a - .11) * j / n
        sh.m.tube([at(x, .51, .0), at(x, .51, .092), at(x, .41, .113), at(x, .41, .258)], .019, STEEL, 4, CAPS)


def aerial(sh, c, seed):
    """A boot sealed to the ridge, coax from the feed box to a gland with a drip loop."""
    from .. import building_shape as S

    top = max((q for f in c.faces for q in f.points), key=lambda q: q[2])
    far = max((q for f in c.faces for q in f.points if q[2] > top[2] - 0.01), key=lambda q: math.dist(q, top))
    dx, dy = far[0] - top[0], far[1] - top[1]
    for k in (0.3 + 0.4 * seed, 0.5, 0.25, 0.75, 0.1, 0.9):
        x, y = top[0] + dx * k, top[1] + dy * k
        if S.inside_shape((x, y), sh.p.outline, sh.p.yards) and not any(
            abs(x - a) < w / 2 + 0.3 and abs(y - b) < d / 2 + 0.3 for a, b, w, d, _ in sh.p.roof.chimneys
        ):
            break
    else:
        return
    z = c.z(x, y)
    if z is None:
        return
    stack_mount = choice(sh, mount)
    if stack_mount:
        a, b, w, d, rise = sh.p.roof.chimneys[0]
        x, y, z = a, b - d / 2 - 0.14, c.top + c.lift + rise - 0.68
        dx, dy = 1.0, 0.0
    sh.tag("antenna", f"{sh.p.id}/antenna")
    m = Mesh(sh.m.tag)
    if stack_mount:
        for h in (0.06, 0.51):
            m.box(-0.021, 0.021, 0.015, 0.145, h - 0.016, h + 0.016, STEEL)
            m.lathe([(0.025, h - 0.018), (0.025, h + 0.018)], ZINC, n=10, caps=CAPS)
            path = [
                (u, v, h)
                for u, v in ((-w / 2, 0.14), (w / 2, 0.14), (w / 2, 0.14 + d), (-w / 2, 0.14 + d), (-w / 2, 0.14))
            ]
            for p, q in zip(path, path[1:]):
                m.tube([p, q], 0.016, STEEL, 4, CAPS)
    else:
        m.lathe([(0.088, -0.026), (0.083, 0.158), (0.05, 0.18), (0.028, 0.22)], ZINC, n=14)
    m.lathe([(0.018, 0 if stack_mount else 0.22), (0.018, 1.59), (0.014, 1.6)], ZINC, n=12)
    m.tube([(-0.46, 0, 1.5), (0.46, 0, 1.5)], 0.012, ZINC, 8, CAPS)
    for j in range(8):
        u, half = -0.42 + j * 0.12, 0.26 - 0.012 * j
        m.box(u - 0.012, u + 0.012, -0.022, 0.022, 1.493, 1.523, STEEL)
        m.tube([(u, -half, 1.523), (u, half, 1.523)], 0.005, ZINC, 6, CAPS)
    m.box(-0.11, -0.02, -0.036, 0.036, 1.434, 1.50, STEEL)
    m.tube(
        [
            (-0.08, 0, 1.44),
            (-0.078, 0, 1.385),
            (-0.021, 0, 1.31),
            (-0.031, 0, 0.92),
            (-0.021, 0, 0.68),
            (-0.021, 0, 0.33),
            (-0.052, 0, 0.256),
            (-0.084, 0, 0.235),
            (-0.103, 0, 0.257),
            (-0.108, 0, 0.29),
            (-0.12, 0, 0.28),
            (-0.12, 0, 0.09),
        ],
        0.005,
        DARK,
        6,
    )
    for h in (0.33, 0.68, 1.31):
        m.lathe([(0.026, h), (0.026, h + 0.011)], STEEL, n=10, caps=CAPS)
    if stack_mount:
        m.tube([(-0.12, 0, 0.09), (-0.12, 0.025, 0.045), (-0.12, 0.066, 0.055), (-0.12, 0.15, 0.13)], 0.0035, DARK, 6)
        m.tube([(-0.12, 0.116, 0.13), (-0.12, 0.15, 0.13)], 0.022, STEEL, 10, CAPS)
    else:
        m.lathe([(0.022, 0.01), (0.02, 0.167), (0.009, 0.18)], STEEL, (-0.12, 0), 10)
    r = math.hypot(dx, dy)
    sh.m.add(m, (x, y, z), (dx / r, dy / r) if r > 0.1 else (1, 0))


def fittings(sh, c):
    """Handle only roof items in this drawing's work list. Other wall and plot items remain with life."""
    from . import life
    remaining = []
    for t in sh.house.things.get(sh.p.id, ()):
        if t.what == "roof window":
            for light in c.lights:
                roof_light(sh, c, *light)
        elif t.what == "antenna":
            aerial(sh, c, t.number)
        elif t.what == "solar":
            # Lift the existing array clear of the crowns and support each panel at four corners.
            from copy import copy
            stand = copy(c)
            stand.lift += .117
            start, face = len(sh.m.V), len(sh.m.N)
            life.on_slope(sh, stand, t)
            for k in range(face, len(sh.m.N)):
                end = start + sh.m.N[k]
                if sh.m.looks[sh.m.look[k]] == ("panel", "solar"):
                    for x, y, z in sh.m.V[start:end]:
                        sh.m.tube([(x, y, z - .19), (x, y, z - .017)], .016, STEEL, 6, CAPS)
                start = end
        else:
            remaining.append(t)
    sh.house.things[sh.p.id] = remaining
    if not sh.house.owns("snow_guard") and sh.house.number(f"{sh.p.id}/snow") < .23 and sh.p.body == "walls" and not sh.p.roof.dormers:
        for i in c.gutter_edges:
            if .56 <= c.tan[i] <= 1.4:
                guard(sh, c, i)
