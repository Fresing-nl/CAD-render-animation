"""Excavators' tools for road, pipe and cable work (task 0908e): broom, kerb clamp, vacuum lifters for slabs and pipes, claws for manhole rings, C-hook for
pipes, grab for pipes and poles, cable plough. How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import (BOTH, FACE, FRONT, SIDE, T, TOP, TURN, WEAR, Bench, Field, Line, Move, Node, Number, Option, Ram, Rig, bent, between, boxed, by, cheeks, dig_scale, fed, frame, front, hanger, hanging, math, mid, motor, np, nut,       # noqa: F401
                   pieces, pinned, plain, plate, plus, put, rbox, revolve, rounded, sheet, spin, tube, turner, turning, wide)
from ._dig import HIGH, OUT_FRONT
from .forest import arc, claw

BROOM = ((3, 1.00), (8, 1.40), (14, 1.60), (22, 1.90), (33, 2.00))
BRUSH = spin("Brush turned", "brush_on")
KERB = (1.00, .20, .30)                                                # a kerb stone: long, wide, high
SLAB = (1.20, .80, .16)


# --------------------------------------------------------------------------------------------- broom
def broom(v):
    s = dig_scale(v)
    r = round(by(v, (3, .52), (8, .60), (22, .75)) / 2, 3)
    return wide(v, *BROOM), r, round(.16 * s + r + .07, 3), s


def d_broomhood(v):
    """The hood over the brush, its bearings, the pipe with nozzles in front. 0 = the head plate's front; the brush's axis at ``x``."""
    b, (W, r, x, s) = Bench(v), v.sizes
    q, h = r + .045, W / 2
    frame(b, s, .20 * s, .12 * s, .24, "body")
    P = arc((x, 0), q, 272, 86, v.pick(18, 10, 5))
    b.add(plate("BROOM HOOD", "body", sheet(P, -.007), SIDE, -h - .02, h + .02, 0), rbox("HOOD BEAM", "body", (.08 * s, W * .84, .16 * s), (x - q - .025 * s, 0, 0), .010 * s, 1))
    e = np.concatenate([arc((x, 0), q + .012, 262, 98, v.pick(18, 10, 5)), [(x - .02, .10 * r), (x + .10, .06), (x + .10, -.06), (x - .02, -.10 * r)]])
    cheeks(b, "BROOM CHEEK", "body", e, h + .032, .022, .002)
    motor(b, (x, h + .032, 0), .070 * s + .012, .16 * s + .03)
    b.add(tube("BRUSH BEARING", "castiron", [(x, -h - .032, 0), (x, -h - .085, 0)], .055, v.pick(20, 12, 5)))
    if v.near:
        b.add(tube("WATER PIPE", "galv", [(x + .02, -h, q + .035), (x + .02, h, q + .035)], .014, v.pick(10, 7, 4)), *(tube("NOZZLE", "steel", [(x + .025, y, q + .035), (x + .065, y, q + .025)], .010, 6) for y in np.linspace(-h + .12, h - .12, max(3, round(W / .35)))),
              *(rbox("PIPE HOLDER", "castiron", (.03, .02, .06), (x + .01, y, q + .012), .003, 0) for y in (-h * .75, h * .75)))
        b.add(*(plate("HOOD RIB", "body", np.concatenate([arc((x, 0), q + .035, 240, 120, 9), arc((x, 0), q + .005, 120, 240, 9)]), SIDE, y - .006, y + .006, 0) for y in (-h * .45, h * .45)))
        b.add(plate("SPLASH FLAP", "rubber", [(x + .015, -q - .003), (x + .17, -q - .012), (x + .17, -q - .004), (x + .015, -q + .005)], SIDE, -h, h, 0))
    b.boxes.append(((1.5 * r, W, 2 * q), (x - .25 * r, 0, 0)))
    return b.done()


def r_broom(v, base, at):
    W, r, x, s = broom(v)
    P = front(at, s, x)
    return Rig([BRUSH], [turning("broom_brush", "Brush", base, P, move="brush_on")], [plain(s, base, at), put("pipes", "broomhood", (W, r, x, s), base, front(at, s)), put("road", "brush", (s, W, r), "broom_brush", P)])


# --------------------------------------------------------------------------------------------- what hangs on its hook: kerb clamp, claws, C-hook, vacuum plate
def d_shacklebar(v):
    """A swivel and a shackle under the turning ring; 0 = the ring, ``h`` down to the eye it holds."""
    b, (s, h) = Bench(v), v.sizes
    b.add(revolve("SWIVEL", "castiron", [(0, -h * .62), (.045 * s, -h * .60), (.060 * s, -h * .50), (.060 * s, -.062 * s), (0, -.062 * s)], v.pick(24, 14, 6), "z"))
    b.add(tube("SHACKLE", "steel", [(0, -.040 * s, -h * .98), (0, -.045 * s, -h * .66), (0, -.02 * s, -h * .44), (0, .02 * s, -h * .44), (0, .045 * s, -h * .66), (0, .040 * s, -h * .98)], .013 * s + .002, v.pick(10, 7, 4)), tube("SHACKLE PIN", "castiron", [(0, -.065 * s, -h), (0, .065 * s, -h)], .014 * s + .002, v.pick(10, 7, 4)))
    return b.done()


def under(v, base, at, drop=.20, h=.20):
    """A hanger with a swivel: (scale, its nodes, its puts, the eye's middle)."""
    s, H, N, Q = hanger(v, base, at, drop * dig_scale(v))
    R0 = plus(H, 0, 0, -drop * s)
    return s, N, [*Q, put("pipes", "shacklebar", (s, h * s), "tool_ring", R0)], plus(R0, 0, 0, -h * s)


def d_kerbhead(v):
    """The eye and the bar the scissors hang on, 0 = the shackle's pin; the scissors' pin ``z`` under it."""
    b, (z, k) = Bench(v), v.sizes
    b.add(*(plate("CLAMP HANGER", "yellow_hose", rounded([(-.035, .035), (.035, .035), (.05, -z - .04), (-.05, -z - .04)], .03, v.pick(5, 3, 1)), SIDE, *sorted((q * .012, q * .022)), 0) for q in BOTH), tube("SCISSORS PIN", "steel", [(-.15 * k - .03, 0, -z), (.15 * k + .03, 0, -z)], .016, v.pick(12, 8, 5)))
    b.add(rbox("CLAMP SPACER", "yellow_hose", (.16 * k, .05, .05), (0, 0, -z + .001), .006, 1))
    return b.done()


def d_kerbarm(v):
    """One of the scissors' arms, to the left below its pin (0) and up to the right to where the pull is; ``x`` = its place along the pin."""
    b, (k, H, g, x) = Bench(v), v.sizes
    P = [(-.16 * k, .10 * k), (0, 0), (g * .8, -H * .30), (g, -H * .62), (g, -H)]
    w = [.020, .034, .030, .026, .024]
    b.add(*(plate("CLAMP ARM", "yellow_hose", claw(P, np.array(w)), FRONT, e * x - .008, e * x + .008, .002 if v.near else 0) for e in BOTH), tube("PULL PIN", "steel", [(-x - .02, -.16 * k, .10 * k), (x + .02, -.16 * k, .10 * k)], .012, v.pick(10, 7, 4)), tube("PAD PIN", "steel", [(-x - .03, g, -H), (x + .03, g, -H)], .013, v.pick(10, 7, 4)))
    if v.near:
        b.add(rbox("ARM BRIDGE", "yellow_hose", (2 * x, .012, .05), (0, g * .93, -H * .55), .002, 1))
    return b.done()


def d_kerbpad(v):
    """What it grips with, 0 = its pin; the rubber faces the stone (-y)."""
    b, (L, h) = Bench(v), v.sizes
    b.add(rbox("CLAMP JAW", "yellow_hose", (L, .012, h), (0, -.018, -.02), .003, 1), rbox("JAW RUBBER", "rubber", (L * .96, .016, h * .92), (0, -.032, -.02), .004, 1), *(rbox("JAW LUG", "yellow_hose", (.012, .035, .06), (e * L * .30, -.002, 0), .003, 1) for e in BOTH))
    return b.done()


def d_stone(v):
    """What it carries, its top's middle at 0."""
    b, (L, w, h) = Bench(v), v.sizes
    b.add(rbox("CONCRETE STONE", "concrete", (L, w, h), (0, 0, -h / 2), .012, 2 if v.near else 1))
    return b.done()


def r_kerb(v, base, at):
    s, N, Q, E = under(v, base, at)
    k = by(v, (3, .8), (8, 1.0), (22, 1.2))
    stone = {"kerb": KERB, "slab": SLAB}.get(v.piece)
    g0 = (stone[1] if stone else .12) / 2 + .041                       # its pads' pins from the middle, closed
    H, z = .52 * k, .20 * k
    C = plus(E, 0, 0, -z)
    span = math.hypot(g0, H)

    def ang(p):                                                       # the arms' angle that brings the pads ``wide`` further apart
        return math.degrees(math.asin(min(.98, (g0 + p["open"] / 2) / span)) - math.asin(g0 / span))
    N += [Node("clamp_left", "Clamp's left arm", "tool_ring", C, "x", lambda p, _a: ang(p)), Node("clamp_right", "Clamp's right arm", "tool_ring", C, "x", lambda p, _a: -ang(p))]
    Q.append(put("pipes", "kerbhead", (z, k), "tool_ring", E))
    for q, side in ((1, "left"), (-1, "right")):
        P = plus(C, 0, q * g0, -H)
        N.append(Node(f"pad_{side}", f"Clamp's {side} jaw", f"clamp_{side}", P, "x", lambda p, _a, q=q: -q * ang(p)))
        Q += [put("pipes", "kerbarm", (k, H, g0, (.13 if q > 0 else .10) * k), f"clamp_{side}", C, q), put("pipes", "kerbpad", (.40 * k, .14), f"pad_{side}", P, q)]
    if stone:
        Q.append(put("pipes", "stone", stone, "tool_ring", plus(C, 0, 0, -H + .05)))
    pull = [Line(f"clamp_chain_{side}", "Clamp's chain", "tool_ring", lambda a, _p, q=q, side=side: [plus(E, q * .06 * k, 0, -.03), tuple(a(f"clamp_{side}", plus(C, q * (.13 if q > 0 else .10) * k, -q * .16 * k, .10 * k), "tool_ring"))], "rope", {"r": .006}, False) for q, side in ((1, "left"), (-1, "right"))]
    return Rig([TURN, Move("open", "Jaws opened", 0.0, .30, "m", .01, 0.0)], N, Q, [], pull)


def d_beamhead(v):
    """The eye of a lifting frame: 0 = the shackle's pin, a plate down to ``z``."""
    b, (z, w) = Bench(v), v.sizes
    b.add(plate("LIFTING EYE", "yellow_hose", rounded([(-.05, .045), (.05, .045), (w, -z), (-w, -z)], .035, v.pick(6, 3, 1)), SIDE, -.012, .012, .002 if v.near else 0))
    return b.done()


def d_vacbox(v):
    """The blower's box over a plate with its seal, a hose down: 0 = the shackle's pin."""
    b, (k, L, W, H) = Bench(v), v.sizes
    z = .16
    b.add(rbox("VACUUM BOX", "yellow_hose", (.60 * k, .40 * k, .36 * k), (0, 0, -z - .18 * k), .03, 2), rbox("VACUUM POST", "steel", (.07, .07, H), (0, 0, -z - .36 * k - H / 2), .008, 1))
    low = -z - .36 * k - H
    b.add(rbox("VACUUM PLATE", "body", (L, W, .022), (0, 0, low - .011), .004, 1), *(rbox("PLATE BEAM", "body", (L * .92, .05, .06), (0, y, low + .03), .006, 1) for y in (-W * .28, W * .28)), rbox("PLATE BEAM", "body", (.07, W * .80, .07), (0, 0, low + .035), .006, 1))
    b.add(rbox("PLATE SEAL", "rubber", (L * .97, W * .96, .030), (0, 0, low - .036), .010, 1))
    if v.near:
        b.add(tube("VACUUM HOSE", "black", [(.22 * k, .12 * k, -z - .35 * k), (.24 * k, .14 * k, -z - .50 * k), (L * .34, W * .10, low + .14), (L * .34, W * .06, low + .01)], .026, v.pick(12, 8, 4), spline=v.pick(6, 3, 0)))
        b.add(rbox("BOX COVER", "black", (.42 * k, .006, .24 * k), (0, .203 * k, -z - .18 * k), .003, 1), tube("VACUUM GAUGE", "chrome", [(.303 * k, .08 * k, -z - .10 * k), (.303 * k + .02, .08 * k, -z - .10 * k)], .035, v.pick(20, 12, 5)), tube("PLATE HANDLE", "black", [(-L * .44, -W * .20, low - .010), (-L * .44, -W * .20, low + .16), (-L * .44, W * .20, low + .16), (-L * .44, W * .20, low - .010)], .013, v.pick(10, 7, 4)))
        b.add(*(rbox("LIFTING BAR", "steel", (.03, .012, .20), (e * .04, 0, -z + .04), .004, 1) for e in BOTH))
    b.boxes.append(((.6 * k, .4 * k, .36 * k), (0, 0, -z - .18 * k)))
    return b.done()


def r_vacuum(v, base, at):
    s, N, Q, E = under(v, base, at)
    k = by(v, (2, .8), (8, 1.0), (22, 1.25))
    L, W, H = .90 * k, .60 * k, .22 * k
    Q += [put("pipes", "beamhead", (.17, .10), "tool_ring", E), put("pipes", "vacbox", (k, L, W, H), "tool_ring", E)]
    if v.piece != "none":
        Q.append(put("pipes", "stone", SLAB if v.piece == "slab" else KERB, "tool_ring", plus(E, 0, 0, -.16 - .36 * k - H - .022 - .030)))
    return Rig([TURN], N, Q)


def d_ringclaw(v):
    """One of three claws, its chain up to the ring (0 = the shackle's pin), at ``a`` round; ``D`` = the ring it holds, ``z`` = its top edge."""
    b, (D, z, t) = Bench(v), v.sizes
    r = D / 2
    for i in range(3):
        a = math.radians(90 + 120 * i)
        M = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])
        o = rounded([(r - t - .075, -z - .14), (r - t - .045, -z - .15), (r - t - .025, -z + .010), (r + .005, -z + .010), (r + .005, -z - .12), (r + .035, -z - .11), (r + .045, -z + .045), (r - t * .4, -z + .10), (r - t - .06, -z + .05)], .012, v.pick(4, 2, 1))
        top = (r - t * .4, 0, -z + .075)
        n = v.pick(18, 12, 0)
        parts = [plate("RING CLAW", "yellow_hose", o, SIDE, -.028, .028, .003 if v.near else 0)]
        P0, P1 = np.array((.03, 0, -.02)), np.array(top)
        if n:                                                         # links, every second one turned a quarter
            u = (P1 - P0) / np.linalg.norm(P1 - P0)
            e = np.cross(u, (0, 1.0, 0))
            for j in range(n):
                c = P0 + (P1 - P0) * (j + .5) / n
                h, q = np.linalg.norm(P1 - P0) / n * .72, np.array((0, 1.0, 0)) if j % 2 else e
                parts.append(tube("CHAIN LINK", "steel", [c - u * h + q * .008, c - u * h * .6 + q * .017, c + u * h * .6 + q * .017, c + u * h + q * .008, c + u * h - q * .008, c + u * h * .6 - q * .017, c - u * h * .6 - q * .017, c - u * h - q * .008], .0065, 4, closed=True))
        else:
            parts.append(tube("CHAIN LINK", "steel", [P0, P1], .012, 3))
        b.add(*(p.moved(M) for p in parts))
    b.add(tube("LIFTING RING", "steel", [(0, .0, .015), (.0, .035, -.01), (0, .045, -.05), (0, .0, -.085), (0, -.045, -.05), (0, -.035, -.01)], .011, v.pick(8, 6, 4), closed=True))
    return b.done()


def d_manring(v):
    """A manhole ring of concrete, its upper edge's middle at 0."""
    b, (D, h, t) = Bench(v), v.sizes
    r = D / 2
    b.add(revolve("CONCRETE RING", "concrete", [(r - t, -h), (r, -h), (r, -.04), (r - t * .45, -.04), (r - t * .45, 0), (r - t, 0)], v.pick(56, 32, 12), "z", closed=True))
    return b.done()


def r_ringclamp(v, base, at):
    s, N, Q, E = under(v, base, at)
    D = v.ring or 1.20
    t = round(D * .10, 3)
    z = round(.62 * D, 3)
    Q.append(put("pipes", "ringclaw", (D, z, t), "tool_ring", E))
    if v.holds == "ring":
        Q.append(put("pipes", "manring", (D, .50, t), "tool_ring", plus(E, 0, 0, -z)))
    return Rig([TURN], N, Q)


def d_chook(v):
    """A big C that goes into a pipe's end: 0 = the shackle's pin; its lower beam lies along x, the pipe's middle under the eye."""
    b, (D, L, t) = Bench(v), v.sizes
    k = .06 + .05 * D
    top, low = -.22, -.22 - .16 - D / 2 - .02                          # over the pipe, inside against its crown
    x1 = L * .30
    P = [(-.10, top), (-x1 * .6, top), (-L / 2 - .14, top - .10), (-L / 2 - .14, low - .10), (-L / 2 + .02, low - k * .2), (x1 * .75, low)]
    b.add(plate("PIPE HOOK", "yellow_hose", claw([(x1 * .55, top), *P], np.array([.5, 1.0, 1.0, 1.0, 1.0, .85, .45]) * k), SIDE, -.045, .045, .006 if v.near else 0), plate("LIFTING EYE", "yellow_hose", rounded([(-.05, .045), (.05, .045), (.13, top), (-.13, top)], .03, v.pick(5, 3, 1)), SIDE, -.014, .014, 0))
    b.add(rbox("HOOK SADDLE", "rubber", (x1 * .75 + L * .40, .15, .02), ((x1 * .75 - L * .40) / 2, 0, low + k * .52 + .010), .004, 1))
    if v.near:
        b.add(tube("HOOK GRIP", "black", [(-L / 2 - .14 - k, .0, low + .12), (-L / 2 - .24 - k, 0, low + .10), (-L / 2 - .24 - k, 0, low - .08), (-L / 2 - .14 - k, 0, low - .08)], .013, v.pick(10, 7, 4)))
    b.boxes.append(((L * .8, .1, .1), (0, 0, low)))
    return b.done()


def d_conpipe(v):
    """A concrete pipe with its collar, lying along x; 0 = its middle."""
    b, (D, L, t) = Bench(v), v.sizes
    r = D / 2
    b.add(revolve("CONCRETE PIPE", "concrete", [(r - t, -L / 2), (r, -L / 2), (r, L / 2 - .20), (r + t * .75, L / 2 - .14), (r + t * .75, L / 2), (r + .012, L / 2), (r + .012, L / 2 - .09), (r - t, L / 2 - .09)], v.pick(48, 28, 12), "x", closed=True))
    return b.done()


def r_chook(v, base, at):
    s, N, Q, E = under(v, base, at)
    D = v.pipe or .60
    L, t = 1.60 if D < .55 else 2.0, round(.045 + .07 * D, 3)
    Q.append(put("pipes", "chook", (D, L, t), "tool_ring", E))
    if v.holds == "pipe":
        k = .06 + .05 * D
        Q.append(put("pipes", "conpipe", (D, L, t), "tool_ring", plus(E, 0, 0, -.40 - D / 2 + k * .52 + .020 - D / 2 + t)))
    return Rig([TURN], N, Q)


# --------------------------------------------------------------------------------------------- vacuum beam for pipes
def d_vacbeam(v):
    """A long beam with a motor and pump on it, two pads bent to the pipe under it; 0 = under the turning ring, the pads' faces at ``-H``."""
    b, (k, L, D, H) = Bench(v), v.sizes
    z = -.205 * k
    b.add(rbox("VACUUM BEAM", "body", (L * .92, .22 * k, .20 * k), (0, 0, z), .02 * k, 2), rbox("BEAM HEAD", "body", (.40 * k, .34 * k, .14 * k), (0, 0, z + .13 * k), .02 * k, 1))
    b.add(rbox("MOTOR BOX", "body", (.85 * k, .52 * k, .42 * k), (L * .25, 0, z + .295 * k), .05 * k, 2), tube("VACUUM TANK", "body", [(-L * .42, 0, z + .24 * k), (-L * .13, 0, z + .24 * k)], .15 * k, v.pick(26, 16, 6)), tube("MOTOR EXHAUST", "steel", [(L * .34, .15 * k, z + .50 * k), (L * .34, .15 * k, z + .64 * k), (L * .36, .15 * k, z + .68 * k)], .025 * k, v.pick(12, 8, 4)))
    r = D / 2 + .030
    a = math.degrees(min(1.05, .30 * k / r + .35))
    n = v.pick(14, 8, 4)
    for e in BOTH:
        x = e * L * .27
        o = np.concatenate([arc((0, -H - D / 2), r + .030, 90 - a, 90 + a, n), arc((0, -H - D / 2), r, 90 + a, 90 - a, n)])
        b.add(plate("VACUUM PAD", "body", o, FRONT, x - L * .20, x + L * .20, .004 if v.near else 0))
        o = np.concatenate([arc((0, -H - D / 2), r - .001, 90 - a * .94, 90 + a * .94, n), arc((0, -H - D / 2), D / 2, 90 + a * .94, 90 - a * .94, n)])
        b.add(plate("PAD SEAL", "rubber", o, FRONT, x - L * .195, x + L * .195, 0))
        b.add(*(rbox("PAD ARM", "body", (.10 * k, .12 * k, H + z - .10 * k - .05), (x + q * L * .12, 0, (-H + z - .10 * k) / 2 + .018), .008, 1) for q in BOTH))
        if v.near:
            b.add(tube("VACUUM HOSE", "black", [(x, .09 * k, z), (x, .24 * k, z - .06 * k), (x + .05, .22 * k, -H + .16), (x + .05, .10 * k, -H + .05)], .028 * k, v.pick(10, 7, 4), spline=v.pick(5, 3, 0)))
    if v.near:
        b.add(rbox("MOTOR GRILLE", "black", (.012, .36 * k, .26 * k), (L * .25 + .43 * k, 0, z + .32 * k), .004, 1), *(rbox("TANK STRAP", "steel", (.03 * k, .31 * k, .31 * k), (x * L, 0, z + .235 * k), .15 * k, 3) for x in (-.36, -.19)))
        b.add(*(rbox("BEAM LAMP", "red_hose", (.03, .16 * k, .10 * k), (q * (L * .46 + .012), 0, z), .004, 1) for q in BOTH))
    b.boxes += [((L * .9, .25 * k, .3 * k), (0, 0, z))]
    return b.done()


def d_steelpipe(v):
    """A steel pipe along x, its crown at 0."""
    b, (D, L, t) = Bench(v), v.sizes
    r = D / 2
    b.add(revolve("PIPE", "black", [(r - t, -L / 2), (r, -L / 2), (r, L / 2), (r - t, L / 2)], v.pick(48, 28, 12), "x", closed=True).moved(t=(0, 0, -r)))
    return b.done()


def r_vacpipe(v, base, at):
    s0 = dig_scale(v)
    s, H, N, Q = hanger(v, base, at, .20 * s0)
    k = by(v, (12, .85), (20, 1.0), (45, 1.25))
    L, h = round(3.87 * by(v, (12, .80), (20, 1.0), (45, 1.2)), 2), .57 * k
    R0 = plus(H, 0, 0, -.20 * s - .20 * s)
    Q += [put("digger_tools", "rotator", (s, .20 * s - .02 * s), "tool_ring", R0), put("pipes", "vacbeam", (k, L, v.pipe or .60, h), "tool_ring", R0)]
    if v.holds == "pipe":
        Q.append(put("pipes", "steelpipe", (v.pipe or .60, L * 1.55, .012), "tool_ring", plus(R0, 0, 0, -h)))
    return Rig([TURN], N, Q)


# --------------------------------------------------------------------------------------------- pipe and pole grab
def poles(v):
    """(its scale: 1 = up to 400 mm, between its pairs, the pins' scale)"""
    return by(v, (5, .75), (12, 1.0), (24, 1.7)), by(v, (5, 1.0), (12, 1.2), (24, 1.5)), dig_scale(v)


def d_polebeam(v):
    """The beam along y under the ring, two pairs of cheeks for the arms; 0 = the ring's middle."""
    b, (g, L, s) = Bench(v), v.sizes
    b.add(rbox("GRAB BEAM", "body", (.13 * g, L + .24 * g, .20 * g), (.085 * g, 0, 0), .015 * g, 2), revolve("BEAM RING", "castiron", [(0, 0), (.19 * s, 0), (.19 * s, .03 * g), (0, .03 * g)], v.pick(32, 18, 7), "x"))
    o = rounded([(.10 * g, -.21 * g), (.24 * g, -.22 * g), (.30 * g, -.14 * g), (.26 * g, 0), (.30 * g, .14 * g), (.24 * g, .22 * g), (.10 * g, .21 * g)], .04 * g, v.pick(5, 3, 1))
    for q in BOTH:
        for e in BOTH:
            y = q * L / 2 + e * .10 * g
            b.add(plate("GRAB CHEEK", "body", o, SIDE, y - .012 * g, y + .012 * g, .002 if v.near else 0))
        b.add(*(tube("GRAB PIN", "castiron", [(.23 * g, q * L / 2 - .13 * g, w * .145 * g), (.23 * g, q * L / 2 + .13 * g, w * .145 * g)], .032 * g, v.pick(18, 10, 5)) for w in BOTH))
    if v.near:
        b.add(*(tube("GRAB HOSE", "black", [(.05 * g, q * .16 * g, -.10 * g), (.04 * g, q * .24 * g, -.15 * g), (.09 * g, q * (L / 2 - .20 * g), -.14 * g), (.17 * g, q * (L / 2 - .11 * g), -.06 * g)], .013 * g, v.pick(8, 5, 3), spline=v.pick(4, 2, 0)) for q in BOTH))
        b.add(*(rbox("POLE REST", "rubber", (.03 * g, .15 * g, .14 * g), (.165 * g, q * L / 2, 0), .006 * g, 1) for q in BOTH))
    b.boxes.append(((.13 * g, L, .2 * g), (.085 * g, 0, 0)))
    return b.done()


def d_polearm(v):
    """A pair's arm on the +z side, 0 = its pin; ``y`` = to which side of the pair's middle it runs."""
    b, (g, y) = Bench(v), v.sizes
    n = v.pick(14, 8, 5)
    P = np.concatenate([[(-.03 * g, -.01 * g), (.03 * g, .10 * g)], arc((.24 * g, -.145 * g), .29 * g, 108, -46, n)])
    o = claw(P, np.concatenate([[.045 * g, .048 * g], np.linspace(.042, .012, n) * g]))
    b.add(*(plate("POLE ARM", "body", o, SIDE, (y + e * .030 - .010) * g, (y + e * .030 + .010) * g, .002 if v.near else 0) for e in BOTH), tube("ARM BOSS", "castiron", [(0, (y - .042) * g, 0), (0, (y + .042) * g, 0)], .048 * g, v.pick(18, 10, 5)))
    if v.near:
        b.add(*(tube("ARM BAR", "body", [(P[k][0], (y - .03) * g, P[k][1]), (P[k][0], (y + .03) * g, P[k][1])], .013 * g, v.pick(10, 6, 4)) for k in (4, n - 1)), plate("ARM PAD", "rubber", claw(np.concatenate([arc((.24 * g, -.145 * g), .243 * g, 60, 10, 6)]), np.full(6, .006 * g)), SIDE, (y - .04) * g, (y + .04) * g, 0))
    b.boxes.append(((.5 * g, .07 * g, .1 * g), (.25 * g, y * g, .12 * g)))
    return b.done()


def d_pole(v):
    """A pole or a pipe along y, 0 = its middle."""
    b, (r, L, wood) = Bench(v), v.sizes
    n = v.pick(32, 20, 8)
    b.add(revolve("POLE", "wood", [(0, -L * .42), (r, -L * .42), (r * .82, L * .58), (0, L * .58)], n) if wood else revolve("PIPE", "steel", [(r * .92, -L / 2), (r, -L / 2), (r, L / 2), (r * .92, L / 2)], n, closed=True))
    return b.done()


def r_polegrab(v, base, at):
    from ._kit import Put
    g, L, s = poles(v)
    P, x = turner(s, base, at, .27)
    C = plus(at, x, 0, mid(s))
    N, Q, rams = [Node("grab_ring", "Pipe grab, turning", base, C, "x", lambda p, _a: p["turn"])], [P, put("pipes", "polebeam", (g, L, s), "grab_ring", C)], []
    for i, y in ((1, .5), (2, -.5)):
        for q, t in ((1, "a"), (-1, "b")):
            A = plus(C, .23 * g, y * L, q * .145 * g)
            j = f"pole_{i}{t}"
            N.append(Node(j, f"Grab's arm {i}{t}", "grab_ring", A, "y", lambda p, _a, q=q: q * p["open"]))
            a = put("pipes", "polearm", (g, q * .045), j, A)
            Q.append(a if q > 0 else Put(a.shape, a.v, a.on, a.at, a.kind, (1, -1), (1.0, 0, 0, 0, -1.0, 0, 0, 0, -1.0)))
    if v.holds != "none":
        w = v.holds == "pole"
        Q.append(put("pipes", "pole", (round(.225 * g if not w else .16 * g, 3), 6.0 if w else 4.0, int(w)), "grab_ring", plus(C, .44 * g, 0, 0)))
    return Rig([TURN, Move("open", "Tool opened", 0.0, 55.0, "°", 1.0, 0.0)], N, Q, rams)


# --------------------------------------------------------------------------------------------- cable plough
def d_plough(v):
    """A deep thin blade the machine pulls towards itself (-z), behind it the shaft the cable runs down through. 0 = the head plate's front."""
    b, (s, L, wear) = Bench(v), v.sizes
    frame(b, s, .16 * s, .20 * s, .30, "body")
    o = rounded([(.02 * s, -.22 * s), (.30 * s, -.17 * s), (L * .55, -.14 * s), (L - .10 * s, -.24 * s), (L, -.42 * s), (L + .035 * s, -.40 * s), (L + .03 * s, .02 * s), (L * .60, .10 * s), (.24 * s, .20 * s), (.02 * s, .22 * s)], [.02 * s, .2 * s, .4 * s, .15 * s, .01 * s, .01 * s, .08 * s, .3 * s, .1 * s, .02 * s], v.pick(6, 3, 1))
    b.add(plate("PLOUGH BLADE", "body", o, SIDE, -.030 * s, .030 * s, .010 * s if v.near else 0), plate("PLOUGH SHARE", "steel", [(L - .12 * s, -.24 * s), (L - .01 * s, -.46 * s), (L + .045 * s, -.45 * s), (L + .045 * s, -.10 * s), (L - .02 * s, -.10 * s)], SIDE, -.045 * s, .045 * s, .004 if v.near else 0))
    if v.near:
        b.add(plate("PLOUGH EDGE", "steel", [(.34 * s, -.180 * s), (L * .55, -.155 * s), (L - .13 * s, -.245 * s), (L - .10 * s, -.215 * s), (L * .55, -.120 * s), (.34 * s, -.145 * s)], SIDE, -.038 * s, .038 * s, 0))
    z = .17 * s
    P = np.concatenate([[(.10 * s, z + .30 * s), (.30 * s, z + .13 * s), (L * .45, z)], [(L - .20 * s, z + .01 * s), (L - .06 * s, z + .10 * s), (L - .01 * s, z + .24 * s)]])
    w = .055 * s
    b.add(*(plate("CABLE SHAFT", "body", claw(P, np.full(len(P), w)), SIDE, *sorted((q * .042 * s, q * .052 * s)), 0) for q in BOTH), plate("CABLE SHAFT", "body", np.concatenate([P + [0, w], (P + [0, w - .012 * s])[::-1]]), SIDE, -.042 * s, .042 * s, 0))
    for x in np.linspace(.40 * s, L - .20 * s, 3):                    # what holds the shaft to the blade
        b.add(rbox("SHAFT BRACKET", "castiron", (.05 * s, .05 * s, .16 * s), (x, 0, .10 * s), .004, 1))
    b.add(*(tube("CABLE ROLLER", "steel", [(.09 * s + .03 * s * k, -.075 * s, z + (.375 - .19 * k) * s), (.09 * s + .03 * s * k, .075 * s, z + (.375 - .19 * k) * s)], .028 * s, v.pick(16, 10, 5)) for k in (0, 1)), *(plate("ROLLER CHEEK", "body", rounded([(.03 * s, z + .15 * s), (.20 * s, z + .10 * s), (.22 * s, z + .22 * s), (.12 * s, z + .43 * s), (.05 * s, z + .42 * s)], .03 * s, 3), SIDE, *sorted((q * .062 * s, q * .074 * s)), 0) for q in BOTH))
    b.boxes += [((L, .06 * s, .3 * s), (L / 2, 0, 0))]
    return b.done()


def d_cable(v):
    """The cable: from over its rollers down the shaft and out along the trench's floor."""
    b, (s, L, tail) = Bench(v), v.sizes
    z = .17 * s
    P = [(-.10 * s, 0, z + 1.0 * s), (.05 * s, 0, z + .48 * s), (.14 * s, 0, z + .27 * s), (.32 * s, 0, z + .115 * s), (L * .45, 0, z), (L - .20 * s, 0, z + .01 * s), (L - .06 * s, 0, z + .10 * s), (L - .01 * s, 0, z + .24 * s), (L, 0, z + .24 * s + tail)]
    b.add(tube("CABLE", "black", P, .020 * s, v.pick(12, 8, 4), spline=v.pick(6, 3, 0)))
    return b.done()


def plough_long(v):
    return by(v, (10, .95), (14, 1.10), (30, 1.35))


def r_plough(v, base, at):
    s, L = dig_scale(v), plough_long(v)
    Q = [plain(s, base, at), put("pipes", "plough", (s, L, v.wear), base, front(at, s))]
    if v.holds == "cable":
        Q.append(put("pipes", "cable", (s, L, .9), base, front(at, s)))
    return Rig([], [], Q)


S = dig_scale
HOLDS = {i: Field("holds", "Holds", (Option("none", "Nothing", 3), Option(i, label, 1))) for i, label in (("pipe", "A pipe"), ("ring", "A manhole ring"), ("cable", "The cable"))}
PIECE = Field("piece", "Holds", (Option("none", "Nothing", 3), Option("kerb", "A kerb stone", 2), Option("slab", "A concrete slab", 1)))
MODULES = (
    pieces("pipes", "Tools for road and pipe", {"broomhood": d_broomhood, "shacklebar": d_shacklebar, "kerbhead": d_kerbhead, "kerbarm": d_kerbarm, "kerbpad": d_kerbpad, "stone": d_stone, "beamhead": d_beamhead, "vacbox": d_vacbox, "ringclaw": d_ringclaw, "manring": d_manring,
                                               "chook": d_chook, "conpipe": d_conpipe, "vacbeam": d_vacbeam, "steelpipe": d_steelpipe, "polebeam": d_polebeam, "polearm": d_polearm, "pole": d_pole, "plough": d_plough, "cable": d_cable}),
    T("sweeper", "Broom", fed(r_broom), boxed(0, lambda v: broom(v)[2] + broom(v)[1] + .04, lambda v: broom(v)[0] / 2 + .05 + .20 * S(v), lambda v: -broom(v)[1] - .08, lambda v: broom(v)[1] + .10), moves=(BRUSH,), fields=(Number("wide", "Width it sweeps", .80, 2.60, .10),), fits=between(*BROOM, what="A broom"), takes=(2.5, 36.0),
      mass=lambda v: by(v, (3, .14), (5, .205), (14, .26), (33, .32))),
    T("kerb_clamp", "Clamp for kerbs and slabs", r_kerb, hanging, moves=(TURN, Move("open", "Jaws opened", 0.0, .30, "m", .01, 0.0)), fields=(PIECE,), gripper=False, takes=(1.5, 30.0), weight=1.5, mass=lambda v: by(v, (3, .03), (8, .045), (22, .06))),
    T("vacuum", "Vacuum lifter for slabs", r_vacuum, hanging, moves=(TURN,), fields=(PIECE,), gripper=False, starts=OUT_FRONT, takes=(1.5, 30.0), mass=lambda v: by(v, (2, .07), (8, .11), (22, .18))),
    T("vacuum_pipe", "Vacuum lifter for pipes", fed(r_vacpipe), hanging, under=0, moves=(TURN,), fields=(Number("pipe", "Pipe's outside", .20, 1.50, .05, .60), HOLDS["pipe"]), takes=(12.0, 95.0), weight=.7, starts=HIGH, mass=lambda v: by(v, (12, .97), (20, 1.09), (45, 1.6))),
    T("ring_clamp", "Claws for manhole rings", r_ringclamp, hanging, moves=(TURN,), fields=(Number("ring", "Ring's outside", .90, 1.50, .05, 1.20), HOLDS["ring"]), takes=(5.0, 60.0), weight=.7, starts=HIGH, mass=lambda v: .08),
    T("pipe_hook", "Hook for pipes", r_chook, hanging, moves=(TURN,), fields=(Number("pipe", "Pipe's outside", .40, 1.20, .05, .60), HOLDS["pipe"]), gripper=False, takes=(8.0, 95.0), weight=.7, starts=HIGH, mass=lambda v: .22),
    T("pole_grab", "Grab for pipes and poles", fed(r_polegrab, 4), boxed(0, lambda v: .20 * S(v) + .80 * poles(v)[0], lambda v: poles(v)[1] / 2 + .16 * poles(v)[0], lambda v: -.55 * poles(v)[0], lambda v: .55 * poles(v)[0]), under=16,
      moves=(TURN, Move("open", "Tool opened", 0.0, 55.0, "°", 1.0, 0.0)), fields=(Field("holds", "Holds", (Option("none", "Nothing", 3), Option("pole", "A wooden pole", 1), Option("pipe", "A pipe", 1))),), takes=(4.0, 36.0), mass=lambda v: by(v, (5, .40), (8, .45), (14, .65), (30, 1.095))),
    T("cable_plough", "Cable plough", r_plough, boxed(0, lambda v: plough_long(v) + .05, lambda v: .20 * S(v), lambda v: -.48 * S(v), lambda v: .62 * S(v)), under=0, fields=(HOLDS["cable"], WEAR), takes=(9.0, 40.0), weight=.7, mass=lambda v: by(v, (10, .26), (13, .30), (18, .34), (30, .5)),
      tip=lambda v: (FACE * S(v) + plough_long(v), 0.0, mid(S(v)) - .44 * S(v)), points=(.7, 0.0, -.7)))
