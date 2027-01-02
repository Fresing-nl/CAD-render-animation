"""What runs along a building (task 1018c): eaves with gutters, cornices and rafters, down pipes, plinth, bands, corners, the ground
storey's dress, the frame of a concrete or a timber-framed front."""

from __future__ import annotations

import math

from .. import building_shape as S
from . import WHAT, find, roof_parts as RP
from .shell import free

TRIM = ("trim", "{trim}")
GUTTER = ("gutter", "{gutter}")
BOARD = ("frame", "{gutter}")
BEAM = ("beam", "{beam}")
LEAD = ("gutter", "zinc grey")


# ----------------------------------------------------------------------------------------------------------------------
# eaves
# ----------------------------------------------------------------------------------------------------------------------

def eaves(sh, c) -> None:
    """The edge under every slope, and its gutter."""
    word = sh.det.get("eaves", "gutter")
    mine = {i for i in c.tan if sh.role[i] not in ("party", "joint") and c.E[i] > 0 and sh.p.body != "round"}
    if sh.p.body == "round" or sh.p.roof.type == "spire" or sh.p.taper != 1.0:      # a mill's cap has no gutter
        return
    fn = find("eaves", word, sh.house.said)
    if fn is None:
        return
    for i in sorted(mine):
        if sh.p.id == "main" and sh.house.owns("gutter", i):
            continue
        sh.tag("gutter", sh.p.id)
        left = "mitre" if sh.prev[i] in mine else c.E[sh.prev[i]]
        right = "mitre" if sh.next[i] in mine else c.E[sh.next[i]]
        ze = sh.eaves - c.E[i] * c.tan[i]
        fn(sh, c, i, c.E[i], ze, left, right)


def flat_edge(sh, c) -> None:
    """A flat roof with a cornice or a gutter board under its edge."""
    word = sh.det.get("eaves", "gutter")
    if word not in ("cornice", "brackets", "box_gutter") or sh.p.body != "walls" or not sh.near:
        return
    par = sh.p.roof.parapet
    for i in range(len(sh.edges)):
        if sh.role[i] in ("party", "joint", "yard"):
            continue
        sh.tag("eaves", sh.p.id)
        lr = [sh.goes_on(i, e) for e in (False, True)]
        o = max(c.E[i] - .02, .22 if word != "box_gutter" else .18) if par <= .05 else .2
        z = sh.eaves + (par - .12 if par > .05 else -c.drop + .035 if hasattr(c, "drop") else 0.0)
        if par <= .05 and c.E[i] >= .1:
            o = c.E[i] * .8
        _moulding(sh, i, o, z, min(.4, float(sh.det.get("cornice_h", .4))), *lr)


def _moulding(sh, i, o, zt, h, left, right, look=TRIM) -> None:
    if sh.full:
        prof = [(0.0, zt - h), (.04, zt - h), (.04, zt - .72 * h), (.09, zt - .66 * h), (.09, zt - .46 * h), (.5 * o + .03, zt - .34 * h), (.86 * o, zt - .18 * h),
                (o, zt - .15 * h), (o, zt), (0.0, zt)]
    else:
        prof = [(0.0, zt - h), (.06, zt - h), (.08, zt - .46 * h), (o, zt - .16 * h), (o, zt), (0.0, zt)]
    prof = [p for k, p in enumerate(prof) if k == 0 or p[0] >= prof[k - 1][0] - 1e-9 or p[1] >= zt - 1e-9]
    sh.sweep(i, prof, look, left=left, right=right)


def _ends(sh, i, prof, left, right, look) -> None:
    """The two ends of an open profile that does not go on round the corner."""
    prof = [q for k, q in enumerate(prof) if k == 0 or math.dist(q, prof[k - 1]) > 1e-6]
    lo, hi = min(q[1] for q in prof if q[0] < 1e-6), max(q[1] for q in prof if q[0] < 1e-6)
    for end, way in ((False, left), (True, right)):
        if way == "mitre":
            continue
        x = sh.past(i, end, 0.0, way)
        f = [sh.on(i, x, -e, z, end) for e, z in prof]
        sh.m.face(f[::-1] if end else f, look)
        if abs(x) > .002:                                                # it stands out past the wall: its back
            q = [sh.on(i, 0, 0, lo, end), sh.on(i, x, 0, lo, end), sh.on(i, x, 0, hi, end), sh.on(i, 0, 0, hi, end)]
            sh.m.face(q[::-1] if end else q, look)


def e_gutter(sh, c, i, E, ze, left, right, look=GUTTER) -> None:
    """A half-round gutter on its brackets."""
    z = ze + c.lift - .045
    r = .062
    o = E + r + .006
    if sh.near:
        c.gutter[i] = (o, z - r)
    if not sh.near:
        return
    if sh.close:
        c.gutter[i] = RP.gutter(sh, i, E, o, z, left, right, look) or c.gutter[i]
        return
    if sh.full:
        n = 6
        skin = [(o - r * math.cos(math.pi * k / n), z - r * math.sin(math.pi * k / n)) for k in range(n + 1)]
        inn = [(o + (r - .006) * math.cos(math.pi * k / n), z - (r - .006) * math.sin(math.pi * k / n)) for k in range(n + 1)]
        sh.sweep(i, skin + inn + [skin[0]], look, left=left, right=right, smooth=True)
        L = sh.n[i]
        k = max(2, round(L / .8))
        sh.tag("gutter", sh.p.id)
        for j in range(k):
            x = L * (j + .5) / k
            ring = [(o - (r + .004) * math.cos(math.pi * q / 5), z - (r + .004) * math.sin(math.pi * q / 5)) for q in range(6)]
            pts = [(E - .001, z + .01), *ring]
            for (e0, z0), (e1, z1) in zip(pts, pts[1:]):
                sh.m.face([sh.on(i, x - .012, -e0, z0), sh.on(i, x + .012, -e0, z0), sh.on(i, x + .012, -e1, z1), sh.on(i, x - .012, -e1, z1)], look)
    else:
        sh.sweep(i, [(E, z), (E + .02, z - r), (E + .1, z - r), (E + .125, z), (E, z)], look, left=left, right=right)


def _far(sh, i, o, E, zb, zt, left, right, look) -> None:
    """The board under the eaves as it is seen from far away, while there are triangles for it."""
    if sh.house.thin < 2:
        sh.tag("eaves", sh.p.id)
        prof = [(0.0, zb), (o, zb), (o, zt), (E, zt)]
        sh.sweep(i, prof, look, left=left, right=right, closed=False)
        _ends(sh, i, [*prof, (0.0, zt)], left, right, look)


def e_box(sh, c, i, E, ze, left, right) -> None:
    """The wide box gutter on boards that a Dutch house of the thirties has."""
    o = max(sh.p.roof.overhang, E + .16)
    if sh.role[i] == "yard":
        o = min(o, .45)
    zt = ze + c.lift - .015
    h = .2
    zb = zt - h
    c.gutter[i] = (o * .5, zb)
    if not sh.near:
        _far(sh, i, o, E, zb, zt, left, right, BOARD)
        return
    if left != "mitre" and left > 0:
        left = max(left, .04)
    if sh.full:
        prof = [(0.0, zb), (o - .03, zb), (o - .03, zb + .05), (o - .012, zb + .065), (o - .012, zt - .05), (o, zt - .035), (o, zt), (o - .035, zt), (o - .05, zt - .09), (E, zt - .09)]
        sh.tag("eaves", sh.p.id)
        if sh.close:
            RP.tray(sh, i, prof, BOARD, left, right)
        sh.sweep(i, prof[1:7] if sh.close else prof[:7], BOARD, left=left, right=right, closed=False)
        sh.sweep(i, prof[6:-1] if sh.close else prof[6:], LEAD, left=left, right=right, closed=False)
    else:
        prof = [(0.0, zb), (o - .012, zb), (o - .012, zt - .045), (o, zt - .035), (o, zt), (E, zt)]
        sh.tag("eaves", sh.p.id)
        sh.sweep(i, prof[:5], BOARD, left=left, right=right, closed=False)
        sh.sweep(i, prof[4:], LEAD, left=left, right=right, closed=False)
    _ends(sh, i, [*prof, (0.0, zt - .09 if sh.full else zt)], left, right, BOARD)
    if sh.close:
        RP.box_details(sh, c, i, E, o, zt, zb)


def e_cornice(sh, c, i, E, ze, left, right) -> None:
    """A moulded cornice, the gutter in front of it."""
    h = float(sh.det.get("cornice_h", .4))
    o = min(max(sh.p.roof.overhang * .8, E + .1), .45)
    if abs(o - E) < .002:
        o += .008
    zt = ze + c.lift - .02
    c.gutter[i] = (o * .5, zt - h * .5)
    if not sh.near:
        _far(sh, i, o, E, zt - h, zt, left, right, TRIM)
        return
    # Stop the return just behind the verge board at a gable end.
    l2, r2 = [end if end == "mitre" else min(end-.01, .06) for end in (left, right)]
    sh.tag("eaves", sh.p.id)
    _moulding(sh, i, o, zt, h, l2, r2)
    if sh.close:
        e_gutter(sh, c, i, o, zt - c.lift, l2, r2)


def e_brackets(sh, c, i, E, ze, left, right) -> None:
    """A boarded underside on brackets."""
    if not sh.near:
        e_gutter(sh, c, i, E, ze, left, right)
        return
    sh.tag("eaves", sh.p.id)
    e = max(E - .02, .05)
    sh.sweep(i, [(0.0, ze - .04), (e, ze - .04), (e, ze - .004)], TRIM, left=left, right=right, closed=False)
    _ends(sh, i, [(0.0, ze - .04), (e, ze - .04), (e, ze - .004), (0.0, sh.eaves - .002)], left, right, TRIM)
    sh.sweep(i, [(0.0, ze - .34), (.03, ze - .34), (.03, ze - .04), (0.0, ze - .04)], TRIM, left="mitre" if left == "mitre" else 0.0, right="mitre" if right == "mitre" else 0.0)
    L = sh.n[i]
    k = max(2, round(L / (.75 if sh.full else 1.5)))
    for j in range(k):
        x = L * (j + .5) / k
        w = .05
        q = [(0.0, ze - .30), (.05, ze - .30), (.09, ze - .20), (e * .55, ze - .13), (e * .86, ze - .11), (e * .86, ze - .04), (0.0, ze - .04)]
        q = [p for n, p in enumerate(q) if n == 0 or math.dist(p, q[n - 1]) > 1e-6]
        sh.m.face([sh.on(i, x - w, -a, z) for a, z in q], TRIM)
        sh.m.face([sh.on(i, x + w, -a, z) for a, z in reversed(q)], TRIM)
        for a, b in zip(q[:-2], q[1:-1]):
            sh.m.face([sh.on(i, x - w, -a[0], a[1]), sh.on(i, x + w, -a[0], a[1]), sh.on(i, x + w, -b[0], b[1]), sh.on(i, x - w, -b[0], b[1])], TRIM)
    sh.tag("gutter", sh.p.id)
    e_gutter(sh, c, i, E, ze, left, right)


def e_rafters(sh, c, i, E, ze, left, right) -> None:
    """The rafters' ends show under the tiles."""
    e_gutter(sh, c, i, E, ze, left, right)
    if not sh.near or E < .12:
        return
    sh.tag("eaves", sh.p.id)
    t = c.tan[i]
    L = sh.n[i]
    k = max(2, round(L / (.5 if sh.full else .9)))
    w, h = (.045, .12)
    e = E - .05
    for j in range(k):
        x = L * (j + .5) / k
        a = [sh.on(i, x + s, 0.0, sh.eaves - h) for s in (-w, w)]
        b = [sh.on(i, x + s, -e, sh.eaves - e * t - h) for s in (-w, w)]
        A = [sh.on(i, x + s, 0.0, sh.eaves) for s in (-w, w)]
        C = [sh.on(i, x + s, -e, sh.eaves - e * t) for s in (-w, w)]
        look = ("beam", "timber brown")
        sh.m.face([a[0], a[1], b[1], b[0]], look)
        sh.m.face([b[0], b[1], C[1], C[0]], look)
        sh.m.face([a[0], b[0], C[0], A[0]], look)
        sh.m.face([b[1], a[1], A[1], C[1]], look)


def eaves_course(sh, c, i) -> None:
    """The lowest row of real tiles, with its waves: a straight edge gives a drawn roof away."""
    from .roofs import WAVES
    look = sh.house.look(sh.p, "roof")
    w = WAVES.get(look.split()[0])
    if sh.close or not w or not sh.full or c.E[i] <= 0:
        return
    E, t = c.E[i], c.tan[i]
    n0 = sh.past(i, False, E, c.E[sh.prev[i]])
    n1 = sh.n[i] + sh.past(i, True, E, c.E[sh.next[i]])
    hip0, hip1 = sh.prev[i] in c.tan and sh.role[sh.prev[i]] != "joint", sh.next[i] in c.tan and sh.role[sh.next[i]] != "joint"
    k = max(1, round((n1 - n0) / w))
    p = (n1 - n0) / k
    s = math.hypot(1, t)
    barrel = look.startswith("tiles_barrel")
    wave = [(0.0, .045), (.18, .036), (.34, .012), (.5, .006), (.72, .006), (.86, .022), (1.0, .045)] if not barrel else \
        [(0.0, .066), (.14, .055), (.27, .02), (.36, .008), (.64, .008), (.73, .02), (.86, .055), (1.0, .066)]
    pts = [(n0 + p * (j + u), v) for j in range(k) for u, v in wave[:-1]] + [(n1, wave[-1][1])]
    z = sh.eaves - E * t + c.lift
    d = .28 / s                                                              # one tile up the slope, level
    out = E + .035
    sh.tag("tiles", sh.p.id)

    lo = z + (E - out) * t - .012

    def row(x, v, back):
        e = out - (d if back else 0.0)
        zz = z + (E - e) * t
        return sh.on(i, x, -e + v * t / s * 0 + 0.0, zz + (v + (0.006 if not back else -.004)) * s * (1.0 if not back else .55))
    drawn = []
    for (x0, v0), (x1, v1) in zip(pts, pts[1:]):
        if (hip0 and x0 < n0 + d * 1.0) or (hip1 and x1 > n1 - d * 1.0):
            continue
        a, b, C, A = row(x0, v0, False), row(x1, v1, False), row(x1, v1, True), row(x0, v0, True)
        r = sh.run[i]
        sh.m.face([a, b, C, A], ("roof", "{roof}"), [(r + x0, 0), (r + x1, 0), (r + x1, .28), (r + x0, .28)], smooth=True, top=6.0)
        # Close the uphill edge down into the roof plane.
        foot = z + (E - out + d) * t - .003
        sh.m.face([A, C, sh.on(i, x1, d-out, foot), sh.on(i, x0, d-out, foot)], ("ridge", "{roof}"))
        drawn += [(x0, v0), (x1, v1)]
        sh.m.face([sh.on(i, x0, -out, lo), sh.on(i, x1, -out, lo), b, a], ("ridge", "{roof}"))
    if drawn:                                                                # its underside and its two ends
        (x0, v0), (x1, v1) = drawn[0], drawn[-1]
        sh.m.face([sh.on(i, x0, -E + .002, z - .012), sh.on(i, x1, -E + .002, z - .012), sh.on(i, x1, -out, lo), sh.on(i, x0, -out, lo)], ("ridge", "{roof}"))
        for x, v, flip in ((x0, v0, False), (x1, v1, True)):
            q = [sh.on(i, x, -E + .002, z - .012), sh.on(i, x, -out, lo), row(x, v, False), row(x, v, True)]
            sh.m.face(q[::-1] if flip else q, ("ridge", "{roof}"))


# ----------------------------------------------------------------------------------------------------------------------
# down pipes
# ----------------------------------------------------------------------------------------------------------------------

def downpipes(sh, c, blocked) -> None:
    word = sh.det.get("downpipes", "round")
    if word == "none" or not sh.near or sh.p.on or sh.p.body != "walls":
        return
    look = LEAD if not sh.house.look(sh.p, "gutter").startswith(("zinc", "copper", "steel", "aluminium", "plastic")) else GUTTER
    r = .04
    for i, (o, z) in sorted(c.gutter.items()):
        L = sh.n[i]
        if L < 2.2 or sh.role[i] in ("party", "joint"):
            continue
        if sh.close:
            x = RP.outlet(sh, i)
            if x is not None:
                sh.tag("downpipe", f"{sh.p.id}/{i}")
                RP.pipe(sh, i, x, o, z, look, word == "square")
            continue
        for x in (.14, L - .14, .3, L - .3):
            if not any(a - .07 < x < b + .07 for a, b, _z0, _z1 in blocked.get(i, ())):
                break
        else:
            continue
        sh.tag("downpipe", f"{sh.p.id}/{i}")
        y = r + .025
        foot = .02
        path = [sh.on(i, x, -o, z + .02), sh.on(i, x, -o, z - .06), sh.on(i, x, -y, z - .06 - max(.1, (o - y) * .8)), sh.on(i, x, -y, foot + .12)]
        if abs(o - y) < .03:
            path = [path[0], path[3]]
        if sh.full:
            path += [sh.on(i, x, -y - .10, foot)]
            sh.m.tube(path, r, look, n=8 if word == "round" else 4, smooth=word == "round")
            zz = foot + .5
            while zz < z - .6:
                sh.m.tube([sh.on(i, x, -y, zz), sh.on(i, x, -y, zz + .04)], r + .008, look, n=8 if word == "round" else 4, caps=(True, True))
                zz += 1.9
        else:
            sh.m.tube(path, r, look, n=4, smooth=False)


# ----------------------------------------------------------------------------------------------------------------------
# bands, plinth, corners
# ----------------------------------------------------------------------------------------------------------------------

def _round(sh, i, there) -> list:
    """[left, right]: "mitre" where the next wall wears the same, else the thing ends at the corner."""
    return ["mitre" if sh.goes_on(i, e) == "mitre" and there(sh.next[i] if e else sh.prev[i]) else 0.0 for e in (False, True)]


def dress(sh, i, gaps, top) -> None:
    """Everything that stands proud of one wall. ``gaps(z0, z1)`` = where windows, doors and bays are at that height."""
    det, p = sh.det, sh.p
    if sh.role[i] in ("party", "joint") or not sh.near or p.body == "posts":
        return
    slot = f"{p.id}/{i}"
    left, right = sh.goes_on(i, False), sh.goes_on(i, True)
    e0 = sh.eaves

    def shows(j):
        return sh.role[j] in ("front", "yard") or p.walls[j].role == "side" and det.get("bands") in ("floor", "stripes")
    show = shows(i)
    if det.get("plinth") == "proud" and not p.on and det.get("plinth_h", 0) > .05:
        sh.tag("plinth", slot)
        h = min(float(det["plinth_h"]), e0 - .3)
        sh.strip(i, sh.foot, h, .035, ("base", "{base}"), gaps(0.0, h), left, right, slope=.03 if sh.full else 0.0)
    if p.body != "walls":
        return
    word, bh = det.get("bands", "none"), float(det.get("band_h", .2))
    storeys = list(zip(sh.floors, p.heights))
    if show and word != "none":
        sh.tag("band", slot)
        rows = []
        if word == "floor":
            rows = [z - bh / 2 for z in sh.floors[1:len(p.heights)]]
        elif word in ("sill", "lintel"):
            for k, (z, _h) in enumerate(storeys):
                o = [q for q in sh.open[i] if q.storey == k and q.kind in ("window", "balcony", "shop")]
                if o:
                    rows.append(min(q.z0 for q in o if q.kind == "window") - bh if word == "sill" and any(q.kind == "window" for q in o)
                                else max(q.z1 for q in o) if word == "lintel" else z)
        elif word == "stripes":
            z = p.base + .9
            while z < e0 - .3:
                rows.append(z)
                z += .9
        ends = _round(sh, i, lambda j: shows(j) and word in ("floor", "stripes"))
        for z in rows:
            if z > p.base + .2 and z + bh < e0 + .02:
                sh.strip(i, z, z + bh, .028, TRIM, gaps(z + .01, z + bh - .01), *ends, slope=.008 if sh.full else 0.0)
    _corners(sh, i, det.get("corners", "none"), left, right, slot)
    if sh.role[i] == "front" and not p.on and len(p.heights) > 1:
        _ground(sh, i, det.get("ground", "plain"), gaps, *_round(sh, i, lambda j: sh.role[j] == "front"), slot)
    form = det.get("form", "masonry")
    if form != "masonry" and any(p.walls[i].rows):
        _form(sh, i, form, gaps, *_round(sh, i, lambda j: any(p.walls[j].rows)), slot)


def _corners(sh, i, word, left, right, slot) -> None:
    if word == "none":
        return
    n, z0, z1 = sh.n[i], sh.p.base, sh.eaves - .02
    if n < 1.2:
        return
    sh.tag("corner", slot)
    look = {"timber": ("beam", "timber dark"), "boards": ("frame", "{frame}")}.get(word, TRIM)
    for end, way in ((False, left), (True, right)):
        if way != "mitre" or sh.turn(i, end) < .3:
            continue

        def put(w, a, b, e):
            sh.sweep(i, [(0.0, a), (e, a), (e, b), (0.0, b)], look, n - w if end else None, w if not end else None, left, right)
        if word == "quoins":
            k = max(2, round((z1 - z0) / (.3 if sh.full else .6 if sh.house.thin < 2 else 1.5)))
            for j in range(k):  # Both returns meet at the mitre, also at light.
                put(.42 if (j + end) % 2 else .24, z0 + (z1 - z0) * j / k + .004, z0 + (z1 - z0) * (j + 1) / k - .004, .02)
        elif word == "pilasters":
            put(.45, z0, z1, .05)
            put(.50, z1 - .3, z1 - .06, .08)
        else:
            put(.14 if word == "timber" else .12, z0, z1, .022)


def _ground(sh, i, word, gaps, left, right, slot) -> None:
    z0, z1 = max(sh.p.base, .05), sh.floors[1] - .08
    look = ("ground", "{ground}")
    if sh.det.get("plinth") == "proud" and not sh.p.on:
        z0 = max(z0, sh.det.get("plinth_h", 0))
    if word == "rusticated":                                             # courses of blocks with a groove between
        k = max(3, round((z1 - z0) / .42)) if sh.full else 1
        sh.tag("wall", slot)
        for j in range(k):
            a, b = z0 + (z1 - z0) * j / k + .012, z0 + (z1 - z0) * (j + 1) / k - .012
            sh.strip(i, a, b, .024, look, gaps(a, b), left, right)
    elif word == "tiled":
        sh.tag("wall", slot)
        h = min(1.4, z1 - z0)
        sh.strip(i, z0, z0 + h, .015, ("wall", "wall_tiles green"), gaps(z0, z0 + h), left, right)
    elif word in ("arcade", "columns"):
        sh.tag("corner", slot)
        at = [q for q in sh.open[i] if q.storey == 0]
        xs = [(a.u1 + b.u0) / 2 for a, b in zip(at, at[1:]) if b.u0 - a.u1 > .3]
        for x in xs:
            w = .16
            for a, b, f, e in ((z0, z1 - .2, w, .06), (z1 - .2, z1, w + .06, .10), (z0, z0 + .25, w + .05, .09)):
                if not any(g0 < x + f and g1 > x - f for g0, g1 in gaps(a, b)):
                    sh.sweep(i, [(0.0, a), (e, a), (e, b), (0.0, b)], TRIM, x - f, x + f)


def _form(sh, i, word, gaps, left, right, slot) -> None:
    """How a newer wall is built up: a frame of concrete, panels with their joints, bands of windows, posts of a curtain wall."""
    p, n = sh.p, sh.n[i]
    rows = [r for r in p.walls[i].rows if r]
    bays = max((len(r) for r in rows), default=1)
    m0 = p.walls[i].margin
    xs = [m0 + (n - 2 * m0) * k / bays for k in range(bays + 1)]
    zs = sh.floors[1:len(p.heights)]
    z0, z1 = p.base, sh.eaves
    sh.tag("post", slot)

    def upright(x, w, e, look, a=z0, b=z1):
        for q0, q1 in free(a, b, [(g[2], g[3]) for g in sh.blocked[i] if g[0] < x + w and g[1] > x - w]):
            if q1 - q0 > .1:
                sh.sweep(i, [(0.0, q0), (e, q0), (e, q1), (0.0, q1)], look, max(.01, x - w), min(n - .01, x + w))
    if word == "frame":
        concrete = ("trim", "{trim}")
        for x in xs:
            upright(x, .11, .06, concrete)
        for z in zs:
            sh.strip(i, z - .14, z + .06, .05, concrete, gaps(z - .14, z + .06), left, right)
    elif word == "panels":
        dark = ("dark", "")
        for x in xs[1:-1]:
            upright(x, .009, .003, dark)
        for z in zs:
            sh.strip(i, z - .009, z + .009, .003, dark, gaps(z - .009, z + .009), left, right)
    elif word == "ribbon":
        for k, z in enumerate(sh.floors[:-1]):
            o = [q for q in sh.open[i] if q.storey == k and q.kind == "window"]
            if len(o) > 1:
                a, b = min(q.z0 for q in o), max(q.z1 for q in o)
                for s0, s1 in ((a - .16, a - .02), (b + .02, b + .16)):
                    sh.strip(i, s0, s1, .03, TRIM, gaps(s0, s1), left, right)
                for q, r in zip(o, o[1:]):
                    if r.u0 - q.u1 > .1:
                        sh.sweep(i, [(0.0, a), (.006, a), (.006, b), (0.0, b)], ("frame", "{frame}"), q.u1 + .01, r.u0 - .01)
    elif word == "curtain":
        metal = ("frame", "{frame}")
        k = max(1, round(n / 1.35))
        for j in range(k + 1):
            upright(n * j / k, .03, .07, metal)
        for z in zs:
            sh.strip(i, z - .05, z + .05, .05, metal, gaps(z - .05, z + .05), left, right)


def timbering(sh, i, z0, z1, polys, gaps, blocked, look) -> None:
    """Real beams on a half-timbered wall: posts beside every window, rails under and over it, braces at the ends."""
    n = sh.n[i]
    e, w = .018, .085
    slot = f"{sh.p.id}/{i}"
    sh.tag("timber", slot)

    def rail(z, h=.16):
        sh.strip(i, z - h / 2, z + h / 2, e + .004, look, gaps(z - h / 2, z + h / 2), sh.goes_on(i, False), sh.goes_on(i, True))

    def post(x, a=z0, b=z1):
        for q0, q1 in free(a, b, [(g[2], g[3]) for g in blocked if g[0] < x + w - .01 and g[1] > x - w + .01]):
            if q1 - q0 > .12:
                sh.sweep(i, [(0.0, q0), (e, q0), (e, q1), (0.0, q1)], look, x - w, x + w)
    rail(z0 + .09)
    rail(z1 - .09)
    here = [g for g in blocked if g[3] > z0 + .1 and g[2] < z1 - .1]
    xs = [w, n - w]
    for g in here:
        xs += [g[0] - w - .005, g[1] + w + .005]
    xs = sorted(x for x in xs if w - .001 <= x <= n - w + .001)
    keep = []
    for x in xs:
        if not keep or x - keep[-1] > .2:
            keep.append(x)
    more = []
    for a, b in zip(keep, keep[1:]):
        k = int((b - a) / 1.25)
        more += [a + (b - a) * (j + 1) / (k + 1) for j in range(k)]
    for x in sorted(keep + more):
        post(x, z0 + .17, z1 - .17)
    for z in {round(v, 2) for g in here for v in (g[2] - .09, g[3] + .09)}:
        if z0 + .3 < z < z1 - .3:
            rail(z, .14)
    if sh.near and len(keep) > 1:                                            # a brace in the first and the last field
        for a, b, up in ((keep[0], sorted(keep + more)[1], True), (sorted(keep + more)[-2], keep[-1], False)):
            if b - a > .5 and not any(g[0] < b and g[1] > a for g in here):
                x0, x1 = (a + w, b - w) if up else (b - w, a + w)
                za, zb = z0 + .2, min(z1 - .2, z0 + .2 + (b - a) * 1.6)
                dx, dz = x1 - x0, zb - za
                s = math.hypot(dx, dz)
                t = (-dz / s * .06, dx / s * .06)
                q = [(x0 + t[0], za + t[1]), (x0 - t[0], za - t[1]), (x1 - t[0], zb - t[1]), (x1 + t[0], zb + t[1])]
                if S.area(q) < 0:
                    q.reverse()
                sh.m.face([sh.on(i, x, -e + .003, z) for x, z in q], look)
                for (xa, a1), (xb, b1) in zip(q, q[1:] + q[:1]):
                    sh.m.face([sh.on(i, xa, 0, a1), sh.on(i, xb, 0, b1), sh.on(i, xb, -e + .003, b1), sh.on(i, xa, -e + .003, a1)], look)


PIECES = {"eaves/gutter": e_gutter, "eaves/box_gutter": e_box, "eaves/cornice": e_cornice, "eaves/brackets": e_brackets, "eaves/rafters": e_rafters}
__all__ = ("PIECES", "eaves", "dress", "timbering", "downpipes", "WHAT")
