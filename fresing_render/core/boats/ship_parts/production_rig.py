"""0890e5 · permanent swivel, alternative riser porch, and service cranes. Heights from weather deck."""
import math

import manifold3d as m3
import numpy as np

from .. import dredge_gear as D, fit as F, reeve as R, ship_kit as K
from ..hull import arrays
from ..production import Drawing, angles
from ..model import Move


def _annulus(g, name, mat, x, r, inside, z, h):
    n = g.v.pick(64, 24, 10)
    shape = m3.CrossSection.circle(r, n) - m3.CrossSection.circle(inside, n)
    g.parts.append(K.part(name, mat, *arrays(shape.extrude(h).translate((x, 0, z))), 32))


def turret(g, p):
    x, r, base = p.turret, p.radius, -p.depth
    # Fixed with the chain table. No line attached to this assembly also attaches to the ship.
    first = len(g.parts)
    _annulus(g, "CHAIN TABLE", "worn", x, .88 * r, .60 * r, base - 2, 1.8)
    _annulus(g, "TURRET", "steel", x, .75 * r, .68 * r, base - .3, p.depth + 4.65)
    if g.v.near:
        _annulus(g, "INNER RACE", "worn", x, r * .93, .73 * r, base + 6, .75)
        for t in angles(24):
            u, y = x + .865 * r * math.cos(t), .865 * r * math.sin(t)
            g.post("ROLLER", "steel", u, y, base + 6.75, base + 7.25, .42)
        for t in angles(3):
            for d in (-.157, 0, .157):
                u, y = x + .75 * r * math.cos(t + d), .75 * r * math.sin(t + d)
                g.post("CHAIN STOPPER", "workgear", u, y, base - 2.4, base - 2, .54)
        for t in angles(8):
            u, y = x + .73 * r * math.cos(t), .73 * r * math.sin(t)
            g.post("CAGE", "signal", u, y, 4.25, 15.5, .28)
        for h in (4.5, 10, 15.5):
            _annulus(g, "RING WALK", "ochre", x, .85 * r, .60 * r, h - .28, .28)
            for k in (.55, 1.1):
                g.ring("TOP RAIL", "yellow", x, 0, h + k, .84 * r, .042)
            for t in angles(16):
                g.post("STANCHION", "yellow", x + .84 * r * math.cos(t), .84 * r * math.sin(t), h, h + 1.1, .045, 6)
        for j, t in enumerate(angles(9 if r == 8 else 12)):
            c, s = math.cos(t), math.sin(t)
            u, y = x + .48 * r * c, .48 * r * s
            g.post("GUIDE", "steel_blue", u, y, base - 1.8, 4.55, .375)
            g.post("HANG OFF", "yellow", u, y, 4.55, 4.85, .56)
            if j < (8 if r == 8 else 10):
                g.post("BEND LIMITER", "black", u, y, base - 5, base - 1.8, .315)
                g.run("RISER PIPE", [(u, y, 4.85), (u, y, 7.6), (x + .85 * c, .85 * s, 7.6)], .2)
                g.post("ACTUATOR", "red", u, y, 5.45, 6.2, .31)
    g.post("INNER PASSAGES", "steel", x, 0, 4, 31, 1.15, 36)
    for t in angles(4):
        g.beam("SPIDER", "signal", (x, 0, 4.3), (x + .7 * r * math.cos(t + .2), .7 * r * math.sin(t + .2), 4.3), .42)
    for q in g.parts[first:]:
        q.node = "turret"
    g.moves["turret"] = Move((x, 0, 0), free=True, title="Turret relative to hull")
    # Outer races and outlets follow the ship.
    if g.v.near:
        _annulus(g, "OUTER RACE", "steel", x, r + .2, .81 * r, base + 7.25, .7)
        _annulus(g, "GUIDE SHOES", "worn", x, r + .2, .79 * r, -.5, .8)
    for j in range(7):
        z = 17.5 + 2 * j
        _annulus(g, "SWIVEL", "silver" if j % 2 else "yellow", x, 1.84, 1.17, z, 1.8)
        if g.v.close:
            g.ring("JOINT BAND", "steel", x, 0, z + .18, 1.84, .08)
    for s in (-1, 1):
        for u in (-4, 4):
            g.beam("GANTRY", "upper", (x + u, s * (r + 2), 0), (x + u, s * (r + 2), 33.5), .79)
        g.beam("CROSSHEAD", "upper", (x + 4 * s, -r - 2, 33.5), (x + 4 * s, r + 2, 33.5), .85)
        if g.v.near:
            for j in range(5):
                d = 4 * (-1) ** j
                g.beam("BRACE", "silver", (x + d, s * (r + 2), 6.6 * j), (x - d, s * (r + 2), 6.6 * j + 6.6), .3)
    g.beam("SUSPENSION", "upper", (x - 4, 0, 33.5), (x + 4, 0, 33.5), .6)
    _annulus(g, "HANGER", "steel", x, 1.65, 1.26, 31.3, 2.2)
    for s in (-1, 1):
        g.post("SUSPENSION BAR", "steel", x + s * 1.58, 0, 30.95, 31.35, .15)
    if g.v.near:
        for i, y in enumerate((0, -1.65, 1.65)):
            z = 18.4 + 2 * i
            g.run("SWIVEL PIPE", [(x - 1.74, 0, z), (x - 4, 0, z), (x - 8, y, z),
                                   (p.last + 2 + i, y, z), (p.last + 2 + i, y, p.rise + 11), (p.last, y, p.rise + 11)], .25)
        for y in (-2.4, 2.4):
            g.post("OUTLET STAND", "yellow", p.last + 3, y, 0, 23, .23)
        for i in range(3):
            g.box("OUTLET SHOE", "steel", (p.last + 3, 0, 6 + 5 * i), (.45, 5, .24))


def balcony(g, p):
    b = p.beam / 2
    x = p.middle
    y = b + 3
    for s in (-1, 1):
        for end in (-1, 1):
            u = p.first + 10 if end < 0 else p.last - 10
            g.box("CHAIN SHELF", "ochre", (u, s * (b + 1), .6), (16, 5, 1.2))
            if g.v.near:
                for i in range(-2, 3):
                    a = u + i * 3
                    g.rod("FAIRLEAD", "workgear", (a - .55, s * (b + 3.5), 2.55), (a + .55, s * (b + 3.5), 2.55), 1.3, 24)
                    g.box("STOPPER JAW", "steel", (a, s * (b + 1), 1.65), (1.45, 1.55, 1))
                    g.beam("SHELF WEB", "ochre", (a, s * (b - 1.5), -4), (a, s * (b + 3), 0), .54)
                    if i == 0:
                        for k in (-.49, .49):
                            g.post("JACK", "yellow", a + k, s * (b + 1), 2, 4.5, .17)
                            g.post("PISTON", "chrome", a + k, s * (b + 1), 4.5, 5.7, .12)
                        g.box("GRIP", "worn", (a, s * (b + 1), 5.7), (1.4, .5, .4))
    g.box("BALCONY", "signal", (x, b + .65, .3), (54, 2.8, .6))
    g.box("EDGE", "yellow", (x, b + 4.3, .3), (54, 1, .6))
    if not g.v.near:
        for i in (-1, 0, 1):
            g.box("BALCONY WEB", "ochre", (x + 24 * i, b + 2.4, .26), (1.6, 4.65, .52))
            g.post("RISER", "black", x + 24 * i, y, -p.depth, .94, .36)
        return
    g.many += K.guard([(x - 27, b + 4.72, .6), (x + 27, b + 4.72, .6)])
    for i in range(24):
        u = x + (i - 11.5) * 2.2
        g.box("HANG OFF", "steel", (u, y, .26), (1.6, 2.36, .52))
        g.post("COLLAR", "steel_blue", u, y, .52, .94, .64)
        if i % 3 == 0:
            g.beam("ARM", "ochre", (u - 1, b - 1, -5), (u - 1, b + 4.5, .3), .55)
        if i < 20:
            g.post("BEND LIMITER", "steel_blue", u, y, -4.5, .05, .37)
            g.post("RISER", "black", u, y, -p.depth, -4.5, .235)
            group = 0 if i < 12 else 1 if i < 16 else 2
            z = 3.3 + group * 1.2
            g.run("RISER PIPE", [(u, y, .93), (u, y, z), (u, b + 1, z)], .21)
            g.post("ISOLATION", "red", u, y, 1.5, 2, .34)
    for u in np.arange(x - 24, x + 26, 6):
        g.post("MANIFOLD SUPPORT", "yellow", u, b + 1, .6, 2.98, .18)
    # Separate headers. The forward (shortest) one returns injection water.
    for i, (start, lane) in enumerate(((0, 0), (12, -1.65), (16, 1.65))):
        h = p.rise + 11
        u = x + (start - 11.5) * 2.2
        a, z = p.last + 2 + i * 1.7, 3.3 + i * 1.2
        g.run("BALCONY PIPE", [(u, b + 1, z), (a, b + 1, z), (a, lane, z), (a, lane, h), (p.last, lane, h)], .285)


def crane(g, p, s, working):
    """The port crane can work outboard. Rotate the machinery, drums and reeving as one."""
    span = 32 if p.n > 4 else 24
    x = p.first + .31 * (p.last - p.first) if s == 1 else p.first + .77 * (p.last - p.first)
    y = s * p.crane_y
    g.post("PEDESTAL", "yellow", x, y, 0, 26.5, 1.53, 36)
    g.post("SLEW RING", "worn", x, y, 26.5, 27, 1.94, 32)
    rest = x + s * (span - 7)
    g.post("TRESTLE", "yellow", rest, y, 0, 28.9, .51)
    g.box("KEEPER", "black", (rest, y, 29.01), (1.1, 2.7, .22))
    if g.v.close:
        g.parts += F.ladder((x - 1.68, y, .3), (x - 1.68, y, 26.3), .56, "yellow")
        for a in angles(12):
            g.beam("TOE", "yellow", (x + 2 * math.cos(a), y + 2 * math.sin(a), 0), (x + 1.45 * math.cos(a), y + 1.45 * math.sin(a), 2.3), .22)
    q = Drawing(g.v)
    q.box("ROTATING BED", "yellow", (-1.6, 0, -2.52), (8.2, 5.2, .96))
    q.box("MACHINERY", "ochre", (-4.2, 0, -.54), (3, 4.5, 3))
    q.box("CAB", "yellow", (.5, 2, -1.45), (2.5, 1.65, 1.22))
    q.box("CAB GLASS", "glass", (.5, 2, -.06), (2.48, 1.64, 1.56))
    q.box("CAB ROOF", "yellow", (.5, 2, .78), (2.65, 1.73, .14))
    elevation = 43 if working else 0
    rot = D.about((0, -1, 0), elevation)
    nose = rot @ [span, 0, 0]
    for i in range(4):
        a, b = i / 4, (i + 1) / 4
        q.parts += K.lattice("BOOM", "red" if i % 2 else "white", a * nose, b * nose, 2.4 - a, 2.4 - b, 4, .145)
    q.rod("HEEL PIN", "worn", (0, -1.3, 0), (0, 1.3, 0), .18)
    for t in (-1, 1):
        q.beam("DRUM BED", "yellow", (-2, t * 1.08, -2.05), (-2, t * 1.08, 2.28), .26)
        q.rod("WINCH SHAFT", "steel", (-2, 0, 2.2), (-2, t * 1.84, 2.2), .18)
        for i in (-2.4, 1.5):
            q.beam("A FRAME", "yellow", (i, t * 1.5, -2.1), (0, t * 1.45, 10.5), .29)
        q.box("HEEL LUG", "yellow", (0, t * 1.05, -1), (.75, .21, 2.45))
    q.rod("CROSS SHAFT", "steel", (0, -1.7, 10.5), (0, 1.7, 10.5), .16)
    # Both ends of the lattice close onto the pins. Lift the entire head, including the
    # pendant lugs, in the same frame as the chords. Only the hook hangs vertically.
    head = rot @ [span + 3.78, 0, 1.34]
    for end, half in ((0, 1.2), (span, .7)):
        for t in (-1, 1):
            q.beam("END FRAME", "yellow", rot @ [end, half * t, -half], rot @ [end, half * t, half], .28)
        q.beam("PIN BEARER", "yellow", rot @ [end, -half, 0], rot @ [end, half, 0], .29)
    for t in (-1, 1):
        q.beam("NOSE CHEEK", "yellow", nose + [0, .55 * t, 0], head + [0, .55 * t, 0], .24)
        q.beam("HEAD STAY", "red", rot @ [span, .7 * t, -.7], head + [0, .55 * t, 0], .2)
    if g.v.near:
        for t in (-1, 1):
            a = np.array([0, 1.45 * t, 10.5])
            b = rot @ [span, 1.45 * t, .7]
            q.rod("PENDANT PIN", "steel", rot @ [span, .68 * t, .7], b, .112)
            u = (a - b) / np.linalg.norm(a - b)
            moving = b + 6 * u
            q.rod("PENDANT", "steel", b, moving, .055)
            q.rod("BRIDLE PIN", "worn", moving - [0, .32, 0], moving + [0, .32, 0], .095)
            # Six parts between fixed and travelling sets, with a clamped end at the crosshead.
            drum = (-1.82, 2, 1.45 * t, .64, -1)
            stops = [drum]
            q.rod("LUFF DRUM", "worn", (-1.82, t * 1.45 - .38, 2), (-1.82, t * 1.45 + .38, 2), .63, 36)
            for i in range(6):
                w = moving if i % 2 else a
                lane = a[1] + (i - 2.5) * .075
                stops.append((w[0], w[2], lane, .34, -1))
                q.parts += R.sheave((w[0], lane, w[2]), (0, 1, 0), .34, .012, .064)
            stops.append((0, 10.16, a[1] + .24, 0, 0))
            path = R.path(stops)
            q.parts += R.rope("LUFF WIRE", path, .012) + R.socket(path[-1], path[-2] - path[-1], .016)
        u, _, h = head
        q.rod("MAIN DRUM", "worn", (-2, -.7, 2.2), (-2, .7, 2.2), .734, 36)
        q.rod("HEAD PIN", "steel", (u, -.74, h), (u, .74, h), .12)
        path = R.path([(-2, 2.2, -.3, .75, -1), (u, h, -.3, .4, -1), (u, h - 5, -.1, .4, -1),
                       (u, h, .1, .4, -1), (u, h - 5, .3, .4, -1), (u - .4, h, .45, 0, 0)])
        q.parts += R.rope("MAIN WIRE", path, .014) + R.socket(path[-1], path[-2] - path[-1], .018)
        for lane in (-.3, .1):
            q.parts += R.sheave((u, lane, h), (0, 1, 0), .4, .014, .085)
        q.parts += R.hook_block((u, -.1, h - 5), .4, .085, .014, 1.8)[0]
        q.parts += R.sheave((u, .3, h - 5), (0, 1, 0), .4, .014, .085)
        q.rod("TRAVELLING PIN", "steel", (u, -.32, h - 5), (u, .48, h - 5), .095)
    else:
        q.rod("PENDANT", "steel", (0, 0, 10.5), head, .09)
        q.post("MAIN WIRE", "steel", head[0], 0, head[2] - 5, head[2], .055)
    turn = D.about((0, 0, 1), 90 if working else 0 if s > 0 else 180)
    g.parts.extend(part.moved(turn, (x, y, 30)) for part in q.parts)
