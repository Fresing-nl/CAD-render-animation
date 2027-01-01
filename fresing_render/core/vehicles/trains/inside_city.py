"""What makes the inside of a city train after photographs (task 0905d2, round 2): seats of four kinds, arm rests of bent tube, grips on the backs, pillars with a grab bar at the doors, screens, line
maps and adverts over the windows, ticket machines, lamps in rows, grilles. ``P`` the car's plan (``_city.City``); ``P.style`` = shell (metro), bench (round tunnel), back (tram), old."""
from __future__ import annotations

import math
from functools import partial

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, plate, rbox, rounded, tube
from . import _inside as I
from .body_car import WALL

POSTS = {"shell": "stainless", "bench": "wear_blue", "back": "tap_yellow", "old": "tap_red"}
ADS = ("wear_blue", "wear_red", "plate_white", "tap_yellow", "wear_light")


def seat(style, w, cloth="rail_seat"):
    """One seat looking to +x, its back's foot at x = 0, ``w`` half its width."""
    if style == "bench":                                                                     # thick cushions, a bench of a round-tunnel train
        return [plate("SEAT", cloth, rounded([(.06, .36), (.47, .38), (.48, .46), (.44, .475), (.09, .445)], [.02, .03, .03, .02, .03], 2), SIDE, -w + .004, w - .004, .014),
                plate("SEAT", cloth, rounded([(.09, .46), (.06, .47), (-.055, .86), (-.02, .90), (.035, .86)], [.02, .01, .02, .02, .03], 2), SIDE, -w + .004, w - .004, .012)]
    if style == "back":                                                                      # a high shell with a round top, a tube round it that is a grip as well
        shell = rounded([(.02, .34), (.44, .37), (.46, .42), (.16, .41), (.075, .45), (-.045, 1.06), (-.085, 1.07), (-.045, .60), (.0, .42)], [.03, .02, .02, .06, .05, .02, .02, .1, .05], 2)
        t = w - .012
        return [plate("SEAT SHELL", "rail_shell", shell, SIDE, -w + .02, w - .02, .010), plate("SEAT", cloth, rounded([(.10, .42), (.43, .435), (.44, .465), (.40, .475), (.12, .455)], .010, 1), SIDE, -w + .035, w - .035, .008),
                plate("SEAT", cloth, rounded([(.080, .50), (-.030, .98), (-.044, .975), (.058, .495)], .006, 1), SIDE, -w + .035, w - .035, .008),
                tube("SEAT TUBE", "blackpaint", [(.02, -t, .40), (-.055, -t, .98), (-.075, -t + .06, 1.10), (-.075, t - .06, 1.10), (-.055, t, .98), (.02, t, .40)], .012, 5, spline=2)]
    if style == "old":                                                                       # on a foot like a cone, a hoop over the back
        t = w - .030
        return [plate("SEAT SHELL", "rail_shell", rounded([(.03, .37), (.43, .38), (.45, .42), (.14, .41), (.06, .46), (-.06, .93), (-.085, .92), (.0, .44)], [.02, .02, .02, .05, .04, .02, .02, .05], 1), SIDE, -w + .015, w - .015, .008),
                plate("SEAT", cloth, rounded([(.07, .415), (.44, .425), (.45, .455), (.41, .475), (.10, .465)], .012, 1), SIDE, -w + .02, w - .02, .012), plate("SEAT", cloth, rounded([(.075, .50), (-.040, .90), (-.056, .90), (.050, .49)], .008, 1), SIDE, -w + .02, w - .02, .010),
                tube("SEAT TUBE", "blackpaint", [(-.045, -t, .84), (-.080, -t + .02, .99), (-.080, t - .02, .99), (-.045, t, .84)], .013, 6, spline=2),
                plate("SEAT FOOT", "rail_shell", [(.10, .0), (.40, .0), (.32, .37), (.16, .37)], SIDE, -.10, .10, .01)]
    shell = rounded([(.02, .36), (.43, .37), (.47, .41), (.45, .445), (.16, .425), (.075, .46), (-.02, .90), (-.055, .945), (-.080, .93), (-.055, .80), (.0, .44)], [.03, .02, .03, .02, .06, .05, .05, .02, .02, .1, .05], 2)
    return [plate("SEAT SHELL", "rail_shell", shell, SIDE, -w, w, .008), plate("SEAT", cloth, rounded([(.10, .43), (.42, .445), (.43, .465), (.40, .470), (.12, .452)], .008, 1), SIDE, -w + .03, w - .03, .006),
            plate("SEAT", cloth, rounded([(.075, .52), (-.010, .86), (-.022, .858), (.058, .515)], .005, 1), SIDE, -w + .03, w - .03, .006)]


def slope(P, x0, x1, z0, z1, mat, name, off=.0, thick=.010, on=None):
    """A panel on the lining from ``z0`` to ``z1``, on both sides; ``on`` = (z from, z to) of the larger flat panel it lies on."""
    S, out = P.S, []
    if on:
        p, q = S.half(on[0]), S.half(on[1])
        a, b = (p + (q - p) * (z - on[0]) / (on[1] - on[0]) - WALL - .010 - off for z in (z0, z1))
    else:
        a, b = S.half(z0) - WALL - .010 - off, S.half(z1) - WALL - .010 - off
    for k in (1, -1):
        q = [(k * a, z0), (k * b, z1), (k * (b - thick), z1), (k * (a - thick), z0)]
        out.append(plate(name, mat, q[::k], FRONT, x0, x1))
    return out


def advert(P, x0, x1, z0, z1, k):
    """A picture in a frame: its ground, a block of colour, lines of writing."""
    w, h, on = x1 - x0, z1 - z0, partial(slope, on=(z0, z1))
    a, b = ADS[k % 5], ADS[(k * 2 + 1) % 5]
    b = b if a != b else "dark"
    out = on(P, x0, x1, z0, z1, "stainless", "ADVERT FRAME") + on(P, x0 + .012, x1 - .012, z0 + .012, z1 - .012, a, "ADVERT", .003)
    m = x0 + w * (.30 if k % 2 else .62)
    out += on(P, m, m + w * .30, z0 + h * .22, z0 + h * .80, b, "ADVERT", .006)
    ink = "dark" if a in ("plate_white", "tap_yellow", "wear_light") else "plate_white"
    t = x0 + w * (.06 if k % 2 == 0 else .66)
    for i, f in enumerate((.26, .20, .23)):
        out += on(P, t, t + w * f, z0 + h * (.62 - .18 * i), z0 + h * (.62 - .18 * i) + h * (.13 if not i else .06), ink, "ADVERT", .006)
    return out


def line_map(P, x0, x1, z0, z1):
    """The line with its stops: a white strip, a thick coloured line, dots, names as dark dashes."""
    h, m, on = z1 - z0, z0 + .36 * (z1 - z0), partial(slope, on=(z0, z1))
    out = on(P, x0, x1, z0, z1, "plate_white", "LINE MAP") + on(P, x0 + .05, x1 - .05, m - h * .06, m + h * .06, "wear_red", "LINE MAP", .003)
    for i, x in enumerate(np.linspace(x0 + .08, x1 - .08, max(4, int((x1 - x0) / .16)))):
        out += on(P, x - .012, x + .012, m - h * .09, m + h * .09, "dark", "LINE MAP", .005) + on(P, x - .006, x + .006, z0 + h * .56, z0 + h * (.74 + .16 * ((i * 7) % 3) / 2), "dark", "LINE MAP", .003)
    return out


def screen(P, x, z0, z1, wide=.62):
    """A display over the window: a dark frame, the line's sign, the next stop, a bar with the stops."""
    a, b, h, on = x - wide / 2, x + wide / 2, z1 - z0, partial(slope, on=(z0, z1))
    out = on(P, a, b, z0, z1, "blackpaint", "INFO SCREEN", 0, .030) + on(P, a + .015, b - .015, z0 + .015, z1 - .015, "wear_blue", "INFO SCREEN GLASS", .023)
    for u0, u1, v0, v1, m in ((.06, .18, .56, .84, "tap_yellow"), (.22, .66, .60, .80, "plate_white"), (.06, .52, .34, .44, "plate_white"), (.06, .94, .16, .20, "tap_yellow"), (.76, .94, .60, .80, "plate_white")):
        out += on(P, a + wide * u0, a + wide * u1, z0 + h * v0, z0 + h * v1, m, "INFO SCREEN GLASS", .026)
    return out


def armrests(P, benches, out, style):
    """Between every second pair of seats on a bench a bent tube; on the round-tunnel's benches a padded rest at every seat."""
    places = {1: [], -1: []}
    for k in (1, -1):
        for i, (x, y, z, _w) in enumerate(benches[k]):
            if style == "bench" or i % 2:
                places[k].append((x - .225, y, z, 1))
    if style == "bench":
        one = [plate("ARM REST", "black", rounded([(.02, .635), (.37, .605), (.385, .625), (.37, .645), (.02, .675)], .012, 1), SIDE, -.022, .022, .008), tube("ARM REST", "stainless", [(.34, 0, .62), (.36, 0, .52), (.30, 0, .40)], .009, 5)]
    else:
        one = [tube("ARM REST", "stainless", [(-.02, 0, .66), (.30, 0, .67), (.42, 0, .61), (.42, 0, .46)], .013, 7, spline=3)]
    for k in (1, -1):
        R = np.array([[0, k, 0], [-k, 0, 0], [0, 0, 1.0]])
        out += I.many([p.moved(R) for p in one], places[k])


def pillars(P, out, bar="tap_yellow", posts=True):
    """Beside every door the lining comes out in a rounded pillar; a grab bar stands before it; over the door a cover with a lamp and a notice."""
    top = P.ceiling
    for i, (x, h) in enumerate(P.doors):
        f = P.floor_at(x)
        w0 = P.S.half(P.bed + .9) - WALL
        for k in (1, -1):
            for side in (1, -1) if posts else ():
                q = x + k * (h + .045)
                if abs(q) > P.L - .12:
                    continue
                o = [(side * (w0 + .03), f), (side * (w0 - .035), f), (side * (w0 - .035), P.bed + 1.45), (side * (P.S.half(top - .10) - WALL - .035), top - .10), (side * (P.S.half(top - .10) - WALL + .05), top - .10)]
                out.append(plate("DOOR PILLAR", "rail_linen", o[::side], FRONT, q - .045, q + .045, .012))
                y = side * (w0 - .085)
                out.append(tube("GRAB BAR", bar, [(q, y + side * .05, f + .70), (q, y, f + .76), (q, y, f + 1.50), (q, y + side * .05, f + 1.56)], .015, 8, spline=2))
            a, b = P.door_z[1] - .02, top - .06
            if b - a > .08:
                ya, yb = P.S.half(a) - WALL - .02, P.S.half(b) - WALL - .10
                o = [(k * (ya + .05), a), (k * (ya - .05), a), (k * (yb - .02), b), (k * (yb + .10), b)]
                out.append(plate("DOOR COVER", "rail_wall", o[::k], FRONT, x - h - .08, x + h + .08, .010))
                m, zz = (ya + yb) / 2 - .038, (a + b) / 2
                for j, (d, w, mat) in enumerate(((-.36, .10, "tap_red"), (0, .34, "plate_white"), (.34, .06, "lens_red"))):
                    out.append(rbox("DOOR NOTICE", mat, (w, .006, min(.055, .6 * (b - a))), (x + d, k * m, zz), .002, 0))


def grilles(P, rows, out):
    """The heater's grille under a bench: a dark strip with its rods."""
    for a, b, y, z in rows:
        out.append(rbox("HEATER", "dark", (b - a - .08, .008, .17), ((a + b) / 2, y, z + .15), 0, 0))
        for q in (.09, .12, .15, .18, .21):
            out.append(rbox("HEATER ROD", "greypaint", (b - a - .10, .010, .008), ((a + b) / 2, y - math.copysign(.002, y), z + q), 0, 0))


def split_post(x, f, top, mat):
    """A post that opens into three and closes again."""
    out = [tube("GRAB POST", mat, [(x, 0, f + .01), (x, 0, f + .86)], .019, 10), tube("GRAB POST", mat, [(x, 0, top - .30), (x, 0, top + .02)], .019, 10)]
    for t in np.radians((90, 210, 330)):
        c, s_ = .085 * math.cos(t), .085 * math.sin(t)
        out.append(tube("GRAB POST", mat, [(x, 0, f + .84), (x + c * .7, s_ * .7, f + .98), (x + c, s_, f + 1.25), (x + c, s_, top - .62), (x + c * .7, s_ * .7, top - .42), (x, 0, top - .28)], .014, 7, spline=3))
    return out


def ticket(x, y, f, k):
    """A yellow box on a post: its slot, its little screen, a red box beside it for the stamp; ``k`` where it looks."""
    z = f + 1.12
    return [rbox("TICKET MACHINE", "tap_yellow", (.15, .20, .34), (x + .09 * k, y, z), .018, 2), rbox("TICKET SCREEN", "blackpaint", (.006, .13, .085), (x + .167 * k, y, z + .085), .004, 1), rbox("TICKET SCREEN", "wear_blue", (.004, .11, .065), (x + .170 * k, y, z + .085), 0, 0),
            rbox("TICKET SLOT", "dark", (.006, .11, .014), (x + .166 * k, y, z - .035), 0, 0), rbox("TICKET MACHINE", "zinc", (.012, .12, .05), (x + .166 * k, y, z - .10), .004, 1)]


def ceiling(P, v, out):
    """Between the lamps: a smooth middle strip, rows of small spots, grilles where the air comes out."""
    z, L, mat = P.ceiling, P.L, "rail_linen"
    if P.style == "old":                                                                     # round lamps in a row are not there: a strip with screws, traps
        out.append(rbox("CEILING STRIP", mat, (2 * L - .4, .36, .014), (0, 0, z - .006), .004, 0))
        return
    out.append(rbox("CEILING STRIP", mat, (2 * L - .3, .56 if P.style != "bench" else .30, .020), (0, 0, z - .010), .006, 1))
    for x in np.arange(-L + .9, L - .8, 1.8):                                                # air grilles in the strip
        out.append(rbox("AIR GRILLE", "dark", (.42, .16, .004), (x, 0, z - .0215), 0, 0))
        out += [rbox("AIR GRILLE ROD", mat, (.42, .006, .008), (x, y, z - .023), 0, 0) for y in (-.06, -.03, 0, .03, .06)]
    if P.style == "shell":
        one = [rbox("CEILING SPOT", "white_lamp", (.030, .030, .006), (0, 0, 0), .002, 0)]
        out += I.many(one, [(x, k * .36, z - .012, 1) for x in np.arange(-L + .4, L - .3, .28) for k in (1, -1)])


def over_windows(P, v, out):
    """In the space between the panes and the ceiling, over every window: a screen, a map of the line, adverts by turns."""
    lo, hi = P.bed + P.head + .055, P.ceiling - .075
    if P.style == "bench":
        hi = min(hi, lo + .30)
    if hi - lo < .10:
        return
    hi = min(hi, lo + .30)
    n = 0
    for i, (a, b, _z0, _z1, *_r) in enumerate(P.panes):
        a, b = a + .04, b - .04
        w = b - a
        if w < .5:
            continue
        if P.style == "bench":
            m = (a + b) / 2
            out += line_map(P, a, m - .02, lo, hi) if i % 2 else advert(P, a, m - .02, lo, hi, n)
            out += advert(P, m + .02, b, lo, hi, n + 2)
        elif P.style == "shell":
            out += (screen(P, (a + b) / 2, lo, hi, min(.62, w * .5)) if i % 2 == 0 else line_map(P, a + .1, b - .1, lo + .02, hi - .02))
        elif i % 2 == 0:
            out += advert(P, a + .08, min(b, a + .68), lo, min(hi, lo + .22), n)
        n += 1


def beam_display(P, x, k, out, text="NEXT STOP HARBOUR"):
    """Across the ceiling: a flat box with the next stops in amber."""
    z = P.ceiling - .105
    out += [rbox("INFO DISPLAY", "rail_linen", (.10, 1.10, .17), (x, 0, z), .02, 1), rbox("INFO DISPLAY GLASS", "blackpaint", (.004, .92, .105), (x + k * .051, 0, z - .005), .002, 0)]
    ps = M.letters(text, .058, "lens_amber", weight=.15, name="INFO DISPLAY TEXT")
    a, b = min(p.V[:, 0].min() for p in ps), max(p.V[:, 0].max() for p in ps)
    R = np.array([[0, 0, k], [k, 0, 0], [0, 1.0, 0]])
    out += [p.moved(R, (x + k * .0525, -k * (a + b) / 2, z - .034)) for p in ps]


def dress(P, v, out, benches, seats):
    """Everything above for this car; called when it is seen up close."""
    st = P.style
    ceiling(P, v, out)
    over_windows(P, v, out)
    if st in ("shell", "bench"):
        armrests(P, benches, out, st)
        if st == "shell":
            pillars(P, out)
        rows = {}
        for k in (1, -1):
            for x, y, z, _w in benches[k]:
                rows.setdefault((k, round(z, 2)), []).append((x, y))
        for (k, z), q in rows.items():
            q.sort()
            start = q[0][0]
            for (x, y), nxt in zip(q, [*q[1:], (1e9, 0)]):
                if nxt[0] - x > .7:
                    out_y = k * (P.S.half(P.bed + .7) - WALL - .015 - .375)
                    grilles(P, [(start - .22, x + .22, out_y, z)], out)
                    start = nxt[0]
    if st == "back":
        L = P.L
        pillars(P, out, posts=False)
        if L > 2.0:
            beam_display(P, L - .55 if not P.doors else P.doors[0][0] + .0, -1, out)
        for i, (x, h) in enumerate(P.doors):
            f = P.floor_at(x)
            if L - abs(x) > 1.1:
                out += ticket(x, 0, f, 1)
            w0 = P.S.half(P.bed + 1.2) - WALL
            for side in (1, -1):
                q = x - side * (h + .07)
                if abs(q) < L - .1:
                    out.append(rbox("STAMP BOX", "tap_red", (.05, .10, .15), (q, side * (w0 - .06), f + 1.30), .010, 1))
    if st == "old":
        for x in np.arange(-P.L + .35, P.L - .3, .055 * 4):                                  # ribs across the floor
            out.append(rbox("FLOOR RIB", "rail_shell", (.016, .80, .003), (x, 0, P.bed + .0015), 0, 0))
        for x in (-P.L * .45, P.L * .45):
            out += [rbox("FLOOR TRAP", "zinc", (.66, .52, .004), (x, 0, P.bed + .003), .002, 0), rbox("FLOOR TRAP", "rail_floor", (.62, .48, .005), (x, 0, P.bed + .0035), 0, 0)]
        for i, (x, h) in enumerate(P.doors):
            out += ticket(x, 0, P.bed, 1) if i == 1 else []                            # on the post in the middle of the door's room
