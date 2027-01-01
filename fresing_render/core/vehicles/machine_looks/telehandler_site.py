"""The 4 t / 17 m telehandler with stabilisers, drawn after real ones (task 0891b). Our own design: its proportions are the class's
(``tasks/0891/REF-telehandler.md``), its face, colour, name and badge are ours.

From the ground up: ``chassis`` · ``weight`` (tank, counterweight) · ``engine`` (the box on the right) · ``wheels`` · ``legs`` (stabilisers) · ``shell`` (the cab) ·
``panes`` (door, glass) · ``inside`` · ``boom`` (four sections and their rams) · ``head`` (gooseneck, carriage, forks) · ``rest`` (lamps, mirrors, signs).
All of it is drawn with the boom down and drawn in; ``placed`` turns it to the pose.
"""
from __future__ import annotations

import functools
import sys
from dataclasses import replace

from ..kit import cross as _cross
from ..machine_kit import *  # noqa: F401,F403
from ..machines import beacon
from ..parts import fr_badge, tagged
from ..spec import Size
from .. import machine_kit as _kit
from .forklift_diesel import seat_

WB, R, W, TR = 2.75, .645, .41, 1.015                          # wheelbase; tyres 15.5/80-24; half of the track
FACE, REAR, TOPZ = 1.94, -4.325, 2.69                          # the forks' front face; the counterweight's back; the cab's top
PIVOT, DOWN, UP = (-3.79, 2.0), -5.7, 73.0                     # the boom's pin (x, z); its angle down and up, degrees
AXIS = -.246                                                   # the boom's middle line below its pin
SECTION = [(.180, .232), (.153, .204), (.128, .177), (.100, .135)]    # the four sections: half their width and height
OFF = [0, -.006, -.012, -.030]                                 # and how much lower it lies: on its pads
FRONTS = [4.47, 4.585, 4.70, 5.150]                             # where each one ends, along the boom from its pin
E1 = 3.52                                                      # how far each of the three comes out
KNEE = (1.540, .300)                                           # the carriage's pin
HINGE, FOOT = (.580, .585), (1.125, 1.505)                     # a stabiliser's hinge and its foot's pin, folded (y, z)
SWING = -(math.degrees(math.atan2(FOOT[1] - HINGE[1], FOOT[0] - HINGE[0])) + math.degrees(math.asin((HINGE[1] - .085) / math.dist(HINGE, FOOT))))    #                                                 # how far it turns down
CAB0, CAB1, LEAN = .275, 1.240, .006                           # the cab's right and left side; its left side leans in by this per metre


# --------------------------------------------------------------------------------------------- how it stands
def _ry(deg):
    """A turn that lifts what lies in front (x towards z)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def _about(ps, at, deg, node=None):
    A, c = _ry(deg), np.array([at[0], 0, at[1]], float)
    return [p.moved(A, c - A @ c, node=node) for p in ps]


def angle(pose):
    return DOWN + (UP - DOWN) * float(pose.get("lift", 0))


def placed(ps, pose, n=0):
    """Pieces of section ``n`` (0 … 3) drawn with the boom down and in -> where the pose has them."""
    out = n * E1 * float(pose.get("reach", 0))
    d = math.radians(DOWN)
    if out:
        ps = [p.moved(t=(out * math.cos(d), 0, out * math.sin(d))) for p in ps]
    a = angle(pose) - DOWN
    return _about(ps, PIVOT, a) if a else ps


def level(ps, pose):
    """The carriage: turned about its own pin so that the forks stay as they were, plus ``tilt``."""
    return placed(_about(ps, KNEE, DOWN - angle(pose) + float(pose.get("tilt", 0))), pose, 3)


ALONG = _ry(DOWN)                                              # drawn along the boom (s, y, h) -> the world with the boom down


def on_boom(ps, node):
    return [p.moved(ALONG, (PIVOT[0], 0, PIVOT[1]), node=node) for p in ([ps] if isinstance(ps, Part) else ps)]


def cut(pts, r):
    """The outline of a plate cut from sheet: plain round corners."""
    return rounded(pts, r, 6 if close() else 3)


def soft(pts, r, step=None):
    return _kit.soft(pts, r, step or 5.0 if close() or step == 5.0 else 14.0)


def flowing(pts, r, even=.035):
    """A closed outline whose bend rises and falls evenly: corners near each other become one, a straight line runs into them without a kink. ``even`` = over
    what length the bend is spread (metres); it passes the drawn corners by a few millimetres. For the skins that long lights run over."""
    P = np.asarray(_kit.soft(pts, r, 3.0), float)
    Q = np.concatenate([P, P[:1]])
    s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    n = int(s_[-1] / .006)
    ds = s_[-1] / n
    u = (np.arange(n) + .5) * ds
    k = np.clip(np.searchsorted(s_, u, "right") - 1, 0, len(P) - 1)
    d = np.diff(Q, axis=0)[k]
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    slope = round((a[-1] - a[0]) / (2 * math.pi)) * 2 * math.pi * np.arange(n) / n
    w = np.exp(-.5 * (2 * math.pi * np.fft.rfftfreq(n, ds) * even) ** 2)
    a = np.fft.irfft(np.fft.rfft(a - slope) * w, n) + slope
    V = np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * ds, 0)
    V -= np.outer(np.arange(1, n + 1) / n, V[-1])
    mid = lambda p: (p * np.linalg.norm(np.roll(p, -1, 0) - np.roll(p, 1, 0), axis=1)[:, None]).sum(0) / np.linalg.norm(np.roll(p, -1, 0) - np.roll(p, 1, 0), axis=1).sum()          # noqa: E731
    even_ = np.stack([np.interp(u, s_, Q[:, i]) for i in (0, 1)], 1)
    V += mid(even_) - mid(V)
    keep, last, at = [0], a[0], 0
    for i in range(1, n):
        if abs(a[i] - last) > math.radians(2.5 if close() else 7.0) or (i - at) * ds > .12:
            keep.append(i)
            last, at = a[i], i
    return V[keep]


def normal():
    """At Normal, a few metres off: small round edges are not seen there, so the wheels, the cab and the boom get their triangles."""
    return not close() and not light()


def slab(name, mat, outline, frame, w0, w1, r=.003, node="body", holes=(), seg=None, **k):
    """A plate; its edges a little simpler than the kit's: this machine has two hundred of them."""
    if close() and r > 0 and len(outline) > 30:                    # a cut edge bends in steps of .3 mm, not finer
        o = max(_cross(outline).simplify(.0003).to_polygons(), key=len)
        outline = o if len(o) < len(outline) else outline
    return _kit.slab(name, mat, outline, frame, w0, w1, 0 if normal() and r <= .0045 else r, node, holes=holes, seg=seg or (2 if close() else 1), **k)


def rbox(name, mat, size, at=(0, 0, 0), r=.01, seg=2, node="body", taper=None):
    if normal() and r <= .012:
        r, seg = 0, 0
    return _kit.rbox(name, mat, size, at, r, seg, node, taper)


def pin(a, b, r, **k):
    ps = [thinned(p, .5) if p.name in ("PIN", "PIN HEAD") else thinned(p, .6) if p.name == "GREASE NIPPLE" else p for p in _kit.pin(a, b, r, **k)] if close() else _kit.pin(a, b, r, **k)
    return [p if p.name != "PIN HEAD" else _plain_head(p) for p in ps] if normal() else ps


def _plain_head(p):
    """A pin's head as a plain round disc."""
    lo, hi = p.V.min(0), p.V.max(0)
    return thinned(p, .45) if (hi - lo).max() > 0 else p


# what a cast piece may have at Normal, so that nothing that is looked at is thinned by chance at the end
MOST = {"CAB": 4200, "COUNTERWEIGHT": 3800, "ENGINE COVER": 3400, "TANK COVER": 1100, "TANK": 700, "CAB SKIRT": 1000, "FRONT BEAM": 1000, "HEAD": 1000, "FORK": 700, "SEAT CUSHION": 640, "SEAT BACK": 420, "AXLE": 420, "MIRROR": 260, "ENGINE TUB": 400, "FENDER": 440,
        "BADGE": 160, "SEAT BOX": 120, "CONSOLE": 260, "DASH": 240}


def side(name, mat, o, y0, y1, r=.003, node="body", holes=(), **k):
    return slab(name, mat, o, SIDE, y0, y1, r, node, holes=holes, **k)


# --------------------------------------------------------------------------------------------- the frame it stands on
TOWER = [(-4.075, 2.097), (-3.80, 2.117), (-3.690, 2.095), (-3.600, 2.020), (-3.430, 1.790), (-3.080, 1.505), (-2.620, 1.300), (-2.150, 1.080), (-.90, .990), (-.45, 1.060), (.600, 1.060), (.985, .930), (.985, .470),
         (.600, .400), (-2.10, .450), (-2.60, .640), (-3.98, .660), (-4.200, .980), (-4.222, 1.420), (-4.205, 1.700), (-4.160, 2.000)]


def chassis(m, pose):
    """Two long plates with the boom between them, welded to a belly, the beam in front and the tower behind."""
    o = soft(TOWER, [.05, .05, .05, .08, .3, .4, .4, .3, .4, .4, .12, .05, .05, .3, .3, .25, .15, .15, .4, .6, .09])
    holes = [circle(-3.10, 1.150, .070, 32)[::-1], circle(-3.88, 1.32, .055, 28)[::-1]] if not light() else []
    if light():
        left = [side("CHASSIS PLATE", "body", o, .235, .262, .005)]
    else:                                                                                                                 # the axles go through the plates with the cylinders that steer them
        q = _cross(o)
        for x, g in ((0, 1), (-WB, -1)):
            q = q - _cross(rounded([(x - .115, .515), (x + .125, .515), (x + .125, .875), (x - .115, .875)] if g > 0 else [(x - .125, .515), (x + .115, .515), (x + .115, .875), (x - .125, .875)], .04, 4))
        q = sorted(q.to_polygons(), key=len, reverse=True)
        left = [side("CHASSIS PLATE", "body", q[0], .235, .262, .005, holes=[np.asarray(h) for h in q[1:]] + holes, seg=1)]
    boss = [(-3.935, 1.965), (-3.900, 1.880), (-3.780, 1.830), (-3.660, 1.885), (-3.655, 2.060), (-3.740, 2.100), (-3.850, 2.075)]
    left.append(side("BOOM PIN PLATE", "body", cut(boss, .07), .260, .285, .006, seg=1))
    left += [revolve("BOOM PIN", "greased", [(0, .030), (.030, .030), (.036, .025), (.040, .012), (.060, .012), (.063, .006), (.063, 0)], 32, "y").moved(t=(PIVOT[0], .285, PIVOT[1])),
             turned("BOOM PIN BUSH", "blackpaint", [(.064, 0), (.064, .010), (.084, .010), (.088, .006), (.088, 0)], 28).moved(t=(PIVOT[0], .285, PIVOT[1]))]
    left += few([q for x, z in ((-3.735, 2.062), (-3.875, 1.905)) for q in bolt((x, .285, z), (0, 1, 0), .012)])
    m.parts += both(left)
    m.parts.append(tube("BOOM PIN", "greased", [(PIVOT[0], -.29, PIVOT[1]), (PIVOT[0], .29, PIVOT[1])], .055, 24))
    m.parts.append(rbox("BELLY", "body", (1.76, .480, .180), (-1.18, 0, .570), .012, 3) if not light() else rbox("BELLY", "body", (2.7, .48, .2), (-.72, 0, .57), 0, 0))
    if not light():
        m.parts += [tube("CROSS TUBE", "body", [(x, -.24, z), (x, .24, z)], r, 28) for x, z, r in ((-4.12, 1.52, .045), (-3.98, .80, .060), (.52, .86, .05))]
        # from the gearbox over the belly to both axles: shafts with a joint at each end, a hoop round the long one
        z = R - .062
        m.parts += [tube("DRIVE SHAFT", "blackpaint", [(-2.10, 0, z), (-2.52, 0, z)], .040, 14), tube("DRIVE SHAFT", "castiron", [(-2.30, 0, z), (-2.42, 0, z)], .047, 14)]
        m.parts += [tube("DRIVE JOINT", "castiron", [(x, 0, z), (x - .058, 0, z)], .056, 10) for x in (-2.065, -2.503, -.187, -.243)]
        m.parts += few([rbox("SHAFT HOOP", "steel", (.050, q[1], q[2]), (-2.20, q[3], q[4]), 0, 0) for q in ((0, .005, .150, .068, z - .01), (0, .005, .150, -.068, z - .01), (0, .141, .005, 0, z - .085))] + [rbox("SHAFT HOOP", "steel", (.050, .470, .006), (-2.20, 0, z + .068), 0, 0)])
    # the beam in front that carries the stabilisers
    beam = ext(soft([(.700, .455), (1.000, .455), (1.005, .905), (.955, .955), (.700, .955)], [.02, .03, .05, .04, .03]), SIDE, -.500, .500, .012)
    beam = less(beam, ext(soft([(-.30, .52), (.30, .52), (.30, .86), (-.30, .86)], .04), FRONT, .960, 1.2, 0), .010)
    beam = less(beam, ball_box((.73, -.44, .3), (.97, .44, .90), .02), .008)
    m.parts.append(cast("FRONT BEAM", "body", beam, .012) if not light() else rbox("FRONT BEAM", "body", (.30, 1.0, .50), (.85, 0, .705), 0, 0))
    web = cut([(.440, .465), (.640, .465), (.690, .560), (.700, .880), (.640, .985), (.500, .985), (.440, .900)], [.02, .06, .06, .08, .06, .06, .03])
    webs = [slab("LEG BRACKET", "body", web, FRONT, x, x + .022, .002, seg=1) for x in (.712, .966)]
    m.parts += both(webs)


def weight(m, pose):
    """Behind: the counterweight, one casting, and the tank beside the tower with its flat top."""
    lower = ext(flowing([(-3.500, .775), (-3.590, .960), (-3.650, .985), (-4.265, .985), (-4.326, .955), (-4.306, .838), (-4.020, .768), (-3.920, .712), (-3.545, .722)],
                        [.05, .06, .05, .05, .035, .06, .07, .08, .05], .016), SIDE, -1.06, 1.06, .022)
    plan = flowing([(-3.40, -1.06), (-3.40, 1.06), (-4.10, 1.06), (-4.330, .70), (-4.330, -.70), (-4.10, -1.06)], [.02, .02, .16, .30, .30, .16], .040)
    b = meet(lower, ext(plan, TOP, .5, 1.3, 0), .022)
    mid = ext(flowing([(-3.95, .94), (-4.150, 1.387), (-4.268, 1.387), (-4.280, 1.300), (-4.240, 1.070), (-4.228, .94)], [.02, .06, .035, .10, .15, .02], .018), SIDE, -.420, .420, .022)
    b = join(b, mid, .030)
    b = less(b, ext(soft([(-.150, .70), (.150, .70), (.150, .940), (-.150, .940)], .035), FRONT, -4.40, -4.200, .010), .016)          # the pocket for the tow pin
    b = less(b, ball_box((-3.62, -.21, .5), (-3.2, .21, 1.2), .03), .012)                                                         # room for the lifting ram's eye
    m.parts.append(cast("COUNTERWEIGHT", "body", b, .0150, even=1) if not light() else rbox("COUNTERWEIGHT", "body", (.80, 2.1, .26), (-3.92, 0, .855), 0, 0))
    if not light():
        m.parts += [tube("TOW PIN", "zinc", [(-4.350, 0, .700), (-4.350, 0, .985)], .019, 18), slab("TOW EYE", "blackpaint", rounded([(-4.20, -.075), (-4.420, -.075), (-4.420, .075), (-4.20, .075)], .035, 4), TOP, .775, .800, .004),
                    slab("TOW EYE", "blackpaint", rounded([(-4.20, -.075), (-4.420, -.075), (-4.420, .075), (-4.20, .075)], .035, 4), TOP, .875, .900, .004), tube("TOW PIN", "zinc", bent([(-4.350, 0, .985), (-4.350, 0, 1.020), (-4.350, .05, 1.020), (-4.350, .05, .990)], .012), .006, 8)]
    # the tank behind the cab: flat on top to climb on
    sec = flowing([(.262, .960), (.400, .960), (.430, 1.200), (.560, 1.385), (.830, 1.400), (.850, 1.470), (.800, 1.532), (.262, 1.532)], [.01, .04, .12, .10, .05, .05, .035, .01], .018)
    t = ext(sec, FRONT, -3.300, -2.260, .025)
    t = meet(t, ext(flowing([(-2.200, .90), (-2.310, 1.60), (-3.060, 1.60), (-3.460, 1.02), (-3.300, .90)], [.05, .06, .20, .15, .05], .030), SIDE, 0, 1, 0), .022)
    m.parts.append(cast("TANK COVER", "body", t, .0145) if not light() else rbox("TANK COVER", "body", (.95, .55, .30), (-2.75, .54, 1.38), 0, 0))
    arc_ = [(-2.75 + .735 * math.cos(math.radians(a)), .645 + .735 * math.sin(math.radians(a))) for a in (7, 17, 27, 37, 48, 57)]
    low = flowing([(-1.700, .735)] + arc_ + [(-2.400, 1.430), (-2.190, 1.430), (-1.975, 1.160), (-1.890, 1.085), (-1.790, .900)], [.03, .04, .5, .5, .5, .5, .10, .04, .04, .3, .15, .3], .020)
    m.parts.append(cast("TANK", "body", ext(low, SIDE, .255, .985, (.0, .045)), .026, even=1) if not light() else side("TANK", "body", [(-1.70, .735), *arc_[::2], (-2.40, 1.43), (-2.19, 1.43), (-1.90, 1.09)], .255, .985))
    m.parts += seen([revolve("FILLER CAP", "black", [(0, .034), (.040, .034), (.048, .028), (.050, .004), (.058, 0)], 28, "z").moved(t=(-2.52, .56, 1.530)),
                     revolve("FILLER CAP", "sign_yellow", [(0, .026), (.030, .026), (.036, .020), (.038, .003), (.044, 0)], 18, "z").moved(t=(-2.52, .40, 1.530)),
                     slab("GRIP STRIP", "solid_rubber", rounded([(-2.66, .36), (-2.98, .36), (-2.98, .76), (-2.66, .76)], .03, 4), TOP, 1.530, 1.5345, .001)])
    m.parts += few([p for x in np.arange(-2.685, -2.98, -.032) for p in [slab("GRIP STRIP RIB", "solid_rubber", rect(x - .006, .38, x + .006, .74, 0, 1), TOP, 1.533, 1.5385, 0)]])


# --------------------------------------------------------------------------------------------- the engine's box
@functools.lru_cache(4)
def _box(level_):
    sec = flowing([(-.275, .640), (-1.105, .640), (-1.180, .730), (-1.200, 1.300), (-1.150, 1.455), (-1.000, 1.520), (-.520, 1.600), (-.275, 1.605)], [.02, .07, .10, .16, .12, .20, .25, .02], .050)
    b = ext(sec, FRONT, -2.20, -.40, 0)
    s = flowing([(-.665, .640), (-.690, .900), (-.590, 1.120), (-.430, 1.330), (-.405, 1.480), (-.560, 1.640), (-2.020, 1.640), (-2.165, 1.400), (-2.080, 1.080), (-2.060, .850), (-1.990, .640)], [.04, .20, .30, .15, .08, .12, .14, .25, .25, .15, .05], .034)
    return meet(b, ext(s, SIDE, -1.5, 0, 0), .040)


def _radiator() -> list:
    """What stands 45 behind the vanes: a cooler 540 x 245 with its folded fins between flat tubes, a tank at each end on rubber mounts, chaff caught in its lower third."""
    x0, x1, z0, z1, y = -1.905, -1.365, 1.125, 1.370, -1.088
    k = 72 if close() else 20
    x = np.linspace(x0, x1, k + 1)
    fold = np.where(np.arange(k + 1) % 2, y - .0045, y + .0045)
    V = np.concatenate([np.stack([x, fold, 0 * x + z], 1) for z in (z0, z1)])
    j, n = np.arange(k), k + 1
    ps = [part("COOLER FIN", "castiron", V, np.concatenate([np.stack([j, j + n + 1, j + 1], 1), np.stack([j, j + n, j + n + 1], 1)])[:, ::-1], 10)]
    ps += [rbox("COOLER TUBE", "steel", (x1 - x0, .012, .004), ((x0 + x1) / 2, y - .001, z), 0, 0) for z in np.linspace(z0, z1, 9 if close() else 4)]
    ps += [rbox("COOLER TANK", "blackpaint", (.040, .050, z1 - z0 + .004), (x, y + .012, (z0 + z1) / 2), .008, 1) for x in (x0 - .018, x1 + .018)]
    if close():
        ps += [rbox("COOLER MOUNT", "rubber", (.034, .034, .016), (x, y + .012, z1 + .009), 0, 0) for x in (x0 - .018, x1 + .018)]
        q = np.random.default_rng(17)
        for _k in range(16):                                                                                              # straw and leaves the fan drew in
            a, c, u = q.uniform(0, math.pi), np.array([q.uniform(x0 + .02, x1 - .02), y - .0065, z0 + .010 + .075 * q.random() ** 2]), q.uniform(.006, .016)
            d, e = np.array([math.cos(a), 0, math.sin(a)]) * u, np.array([-math.sin(a), 0, math.cos(a)]) * .0011
            ps.append(part("CHAFF", "straw", np.array([c - d - e, c + d - e, c + d + e, c - d + e]), np.array([(0, 1, 2), (0, 2, 3)]), 10))
        for p in ps[-16:]:
            if p.N[:, 1].mean() > 0:
                p.T, p.N = p.T[:, ::-1], -p.N
    return ps


def engine(m, pose):
    """The engine in its box beside the boom: a hood that opens, a black tub below, grilles that show a dark inside, the exhaust."""
    f = _box(DETAIL[0])
    if light():
        m.parts += [cast("ENGINE COVER", "body", f, .03), tube("EXHAUST", "blackpaint", [(-1.88, -.50, 1.55), (-1.88, -.50, 1.92)], .035, 6)]
        return
    cut = lambda z0, z1: ball_box((-3, -2, z0), (1, 0, z1), .0005)                                                        # noqa: E731
    hood, tub = meet(f, cut(1.007, 3), .004), meet(f, cut(0, 1.001), .004)
    # the mouth of the radiator at the side, and one more in the front end
    mouth = soft([(-1.330, 1.110), (-1.960, 1.110), (-1.985, 1.300), (-1.930, 1.385), (-1.330, 1.385), (-1.290, 1.330), (-1.290, 1.150)], [.03, .04, .05, .04, .04, .03, .03])
    hood = less(hood, ext(mouth, SIDE, -1.4, -1.040, .006), .014)
    m.parts += [cast("ENGINE COVER", "body", hood, .0125, even=1), cast("ENGINE TUB", "plastic", tub, .016, even=2)]
    m.parts.append(slab("ENGINE GRILLE BACK", "dark", grown(mouth, -.002), SIDE, -1.045, -1.041, 0))
    m.parts += _radiator()
    n = 13 if close() else 7
    for x in np.linspace(-1.33, -1.945, n):
        m.parts.append(rbox("GRILLE FIN", "blackpaint", (.010, .040, .268), (x, -1.150, 1.247), 0, 0).moved(R=[[.80, .60, 0], [-.60, .80, 0], [0, 0, 1]], t=(x - .80 * x + .60 * 1.150, -1.150 + .60 * x + .80 * 1.150, 0)))
    m.parts.append(rbox("GRILLE BAR", "blackpaint", (.66, .012, .014), (-1.637, -1.160, 1.247), .003, 1))
    # slots in the top, following the hood
    slots = [slab("HOOD SLOT", "dark", rounded([(x - .012, y - .075), (x + .012, y - .075), (x + .012, y + .075), (x - .012, y + .075)], 0, 1), FLAT, 0, .0015, 0) for y in (-.92, -.71) for x in np.linspace(-1.40, -1.88, 9)]
    for p in slots if close() else slots[::2]:
        k = len(p.V) and p.V[:, :2].mean(0)
        q, nn = hit(f, (k[0], k[1], 2.4), (0, 0, -1))
        F, at = against(q, nn, (0, 1, 0))
        o = p.moved(t=(-k[0], -k[1], 0))
        m.parts += stuck([Part(o.name, o.mat, o.V * [-1, 1, 1], o.T[:, ::-1], o.N * [-1, 1, 1], o.node)], f, (F, at), .0012)
    # handle, lock, hinges of the hood; clips of the tub
    q, nn = hit(f, (-1.00, -2, 1.075), (0, 1, 0))
    W1 = against(q, nn)
    m.parts += [laid(slab("HOOD HANDLE", "black", rect(-.065, -.022, .065, .022, .020, 5), FLAT, -.004, .010, .004), W1), laid(slab("HOOD HANDLE", "zinc", rect(-.050, -.010, .030, .010, .008, 3), FLAT, .010, .016, .003), W1),
                laid(revolve("LOCK", "zinc", [(0, .016), (.007, .015), (.009, .010), (.009, 0)], 14, "z").moved(t=(.045, 0, 0)), W1)]
    m.parts += [q_ for x in (-.85, -1.75) for q_ in hinge((x, -.300, 1.604), (1, 0, 0), (0, 0, 1), .10, .009, .04)]
    for x in (-.80, -1.30, -1.85):
        q, nn = hit(f, (x, -2, .930), (0, 1, 0))
        m.parts += [laid(revolve("TUB SCREW", "zinc", [(0, .006), (.010, .006), (.013, .003), (.014, 0)], 14, "z"), against(q, nn))]
    # exhaust: a pipe with a heat shield and a slanted end; the air's pre-cleaner
    m.parts += [tube("EXHAUST SHIELD", "blackpaint", [(-1.985, -.440, 1.52), (-1.985, -.440, 1.760)], .058, 28), tube("EXHAUST", "steel", bent([(-1.985, -.440, 1.70), (-1.985, -.440, 1.880), (-2.075, -.440, 1.960)], .07, 6), .036, 24),
                tube("EXHAUST", "dark", [(-2.070, -.440, 1.9560), (-2.0765, -.440, 1.9615)], .032, 20)]
    m.parts += few([rbox("SHIELD SLOT", "dark", (.004, .010, .15), (-1.985 + .0575 * math.cos(a), -.440 + .0575 * math.sin(a), 1.655), 0, 0) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)])
    m.parts += [revolve("PRE-CLEANER", "black", [(0, .150), (.050, .148), (.075, .125), (.078, .060), (.070, .050), (.045, .042), (.040, 0)], 32, "z").moved(t=(-.80, -.440, 1.585)), revolve("PRE-CLEANER RING", "clear", [(.0785, .118), (.0800, .110), (.0800, .070), (.0785, .062)], 32, "z").moved(t=(-.80, -.440, 1.585))]


# --------------------------------------------------------------------------------------------- wheels, axles, mudguards
def traction_tyre():
    """A cross-ply tyre for building sites: heavy slanted lugs that meet in the middle and run down over the shoulder."""
    lug = [(.50, 1.01), (.34, .70), (.10, .34), (-.28, -.06), (.10, -.06), (.62, .44), (.90, 1.01)]
    other = [(u + .5, -v) for u, v in lug[::-1]]
    ps = tyre(R, W, .322, [(lug, 0), (other, 0)], 20, .040, crown=.10, n=32 if close() else None)
    if not close():
        if not light():                                                                                                  # the same lugs, plain
            P, b, one = 2 * math.pi * R / 20, W / 2, []
            fall = lambda v: .10 * b * (abs(v) / b) ** 2.6                                                              # noqa: E731
            H = R - .322
            half_ = [(.322, b * .78), (.352, b * .865), (.322 + .3 * H, b * .97), (.322 + .55 * H, b), (.322 + .82 * H, b * .955)] + [(R - .040 - fall(v * b), v * b) for v in (.86, .45)]
            ps[0] = _kit._revolved("TYRE", "solid_rubber", [(r, -y) for r, y in half_] + half_[::-1], 30, 50)
            for o in ([lug[k] for k in (0, 2, 3, 4, 5, 6)], [other[k] for k in (0, 1, 2, 3, 4, 6)]):
                q = _kit.slab("TYRE BLOCK", "solid_rubber", np.array(o) * [P, b], FLAT, -.012, .040, 0)
                q.T = q.T[~(q.V[q.T][:, :, 2] < -.0119).all(1)]
                one.append(_kit._wrapped(q, R - .040, lambda v: .10 * b * (np.abs(v) / b) ** 2.6))
            ps[1:] = around([joined(one)], 20)
        return ps
    P, b = 2 * math.pi / 20, W / 2
    one = []                                                                                                              # the lugs with sharp edges, without what of them lies in the tyre
    for o in (lug, other):
        q = _kit.slab("TYRE BLOCK", "solid_rubber", np.array(o) * [P * R, b], FLAT, -.006, .040, 0, angle=35)
        q.T = q.T[~(q.V[q.T][:, :, 2] < -.0059).all(1)]
        one.append(_kit._wrapped(q, R - .040, lambda v: .10 * b * (np.abs(v) / b) ** 2.6))
    ps[1] = around([joined(one)], 20)[0]
    for s in (1, -1):                                                                                                     # the lugs' feet on the shoulder
        r = np.array([R - .024, R - .060, R - .105, R - .125])
        a0, a1 = np.array([.50, .53, .60, .66]) * P, np.array([.90, .89, .86, .82]) * P
        o = np.concatenate([np.stack([r * np.cos(a0), r * np.sin(a0)], 1), np.stack([r * np.cos(a1), r * np.sin(a1)], 1)[::-1]])
        q = side("TYRE BLOCK", "solid_rubber", o, *sorted((s * b * .86, s * b * .985)), r=0, angle=35)
        q.T = q.T[~(np.abs(q.V[:, 1]) < b * .87)[q.T].all(1)]
        ps.append(around([q], 20, 0 if s > 0 else P / 2)[0])
    return ps


def rim_24():
    """A deep dished steel rim with its lock ring, a planetary hub in the middle."""
    b = W / 2
    ps = [turned("RIM", "wheelpaint", [(.250, .050), (.282, .058), (.296, .080), (.300, b * .74), (.318, b * .80), (.336, b * .86), (.3400, b * .84), (.312, b * .70), (.310, -b * .8), (.298, -b * .8), (.298, .044), (.250, .044)], 40),
          turned("DISC", "wheelpaint", [(0, .046), (.150, .046), (.170, .052), (.232, .052), (.252, .044), (.262, .030), (0, .030)], 28, 15)]
    if light():
        return ps[1:]
    if not close():                                                   # few corners from the start: thinned from the fine one the disc closes up in large triangles
        ps = [turned("RIM", "wheelpaint", [(.250, .044), (.296, .070), (.300, b * .74), (.336, b * .86), (.312, b * .70), (.310, -b * .8), (.298, -b * .8), (.298, .044)], 32),
              turned("DISC", "wheelpaint", [(.124, .046), (.232, .052), (.262, .044), (.124, .0405)], 32),
              turned("HUB", "castiron", [(0, .136), (.060, .136), (.104, .124), (.118, .068), (.142, .054), (.142, .040), (.122, .040), (.104, .078), (0, .078)], 32)]
        return ps + around([revolve("WHEEL BOLT", "zinc", [(0, .025), (.019, .020), (.019, 0)], 6, "y", 20).moved(t=(.196, .052, 0))], 8)
    ps[1] = turned("DISC", "wheelpaint", [(.124, .046), (.150, .046), (.170, .052), (.232, .052), (.252, .046), (.262, .044), (.124, .0405)], 28, 15)       # open in the middle: the hub's pocket goes round the axle's end
    ps += [turned("LOCK RING", "wheelpaint", [(.3185, b * .805), (.328, b * .865), (.331, b * .855), (.324, b * .79)], 40),
           turned("HUB", "castiron", [(0, .130), (.088, .130), (.104, .124), (.112, .110), (.118, .072), (.130, .062), (.142, .056), (.142, .040), (.122, .040), (.104, .078), (.058, .078), (.058, .048), (0, .048)], 28),
           turned("HUB CAP", "castiron", [(0, .140), (.052, .140), (.058, .136), (.060, .126), (0, .126)], 24), revolve("OIL PLUG", "zinc", [(0, .012), (.012, .012), (.013, .010), (.013, 0)], 6, "y").moved(t=(.076, .129, 0))]
    ps += few(around([revolve("HUB BOLT", "blackpaint", [(0, .009), (.0095, .008), (.0095, 0)], 6, "y", 20).moved(t=(.096, .127, 0))], 12, .1))
    nut = [revolve("WHEEL NUT", "zinc", [(0, .034), (.0095, .032), (.0095, .020), (.019, .019), (.019, 0)], 6, "y", 20), revolve("WHEEL NUT", "zinc", [(0, .005), (.026, .004), (.026, 0)], 12)] if close() else [revolve("WHEEL BOLT", "zinc", [(0, .025), (.019, .025), (.019, 0)], 6, "y", 20)]
    ps += around([p.moved(t=(.196, .052, 0)) for p in nut], 8)
    ps += few([tube("VALVE", "seal", [(.300, .06, .03), (.305, .110, .03)], .0055, 8)])
    return ps


def _mudguard(x0, a0, a1, end=.030):
    """A black guard over a wheel: a bent sheet with rolled edges, its ends drawn out."""
    a = np.radians(np.linspace(a0, a1, 36 if close() else 20 if not light() else 7))
    r = .698 + np.where(np.degrees(a) > (a0 + a1) / 2, end, .030) * ease((np.abs(np.degrees(a) - (a0 + a1) / 2) - abs(a1 - a0) / 2 + 30) / 60)
    P = np.stack([x0 + r * np.cos(a), 0 * a, R + r * np.sin(a)], 1)
    out = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    y0, y1 = TR - W / 2 - .005, TR + W / 2 + .012
    s = [(-.030, y1), (-.028, y1 + .008), (.003, y1 + .008), *([(.009, y1 + .004)] if close() else []), (.014, y1 - .004), (.018, y1 - .03), (.022, (y0 + y1) / 2), (.018, y0 + .03), (.012, y0), (.005, y0), (.010, y0 + .03), (.014, (y0 + y1) / 2), (.010, y1 - .032), (.004, y1 - .008), (-.004, y1), (-.022, y1)]
    if light():
        s = [(0, y0), (0, y1), (.015, y1), (.015, y0)]
    return bar("FENDER", "plastic", P, s, out, angle=20)


def _axles() -> list:
    """Both axles with their steering, the wheels straight ahead: the pieces the machine of parts is made of."""
    from types import SimpleNamespace as V
    from ..machine_parts import steering as ST, telehandler_17 as T17
    lv, ps = "close" if close() else "near", []
    pick = lambda a, b, c: a if close() else b                                                                            # noqa: E731
    v = lambda **k: V(level=lv, near=True, close=close(), pick=pick, **k)                                                 # noqa: E731
    flat = lambda q: [p for p in q.parts]                                                                                 # noqa: E731
    for x, g in ((0, 1), (-WB, -1)):
        ps += [p.moved(t=(x, 0, R)) for p in flat(T17.axle(v(track=TR - .20, wide=.20 + .4 * W - .13, r=R * .19, steered=True)))]
        k = T17.steered_by(g, TR, R, W)
        q, r = ST.fitted(k, TR, W, T17.MOST_TURN, WB), k.r * ST.ROD
        at = (x + g * q.rod, 0, R + k.high)
        ps += [p.moved(t=at) for p in flat(ST.barrel(v(half=q.end - q.stroke - k.r * 1.3, r=k.r, back=q.rod, drop=k.high - k.beam * .8, ahead=g))) + flat(ST.rod(v(end=q.end, r=r)))]
        t = math.atan2(q.back - q.rod, q.arm + TR - q.end) * g
        M = np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]])
        mine = [p.moved(M, (at[0], q.end, at[2])) for p in flat(ST.tie(v(long=q.long, r=r)))] + [p.moved(t=(x, TR, R)) for p in flat(ST.knuckle(v(tall=k.tall, root=k.root, ahead=g * q.back, over=q.arm, high=k.high, r=r)))]
        ps += both(mine)
    return ps


def wheels(m, pose):
    t = traction_tyre() + rim_24()
    m.parts += on_axle(t, 0, TR, R, ("wheel_fl", "wheel_fr")) + on_axle(t, -WB, TR, R, ("wheel_rl", "wheel_rr"))
    m.axles = [Axle(0, TR, R, W, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True, steered=True), Axle(-WB, TR, R, W, {"L": "wheel_rl", "R": "wheel_rr"}, driven=True, steered=True)]
    m.parts += both([_mudguard(0, 53, 163), _mudguard(-WB + .010, 64, 168, .010)])
    if light():
        m.parts += [rbox("AXLE", "castiron", (.2, 1.6, .2), (x, 0, R), 0, 0) for x in (0, -WB)]
        return
    m.parts += _axles()
    # what holds the mudguards
    for x0, ang in ((0, 75), (0, 135), (-WB, 85), (-WB, 140)):
        a = math.radians(ang)
        p = np.array([x0 + .699 * math.cos(a), 0, R + .699 * math.sin(a)])
        path = [(p[0], .255, p[2] - .020), (p[0], 1.10, p[2] - .008)] if x0 else bent([(p[0], .280, .960), (p[0], .280, p[2] - .018), (p[0], 1.10, p[2] - .008)], .07)
        m.parts += both([tube("FENDER STAY", "blackpaint", path, .016, 8)] + ([rbox("FENDER STAY", "blackpaint", (.09, .012, .12), (p[0], .268, .985), .003, 1)] if not x0 and not light() else []))


# --------------------------------------------------------------------------------------------- the stabilisers
def lamp_pod(m, name, at, to, size=(.115, .075, .046), kind="work", bow=True):
    """A work lamp as on such roofs: a cast pod with six lights behind a ribbed glass, in a yoke of flat steel on a bent foot. Drawn plainly – four of them stand up there."""
    w, h, d = size
    F, o = against(at, to), rect(-w / 2, -h / 2, w / 2, h / 2, .012, 2 if close() else 1)
    i_ = rect(-w / 2 + .009, -h / 2 + .009, w / 2 - .009, h / 2 - .009, .006, 1)
    ps = [_kit.slab("WORK LAMP", "blackpaint", o, FLAT, -d, 0, .006 if close() else 0, seg=1, holes=()), _kit.slab("WORK LAMP BEZEL", "blackpaint", o, FLAT, 0, .010, 0, holes=[i_]), _kit.slab("WORK LAMP", "reflector", i_, FLAT, .0005, .001, 0)]
    spots = [(u * w, v * h) for u in (-.28, 0, .28) for v in (-.19, .19)]
    ps += [_kit.slab("WORK LAMP CUP", "chrome", circle(u, v, .16 * h, 6), FLAT, .001, .0022, 0) for u, v in spots] if close() else []
    ps += [tagged(_kit.slab("WORK LAMP", "led", circle(u, v, .073 * h if close() else .133 * h, 6 if close() else 4), FLAT, .0022, .0030, 0), name, "source") for u, v in spots]
    n = 9 if close() else 0                                                                                               # the glass: upright ribs
    x = np.linspace(i_[:, 0].min(), i_[:, 0].max(), 2 * n + 1) if n else np.array([i_[:, 0].min(), i_[:, 0].max()])
    up = np.where(np.arange(len(x)) % 2, .0088, .0070)
    V = np.concatenate([np.stack([x, 0 * x + q, up], 1) for q in (i_[:, 1].min(), i_[:, 1].max())])
    k, j = len(x), np.arange(len(x) - 1)
    ps.append(tagged(_kit.part("WORK LAMP GLASS", "clear", V, np.concatenate([np.stack([j, j + 1, j + k + 1], 1), np.stack([j, j + k + 1, j + k], 1)]), 20), name, "lens"))
    m.lamps.append(Lamp(name, kind, tuple(float(q) for q in at), tuple(unit(*to).tolist()), w * .85, h * .85))
    if not bow:
        m.parts += [laid(p, F) for p in ps]
        return
    y0, y1, t = -h / 2 - .016, .008, .004                                                                                   # the yoke, 20 wide
    U = [(-w / 2 - t - .001, y0 - t), (w / 2 + t + .001, y0 - t), (w / 2 + t + .001, y1), (w / 2 + .001, y1), (w / 2 + .001, y0), (-w / 2 - .001, y0), (-w / 2 - .001, y1), (-w / 2 - t - .001, y1)]
    ps.append(_kit.slab("WORK LAMP BOW", "blackpaint", np.array(U), FLAT, -d * .5 - .010, -d * .5 + .010, 0))
    if close():
        ps += [q for s in (1, -1) for q in _kit.bolt((s * (w / 2 + t + .001), 0, -d * .5), (s, 0, 0), .012, washer=False)]
    out = [laid(p, F) for p in ps]
    # its foot: 8 mm steel, bent forward under the yoke and bolted to it
    s = 1 if to[0] > 0 else -1
    b = np.array(at) - unit(*to) * d * .5 - [0, 0, h / 2 + .018]
    L = np.array([(-.018, 0), (.022, 0), (.022, -.008), (.004, -.008), (.004, -.075), (-.004, -.075), (-.004, -.008), (-.018, -.008)]) * [s, 1]
    out.append(_kit.slab("WORK LAMP FOOT", "blackpaint", _kit._ccw(L + b[[0, 2]]), SIDE, b[1] - .016, b[1] + .016, 0))
    if close():
        out += _kit.bolt((b[0], b[1], b[2] - .008), (0, 0, -1), .012, washer=False)
    m.parts += out


def _rx(deg):
    """A turn in the front view (y towards z)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


SOLE = (.768, 1.145)                                           # the foot's sole reaches from here to here along the machine: under both its ears, which stand between the leg's plates (as long as on the drawing)


def legs(m, pose):
    """Two stabilisers: folded up beside the boom, or down on their feet; the ram's length follows."""
    d = SWING * float(pose.get("legs", 0))
    h, f = np.array(HINGE), np.array(FOOT)
    t = (f - h) / np.linalg.norm(f - h)
    n = np.array([-t[1], t[0]])                                                                                        # away from the wheel: towards the boom
    L = float(np.linalg.norm(f - h))
    at = lambda s, k: tuple(h + t * s + n * k)                                                                         # noqa: E731 – along the leg, across it
    pin_leg, pin_frame = np.array((.915, 1.622)), np.array((.560, .895))
    o = cut([at(-.075, -.030), at(-.055, .075), at(.45, .120), at(.900, .240), at(1.035, .262), at(1.105, .190), at(1.075, .075), at(L + .068, .055), at(L + .055, -.043), at(L * .6, -.085), at(.10, -.080)], [.05, .06, .3, .10, .06, .05, .05, .05, .05, .3, .06])
    ps = [slab("LEG PLATE", "body", o, FRONT, x, x + .018, .004, "leg_l", seg=1) for x in (.766, .934)]
    inner = cut([at(.06, -.055), at(.06, .055), at(.47, .085), at(.84, .155), at(L - .15, .040), at(L - .15, -.050), at(L * .6, -.065)], .03)
    ps.append(slab("LEG BOX", "body", inner, FRONT, .778, .936, .008, "leg_l", seg=1))
    ps += pin((.7665, *f), (.9595, *f), .026, node="leg_l") + pin((.7665, *pin_leg), (.9595, *pin_leg), .024, node="leg_l")
    ps += [turned("PIN BOSS", "body", [(.030, 0), (.030, .008), (.050, .008), (.054, .004), (.054, 0)], 20).moved(R=[[0, 1, 0], [-1, 0, 0], [0, 0, 1]], t=(.952, *q), node="leg_l") for q in (f, pin_leg)] if not light() else []
    # a stripe that says: keep clear
    if not light():
        for k in range(5):
            a, b = .30 + k * .095, .30 + k * .095 + .048
            ps.append(slab("LEG STRIPE", "white" if k % 2 else "gasred", [at(a, -.030), at(b, -.030), at(b + .045, .055), at(a + .045, .055)], FRONT, .952, .9527, 0, "leg_l"))
    # the foot hangs on its pin and lies flat on the ground at the end
    foot = [slab("LEG FOOT", "blackpaint", cut([(-.222, -.085), (.222, -.085), (.244, -.070), (.222, -.062), (-.222, -.062), (-.244, -.070)], .008), FRONT, SOLE[0], SOLE[1], .006)]
    foot += [slab("LEG FOOT EAR", "blackpaint", cut([(-.110, -.064), (.110, -.064), (.045, .030), (.0, .050), (-.045, .030)], [.01, .01, .05, .04, .05]), FRONT, x, x + .016, .003, seg=1) for x in (.788, .914)]
    # two webs from ear to ear, beside the pin; before them a low rib to the toe
    foot += few([side("LEG FOOT WEB", "blackpaint", [(.803, -.064), (.915, -.064), (.915, -.026), (.803, -.026)], y - .005, y + .005, 0) for y in (-.080, .080)])
    foot += few([side("LEG FOOT RIB", "blackpaint", [(.975, -.064), (1.120, -.064), (1.112, -.054), (.990, -.036), (.975, -.036)], y - .005, y + .005, 0) for y in (-.150, .150)])
    k = float(pose.get("legs", 0))
    foot = [p.moved(_rx(90 * (1 - k)), (0, *f), node="leg_l") for p in foot]
    if d:                                                                                                                   # it stays as it is while the leg turns
        c = np.array([0, *h])
        ps = [p.moved(_rx(d), c - _rx(d) @ c) for p in ps]
        new = _rx(d) @ (np.array([0, *f]) - c) + c
        foot = [p.moved(t=new - np.array([0, *f])) for p in foot]
        pin_leg = (_rx(d) @ (np.array([0, *pin_leg]) - c) + c)[1:]
    ps += foot
    ps += ram("LEG RAM", (.852, *pin_frame), (.852, *pin_leg), .046, .420, "leg_l", ports=(.12, .90), way=(1, 0, 0), across=(1, 0, 0))
    m.parts += both(ps, node="leg_r")
    m.parts += both(pin((.7125, *h), (.9875, *h), .030) + pin((.7125, *pin_frame), (.9875, *pin_frame), .024))
    if not light():                                                                                                         # hoses from the block on the beam
        a = port((.852, *pin_frame), (.852, *pin_leg), .046, .420, .12, (1, 0, 0))
        m.parts += both(hose([(1.000, .330, .800), (1.050, .380, .800), (1.030, .500, .900), tuple(a + [.06, 0, 0]), tuple(a)], .0095) + [rbox("VALVE BLOCK", "zinc", (.040, .09, .07), (1.010, .310, .800), .004, 1)])


# --------------------------------------------------------------------------------------------- the cab
FRONT_LINE = [(-.625, 1.560), (-.630, 1.770), (-.719, 2.060), (-.828, 2.370), (-.922, 2.570)]
CAB = [(-.930, 1.110), (-.720, 1.360), (-.625, 1.560), (-.625, 1.780), (-.712, 2.060), (-.826, 2.380), (-.940, 2.600), (-1.045, 2.658), (-1.500, 2.686), (-1.960, 2.680), (-2.095, 2.620), (-2.185, 2.400), (-2.285, 2.060), (-2.327, 1.850),
       (-2.312, 1.700), (-2.165, 1.520), (-1.930, 1.200), (-1.790, 1.110)]
CAB_R = [.10, .20, .25, .4, 1.5, 1.0, .12, .15, 1.5, .20, .12, 1.0, .8, .14, .12, .3, .16, .10]
DOOR = [(-.875, 1.168), (-.705, 1.400), (-.655, 1.560), (-.690, 1.760), (-.790, 2.060), (-.915, 2.340), (-1.020, 2.520), (-1.110, 2.600), (-1.350, 2.625), (-1.668, 2.640), (-1.668, 1.168)]
DOOR_R = [.05, .15, .2, .4, 1.2, .8, .15, .10, 1.0, .03, .03]
UPPER = [(-.785, 1.805), (-.840, 2.040), (-.930, 2.260), (-1.020, 2.425), (-1.100, 2.508), (-1.350, 2.538), (-1.595, 2.548), (-1.595, 1.835), (-1.540, 1.812)]
LOWER = [(-.915, 1.240), (-.870, 1.400), (-.890, 1.560), (-.930, 1.670), (-1.050, 1.688), (-1.595, 1.688), (-1.595, 1.240)]
QUARTER = [(-1.745, 1.480), (-1.745, 2.545), (-1.930, 2.532), (-2.050, 2.480), (-2.170, 2.120), (-2.232, 1.930), (-2.225, 1.855), (-2.110, 1.780), (-2.060, 1.690), (-1.995, 1.480)]
UPPER_R, LOWER_R, QUARTER_R = [.03, 1.0, 1.0, .20, .10, .5, .02, .03, .05], [.05, .20, .25, .06, .10, .04, .04], [.03, .03, .4, .09, 1.0, .10, .05, .10, .20, .04]


def _wall(z):
    """Where the cab's left side is at a height."""
    return CAB1 - LEAN * (z - 1.20)


def left_plane(out=0.0):
    """The left side as one sees it: u backwards, v up along the slope from z = 1.2, w outwards."""
    c = 1 / math.hypot(1, LEAN)
    v, n = np.array([0, -LEAN * c, c]), np.array([0, c, LEAN * c])
    return np.stack([[-1, 0, 0], v, n], 1).astype(float), np.array([0, CAB1, 1.20]) + n * out


def seen_left(o):
    o = np.asarray(o, float)
    return np.stack([-o[:, 0], o[:, 1] - 1.20], 1)


def between(a, b, out_=1.0):
    """The plane across the cab through two points of the side view: u to the left side, v from a to b, w outwards."""
    a, b = np.array([a[0], 0, a[1]], float), np.array([b[0], 0, b[1]], float)
    v = unit(*(b - a))
    n = np.array([v[2], 0, -v[0]]) * out_
    return np.stack([np.cross(v, n), v, n], 1), a, float(np.linalg.norm(b - a))


MID = (CAB0 + CAB1) / 2 - .01
F_WIND, A_WIND, L_WIND = between((-.672, 1.700), (-.925, 2.500))
F_REAR, A_REAR, L_REAR = between((-2.305, 1.880), (-2.112, 2.530), -1)
WIND = [(-.415, .0), (.415, .0), (.400, .810), (-.415, .810)]


def _turned(o, F, mid):
    """An outline drawn from its middle in the cab -> in the plane ``between``, whose u may run to the right."""
    s = 1 if F[1, 0] > 0 else -1
    o = np.asarray(o, float) * [s, 1]
    return o + [s * mid, 0]


def bow_(u, v):
    return -.020 * np.sin(np.clip(v / L_WIND, 0, 1) * math.pi) + 0 * u


@functools.lru_cache(4)
def _line(level_):
    return flowing(CAB, CAB_R, .034)


def cab_line():
    return _line(DETAIL[0])


@functools.lru_cache(4)
def _shell(level_):
    """The cab as one body: skin, posts and rims in one, leaning in on its left."""
    out = ext(cab_line(), SIDE, CAB0, CAB1, (.020, .046))
    inn = ext(grown(cab_line(), -.056), SIDE, CAB0 + .035, CAB1 - .052, .02)
    b = less(out, inn, .006)
    door = ext(grown(soft(DOOR, DOOR_R), .008), SIDE, CAB1 - .10, CAB1 + .3, 0)
    b = less(b, door, .008)
    b = less(b, ext(soft(QUARTER, QUARTER_R), SIDE, CAB1 - .10, CAB1 + .3, 0), .014)
    right = soft([(-.840, 1.720), (-.900, 2.130), (-1.040, 2.480), (-1.120, 2.550), (-1.930, 2.560), (-2.040, 2.480), (-2.215, 1.930), (-2.190, 1.800), (-2.050, 1.720)], [.04, 1.0, .15, .08, .10, .10, .8, .06, .05])
    b = less(b, ext(right, SIDE, CAB0 - .3, CAB0 + .06, 0), .014)
    for F, a, L, o in ((F_WIND, A_WIND, L_WIND, soft(WIND, .07)), (F_REAR, A_REAR, L_REAR, soft([(-.400, .035), (.400, .035), (.385, L_REAR), (-.400, L_REAR)], .06))):
        b = less(b, ext(_turned(o, F, MID), np.eye(3), -.16, .12, 0).at(a, F), .014)
    b = less(b, ext(soft([(-1.150, MID - .36), (-1.150, MID + .34), (-1.940, MID + .34), (-1.940, MID - .36)], .06), TOP, 2.5, 3, 0), .012)
    return b.warped(lambda P: P + np.stack([0 * P[:, 0], LEAN * (P[:, 2] - 1.20) * np.clip((P[:, 1] - CAB0) / (CAB1 - CAB0), 0, 1.3), 0 * P[:, 0]], 1), .02)


def shell(m, pose):
    """The cab's body, its skirt with the steps, the bars over the driver."""
    m.parts.append(cast("CAB", "blackpaint", _shell(DETAIL[0]), .0115, even=2.6, tol=1.6))
    # the skirt under it, bent round the front wheel
    o = flowing([(-.660, .725), (-.700, .900), (-.620, 1.080), (-.560, 1.200), (-.560, 1.420), (-.690, 1.420), (-.900, 1.118), (-1.880, 1.118), (-1.800, .900), (-1.690, .725)], [.03, .15, .15, .05, .05, .06, .06, .03, .2, .04], .020)
    b = ext(o, SIDE, .300, 1.215, (.02, .036))
    b = less(b, ball_box((-1.492, .985, .60), (-1.068, 1.4, 1.075), .035), .024)
    if not light():                                                                                                         # two lids that lie in it
        m.parts += [side("SKIRT LID", "plastic", cut([(x0, .770), (x0, 1.070), (x1, 1.070), (x1 + .02, .770)], .035), 1.208, 1.2185, 0) for x0, x1 in ((-.780, -1.040), (-1.520, -1.720))]
    m.parts.append(cast("CAB SKIRT", "plastic", b, .0115, even=2) if not light() else rbox("CAB SKIRT", "plastic", (1.15, .9, .40), (-1.25, .75, .92), 0, 0))
    m.parts.append(slab("FUEL TANK", "blackpaint", flowing([(-.720, .500), (-.680, .720), (-2.060, .720), (-2.010, .500)], .04, .016), SIDE, .262, 1.040, .025, seg=5 if close() else 2) if not light() else rbox("FUEL TANK", "blackpaint", (1.3, .75, .22), (-1.37, .65, .61), 0, 0))
    m.parts.append(both([side("SIDE BOX", "blackpaint", cut([(-.720, .500), (-.680, .640), (-2.040, .640), (-2.010, .500)], .03), .262, .960, .012)])[1])
    m.parts += both([rbox("CAB MOUNT", "rubber", (.10, .10, .11), (x, .300, 1.075), .008, 1) for x in (-1.05, -1.75)])[:2]
    # two steps with holes in them
    if light():
        m.parts.append(rbox("STEP", "zinc", (.40, .2, .04), (-1.28, 1.10, .56), 0, 0))
        return
    for z, y0, y1 in ((.775, 1.000, 1.205), (.548, 1.020, 1.225)):
        holes = [circle(x, y, .015, 6)[::-1] for x in np.linspace(-1.115, -1.445, 6) for y in np.linspace(y0 + .045, y1 - .045, 3)] if close() else []
        m.parts.append(slab("STEP", "zinc", rounded([(-1.075, y0), (-1.485, y0), (-1.485, y1), (-1.075, y1)], .012, 3), TOP, z - .004, z, 0, holes=holes))
        m.parts += [slab("STEP EDGE", "zinc", rect(-1.485, z - .034, -1.075, z, .004, 2), SIDE, y - .004, y, .0015, seg=1) for y in (y1, y0 + .004)]
    m.parts += [slab("STEP SIDE", "blackpaint", rounded([(1.060, .512), (1.212, .512), (1.200, .800), (1.120, .800)], .02, 2), FRONT, x - .003, x + .003, 0) for x in (-1.072, -1.488)]
    m.parts += few([q for x in (-1.092, -1.468) for z in (.534, .761) for q in map(_step_bolt, bolt((x, 1.208 if z > .7 else 1.228, z), (0, 1, 0), .012, washer=False))])
    # bars over the driver's head
    for x in np.linspace(-1.24, -1.86, 6):
        m.parts.append(rbox("ROOF BAR", "blackpaint", (.028, .74, .050), (x, MID - .01, 2.640), .008, 1))
    # a rail to hold on to, left of the door and behind it
    m.parts += [tube("GRIP", "rubber", bent([(-2.215, _wall(1.92) - .01, 1.905), (-2.185, _wall(1.95) + .055, 1.96), (-2.075, _wall(2.35) + .055, 2.30), (-2.090, _wall(2.4) - .01, 2.385)], .04), .013, 12)]
    m.parts += [tube("GRAB RAIL", "blackpaint", bent([(-.700, _wall(1.26) - .01, 1.262), (-.672, _wall(1.3) + .055, 1.300), (-.622, _wall(1.5) + .055, 1.500), (-.636, _wall(1.7) + .055, 1.700), (-.678, _wall(1.86) + .055, 1.852), (-.706, _wall(1.88) - .01, 1.878)], .035), .014, 14 if close() else 6)]


def pane_in(name, outline, *a, **k):
    """``machine_kit.pane_in``, close up with the bends of its edge in steps of .25 mm: three rings of rubber follow each point."""
    if not light():
        q = max(_cross(outline).simplify(.0005 if close() else .0025).to_polygons(), key=len)
        outline, k = (q, {**k, "fine": True} if close() else k) if len(q) < len(outline) else (outline, k)
    ps = _kit.pane_in(name, outline, *a, **k)
    for p in ps:                                                                                                          # the black print: only the face one sees through the glass from both sides
        if p.name.endswith(" PRINT") and close():
            c = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
            n = c[np.argmax((c * c).sum(1))]
            c = c @ (n / np.linalg.norm(n)) / np.maximum(np.linalg.norm(c, axis=1), 1e-15)
            p.T = p.T[np.abs(c) > .6]
    return ps


def panes(m, pose):
    """The door with its two panes, the fixed ones, windscreen, roof, wiper."""
    P = left_plane()
    D = soft(DOOR, DOOR_R)
    up, low = soft(UPPER, UPPER_R), soft(LOWER, LOWER_R)
    left = [laid(sheet("CAB DOOR", "blackpaint", _cross(seen_left(D)) - _cross(seen_left(up)) - _cross(seen_left(low)), FLAT, -.045, .006, .011), P)]
    left += few(laid(slab("DOOR SEAL", "seal", seen_left(grown(D, .012)), FLAT, -.056, -.044, 0, holes=[seen_left(grown(D, -.022))]), P))
    V = left_plane(-.006)
    left += pane_in("DOOR PANE", seen_left(up), V, rubber=.013, deep=.022) + pane_in("DOOR PANE", seen_left(low), V, rubber=.013, deep=.022)
    # handle in its dish, hinges on the middle post
    hx, hz = -.800, 1.520
    left += [laid(slab("DOOR HANDLE", "black", seen_left(soft([(hx + .040, hz + .080), (hx + .010, hz - .095), (hx - .045, hz - .085), (hx - .035, hz + .080)], .024)), FLAT, .000, .012, .005), P),
             laid(slab("DOOR HANDLE LEVER", "greypaint", seen_left(soft([(hx + .020, hz + .060), (hx - .002, hz - .070), (hx - .028, hz - .066), (hx - .016, hz + .060)], .010)), FLAT, .012, .026, .005), P)]
    left += few(laid(revolve("LOCK", "zinc", [(0, .006), (.007, .006), (.009, .003), (.009, 0)], 14, "z").moved(t=(-hx + .012, hz - 1.20 + .108, .006)), P))
    for z in (2.535, 1.845, 1.250):
        left.append(laid(slab("DOOR HINGE", "blackpaint", seen_left(rounded([(-1.632, z - .050), (-1.632, z + .050), (-1.712, z + .050), (-1.712, z - .050)], .012, 2)), FLAT, .002, .020, .005 if close() else 0, seg=1), P))
        left += seen(laid(tube("DOOR HINGE", "blackpaint", [(1.672, z - 1.20 - .060, .018), (1.672, z - 1.20 + .060, .018)], .013, 14), P))
        left += few([laid(q, P) for u in (1.645, 1.700) for v in (-.028, .028) for q in bolt((u, z - 1.20 + v, .020), (0, 0, 1), .008, washer=False)])
    for p in left:
        p.node = "door_fl"
    m.parts += left
    m.doors = {"door_fl": ((-1.672, _wall(1.85) + .018, 1.85), (0, -LEAN, 1.0), 95.0)}
    m.parts += pane_in("QUARTER PANE", seen_left(soft(QUARTER, QUARTER_R)), left_plane(-.018), rubber=.013, deep=.022)
    # the right side: one large pane against the boom
    right = soft([(-.840, 1.720), (-.900, 2.130), (-1.040, 2.480), (-1.120, 2.550), (-1.930, 2.560), (-2.040, 2.480), (-2.215, 1.930), (-2.190, 1.800), (-2.050, 1.720)], [.04, 1.0, .15, .08, .10, .10, .8, .06, .05])
    m.parts += pane_in("SIDE PANE", right, (np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float).T, np.array([0, CAB0 + .012, 0])), rubber=.013, deep=.020)
    m.parts += pane_in("WINDSCREEN", _turned(soft(WIND, .07), F_WIND, MID), (F_WIND, A_WIND - F_WIND[:, 2] * .004), rubber=.014, deep=.024, curve=bow_)
    m.parts += pane_in("REAR WINDOW", _turned(soft([(-.400, .035), (.400, .035), (.385, L_REAR), (-.400, L_REAR)], .06), F_REAR, MID), (F_REAR, A_REAR - F_REAR[:, 2] * .012), rubber=.014, deep=.022)
    m.parts += pane_in("ROOF", soft([(-1.150, MID - .36), (-1.150, MID + .34), (-1.940, MID + .34), (-1.940, MID - .36)], .06), (np.eye(3), np.array([0, 0, 2.674])), rubber=.013, deep=.016)
    if light():
        return
    a, b = np.array([-1.118, MID + .02, 2.700]), np.array([-1.515, MID - .165, 2.688])                                          # one for the roof pane: motor, arm, blade
    d = unit(*(b - a))
    m.parts += [rbox("ROOF WIPER", "plastic", (.070, .110, .040), (-1.100, MID + .02, 2.690), .012, 2), tube("WIPER ARM", "blackpaint", [a + [0, 0, .012], a + d * .03 + [0, 0, .016], b + [0, 0, .010]], [.008, .006, .004], 6),
                tube("WIPER BLADE", "blackpaint", [b - d * .21, b + [0, 0, .004], b + d * .21], .0055, 6)]
    s = 1 if F_WIND[1, 0] > 0 else -1                                                                                  # the wiper: a foot under the glass, two rods, the blade
    Q = lambda u, v, w: A_WIND + F_WIND @ [s * (MID + u), v, w + .020 * math.sin(np.clip(v / L_WIND, 0, 1) * math.pi)]             # noqa: E731
    foot = ext(soft([(-.05, -.105), (.13, -.105), (.11, -.030), (-.03, -.030)], .02), np.eye(3), -.02, .034, .008)
    m.parts += [cast("WIPER FOOT", "plastic", foot.at(A_WIND + F_WIND @ [s * (MID + .0), 0, 0], F_WIND), .008),
                tube("WIPER ARM", "blackpaint", [Q(.02, -.065, .045), Q(.045, .12, .042), Q(.095, .34, .034)], [.007, .006, .004], 8), tube("WIPER ARM", "blackpaint", [Q(.07, -.065, .045), Q(.095, .12, .042), Q(.120, .33, .034)], [.005, .005, .004], 8),
                tube("WIPER BLADE", "blackpaint", [Q(.045, .06, .020), Q(.105, .35, .026), Q(.160, .64, .020)], .0055, 8)]


# --------------------------------------------------------------------------------------------- the driver's place
def _dials(F) -> list:
    """Three dials 72 across: a satin ring, ticks, a pale needle, on the outer two what they show; four warning lights below, dark."""
    ps = []
    for k, u in enumerate((-.09, 0, .09)):
        dot = lambda r, t: (u + r * math.sin(t), r * math.cos(t))                                                           # noqa: E731,B023
        ps += [_kit.slab("CLOCK FACE", "gloss", circle(u, 0, .036, 20), FLAT, 0, .0026, 0), _kit.slab("CLOCK RING", "steel", circle(u, 0, .0375, 20), FLAT, .0020, .0040, 0, holes=[circle(u, 0, .0345, 20)[::-1]])]
        for t in np.radians(np.linspace(-125, 125, 9)):
            a, b, w = np.array(dot(.031, t)), np.array(dot(.025 if abs(math.degrees(t)) % 62.5 < 1 else .028, t)), .0007 * np.array([math.cos(t), -math.sin(t)])
            ps.append(part("CLOCK TICK", "white", np.array([[*q, .0029] for q in (b - w, b + w, a + w, a - w)]), np.array([(0, 1, 2), (0, 2, 3)]), 10))
        t = math.radians((-125, -60, 10)[k])
        a, w = np.array(dot(.026, t)), .0013 * np.array([math.cos(t), -math.sin(t)])
        ps += [part("CLOCK NEEDLE", "sign_yellow", np.array([[*q, .0033] for q in (np.array([u, 0]) - w, np.array([u, 0]) + w, a)]), np.array([(0, 1, 2)]), 10), _kit.slab("CLOCK NEEDLE", "black", circle(u, 0, .0045, 8), FLAT, .0030, .0045, 0)]
        if k != 1:                                                                                                         # a drop: coolant, a pump: fuel
            o = np.array([(0, .0055), (.0032, -.0005), (.0022, -.004), (-.0022, -.004), (-.0032, -.0005)] if k else [(-.0035, -.0045), (.0020, -.0045), (.0020, .0010), (.0042, .0000), (.0042, .0030), (.0020, .0045), (-.0035, .0045)])
            ps.append(_kit.slab("CLOCK TICK", "white", o[::-1] + [u, -.018], FLAT, .0027, .0030, 0))
    for p in ps:                                                                                                          # what is printed looks out
        if p.name in ("CLOCK TICK", "CLOCK NEEDLE") and len(p.T) < 3 and p.N[:, 2].mean() < 0:
            p.T, p.N = p.T[:, ::-1], -p.N
    ps += [_kit.slab("WARNING LIGHT", m_, rect(u - .010, -.0475, u + .010, -.0405, .001, 1), FLAT, 0, .0012, 0) for u, m_ in zip((-.045, -.015, .015, .045), ("wear_red", "wear_dark", "wear_dark", "wear_red"))]
    return [laid(p, F) for p in ps]


def _chart(y) -> list:
    """Hung inside the pane at the boom: the flip chart with what the machine may do, one sheet for each way it stands – axes and reach zones, no numbers."""
    F = (np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]]).T, np.array([-1.640, y, 1.905]))                                       # u = backwards, v = up, out to the driver
    ps = [_kit.slab("CHART", "plate_white", rect(-.105, -.075, .105, .075, .006, 1), FLAT, -.0016, -.0008, 0), _kit.slab("CHART", "plate_white", rect(-.105, -.079, .105, .071, .006, 1), FLAT, 0, .0008, 0)]
    c = np.array([.070, -.052])
    for k, (r, mat) in enumerate(((.125, "mark_green"), (.098, "sign_yellow"), (.066, "lens_amber"), (.036, "lens_red"))):
        a = np.radians(np.linspace(94, 172, 8))
        o = np.concatenate([[c], np.stack([c[0] + r * np.cos(a), c[1] + r * .92 * np.sin(a)], 1)])
        ps.append(_kit.slab("CHART", mat, o, FLAT, .0009 + .0002 * k, .0010 + .0002 * k, 0))
    ps += [_kit.slab("CHART", "ink", np.array(o), FLAT, .0018, .0020, 0) for o in (rect(-.060, -.0535, .098, -.0520, 0, 1), rect(.0695, -.0535, .0710, .062, 0, 1), rect(.076, -.050, .096, -.040, .002, 1), rect(-.095, .058, -.020, .062, 0, 1))]
    ps += [tube("CHART RING", "zinc", [(u + .007 * math.cos(t), .070, .007 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)], .0011, 4, closed=True) for u in (-.06, .06)]
    for u in (-.06, .06):                                                                                                 # it hangs on two hooks with suckers on the pane
        ps += [tube("SUCKER", "rubber", [(u, .084, -.0252), (u, .084, -.0190)], .0135, 8), tube("SUCKER HOOK", "zinc", [(u, .084, -.0195), (u, .084, -.0045), (u, .067, -.0045), (u, .0645, .0005)], .0014, 5)]
    return [laid(p, F) for p in ps]


def _step_bolt(p):
    p.name = "STEP BOLT"                                        # goes with the steps: another machine under this cab has its own
    return p


def _slope_level(y) -> list:
    """The level a driver looks at before he lifts: a bent glass with a bubble in green, two marks, on its carrier screwed to the clocks' housing."""
    u = np.linspace(-1, 1, 7)
    P = np.stack([0 * u, .040 * u, -.0045 * u * u], 1)
    ps = [slab("LEVEL", "plastic", rect(-.016, -.0525, .016, .0525, .006, 2), FLAT, 0, .010, .002, seg=1), tube("LEVEL", "mark_green", P + [0, 0, .0135], .0052, 8), tube("LEVEL GLASS", "clear", P + [0, 0, .0135], .0066, 8),
          tube("LEVEL", "white", [(0, -.0075, .0165), (0, .0075, .0165)], .0030, 6)]
    ps += [tube("LEVEL", "ink", [(-.0052, q, .0168), (0, q, .0206), (.0052, q, .0168)], .0006, 4) for q in (-.011, .011)] + [revolve("LEVEL", "zinc", [(0, .0125), (.0035, .012), (.004, .010)], 6, "z").moved(t=(0, q, 0)) for q in (-.047, .047)]
    F = against((-1.000, y, 1.9085), (-.30, 0, .954))
    return [laid(p, F) for p in ps]


def inside(m, pose):
    t = MachineModel([])
    seat_(t)
    if not close() and not light():                                                                                    # its folds are seen only from close by
        t.parts = [p for p in t.parts if p.name != "SEAT BELLOWS"] + [rbox("SEAT BELLOWS", "rubber", (.40, .38, .11), (-.94, .07, 1.088), 0, 0)]
    m.parts += [p.moved(t=(-.760, .660, .372)) for p in t.parts if not (p.name == "SEAT BELT" and p.V[:, 1].min() > .25 and np.ptp(p.V[:, 2]) < .09)]
    y = MID
    m.parts.append(rbox("CAB FLOOR", "rubber", (1.10, .82, .03), (-1.35, y, 1.150), .01, 1))
    m.parts.append(rbox("SEAT BOX", "plastic", (.62, .52, .26), (-1.72, .73, 1.292), .03, 2))
    c, tt = np.array([-1.200, y, 1.985]), unit(-.50, 0, .866)
    R1 = np.stack([unit(*np.cross([0, 1.0, 0], tt)), [0, 1.0, 0], tt], 1)
    n = 32 if close() else 20 if not light() else 8
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    m.parts.append(tube("STEERING WHEEL", "rubber", np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1), .0155, 8 if close() else 6, closed=True).moved(R1, c))
    if light():
        m.parts += [tube("COLUMN", "plastic", [(-.92, y, 1.2), tuple(c)], .05, 6)]
        return
    spoke = rounded([(-.180, -.042), (-.05, -.055), (.03, -.178), (.078, -.166), (.055, -.02), (.055, .02), (.078, .166), (.03, .178), (-.05, .055), (-.180, .042)], [.01, .04, .01, .01, .04, .04, .01, .01, .04, .01], 5)
    m.parts += [slab("STEERING WHEEL", "plastic", spoke, FLAT, -.020, .002, .007).moved(R1, c), slab("STEERING WHEEL", "greypaint", circle(-.01, 0, .042, 24), FLAT, 0, .007, .003).moved(R1, c),
                revolve("STEERING KNOB", "plastic", [(0, 0), (.012, 0), (.012, .022), (.022, .040), (.022, .050), (.014, .060), (0, .062)], 20, "z").moved(t=(.10, .150, .010)).moved(R1, c)]
    col = ext(soft([(-.840, 1.160), (-.880, 1.560), (-.990, 1.820), (-1.110, 1.930), (-1.165, 1.890), (-1.060, 1.700), (-.985, 1.480), (-.965, 1.160)], [.02, .20, .12, .04, .03, .15, .2, .02]), SIDE, y - .080, y + .080, .025)
    m.parts += [cast("COLUMN", "plastic", col, .013, tol=2, even=4), tube("COLUMN", "blackpaint", [c - tt * .10, c - tt * .012], .026, 16)]
    m.parts += few([tube("COLUMN LEVER", "plastic", [c - tt * .055 + [0, .02 * q, 0], c - tt * .055 + [.02, .13 * q, .01], c - tt * .050 + [.03, .20 * q, .02]], [.006, .006, .009], 8) for q in (1, -1)])
    dash = ext(flowing([(-.760, 1.500), (-.720, 1.690), (-.790, 1.755), (-.930, 1.780), (-1.020, 1.740), (-1.000, 1.640), (-.900, 1.560), (-.860, 1.500)], [.03, .04, .04, .08, .03, .04, .08, .02], .02), SIDE, CAB0 + .045, CAB1 - .075, .025)
    m.parts.append(cast("DASH", "plastic", dash, .014, tol=2, even=4))
    clocks = ext(soft([(-.900, 1.760), (-.960, 1.900), (-1.040, 1.905), (-1.060, 1.850), (-1.010, 1.760)], [.02, .04, .03, .02, .02]), SIDE, y - .150, y + .150, .022)
    m.parts.append(cast("CLOCKS", "plastic", clocks, .011))
    F = against((-1.054, y, 1.870), (-.78, 0, .62))
    m.parts += few(_dials(F))
    m.parts += few(_slope_level(y))
    a = np.linspace(-.5, .5, 9) - 2.55                                                                                     # opposite the knob the hands have rubbed the rim to a shine
    m.parts += few([tube("STEERING WHEEL", "gloss", np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1), .0158, 10).moved(R1, c)])
    for yy, w in ((y - .14, .075), (y + .02, .06), (y + .13, .075)):
        R2 = np.stack([unit(-.75, 0, -.66), [0, 1, 0], unit(-.66, 0, .75)], 1)
        m.parts.append(slab("PEDAL", "rubber", rounded([(-.075, -w / 2), (.075, -w / 2), (.075, w / 2), (-.075, w / 2)], .012, 3), FLAT, 0, .014, .004).moved(R2, (-.985, yy, 1.260)))
        m.parts.append(rbox("PEDAL ARM", "blackpaint", (.012, .02, .10), (-.985, yy, 1.212), 0, 0))
    # to the driver's right: the console with the stick that works the boom
    con = ext(soft([(-1.330, 1.170), (-1.300, 1.620), (-1.380, 1.720), (-1.560, 1.750), (-1.900, 1.750), (-1.930, 1.680), (-1.880, 1.170)], [.03, .08, .06, .05, .03, .03, .03]), SIDE, CAB0 + .045, CAB0 + .200, .022)
    m.parts.append(cast("CONSOLE", "plastic", con, .013, tol=2, even=4))
    b = np.array([-1.480, CAB0 + .125, 1.735])
    m.parts += [revolve("LEVER BOOT", "rubber", [(0, 0), (.046, 0), (.044, .008), (.031, .014), (.035, .022), (.023, .028), (.026, .036), (.017, .040), (.014, .048), (0, .050)], 22, "z").moved(t=b),
                cast("LEVER", "plastic", join(rod(b + [0, 0, .045], b + [-.012, 0, .135], .019, .012), ball_box(b + [-.052, -.022, .125], b + [.022, .022, .175], .02), .02), .007)]
    top = b + [-.015, 0, .175]                                                                                              # two rollers under the thumb, one for the boom's reach, one for the tool
    m.parts += few([tube("LEVER ROLLER", "signal" if q > 0 else "greypaint", [top + [-.012 * 1, q * .011 - .0035, .001], top + [-.012, q * .011 + .0035, .001]], .008, 10) for q in (-1, 1)] + [tube("LEVER LOOM", "black", [b + [-.020, .030, .004], b + [-.040, .052, -.020], b + [-.050, .079, -.075], b + [-.090, .079, -.300]], .0125, 6, spline=2)])
    for k in range(5):                                                                                                    # rocker switches, each with its sign: wheels, wheels, lamp, wiper, lamp
        x0, y0 = -1.625 - .040 * k, CAB0 + .1025
        m.parts += few([_kit.slab("SWITCH", "ink", rect(x0 - .013, y0 - .021, x0 + .013, y0 + .021, .003, 1), TOP, 1.748, 1.753, 0), _kit.slab("SWITCH", "greypaint", np.array([(y0 - .019, 1.752), (y0 + .019, 1.752), (y0 + .019, 1.763), (y0, 1.7565), (y0 - .019, 1.759)]), FRONT, x0 - .011, x0 + .011, 0)])
        w = ([(-.006, -.004), (-.002, -.004), (-.002, .004), (-.006, .004)], [(.002, -.004), (.006, -.004), (.006, .004), (.002, .004)]) if k < 2 else ([(-.005, -.004), (.001, -.004), (.004, 0), (.001, .004), (-.005, .004)],) if k != 3 else ([(-.006, -.001), (.006, -.001), (.006, .001), (-.006, .001)],)
        m.parts += few([part("SWITCH SIGN", "white", np.array([[x0 + p, y0 - .009 + q, 1.7584 - (q + .010) * .10] for p, q in o]), np.array([(0, j, j + 1) for j in range(1, len(o) - 1)]), 10) for o in w])
    # what the driver watches: how near the load is to too much, and a level
    R3 = against((-.905, CAB0 + .125, 2.030), (-1, .30, -.05))
    m.parts += [laid(q, R3) for q in (slab("LOAD DISPLAY", "plastic", rect(-.045, -.110, .045, .110, .014, 4), FLAT, -.030, 0, .007), slab("LOAD DISPLAY", "gloss", rect(-.034, -.098, .034, .098, .005, 2), FLAT, 0, .0008, 0))]
    m.parts += few([laid(slab("LOAD DISPLAY", mat, rect(-.022, -.085 + .021 * k, .022, -.070 + .021 * k, .002, 1), FLAT, .0008, .0014, 0), R3) for k, mat in enumerate(("mark_green",) * 4 + ("lens_amber",) * 2 + ("lens_red",) * 2)])
    m.parts += few([laid(q, R3) for q in [*(_kit.slab("LOAD DISPLAY", mat, circle(u, -.103, .005, 8), FLAT, 0, .0022, 0) for u, mat in ((-.018, "wear_dark"), (.018, "wear_blue"))),
                                          _kit.slab("ALARM", "black", circle(0, -.142, .019, 14), FLAT, -.022, -.002, 0), *(_kit.slab("ALARM", "dark", rect(-.012, -.142 + v - .0014, .012, -.142 + v + .0014, 0, 1), FLAT, -.002, -.0016, 0) for v in (-.007, 0, .007))]])
    m.parts += few([tube("LOAD DISPLAY LOOM", "black", [(-.880, CAB0 + .120, 1.925), (-.860, CAB0 + .080, 1.880), (-.800, CAB0 + .058, 1.780), (-.790, CAB0 + .056, 1.700)], .007, 6, spline=3)])
    m.parts += few(_chart(CAB0 + .040))
    # the seat's runners, the bar in front that lets it slide, the belt's lock; white direction signs on the left stalk
    m.parts += [rbox("SEAT RUNNER", "steel", (.46, .032, .020), (-1.70, y, 1.431), 0, 0) for y in (.73 - .165, .73 + .165)] + [tube("SEAT BAR", "zinc", bent([(-1.52, .670, 1.436), (-1.405, .670, 1.436), (-1.405, .790, 1.436), (-1.52, .790, 1.436)], .02, 3), .006, 6)]
    m.parts += few([rbox("BELT LOCK", "lens_red", (.020, .008, .014), (-1.855, .73 - .264, 1.688), 0, 0)])
    m.parts.append(tube("SCREEN ARM", "blackpaint", [(-.875, CAB0 + .115, 2.030), (-.845, CAB0 + .040, 2.030)], .012, 10))
    m.parts.append(slab("ROOF LINING", "interior", rounded([(-1.06, 2.555), (-1.12, 2.600), (-1.12, 2.625), (-1.05, 2.590)], .01, 3), SIDE, CAB0 + .05, CAB1 - .10, .006))


# --------------------------------------------------------------------------------------------- the boom
def boxes() -> list:
    """The four sections as ``telehandler_17.sections`` says them: (half width, half height, how much lower, begins, ends)."""
    return [(*SECTION[k], OFF[k], TAILS[k], FRONTS[k]) for k in range(4)]


TAILS = [0.0, .15, .22, .29]                                    # where each one begins


def yoke(s1, top, S):
    """What the long cylinder pushes, on section 2's roof: a plate with an eye for its rod, two ears round it. The next chains are anchored in it."""
    from ..machine_parts import telehandler_inside as I
    up = AXIS + SECTION[0][1] + .03
    o = cut([(-.066, top - .01), (.066, top - .01), (.066, up), (.055, .130), (-.055, .130), (-.066, up)], .02)
    bores = [circle(s * c.lane, c.stud[1], .0115, 14)[::-1] for c in I.cascades(S, AXIS) if c.of == 3 for s in (1, -1)]
    if light():
        return [slab("RAM YOKE", "blackpaint", o, FRONT, s1 - .070, s1 - .030, 0)]
    ps = [slab("RAM YOKE", "blackpaint", o, FRONT, s1 - .070, s1 - .030, 0, holes=[circle(0, .066, .040, 20)[::-1], *bores])]
    ps += [slab("RAM EAR", "blackpaint", cut([(s1 - .040, .020), (s1 + .035, .020), (s1 + .080, .066), (s1 + .035, .112), (s1 - .040, .112)], [.004, .03, .04, .03, .004]), SIDE, y, y + .014, 0) for y in (-.0695, .0555)]
    return ps + [slab("YOKE RIB", "blackpaint", [(s1 - .150, top - .002), (s1 - .068, top - .002), (s1 - .068, .010)], SIDE, y - .004, y + .004, 0) for y in (-.024, .024)]


def _loop(a, da, b, db, long):
    """A hose of that length from ``a`` (leaving along ``da``) to ``b`` (coming in against ``db``): what is left over hangs in the bend."""
    da, db = unit(*da), unit(*db)
    t = np.linspace(0, 1, 25)[:, None]
    curve = lambda k: (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * (a + da * k) + 3 * t * t * (1 - t) * (b + db * k) + t ** 3 * b                       # noqa: E731
    lo, hi = .02, 3.0
    for _i in range(30):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if np.linalg.norm(np.diff(curve(k), axis=0), axis=1).sum() < long else (lo, k)
    return list(curve(lo))


def boom(m, pose):
    """Four boxes in each other; the ram that pushes them out lies on top, the one that lifts them under it."""
    out = E1 * float(pose.get("reach", 0))
    nodes = ("boom", "boom_2", "boom_3", "boom_4")
    from ..machine_parts import telehandler_17 as T17, telehandler_inside as I
    S = boxes()
    here = sys.modules[__name__]
    for k in range(4):
        m.parts += placed(on_boom(T17._tube(here, None, S, k, 4, "body" if k == 0 else "greypaint") + I.on_box(here, S, AXIS, k) + (I.behind(here, S, AXIS) if k == 0 else []), nodes[k]), pose, k)
    m.parts += placed(on_boom(I.standing(S, AXIS, out, E1, DETAIL[0]), "chains"), pose)
    N = "boom"
    w, h = SECTION[0]
    ps = []
    cheek = cut([(-.250, AXIS - h + .02), (-.250, -.02), (-0.154, 0.130), (0.225, 0.163), (0.576, 0.166), (0.833, 0.113), (1.075, 0.008), (1.215, -0.034), (1.460, -0.052), (1.470, -.085), (1.15, AXIS - .02), (.55, AXIS - h - .015), (.0, AXIS - h - .015)], [.08, .12, .05, .4, .4, .5, .5, .4, .012, .012, .4, .3, .10])
    left = [slab("BOOM CHEEK", "body", cheek, SIDE, w - .002, w + .020, .005, N, seg=1)]
    left.append(turned("BOOM PIN BUSH", "greased", [(.058, 0), (.058, .012), (.084, .012), (.088, .008), (.088, 0)], 28).moved(t=(0, w + .020, 0), node=N))
    if not light():
        left += [bar("BOOM SEAM", "body", np.array([(s, w, AXIS - h + .135) for s in np.linspace(1.42, FRONTS[0] - .09, 12)]), [(-.001, -.004), (.0035, -.002), (.0035, .002), (-.001, .004)], (0, 1, 0), N)]
        left += [slab("BOOM PATCH", "body", cut([(3.25, AXIS - h + .03), (3.25, AXIS - h + .20), (3.35, AXIS - h + .24), (4.36, AXIS - h + .24), (4.36, AXIS - h + .03)], .035), SIDE, w - .001, w + .007, .003, N, seg=1)]
    ps += both(left)
    if not light():                                                                                                         # the tube its pin runs in, and the box closed round it
        ps += [tube("BOOM PIN TUBE", "body", [(0, -w - .001, 0), (0, w + .001, 0)], .084, 40, N),
               slab("BOOM END", "body", soft([(-w, AXIS - h), (w, AXIS - h), (w, AXIS + h), (-w, AXIS + h)], [.075, .075, .040, .040]), FRONT, -.102, -.088, 0, N,
                    holes=[rounded([(-.125, AXIS - .160), (.125, AXIS - .160), (.125, AXIS + .150), (-.125, AXIS + .150)], .05, 6)[::-1]])]
    if light():
        ps.append(tube("EXTEND RAM", "blackpaint", [(.55, 0, .062), (4.40, 0, .062)], .072, 6, N))
    else:
        # the long ram: its foot on the outer box, its rod on the second one
        z = .066
        ps += [tube("EXTEND RAM EYE", "blackpaint", [(.60, -.050, z), (.60, .050, z)], .060, 32, N), rbox("EXTEND RAM EYE", "blackpaint", (.12, .086, .100), (.665, 0, z), .008, 1, N), tube("EXTEND RAM", "blackpaint", [(.70, 0, z), (4.34, 0, z)], .0720, 32, N), revolve("EXTEND RAM GLAND", "blackpaint", [(.048, .045), (.076, .045), (.082, .036), (.082, -.060), (.0725, -.070)], 32, "x").moved(t=(4.34, 0, z), node=N)]
        ps += [slab("RAM SADDLE", "body", cut([(-.120, AXIS + h - .004), (.120, AXIS + h - .004), (.095, z + .060), (-.095, z + .060)], 0), FRONT, s, s + .020, 0, N, holes=[circle(0, z, .0735, 14)[::-1]]) for s in (.78, 2.10, 3.40, 4.12)]
        ps += [slab("RAM EAR", "body", cut([(.48, AXIS + h - .01), (.80, AXIS + h - .01), (.66, z + .055), (.56, z + .055)], [.01, .01, .05, .05]), SIDE, y, y + .018, 0, N) for y in (-.0805, .0625)]
        ps += pin((.60, -.080, z), (.60, .080, z), .026, node=N)
        # two pipes beside it, in clamps
        zz = AXIS + h + .022
        for k, y in enumerate((.112, .138)):
            far = bent([(4.14, y, zz), (4.22, y, zz), (4.22, .080, .040), (4.22, .060, .050)], .03) if k == 0 else bent([(4.14, y, zz), (4.245, y, zz), (4.245, y, AXIS + h - .01)], .03)
            ps.append(tube("PIPE", "zinc", list(bent([(.29 + .06 * k, .185, .046), (.29 + .06 * k, .150 - .02 * k, .046), (.80 + .06 * k, y, zz), (1.05, y, zz)], .05))[:-1] + [np.array(q) for q in far], .009, 10, N))
        ps += [tube("PIPE", "zinc", bent([(.41, .185, .046), (.41, .105, .046), (.72, .100, .040), (.76, .066, .060)], .03), .009, 10, N)]
        ps += [q for s in (1.3, 2.3, 3.2, 4.0) for q in clip((s, .125, AXIS + h), (0, 0, 1), (1, 0, 0), 2, .0095, N)]
    m.parts += placed(on_boom(ps, N), pose)
    # its rod: from the gland to the yoke on the second section, as long as that is out
    s1 = FRONTS[1] + .055
    m.parts += placed(on_boom(yoke(s1, AXIS + OFF[1] + SECTION[1][1], S) + seen([revolve("RAM NUT", "zinc", [(0, .030), (.040, .030), (.040, 0), (0, 0)], 6, "x", 20).moved(t=(s1 - .030, 0, .066))]), "boom_2"), pose, 1)
    m.parts += placed(on_boom([tube("EXTEND RAM ROD", "chrome", [(4.30, 0, .066), (s1 - .040 + out, 0, .066)], .0455, 28, "boom_2")], "boom_2"), pose)
    # the ram that lifts
    a0, b0 = np.array(LIFT_A), np.array(LIFT_B)
    bw = _ry(angle(pose) - DOWN) @ (np.array([b0[0], 0, b0[1]]) - [PIVOT[0], 0, PIVOT[1]]) + [PIVOT[0], 0, PIVOT[1]]
    ears = [side("RAM EAR", "body", cut([(b0[0] - .16, b0[1] + .10), (b0[0] + .20, b0[1] + .062), (b0[0] + .07, b0[1] - .055), (b0[0] - .06, b0[1] - .06)], [.01, .01, .06, .06]), y, y + .022, .004, N, seg=1) for y in (-.112, .090)]
    m.parts += placed(ears + pin((b0[0], -.1115, b0[1]), (b0[0], .1115, b0[1]), .036, node=N), pose)
    m.parts += ram("LIFT RAM", (a0[0], 0, a0[1]), tuple(bw), .076, 1.38, "lift_ram", "lift_rod", rod=.60, width=1.9, ports=(.10, .90))
    m.parts += pin((a0[0], -.2615, a0[1]), (a0[0], .2615, a0[1]), .042)
    m.parts += both([side("RAM FOOT", "body", cut([(a0[0] - .10, a0[1] - .12), (a0[0] + .12, a0[1] - .12), (a0[0] + .08, a0[1] + .08), (a0[0] - .08, a0[1] + .08)], .05), .085, .235, .01)])
    # hoses over the tower into the boom: loops that give when it lifts
    if not light():
        ps = [rbox("FITTING BLOCK", "zinc", (.185, .040, .046), (.35, w + .038, .046), .004, 1, N), rbox("FITTING BLOCK", "blackpaint", (.215, .012, .070), (.35, w + .024, .046), .003, 1, N)]
        m.parts += placed(on_boom(ps, N), pose)
        for k in range(3):
            q = placed(on_boom([rbox("X", "zinc", (.002, .002, .002), (.41 - .06 * k, w + .062, .046), 0, 0, N), rbox("X", "zinc", (.002, .002, .002), (.41 - .06 * k, w + .092, .0505 - .0045 * k), 0, 0, N)], N), pose)
            end, on_ = q[0].V.mean(0), q[1].V.mean(0)
            m.parts += hose(_loop(np.array([-2.90 - .062 * k, .300 + .022 * k, 1.545]), np.array([.35, 0, 1.0]), end, on_ - end, 1.40 - .06 * k), .0125, "hoses", spline=1)
        m.parts += few([rbox("FITTING BLOCK", "blackpaint", (.20, .090, .020), (-2.962, .322, 1.538), .004, 1)])
        # the lifting ram's: one at its foot, one along a pipe from its far end
        a, b, u = (a0[0], 0, a0[1]), tuple(bw), unit(bw[0] - a0[0], 0, bw[2] - a0[1])
        p, q = (port(a, b, .076, 1.38, f, (0, 1, 0)) for f in (.10, .90))
        m.parts += few([tube("PIPE", "zinc", bent([q - [0, .012, 0], q + [0, .018, 0], q + [0, .018, 0] - u * .09, p + [0, .018, 0] + u * .16], .02), .009, 10, "lift_ram")])
        m.parts += hose([p, p + [0, .030, 0], np.array([a0[0] + .10, .165, a0[1] + .16]), np.array([a0[0] + .02, .205, a0[1] + .22]), np.array([a0[0] - .06, .236, a0[1] + .24])], .0105, "hoses")
        e = p + [0, .018, 0] + u * .16
        m.parts += hose([e, e - u * .06 + [0, .010, 0], np.array([a0[0] + .16, .180, a0[1] + .24]), np.array([a0[0] + .06, .208, a0[1] + .30]), np.array([a0[0] - .02, .236, a0[1] + .32])], .0105, "hoses")


LIFT_A, LIFT_B = (-3.440, .800), (-1.807, 1.226)                 # the lifting ram's pins: in the tower, under the boom (boom down)


# --------------------------------------------------------------------------------------------- the head, the carriage, the forks
def head(m, pose):
    """The gooseneck at the last section's end with its ram, and the carriage it holds level."""
    N = "boom_4"
    neck = flowing([(1.602, 1.342), (1.085, 1.394), (1.055, 1.062), (1.190, 1.050), (1.300, .790), (1.455, .390), (1.468, .258), (1.545, .215), (1.625, .270), (1.612, .420), (1.606, .900)], [.035, .02, .03, .10, .20, .3, .08, .07, .06, .15, .3], .016)
    if light():
        # The inner carriage arms turn between the cheeks (62 to 84 mm off centre).
        ps = both(side("HEAD", "blackpaint", neck, .094, .120, 0, N))
    else:
        b = ext(neck, SIDE, -.122, .122, .007)
        b = less(b, ball_box((1.00, -.092, -1), (1.492, .092, 1.015), .02), .008)                       # open towards the back: there the ram works
        b = less(b, ext(soft([(-.070, .43), (.070, .43), (.070, .86), (-.070, .86)], .03), FRONT, 1.575, 1.8, .010), .020)
        for q in (-1, 1):
            b = less(b, ext(circle(KNEE[0], KNEE[1], .210, 40), SIDE, *sorted((q * .052, q * .094)), 0), .004)
        ps = [cast("HEAD", "blackpaint", b, .010, N, even=3.2)]
        ps += both([side("HEAD RIB", "blackpaint", cut([(1.585, .930), (1.270, .930), (1.262, .905), (1.585, .905)], .006), .121, .134, .003, N),
                    turned("HEAD BOSS", "blackpaint", [(.036, 0), (.036, .014), (.050, .014), (.056, .009), (.056, 0)], 28).moved(t=(1.400, .121, 1.215), node=N),
                    turned("HEAD BOSS", "blackpaint", [(.034, 0), (.034, .012), (.066, .012), (.070, .007), (.070, 0)], 14).moved(t=(KNEE[0], .121, KNEE[1]), node=N)])
        ps += pin((1.400, -.136, 1.215), (1.400, .136, 1.215), .030, node=N)
        for s in (1, -1):                                             # a washer between the cheeks and the head
            ps.append(turned("THRUST WASHER", "worn_steel", [(.034, 0), (.034, .004), (.060, .004), (.060, 0)], 14).moved(t=(KNEE[0], s * .134 - .002, KNEE[1]), node=N))
        # quick couplings for a tool's hoses, on the left
        for k in (0, 1):
            z = .895 - .015 * k
            x = 1.385 - .045 * k
            ps += [tube("COUPLING", "zinc", [(x, .165, z), (x - .02, .165, z - .075)], .016, 12, N), tube("COUPLING", "zinc", [(x + .006, .165, z + .025), (x, .165, z)], .021, 6, N),
                   tube("PIPE", "zinc", [(x + .006, .165, z + .02), (x + .010, .165, z + .075 - .02 * k), (x - .035, .165, z + .135 - .035 * k), (x - .13, .155, z + .150 - .045 * k), (1.150, .110, 1.10 - .02 * k)], .009, 8, N, spline=5)]
        for k, mat in enumerate(("cap_red", "blue_cap")):                                                                     # their dust caps, on short cords
            x, z = 1.385 - .045 * k - .02, .895 - .015 * k - .075
            ps += [tube("COUPLING CAP", mat, [(x - .002, .165, z - .004), (x - .007, .165, z - .026)], .0185, 10, N)] + few([tube("COUPLING CAP", "black", [(x - .006, .182, z - .014), (x + .012, .192, z - .030), (x + .026, .186, z + .030), (x + .020, .172, z + .062)], .0022, 4, N, spline=3)])
        ps += [side("COUPLING PLATE", "blackpaint", rounded([(1.310, .855), (1.420, .855), (1.420, .895), (1.310, .895)], .008, 2), .121, .190, .003, N)]
    m.parts += placed(ps, pose, 3)
    # ---- the ram that tips the carriage: from the neck down to its lever
    K, lever = np.array([1.310, .960]), np.array([1.405, .150])
    rel = DOWN - angle(pose) + float(pose.get("tilt", 0))
    L2 = _ry(rel) @ (np.array([lever[0], 0, lever[1]]) - [KNEE[0], 0, KNEE[1]]) + [KNEE[0], 0, KNEE[1]]
    m.parts += placed(ram("TIP RAM", (K[0], 0, K[1]), tuple(L2), .050, .330, "tip_ram", N, rod=.60, width=1.5, ports=(.12,), way=(-1, 0, 0)) + pin((K[0], -.122, K[1]), (K[0], .122, K[1]), .026, node=N), pose, 3)
    # ---- the carriage
    n = "carriage"
    ps, left = [], []
    arm = cut([(1.520, .235), (1.475, .310), (1.530, .372), (1.590, .362), (1.700, .290), (1.860, .260), (1.860, .040), (1.760, .030), (1.420, .068), (1.352, .125), (1.372, .185), (1.440, .205)], [.04, .06, .05, .05, .10, .02, .02, .05, .08, .05, .05, .05])
    for y in (.062, .200):
        left.append(side("CARRIAGE ARM", "blackpaint", arm if y < .1 else cut([(1.475, .310), (1.530, .372), (1.590, .362), (1.700, .290), (1.860, .260), (1.860, .040), (1.720, .034), (1.590, .225), (1.500, .235)], [.06, .05, .05, .10, .02, .02, .05, .1, .05]), y, y + .022, .004, n, seg=1))
    end = cut([(1.690, .060), (1.690, .660), (1.712, .700), (1.725, .910), (1.750, .922), (1.860, .908), (1.880, .880), (1.898, .680), (1.898, .090), (1.840, .032), (1.750, .030)], [.05, .05, .03, .015, .02, .03, .03, .05, .05, .05, .05])
    for y in (.636, .690):
        left.append(side("CARRIAGE END", "blackpaint", end, y, y + .018, .004, n, seg=1))
    ps += pin((KNEE[0], -.2300, KNEE[1]), (KNEE[0], .2300, KNEE[1]), .034, node=n)
    if not light():
        # what keeps the big pin from turning: a plate in its slot, on the arm with two bolts
        a = unit(.94, 0, -.34)
        c = np.cross(a, [0, 1.0, 0])
        for s in (1, -1):
            u = np.array([KNEE[0], s * .2265, KNEE[1]]) + a * .046
            ps.append(rbox("PIN KEEPER", "zinc", (.030, .008, .090), (0, 0, 0), 0, 0, n).moved(np.stack([a, [0, 1.0, 0], c], 1), u))
            ps += few([q.moved(node=n) for t in (-.029, .029) for q in bolt(u + c * t + [0, s * .004, 0], (0, s, 0), .012, washer=False)])
        left += [turned("CARRIAGE BOSS", "blackpaint", [(0, .008), (.074, .008), (.078, .004), (.078, 0), (0, 0)], 36).moved(t=(1.790, .708, .118), node=n)]
        left += pin((1.850, .636, .810), (1.850, .7075, .810), .018, node=n) + pin((1.770, .636, .632), (1.770, .7075, .632), .013, node=n)
        left += few([tube("LOCK PIN", "zinc", bent([(1.722, .704, .632), (1.722, .735, .632), (1.728, .735, .570), (1.728, .728, .560)], .008), .005, 8, n)])
    ps += both(left)
    ps += [tube("CARRIAGE TUBE", "blackpaint", [(1.790, -.692, .118), (1.790, .692, .118)], .068, 32, n), tube("FORK SHAFT", "greased", [(1.856, -.706, .548), (1.856, .706, .548)], .031, 24, n),
           tube("CARRIAGE RAIL", "blackpaint", [(1.862, -.645, .812), (1.862, .645, .812)], .031, 20, n) if not light() else rbox("CARRIAGE RAIL", "blackpaint", (.040, 1.29, .062), (1.862, 0, .812), 0, 0, n)]
    if not light():
        ps += [rbox("CARRIAGE BAR", "blackpaint", (.024, 1.28, .11), (1.725, 0, .400), .005, 2, n), rbox("FORK REST", "blackpaint", (.044, 1.274, .060), (1.868, 0, .118), .005, 1, n)]
        ps += both([side("CARRIAGE WEB", "blackpaint", cut([(1.712, .10), (1.712, .800), (1.745, .838), (1.850, .838), (1.868, .790), (1.760, .660), (1.745, .10)], .02), y, y + .014, .003, n, seg=1) for y in (.150, .400)])
        # behind the webs a plate with a window on each side: the driver sees the forks' tips through them. On the rail the seats a tool's hooks hang on, rubbed bright on top
        ps += both([slab("CARRIAGE PLATE", "blackpaint", rect(.150, .130, .690, .700, .02, 2), FRONT, 1.713, 1.721, 0, n, holes=[rect(.200, .330, .350, .560, .02, 2), rect(.440, .330, .600, .560, .02, 2)])])
        o = [(1.862 + .044 * math.cos(math.radians(a)), .812 + .044 * math.sin(math.radians(a))) for a in np.linspace(-20, 200, 9 if close() else 5)] + [(1.812, .752), (1.900, .752)]
        ps += both([side("HOOK SEAT", "blackpaint", np.array(o), y, y + .016, 0, n) for y in (.215, .345)])
        ps += both(few([tube("HOOK SEAT", "worn_steel", [(1.862, .231, .812), (1.862, .345, .812)], .0318, 20, n)]))
        # the lock: a pin through the feet on each side, a rod that moves both together, the lever outside with its painted witness
        ps += [tube("LOCK ROD", "zinc", [(1.770, -.655, .632), (1.770, .655, .632)], .008, 8, n)] + both([tube("LOCK PIN", "steel", [(1.770, .560, .632), (1.770, .632, .632)], .016, 12, n)])
        ps += [slab("LOCK LEVER", "blackpaint", rounded([(1.752, .612), (1.788, .612), (1.784, .700), (1.770, .885), (1.752, .885), (1.756, .700)], .008, 2), SIDE, .722, .728, 0, n), tube("LOCK LEVER", "rubber", [(1.7615, .725, .800), (1.7605, .725, .895)], .011, 8, n),
               slab("LOCK WITNESS", "signal", rect(1.700, .708, 1.745, .722, .003, 1), SIDE, .7085, .7110, 0, n)]
    # a fork: 1,200 x 125 x 50
    y, w, z0, F0 = .565, .0625, .012, FACE - .050
    prof = rounded([(F0, .610), (FACE, .610), (FACE, z0 + .050), (FACE + 1.202, z0 + .048), (FACE + 1.202, z0 + .034), (FACE + .62, z0), (F0, z0)], [.010, .008, .026, .003, .005, .5, .052], 8)
    if light():
        ps += both([slab("FORK", "chassis", prof, SIDE, y - w, y + w, 0, n)])
    else:
        plan = rounded([(F0 - .1, y - w), (FACE + 1.10, y - w), (FACE + 1.202, y - .036), (FACE + 1.202, y + .036), (FACE + 1.10, y + w), (F0 - .1, y + w)], [0, .10, .022, .022, .10, 0], 8)
        f = meet(ext(prof, SIDE, y - w, y + w, 0), ext(plan, TOP, -1, 2, 0), .0065)
        eye = less(rod((1.856, y - w + .006, .548), (1.856, y + w - .006, .548), .056, .005), rod((1.856, y - 1, .548), (1.856, y + 1, .548), .033, 0), .003)
        f = join(f, eye, .016)
        f = less(f, rod((1.856, y - 1, .548), (1.856, y + 1, .548), .033, 0), .002)
        edge = lambda P: P[:, 0] - (FACE + 1.105) - .022 * np.sin(P[:, 1] * 61 + 1.3) - .010 * np.sin(P[:, 1] * 173) - .9 * np.maximum(P[:, 2] - .03, 0)                              # noqa: E731
        ps += both([cast("FORK", "chassis", meet(f, Sd(edge, f.lo, [FACE + 1.1, 1, 1]), .0), .009, n, 1.1), cast("FORK TIP", "forged", meet(f, Sd(lambda P: -edge(P), [FACE + .85, y - .1, -.1], [FACE + 1.3, y + .1, .2]), .0), .007, n, .8)])
    m.parts += level(ps, pose)


# --------------------------------------------------------------------------------------------- lamps, mirrors, signs
def rest(m, pose):
    # ---- headlamps on bent arms at the front beam, the right one with a big mirror over it
    for s, t in ((1, "L"), (-1, "R")):
        at = np.array([.700, s * 1.035, 1.885])
        if light():
            work_lamp(m, f"dipped.{t}", at, (1, 0, -.05), (.175, .135, .080), "dipped", bow=False)
            m.parts.append(tube("LAMP ARM", "blackpaint", [(.60, s * .40, .95), (.60, s * .40, 1.25), (.60, s * .82, 1.88), (.60, s * 1.0, 1.88)], .02, 5))
            continue
        lamp_pod(m, f"dipped.{t}", at, (1, 0, -.05), (.175, .135, .080), "dipped", bow=False)
        m.parts += [tube("LAMP ARM", "blackpaint", bent([(.560, s * .400, .930), (.560, s * .400, 1.240), (.600, s * .800, 1.885), (.605, s * 1.035, 1.885)], .09, 6), .021, 12), rbox("LAMP FOOT", "blackpaint", (.100, .200, .016), (.560, s * .350, .985), .004, 1),
                    tube("LAMP ARM", "blackpaint", [(.600, s * 1.035, 1.885), (.650, s * 1.035, 1.885)], .024, 14)]
        l_ = f"turn.{t}"
        m.parts += [rbox("FRONT INDICATOR", "black", (.040, .060, .075), (.655, s * 1.151, 1.885), .010, 1), tagged(rbox("FRONT INDICATOR", "lens_amber", (.018, .052, .066), (.678, s * 1.151, 1.885), .008, 1), l_, "face")]
        m.lamps.append(Lamp(l_, "indicator", (.688, s * 1.151, 1.885), (1.0, 0, 0), .052, .066, function="left" if s > 0 else "right"))
    # ---- on the cab: two work lamps in front, two behind, the beacon
    for s, t in ((1, "L"), (-1, "R")):
        yy = MID + s * .335
        for nm, at, to, (a, b, c) in ((f"work_front.{t}", (-.940, yy, 2.705), (1, 0, -.20), (.130, .095, .050)), (f"work_rear.{t}", (-2.130, yy, 2.690), (-1, 0, -.35), (.120, .090, .050))):
            foot = np.array(at) - np.array(to) * c * .45
            if not light():
                lamp_pod(m, nm, at, to)
                continue
            m.parts.append(rbox("WORK LAMP FOOT", "blackpaint", (.030, .040, .070), (foot[0], foot[1], foot[2] - b / 2 - .050), .004, 1))
            F, _at = against(at, to)                                                                                    # from further off: a housing with its bright face
            m.parts += [slab("WORK LAMP", "blackpaint", rect(-a / 2, -b / 2, a / 2, b / 2, .016, 2), FLAT, -c, 0, .004).moved(F, _at), tagged(slab("WORK LAMP", "lens_white", rect(-a / 2 + .012, -b / 2 + .012, a / 2 - .012, b / 2 - .012, .008, 1), FLAT, 0, .001, 0).moved(F, _at), nm, "face"),
                        rbox("WORK LAMP BOW", "blackpaint", (.012, .02, .05), np.array(at) - np.array(to) * c * .5 - [0, 0, .055], 0, 0)]
            m.lamps.append(Lamp(nm, "work", at, tuple(unit(*to).tolist()), a * .85, b * .85))
    beacon(m, (-2.000, MID + .02, 2.672), .052, .100)
    # ---- behind: lamps between two blades that guard them
    for s, tail, fn in ((1, "L", "left"), (-1, "R", "right")):
        x0, y0 = -4.080, s * .800
        if not light():
            m.parts += [rbox("LAMP GUARD", "blackpaint", (.105, .276, .010), (x0 + .052, y0, z), 0, 0) for z in (1.028, 1.166)]
            m.parts += [rbox("LAMP GUARD", "blackpaint", (.010, .276, .205), (x0 + .100, y0, 1.072), 0, 0)]
        m.parts.append(rbox("REAR LAMP", "black", (.070, .260, .118), (x0 + .060, y0, 1.096), .012, 2))
        for nm, kind, mat, a, b in (("turn_rear", "indicator", "lens_amber", .045, .125), ("tail", "tail", "lens_red", -.052, .040), ("reverse", "reversing", "lens_white", -.125, -.058)):
            o = np.array(sorted((y0 + s * a, y0 + s * b)))
            m.parts.append(tagged(slab("REAR LAMP", mat, rect(o[0], 1.043, o[1], 1.149, .010, 2), FRONT, x0 + .010, x0 + .026, .005, seg=1), f"{nm}.{tail}", "face"))
            m.lamps.append(Lamp(f"{nm}.{tail}", kind, (x0 + .010, float(o.mean()), 1.096), (-1.0, 0, 0), float(o[1] - o[0]), .106, function=fn if kind == "indicator" else ""))
    # ---- mirrors
    if not light():
        def mirror(at, to, w, h):
            Q = against(at, to)
            o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], min(w, h) * .22, 3)
            back = ext(o, FLAT, -.050, -.004, (min(w, h) * .20, .004))
            return [cast("MIRROR", "plastic", back.at(Q[1], Q[0]), .010, tol=1.5), laid(slab("MIRROR RIM", "plastic", o, FLAT, -.006, .004, .003, holes=[grown(o, -.009)], seg=1), Q), laid(slab("MIRROR GLASS", "chrome", grown(o, -.0085), FLAT, -.005, -.001, 0), Q)]
        m.parts += mirror((.520, -1.180, 2.235), (-1, .12, 0), .230, .410) + mirror((-.905, 1.410, 2.500), (-1, -.30, 0), .165, .250)
        m.parts += [tube("MIRROR ARM", "blackpaint", bent([(.605, -1.000, 1.900), (.605, -1.000, 2.010), (.605, -1.180, 2.010), (.605, -1.180, 2.330)], .04), .009, 10), tube("MIRROR ARM", "blackpaint", [(.605, -1.180, 2.235), (.565, -1.180, 2.235)], .020, 14),
                    tube("MIRROR ARM", "blackpaint", bent([(-.950, 1.190, 2.590), (-.930, 1.290, 2.655), (-.880, 1.410, 2.640), (-.875, 1.412, 2.500)], .05), .010, 10), rbox("MIRROR FOOT", "blackpaint", (.05, .03, .08), (-.955, 1.192, 2.575), .008, 1)]
    # ---- name, badge, signs on the boom and round the machine
    if light():
        return
    w, h = SECTION[0]
    ps = []
    for s in (1, -1):
        U = plane((3.47 if s < 0 else 4.33, s * (w + .0005), AXIS + .030), (-s, 0, 0), (0, 0, 1))
        ps += [laid(p, U) for p in letters("FR 4017", .128, "white", .19, .0014, .16)]
    m.parts += placed(on_boom(ps, "boom"), pose)
    back = [p for p in m.parts if p.name == "COUNTERWEIGHT"]
    x = float(back[0].V[(np.abs(back[0].V[:, 1]) < .30) & (np.abs(back[0].V[:, 2] - 1.235) < .06)][:, 0].min()) if back and close() else -4.262
    m.parts += fr_badge((x + .003, 0, 1.235), (-1, 0, .02), .075, True)
    P = left_plane(.0062)
    m.parts += few([laid(q.moved(t=(-x, z - 1.20, 0)), P) for (x, z), kind, sz in (((-1.000, 1.735), "warn", .05), ((-1.075, 1.735), "round", .045)) for q in sticker(kind, sz)])
    m.parts += [p.moved(t=(0, 0, 0)) for s in (1, -1) for p in [laid(q, plane((-3.62 if s > 0 else -3.86, s * .2628, 1.690), (-s, 0, 0), (0, 0, 1))) for q in letters("17 M", .070, "white", .19, .0012, .18)]]
    m.parts += few([laid(q, plane((-3.75, s * .2628, 1.48), (-s, 0, 0), (0, 0, 1))) for s in (1, -1) for q in sticker("load", .13)])


GROUPS = (chassis, weight, engine, wheels, legs, shell, panes, inside, boom, head, rest)


def _true(p, least=.72):
    """A thin triangle at an edge whose light comes from round the corner glitters white: it gets the light of its own plane."""
    A = p.V[p.T]
    g = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0])
    n = np.linalg.norm(g, axis=1)
    g = g / np.maximum(n, 1e-12)[:, None]
    k = np.nonzero((np.einsum("tij,tj->ti", p.N[p.T], g).min(1) < least) & (n > 1e-8))[0]
    if not len(k):
        return p
    T = p.T.copy()
    T[k] = len(p.V) + np.arange(3 * len(k)).reshape(-1, 3)
    return replace(p, V=np.concatenate([p.V, A[k].reshape(-1, 3)]), N=np.concatenate([p.N, np.repeat(g[k], 3, 0)]), T=T)


def lean(p, least=250, body=(.0002, 2.5), rest=(.0004, 4.5)):
    """A finished piece without the triangles that neither its shape (.3 mm) nor its shine needs: they pay for what one does see."""
    if p is None or len(p.T) < least or p.uv is not None or p.name.startswith(("FORK", "HEAD ", "STEERING WHEEL")):       # (their light shows every step)
        return p
    most = {"CAB": 12200, "CAB SKIRT": 2500, "MIRROR": 760, "HEAD": 4500, "LEG RAM EYE": 280, "TIP RAM EYE": 280, "TANK": 2300, "ENGINE COVER": 5900}.get(p.name)
    if most:
        return thinned(p, most / len(p.T)) if len(p.T) > most else p
    from ..machine_parts.truck_small_hidden import sleeked
    body = (.0002, 2.1) if p.name == "COUNTERWEIGHT" and body[1] < 3 else body
    q = sleeked(p, *(body if p.mat == "body" else rest))
    return q if len(q.T) < .97 * len(p.T) else p


def make(m, pose):
    only = pose.get("only")
    for g in GROUPS:
        if not only or g.__name__ in str(only).split("+"):
            g(m, pose)
    for i, p in enumerate(m.parts):                                                                                         # the black print lies clear behind its glass, or it glitters in a picture
        if p is not None and p.name.endswith(" PRINT"):
            g = min((q for q in m.parts if q is not None and q.name == p.name[:-5] + "GLASS"), key=lambda q: np.linalg.norm(q.V.mean(0) - p.V.mean(0)))
            m.parts[i] = p.moved(t=tuple(-.0022 * unit(*g.N.mean(0))))
    if close():                                                                                                             # what neither the shape nor its shine needs; small round things nobody measures
        m.parts = [lean(p) for p in m.parts]
        m.parts = [thinned(p, .55) if p is not None and p.name in ("WORK LAMP CUP", "SEAT CUSHION", "SEAT BACK", "SEAT BELLOWS") else p for p in m.parts]
    if normal():
        m.parts = [thinned(p, MOST[p.name] / len(p.T)) if p is not None and len(p.T) > MOST.get(p.name, 1e9) else p for p in m.parts]
    if not light():
        m.parts = [_true(p) if p is not None and p.name in ("CAB", "CAB DOOR", "CAB SKIRT", "HEAD") else p for p in m.parts]


def size(pose) -> Size:
    a, r = math.radians(angle(pose)), 5.6 + 3 * E1 * float(pose.get("reach", 0))
    leg = float(pose.get("legs", 0))
    return Size(REAR, max(FACE + 1.20, PIVOT[0] + r * math.cos(a) + 1.5), 2.44 + 1.11 * leg, max(TOPZ, PIVOT[1] + r * math.sin(a) + .6))


LOOK = MachineType("telehandler_site", "Telehandler, 4 t, 17 m, with stabilisers", make, size, "RAL 5021", (("lift", 0.0), ("reach", 0.0), ("tilt", 0.0), ("legs", 0.0)))
