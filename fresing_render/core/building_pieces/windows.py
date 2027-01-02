"""Windows (task 1018c): the frame with its profile, casements and sashes, glazing bars, leaded lights, louvres and open bays
(shop windows: ``shops.py``). At close the separate lights share a furnished recess. At other levels a single pane carries the room."""

from __future__ import annotations

import math

from ..building import place_number
from . import behind_glass as inside
from .mesh import outline, rise, top_at

FRAME = ("frame", "{frame}")
LEAD = ("frame", "iron black")
SASH = 0.012            # m: how far a casement stands back behind its frame
PANE = 0.045            # m: how far the glass stands back behind it


def for_number(b):
    """Choose the extended set for a newly numbered house, before growth.

    The caller keeps the returned building. Never infer this choice from an
    old house's number, age, or which camera is looking at it.
    """
    from dataclasses import replace

    if "growth" in b.more:
        from .. import building_grow

        source, options = building_grow._source(b)
        return building_grow._regrow(for_number(source), options)
    return replace(b, more={**b.more, "opening_set": 1})


def interior(number, slot):
    """Separate streams. Only the small fitted choices go into the piece key."""

    def pick(name, count):
        return int(place_number(number, slot + "/" + name) * count)

    return (
        pick("blind", 20),
        pick("furniture", 6),
        -1 if pick("clear", 4) == 0 else pick("sill", 7),
        pick("drop", 3),
        pick("side", 2),
    )


def choose(house, holes):
    """Decorate drawing words, never the source opening or the style."""
    select(house.b, ((o.q, o.slot, o.words) for o in holes), house.close)


def select(b, openings, close=False):
    """The planner and drawing fit the same divisions to the same actual openings."""
    from ..building import number_of
    number = number_of(b)
    options = {}
    design = b.made.get("design", number)
    british = b.style.startswith("gb_")
    dutch = b.style.startswith("nl_")
    repair = b.care in ("old", "lived in", "run down") and place_number(number, "reglazed") < 0.10
    for q, slot, words in openings:
        if slot in b.edits or any(path.startswith(f"openings/{q.letter}/") for path in b.edits):
            continue
        width, height = q.u1 - q.u0, q.z1 - q.z0
        if q.kind == "door" and words.get("opens", "leaf") == "leaf":
            choices = (
                (2, 4, 7, 1)
                if british
                else (1, 3, 5, 2)
                if dutch
                else (2, 4, 6, 1)
                if b.style == "it_old_town"
                else (1, 2, 3, 4, 5, 6, 7)
            )
            roll = place_number(number, slot + "/leaf")
            options[slot] = choices
            if "joinery" not in words and roll < 0.65:
                words["joinery"] = choices[int(roll / 0.65 * len(choices))]
            continue
        if q.kind != "window":
            continue
        if close and words.get("glass") not in ("stained", "frosted", "mirror"):
            words["interior"] = interior(number, slot)
        if close and words.get("shutters") == "roller" and height > 0.4:
            words["guided"] = True
        if words.get("shutters") in ("louvred", "board", "panel") and width >= 0.86 and height >= 1.24:
            s = int(place_number(number, slot + "/boards") * 7)
            if s < 4 and (s != 3 or width >= 1.0):
                words["shutters"] = ("half vent", "brace", "split", "bifold")[s]
        if "box" in words:
            # One footprint from the foot to the top, even across a shared apron.
            bay = words["box"]
            roll = place_number(design, "projection")
            if width >= 1.5 and bay.get("d", 0.7) >= 0.5 and roll < 0.57 and bay.get("roof") != "balcony":
                form = ("splayed", "half cant", "nose")[int(roll / 0.19)]
                words["box"] = {**bay, "form": form}
            continue
        if (
            words.get("head", "flat") != "flat"
            or words.get("glass") in ("stained", "frosted", "mirror")
            or width < 0.86
            or height < 1.04
            or words.get("frame", 0.06) > 0.10
        ):
            continue
        choices = (
            (3, 5, 7, 8, 6)
            if british
            else (1, 2, 4, 6)
            if dutch
            else (1, 4, 6, 7)
            if b.style == "it_old_town"
            else (1, 2, 3, 4, 5, 6, 7, 8)
        )
        choices = [k for k in choices if (k != 8 or width >= 1.33) and (k != 2 or width >= 1.1)]
        roll = place_number(design, f"window/{q.storey}/{q.letter}")
        options[slot] = choices
        forced = b.made.get("divisions", {}).get(f"{q.storey}/{q.letter}")
        if repair and words.get("leaves", 1) >= 2:
            words["division"] = 9
            repair = False
        elif roll < 0.64:
            words["division"] = choices[int(roll / 0.64 * len(choices))]
        if forced in choices:
            words["division"] = forced
        if close and words.get("division") in (1, 2, 4, 6, 9) and place_number(number, slot + "/open") < 0.15:
            words["ajar"] = True
    return options


def between(pts, z: float) -> tuple:
    """(left, right) of a shape at height z."""
    xs = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        if (a[1] - z) * (b[1] - z) < 0 or a[1] == z:
            xs.append(a[0] if a[1] == b[1] else a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]))
    return (min(xs), max(xs)) if len(xs) > 1 else (0.0, 0.0)


def glass_look(op) -> tuple:
    g = op.word("glass", "clear")
    if g in ("frosted", "stained"):
        return "glass", "frosted"
    if g == "mirror":
        return "glass", "office"
    return "glass", "shop" if op.kind == "shop" else "office" if op.use == "work" else op.use


def pane(op, pts, y, look=None) -> None:
    """One sheet of glass behind everything (the body's own, for its number)."""
    op.tag("glass")
    op.body.face([(x, y, z) for x, z in pts], look or glass_look(op), [(x, z) for x, z in pts], pane=list(pts),
                 window=(op.w, op.h, 0.0))


def leads(op, x0, x1, z0, z1, y, shape=None) -> None:
    """Leaded lights: thin strips just before the glass."""
    m = op.shared
    op.tag("frame")
    nx, nz = max(1, round((x1 - x0) / 0.15)), max(1, round((z1 - z0) / 0.19))
    for k in range(1, nx):
        x = x0 + (x1 - x0) * k / nx
        t = min(z1, top_at(shape, x)) if shape else z1
        if t - z0 > 0.03:
            m.face([(x - .004, y, z0), (x + .004, y, z0), (x + .004, y, t), (x - .004, y, t)], LEAD)
    for k in range(1, nz):
        z = z0 + (z1 - z0) * k / nz
        a, b = between(shape, z) if shape else (x0, x1)
        a, b = max(a, x0), min(b, x1)
        if b - a > 0.03:
            m.face([(a, y - .0015, z - .004), (b, y - .0015, z - .004), (b, y - .0015, z + .004), (a, y - .0015, z + .004)], LEAD)


def leaf(op, x0, x1, z0, z1, y, bars=0, across=0, leaded=False, s=0.045) -> None:
    """A casement: its own frame with a bevel, its bars. ``y`` = its face."""
    m = op.shared
    s = min(s, (x1 - x0) * 0.22, (z1 - z0) * 0.22)
    a = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    i = [(x0 + s, z0 + s), (x1 - s, z0 + s), (x1 - s, z1 - s), (x0 + s, z1 - s)]
    m.ring(a, i, y, y + 0.04, FRAME, y_front_in=y + 0.008)
    xa, xb, za, zb = x0 + s, x1 - s, z0 + s, z1 - s
    for k in range(1, bars + 1):
        x = xa + (xb - xa) * k / (bars + 1)
        m.box(x - .011, x + .011, y + .010, y + .04, za, zb, FRAME, skip="bud")
    for k in range(1, across + 1):
        z = za + (zb - za) * k / (across + 1)
        m.box(xa, xb, y + .0112, y + .04, z - .011, z + .011, FRAME, skip="blr")
    if leaded:
        leads(op, xa, xb, za, zb, y + PANE - SASH - 0.004)


def _bar(m, x0, x1, z0, z1, y) -> None:
    m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], FRAME)


# Visible sections of the moving frame. Face, glazing bead, depth and slope of the bead.
SECTIONS = {"timber": (.047, .014, .068, .010), "plastic": (.054, .016, .070, .006),
            "aluminium": (.034, .009, .060, .003), "steel": (.025, .010, .045, .009)}
METAL = ("frame", "steel grey")
RUBBER = ("dark", "")


def _rect(a, b, lo, hi, inset=0):
    return [(a+inset, lo+inset), (b-inset, lo+inset), (b-inset, hi-inset), (a+inset, hi-inset)]


def _old(op):
    return op.care in ("old", "run down") and op.frame in ("timber", "steel")


def _unit(op, pts, y, old=False):
    """The spacer sits just inside the sight line. Hold old uneven glass flat at the perimeter."""
    op.tag("glass")
    glass = ("panel", "glass")
    if op.word("glass") in ("stained", "frosted", "mirror"):
        pane(op, pts, y)
        return
    if old and len(pts) == 4:
        a, lo = pts[0]
        b, hi = pts[2]
        rows = []
        for j in range(6):
            row = []
            for i in range(5):
                bow = .0022*math.sin(3*i+5*j+op.number) if 0 < i < 4 and 0 < j < 5 else 0
                row.append((a+(b-a)*i/4, y+bow, lo+(hi-lo)*j/5))
            rows.append(row)
        for low, high in zip(rows, rows[1:]):
            for a, b, c, d in zip(low, low[1:], high[1:], high):
                op.body.face([a, b, c], glass, smooth=True)
                op.body.face([a, c, d], glass, smooth=True)
        return
    pane(op, pts, y, glass)
    if not old:
        pane(op, pts, y+.020, glass)
        if op.words.get("division") and len(pts) == 4:
            # Glass edges 4 mm thick. The hollow aluminium frame sits in
            # the cavity, slightly inboard of the edge seal.
            a, z = pts[0]
            b, t = pts[2]
            op.tag("frame")
            outer, inner = _rect(a,b,z,t,.008), _rect(a,b,z,t,.011)
            op.shared.ring(outer, inner, y+.002, y+.018, METAL, out=True)
            op.shared.ring(outer[::-1], inner[::-1], y+.018, y+.018, METAL)
            for yy in (y-.002, y+.018):
                op.shared.ring(pts, _rect(a,b,z,t,.002), yy, yy+.004, RUBBER, out=True)
        op.tag("frame")
        for (x, z), (u, t) in zip(pts, pts[1:] + pts[:1]):
            op.shared.face([(x, y, z), (u, y, t), (u, y+.020, t), (x, y+.020, z)], METAL)


def _ironwork(op, a, b, lo, hi, y, depth, right):
    """Barrels on the hinge stile. Handle and stay on the inside."""
    m = op.shared
    op.tag("hinge")
    x, sign = (b, -1) if right else (a, 1)
    for z in (lo+.105, hi-.105):
        m.box(x-.011, x+.011, y-.004, y+.004, z-.036, z+.036, METAL)
        m.lathe([(.007, z-.04), (.007, z-.002), (.005, z), (.007, z+.002), (.007, z+.04)],
                METAL, (x, y-.009), n=8, caps=(True, True))
    op.tag("handle")
    k = (a if right else b) - sign*.017
    z = lo+min(.53, .48*(hi-lo))
    back = y+depth
    m.box(k-.013, k+.013, back, back+.009, z-.031, z+.031, METAL)
    m.tube([(k, back+.009, z), (k, back+.037, z), (k-sign*.012, back+.047, z),
            (k-sign*.108, back+.047, z)], .009, METAL, caps=(False, True))
    if op.word("opens") == "casement":
        x0, x1 = x+.034*sign, x+min(.204, (b-a)*.64)*sign
        m.plank((x0, back), (x1, back+.032), -.005, .005, lo+.014, lo+.019, METAL)
        for xx, yy in ((x0, back), (x1, back+.032)):
            m.lathe([(.007, lo+.005), (.007, lo+.022)], METAL, (xx, yy), n=6, caps=(True, True))
        m.box(x1-.014, x1+.014, back+.021, back+.043, lo, lo+.005, METAL)


def _section(m, material, a, b, lo, hi, y, s, depth):
    """Exposed differences between extrusions, rolled sections and a timber rebate."""
    if material == "plastic":
        for x, dx in ((a, 1), (b, -1)):
            for z, dz in ((lo, 1), (hi, -1)):
                m.tube([(x + 0.003 * dx, y, z + 0.003 * dz), (x + 0.52 * s * dx, y + 0.001, z + 0.52 * s * dz)], 0.002, FRAME, n=5)
    elif material == "aluminium":
        m.ring(_rect(a, b, lo, hi, 0.004), _rect(a, b, lo, hi, 0.013), y - 0.003, y + 0.002, FRAME, out=True)
        for x in (a + 0.067, b - 0.067):
            m.box(x - 0.015, x + 0.015, y - 0.0035, y, lo + 0.006, lo + 0.011, RUBBER)
    elif material == "steel":
        m.ring(_rect(a, b, lo, hi), _rect(a, b, lo, hi, 0.004), y - 0.004, y + 0.003, FRAME, out=True)
        m.ring(_rect(a - 0.013, b + 0.013, lo - 0.013, hi + 0.013), _rect(a, b, lo, hi), y + depth - 0.004, y + depth, FRAME, out=True)
    else:
        m.ring(_rect(a, b, lo, hi, 0.005), _rect(a, b, lo, hi, 0.017), y - 0.003, y + 0.002, FRAME, out=True)
        m.ring(_rect(a, b, lo, hi, 0.017), _rect(a, b, lo, hi, 0.022), y - 0.001, y + 0.002, RUBBER)


def _casement(op, a, b, lo, hi, y, bars, across, leaded, moving=False, right=False, renew=False):
    m = op.shared
    material = op.frame
    s, bead, depth, slope = SECTIONS.get(material, SECTIONS["timber"])
    old = _old(op) and not renew
    if renew:
        s, bead, depth, slope = .065, .016, .070, .006
    if old:
        bead, slope = .012, .012
    s = min(s, .22*min(b-a, hi-lo))
    bead = min(bead, .46*s)
    if s < .009:
        return
    op.tag("frame")
    edge = _rect(a, b, lo, hi)
    lip = _rect(a, b, lo, hi, .003)
    seat = _rect(a, b, lo, hi, s-bead-.003)
    inner = _rect(a, b, lo, hi, s-.003)
    aperture = _rect(a, b, lo, hi, s)
    g = y+.019+slope
    # The outer edge rolls into the face. The bead steps back to the gasket.
    m.ring(edge, lip, y+.003, y+depth, FRAME, out=True, y_front_in=y, y_in=y)
    m.ring(lip, seat, y, y+.014, FRAME, y_front_in=y+.002)
    repair = old and op.number%5 == 2
    putty = ("frame", "paint #cbc3a9") if old else FRAME
    if op.words.get("division") and repair:
        m.ring(seat, inner, y+.014, g-.003, putty, open_=(0,), y_front_in=y+.014+slope)
        m.ring(seat, inner, y+.014, g-.003, inside.MILK, open_=(1,2,3), y_front_in=y+.014+slope)
        for x in (a+s+.021, b-s-.021):
            m.tube([(x,y+.016,lo+s-.009),(x,y+.011,lo+s-.009)],.0015,METAL,n=6,caps=(False,True))
    else:
        m.ring(seat, inner, y+.014, g-.003, inside.MILK if repair else putty, y_front_in=y+.014+slope)
    if op.words.get("division"):
        _section(m, material, a,b,lo,hi,y,s,depth)
    m.ring(inner, aperture, g-.003, g, putty if old else RUBBER, y_front_in=g)
    m.ring(edge[::-1], aperture[::-1], y+depth, y+depth, FRAME)
    end = g if old else g+.020
    for (x, z), (u, t) in zip(aperture, aperture[1:]+aperture[:1]):
        m.face([(x, end, z), (u, end, t), (u, y+depth, t), (x, y+depth, z)], FRAME)
    for k in range(1, bars+1):
        x = a+s+(b-a-2*s)*k/(bars+1)
        m.box(x-.009, x+.009, y+.004, g-.002, lo+s, hi-s, FRAME, skip="ud")
    for k in range(1, across+1):
        z = lo+s+(hi-lo-2*s)*k/(across+1)
        m.box(a+s, b-s, y+.007, g-.003, z-.009, z+.009, FRAME, skip="lr")
    if leaded:
        leads(op, a+s, b-s, lo+s, hi-s, g-.003)
    _unit(op, aperture, g, old)
    if moving and hi-lo > .46 and b-a > .23:
        _ironwork(op, a, b, lo, hi, y, depth, right)


def _rain(op, x0, x1, z0, z1, y, f):
    """Extrude a sloping nose with a real underside drip kerf, closed at each end."""
    op.tag("frame")
    m = op.shared
    a, b = x0+.009, x1-.009
    z = z0+min(f*.78, .039)
    if z < z0+.022 or b-a < .12:
        return
    section = [(0, 0), (-.032, -.009), (-.032, -.021), (-.026, -.021), (-.026, -.016),
               (-.020, -.016), (-.020, -.021), (0, -.021)]
    for p, q in zip(section, section[1:]):
        look = RUBBER if p[1] == q[1] == -.016 else FRAME
        m.face([(a, y+p[0], z+p[1]), (b, y+p[0], z+p[1]), (b, y+q[0], z+q[1]), (a, y+q[0], z+q[1])][::-1], look)
    # Three convex caps leave the channel open at the ends too.
    section.extend([(-.032, -.016), (0, -.016)])
    for ids in ((0, 1, 8, 9), (8, 2, 3, 4), (5, 6, 7, 9)):
        for x, order in ((a, ids[::-1]), (b, ids)):
            m.face([(x, y+section[i][0], z+section[i][1]) for i in order], FRAME)
    if _old(op):
        for i in range(1+op.number%3):
            x = a+(b-a)*(.09+.33*i)
            m.face([(x, y-.0323, z-.021), (x+.006, y-.0323, z-.021), (x+.003, y-.0323, z-.012)],
                   ("frame", "paint #716854"))
    elif op.head == "flat" and f >= .041 and b-a > .49 and op.number%3 != 1:
        op.tag("vent")
        c, z = (a+b)/2, z1-.5*f
        m.box(c-.16, c+.16, y-.012, y, z-.012, z+.012, RUBBER, skip="b")
        if op.words.get("division"):
            for i in range(6):
                a = c-.158+i*.057
                m.box(a,a+.029,y-.020,y-.012,z-.006,z-.001,FRAME)
            m.box(c-.158,c+.156,y-.020,y-.012,z-.012,z-.006,FRAME)
            m.box(c-.158,c+.156,y-.020,y-.012,z-.001,z+.004,FRAME)
        m.box(c-.164, c+.164, y-.024, y, z+.004, z+.016, FRAME, skip="b")
        for x in (c-.16, c+.16):
            m.box(x-.004, x+.004, y-.021, y, z-.013, z+.004, FRAME, skip="b")


def _close(op, x0, x1, z0, z1, y, frame, f, cols, mull, zt, sash, bars, across, leaded):
    m = op.shared
    op.tag("frame")
    if frame:
        edge, inn = _rect(x0, x1, z0, z1), _rect(x0, x1, z0, z1, f)
        m.ring(edge, inn, y, y+.127, FRAME, y_front_in=y+.004)
        _rain(op, x0, x1, z0, z1, y, f)
    for k, (a, end) in enumerate(zip(cols, cols[1:])):
        b = end-mull
        lo, hi = z0+f, zt-mull/2 if zt else z1-f
        op.tag("frame")
        if k:
            m.box(a-mull, a, y+.003, y+.127, lo, z1-f, FRAME, skip="ud")
        if zt:
            m.box(a, b, y-.006, y+.127, hi, zt+mull/2, FRAME, skip="lr")
            _casement(op, a, b, zt+mull/2, z1-f, y+SASH, bars, 0, leaded)
        if sash:
            half = (lo+hi)/2
            lift = .035 if op.number%4 == 1 and hi-lo > .55 else 0
            _casement(op, a, b, half-.017, hi, y+SASH, bars, across, leaded and not zt)
            _casement(op, a, b, lo+lift, half+.017+lift, y+.085, bars, across, leaded and not zt)
        else:
            _casement(op, a, b, lo, hi, y+SASH, bars, across, leaded and not zt,
                      op.word("opens") in ("casement", "tilt"), k%2 == 1)
    if not op.words.get("bay_side") and op.word("glass") not in ("frosted", "stained", "mirror"):
        inside.room(op, x0, x1-x0, y+(.16 if sash else .09), z0, z1)


def _divided(op, kind, a, b, lo, hi, y, f):
    """Same partition for street, full and close. A post ends at its owning rail."""
    m, w, h = op.shared, b - a, hi - lo
    op.tag("frame")
    edge = _rect(a - f, b + f, lo - f, hi + f)
    m.ring(edge, _rect(a, b, lo, hi), y, y + (0.127 if op.close else 0.05 if op.full else 0), FRAME)
    if op.close:
        _rain(op, a - f, b + f, lo - f, hi + f, y, f)

    def bar(x, u, z, t):
        op.tag("frame")
        if op.full:
            m.box(x, u, y + 0.003, y + (0.127 if op.close else 0.05), z, t, FRAME, skip="lr" if u - x > t - z else "ud")
        else:
            _bar(m, x, u, z, t, y - 0.002)

    def light(x, u, z, t, bars=0, across=0, action="", depth=SASH, renew=False):
        if not op.full:
            return
        moving = action in ("left", "right")
        if moving:
            # The meeting clearance is a property of the fitted leaf, in either pose.
            if action == "left":
                u -= 0.011
            else:
                x += 0.011
            m.box(x - 0.011 if action == "right" else u, x if action == "right" else u + 0.011, y + 0.003, y + 0.01, z, t, RUBBER)
        if not op.close:
            leaf(op, x, u, z, t, y + depth, bars, across, s=0.065 if renew else 0.045)
            pane(op, _rect(x, u, z, t, 0.02), y + depth + 0.04)
            return
        if moving and u - x > 0.25 and t - z > 0.4:
            return _swing(op, x, u, z, t, y + depth, bars, across, action == "right")
        _casement(op, x, u, z, t, y + depth, bars, across, False, moving, action == "right", renew)
        if action == "hopper":
            op.tag("hinge")
            for c in (x + 0.075, u - 0.075):
                m.tube([(c - 0.026, y + 0.008, z), (c + 0.026, y + 0.008, z)], 0.007, METAL, caps=(True, True))

    def sash(x, u, queen):
        mid = (lo + hi) / 2
        if not op.full:
            bar(x, u, mid - 0.022, mid + 0.022)
            return
        lift = (0.035, 0.18)[op.number % 2] if op.close and op.number % 4 in (1, 2) else 0
        light(x, u, mid - 0.017, hi, 2 if queen else 0, int(queen))
        light(x, u, lo + lift, mid + 0.017 + lift, depth=0.085)
        if op.close and op.frame == "timber":
            op.tag("frame")
            for c in (x + 0.018, u - 0.018):
                m.slab(
                    [
                        (c - 0.016, mid - 0.017),
                        (c - 0.016, mid - 0.063),
                        (c, mid - 0.065),
                        (c + 0.016, mid - 0.035),
                        (c + 0.016, mid - 0.017),
                    ],
                    y + 0.023,
                    y + 0.068,
                    FRAME,
                    back=True,
                )
                if lift:
                    op.tag("hinge")
                    m.tube([(c, y + 0.09, lo + lift), (c, y + 0.09, lo + 0.018), (c, y + 0.104, lo + 0.01)], 0.003, inside.MILK, n=6)
                    m.tube([(c, y + 0.08, lo + 0.019), (c, y + 0.1, lo + 0.019)], 0.019, METAL, n=10, caps=(True, True))
                    op.tag("frame")

    c = (a + b) / 2
    if kind == 1:  # T, no post through the fan
        t = hi - min(0.34, 0.32 * h)
        bar(a, b, t - 0.066, t)
        bar(c - 0.038, c + 0.038, lo, t - 0.066)
        light(a, b, t, hi)
        light(a, c - 0.038, lo, t - 0.066, action="left")
        light(c + 0.038, b, lo, t - 0.066)
    elif kind in (2, 5):
        c = b - min(0.39 if kind == 2 else 0.33, 0.39 * w)
        bar(c - 0.058, c, lo, hi)
        light(a, c - 0.058, lo, hi)
        if kind == 2:
            t = hi - min(0.28, 0.29 * h)
            bar(c, b, t - 0.044, t)
            light(c, b, t, hi, action="hopper")
            light(c, b, lo, t - 0.044, action="right")
        else:
            for i in range(3):
                z, t = lo + i * h / 3, lo + (i + 1) * h / 3
                if i:
                    bar(c, b, z - 0.022, z + 0.022)
                light(c, b, z + 0.022 * (i > 0), t - 0.022 * (i < 2), action="hopper")
    elif kind == 3:
        sash(a, b, True)
    elif kind == 4:
        c, t = a + min(0.42, 0.39 * w), hi - 0.29 * h
        bar(c, c + 0.084, lo, hi)
        for x, u in ((a, c), (c + 0.084, b)):
            bar(x, u, t - 0.058, t)
            light(x, u, t, hi)
            light(x, u, lo, t - 0.058, across=2 if x == a else 0, action="left" if x == a else "")
    elif kind in (6, 9):
        bar(c - 0.027, c + 0.027, lo, hi)
        light(a, c - 0.027, lo, hi, across=2, action="left")
        if kind == 6:
            bar(c + 0.027, b, lo + 0.50 * h - 0.0225, lo + 0.50 * h + 0.0225)
            light(c + 0.027, b, lo, lo + 0.50 * h - 0.0225)
            light(c + 0.027, b, lo + 0.50 * h + 0.0225, hi)
        else:
            light(c + 0.027, b, lo, hi, renew=True)
    elif kind == 7:
        light(a, b, lo, hi)
        if op.full:
            op.tag("frame")
            for x in (a + 0.16, b - 0.16):
                m.box(x - 0.0105, x + 0.0105, y + 0.018, y + 0.031, lo + 0.045, hi - 0.045, FRAME)
            for z in (lo + 0.16, hi - 0.16):
                m.box(a + 0.045, b - 0.045, y + 0.021, y + 0.032, z - 0.0105, z + 0.0105, FRAME)
    elif kind == 8:
        for x in (a + 0.33, b - 0.39):
            bar(x, x + 0.06, lo, hi)
        for x, u in ((a, a + 0.33), (b - 0.33, b)):
            bar(x, u, lo + h / 2 - 0.022, lo + h / 2 + 0.022)
            light(x, u, lo, lo + h / 2 - 0.022)
            light(x, u, lo + h / 2 + 0.022, hi)
        sash(a + 0.39, b - 0.39, False)
    if op.close:
        inside.room(op, a - f, w + 2 * f, y + 0.16, lo - f, hi + f)
    elif not op.full:
        pane(op, _rect(a, b, lo, hi), y)


def _swing(op, a, b, lo, hi, y, bars, across, right):
    """Inward swing about the back corner. Keep the handle short of the board.
    Rotate glass and iron together. The stay runs back to a stationary pin.
    """
    from .mesh import Mesh

    x, sign = (b, -1) if right else (a, 1)
    back = y + SECTIONS.get(op.frame, SECTIONS["timber"])[2]
    angle = sign * min(math.radians(8), math.asin(0.069 / (b - a)))
    if not op.words.get("ajar"):
        angle = 0.0
    cs, sn = math.cos(angle), math.sin(angle)
    m, body = op.shared, op.body
    op.shared, op.body = Mesh(), Mesh()
    _casement(op, a, b, lo, hi, y, bars, across, False)
    op.tag("handle")
    k, z = (a if right else b) - sign * 0.02, lo + min(0.46, (hi - lo) / 2)
    op.shared.tube([(k, back, z), (k, back + 0.028, z)], 0.008, METAL)
    op.shared.tube([(k - sign * 0.055, back + 0.028, z), (k + sign * 0.012, back + 0.028, z)], 0.008, METAL, caps=(True, True))
    offset = (x - cs * x + sn * back, back - sn * x - cs * back, 0)
    m.add(op.shared, offset, (cs, sn))
    body.add(op.body, offset, (cs, sn))
    op.shared, op.body = m, body
    op.tag("hinge")
    for t in (lo + 0.09, hi - 0.09):
        m.lathe([(0.007, t - 0.034), (0.007, t + 0.034)], METAL, (x, back), caps=(True, True))
    # A perforated stay, the fifth hole over the peg on the fixed frame.
    start = (x + sign * 0.045 * cs, back + sign * 0.045 * sn)
    peg = (x + sign * 0.188, back + 0.023)
    span = math.dist(start, peg)

    def pos(t):
        return tuple(v + (u - v) * t / span for v, u in zip(start, peg))

    for side in (-1, 1):
        m.plank(pos(0), pos(span + 0.014), side * 0.006 - 0.002, side * 0.006 + 0.002, lo + 0.01, lo + 0.015, METAL)
    here = 0.0
    for i in range(4, -1, -1):
        hole = span - 0.03 * i
        m.plank(pos(here), pos(hole - 0.004), -0.004, 0.004, lo + 0.01, lo + 0.015, METAL)
        here = hole + 0.004
    m.plank(pos(here), pos(span + 0.014), -0.004, 0.004, lo + 0.01, lo + 0.015, METAL)
    m.lathe([(0.006, lo + 0.007), (0.006, lo + 0.02)], METAL, start, caps=(True, True))
    m.lathe([(0.0035, lo - 0.002), (0.0035, lo + 0.018)], METAL, peg, caps=(True, True))
    m.box(peg[0] - 0.012, peg[0] + 0.012, peg[1] - 0.012, peg[1] + 0.012, lo, lo + 0.005, METAL)


def glazing(op, x0=0.0, x1=None, z0=0.0, z1=None, y=None, frame=True) -> None:
    """The window itself in a right-angled hole: frame, mullions, the upper lights' rail, casements, bars, glass."""
    m, f = op.shared, op.f
    x1, z1, y = op.w if x1 is None else x1, op.h if z1 is None else z1, op.depth if y is None else y
    f = min(f, (x1 - x0) * 0.2, (z1 - z0) * 0.2)
    if frame and op.words.get("division") and not op.words.get("bay_side"):
        return _divided(op, op.words["division"], x0+f, x1-f, z0+f, z1-f, y, f)
    n = max(1, int(op.word("leaves", 1)))
    n = min(n, max(1, int((x1 - x0 - f) / 0.22)))
    top = float(op.word("top", 0.0))
    bars, across = int(op.word("bars", 0)), int(op.word("bars_across", 0))
    sash = op.word("opens", "casement") == "sash"
    leaded = op.word("glass", "clear") in ("leaded", "stained")
    op.tag("frame")
    out, inn = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)], [(x0 + f, z0 + f), (x1 - f, z0 + f), (x1 - f, z1 - f), (x0 + f, z1 - f)]
    mull = f * 0.75
    cols = [x0 + f + (x1 - x0 - 2 * f + mull) * k / n for k in range(n + 1)]              # each leaf from cols[k] to cols[k+1] - mull
    zt = z0 + f + (z1 - z0 - 2 * f) * (1 - top) if top > 0.05 else None
    if op.close and op.kind != "shop":
        return _close(op, x0, x1, z0, z1, y, frame, f, cols, mull, zt, sash, bars, across, leaded)
    if not op.full:                                                # what shows from the street: the frame's face, the thick bars
        if frame:
            m.ring(out, inn, y, y, FRAME)
        for k in range(1, n):
            _bar(m, cols[k] - mull, cols[k], inn[0][1], inn[2][1], y - .002)
        if zt or sash:
            zz = zt or (z0 + z1) / 2
            _bar(m, inn[0][0], inn[1][0], zz - mull / 2, zz + mull / 2, y - .004)
        pane(op, inn, y)
        return
    if frame:
        m.ring(out, inn, y, y + 0.05, FRAME)
    for k in range(1, n):
        m.box(cols[k] - mull, cols[k], y + .001, y + .05, inn[0][1], inn[2][1], FRAME, skip="bud")
    if zt:
        m.box(inn[0][0], inn[1][0], y - .012, y + .05, zt - mull / 2, zt + mull / 2, FRAME, skip="b")
    for k in range(n):
        a, b = cols[k], cols[k + 1] - mull
        lo, hi = inn[0][1], (zt - mull / 2) if zt else inn[2][1]
        if sash:
            half = (lo + hi) / 2
            leaf(op, a, b, half - .02, hi, y + SASH - .004, bars, across, leaded and not zt)
            leaf(op, a, b, lo, half + .02, y + SASH + .003, bars, across, leaded and not zt)
        else:
            leaf(op, a, b, lo, hi, y + SASH, bars, across, leaded and not zt)
        if zt:
            leaf(op, a, b, zt + mull / 2, inn[2][1], y + SASH, bars, 0, leaded, s=0.035)
        if op.word("opens") in ("casement", "tilt") and hi - lo > 0.7:           # its handle
            op.tag("handle")
            x = b - .022 if k % 2 == 0 and n > 1 else a + .022
            z = lo + min(0.45 * (hi - lo), 0.55)
            m.box(x - .008, x + .008, y + SASH - .022, y + SASH - .001, z - .05, z + .05, ("frame", "steel grey"), skip="b")
            op.tag("frame")
    pane(op, [(x0 + f / 2, z0 + f / 2), (x1 - f / 2, z0 + f / 2), (x1 - f / 2, z1 - f / 2), (x0 + f / 2, z1 - f / 2)], y + PANE)


def arched(op, z0=0.0, y=None) -> None:
    """A window with a round, pointed or segment head: one frame that follows the arch, mullions and bars up to it."""
    m, f = op.shared, min(op.f, op.w * 0.16)
    y = op.depth if y is None else y
    n = max(1, min(int(op.word("leaves", 1)), int(op.w / 0.3) or 1))
    out, inn = op.shape(0.0, z0), op.shape(f, z0 + f)
    op.tag("frame")
    yb = y + (0.05 if op.full else 0.0)
    m.ring(out, inn, y, yb, FRAME)
    deep = y + .045 if op.full else y
    face = y + .004 if op.full else y - .012
    foot = z0 + f
    for k in range(1, n):
        x = op.w * k / n
        m.box(x - f * .4, x + f * .4, face, deep, foot, top_at(inn, x) + .01, FRAME, skip="bud")
    spring = op.spring if rise(op.w, op.h, op.head) > 0.25 else None
    if spring and spring - foot > 0.4:
        a, b = between(inn, spring - 1e-3)
        m.box(a - .01, b + .01, face - .004, deep, spring - f * .4, spring + f * .4, FRAME, skip="blr")
    if op.full:
        across = int(op.word("bars_across", 0))
        top = spring or max(p[1] for p in inn)
        for k in range(1, across + 1):
            z = foot + (top - foot) * k / (across + 1)
            a, b = between(inn, z)
            m.box(a - .01, b + .01, y + .02, deep, z - .012, z + .012, FRAME, skip="blr")
        for k in range(1, (int(op.word("bars", 0)) + 1) * n):
            if k % (int(op.word("bars", 0)) + 1):
                x = op.w * k / ((int(op.word("bars", 0)) + 1) * n)
                m.box(x - .011, x + .011, y + .021, deep, foot, top_at(inn, x) + .01, FRAME, skip="bud")
        if op.word("glass", "clear") in ("leaded", "stained"):
            leads(op, inn[0][0], inn[1][0], foot, max(p[1] for p in inn), y + PANE - .004, inn)
    if op.close and op.kind != "shop":
        bead = op.shape(f+.012, z0+f+.012)
        m.ring(inn, bead, y+.034, y+.046, FRAME, y_front_in=y+.044)
        _unit(op, bead, y+.046, _old(op))
        _rain(op, 0, op.w, z0, op.h, y, f)
        inside.room(op, 0, op.w, y+.09, z0, op.h)
        return
    pane(op, inn if not op.full else op.shape(f / 2, z0 + f / 2), y + (PANE if op.full else 0.0))


def around(op, flat_foot: bool = False) -> None:
    """Reveal, lintel, surround, ledge – what the wall has round an opening."""
    from .around import reveal
    if not op.word("box", None):
        reveal(op)
    op.draw("lintel", op.word("lintel"))
    op.draw("surround", op.word("surround"))
    if not flat_foot:
        op.draw("ledge", op.word("ledge"))


def window(op) -> None:
    if op.word("box", None):
        op.draw("box", op.words["box"].get("form", "square"))
        return
    around(op)
    if op.head == "flat":
        glazing(op)
    else:
        arched(op)
    if op.word("over") not in ("none", "fanlight"):
        op.draw("over", op.word("over"))
    if op.word("rail") != "none" and not op.word("balcony", None):
        from .balconies import railing
        op.tag("rail")
        zt = min(1.0, op.h * 0.6)
        railing(op.shared, op.word("rail"), [(0.02, -0.02), (op.w - 0.02, -0.02)], 0.05, zt, op.level, op.said)


def louvre(op) -> None:
    """Slats in a frame: a belfry, a plant room."""
    around(op)
    m, f = op.shared, op.f
    op.tag("louvre")
    out, inn = op.shape(0.0, 0.0), op.shape(f, f)
    y = min(op.depth, 0.25)
    m.ring(out, inn, y, y + (.09 if op.full else 0.0), FRAME)
    top = max(p[1] for p in inn)
    step = 0.12 if op.full else 0.3
    n = max(2, int((top - f) / step))
    for k in range(n):
        z = f + (top - f) * (k + 0.15) / n
        dz = (top - f) / n * 0.75
        a, b = between(inn, min(z + dz, top - .01))
        a0, b0 = between(inn, z)
        a, b = max(a, a0), min(b, b0)
        if b - a > .05:                                                # a board that leans out at its foot
            m.face([(a, y + .012, z), (b, y + .012, z), (b, y + .08, z + dz), (a, y + .08, z + dz)], FRAME)
    op.body.tag = op.shared.tag
    back = inn if not op.full else op.shape(f * .5, f * .5)
    op.body.face([(x, y + (.085 if op.full else 0.0), z) for x, z in back], ("dark", ""), [(x, z) for x, z in back])


def blind(op) -> None:
    """A walled-up window: the wall's own look, set back."""
    around(op)
    op.tag("blind")
    pts = op.shape()
    y = min(op.depth, 0.12)
    op.body.face([(x, y, z) for x, z in pts], ("wall", "{wall}"), [(x, z) for x, z in pts], top=op.h)


def opening(op) -> None:
    """A bay without a window (a car park, a loggia): one sees in as far as the first shadows."""
    op.tag("niche")
    d = max(op.depth + .05, min(1.1, float(op.words.get("deep", 1.1))))
    m = op.body
    pts = op.shape()
    n = len(pts)
    look = ("plinth", "concrete grey")
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        s = math.dist(a, b)
        if d - op.depth > .01:
            m.face([(a[0], op.depth, a[1]), (b[0], op.depth, b[1]), (b[0], d, b[1]), (a[0], d, a[1])], look, [(0, 0), (s, 0), (s, d - op.depth), (0, d - op.depth)])
    m.face([(x, d, z) for x, z in pts], ("dark", ""), [(x, z) for x, z in pts])
    if op.word("rail") != "none":
        from .balconies import railing
        op.tag("rail")
        railing(op.shared, op.word("rail"), [(0.0, 0.08), (op.w, 0.08)], 0.0, min(1.0, op.h * .6), op.level, op.said)
    around(op, flat_foot=True)


PIECES = {"kind/window": window, "kind/louvre": louvre, "kind/blind": blind, "kind/open": opening}

__all__ = ("PIECES", "for_number", "glazing", "arched", "between", "pane", "leaf", "leads", "outline")
