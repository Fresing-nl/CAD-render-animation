"""The 3.5 t diesel forklift with a closed cab, drawn after real ones (task 0891b). Our own design: its proportions are the class's
(``tasks/0891/REF-forklift.md``), its face, lines, colour and badge are ours.

From the ground up: ``weight`` (the counterweight, one casting) · ``covers`` (side covers, hood, sill, step, fenders) · ``frame`` (the overhead guard) ·
``cab`` (door, panes) · ``mast`` · ``forks`` · ``wheels`` · ``inside`` · ``rest`` (lamps, mirrors, signs).
"""
from __future__ import annotations

import functools
from dataclasses import replace

from ..machine_kit import *  # noqa: F401,F403
from ..machines import beacon
from ..parts import fr_badge, tagged
from ..spec import Size

WB, FACE, REAR = 2.03, .512, -2.539                            # wheelbase; the forks' front face; the counterweight's back
R, W, TR1, TR2 = .366, .228, .6105, .5615                      # tyres 250/70-15; half of the tracks
HALF, TOPZ, LIFT = .697, 2.425, 3.10                           # the body's half width; mast lowered; how high the forks go
TOPREAR = -2.458                                               # the back above the shoulder
SPLIT = [(-1.632, 1.42), (-1.600, .96), (-1.452, .10)]         # between side cover and counterweight


# --------------------------------------------------------------------------------------------- the body
@functools.lru_cache(1)
def _plan():
    """The body from above: one line whose bend rises once and falls once from the straight side to the middle of the back."""
    half = [(.60, .690), (-.40, .694), (-1.00, HALF), (-1.50, HALF), (-1.95, HALF), (-2.165, .686), (-2.290, .618), (-2.398, .474), (-2.473, .304), (-2.520, .120), (REAR, 0)]
    return faired(half + [(x, -y) for x, y in half[-2::-1]], .007, .02, bow=True)


def soft_step(v, k):
    """0 below, v above, with a round between the two that is 2k long."""
    return np.where(v <= -k, 0, np.where(v >= k, v, (v + k) ** 2 / (4 * k)))


@functools.lru_cache(1)
def _upper():
    """The same above the shoulder: a body of its own, drawn in all round."""
    half = [(.60, .640), (-1.00, .644), (-1.95, .644), (-2.125, .632), (-2.240, .565), (-2.345, .430), (-2.415, .280), (-2.450, .110), (TOPREAR, 0)]
    return faired(half + [(x, -y) for x, y in half[-2::-1]], .007, .02, bow=True)


ARCH = faired([(-1.665, .02), (-1.635, .263), (-1.618, .455), (-1.677, .625), (-1.790, .725), (-1.956, .774), (-2.132, .785), (-2.290, .752), (-2.392, .672), (-2.432, .52), (-2.435, .02)], .008, bow=True)
TURN = np.array([(-2.0305 + .400 * math.cos(a), .366 + .400 * math.sin(a)) for a in np.linspace(math.radians(-58), math.radians(238), 48)])


@functools.lru_cache(1)
def hull():
    """The whole skin of the truck's lower half: covers and counterweight are cut from it, so they lie flush."""
    o, u = ext(_plan(), TOP, -.4, 2.4, 0), ext(_upper(), TOP, -.4, 2.4, 0)
    a = ext(ARCH, SIDE, -1, 1, 0)

    def f(P):
        q = np.stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]], 1)
        flare = .009 * ease(1 - (a(q * [1, 0, 1]) - .014) / .050)                                       # the edge round the wheel arch stands proud
        x, z = P[:, 0], P[:, 2]
        at = z - (.955 - .100 * ease((-1.85 - x) / .60))                                                      # the shoulder: lower at the back
        up = ease(at / .090)
        d = o.f(P)
        return d + up * (u.f(P) - d) + .050 * soft_step(at - .090, .05) + .130 * soft_step(.50 - z, .14) - flare * (1 - up)
    return Sd(f, [REAR - .02, -.72, -.4], [.60, .72, 2.4])


def _back(dx=0.0):
    return [(x + dx, z) for x, z in SPLIT]


WEIGHT_TOP = [(-1.60, 1.262), (-2.02, 1.276), (-2.42, 1.172)]


def lamp_places(h):
    return [hit(h, (-2.62, .74, z), (.72, -.52, 0)) for z in (1.030,)][0]


def weight(m, pose):
    """The counterweight: one heavy casting with a shoulder, fins before the radiator, the pocket for the tow pin."""
    h = hull()
    side = soft([(-1.632, 1.262), (-1.600, .96), (-1.473, .250), (-2.390, .250), (-2.60, .505), (-2.62, 1.120), (-2.42, 1.172), (-2.02, 1.276)], [.008, .3, .008, .03, 0, 0, .5, .4])
    w = meet(h, ext(side, SIDE, -.75, .75, 0), .020)
    w = less(w, ext(ARCH, SIDE, .345, 1.0, .02).both(), .014)
    w = less(w, ext(TURN, SIDE, .130, 1.0, 0).both(), .010)                                            # behind the wheel: the room it turns in
    w = less(w, ext(soft([(-1.64, .10), (-1.40, .10), (-1.40, 1.10), (-1.58, 1.10)], 0), SIDE, -.50, .50, 0), .01)                       # hollow where the engine stands
    hole = ext(soft([(-.366, .945), (.366, .945), (.398, 1.012), (.352, 1.092), (-.352, 1.092), (-.398, 1.012)], .022), FRONT, -3, -2.33, .02)
    w = less(w, hole, .012)
    pocket = ext(soft([(-.125, .545), (.125, .545), (.145, .815), (-.145, .815)], .03), FRONT, -3, -2.375, .02)
    shelf = meet(h.grown(-.030), ball_box((-3, -.3, .665), (-2, .3, .700), .006), .008)
    w = less(w, less(pocket, shelf, .010), .014)
    w = less(w, rod((-2.462, 0, .60), (-2.462, 0, .75), .019), .003)
    p, n = lamp_places(h)
    F, at = against(p, n * [1, 1, 0])
    w = less(w, ext(rect(-.046, -.106, .046, .106, .020, 5), FLAT, -.024, .2, .01).at(at, F).both(), .007)
    for x in (-2.12,):                                                                                  # the eyes it was lifted by
        w = less(w, rod((x, .52, 1.0), (x, .52, 1.4), .021).both(), .004)
    m.parts.append(cast("COUNTERWEIGHT", "body", w, .006, tol=1.1))
    F, at, L = slope((-1.955, 1.2925), (-2.330, 1.195), 1)
    F = F if F[2, 2] > 0 else F * [-1, 1, -1]
    lid = ext(soft([(-.470, .02), (.470, .02), (.470, L * .40), (.310, L), (-.310, L), (-.470, L * .40)], [.05, .05, .15, .08, .08, .15]), FLAT, -.05, .024, .012)
    lid = less(lid, many(join, *(lambda q: (q[0], q[1:]))([ball_box((-.27, v - .008, .008), (.27, v + .008, .1), .006) for v in np.arange(.15, .31, .036)]), 0), .003)
    m.parts.append(cast("TOP COVER", "plastic", lid.at(at, F), .009, even=1) if not light() else slab("TOP COVER", "plastic", rect(-2.25, -.45, -1.98, .45, .1, 2), TOP, 1.15, 1.25, 0))
    m.parts.append(slab("RADIATOR", "dark", rect(-.375, .92, .375, 1.11, 0, 1), FRONT, -2.345, -2.328, 0))
    line = _upper()[len(_upper()) // 2:]
    line = (-line[line[:, 0] < -2][:, 1], line[line[:, 0] < -2][:, 0])
    for y in np.arange(-6, 7) * .0585:                                                                       # heavy fins, cast on, that keep a post out of the radiator
        d = np.interp(abs(y), *line) - TOPREAR
        o = rounded([(-2.454 + d, .935), (-2.436 + d, 1.105), (-2.34, 1.105), (-2.34, .935)], [.004, .004, 0, 0], 3)
        m.parts.append(slab("FIN BODY", "body", o, SIDE, y - .0125, y + .0125, .009, seg=4 if close() else 1))
    if not light():
        for z in np.arange(.953, 1.09, .011) if close() else ():
            m.parts.append(rbox("RADIATOR FIN", "chassis", (.006, .73, .0035), (-2.349, 0, z), 0, 0))
        # the tow pin with its grip and chain
        m.parts += [tube("TOW PIN", "zinc", [(-2.462, 0, .53), (-2.462, 0, .738)], .0165, 18), revolve("TOW PIN", "zinc", [(0, .742), (.021, .742), (.024, .736), (.024, .722), (0, .722)], 18, "z").moved(t=(-2.462, 0, 0)),
                    tube("TOW PIN GRIP", "zinc", bent([(-2.462, -.028, .735), (-2.462, -.028, .785), (-2.462, .028, .785), (-2.462, .028, .735)], .02), .005, 8)]
        m.parts += few(both(revolve("PLUG", "plastic", [(0, .004), (.015, .004), (.020, .001), (.020, -.01), (0, -.01)], 16, "z").moved(R=[[.972, 0, -.236], [0, 1, 0], [.236, 0, .972]], t=(-2.12, .52, 1.2500))))
        q, n = hit(h, (-2.9, .37, .735), (1, 0, 0))
        m.parts += few(stuck([p_.moved(t=(-wide("1850 KG", .032) / 2, 0, 0)) for p_ in letters("1850 KG", .032, "body", .24, .003)], h, against(q, n)))
    return h


def covers(m, pose):
    """What closes the machine between the axles: covers, hood, sill, step, floor, fenders."""
    h = hull()
    g = .005
    o = soft([(-1.627, 1.228), (-1.594, .962), (-1.488, .505), (-.835, .505), (-.875, .800), (-.985, 1.035), (-1.180, 1.172)], [.012, .3, .02, .035, .16, .20, .30])
    side = meet(h, ext(o, SIDE, .56, .9, .012), .010)
    lou = [soft([(-1.50 + .012 * k, .940 - .034 * k), (-1.29 + .012 * k, .940 - .034 * k), (-1.285 + .012 * k, .954 - .034 * k), (-1.495 + .012 * k, .954 - .034 * k)], .0065) for k in range(5)]
    slots = many(join, ext(lou[0], SIDE, .655, .9, .003), [ext(q, SIDE, .655, .9, .003) for q in lou[1:]], 0)
    side = less(side, slots, .003)
    side = less(side, ext(soft([(-1.03, .70), (-.93, .70), (-.93, .755), (-1.03, .755)], .02), SIDE, .672, .9, .006), .004)
    left = [cast("SIDE COVER", "body", side, .008, tol=1.6), slab("VENT", "dark", rect(-1.515, .790, -1.22, .965, .01, 2), SIDE, .650, .6565, 0)]
    left += [rbox("COVER LATCH", "plastic", (.062, .012, .030), (-.980, .677, .729), .005, 2), *few(revolve("LOCK", "zinc", [(0, .004), (.007, .004), (.009, .002), (.009, -.004), (0, -.004)], 14).moved(t=(-.945, .681, .7275)))]
    m.parts += both(left)
    # ---- the frame: sill with its bumper strip, the block between the axles, the hood under the seat
    sill = meet(h.grown(-.004), ext(soft([(-1.452, .262), (-1.500, .490), (-.455, .490), (-.455, .262)], [.02, .02, .02, .02]), SIDE, .30, .9, .012), .012)
    strip = ext(soft([(-1.440, .270), (-1.350, .345), (-1.20, .372), (-.462, .372), (-.462, .270)], [.01, .10, .10, .012, .012]), SIDE, .60, .712, (.004, .022))
    m.parts += both(cast("SILL", "body", sill, .009, tol=1.5) if not light() else rbox("SILL", "body", (1.0, .39, .23), (-.96, .50, .376), 0, 0))
    m.parts += both(cast("SILL GUARD", "plastic", strip, .009))
    m.parts.append(slab("FRAME", "chassis", rounded([(-.48, .30), (-.48, .80), (-.86, .80), (-1.0, 1.0), (-1.66, 1.12), (-1.66, .34), (-1.3, .28)], .02, 2), SIDE, -.50, .50, .008))
    m.parts.append(slab("FRAME", "chassis", rounded([(.02, .52), (-.02, .80), (-.50, .80), (-.50, .30), (-.20, .30)], .03, 3), SIDE, -.37, .37, .010))
    hood = soft([(-.785, .800), (-.850, .985), (-1.000, 1.135), (-1.200, 1.215), (-1.640, 1.288), (-1.72, 1.288), (-1.72, .80)], [0, .10, .20, .4, .1, 0, 0])
    H = meet(ext(hood, SIDE, -.70, .70, .03), Sd(lambda P: h.f(P) + .006, h.lo, h.hi), .024)
    H = less(H, ext(soft([(-1.68, -.44), (-1.10, -.44), (-.95, -.40), (-.95, .40), (-1.10, .44), (-1.68, .44)], .05), TOP, 1.262, 1.5, (.02, 0)), .012)
    m.parts.append(cast("HOOD", "blackpaint", H, .008, tol=2, even=1))
    # ---- floor, step, riser
    m.parts.append(slab("FLOOR", "blackpaint", rounded([(-.02, -.60), (-.80, -.60), (-.80, .60), (-.02, .60)], .02, 3), TOP, .800, .838, .008))
    m.parts.append(rbox("FLOOR MAT", "rubber", (.60, .84, .010), (-.44, .06, .843), .004, 1))
    m.parts += few([rbox("FLOOR MAT RIB", "rubber", (.010, .70, .006), (x, .06, .850), .0025, 1) for x in np.arange(-.70, -.17, .034)])
    m.parts.append(slab("RISER", "plastic", rounded([(-.43, .48), (-.86, .48), (-.86, .83), (-.40, .83)], .01, 2), SIDE, .505, .530, .005))
    # the well one steps into goes over into cover and door frame
    m.parts.append(cast("STEP WELL", "plastic", meet(Sd(lambda P: h.f(P) + .020, h.lo, h.hi), less(ext(soft([(-.500, .512), (-.829, .512), (-.869, .800), (-.975, 1.020), (-.840, 1.000), (-.780, .858), (-.500, .858)], [0, .01, .1, .01, .1, .03, 0]), SIDE, .45, .9, 0),
                                                         ext(soft([(-.30, .40), (-.785, .40), (-.785, .830), (-.30, .830)], [0, 0, .09, 0]), SIDE, .531, 1, 0), .012), .008), .009) if not light() else rbox("STEP WELL", "plastic", (.05, .14, .30), (-.83, .60, .67), 0, 0))
    holes = [circle(x, y, .0072, 8) for i, y in enumerate(np.arange(.560, .690, .026)) for x in np.arange(-.79 + .015 * (i % 2), -.475, .030)] if close() else ()
    step = rect(-.812, .528, -.462, .694, .012, 3)
    m.parts += [slab("STEP PLATE", "alu", step, TOP, .508, .520, .0025, holes=holes, seg=1), slab("STEP EDGE", "alu", rounded([(.700, .490), (.700, .520), (.688, .520), (.688, .490)], .003, 2), FRONT, -.812, -.462, .002),
                rbox("STEP", "dark", (.34, .15, .02), (-.637, .610, .492), .002, 1)]
    if close():                                                                                                # the rims of its holes stand up: that is the grip
        rims = [revolve("STEP GRIP", "alu", [(.0072, 0), (.0074, .0030), (.0112, 0)], 8, "z").moved(t=(x, y, .520)) for i, y in enumerate(np.arange(.560, .690, .026)) for x in np.arange(-.79 + .015 * (i % 2), -.475, .030)]
        m.parts.append(joined(rims))
    # ---- on the right no step but a closed cover with the filler
    box = meet(Sd(lambda P: h.f(P) + .004, h.lo, h.hi), ext(soft([(-.835, .500), (-.455, .500), (-.455, .600), (-.375, .830), (-.875, .830)], [.02, .02, .06, .02, .02]), SIDE, -.9, -.50, .012), .012)
    c = (-.655, .690)
    box = less(box, ext(circle(*c, .068, 32), SIDE, -.9, -.655, .006), .005)
    m.parts += [cast("TANK COVER", "blackpaint", box, .010, even=1), turned("FILLER CAP", "plastic", [(0, .012), (.044, .012), (.050, .006), (.050, -.012), (.0, -.012)], 32).mirrored().moved(t=(c[0], -.666, c[1]))]
    m.parts += few([rbox("FILLER GRIP", "plastic", (.076, .012, .016), (c[0], -.683, c[1]), .005, 1)])
    # ---- fenders
    way = faired([(.300, .765), (.215, .815), (.090, .868), (-.060, .880), (-.215, .832), (-.350, .722), (-.440, .560), (-.476, .400), (-.480, .245)], .004, .03, bow=True)
    t = np.gradient(way, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    nn = np.stack([-t[:, 1], t[:, 0]], 1)
    nn = nn if (nn[4] @ [0, 1]) > 0 else -nn
    a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
    n_ = 34 if close() else 20 if not light() else 9
    at_ = np.concatenate([.110 * (1 - np.cos(np.linspace(0, math.pi / 2, 7))) if not light() else [0], np.linspace(.110 if not light() else a[-1] / n_, a[-1], n_)[1 if not light() else 0:]])
    rings = []
    for q in at_:
        p_ = np.array([np.interp(q, a, way[:, k]) for k in (0, 1)])
        u = unit(*[np.interp(q, a, nn[:, k]) for k in (0, 1)])
        y = .728 - .110 + math.sqrt(max(.110 ** 2 - max(.110 - q - .004, 0) ** 2, 0))                         # the front corner is round
        prof = [(y - .012 + .012 * math.sin(k), -.012 + .012 * math.cos(k)) for k in np.linspace(0, math.pi / 2, 5 if close() else 3)]
        prof = [(.40, 0), *prof, (y, -.043), (y - .003, -.046), (y - .012, -.046), (y - .015, -.043), (y - .015, -.018), (.40, -.018)]
        rings.append([(p_[0] + u[0] * d, y_, p_[1] + u[1] * d) for y_, d in prof])
    m.parts += both(loft("FENDER", "plastic", rings))
    m.parts += few(both([q for x, z in ((-.418, .640), (-.468, .330)) for q in bolt((x + .012, .718, z), (0, 1, 0), .009, "zinc")]))



# --------------------------------------------------------------------------------------------- the overhead guard and the cab
TALL = -.022                                                   # the guard and all on it: this much taller than drawn, from its foot up
LEAN = .0646                                                   # the sides lean in by this per metre
_drawn = lambda P: [(x, z if z < 1.262 else 1.262 + (z - 1.262) / (1 + TALL)) for x, z in P]                    # noqa: E731
OUT = faired(_drawn([(-.054, .835), (-.107, 1.158), (-.190, 1.454), (-.304, 1.832), (-.412, 2.115), (-.490, 2.235), (-.604, 2.308), (-1.015, 2.345), (-1.290, 2.355), (-1.474, 2.310), (-1.618, 2.180), (-1.776, 1.815), (-1.954, 1.405), (-2.012, 1.275)]), .006, .02, bow=True)
DOOR = np.array(_drawn([(-.156, .862), (-.216, 1.12), (-.310, 1.465), (-.406, 1.810), (-.500, 2.080), (-.563, 2.195), (-.665, 2.258), (-1.285, 2.294), (-1.350, 2.245), (-1.470, 1.292), (-1.190, 1.240), (-.995, 1.158), (-.845, 1.005), (-.775, .862)]))


def lean(v0=.86, y=.662):
    """The plane of the left side: x, up along the slope, out."""
    c = 1 / math.hypot(1, LEAN)
    return np.array([[1, 0, 0], [0, -LEAN * c, c], [0, c, LEAN * c]]).T, np.array([0, y, v0])


def _door_line(d=0.0):
    a = rounded(DOOR, [.03, .3, .5, .5, .3, .12, .08, .10, .06, .06, .25, .25, .12, .05], 10)
    return grown(a, d) if d else a


def side_plane(o):
    """An outline (x, z) -> as drawn in the plane one sees from the left, whose u runs backwards."""
    o = np.asarray(o, float)
    return np.stack([-o[:, 0], o[:, 1] - .86], 1)


def side_view(out=0.0):
    F, at = lean()
    n = F[:, 2]
    return np.stack([[-1, 0, 0], F[:, 1], n], 1).astype(float), at + n * out


def slope(a, b, out_=0.0):
    """The plane through two points (x, z) of the side view, right across the machine: v from a to b; looking outwards on the left of a -> b."""
    a, b = np.array([a[0], 0, a[1]]), np.array([b[0], 0, b[1]])
    v = unit(*(b - a))
    n = np.array([v[2], 0, -v[0]])
    n = n if out_ >= 0 else -n
    return np.stack([np.cross(v, n), v, n], 1), a, float(np.linalg.norm(b - a))


def frame(m, pose):
    """The overhead guard: a welded frame of pressed sections, leaning in, with its rear beam and the bars over the driver's head."""
    F, at = lean()
    o = np.concatenate([OUT, [(-2.012, 1.246), (-1.440, 1.246), (-1.40, 1.0), (-.14, .835)]]) - [0, .86]
    opening = np.concatenate([DOOR[:9], [(-1.500, 1.05), (-1.50, .70), (-.13, .70)]])
    opening = rounded(opening, [0, .3, .5, .5, .3, .12, .08, .10, .06, 0, 0, 0], 10) - [0, .86]
    quarter = rounded([(-1.442, 2.225), (-1.520, 2.235), (-1.862, 1.455), (-1.835, 1.372), (-1.585, 1.318)], [.03, .05, .07, .06, .03], 8) - [0, .86]
    flat = cross(o) - cross(opening) - cross(quarter)
    m.parts += both(sheet("GUARD", "blackpaint", flat, FLAT, -.054, 0, .0165, seg=4 if close() else 2).moved(F, at))
    beam = ext(soft([(-1.235, 2.374), (-1.46, 2.348), (-1.572, 2.262), (-1.548, 2.205), (-1.440, 2.262), (-1.235, 2.300)], .022), SIDE, -.552, .552, .01)
    head = ext(soft([(-.488, 2.236), (-.615, 2.314), (-.735, 2.330), (-.735, 2.262), (-.620, 2.250), (-.545, 2.190)], .016), SIDE, -.548, .548, .01)
    m.parts += [cast("GUARD BEAM", "blackpaint", beam, .012), cast("GUARD BEAM", "blackpaint", head, .012)]
    for x in np.linspace(-.80, -1.19, 6):
        z = 2.318 + (-.80 - x) * .10
        m.parts.append(rbox("GUARD BAR", "blackpaint", (.060, 1.09, .010), (0, 0, 0), .003, 1).moved(R=[[.80, 0, .60], [0, 1, 0], [-.60, 0, .80]], t=(x, 0, z)))
    lid = ext(soft([(-1.215, 2.360), (-1.300, 2.420), (-1.430, 2.440), (-1.485, 2.425), (-1.500, 2.340), (-1.30, 2.330)], [.02, .05, .03, .02, .01, 0]), SIDE, -.150, .150, .020)
    m.parts.append(cast("ROOF BOX", "plastic", lid, .009))                                                   # what listens for the site's radio, under a cover
    F2, a2, L = slope((-.66, 2.322), (-1.26, 2.358), -1)
    m.parts += pane_in("ROOF", rounded([(-.525, 0), (.525, 0), (.515, L), (-.515, L)], .04, 5), (F2 if F2[2, 2] > 0 else F2 * [-1, 1, -1], a2), rubber=.012, deep=.014)
    # its feet on the counterweight: a plate and two bolts each
    foot = [slab("GUARD FOOT", "blackpaint", rounded([(-2.040, .505), (-1.62, .505), (-1.62, .625), (-2.040, .615)], .02, 4), TOP, 1.262, 1.290, .004)]
    foot += [q for x in (-1.70, -1.955) for q in bolt((x, .548, 1.290), (0, 0, 1), .018, "zinc")]
    m.parts += both(foot)
    # the front wall under the windscreen
    wall = ext(soft([(-.040, .79), (-.080, 1.040), (-.125, 1.050), (-.125, .79)], .012), SIDE, -.60, .60, .01)
    m.parts.append(cast("FRONT WALL", "blackpaint", less(wall, ext(soft([(-.40, .87), (.40, .87), (.42, .99), (-.42, .99)], .03), FRONT, -.090, .2, .006), .010), .0065, even=1.5))


def cab(m, pose):
    """The door in its rubber, the panes, the wiper."""
    F, at = lean()
    D = _door_line(-.006)
    inner = cross(D).offset(-.078, m3.JoinType.Round, 2.0, 32).offset(.030, m3.JoinType.Round, 2.0, 32)
    clip_ = lambda z0, z1: (inner ^ cross(rect(-3, z0, 1, z1, 0, 1))).offset(-.022, m3.JoinType.Round, 2.0, 32).offset(.022, m3.JoinType.Round, 2.0, 32).to_polygons()[0]                                # noqa: E731
    up, low = clip_(1.492, 3), clip_(.5, 1.440)
    left = [sheet("CAB DOOR", "blackpaint", (cross(D) - cross(up) - cross(low)).translate((0, -.86)), FLAT, -.040, -.003, .009).moved(F, at)]
    left.append(laid(slab("DOOR SEAL", "seal", side_plane(_door_line(.014)), FLAT, -.050, -.040, 0, holes=[side_plane(_door_line(-.022))]), side_view()))
    V = side_view(-.004)
    left += pane_in("DOOR PANE", side_plane(up), V, rubber=.012, deep=.020)
    left += pane_in("DOOR PANE", side_plane(low), V, rubber=.012, deep=.020)
    x0 = -.955                                                                                                # the upper pane is two that slide
    zt = (cross(up) ^ cross(rect(x0 - .01, 0, x0 + .01, 4, 0, 1))).bounds()[3]
    left.append(laid(slab("PANE BAR", "plastic", side_plane(rect(x0 - .0135, 1.497, x0 + .0135, zt - .006, .001, 1)), FLAT, -.013, -.002, .0015), V))
    left += few(laid(slab("PANE GRIP", "plastic", side_plane(rect(x0 + .030, 1.72, x0 + .050, 1.79, .006, 3)), FLAT, .001, .010, .003), V))
    # handle: a dished plate with its lever; hinges: blocks with their pins
    c = (-.345, 1.300)
    plate_ = ext(soft([(-.245, 1.262), (-.262, 1.342), (-.436, 1.338), (-.436, 1.268)], [.034, .034, .030, .030]) - [0, .86], FLAT, -.012, .016, .006)
    plate_ = less(plate_, ext(soft([(-.268, 1.279), (-.280, 1.326), (-.420, 1.322), (-.420, 1.283)], [.02, .02, .018, .018]) - [0, .86], FLAT, .002, .1, .004), .004)
    left.append(cast("DOOR HANDLE", "plastic", plate_.at(at, F), .006))
    left.append(laid(slab("DOOR HANDLE LEVER", "greypaint", side_plane(rounded([(-.285, 1.290), (-.292, 1.315), (-.405, 1.312), (-.405, 1.292)], .008, 4)), FLAT, .006, .018, .004), side_view()))
    left += few(laid(revolve("LOCK", "zinc", [(0, .020), (.006, .020), (.008, .017), (.008, 0), (0, 0)], 14, "z").moved(t=(-c[0] - .073, c[1] - .86 + .002, 0)), side_view()))
    for x, z in ((-1.352, 2.090), (-1.442, 1.400)):
        h_ = rounded([(x - .038, z - .058), (x + .045, z - .050), (x + .045, z + .050), (x - .038, z + .058)], .014, 5)
        left.append(laid(slab("DOOR HINGE", "blackpaint", side_plane(h_), FLAT, -.004, .026, .008), side_view()))
        left += seen(laid(tube("DOOR HINGE", "blackpaint", [(-x + .012, z - .86 - .066, .018), (-x + .012, z - .86 + .066, .018)], .0125, 14), side_view()))
        left += few([laid(q, side_view()) for v in (-.03, .03) for q in bolt((-x - .024, z - .86 + v, .026), (0, 0, 1), .008, washer=False)])
    m.parts += both(left)
    # the fixed pane between the posts
    q = grown(rounded([(-1.442, 2.225), (-1.520, 2.235), (-1.862, 1.455), (-1.835, 1.372), (-1.585, 1.318)], [.03, .05, .07, .06, .03], 8), .002)
    m.parts += both(pane_in("QUARTER PANE", side_plane(q), side_view(-.030), rubber=.012, deep=.020))
    # ---- windscreen, rear window
    F2, a2, L = slope((-.082, 1.048), (-.420, 2.150))
    bow_ = lambda u, v: -.024 * np.sin(np.clip(v / L, 0, 1) * math.pi) + 0 * u                                                                    # noqa: E731
    m.parts += pane_in("WINDSCREEN", rounded([(-.600, .0), (.600, .0), (.532, L), (-.532, L)], [.05, .05, .07, .07], 7), (F2, a2), rubber=.013, deep=.024, curve=bow_)
    n = F2[:, 2]
    P = lambda u, v, w: a2 + F2 @ [u, v, w + .024 * math.sin(v / L * math.pi)]                                                                   # noqa: E731
    if not light():
        m.parts.append(slab("WIPER FOOT", "plastic", rounded([(.05, -.075), (.15, -.075), (.13, .010), (.07, .010)], .02, 4), FLAT, .004, .034, .008).moved(F2, a2))
        m.parts += [tube("WIPER ARM", "blackpaint", [P(.10, -.02, .040), P(.07, .18, .038), P(.03, .42, .030)], [.007, .006, .004], 8), tube("WIPER BLADE", "blackpaint", [P(.055, .14, .022), P(.03, .42, .024), P(.005, .72, .022)], .005, 6),
                    bar("WIPER RUBBER", "rubber", np.array([P(.055 - .05 * k / 8, .14 + .58 * k / 8, .010) for k in range(9)]), [(-.0015, -.007), (.0015, -.007), (.0015, .009), (-.0015, .009)], F2[:, 0])]
    F3, a3, L3 = slope((-1.985, 1.330), (-1.628, 2.165), -1)
    m.parts += pane_in("REAR WINDOW", rounded([(-.566, .0), (.566, .0), (.512, L3), (-.512, L3)], .06, 7), (F3, a3 - F3[:, 2] * .012), rubber=.013, deep=.022)



# --------------------------------------------------------------------------------------------- the mast
PIVOT = (.055, 0, .300)
X0, X1 = .150, .318                                            # the outer rails, back to front
LUG = .071                                                     # how far below the inner rails' top the outer ones end: the lifting cylinders' lugs pass there
SHEAVE = (.275, .205, 2.330, .052)                             # the chain wheels: x, y, z with the mast low, radius


def leaning(m, ps, pose):
    """Everything that hangs on the mast leans with it (+ back, − forward)."""
    t = float(pose.get("tilt", 0))
    m.parts += turned_about(ps, PIVOT, (0, -1, 0), t) if t else ps


def mast(m, pose):
    """Two outer rails, the inner ones running in them, the lift cylinders behind, chains over their wheels with their anchors, hoses."""
    up = float(pose.get("lift", 0)) * LIFT
    h = up / 2
    top = float(pose.get("top", TOPZ))                               # lowered; a mast that lifts higher is longer
    d = top - TOPZ
    ps, a, b = [], "mast", "mast_in"
    y1 = .395
    outer = rounded([(X0, y1), (X1, y1), (X1, .343), (X1 - .019, .343), (X1 - .025, .379), (X0 + .025, .379), (X0 + .019, .343), (X0, .343)], [.007, .007, .003, .003, .010, .010, .003, .003], 4)
    end = top - LUG                                                  # the outer rails end under the lugs, or these stand in them with the forks down
    left = [slab("MAST RAIL", "blackpaint", outer, TOP, .158, end, .002, a)]
    r0, r1 = X0 + .034, X1 + .040
    inner = rounded([(r0, .374), (r0 + .021, .374), (r0 + .025, .336), (X1 + .013, .336), (X1 + .017, .374), (r1, .374), (r1, .284), (X1 + .019, .284), (X1 + .013, .318), (r0 + .027, .318), (r0 + .021, .284), (r0, .284)], [.003, .003, .010, .010, .003, .005, .005, .003, .010, .010, .003, .003], 3)
    left.append(slab("INNER RAIL", "blackpaint", inner, TOP, .172 + h, top - .004 + h, .002, b))
    # where the rollers run the paint is gone
    left += seen([rbox("RAIL TRACK", "greased", (.0008, .024, top - .30), (X1 + .0004, .358, .20 + (top - .30) / 2), 0, 0, a), rbox("RAIL TRACK", "greased", (.0008, .024, top - .30), (r1 + .0004, .300, .20 + (top - .30) / 2 + h), 0, 0, b)])
    # rollers: at the outer rails' top, at the inner rails' foot
    roller = [(.0, -.014), (.052, -.014), (.058, -.009), (.058, .009), (.052, .014), (.0, .014)]
    for z, x, y, nd in ((end - .062, X1 - .062, .357, a), (.235 + h, X0 + .086, .357, b)):
        left += seen(turned("MAST ROLLER", "greased", roller, 30).moved(t=(x, y, z), node=nd))
    # lift cylinders
    cx, cy = .104, .340
    left += [tube("LIFT CYLINDER", "blackpaint", [(cx, cy, .165), (cx, cy, 1.860 + d)], .037, 28 if close() else 14, a), tube("LIFT ROD", "chrome", [(cx, cy, 1.85 + d), (cx, cy, 2.412 + d + h)], .0225, 24 if close() else 12, b)]
    if not light():
        left += [revolve("LIFT GLAND", "blackpaint", [(.024, 1.888), (.036, 1.888), (.0425, 1.880), (.0425, 1.815), (.037, 1.808)], 28, "z").moved(t=(cx, cy, d), node=a), revolve("LIFT WIPER", "rubber", [(.0225, 1.897), (.028, 1.896), (.031, 1.888)], 24, "z").moved(t=(cx, cy, d), node=a),
                 slab("LIFT CLAMP", "blackpaint", rounded([(cx - .048, .292), (X0 + .002, .292), (X0 + .002, .388), (cx - .048, .388)], .02, 5), TOP, 1.560 + d, 1.600 + d, .004, a), slab("LIFT FOOT", "blackpaint", rounded([(cx - .050, .285), (X0 + .004, .285), (X0 + .004, .392), (cx - .050, .392)], .02, 5), TOP, .158, .200, .004, a)]
        left += [q for y in (.304, .376) for q in bolt((cx - .048, y, 1.58 + d), (-1, 0, 0), .010, node=a)]
        left.append(cast("LIFT LUG", "blackpaint", ext(soft([(cx - .042, .298), (r0 + .020, .284), (r0 + .020, .374), (cx - .042, .382)], .02), TOP, top + h, top + .030 + h, .006), .006, b))        # on the inner rail's end, over the outer one
        left += few(revolve("LIFT NUT", "zinc", [(0, .016), (.013, .016), (.016, .012), (.016, 0)], 6, "z", 20).moved(t=(cx, cy, top + .030 + h), node=b))
        left += few([tube("LIFT PORT", "zinc", [(cx, cy - .034, .235), (cx, cy - .062, .235)], .013, 8, a)])
        left += few(hose([(cx, cy - .060, .235), (cx, cy - .12, .240), (cx - .01, .10, .262), (cx - .02, 0, .265)], .011, a))
    # chain wheels and chains: from the anchor on the outer mast over the wheel down to the forks' carriage
    sx, sy, sz, sr = SHEAVE
    sz += h + d
    left.append(turned("CHAIN WHEEL", "castiron", [(.016, -.026), (sr + .012, -.026), (sr + .012, -.0215), (sr - .008, -.0195), (sr - .008, .0195), (sr + .012, .0215), (sr + .012, .026), (.016, .026)], 40).moved(t=(sx, sy, sz), node=b))
    if not light():
        left += [slab("CHAIN WHEEL LUG", "blackpaint", rounded([(sx - .040, sz - .030), (sx + .030, sz - .030), (sx + .036, sz + .025), (sx + .010, top - .006 + h), (sx - .062, top - .006 + h)], .012, 4), SIDE, sy + s, sy + s + .010, .002, b) for s in (-.042, .032)]
        left += pin((sx, sy - .046, sz), (sx, sy + .046, sz), .0135, node=b)
    za, zc, rr = 1.300, .690 + up, sr - .002
    turn = [(sx + rr * math.cos(t), sy, sz + rr * math.sin(t)) for t in np.linspace(0, math.pi, 12)]
    path = np.array([(sx + rr, sy, zc), *turn, (sx - rr, sy, za)])
    ways = np.array([(1, 0, 0), *[(math.cos(t), 0, math.sin(t)) for t in np.linspace(0, math.pi, 12)], (-1, 0, 0)], float)
    left += leaf_chain("CHAIN", path, .0200, .034, .0245, b, ways)
    for x, z, s, nd in ((sx + rr, zc, -1, "forks"), (sx - rr, za, -1, a)):                                   # the anchors: a clevis on a threaded rod, two nuts
        left += seen([rbox("CHAIN ANCHOR", "zinc", (.017, .042, .040), (x, sy, z + s * .010), .004, 1, nd), tube("CHAIN ANCHOR", "zinc", [(x, sy, z + s * .02), (x, sy, z + s * .125)], .0085, 12, nd)])
        left += few([revolve("CHAIN NUT", "zinc", [(0, .013), (.0135, .013), (.0155, .011), (.0155, 0), (0, 0)], 6, "z", 20).moved(t=(x, sy, z + s * .108 + d), node=nd) for d in (0, -.015)])
    ps += both(left)
    # ---- what joins the rails
    tie = (([(-y1, 2.262 + d), (-.300, 2.262 + d), (-.235, 2.322 + d), (.235, 2.322 + d), (.300, 2.262 + d), (y1, 2.262 + d), (y1, end), (.262, end), (.236, top - .004), (-.236, top - .004), (-.262, end), (-y1, end)], [.004, .03, .05, .05, .03, .004, .004, .012, .012, .012, .012, .004]), .020)
    low = (([(-y1, .160), (y1, .160), (y1, .330), (.300, .330), (.22, .270), (-.22, .270), (-.300, .330), (-y1, .330)], [.004, .004, .004, .03, .05, .05, .03, .004]), .022)
    mid = join(ext(soft([(-y1, 1.130), (-.30, 1.130), (-.25, 1.170), (.25, 1.170), (.30, 1.130), (y1, 1.130), (y1, 1.300), (.30, 1.300), (.25, 1.255), (-.25, 1.255), (-.30, 1.300), (-y1, 1.300)], [.004, .03, .04, .04, .03, .004, .004, .03, .04, .04, .03, .004]), FRONT, X0 - .020, X0 + .002, .003),
               ext(rect(-.235, 1.170, .235, 1.192, .004, 2), FRONT, X0 - .01, sx - rr + .028, .004), .008)
    if light():
        ps += [rbox("MAST TIE", "blackpaint", (.022, .79, q), (X0 - .01, 0, z), 0, 0, a) for z, q in ((2.308 + d, .09), (.20, .17), (1.215, .09))]
    else:
        ps += [slab("MAST TIE", "blackpaint", rounded(*o, 5 if close() else 3), FRONT, X0 - deep, X0 + .002, .003, a) for o, deep in (tie, low)]
        ps.append(cast("MAST TIE", "blackpaint", mid, .007, a, 1.0))
    ps.append(slab("INNER TIE", "blackpaint", rounded([(-.30, 2.340 + d + h), (.30, 2.340 + d + h), (.30, top - .006 + h), (-.30, top - .006 + h)], .006, 2), FRONT, r0, r0 + .020, .003, b))
    ps.append(slab("INNER TIE", "blackpaint", rounded([(-.30, .176 + h), (.30, .176 + h), (.30, .270 + h), (.24, .240 + h), (-.24, .240 + h), (-.30, .270 + h)], .01, 3), FRONT, r0, r0 + .020, .003, b))
    # ---- hoses to the forks' carriage run as the chains do, over a wheel of their own
    if not light():
        hy = .130
        ps.append(turned("HOSE WHEEL", "plastic", [(.012, -.022), (sr + .008, -.022), (sr - .008, -.012), (sr + .004, 0), (sr - .008, .012), (sr + .008, .022), (.012, .022)], 32).moved(t=(sx, hy, sz), node=b))
        ps += [tube("HOSE WHEEL PIN", "zinc", [(sx, hy - .035, sz), (sx, sy - .03, sz)], .009, 10, b)]
        for dy in (-.0115, .0115):
            q = [(x, hy + dy, z) for x, _y, z in turn]
            ps += [tube("MAST HOSE", "hose", [(sx + rr, hy + dy, .60 + up), *q, (sx - rr, hy + dy, 1.10), (sx - rr - .02, hy + dy, .95), (X0 - .052, hy + dy, .84), (X0 - .052, hy + dy, .60), (X0 - .044, hy + dy, .345)], .0098, 10 if close() else 6, b)]
        ps += [rbox("HOSE BLOCK", "zinc", (.040, .074, .052), (X0 - .042, hy, .290), .004, 1, a)]              # where they end: a block on the lower tie, from it two more to the truck
        for dy in (-.0135, .0135):
            ps += [tube("HOSE FITTING", "zinc", [(X0 - .044, hy + dy * .85, .312), (X0 - .044, hy + dy * .85, .352)], .0125, 6, a), tube("HOSE FITTING", "zinc", [(X0 - .055, hy + dy, .284), (X0 - .084, hy + dy, .284)], .0125, 6, a)]
            ps += [tube("MAST HOSE", "hose", bent([(X0 - .070, hy + dy, .284), (X0 - .110, hy + dy, .284), (.0, hy + dy, .330), (-.03, hy + dy, .420), (-.03, hy + dy, .56)], .05), .0098, 8 if close() else 6, a)]
        ps += clip((X0 - .052, hy, .60), (0, -1, 0), (0, 0, 1), 2, .0098, a)
        ps += clip((sx - rr, hy, 1.196), (0, -1, 0), (0, 0, 1), 2, .0098, a)
    # ---- the tilt cylinders' lugs on the outer rails
    leaning(m, ps, pose)
    t = math.radians(float(pose.get("tilt", 0)))
    p = np.array([.118, .436, .805]) - PIVOT
    p = np.array([p[0] * math.cos(t) - p[2] * math.sin(t), p[1], p[0] * math.sin(t) + p[2] * math.cos(t)]) + PIVOT
    foot = np.array([-.385, .436, .610])
    lug = ext(np.concatenate([arc(.118, .805, .036, 90, 270, 12), [(X0 + .01, .74), (X0 + .06, .74), (X0 + .06, .87), (X0 + .01, .87)]]), SIDE, .395, .413, .003)
    side = [slab("TILT LUG", "blackpaint", np.concatenate([arc(.118, .805, .036, 90, 270, 12), [(X0 + .01, .72), (X0 + .08, .72), (X0 + .08, .89), (X0 + .01, .89)]]), SIDE, .3955, .4115, .003, a)] if lug else []
    side += pin((.118, .400, .805), (.118, .466, .805), .015, node=a)
    leaning(m, both(side), pose)
    m.parts += both([*ram("TILT CYLINDER", foot, p, .034, .170, "tilt", "tilt_rod", eye=1.02, width=1.35, rod=.60), *pin(foot - [0, .036, 0], foot + [0, .034, 0], .015),
                     slab("TILT LUG", "chassis", rounded([(-.44, .50), (-.33, .50), (-.345, .65), (-.425, .65)], .03, 5), SIDE, .372, .406, .004)])


# --------------------------------------------------------------------------------------------- what the load lies on
def forks(m, pose):
    """The carriage with its two bars and their notches, the forks hooked over them with their heels and worn tips."""
    up = float(pose.get("lift", 0)) * LIFT
    n, ps = "forks", []
    B0, B1 = FACE - .082, FACE - .050                                                                        # the bars, back and front
    notch = [q for y in np.arange(-.57, .60, .076) for q in ((y - .008, .588), (y - .008, .572), (y + .008, .572), (y + .008, .588))] if close() else []
    top = np.array([(-.655, .470), (.655, .470), (.655, .588), *notch[::-1], (-.655, .588)])
    ps.append(slab("CARRIAGE BAR", "blackpaint", top, FRONT, B0, B1, .003, n))
    ps.append(slab("CARRIAGE BAR", "blackpaint", rect(-.655, .078, .655, .192, .004, 2), FRONT, B0, B1, .003, n))
    x = X1 + .040 + .014
    left = []
    web = ext(soft([(X0 + .075, .115), (B0 + .004, .090), (B0 + .004, .580), (x, .690), (X0 + .110, .690), (X0 + .075, .600)], [.02, .01, .01, .03, .03, .04]), SIDE, .232, .254, .003)
    web = less(web, ext(soft([(X0 + .13, .245), (B0 - .05, .245), (B0 - .05, .440), (X0 + .13, .440)], .03), SIDE, 0, 1, 0), .004)
    left.append(cast("CARRIAGE WEB", "blackpaint", web, .008, n) if not light() else rbox("CARRIAGE WEB", "blackpaint", (.20, .022, .50), (.33, .243, .36), 0, 0, n))
    left.append(slab("CHAIN ANCHOR PLATE", "blackpaint", rect(X1 - .02, .175, B0 + .004, .236, .006, 2), TOP, .585, .605, .003, n))
    for z in (.185, .520):                                                                                    # its rollers in the inner rails
        left += seen([turned("CARRIAGE ROLLER", "greased", [(0, -.014), (.052, -.014), (.0565, -.009), (.0565, .009), (.052, .014), (0, .014)], 30).moved(t=(X0 + .108, .300, z), node=n), tube("CARRIAGE ROLLER PIN", "blackpaint", [(X0 + .108, .25, z), (X0 + .108, .29, z)], .024, 16, n)])
    # the ram that shifts the forks sideways, its hoses and their block
    if not light():
        ps += [tube("SHIFT RAM", "blackpaint", [(B0 - .040, -.215, .400), (B0 - .040, .080, .400)], .030, 22, n), tube("SHIFT RAM ROD", "chrome", [(B0 - .040, .07, .400), (B0 - .040, .235, .400)], .016, 14, n), revolve("SHIFT RAM GLAND", "blackpaint", [(.017, .012), (.030, .012), (.034, .006), (.034, -.04), (.030, -.046)], 22).moved(t=(B0 - .040, .080, .400), node=n),
               rbox("VALVE BLOCK", "zinc", (.040, .10, .060), (B0 - .030, .130, .540), .004, 1, n), slab("SHIFT PLATE", "blackpaint", rounded([(-.232, .275), (.232, .275), (.232, .350), (.10, .330), (-.10, .330), (-.232, .350)], .015, 3), FRONT, B0 - .030, B0 - .014, .003, n)]
        ps += hose([(B0 - .040, -.185, .432), (B0 - .070, -.170, .500), (B0 - .070, -.050, .560), (B0 - .045, .075, .545)], .0085, n) + hose([(B0 - .040, .050, .432), (B0 - .075, .065, .470), (B0 - .075, .100, .500), (B0 - .050, .115, .515)], .0085, n)
    # the ends: plates with a bite out of them, held by two bolts
    end = ext(soft([(B0 - .004, .082), (B1 + .012, .082), (B1 + .012, .200), (B1 - .020, .235), (B1 - .020, .425), (B1 + .012, .460), (B1 + .012, .584), (B0 - .004, .584)], [.008, .010, .02, .03, .03, .02, .010, .008]), SIDE, .640, .664, .004)
    left.append(cast("CARRIAGE END", "blackpaint", end, .007, n) if not light() else rbox("CARRIAGE END", "blackpaint", (.05, .024, .50), (B0 + .02, .652, .333), 0, 0, n))
    left += [q for z in (.135, .530) for q in bolt((B0 + .014, .664, z), (0, 1, 0), .014, node=n)]
    # ---- a fork
    F0, F1, y, w, z0 = FACE - .050, FACE, .300, .061, .010
    prof = rounded([(F0, .640), (F1, .640), (F1, z0 + .050), (FACE + 1.202, z0 + .048), (FACE + 1.202, z0 + .034), (FACE + .62, z0), (F0, z0)], [.010, .008, .026, .003, .005, .5, .052], 8)
    plan = rounded([(F0 - .1, y - w), (FACE + 1.10, y - w), (FACE + 1.202, y - .036), (FACE + 1.202, y + .036), (FACE + 1.10, y + w), (F0 - .1, y + w)], [0, .10, .022, .022, .10, 0], 8)
    f = meet(ext(prof, SIDE, y - w, y + w, 0), ext(plan, TOP, -1, 2, 0), .0055)
    hook = join(ball_box((B0 - .022, y - w + .004, .592), (F0 + .01, y + w - .004, .636), .006), ball_box((B0 - .022, y - w + .004, .545), (B0 - .003, y + w - .004, .636), .006), .006)
    hook = join(hook, ball_box((B0 - .018, y - w + .004, .035), (F0 + .01, y + w - .004, .072), .006), .004)
    f = join(f, hook, .006)
    edge = lambda P: P[:, 0] - (FACE + 1.105) - .022 * np.sin(P[:, 1] * 61 + 1.3) - .010 * np.sin(P[:, 1] * 173) - .9 * np.maximum(P[:, 2] - .03, 0)                                          # noqa: E731
    lo, hi = [FACE + .85, y - .1, -.1], [FACE + 1.3, y + .1, .2]
    if light():
        left += [slab("FORK", "chassis", prof, SIDE, y - w, y + w, 0, n)]
    else:
        left.append(cast("FORK", "chassis", meet(f, Sd(edge, f.lo, [FACE + 1.1, 1, 1]), .0), .009, n, .8))
        left.append(cast("FORK TIP", "forged", meet(f, Sd(lambda P: -edge(P), lo, hi), .0), .007, n, .8))
        for q, (x0, x1, ym, ww) in enumerate(((.70, 1.13, .010, .012), (.88, 1.12, -.028, .012), (.97, 1.14, .036, .010))):              # rubbed bright where pallets slide
            xs = np.linspace(FACE + x0, FACE + x1, 26)
            e = lambda k: ww * (.6 + .4 * np.sin(xs * 23 + k + q)) * np.sin(np.linspace(.12, math.pi - .05, 26)) ** .5                  # noqa: E731
            o = np.concatenate([np.stack([xs, y + ym - e(0)], 1), np.stack([xs, y + ym + e(2)], 1)[::-1]])
            left += few(slab("FORK RUB", "forged", o, TOP, 0, .0004, 0, n).moved(t=(0, 0, 0)))
            if close():
                p = left[-1]
                p.V[:, 2] += np.interp(p.V[:, 0], [FACE + .03, FACE + 1.2], [z0 + .050, z0 + .048])
        left += [tube("FORK LATCH", "zinc", [(F0 + .020, y, .636), (F0 + .020, y, .668)], .0085, 12, n), revolve("FORK LATCH", "plastic", [(0, .020), (.013, .019), (.016, .012), (.013, 0), (0, 0)], 16, "z").moved(t=(F0 + .020, y, .664), node=n)]
    ps += both(left)
    if up:
        ps = [p.moved(t=(0, 0, up)) for p in ps]
    leaning(m, ps, pose)


# --------------------------------------------------------------------------------------------- wheels and axles
def solid_tyre():
    """A solid tyre: two rows of heavy lugs, shifted half a step, joined to a middle band."""
    lug = [(-.375, 1.005), (-.385, .56), (-.22, .15), (.13, .07), (.35, .19), (.375, .58), (.36, 1.005)]
    other = [(u + .5, -v) for u, v in lug[::-1]]
    return tyre(R, W, .205, [(lug, 0), (other, 0)], 23, .021, crown=.060, text="FR SOLID  250-15", bulge=.0)


def disc_wheel(nuts, circle_, hub, front):
    """A pressed disc in its rim, a hub with its nuts."""
    b = W / 2
    face = b * (.56 if front else .36)
    ps = [turned("RIM", "wheelpaint", [(.150, face - .012), (.176, face + .004), (.186, face + .012), (.190, b * .77), (.204, b * .84), (.212, b * .86), (.2135, b * .83), (.206, b * .77), (.196, b * .72), (.194, -b * .8), (.170, -b * .8), (.170, face - .03), (.150, face - .024)], 44),
          turned("DISC", "wheelpaint", [(0, face - .010), (hub, face - .010), (hub + .010, face - .006), (.150, face - .006), (.156, face - .012), (.156, face - .03), (0, face - .03)], 44, 15)]
    if light():
        return ps[1:]
    if front:
        ps += [turned("HUB", "wheelpaint", [(0, face + .030), (.040, face + .030), (.052, face + .024), (.060, face + .010), (hub - .012, face + .004), (hub, face - .004), (hub, face - .02), (0, face - .02)], 48),
               turned("HUB CAP", "zinc", [(0, face + .034), (.012, face + .034), (.016, face + .031), (.016, face + .02), (0, face + .02)], 20)]
    else:
        ps += [turned("HUB", "wheelpaint", [(0, face + .060), (.034, face + .060), (.044, face + .054), (.050, face + .020), (.062, face + .010), (hub, face - .002), (hub, face - .02), (0, face - .02)], 48)]
    nut = [revolve("WHEEL NUT", "wheelpaint", [(.0, .024), (.0075, .024), (.0085, .022), (.0085, .016), (.0145, .015), (.0165, .012), (.0165, 0)], 6, "y", 20), revolve("WHEEL NUT", "wheelpaint", [(0, .004), (.021, .003), (.022, 0)], 10)] if close() else [revolve("WHEEL NUT", "wheelpaint", [(.0, .018), (.0165, .018), (.0165, 0)], 6, "y", 20)]
    ps += around([p.moved(t=(circle_, face - .006, 0)) for p in nut], nuts)
    ps += few(around([revolve("RIM HOLE", "dark", [(0, .0006), (.011, .0006), (.011, 0)], 14).moved(t=(.138 if front else .134, face - .0058, 0))], 5, .3))
    ps += few([tube("VALVE", "seal", [(.166, face - .004, .02), (.170, face + .016, .02)], .0045, 8)])
    return ps


def wheels(m, pose):
    t = solid_tyre()
    a = t + disc_wheel(10, .108, .128, True)
    b = t + disc_wheel(6, .098, .118, False)
    m.parts += on_axle(a, 0, TR1, R, ("wheel_fl", "wheel_fr")) + on_axle(b, -WB, TR2, R, ("wheel_rl", "wheel_rr"))
    m.axles = [Axle(0, TR1, R, W, {"L": "wheel_fl", "R": "wheel_fr"}, driven=True), Axle(-WB, TR2, R, W, {"L": "wheel_rl", "R": "wheel_rr"}, steered=True)]
    if light():
        m.parts += [rbox("AXLE", "castiron", (.20, .9, .20), (0, 0, R), 0, 0), rbox("REAR AXLE", "castiron", (.16, .8, .13), (-WB, 0, R), 0, 0)]
        return
    ax = many(join, rod((0, -.49, R), (0, .49, R), .088, .01), [rod((0, .33, R), (0, .47, R), .135, .012).both(), ball_box((-.13, -.20, R - .13), (.10, .20, R + .13), .03)], .03)
    m.parts.append(cast("AXLE", "castiron", ax, .014, tol=5))
    st = many(join, ball_box((-WB - .075, -.36, R - .055), (-WB + .075, .36, R + .055), .02), [ball_box((-WB - .05, .33, R - .10), (-WB + .05, .43, R + .10), .02).both(), rod((-WB - .10, -.26, R), (-WB - .10, .26, R), .042, .006)], .015)
    m.parts.append(cast("REAR AXLE", "castiron", st, .012, tol=4))



# --------------------------------------------------------------------------------------------- the driver's place
SEAT_Y = .07


def seat_(m):
    y = SEAT_Y
    if light():
        m.parts += [rbox("SEAT", "vinyl", (.48, .46, .12), (-.92, y, 1.215), 0, 0), rbox("SEAT", "vinyl", (.11, .44, .50), (-1.19, y, 1.47), 0, 0)]
        return
    cu = ext(soft([(-.665, 1.165), (-.655, 1.240), (-.72, 1.285), (-.95, 1.265), (-1.15, 1.275), (-1.17, 1.165)], [.02, .035, .06, .2, .04, .02]), SIDE, y - .245, y + .245, .035)
    dish = lambda P: .022 * ease((np.abs(P[:, 1] - y) - .115) / .06) - .014 - .008 * np.exp(-((np.abs(P[:, 1] - y) - .135) / .008) ** 2)          # noqa: E731 – hollow in the middle, a seam pulled in on both sides
    cush = Sd(lambda P: cu.f(P - np.stack([0 * P[:, 0], 0 * P[:, 0], dish(P)], 1)), cu.lo - .02, cu.hi + .02)
    m.parts.append(cast("SEAT CUSHION", "vinyl", cush, .009, even=1.5))
    bk = ext(soft([(-1.095, 1.255), (-1.115, 1.42), (-1.165, 1.660), (-1.205, 1.725), (-1.255, 1.715), (-1.262, 1.60), (-1.215, 1.38), (-1.195, 1.255)], [.03, .3, .10, .035, .035, .2, .3, .03]), SIDE, y - .235, y + .235, .035)
    wide_ = ext(soft([(y - .235, 1.25), (y + .235, 1.25), (y + .225, 1.56), (y + .150, 1.73), (y - .150, 1.73), (y - .225, 1.56)], [.03, .03, .2, .07, .07, .2]), FRONT, -2, 0, 0)
    b = meet(bk, wide_, .035)
    back_ = Sd(lambda P: b.f(P - np.stack([.026 * ease((np.abs(P[:, 1] - y) - .105) / .07) * ease((1.62 - P[:, 2]) / .08) - .012, 0 * P[:, 0], 0 * P[:, 0]], 1)), bk.lo - .03, bk.hi + .03)
    m.parts.append(cast("SEAT BACK", "vinyl", back_, .011, tol=1.7))
    m.parts += [slab("SEAT PAN", "plastic", rounded([(-.69, y - .23), (-1.20, y - .23), (-1.20, y + .23), (-.69, y + .23)], .04, 4), TOP, 1.140, 1.170, .01),
                *[slab("SEAT BELLOWS", "rubber", rounded([(-.74 - d, y - .19 + d), (-1.14 + d, y - .19 + d), (-1.14 + d, y + .19 - d), (-.74 - d, y + .19 - d)], .03, 3), TOP, z, z + .017, .006) for k, z in enumerate(np.arange(1.036, 1.135, .018)) for d in (.012 * (k % 2),)],
                slab("SEAT SHELL", "plastic", rounded([(-1.175, 1.20), (-1.225, 1.38), (-1.272, 1.60), (-1.262, 1.69), (-1.285, 1.69), (-1.295, 1.60), (-1.25, 1.37), (-1.235, 1.20)], .01, 3), SIDE, y - .185, y + .185, .01)]
    m.parts += few([*[tube("SEAT BELT", "plastic", [(-1.20, y + .255, 1.24), (-1.18, y + .262, 1.30)], .014, 8)], rbox("BELT BUCKLE", "plastic", (.028, .02, .09), (-1.10, y - .262, 1.27), .005, 1), rbox("BELT BUCKLE", "gasred", (.018, .014, .012), (-1.10, y - .262, 1.319), .003, 1),
                     slab("SEAT LEVER", "plastic", rounded([(-.80, 1.17), (-.93, 1.17), (-.93, 1.19), (-.80, 1.195)], .006, 2), SIDE, y + .245, y + .262, .004)])


def inside(m, pose):
    """Seat, wheel on its column, armrest with its levers, pedals, dash, screen."""
    seat_(m)
    y = SEAT_Y + .03
    c, t = np.array([-.505, y, 1.505]), unit(-.50, 0, .866)                                                   # the wheel's middle and its axle
    R1 = np.stack([unit(*np.cross([0, 1.0, 0], t)), [0, 1.0, 0], t], 1)
    n = 40 if close() else 20 if not light() else 8
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    m.parts.append(tube("STEERING WHEEL", "rubber", np.stack([.170 * np.cos(a), .170 * np.sin(a), 0 * a], 1), .0145, 10 if close() else 6, closed=True).moved(R1, c))
    if light():
        m.parts += [tube("COLUMN", "plastic", [(-.16, y, .95), tuple(c)], .05, 6), rbox("CONSOLE", "plastic", (.55, .22, .10), (-.92, -.33, 1.34), 0, 0)]
        return
    spoke = rounded([(-.165, -.040), (-.05, -.055), (.03, -.165), (.075, -.155), (.055, -.02), (.055, .02), (.075, .155), (.03, .165), (-.05, .055), (-.165, .040)], [.01, .04, .01, .01, .04, .04, .01, .01, .04, .01], 5)
    m.parts += [slab("STEERING WHEEL", "plastic", spoke, FLAT, -.020, .002, .007).moved(R1, c), slab("STEERING WHEEL", "greypaint", circle(-.01, 0, .042, 24), FLAT, .0, .007, .003).moved(R1, c),
                revolve("STEERING KNOB", "plastic", [(0, 0), (.012, 0), (.012, .022), (.022, .040), (.022, .050), (.014, .060), (0, .062)], 20, "z").moved(t=(.10, .135, .010)).moved(R1, c)]
    col = ext(soft([(-.105, .84), (-.150, 1.18), (-.285, 1.420), (-.430, 1.470), (-.470, 1.405), (-.330, 1.18), (-.235, .84)], [.02, .10, .08, .04, .03, .15, .02]), SIDE, y - .070, y + .070, .022)
    m.parts += [cast("COLUMN", "plastic", col, .011, tol=2), tube("COLUMN", "blackpaint", [c - t * .10, c - t * .012], .026, 16)]
    m.parts += few([tube("COLUMN LEVER", "plastic", [c - t * .055 + [0, .02, 0], c - t * .055 + [.02, .13, .01], c - t * .050 + [.03, .20, .02]], [.006, .006, .009], 8)])
    # the wall of instruments to the right
    dash = ext(soft([(-.125, .84), (-.140, 1.150), (-.330, 1.165), (-.420, 1.060), (-.400, .84)], [.01, .04, .05, .06, .02]), SIDE, -.570, -.120, .025)
    m.parts.append(cast("DASH", "plastic", dash, .012))
    for yy in (-.23, -.45):
        m.parts += [p.moved(np.stack([unit(-.76, 0, .65), [0, 1, 0], unit(-.65, 0, -.76)], 1) @ np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), (-.378, yy, 1.112)) for p in
                    [revolve("VENT RING", "greypaint", [(.030, .004), (.036, .004), (.038, 0), (.030, -.004)], 24, "z"), revolve("VENT RING", "dark", [(0, .0), (.031, 0), (.031, -.004)], 20, "z"), *[rbox("VENT FIN", "plastic", (.052, .003, .006), (0, d, .001), 0, 0) for d in (-.012, 0, .012)]]]
    # pedals and the armrest with its levers
    for yy, w in ((y - .13, .075), (y + .02, .06), (y + .13, .075)):
        R2 = np.stack([unit(-.75, 0, -.66), [0, 1, 0], unit(-.66, 0, .75)], 1)
        m.parts.append(slab("PEDAL", "rubber", rounded([(-.075, -w / 2), (.075, -w / 2), (.075, w / 2), (-.075, w / 2)], .012, 3), FLAT, 0, .014, .004).moved(R2, (-.255, yy, .925)))
        m.parts += few([rbox("PEDAL RIB", "rubber", (.006, w * .8, .004), (d, 0, .0155), .0015, 1).moved(R2, (-.255, yy, .925)) for d in np.linspace(-.055, .055, 6)])
    arm = ext(soft([(-.600, 1.300), (-.590, 1.375), (-.690, 1.425), (-.840, 1.428), (-.880, 1.400), (-1.190, 1.400), (-1.200, 1.345), (-.820, 1.325), (-.720, 1.290)], [.02, .03, .06, .02, .03, .03, .02, .08, .04]), SIDE, -.385, -.195, .022)
    m.parts += [cast("ARMREST", "plastic", arm, .010), slab("ARMREST PAD", "vinyl", rounded([(-.900, -.372), (-1.18, -.372), (-1.18, -.212), (-.900, -.212)], .03, 5), TOP, 1.396, 1.418, .010), tube("ARMREST POST", "blackpaint", [(-1.02, -.29, 1.14), (-1.02, -.29, 1.36)], .028, 14)]
    for k, yy in enumerate((-.335, -.245)):
        b = np.array([-.700, yy, 1.424])
        m.parts += [revolve("LEVER BOOT", "rubber", [(0, .038), (.012, .036), (.014, .030), (.020, .027), (.018, .021), (.026, .018), (.023, .012), (.031, .008), (.033, 0)][::-1], 20, "z").moved(t=b),
                    revolve("LEVER", "plastic", [(0, .100), (.012, .098), (.018, .088), (.018, .074), (.012, .058), (.007, .048), (.006, .030)], 18, "z").moved(t=b)]
    m.parts += few([slab("SWITCH", "greypaint" if k % 2 else "ink", rounded([(-.785 - .034 * k, -.355), (-.785 - .034 * k + .026, -.355), (-.785 - .034 * k + .026, -.315), (-.785 - .034 * k, -.315)], .003, 2), TOP, 1.424, 1.434, .003) for k in range(2)] + [revolve("SWITCH", "greypaint", [(0, .014), (.013, .014), (.016, .010), (.017, 0)], 18, "z").moved(t=(-.80, -.235, 1.425))])
    # a screen at the right front post
    R3 = against((-.470, -.440, 1.700), (-1, .55, -.05))
    m.parts += [laid(q, R3) for q in (slab("SCREEN HOUSING", "plastic", rect(-.095, -.065, .095, .065, .014, 4), FLAT, -.030, 0, .007), slab("SCREEN HOUSING", "gloss", rect(-.083, -.050, .083, .053, .005, 2), FLAT, 0, .0008, 0))]
    m.parts += few([laid(slab("SCREEN HOUSING", "seal", rect(x_, z_, x_ + w_, z_ + .010, .001, 1), FLAT, .0008, .0012, 0), R3) for x_, z_, w_ in ((-.07, .03, .05), (-.07, .01, .03), (.01, -.02, .055), (.01, .0, .04))])
    m.parts.append(tube("SCREEN ARM", "blackpaint", [(-.455, -.455, 1.70), (-.33, -.555, 1.72)], .012, 10))
    # the lining under the roof
    m.parts.append(slab("ROOF LINING", "interior", rounded([(-.64, 2.255), (-.80, 2.235), (-.82, 2.285), (-.66, 2.300)], .015, 3), SIDE, -.50, .50, .008))


# --------------------------------------------------------------------------------------------- lamps, mirrors, signs
def rest(m, pose):
    h = hull()
    p, n = lamp_places(h)
    # ---- tail lamps: an upright bar of light in the casting's corner
    n = n * [1, 1, 0]
    F, at = against(p + .005 * n / np.linalg.norm(n), n)
    for side, tail, fn in ((1, "L", "left"), (-1, "R", "right")):
        put = lambda q: q.moved(F, at) if side > 0 else q.moved(F, at).mirrored()                                                                      # noqa: E731
        m.parts.append(put(slab("REAR LAMP", "black", rect(-.0445, -.1045, .0445, .1045, .019, 5), FLAT, -.023, -.010, .004)))
        for nm, kind, mat, z0, z1 in (("tail", "tail", "lens_red", .000, .097), ("stop", "stop", "lens_red", -.030, -.003), ("turn_rear", "indicator", "lens_amber", -.064, -.033), ("reverse", "reversing", "lens_white", -.097, -.067)):
            o = rounded([(-.037, z0), (.037, z0), (.037, z1), (-.037, z1)], [.004 if z0 > -.09 else .013] * 2 + [.004 if z1 < .09 else .013] * 2, 4)
            m.parts.append(put(tagged(slab("REAR LAMP", mat, o, FLAT, -.012, -.004, .003), f"{nm}.{tail}", "face")))
            q = put(slab("x", mat, o, FLAT, -.005, -.004, 0))
            nn = F[:, 2] * [1, side, 1]
            m.lamps.append(Lamp(f"{nm}.{tail}", kind, tuple(q.V.mean(0).tolist()), tuple(nn.tolist()), .072, z1 - z0, function=fn if kind == "indicator" else ""))
    # ---- work lamps: at the front posts, on the rear beam
    for s, t in ((1, "L"), (-1, "R")):
        q = np.array([-.335, s * .625, 2.075])
        work_lamp(m, f"dipped.{t}", q + [.075, s * .050, .0], (1, 0, -.12), (.135, .120, .055), "dipped")
        work_lamp(m, f"work_rear.{t}", (-1.640, s * .420, 2.355), (-1, 0, -.45), (.135, .100, .050), "work")
        if not light():
            m.parts += [tube("LAMP ARM", "blackpaint", bent([(-.375, s * .545, 2.00), (-.30, s * .60, 1.985), (q[0] + .05, s * .675, 1.985), (q[0] + .05, s * .675, 2.000)], .02), .010, 10),
                        tube("LAMP ARM", "blackpaint", [(-1.53, s * .42, 2.285), (-1.612, s * .42, 2.292)], .010, 10)]
        # indicators under the front lamps
        b, l_ = np.array([-.250, s * .678, 1.955]), f"turn.{t}"
        m.parts += [rbox("FRONT INDICATOR", "black", (.030, .085, .034), b - [.012, 0, 0], .008, 2), tagged(rbox("FRONT INDICATOR", "lens_amber", (.016, .076, .026), b + [.006, 0, 0], .006, 2), l_, "face")]
        m.lamps.append(Lamp(l_, "indicator", tuple((b + [.014, 0, 0]).tolist()), (1.0, 0, 0), .076, .026, function="left" if s > 0 else "right"))
    # the beacon stands on the rear beam
    beacon(m, (-1.420, -.250, 2.357), .050, .092)
    # ---- mirrors
    if not light():
        mi = []
        R4 = against((-.180, .790, 1.700), (-1, -.28, 0))
        o = rounded([(-.075, -.125), (.075, -.125), (.082, .115), (-.070, .125)], .030, 6)
        g_ = grown(o, -.0085)
        shell = ext(o, FLAT, -.048, -.004, (.030, .004))
        mi.append(cast("MIRROR", "plastic", shell.at(R4[1], R4[0]), .008))
        mi.append(laid(slab("MIRROR RIM", "plastic", o, FLAT, -.006, .004, .003, holes=[g_], seg=2), R4))
        mi.append(laid(slab("MIRROR GLASS", "chrome", grown(o, -.008), FLAT, -.005, -.001, 0), R4))
        mi += [tube("MIRROR SOCKET", "plastic", [(-.150, .800, z - .012), (-.150, .800, z + .012)], .014, 12) for z in (1.585, 1.775)]
        mi += [tube("MIRROR ARM", "blackpaint", bent([(-.255, .600, 1.545), (-.215, .690, 1.545), (-.150, .800, 1.570), (-.150, .800, 1.790), (-.235, .690, 1.830), (-.325, .585, 1.830)], .04), .008, 10)]
        mi += [slab("MIRROR FOOT", "blackpaint", rounded([(x - .022, z - .026), (x + .022, z - .026), (x + .022, z + .026), (x - .022, z + .026)], .008, 3), SIDE, y_, y_ + .012, .003) for x, y_, z in ((-.262, .606, 1.545), (-.338, .588, 1.830))]
        m.parts += both(mi)
        # grips to climb in by
        m.parts += both([tube("GRIP", "rubber", bent([(-1.545, .600, 1.52), (-1.500, .655, 1.52), (-1.480, .655, 1.60), (-1.445, .655, 1.92), (-1.415, .645, 2.02), (-1.460, .578, 2.04)], .035), .0115, 12)])
    # ---- badge, name, signs
    q, nn = hit(h, (-2.9, 0, .872), (1, 0, 0))
    m.parts += fr_badge(q, unit(nn[0], 0, max(nn[2], 0)), .062, not light())
    if light():
        return
    for s in (1, -1):
        q, nn = hit(h, (-1.23, s * 1.2, .640), (0, -s, 0))
        name = letters("FR 35D", .068, "white", .19, .0012, .18)
        m.parts += stuck([p_.moved(t=(-wide("FR 35D", .068) / 2, -.034, 0)) for p_ in name], h, against(q, nn))
        for (x, z), kind, sz in (((-.93, .895), "warn", .046), ((-1.36, .765), "hook", .040)):
            q, nn = hit(h, (x, s * 1.2, z), (0, -s, 0))
            m.parts += few(stuck(sticker(kind, sz), h, against(q, nn)))
    ps = []
    for kind, sz, z in (("round", .060, 1.86), ("round", .060, 1.79), ("warn", .064, 1.715)):
        ps += few([laid(q_, against(((X0 + X1) / 2, y1_, z), (0, s, 0))) for s, y1_ in ((1, .3950), (-1, -.3950)) for q_ in sticker(kind, sz)])
    ps += [laid(q_, against(((X0 + X1) / 2, .395, 1.48), (0, 1, 0))) for q_ in sticker("load", .120)]
    ps += [laid(q_.moved(t=(-wide("3500", .042) / 2, 0, 0)), against(((X0 + X1) / 2, .395, 2.02), (0, 1, 0), (1, 0, 0))) for q_ in letters("3500", .042)]
    for p_ in ps:
        p_.node = "mast"
    leaning(m, ps, pose)


GROUPS = (weight, covers, frame, cab, mast, forks, wheels, inside, rest)


def make(m, pose):
    only = pose.get("only")
    for g in GROUPS:
        if only and g.__name__ not in str(only).split("+"):
            continue
        n, k = len(m.parts), len(m.lamps)
        g(m, pose)
        taller(m, g, n, k)


def taller(m, g, n=0, k=0):
    """The guard and what hangs on it, drawn a little too tall: put right from its foot on up, evenly."""
    if g in (frame, cab, rest):
        for p in m.parts[n:]:
            if p.node == "body":
                p.V = p.V + np.stack([0 * p.V[:, 0], 0 * p.V[:, 0], TALL * np.maximum(p.V[:, 2] - 1.262, 0)], 1)
        m.lamps[k:] = [replace(q, at=(q.at[0], q.at[1], q.at[2] + TALL * max(q.at[2] - 1.262, 0))) for q in m.lamps[k:]]


def size(pose) -> Size:
    up = float(pose.get("lift", 0)) * LIFT / 2
    return Size(REAR, FACE + 1.20, 1.45, max(2.43, TOPZ + up))


LOOK = MachineType("forklift_diesel", "Diesel forklift, 3.5 t, closed cab", make, size, "RAL 5021", (("lift", 0.0), ("tilt", 0.0)))
