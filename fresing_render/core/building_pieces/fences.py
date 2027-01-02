"""What stands along the street before a house (task 1018c): the fence of its plot, the way in, the path to the door."""

from __future__ import annotations

import math

import numpy as np

from .. import building_shape as S
from . import STEP, WHAT, find
from .life import _leaves
from .mesh import Mesh
from .shell import constructions

STONE = ("sill", "stone grey")
WALL = ("wall", "{wall}")


IRON = ("frame", "iron black")
PIN = ("frame", "steel grey")


def _bolt(m, x, y, z, size=.006):
    m.tube([(x, y, z), (x, y - .005, z)], size, PIN, n=6, caps=(False, True), smooth=False)


def _posts(m, x, y, top, material):
    m.box(x - .046, x + .046, y - .046, y + .046, -.20, top, material, skip="du")
    m.box(x - .05, x + .05, y - .05, y + .05, top, top + .014, material)
    corners = [(-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05)]
    for k in range(4):
        m.face([(x + dx, y + dy, top + .014) for dx, dy in (corners[k - 1], corners[k])]
               + [(x, y, top + .039)], material)


def _hinges(m, x, y, angle, width, slot, timber, retract=False):
    """The pintle stays on the post. Both straps turn about its axis with the gate."""
    m.tag = slot + WHAT["hinge"]
    leaf = Mesh(m.tag)
    face = -.043 if timber else -.023
    for z in (.22, .79):
        m.box(x - .087, x - .012, y - .054, y - .046, z - .047, z + .047, IRON)
        m.box(x - .03, x, y - .046, y + .012, z - .047, z - .025, IRON)
        m.lathe([(.009, z - .052), (.009, z + .052), (.012, z + .052), (.012, z + .06)], PIN, (x, y), 10, caps=(True, True))
        leaf.lathe([(.014, z - .025), (.014, z + .024)], IRON, n=12, caps=(True, True))
        leaf.box(0, .016, face, -.009, z - .018, z + .018, IRON)
        leaf.slab([(.015, z - .024), (.19, z - .009), (.21, z), (.19, z + .009), (.015, z + .024)],
                  face - .006, face, IRON, back=True)
        for u in (.045, .12, .18):
            _bolt(leaf, u, face - .006, z)
        _bolt(m, x - .061, y - .054, z)
    leaf.tag = slot + WHAT["gate"]
    leaf.box(width - .085, width - .014, -.053, -.023, .637, .723, IRON)
    # Slide the bolt back clear of the keeper before swinging inward.
    catch = width - .05 if retract and angle else width
    leaf.box(catch - .08, catch + .037, -.061, -.053, .664, .68, PIN)
    leaf.tube([(catch - .063, -.061, .67), (catch - .063, -.07, .67)], .009, IRON, 10, caps=(False, True))
    _bolt(leaf, width - .031, -.053, .70)
    m.add(leaf, (x, y, 0), (math.cos(angle), math.sin(angle)))


def _gate(m, h, a, b, y, word, depth, choices):
    slot = h.slot("plot") * STEP
    y += .091
    style = choices.get("leaf", "-")
    timber = style in ("crown", "ledged") or (style == "-" and word == "timber")
    look = _wood(h) if timber else IRON
    # Reserve two jambs in the opening, clear of the last fixed boards.
    for x in (a + .029, b - .029):
        _posts(m, x, y, 1.04, look)
    x = a + .093
    width = b - .093 - x
    # The inward arc stays inside the garden and clear of the stoop.
    chance = h.number(f"gate/{a:.3f}")
    angle = min(.65, max(0., (depth - .18) / width), max(0., (chance - .36) * 1.2))
    if choices:
        angle = next(a for a in (math.radians(38), math.radians(12), 0.)
                     if a <= chance and (width + .04) * math.sin(a) + .16 < depth)
    leaf = Mesh(slot + WHAT["gate"])
    if not h.full:
        for u in (0, width - .06):
            leaf.box(u, u + .06, -.023, .023, .075, .969, look)
        for z in (.22, .79):
            leaf.box(.06, width - .06, -.023, .023, z - .038, z + .038, look, skip="lr")
        if timber:
            top = [(width / 2, 1.074)] if style == "crown" else []
            leaf.slab([(.06, .08), (width - .06, .08), (width - .06, .952),
                       *top, (.06, .952)], -.043, -.023, look, back=True)
        for z in (.22, .79):
            m.box(x - .026, x + .012, y - .018, y + .018, z - .025, z + .025, IRON)
        m.add(leaf, (x, y, 0), (math.cos(angle), math.sin(angle)))
        return
    for u in (.016, width - .058):
        leaf.box(u, u + .058, -.023, .023, .075, .969, look)
    if timber:
        leaf.box(.016, .074, -.043, -.023, .075, .969, look)
    for z in (.22, .79):
        leaf.box(.074, width - .058, -.023, .023, z - .038, z + .038, look, skip="lr")
    if timber:
        leaf.slab([(.074, .258), (.14, .258), (width - .058, .695), (width - .058, .752),
                   (width - .12, .752), (.074, .31)], -.001, .023, look, back=True)
        count = max(2, round((width - .132) / (.095 if style == "ledged" else .12)))
        for k in range(count):
            u = .074 + (width - .132) * (k + .5) / count
            top = .93 + .053 * math.sin(math.pi * u / width)
            if style == "ledged":
                half = (width - .132) / count / 2 - .002
                leaf.box(u - half, u + half, -.043, -.023, .08, .952, look)
            elif style == "crown":
                top = .934 + .14 * math.sin(math.pi * (u - .074) / (width - .132))
                leaf.box(u - .041, u + .041, -.043, -.023, .09, top, look)
            else:
                leaf.slab([(u - .04, .091), (u + .04, .091), (u + .04, top), (u, top + .043), (u - .04, top)],
                      -.043, -.023, look, back=True)
            for z in (.22, .79):
                if u > .21:
                    _bolt(leaf, u, -.043, z)
    else:
        for z in (.09, .939):
            leaf.box(.074, width - .058, -.016, .016, z, z + .03, look)
        count = max(3, math.ceil((width - .132) / .11))
        for k in range(count):
            u = .074 + (width - .132) * (k + .5) / count
            for z0, z1 in ((.12, .182), (.258, .752), (.828, .939)):
                leaf.box(u - .008, u + .008, -.008, .008, z0, z1, look, skip="ud")
        if style == "hoops":
            n = max(2, round((width - .132) / .12))
            r = (width - .132) / (2 * n) - .005
            for j in range(n):
                c = .074 + (width - .132) * (j + .5) / n
                leaf.tube([(c + r * math.cos(k * math.pi / 10), 0, .969 + r * math.sin(k * math.pi / 10))
                           for k in range(11)], .005, IRON, 6)
    m.add(leaf, (x, y, 0), (math.cos(angle), math.sin(angle)))
    m.box(b - .074, b - .025, y - .064, y - .046, .648, .661, IRON)
    m.box(b - .074, b - .025, y - .068, y - .064, .648, .682, IRON)
    _hinges(m, x, y, angle, width, slot, timber, retract=bool(choices))


def _pier_hardware(m, h, start, end, y, left, right):
    """British garden_wall in gb.py supplies two ajar sunrise leaves on brick piers."""
    if end - start < .39:
        return
    keep = m.tag
    m.tag = h.slot("plot") * STEP + WHAT["hinge"]
    y += .215 / 2
    for there, x, side in ((left, start - .02, -1), (right, end + .02, 1)):
        if not there:
            continue
        angle = math.radians(24 + 20 * h.number(f"gate{side}"))
        straps = Mesh(m.tag)
        for z in (.16, .92):
            # Plate on the pier's inner face and pin in the gap to the stile.
            a, b = sorted((x - side * .02, x))
            m.box(a, b, y - .021, y + .021, z - .048, z - .025, IRON)
            m.lathe([(.009, z - .048), (.009, z + .036)], PIN, (x, y), 10)
            straps.lathe([(.014, z - .025), (.014, z + .025)], IRON)
            straps.box(-.005, .012, -.025, -.01, z - .018, z + .018, IRON)
            straps.box(.012, .16, -.025, -.02, z - .014, z + .014, IRON)
            for u in (.038, .132):
                _bolt(straps, u, -.025, z)
        straps.box(.55, .599, -.03, -.02, .44, .50, IRON)
        if side > 0:
            straps.box(.53, .636, -.04, -.03, .467, .48, PIN)
            _bolt(straps, .564, -.04, .474)
        else:
            straps.box(.562, .582, -.046, -.03, .452, .466, IRON)
        m.add(straps, (x, y, 0), (side * math.cos(angle), math.sin(angle)))
    m.tag = keep


def _wood(h):
    return ("frame", "timber white") if h.number("fence") < .6 else ("beam", "timber oak")


def _boundary(m, h, a, b, y, section):
    """One infill between posts. The shortest return takes a single solid stop."""
    length = b - a
    if section in ("piers", "stops"):
        width = .33 if section == "piers" else .38
        count = max(1, math.ceil((length - width) / 2.4))
        if length < 2 * width + .15:
            width, count = length, 0
        pitch = (length - width) / max(1, count)
        for j in range(count + 1):
            x = a + pitch * j
            start = len(m.V)
            m.box(x, x + width, y, y + .33, -.18, .97, WALL, skip="du")
            # A tall pier must keep the same horizontal beds as its panels.
            for k in range(start, len(m.V)):
                u, v, z = m.V[k]
                m.UV[k] = (u + v, z)
            _coping(m, x - .012, x + width + .012, y, .97, .33)
            if j < count:
                if section == "stops":
                    hedge(m, h, x + width, x + pitch, y + .045)
                else:
                    m.box(x + width, x + pitch, y + .11, y + .22, -.18, .62, WALL, skip="du")
                    _coping(m, x + width, x + pitch, y + .11, .62, .11)
        return
    if section == "bars":
        m.box(a, b, y, y + .22, -.18, .39, WALL, skip="du")
        _coping(m, a, b, y, .39, .22)
        n = max(1, math.ceil(length / 1.65))
        for j in range(n + 1):
            x = a + .028 + (length - .056) * j / n
            m.box(x - .018, x + .018, y + .092, y + .128, .445, 1.074, IRON)
            if h.close:
                m.lathe([(.036, .464), (.036, .484), (.023, .494)], PIN, (x, y + .11), 8)
        m.box(a, b, y + .087, y + .133, 1.074, 1.104, IRON)
        if h.full:
            for j in range(n):
                span = (length - .056) / n
                k = max(1, math.ceil(span / .11))
                for r in range(1, k):
                    x = a + .028 + span * (j + r / k)
                    m.box(x - .008, x + .008, y + .102, y + .118, .45, 1.074, IRON, skip="du")
        return
    wood = _wood(h)
    if section == "pales":
        hedge(m, h, a, b, y + .29)
    count = max(1, math.ceil(length / 1.8))
    pitch = (length - .10) / count
    for j in range(count + 1):
        x = a + .05 + pitch * j
        if h.full:
            _posts(m, x, y + .086, 1.035, wood)
        else:
            m.box(x - .046, x + .046, y + .04, y + .132, -.20, 1.06, wood)
        if j == count:
            break
        lo, hi = x + .046, x + pitch - .046
        if not h.full:
            if section in ("lap", "stagger"):
                m.box(lo, hi, y + .04, y + .12, .06, 1, wood)
            else:
                for z in (.24, .78):
                    m.box(lo, hi, y + .055, y + .10, z, z + .06, wood)
            continue
        wire = section == "chestnut"
        levels = (.18, .52, .85) if wire else (.24, .78)
        for z in levels:
            if wire:
                for offset in (.059, .105):
                    m.tube([(lo, y + offset, z), (hi, y + offset, z)], .003, PIN, 5)
            else:
                m.box(lo, hi, y + .055, y + .10, z, z + .07, wood, skip="lr")
        n = max(1, round((hi - lo) / dict(stagger=.077, lap=.10, pales=.12, chestnut=.093)[section]))
        step = (hi - lo) / n
        for k in range(n):
            u = lo + k * step
            c = u + step / 2
            if section == "lap":
                # A tapered board in plan, pitched to lap the next by 25 mm.
                end = min(hi, u + step + .025)
                m.plank((u, y + .051), (end, y + .031), -.009, .004, .06, 1, wood)
                for z in levels:
                    m.box(u + .01, u + .027, y + .046, y + .055, z + .02, z + .05, wood)
                face = y + .039
                c = u + .019
            elif wire:
                m.slab([(c - .023, .04), (c + .023, .04), (c + .018, .987),
                        (c - .016, 1.025)], y + .062, y + .102, wood, back=True)
            else:
                side = section == "stagger" and k % 2
                face = y + (.10 if side else .035)
                half = min(.0475 if section == "stagger" else .035, c - lo - .001, hi - c - .001)
                m.slab([(c - half, .06), (c + half, .06), (c + half, .967),
                        (c, 1.), (c - half, .967)], face, face + .020, wood, back=True)
            if h.close and not wire and (section != "stagger" or k % 2 == 0):
                for z in levels:
                    _bolt(m, c, face, z + .035, .004)


def front(house) -> Mesh | None:
    """The strip between the main front and the street, in the building's frame."""
    b = house.b
    deep = float(b.plot.get("front", 0.0) or 0.0)
    word = b.plot.get("fence", "none")
    choices = constructions(b)
    boundary = choices.get("boundary", "-") if word in ("timber", "hedge", "low wall", "iron") else "-"
    gated = word in ("timber", "low wall", "wall", "iron", "mesh") and (house.close or bool(choices))
    p = b.parts[0] if b.parts else None
    if not p or deep < .8 or house.level < 1:
        return None
    m = Mesh(house.slot("plot") * STEP + WHAT["path"])
    x0, y0, x1, _y1 = S.bbox(p.outline)
    y = y0 - deep + .06
    doors = []
    feet = {}
    if choices.get("step", "-") != "-":
        # Read the actual approach after the door, its side lights and free
        # returns have been fitted. A narrow jamb may rule out the wider step.
        for put in house.puts:
            if put.key[0] != "door":
                continue
            pack = put.pack
            take = np.repeat(pack.tag == WHAT["step"], pack.N)
            if take.any():
                v = pack.V[take]
                feet[house.slots[put.tag // STEP]] = put.at[1] + min(
                    v[:, 0] * put.scale[0] * put.d[1] + v[:, 1] * put.d[0])
    for i, w in enumerate(p.walls):
        if w.role != "front" or i >= len(p.outline):
            continue
        d, o = S.direction(S.edges(p.outline)[i]), S.outward(S.edges(p.outline)[i])
        if o[1] > -.95:
            continue
        for q in house.openings(p, i):
            if q.kind in ("door", "gate") and q.storey == 0:
                a = p.outline[i]
                doors.append((a[0] + d[0] * q.u0, a[0] + d[0] * q.u1, a[1], q.kind, q.z0, q.slot(p.id, i)))
    porch = house.items.get("closed_porch")
    if porch:
        ends = porch["detail"].get("front_door")
        if ends:
            a, c = ends
            part = next(p for p in b.parts if p.id == porch["part"])
            doors.append((a[0], c[0], (a[1]+c[1])/2, "door", part.base, ""))
    gaps, walks = [], []
    for a, c, wall, kind, rise, slot in doors:
        e = .12 if kind == "door" else .25
        a, c = max(x0 + .1, min(a, c) - e), min(x1 - .1, max(a, c) + e)
        gaps.append((a, c))
        foot = wall - (.45 if kind == "door" else .05)
        approach = next((item for key, item in house.items.items() if key in ("door_steps", "ramp")
                         and abs(item["outline"][2][1]-wall) < .01
                         and item["outline"][0][0] <= (a+c)/2 <= item["outline"][1][0]), None)
        landing = slot in feet and feet[slot] < wall - .38
        if kind == "door" and (boundary != "-" or gated or landing or house.close or porch or approach or house.removed("door_steps")):
            if house.removed("door_steps") and not porch:
                rise = 0.
            foot = wall - (.30 * max(1, round(rise / .18)) + .05 if rise >= .03 else .012)
            if landing:
                foot = feet[slot] - .005
            if approach:
                foot = approach["outline"][0][1]
            # A shallow porch may put the step on the boundary itself.
            foot = max(foot, min(y + .06, wall - .012))
            if foot - y > .23:
                walks.append((a, c, foot - y))
        n = max(1, round((foot - (y - .06)) / .5)) if house.full and len(doors) < 4 else 1
        for k in range(n):
            ya, yb = y - .06 + (foot - y + .06) * k / n, y - .06 + (foot - y + .06) * (k + 1) / n
            g = .008 if house.full else 0.0
            m.box(a, c, ya + g, yb - g, -.06, .035, STONE, skip="d")
    if word in ("none", ""):
        return m if m.N else None
    fn = find("fence", word, house.said)
    if fn is None:
        return m
    at = x0
    m.tag = house.slot("plot") * STEP + WHAT["fence"]
    for a, c in sorted(gaps) + [(x1, x1)]:
        if a - at > .3:
            start, end = at + (.02 if at > x0 else 0.0), a - (.02 if a < x1 else 0.0)
            if boundary == "-":
                fn(m, house, start, end, y, at > x0, a < x1)
            else:
                _boundary(m, house, start, end, y, boundary)
            if house.close and word == "garden wall":
                _pier_hardware(m, house, start, end, y, at > x0, a < x1)
        at = max(at, c)
    if gated or boundary != "-":
        for a, c, clearance in walks:
            if .93 < c - a < 1.85 and a - x0 > .3 and x1 - c > .3 and not any(
                    u < c + .32 and v > a - .32 and (u, v) != (a, c) for u, v in gaps):
                m.tag = house.slot("plot") * STEP + WHAT["fence"]
                _gate(m, house, a, c, y, word, clearance, choices)
    return m


def low_wall(m, h, a, b, y, *_ends) -> None:
    m.box(a, b, y, y + .22, -.2, .55, WALL, skip="d")
    if h.close:
        _coping(m, a, b, y, .55, .22)
    else:
        m.box(a - .02, b + .02, y - .03, y + .25, .55, .62, STONE)


def wall(m, h, a, b, y, *_ends) -> None:
    m.box(a, b, y, y + .24, -.2, 1.75, WALL, skip="d")
    if h.close:
        _coping(m, a, b, y, 1.75, .24)
    else:
        m.box(a - .02, b + .02, y - .04, y + .28, 1.75, 1.84, STONE)


def _coping(m, a, b, y, z, width):
    from .around import section
    count = max(1, round((b - a) / .55))
    w = (b - a) / count
    for j in range(count):
        x = a + w * j
        section(m, x + .003, x + w - .003,
                [(y + width + .03, z), (y - .03, z), (y - .03, z + .051),
                 (y + width / 2, z + .077), (y + width + .03, z + .051)], STONE)


def kerb(m, h, a, b, y, *_ends) -> None:
    m.box(a, b, y, y + .1, -.15, .1, STONE, skip="d")


def hedge(m, h, a, b, y, *_ends) -> None:
    """A clipped hedge: a body with an uneven skin, close by leaves on it."""
    top, d = 1.05, .5
    step = .16 if h.full else .8
    n, k = max(1, round((b - a) / step)), (7 if h.full else 1)

    def bump(x, z, s):
        return .035 * math.sin(x * 9.1 + z * 5.3 + s) + .025 * math.sin(x * 21.7 - z * 17.0 + 2 * s)

    def grid(f, g, nx, nz, flip=False):
        P = [[f(i / nx, j / nz) for i in range(nx + 1)] for j in range(nz + 1)]
        for j in range(nz):
            for i in range(nx):
                q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
                m.face(q[::-1] if flip else q, ("plant", "hedge"), smooth=True)
    L = b - a
    s = h.number("hedge") * 9
    grid(lambda u, v: (a + L * u, y + bump(a + L * u, v, s), top * v - .02), None, n, k)
    grid(lambda u, v: (a + L * u, y + d + bump(a + L * u, v, s + 4), top * v - .02), None, n, k, True)
    grid(lambda u, v: (a + L * u, y + bump(a + L * u, 1, s) * (1 - v) + (d + bump(a + L * u, 1, s + 4)) * v, top - .02 + (.05 * math.sin(v * math.pi) if h.full else 0)), None, n, 2 if h.full else 1)
    for x, flip in ((a, True), (b, False)):
        grid(lambda u, v, x=x: (x, y + bump(x, v, s) * (1 - u) + (d + bump(x, v, s + 4)) * u, top * v - .02), None, 2 if h.full else 1, k, flip)
    if h.close:
        # Break the clipped silhouette on both returns beside a path.
        for x in (a,b):
            _leaves(m,x-.025,x+.025,y,y+d,.05,top,380,7,.035,("plant","hedge"))
        for j in range(max(1,round(L/.18))):
            x = a+.18*j
            _leaves(m,x,min(b,x+.18),y,y+d,top-.03,top+.035+bump(x,1,s),90,j,.038,("plant","hedge"))
    if h.full:
        _leaves(m, a, b, y - .05, y + .03, .02, top + .02, min(4500, int(L * 420)), 5, .03, ("plant", "hedge"))
        _leaves(m, a, b, y, y + d, top - .04, top + .06, min(1800, int(L * 180)), 8, .03, ("plant", "hedge"))


def iron(m, h, a, b, y, *_ends) -> None:
    """Bars with points on a low stone kerb."""
    look = ("frame", "iron black")
    m.box(a, b, y, y + .18, -.15, .28, STONE, skip="d")
    for z in (.42, 1.1):
        m.box(a, b, y + .075, y + .105, z, z + .035, look)
    if not h.full:
        for y1, p, q in ((y + .08, a, b), (y + .1, b, a)):
            m.face([(p, y1, .28), (q, y1, .28), (q, y1, 1.26), (p, y1, 1.26)], ("panel", "bars iron black"), [(0, 0), (b - a, 0), (b - a, 1), (0, 1)])
        return
    if h.close:
        posts = max(1, math.ceil((b - a) / 1.8))
        for k in range(posts + 1):
            x = a + .03 + (b - a - .06) * k / posts
            m.box(x - .023, x + .023, y + .067, y + .113, .28, 1.22, look)
            m.lathe([(.045, .28), (.045, .306), (.031, .316)], look, (x, y + .09))
    step = .13
    n = max(1, round((b - a - .06) / step))
    for k in range(n + 1):
        x = a + .03 + (b - a - .06) * k / n
        m.box(x - .009, x + .009, y + .081, y + .099, .28, 1.2, look, skip="ud")
        m.lathe([(.02, 1.2), (0.0, 1.3)], look, (x, y + .09), 4, smooth=False)


def timber(m, h, a, b, y, *_ends) -> None:
    look = _wood(h)
    n = max(1, round((b - a) / 1.8))
    for k in range(n + 1):
        x = a + .05 + (b - a - .1) * k / n
        if h.close:
            _posts(m, x, y + .086, 1.035, look)
        else:
            m.box(x - .045, x + .045, y + .04, y + .13, -.2, 1.05, look, skip="d")
    for z in (.3, .75):
        m.box(a, b, y + .02, y + .04, z, z + .08, look)
    k = max(1, round((b - a) / (.13 if h.full else .3)))
    w = .04 if h.full else .09
    for j in range(k):
        x = a + (b - a) * (j + .5) / k
        if h.close:
            for z in (.34, .79):
                _bolt(m, x, y, z, .0045)
            if h.b.care in ("old", "run down") and h.number(f"pale/{x:.3f}") < .2:
                m.box(x - w, x + w, y, y + .02, .06, .975, ("beam", "timber brown"))
                continue
        m.slab([(x - w, .06), (x + w, .06), (x + w, .95), (x, 1.0), (x - w, .95)], y, y + .02, look, back=True)


def mesh_fence(m, h, a, b, y, *_ends) -> None:
    look = ("frame", "steel green")
    n = max(1, round((b - a) / 2.5))
    for k in range(n + 1):
        x = a + .03 + (b - a - .06) * k / n
        m.box(x - .025, x + .025, y + .03, y + .08, -.2, 1.55, look, skip="d")
    k = max(1, round((b - a) / (.05 if h.full and b - a < 14 else .25)))
    for j in range(k):
        x = a + (b - a) * (j + .5) / k
        if h.close:
            m.box(x - .0025, x + .0025, y + .042, y + .047, .05, 1.5, look)
            continue
        m.face([(x - .003, y + .05, .05), (x + .003, y + .05, .05), (x + .003, y + .05, 1.5), (x - .003, y + .05, 1.5)], look)
    for z in (.05, .5, 1.0, 1.48):
        m.box(a, b, y + .047, y + .057, z, z + .012, look)


PIECES = {"fence/low wall": low_wall, "fence/wall": wall, "fence/kerb": kerb, "fence/hedge": hedge, "fence/iron": iron, "fence/timber": timber, "fence/mesh": mesh_fence}
