"""Parts for the classic van (task 0887i): bright bumpers, with guards too, other round lamps, other grilles, a spare wheel on the nose. Drawn with what the van itself is
drawn with (``vans_new/_classic_things.py``). The slots' outlines say which of the two faces it is: the parts read it there."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..chassis._kit import Bench
from ..kit import circle, plate, rbox, revolve, rounded
from ..parts import facing, lamp_over, number_plate, tagged
from ..slots import Part, on_surface, panel
from ..spec import Field, Option
from ..van_kit import FRONT, grown, soft_box, solid, prism, cross, through
from ..vans_new import _classic_things as X

# the bumpers' line, half of it from the middle: (out of the slot's zero, across)
FRONT_LINE = {"split": ((.098, 0), (.094, .104), (.088, .208), (.072, .316), (.047, .425), (.002, .536), (-.070, .634), (-.161, .711), (-.262, .767), (-.365, .807), (-.468, .832)),
              "curved": ((.071, 0), (.069, .098), (.067, .197), (.060, .300), (.048, .406), (.027, .517), (-.016, .630), (-.106, .722), (-.231, .761), (-.348, .782), (-.453, .800))}
REAR_LINE = {"split": ((-.117, 0), (-.117, .087), (-.115, .176), (-.113, .266), (-.110, .359), (-.106, .458), (-.099, .569), (-.066, .689), (.014, .786), (.129, .840), (.251, .857)),
             "curved": ((-.088, 0), (-.088, .090), (-.087, .181), (-.085, .274), (-.081, .371), (-.077, .474), (-.069, .588), (-.031, .704), (.051, .794), (.163, .843), (.288, .858))}
METAL = Field("finish", "Finish", (Option("chrome", "Chromed", 4), Option("cream", "Painted white", 2), Option("body", "In the van's colour", 1), Option("black", "Black", .3)))


def line(half, near):
    """The whole line and its level normals, from the right end round to the left one."""
    h = np.array(half, float)
    P = np.concatenate([h[:0:-1] * [1, -1], h])
    P = through([(x, y, 0.0) for x, y in P], .030 if near == 2 else .130) if near else np.column_stack([P[::2], 0 * P[::2, 0]])
    d = np.gradient(P, axis=0)
    N = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1)
    return P, N / np.linalg.norm(N, axis=1, keepdims=True) * (1 if half[0][0] > half[-1][0] else -1)


def bumper(rear, guards):
    def make(v):
        b = Bench(v)
        wide = max(p[0] for p in v.outline)
        face = "split" if (wide > .86 if not rear else wide < .905) else "curved"
        P, N = line((REAR_LINE if rear else FRONT_LINE)[face], v.pick(2, 1, 0))
        if rear:                                                                                 # (as in the van's own: from the right end to the left)
            assert P[0, 1] < 0
            N = N * (1 if N[len(N) // 2, 0] < 0 else -1)
        kind = getattr(v, "guard", "") if guards else ""
        name = "REAR BUMPER" if rear else "FRONT BUMPER"
        b.add(*X.blade(P, N, name, v.finish, v.pick(2, 1, 0), "ends" if rear else "mid" if face == "curved" else "all", .112 if face == "split" else .130, "black" if v.strip == "rubber" else "", kind))
        if rear:
            at, look = REFLEX[face], (-1.0, 0, 0)
            p = tagged(revolve("REFLECTOR DISC", "lens_red", [(0, .008), (.021, .007), (.025, 0)], 16 if v.near else 6, "x").moved(X.turned(look), at), "reflector.L", "face")
            b.pair([p], [lamp_over("reflector.L", "reflector_red", [p], look)])
        else:
            b.add(*number_plate(np.array([float(P[:, 0].max()) + .034 + (.012 if kind else 0.0), 0, .003]), np.array([1.0, 0, 0])))
        return b.done()
    return make


REFLEX = {"split": (.014, .600, .100), "curved": (.008, .600, .126)}                                # where its reflectors sit, from the slot's middle
GUARD = Field("guard", "Guards", (Option("bar", "Overriders and a rail", 2), Option("posts", "Overriders", 2)))
STRIP = Field("strip", "Strip", (Option("none", "None", 3), Option("rubber", "Rubber strip", 1)))


# --------------------------------------------------------------------------------------------- headlamps
def older(v):
    return max(p[1] for p in v.outline) > .20


def lamps(kind):
    def make(v):
        b, near = Bench(v), v.near
        old = older(v)
        c, r = (np.array([.0118, 0, -.005]), .108) if old else (np.array([.0096, 0, .002]), .090)
        look = (1, .30, .05) if old else (1, .16, .03)
        names = ("dipped.L", "main.L")
        if kind == "yellow":
            got, lit = X.round_head(c, r, names, housing=.09 if old else .17, ring=v.ring, look=look, fine=v.close)
            got = [replace(p, mat="glass_yellow" if p.name == "HEAD LAMP DOME" else p.mat) for p in got]
            if near:                                                                             # a small peak over the glass
                a = np.radians(np.linspace(28, 152, 13 if v.near else 5))
                R = X.turned(look)
                o = np.stack([(r + .013) * np.cos(a), (r + .013) * np.sin(a)], 1)
                i = np.stack([(r + .013) * np.cos(a), (r + .013) * np.sin(a)], 1)
                k, up = len(a), np.clip(np.sin((a - a[0]) / (a[-1] - a[0]) * math.pi), 0, 1) ** .6
                V = np.concatenate([np.column_stack([np.full(k, -.004), i]), np.column_stack([.004 + .050 * up, o * (1 + .02 * up)[:, None]]), np.column_stack([np.full(k, -.004), i * 1.02]), np.column_stack([.004 + .050 * up, o * (1.02 + .02 * up)[:, None]])])
                j = np.arange(k - 1)
                T = np.concatenate([np.stack([j, j + 1, k + j + 1], 1), np.stack([j, k + j + 1, k + j], 1)])
                T = np.concatenate([T, T[:, ::-1] + 2 * k])
                from ..van_kit import part
                got.append(part("HEAD LAMP PEAK", v.ring, V, T, 40).moved(R, c))
        else:
            got, lit = modern(c, r, names, look, v)
        p = tagged(revolve("POSITION LAMP", "white_lamp", [(0, .004), (.010, .0), (.011, -.012)], 10, "x").moved(t=c + [-.045, 0, -r * .62]), "position.L", "face")
        got.append(p), lit.append(lamp_over("position.L", "front_position", [p]))
        if old:
            q, s = X.small_round("INDICATOR", "turn_front.L", "indicator", np.array([-.0836, .091, .2118]), (.769, .456, .08), .060, .040, fine=v.close, function="left")
            got += q
            lit += s
        else:
            n = np.array([.868, .472, -.153])
            M = X.turned(n)
            o = np.array([-.049, .100, -.2355])
            p = tagged(soft_box("INDICATOR", "lens_amber", (.026, .150, .058), (.008, 0, 0), near, 0, .010).moved(M, o), "turn_front.L", "face")
            got.append(p), lit.append(lamp_over("turn_front.L", "indicator", [p], (1, 0, 0), function="left"))
            if near:
                got.append(soft_box("INDICATOR RING", "chrome", (.014, .166, .074), (0, 0, 0), near, 0, .006).moved(M, o))
        b.add(*got)
        b.lamps += lit
        return b.done()
    return make


def modern(c, r, names, look, v):
    """Lamps of today in the old place: a flat clear glass, two lenses one above the other, a dark bowl with a ring of light."""
    n = v.pick(48, 28, 12)
    R = X.turned(look)
    out = [revolve("HEAD LAMP BEZEL", v.ring, [(r - .006, .002), (r + .001, .009), (r + .010, .007), (r + .016, -.004), (r + .017, -.020), (r + .012, -.030)], n, "x", 50),
           revolve("HEAD LAMP BARREL", "body", [(r + .011, -.016), (r + .016, -.024), (r + .019, -.045), (r + .021, -(.09 if older(v) else .17))], n, "x", 50),
           revolve("HEAD LAMP BOWL", "black", [(0, -.040), (r * .80, -.036), (r * .97, -.006)], n, "x", 40)]
    if v.near:
        out.append(revolve("HEAD LAMP DOME", "clear", [(0, .010), (r * .6, .008), (r * .95, .003)], n, "x", 60))
    for name, z in zip(names, (.036, -.036)):
        out.append(tagged(revolve("HEAD LAMP LENS", "white_lamp", [(0, -.010), (.018, -.014), (.027, -.026), (.028, -.040)], v.pick(28, 18, 8), "x", 60).moved(t=(0, 0, z)), name, "face"))
        if v.near:
            out.append(revolve("HEAD LAMP LENS RING", "chrome", [(.028, -.030), (.031, -.026), (.033, -.034)], v.pick(28, 18, 8), "x", 50).moved(t=(0, 0, z)))
    out = [facing(p, 1) if p.name in ("HEAD LAMP DOME", "HEAD LAMP BOWL") else p for p in out]
    got = [p.moved(R, c) for p in out]
    return got, [lamp_over(m, k, [p for p in got if p.lamp.startswith(m)]) for m, k in zip(names, ("dipped", "main"))]


# --------------------------------------------------------------------------------------------- the slot in the later face
def grille(kind):
    def make(v):
        b = Bench(v)
        w, h = v.slot_wide / 2, v.slot_high / 2
        o = rounded([(-w, -h), (w, -h), (w, h), (-w, h)], .024, v.pick(6, 4, 1))
        across = np.linspace(-w + .012, w - .012, v.pick(25, 15, 5))
        if kind == "bars":                                                                       # bright bars lying in a bright frame
            b.add(panel(v, "front", "GRILLE", "black", o, (), out=-.022, thick=.02))
            inner = grown(np.asarray(o, float), -.011)
            b.add(panel(v, "front", "GRILLE FRAME", v.finish, o, (inner,), out=.007, thick=.036))
            for z in (np.linspace(-h, h, 6)[1:-1] if v.near else (0.0,)):
                b.rail("GRILLE BAR", v.finish, [tuple(p) for p in on_surface(v, "front", across, 0 * across + z, -.001)], .0055, 8)
        else:                                                                                    # a painted panel with a row of pressed slits
            b.add(panel(v, "front", "GRILLE", "body", o, (), out=.002, thick=.02))
            for k in range(-8, 9) if v.near else ():
                y = k * w / 9
                p = on_surface(v, "front", np.array([y, y]), np.array([-h + .022, h - .022]), .0035)
                b.rail("GRILLE SLIT", "black", [tuple(q) for q in p], .008, 8)
        return b.done()
    return make


# --------------------------------------------------------------------------------------------- the nose
def spare(v):
    """The spare wheel standing on the nose in a painted cover, held by a bright band."""
    b, n = Bench(v), v.pick(64, 40, 14)
    r = .318
    R, c = X.turned((1, 0, .10)), (.020, 0, .0)
    b.add(revolve("SPARE TYRE", "rubber", [(.17, .0), (.27, .0), (.302, .022), (r, .055), (r, .100), (.302, .135), (.27, .152), (.235, .152)], n, "x", 45).moved(R, c),
          revolve("SPARE COVER", v.colour, [(0, .172), (.10, .171), (.19, .166), (.245, .156), (.268, .148), (.272, .138)], n, "x", 45).moved(R, c),
          revolve("SPARE COVER BAND", "chrome", [(.262, .152), (.270, .160), (.279, .156), (.282, .146), (.276, .138)], n, "x", 45).moved(R, c))
    if v.near:
        for y in (.16, -.16):
            b.add(rbox("SPARE BRACKET", "black", (.05, .035, .20), (.0, y, -.12), .004, 1))
        got = X.badge(np.array([.020, 0, 0]) + R[:, 0] * .160, R[:, 0], .085, "chrome", True, v.close)
        b.add(*got)
    return b.done()


def round_mirror(v):
    """A round bright mirror on the same arm."""
    b = Bench(v)
    b.add(*X.mirror(np.zeros(3), np.array([.62, .64, .455]), 12, (-.080, .152, .092), (.066, .066), v.finish, v.near))
    return b.done()


CLASSIC = ("classic",)
MODULES = (
    Part("classic_chrome", "Bright bumper", bumper(False, False), slot="bumper", fits=CLASSIC, asks=("outline",), fields=(METAL, STRIP), weight=5),
    Part("classic_guards", "Bumper with overriders", bumper(False, True), slot="bumper", fits=CLASSIC, asks=("outline",), fields=(GUARD, METAL, STRIP), ahead=lambda v: .05, weight=4),
    Part("classic_rear", "Bright bumper", bumper(True, False), slot="rearbumper", fits=CLASSIC, asks=("outline",), fields=(METAL, STRIP), beside=lambda v: .05, weight=5),
    Part("classic_rear_guards", "Bumper with overriders", bumper(True, True), slot="rearbumper", fits=CLASSIC, asks=("outline",), fields=(GUARD, METAL, STRIP), ahead=lambda v: .05, beside=lambda v: .05, weight=4),
    Part("classic_yellow", "Yellow glass with a small peak", lamps("yellow"), slot="headlamps", fits=CLASSIC, asks=("outline",), fields=(Field("ring", "Rings", (Option("chrome", "Chromed", 3), Option("body", "Painted", 1))),), weight=2),
    Part("classic_led", "Modern lamps in the old place", lamps("modern"), slot="headlamps", fits=CLASSIC, asks=("outline",), fields=(Field("ring", "Rings", (Option("chrome", "Chromed", 3), Option("body", "Painted", 1), Option("black", "Black", 1))),), weight=1),
    Part("classic_bars", "Bright bars in a frame", grille("bars"), slot="grille", fits=CLASSIC, asks=("outline", "bow", "lean", "slot_wide", "slot_high"), fields=(Field("finish", "Finish", (Option("chrome", "Chromed", 4), Option("black", "Black", 1))),), weight=3),
    Part("classic_slits", "Painted, with slits", grille("slits"), slot="grille", fits=CLASSIC, asks=("outline", "bow", "lean", "slot_wide", "slot_high"), weight=1),
    Part("classic_round", "Round mirrors", round_mirror, slot="mirrors", fits=CLASSIC, fields=(Field("finish", "Finish", (Option("chrome", "Chromed", 4), Option("black", "Black", 1))),), weight=3),
    Part("classic_spare", "Spare wheel on the nose", spare, slot="badge", fits=CLASSIC, wide=(.60, .80), high=(.60, .80), fields=(Field("colour", "Cover", (Option("body", "In the van's colour", 3), Option("cream", "White", 2), Option("chrome", "Chromed", 1))),), ahead=lambda v: .10, mass=.02, weight=.8),
)
