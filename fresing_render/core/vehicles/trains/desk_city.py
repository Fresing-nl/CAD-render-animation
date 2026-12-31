"""The driver's place of a metro train and a tram (task 0905d2, round 2), after photographs: a desk with sloping panels, displays, lamps and buttons in rows, two levers, a telephone, a cupboard with
switches on the wall behind, a door to the car with its pane and notices. ``x1`` the desk's front edge under the screen, ``wd`` half its width, ``zd`` its height."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, plate, rbox, revolve, rounded, tube
from . import _inside as I

LIT = ("mark_green", "lens_red", "lens_amber", "wear_blue", "plate_white", "tap_yellow")


def on(x, z, slope):
    """A frame on a panel that leans to the driver: its own x across (to the driver's right), y up the panel, z out of it."""
    c, s = np.cos(slope), np.sin(slope)
    return np.stack([np.array([0, 1.0, 0]), np.array([c, 0, s]), np.array([-s, 0, c])], 1), np.array([x, 0, z])


def face(s, parts, R, t):
    s.put(*[p.moved(R, t) for p in parts])


def dial(r, needle):
    a = np.radians(needle)
    return [revolve("DIAL RIM", "blackpaint", [(0, .004), (r * .92, .004), (r * .95, .012), (r, .010), (r * 1.02, 0), (0, 0)], 28, "z"), revolve("DIAL FACE", "plate_white", [(0, .0055), (r * .86, .0055), (r * .86, .004), (0, .004)], 28, "z"),
            *[rbox("DIAL MARK", "dark", (.0025, r * .16, .001), (0, r * .72, .0062), 0, 0).moved(np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1.0]])) for t in np.radians(np.linspace(-130, 130, 9))],
            rbox("DIAL NEEDLE", "tap_red", (.004, r * .70, .001), (0, r * .30, .0072), 0, 0).moved(np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.0]]))]


def display(w, h, k):
    out = [rbox("DESK SCREEN", "blackpaint", (w, h, .022), (0, 0, .008), .007, 1), rbox("DESK SCREEN GLASS", "gloss", (w - .03, h - .03, .002), (0, 0, .0200), 0, 0)]
    for x, y, a, b, m in (((-.28, .28, .30, .10, "plate_white"), (.20, .28, .34, .05, "mark_green"), (-.10, .0, .66, .05, "plate_white"), (-.22, -.24, .40, .14, "wear_blue")),
                          ((-.20, .05, .10, .62, "lens_amber"), (-.03, -.02, .10, .48, "mark_green"), (.14, -.12, .10, .28, "mark_green"), (.32, .10, .10, .70, "plate_white")))[k % 2]:
        out.append(rbox("DESK SCREEN PICTURE", m, (w * a, h * b, .0008), (w * x, h * y, .0216), 0, 0))
    return out


def desk(s, v, x1, wd, zd, fl, y0=0.0, more=0.0):
    """The whole desk; ``y0`` where the driver sits."""
    n = v.pick(3, 1, 0)
    knee = [(x1 - .86, zd - .23), (x1 - .84, zd - .29), (x1 - .50, zd - .27), (x1 - .30, fl + .02), (x1 - .12, fl + .02), (x1, zd - .06), (x1 - .02, zd - .02), (x1 - .20, zd + .13), (x1 - .30, zd + .14), (x1 - .50, zd - .13), (x1 - .56, zd - .16)]
    s.put(M.slab("DESK", "rail_shell", rounded(knee, [.02, .02, .05, .03, .03, .02, .03, .03, .03, .05, .03], n), SIDE, -wd, wd, v.pick(.018, 0, 0), seg=2))
    if more > wd + .08:                                                                     # on both sides a shelf out to the wall, a locker under it
        w = min(more, wd + .62)
        s.both(M.slab("DESK SIDE", "rail_shell", rounded([(x1 - .84, zd - .29), (x1 - .84, fl + .02), (x1 - .40, fl + .02), (x1 - .40, zd - .11), (x1 - .46, zd - .10), (x1 - .84, zd - .20)], .02, n), SIDE, wd + .004, w, v.pick(.012, 0, 0), seg=1))
        if v.close:
            m = (wd + w) / 2
            s.both(rbox("DESK LOCKER", "rail_linen", (.010, w - wd - .05, max(.1, zd - .38 - fl)), (x1 - .842, m, (fl + zd - .30) / 2), .004, 1), rbox("DESK LOCK", "zinc", (.012, .03, .03), (x1 - .848, m, zd - .42), .006, 1))
            # ---- the instrument panel goes on over both shelves, turned a little to the driver: a radio, a display, buttons
            for k in (1, -1):
                a = k * .30
                c_, s_ = np.cos(a), np.sin(a)
                turn = np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1.0]])
                R, _t = on(0, 0, float(np.arctan2(.27, .20)))
                at = np.array([x1 - .475, k * m, zd + .005])
                wide = min(w - wd, .46) - .05
                s.put(M.slab("DESK WING", "rail_shell", rounded([(-.02, -.13), (.09, -.13), (.09, .10), (.055, .10)], .012, n), SIDE, -wide / 2 - .015, wide / 2 + .015, .006, seg=1).moved(turn, at + [.02, 0, 0]))
                b = [] if wide < .22 else [p.moved(t=(-wide / 2 + .10, .01, .0)) for p in (display(.19, .16, 1) if k > 0 else dial(.070, 40))]
                for i in range(int((wide - .20) / .045) if wide >= .22 else int(wide / .045)):
                    for j in range(3):
                        x = wide / 2 - .025 - .045 * i
                        b.append(revolve("DESK BUTTON", LIT[(i * 2 + j) % 6], [(0, .014), (.012, .013), (.014, .003), (.018, .002), (.018, 0), (0, 0)], 12, "z").moved(t=(x, .055 - .052 * j, .0)))
                s.put(*[p.moved(turn @ R, at + turn @ np.array([.036, 0, -.012])) for p in b])
            s.put(rbox("ROUTE BOOK", "wear_blue", (.21, .15, .016), (x1 - .62, m, zd - .135), .003, 0), rbox("CUP", "plate_white", (.07, .07, .09), (x1 - .56, -m, zd - .10), .03, 2))
    if not v.close:
        s.put(rbox("DESK SCREEN", "gloss", (.05, 2 * wd * .8, .19), (x1 - .43, 0, zd + .02), 0, 0))
        return
    # ---- the upright panel: displays, dials between them; the flat one: buttons in rows, levers
    up = float(np.arctan2(.27, .20))
    R, t = on(x1 - .405, zd + .004, up)
    R, t = R, t + [-.012, 0, .008]
    span = min(wd - .10, .62)
    for k, y in enumerate((-.30, .02)):
        face(s, [p.moved(t=(y0 * .3 + y, 0, 0)) for p in display(.29, .21, k)], R, t)
    if span > .5:
        face(s, [p.moved(t=(y0 * .3 + .30, 0, .0)) for p in [*dial(.075, -60)]], R, t)
        for k, x in enumerate(np.linspace(-.05, .05, 4)):
            face(s, [revolve("DESK LAMP", LIT[k], [(0, .012), (.008, .010), (.010, 0), (0, 0)], 12, "z").moved(t=(y0 * .3 + .30 + x, -.105 + .19 * (k % 2), 0))], R, t)
    flat = float(np.arctan2(.10, .36))
    R, t = on(x1 - .70, zd - .185, flat)
    t = t + [-.004, 0, .012]
    face(s, [rbox("DESK PANEL", "greypaint", (min(2 * wd - .12, 1.30), .22, .006), (0, 0, 0), .002, 1)], R, t)
    half = min(wd - .12, .58)
    b = []
    for i, x in enumerate(np.arange(-half, half + .001, .062)):
        for j, y in enumerate((.075, .030)):
            if abs(x - (y0 * .3 + .24)) < .07 or abs(x - (y0 * .3 - .30)) < .07:
                continue
            m = LIT[(i * 3 + j) % 6] if (i + j) % 3 else "blackpaint"
            b.append(revolve("DESK BUTTON", m, [(0, .016), (.011, .015), (.013, .012), (.013, .004), (.017, .003), (.017, 0), (0, 0)], 12, "z").moved(t=(x, y, .003)))
            if j == 0:
                b.append(rbox("DESK MARK", "dark", (.030, .005, .0006), (x, y + .026, .0035), 0, 0))
    face(s, b, R, t)
    for x, m, h in ((y0 * .3 + .24, "tap_red", .15), (y0 * .3 - .30, "blackpaint", .17)):          # the levers, each in a slot
        face(s, [rbox("LEVER SLOT", "dark", (.030, .17, .002), (x, .0, .004), 0, 0), tube("DESK LEVER", "stainless", [(x, -.02, 0), (x, -.045, h - .03)], .009, 8), rbox("DESK LEVER GRIP", m, (.075, .036, .040), (x, -.048, h - .015), .015, 2)], R, t)
    y = wd - .12
    s.put(revolve("STOP BUTTON", "tap_red", [(0, .050), (.028, .046), (.032, .034), (.020, .028), (.016, 0), (0, 0)], 18, "z").moved(t=(x1 - .62, y, zd - .15)), rbox("STOP BUTTON FIELD", "tap_yellow", (.09, .09, .004), (x1 - .62, y, zd - .150), .002, 0))
    y = -wd + .10                                                                         # the telephone on its hook, its coiled lead
    s.put(rbox("HANDSET", "blackpaint", (.19, .045, .035), (x1 - .62, y, zd - .10), .014, 2), rbox("HANDSET", "blackpaint", (.045, .052, .055), (x1 - .54, y, zd - .115), .014, 2), rbox("HANDSET", "blackpaint", (.045, .052, .055), (x1 - .70, y, zd - .115), .014, 2),
          M.hose([(x1 - .71, y, zd - .13), (x1 - .82, y + .02, zd - .32), (x1 - .74, y + .06, zd - .40), (x1 - .60, y + .06, zd - .25)], .008))


def wall(s, v, fl, up, w, xw=.05):
    """On the wall behind the driver: the door with its pane, a cupboard with switches, an extinguisher, notices, a hook."""
    if not v.close:
        return
    top = min(up - .06, fl + 1.94)
    d = min(.33, w - .42)
    s.put(rbox("CAB DOOR FRAME", "blackpaint", (.012, 2 * d + .07, top - fl + .03), (xw + .004, 0, (top + fl) / 2 + .015), .004, 1), rbox("CAB DOOR", "rail_shell", (.020, 2 * d, top - fl), (xw + .012, 0, (top + fl) / 2), .008, 1),
          rbox("CAB DOOR RUBBER", "black", (.006, 2 * d - .13, .66), (xw + .024, 0, fl + 1.42), .003, 0), rbox("CAB DOOR PANE", "glass", (.004, 2 * d - .18, .61), (xw + .028, 0, fl + 1.42), 0, 0),
          tube("CAB DOOR HANDLE", "stainless", [(xw + .02, d - .07, fl + 1.02), (xw + .07, d - .07, fl + 1.02), (xw + .07, d - .19, fl + 1.02)], .009, 8))
    for k, (y, z, a, b, m) in enumerate(((.0, .84, .22, .10, "tap_yellow"), (0, .55, .20, .14, "plate_white"))):
        s.put(rbox("CAB NOTICE", m, (.002, a, b), (xw + .0235, y, fl + z), 0, 0), *[rbox("CAB NOTICE TEXT", "dark", (.001, a * (.8, .6, .7)[i], b * .10), (xw + .0252, y, fl + z + b * (.28 - .26 * i)), 0, 0) for i in range(3)])
    y = (d + .05 + w) / 2 - .02
    a = min(.34, w - d - .12)
    if a > .15:
        s.put(rbox("CAB CUPBOARD", "rail_linen", (.10, a, 1.15), (xw + .05, -y, fl + 1.12), .012, 2), rbox("CAB SWITCHES", "greypaint", (.006, a - .05, .36), (xw + .102, -y, fl + 1.42), .003, 1))
        for i in range(4):
            for j in range(3):
                m = LIT[(i * 2 + j) % 6] if (i + j) % 2 else "blackpaint"
                s.put(revolve("CAB SWITCH", m, [(0, .016), (.011, .014), (.013, .004), (.016, 0), (0, 0)], 12, "x").moved(t=(xw + .105, -y + (j - 1) * (a - .10) / 2.6, fl + 1.55 - .083 * i)))
        s.put(revolve("EXTINGUISHER", "tap_red", [(0, .42), (.022, .42), (.026, .37), (.062, .34), (.066, .31), (.066, .02), (.060, 0), (0, 0)], 20, "z").moved(t=(xw + .09, y, fl + .06)), tube("EXTINGUISHER HOSE", "hose", [(xw + .09, y, fl + .47), (xw + .15, y + .03, fl + .42), (xw + .16, y + .02, fl + .22)], .009, 6, spline=3))


def far_wall(s, x, f, up, w, mat="rail_wood"):
    """The same wall seen from the car: panelled, with the door, its dark pane, a handle, notices, a mirror. x = where the car's lining is, ``f`` its floor, ``w`` half the width free there."""
    top, d, z, k, out = min(f + 1.94, up), .34, f + 1.42, 1, []
    out += [rbox("CAB PANEL", mat, (.008, w - d - .04, top - f - .04), (x - k * .006, sgn * (w + d + .02) / 2, (top + f) / 2), .003, 0) for sgn in (1, -1)]
    out += [rbox("CAB DOOR FRAME", "blackpaint", (.012, 2 * d + .06, top - f), (x - k * .006, 0, (top + f) / 2), .004, 1), rbox("CAB DOOR", "rail_shell", (.020, 2 * d, top - f - .03), (x - k * .014, 0, (top + f) / 2 - .015), .006, 1),
            rbox("CAB DOOR RUBBER", "black", (.006, .48, .70), (x - k * .026, 0, z), .003, 0), rbox("CAB DOOR PANE", "glass", (.004, .43, .65), (x - k * .030, 0, z), 0, 0),
            tube("CAB DOOR HANDLE", "stainless", [(x - k * .02, k * .27, f + 1.0), (x - k * .07, k * .27, f + 1.0), (x - k * .07, k * .15, f + 1.0)], .009, 8)]
    for y, zz, a, b, m in ((.0, .84, .26, .10, "tap_yellow"), (-.62, 1.45, .24, .34, "plate_white"), (.62, 1.52, .22, .16, "wear_blue"), (.62, 1.28, .16, .16, "tap_red")):
        if abs(y) + a / 2 > w:
            continue
        out.append(rbox("CAB NOTICE", m, (.003, a, b), (x - k * (.027 if not y else .012), y, f + zz), 0, 0))
        ink = "dark" if m in ("tap_yellow", "plate_white") else "plate_white"
        out += [rbox("CAB NOTICE TEXT", ink, (.002, a * (.76, .56, .66, .4)[i], b * .07), (x - k * (.0285 if not y else .0135), y, f + zz + b * (.32 - .20 * i)), 0, 0) for i in range(4)]
    s.put(*out)
