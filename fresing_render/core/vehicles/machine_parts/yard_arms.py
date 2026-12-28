"""The single arm of small loaders that bend in the middle (task 0891f, round 2): one arm in the middle between the front wheels, the bucket's cylinder on top of it
over an upright rocker near its front, one lifting cylinder below. ``yard`` = two plates, the cylinder between them; ``tele`` = a box with a second one that slides out
of it, the cylinder over it. Forms after photographs, sizes after makers' tables (``tasks/0891/REF-yard-loader.md``).

All places are shares of ``L``, from the arm's pin on the front frame to the bucket's pin, drawn lying along x. The rocker's numbers (``M`` … ``C``) were searched for
(100,000 tries): over the arm's whole way and the bucket's no link comes into line with its lever."""
from __future__ import annotations

from ..kit import Model, cross, prism, solid
from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, pick, rounded, tube
from ._kit import SIDE, Arm, Move, Node, Number, Put, Ram, Rig, Shape, angle_xz, back_of, hooks_at, hose, linked, math, np, plate, rbox

M, RJ, RH, OFF = (.792, .037), .317, .333, -14.0                      # the rocker's pin on the arm, its two levers, the angle from the link's to the cylinder's
ER, EA, BAR = .105, 61.0, .434                                        # the ear on the bucket from its pin (length, angle), the link
C = (-.045, .125)                                                     # the cylinder's pin on the front frame
FOOT = (-.085, -.250)                                                 # the lifting cylinder's pin there
PUSH, DROP = {False: .62, True: .50}, {False: .045, True: .088}       # where along the arm it pushes and how far under the line of the pins (True: the arm that slides out)
LOW, HIGH, DUMP, BACK = -56.0, {False: 54.0, True: 48.0}, -38.0, 28.0
SPLIT = .665                                                          # the box ends here, the inner one's nose comes out


def pin(v) -> tuple:
    """(x, z) of the bucket's pin as it drives, metres from there to the tool's x = 0."""
    k = max(.57, min(1.0, v.tyre_r / .75))
    out = .37 * k + back_of(v)
    return v.face - out, .30 * k + .05, out


def reach(v) -> tuple:
    """(length, its lowest angle, how it drives), the angles in degrees."""
    x, _y, z = v.arm
    px, pz, _o = pin(v)
    L = math.hypot(px - x, z - pz)
    return L, -min(-LOW, math.degrees(math.asin(min(.99, (z - max(.16, .33 * v.tyre_r)) / L)))), max(LOW, -math.degrees(math.asin((z - pz) / L)))


def slides(v) -> float:
    return round(min(float(dict(v.n).get("out", 0.0)), .33 * reach(v)[0]), 2)


def work(tele):
    def do(v):
        z, L = v.arm[2], reach(v)[0] + (slides(v) if tele else 0)
        most, least = math.floor((z + L * math.sin(math.radians(HIGH[tele]))) * 20) / 20, z + .5
        if v.height is None:
            return {"height": most}, []
        bad = [] if least <= v.height <= most + .005 else [(f"This arm lifts the bucket's pin to between {least:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
        return {"height": min(most, max(least, v.height))}, bad
    return do


def places(L) -> dict:
    """The rocker's places on the arm as it is drawn (arm and bucket level): {"m", "j" the link's pin, "h" the cylinder's, "ear"}."""
    m, a = np.array(M) * L, math.radians(EA)
    ear = np.array([L + ER * L * math.cos(a), ER * L * math.sin(a)])
    d = ear - m
    D = float(np.hypot(*d))
    q = math.atan2(d[1], d[0]) + math.acos((RJ ** 2 * L * L + D * D - BAR ** 2 * L * L) / (2 * RJ * L * D))
    at = lambda r, w: m + r * L * np.array([math.cos(w), math.sin(w)])      # noqa: E731
    return {"m": m, "j": at(RJ, q), "h": at(RH, q + math.radians(OFF)), "ear": ear}


def rig(tele):
    def make(v, base) -> Rig:
        (x, _y, z), (L, down, rest), (_px, _pz, out) = v.arm, reach(v), pin(v)
        s, w, way = L / 1.5, v.arm_wide / 2, slides(v) if tele else 0.0
        P = lambda q, y=0.0: (round(x + float(q[0]), 5), y, round(z + float(q[1]), 5))      # noqa: E731    a place on the arm
        G = places(L)
        m, j, h, ear, tip = P(G["m"]), P(G["j"]), P(G["h"]), P(G["ear"]), P((L, 0))
        last = "inner" if tele else "arms"
        nodes = [Node("arms", "Lifting arm", base, (x, 0.0, z), "y", lambda p, at: p["raise"])]
        if tele:
            nodes.append(Node("inner", "Arm that slides out", "arms", P((SPLIT * L, 0)), "slide", lambda p, at: p["extend"], (1.0, 0.0, 0.0)))
        nodes.append(Node("bucket", "Tool", last, tip, "y", lambda p, at: p["tip"] - p["raise"]))
        nodes.append(Node("rocker", "Rocker", last, m, "y", lambda p, at: linked(m, j, at("bucket", ear, last), BAR * L, 1)))
        nodes.append(Node("bar", "Link", "rocker", j, "y", lambda p, at: angle_xz(at("bucket", ear, "rocker") - np.array(j))))
        R4 = lambda *q: tuple(round(float(a), 4) for a in q)          # noqa: E731
        lift = DROP[tele] * L
        r, clear = (.030 if tele else .036) * s, w - (.018 + .018 * s if tele else .0075 * s)      # half the room between the arm's cheeks
        wide = min(.062 * s, clear - .70 * r - .008)
        #                        # the lifting cylinder's pin this far under the line of the pins
        puts = [Put("tele_box" if tele else "yard_plates", {"long": round(L, 4), "wide": round(w, 4), "drop": round(lift, 4)}, "arms", (x, 0.0, z), "arm"),
                Put("yard_rocker", {"sizes": R4(*(G["j"] - G["m"]), *(G["h"] - G["m"])), "wide": round(wide, 4), "r": round(r, 4)}, "rocker", m, "arm"),
                Put("yard_bar", {"long": round(BAR * L, 4), "wide": round(wide, 4), "r": round(.94 * r, 4)}, "bar", j, "arm"),
                Put("yard_ears", {"sizes": R4(G["ear"][0] - L, G["ear"][1]), "wide": round(clear, 4), "r": round(r, 4), "long": round(out - back_of(v), 4), "bend": round(hooks_at(v)[0] + .05, 3), "high": round(hooks_at(v)[2] + .06 - .12, 3)}, "bucket", tip, "arm")]
        if tele:
            puts.append(Put("tele_nose", {"long": round(L, 4), "wide": round(w, 4), "drop": round(way, 4)}, "inner", (x, 0.0, z), "arm"))
        rams = [Ram("raise", "Lifting cylinder", (base, P((FOOT[0] * L, FOOT[1] * L))), ("arms", P((PUSH[tele] * L, -lift))), r), Ram("tip", "Tipping cylinder", (base, P((C[0] * L, C[1] * L))), ("rocker", h), .86 * r)]
        yh = w + .014
        lines = [hose(f"arm_hose_{t}", f"Hose to the arm, {t}", base, (base, P((-.075 * L, .02 * L), q * (w * .55))), (-.4, 0, 1), ("arms", P((.20 * L, .01 * L - (.05 * L if tele else 0)), q * yh)), (-1, .15 * q, .4), .010, 1.12) for q, t in ((1, "left"), (-1, "right"))]
        moves = [Move("raise", "Arm at", round(down, 1), HIGH[tele], "°", .5, round(rest, 1)), Move("tip", "Bucket tipped back", DUMP, BACK, "°", 1.0, 28.0)]
        if tele:
            moves.insert(1, Move("extend", "Arm slid out", 0.0, way, "m", .05))
        return Rig(moves, nodes, puts, rams, lines, ("bucket", (tip[0] + out, 0.0, tip[2] - .12)), [(last, tip), ("rocker", h), ("rocker", j)])
    return make


RAISE, TIP = Move("raise", "Arm at", -60.0, 54.0, "°", .5, -40.0), Move("tip", "Bucket tipped back", DUMP, BACK, "°", 1.0, 28.0)


# ------------------------------------------------------------------------------------------------- its shapes
def cheek(L, f0=0.0, neck=True) -> tuple:
    """The outline of a plate from the arm's pin to the bucket's: deep at the back, bent down at the front."""
    P = [(-.055, -.055), (.05, -.066), (.60, -.070), (.80, -.052), (.90, -.050), (1.040, -.040), (1.040, .038), (.965, .050), (.855, .095), (.73, .098), (.60, .060), (.05, .062), (-.055, .055)]
    r = [.055, .10, .3, .3, .2, .040, .038, .08, .07, .08, .3, .1, .055]
    keep = [i for i, p in enumerate(P) if p[0] >= f0]
    return [(P[i][0] * L, P[i][1] * L) for i in keep], [r[i] * L for i in keep]


def eyes(L, w, s, x, r, t):
    out = []
    for q in BOTH:
        out += X.boss("ARM EYE", (x, q * w, 0), t + .010 * s, r) if X.near() else []
        out += X.pin("ARM PIN" if x == 0 else "BUCKET PIN", (x, q * w, 0), t + .018 * s, r * .48, q, 60) if X.near() else []
    return out


@drawn
def yard_plates(v):
    """Two plates with the cylinder, the rocker and the lifting cylinder's end between them; tubes and a floor plate hold them together where nothing moves."""
    L, w, LIFT = v.long, v.wide, PUSH[False]
    s, t = L / 1.5, .0075 * L / 1.5
    o, r = cheek(L)
    line = rounded(o, r, pick(9, 5, 1))
    out = []
    for q in BOTH:
        out.append(X.slab("LIFT ARM", "body", line, SIDE, q * w - t, q * w + t, pick(.005, 0, 0), seg=1))
        if X.near():                                                  # a strip along the lower edge: the plate is bent there
            out.append(X.slab("LIFT ARM", "body", [(.10 * L, -.0675 * L), (.56 * L, -.069 * L), (.56 * L, -.055 * L), (.10 * L, -.053 * L)], SIDE, *sorted((q * (w - .030 * s), q * (w - t * .5))), 0))
            out += few(X.pipe([(.16 * L, q * (w + t + .012), .020 * L), (.40 * L, q * (w + t + .012), .022 * L), (.66 * L, q * (w + t + .012), .050 * L)], .008, .10))
            out += few(*(rbox("PIPE CLIP", "blackpaint", (.030, .024, .034), (a * L, q * (w + t + .010), .021 * L), .004, 1) for a in (.24, .40)))
            out += X.boss("PIN EYE", (LIFT * L, q * (w - t), -v.drop), .012 * s, .046 * s)
            out += X.boss("ROCKER EYE", (M[0] * L, q * w, M[1] * L), t + .010 * s, .055 * s)
    out += eyes(L, w, s, 0, .062 * s, t) + eyes(L, w, s, L, .055 * s, t)
    n = pick(22, 10, 5)
    out += [tube("CYLINDER PIN", "castiron", [(LIFT * L, -w, -v.drop), (LIFT * L, w, -v.drop)], .022 * s, n), tube("ROCKER PIN", "castiron", [(M[0] * L, -w - .012 * s, M[1] * L), (M[0] * L, w + .012 * s, M[1] * L)], .024 * s, n),
            X.slab("LIFT ARM", "body", [(.17 * L, .048 * L), (.42 * L, .048 * L), (.42 * L, .056 * L), (.17 * L, .056 * L)], SIDE, -w, w, 0), tube("CROSS TUBE", "body", [(.915 * L, -w, -.012 * L), (.915 * L, w, -.012 * L)], .026 * s, n)]
    m = Model(X.flat(out))
    m.far = [plate("LIFT ARM", "body", [(-.05 * L, -.05 * L), (1.03 * L, -.04 * L), (.80 * L, .09 * L), (-.05 * L, .05 * L)], SIDE, -w, w, 0)]
    return m


def box_line(L) -> list:
    return [(-.050, -.050), (.03, -.054), (.16, -.066), (SPLIT - .02, -.066), (SPLIT, -.066), (SPLIT, .024), (.05, .034), (-.050, .050)]


@drawn
def tele_box(v):
    """The outer box: its pin at the back, a thick collar where the inner one comes out, ears below for the lifting cylinder."""
    L, w = v.long, v.wide
    s, LIFT = L / 1.5, PUSH[True]
    out = []
    o = np.array(box_line(L)) * L
    line = rounded(o, [.05 * L, .08 * L, .10 * L, 0, 0, 0, .05 * L, .048 * L], pick(8, 4, 1))
    a, b = -.056 * L, .014 * L                                        # the hollow the inner one slides in
    if X.near():
        out.append(solid("ARM BOX", "body", prism(cross(line), SIDE, -w, w) - prism(cross([(.22 * L, a), (2 * L, a), (2 * L, b), (.22 * L, b)]), SIDE, -w + .012, w - .012), 32))
    else:
        out.append(X.slab("ARM BOX", "body", line, SIDE, -w, w, 0))
    c = [(SPLIT - .045) * L, SPLIT * L]
    for z0, z1 in ((-.078 * L, -.064 * L), (.022 * L, .036 * L)):
        out.append(rbox("ARM COLLAR", "body", (c[1] - c[0], 2 * w + .036, z1 - z0), (sum(c) / 2, 0, (z0 + z1) / 2), 0, 0))
    for q in BOTH:
        out.append(rbox("ARM COLLAR", "body", (c[1] - c[0], .018, .114 * L), (sum(c) / 2, q * (w + .009), -.021 * L), 0, 0))
        if X.near():
            out += few(*[X.screw((c[0] + .022 * L, q * (w + .018), z * L), (0, q, 0), .014 * s, "zinc", washer=False) for z in (-.058, -.021, .016)])
            out += few(X.pipe([(.16 * L, q * (w + .013), -.012 * L), (.36 * L, q * (w + .013), -.016 * L), (.58 * L, q * (w + .013), -.016 * L)], .009, .10), X.pipe([(.16 * L, q * (w + .013), -.029 * L), (.36 * L, q * (w + .013), -.033 * L), (.58 * L, q * (w + .013), -.033 * L)], .009, .10))
            out += few(*(rbox("PIPE CLIP", "blackpaint", (.034, .026, .060), (e * L, q * (w + .011), -.024 * L), .004, 1) for e in (.24, .42, .56)))
        o = rounded([((LIFT - .060) * L, -.060 * L), ((LIFT - .028) * L, -v.drop - .021 * L), ((LIFT + .028) * L, -v.drop - .021 * L), ((LIFT + .045) * L, -.060 * L)], [0, .020 * L, .020 * L, 0], pick(6, 2, 1))
        out.append(X.slab("CYLINDER EAR", "body", o, SIDE, *sorted((q * .042 * s, q * .056 * s)), 0))
    out += eyes(L, w, s, 0, .062 * s, 0)
    out.append(tube("CYLINDER PIN", "castiron", [(LIFT * L, -.064 * s, -v.drop), (LIFT * L, .064 * s, -v.drop)], .021 * s, pick(20, 9, 5)))
    m = Model(X.flat(out))
    m.far = [plate("ARM BOX", "body", [(-.05 * L, -.06 * L), (.12 * L, -.065 * L), (SPLIT * L, -.065 * L), (SPLIT * L, .03 * L), (-.05 * L, .05 * L)], SIDE, -w, w, 0)]
    return m


@drawn
def tele_nose(v):
    """What slides out: a box in the box, on its front end two cheeks bent down to the bucket's pin with the rocker between them. ``drop`` = how far it comes out."""
    L, w = v.long, v.wide
    s, t = L / 1.5, .009 * L / 1.5
    x0 = SPLIT * L - v.drop - .16 * L
    x0 = max(x0, .24 * L)
    wi = w - .018
    xb = (SPLIT + .035) * L                                           # up to here it is a closed box
    out = [rbox("INNER BOX", "alu_paint", (xb - x0, 2 * wi, .062 * L), ((x0 + xb) / 2, 0, -.022 * L), .008 if K.close() else 0, pick(2, 0, 0))]
    P = [(SPLIT + .010, -.050), (.80, -.052), (.90, -.050), (1.040, -.040), (1.040, .038), (.965, .050), (.855, .095), (.745, .095), (SPLIT + .035, .008), (SPLIT + .010, .008)]
    line = rounded(np.array(P) * L, np.array([.004, .2, .2, .040, .038, .08, .07, .07, .05, .004]) * L, pick(9, 5, 1))
    for q in BOTH:
        out.append(X.slab("ARM NOSE", "body", line, SIDE, q * (wi - t) - t, q * (wi - t) + t, pick(.005, 0, 0), seg=1))
        if X.near():
            out += X.boss("ROCKER EYE", (M[0] * L, q * (wi - t), M[1] * L), t + .009 * s, .052 * s)
    out += eyes(L, wi - t, s, L, .055 * s, t)
    n = pick(22, 10, 5)
    out += [tube("ROCKER PIN", "castiron", [(M[0] * L, -wi - .010 * s, M[1] * L), (M[0] * L, wi + .010 * s, M[1] * L)], .024 * s, n), tube("CROSS TUBE", "body", [(.915 * L, -wi, -.012 * L), (.915 * L, wi, -.012 * L)], .026 * s, n)]
    m = Model(X.flat(out))
    m.far = [plate("ARM NOSE", "body", [(SPLIT * L, -.05 * L), (1.03 * L, -.04 * L), (1.03 * L, .04 * L), (.80 * L, .09 * L), (SPLIT * L, 0)], SIDE, -wi, wi, 0)]
    return m


@drawn
def yard_rocker(v):
    """Two flat levers side by side from the pin at 0 up to the link's pin and the cylinder's."""
    r, (jx, jz, hx, hz), w = v.r, v.sizes, v.wide
    n, u = pick(8, 4, 1), np.array([jx, jz]) / math.hypot(jx, jz)
    c = np.array([u[1], -u[0]])                                       # to the front
    J, H = np.array([jx, jz]), np.array([hx, hz])
    if (H - J) @ c < 0:
        c = -c
    o = K._ccw(np.array([-c * 1.35 * r - u * 1.2 * r, c * 1.35 * r - u * 1.2 * r, H + c * 1.25 * r - u * .6 * r, H + c * 1.1 * r + u * 1.25 * r, J - c * 1.1 * r + u * 1.25 * r, J - c * 1.25 * r - u * .6 * r]))
    line = rounded(o, 1.15 * r, n)
    t = .30 * r
    out = [X.slab("ROCKER", "greypaint", line, SIDE, *sorted((q * w, q * (w - 2 * t))), pick(.004, 0, 0), seg=1) for q in BOTH]
    out.append(X.turned("ROCKER", "greypaint", [(.72 * r, -w), (1.25 * r, -w), (1.25 * r, w), (.72 * r, w)], pick(24, 10, 5)))
    for x, z in (J, H):
        out += X.pin("ROCKER PIN", (x, 0, z), w + .30 * r, .52 * r, 1, 90) if X.near() else [tube("ROCKER PIN", "castiron", [(x, -w, z), (x, w, z)], .5 * r, 5)]
    return Model(X.flat(out))


@drawn
def yard_bar(v):
    """The link from the rocker to the bucket, two flat bars outside the levers' ends."""
    L, r, w = v.long, v.r, v.wide
    line = rounded([(-1.2 * r, -1.2 * r), (L + 1.2 * r, -1.2 * r), (L + 1.2 * r, 1.2 * r), (-1.2 * r, 1.2 * r)], 1.15 * r, pick(8, 4, 1))
    out = [X.slab("LINK", "greypaint", line, SIDE, *sorted((q * (w + .10 * r), q * (w + .70 * r))), pick(.004, 0, 0), seg=1) for q in BOTH]
    return Model(X.flat(out))


@drawn
def yard_ears(v):
    """On the tool's side: a plate each side inside the arm's cheeks, a pair in the middle for the link, the cross plate they stand on."""
    r, (x, z), w = v.r, v.sizes, v.wide
    n, xe, out = pick(7, 3, 1), v.long - .02, []
    wo = w - .26 * r - .006                                                     # between the cheeks
    for y, up in ((wo, 0), (-wo, 0), (.66 * r, 1), (-.66 * r, 1)):
        o = [(-1.2 * r, -1.2 * r), (xe, -2.2 * r), (xe, z + .6 * r), (x + 1.1 * r, z + 1.1 * r), (x - 1.1 * r, z + 1.1 * r)] if up else [(-1.45 * r, -1.45 * r), (xe, -2.2 * r), (xe, 2.8 * r), (-1.45 * r, 1.45 * r)]
        out.append(X.slab("BUCKET EAR", "greypaint", rounded(o, [1.15 * r, .01, .01, 1.05 * r, 1.05 * r] if up else [1.4 * r, .01, .01, 1.4 * r], n), SIDE, y - .26 * r, y + .26 * r, 0))
    out += X.pin("BUCKET PIN", (x, 0, z), 2.75 * r, .50 * r, 1, 120) if X.near() else []
    out.append(rbox("EAR PLATE", "greypaint", (.028, 2 * max(w + .04, v.bend), v.high + r + .06), (v.long - .014, 0, (v.high - r - .06 - .04) / 2), pick(.004, 0, 0), pick(1, 0, 0)))
    return Model(X.flat(out))


def arm(i, label, tele, weight):
    return Arm(i, label, None, weight=weight, asks=("arm", "arm_wide", "face", "tyre_r", "lifts", "n"), work=work(tele), rig=rig(tele), moves=(RAISE, *((Move("extend", "Arm slid out", 0.0, 2.0, "m", .05),) if tele else ()), TIP), head="coupler", gives=("scoops",),
               stands={"half": {"raise": .5, **({"extend": .3} if tele else {})}, "up": {"raise": 1.0, **({"extend": 1.0} if tele else {})}, "out": {"raise": .8, "tip": (-30.0,), **({"extend": 1.0} if tele else {})}}, fields=(Number("height", "Bucket's pin up to", 1.2, 6.5, .05),))


SIZES_ = ("long", "wide", "drop")
MODULES = (arm("yard", "One arm in the middle", False, 5), arm("tele", "One arm that slides out", True, 3), Shape("yard_plates", "Lifting arm", yard_plates, asks=SIZES_), Shape("tele_box", "Lifting arm, outer", tele_box, asks=SIZES_), Shape("tele_nose", "Lifting arm, inner", tele_nose, asks=SIZES_),
           Shape("yard_rocker", "Rocker", yard_rocker, asks=("sizes", "wide", "r")), Shape("yard_bar", "Link", yard_bar, asks=("long", "wide", "r")), Shape("yard_ears", "Bucket ears", yard_ears, asks=("sizes", "wide", "r", "long", "bend", "high")))
