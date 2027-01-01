"""Excavators' tools for green work and ditches (task 0908e): mulcher, flail mower, mowing bucket, hedge cutter, saw blades on a beam. For trees and stumps:
``forest.py``. How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import (BOTH, FRONT, SIDE, T, TOP, Bench, Field, Move, Node, Number, Option, Ram, Rig, about, bent, between, boxed, bucket_ears, by, cheeks, dig_scale, fed, frame, front, math, motor, np, nut, picks, pieces, plain, plate,  # noqa: F401
                   plus, put, rbox, revolve, rounded, sheet, shell, spin, spun, tube, turning, wide)
from .forest import arc

MULCH = ((3, .70), (8, 1.00), (14, 1.25), (22, 1.50), (33, 1.80))
FLAIL = ((1.5, .65), (4, 1.00), (8, 1.25), (15, 1.55), (24, 1.80))
MOW = ((3, 1.45), (5, 1.60), (8, 2.10), (15, 3.00), (22, 3.60), (35, 4.20))
BAR = ((1.5, 1.50), (5, 1.70), (8, 2.00), (14, 2.40), (22, 2.60))
BEAM = ((7, 2.00), (14, 2.40), (25, 3.00))
ROTOR = spin("Rotor turned", "rotor_on")


# --------------------------------------------------------------------------------------------- rotors in a housing
def drum(v, kind):
    """(wide, radius over the teeth, its axis from the head plate, scale)"""
    s = dig_scale(v)
    if kind == "mulch":
        R = round(by(v, (3, .32), (8, .40), (14, .46), (33, .60)) / 2, 3)
        return wide(v, *MULCH), R, round(.24 * s + R, 3), s
    R = round(by(v, (1.5, .24), (4, .32), (8, .38), (24, .46)) / 2, 3)
    return wide(v, *FLAIL), R, round(.22 * s + R, 3), s


def d_mulchbox(v):
    """The housing, open below and to the front (+z, away from the cab): 0 = the head plate's front, the rotor's axis at ``x``."""
    b, (W, R, x, s) = Bench(v), v.sizes
    t, h = .022 * s + .004, W / 2
    q = R + .045
    frame(b, s, .24 * s, .10 * s, .28, "body")
    n = v.pick(14, 8, 4)
    P = np.concatenate([[(x + R * .55, -q - .03)], arc((x, 0), q, 270 - 22, 180, n), [(x - q, R * .55), (x - q + R * .10, R * 1.15)]])
    b.add(plate("MULCHER HOOD", "body", sheet(P, -t), SIDE, -h, h, 0))
    side = rounded([(x - q - t - .01, R * 1.18), (x - q - t - .01, -R * .55), (x - R * .75, -q - t - .02), (x + R * .55, -q - t - .02), (x + R * .85, -R * .70), (x + R * .80, R * .55), (x + R * .20, R * 1.05)], .05 * s, v.pick(5, 3, 1))
    cheeks(b, "HOOD CHEEK", "body", side, h + .02 * s + t, .02 * s + t, .003)
    b.add(rbox("HOOD BEAM", "body", (max(.06, x - q - t), W * .72, .24 * s), (max(.06, x - q - t) / 2, 0, 0), .012 * s, 1))
    k = .115 * s
    b.add(rbox("BELT BOX", "body", (R * 1.5 + .2 * s, .075 * s, k * 2), (x - R * .45, -h - .055 * s - t, 0), .03 * s, 2))
    motor(b, (x - R - .02 * s, -h - .095 * s - t, 0), .09 * s, .19 * s, side=-1) if v.near else None
    b.add(*(tube("ROTOR BEARING", "castiron", [(x, e * (h + t), 0), (x, e * (h + .05 * s + t), 0)], .085 * s, v.pick(22, 12, 6)) for e in (1,)))
    for e in BOTH:                                                    # skids beside it
        b.add(plate("SKID", "steel", sheet([(x + R * .30, -R * 1.25), (x + R * .92, -R * .70), (x + R * .92, R * .55), (x + R * .55, R * 1.05)], .016 * s + .004), SIDE, *sorted((e * (h - .01), e * (h + .045 * s + t))), 0))
    if v.near:
        b.add(*(plate("HOOD RIB", "body", np.concatenate([arc((x, 0), q + t + .035 * s, 262, 182, n), arc((x, 0), q + t - .004, 182, 262, n)]), SIDE, y - .010 * s, y + .010 * s, 0) for y in np.linspace(-W * .36, W * .36, max(3, round(W / .35)))))
        b.add(*(nut((x + .055 * s * math.cos(a), h + .05 * s + t, .055 * s * math.sin(a)), .012 * s, "y") for a in np.radians(range(0, 360, 60))))
        b.add(plate("COUNTER KNIFE", "steel", [(x - .05 * R, -q - .005), (x + .20 * R, -q + .005), (x + .20 * R, -R - .012), (x - .02 * R, -R - .012)], SIDE, -h + .01, h - .01, 0))
        m = round(W / .055)                                           # chains that keep the chips in, along its rear edge
        b.add(*(tube("CHIP CHAIN", "castiron", [(x + R * .56, y, -q - .035), (x + R * 1.12, y, -q - .04)], .007, 4) for y in np.linspace(-h + .03, h - .03, m)))
    b.boxes.append(((2 * R, W, 2 * q), (x, 0, 0)))
    return b.done()


def d_mulchrotor(v):
    """The rotor with its fixed teeth, about y, 0 = its middle."""
    b, (W, R, s) = Bench(v), v.sizes
    L, r = W - .04, R * .74
    b.add(revolve("MULCHER ROTOR", "castiron", [(0, -L / 2 - .02), (r * .30, -L / 2 - .02), (r * .30, -L / 2), (r, -L / 2), (r, L / 2), (r * .30, L / 2), (r * .30, L / 2 + .02), (0, L / 2 + .02)], v.pick(32, 20, 8)))
    n = max(10, round(L / .05))

    def tooth_():
        k = R - r
        return [plate("TOOTH HOLDER", "castiron", [(-.01, -k * .9), (k * .55, -k * .3), (k * .62, k * .55), (-.01, k * .8)], SIDE, -.022, .022, 0), rbox("MULCHER TOOTH", "steel", (k * .85, .040, k * .42), (k * .60, 0, k * .62), .003, 1)]
    picks(b, "TOOTH", "steel", r, -L / 2 + .04, L / 2 - .04, n, 2.5, tooth_)
    b.boxes.append(((2 * r, L, 2 * r), (0, 0, 0)))
    return b.done()


def d_flap(v):
    """The flap in front, 0 = its hinge at the hood's front edge; closed it hangs over the rotor."""
    b, (W, R, s) = Bench(v), v.sizes
    h = W / 2 - .015
    P = [(.0, .0), (R * .55, .14 * R), (R * 1.15, .02 * R), (R * 1.45, -.22 * R)]
    b.add(plate("MULCHER FLAP", "body", sheet(P, .014 * s + .004), SIDE, -h, h, 0), tube("FLAP HINGE", "castiron", [(0, -h, 0), (0, h, 0)], .020 * s + .004, v.pick(14, 8, 5)))
    b.add(*(plate("FLAP EAR", "body", rounded([(.0, .0), (.02 * s, .15 * s), (.09 * s, .16 * s), (.18 * s, .03 * s)], .02 * s, 3), SIDE, e * .20 * W + k * .038 * s - .009 * s, e * .20 * W + k * .038 * s + .009 * s, 0) for e in BOTH for k in BOTH), *(tube("CYLINDER PIN", "castiron", [(.05 * s, e * .20 * W - .05 * s, .125 * s), (.05 * s, e * .20 * W + .05 * s, .125 * s)], .018 * s, v.pick(12, 8, 5)) for e in BOTH))
    if v.near:
        b.add(tube("FLAP EDGE", "body", [(P[-1][0], -h, P[-1][1] + .01), (P[-1][0], h, P[-1][1] + .01)], .014 * s + .003, v.pick(12, 7, 4)))
    b.boxes.append(((R * 1.3, W, .1 * R), (R * .7, 0, 0)))
    return b.done()


FLAP = Move("flap", "Flap opened", 0.0, 60.0)


def r_mulcher(v, base, at):
    W, R, x, s = drum(v, "mulch")
    C = front(at, s)
    H = plus(C, x - R - .045 + R * .10, 0, R * 1.18 + .02 * s)
    N = [turning("mulch_rotor", "Mulcher's rotor", base, plus(C, x), move="rotor_on"), Node("flap", "Mulcher's flap", base, H, "y", lambda p, _a: p["flap"])]
    Q = [plain(s, base, at), put("green", "mulchbox", (W, R, x, s), base, C), put("green", "mulchrotor", (W, R, s), "mulch_rotor", plus(C, x)), put("green", "flap", (W, R, s), "flap", H)]
    Q.append(put("green", "flapears", (W, s), base, plus(C, .055 * s, 0, .10 * s)))
    rams = [Ram(f"flap_{n}", f"Flap's cylinder, {n}", (base, plus(C, .055 * s, q * .20 * W, .10 * s)), ("flap", plus(H, .05 * s, q * .20 * W, .125 * s)), .026 * s) for n, q in (("left", 1), ("right", -1))]
    return Rig([ROTOR, FLAP], N, Q, rams)


def d_flapears(v):
    b, (W, s) = Bench(v), v.sizes
    for e in BOTH:
        b.add(*(plate("CYLINDER EAR", "body", rounded([(-.055 * s, -.06 * s), (.02 * s, -.05 * s), (.04 * s, .03 * s), (-.02 * s, .05 * s), (-.055 * s, .05 * s)], .02 * s, 3), SIDE, e * .20 * W + k * .036 * s - .008 * s, e * .20 * W + k * .036 * s + .008 * s, 0) for k in BOTH), tube("CYLINDER PIN", "castiron", [(0, e * .20 * W - .05 * s, 0), (0, e * .20 * W + .05 * s, 0)], .018 * s, v.pick(12, 8, 5)))
    b.add(rbox("EAR BEAM", "body", (.030 * s, .46 * W, .12 * s), (-.045 * s, 0, 0), .006 * s, 1))
    return b.done()


def d_flailbox(v):
    """A lighter housing with a roller behind it (-z), rubber flaps in front. 0 = the head plate's front."""
    b, (W, R, x, s) = Bench(v), v.sizes
    t, h, q = .008 + .010 * s, W / 2, R + .035
    frame(b, s, .22 * s, .12 * s, .26, "body")
    P = np.concatenate([[(x + R * .40, -q)], arc((x, 0), q, 250, 110, v.pick(16, 9, 5)), [(x + R * .40, q)]])
    b.add(plate("MOWER HOOD", "body", sheet(P, -t), SIDE, -h, h, 0))
    side = rounded([(x - q - t - .01, -R * .5), (x - R * .6, -q - t - .01), (x + R * .55, -R * 2.25), (x + R * .90, -R * 2.10), (x + R * .80, -R * .60), (x + R * .80, R * .60), (x + R * .45, q + t + .01), (x - R * .6, q + t + .01), (x - q - t - .01, R * .5)], .03 * s, v.pick(5, 3, 1))
    cheeks(b, "HOOD CHEEK", "body", side, h + .010 * s + t, .010 * s + t, .002)
    b.add(rbox("HOOD BEAM", "body", (max(.05, x - q - t + .01), W * .60, .20 * s), (max(.05, x - q - t + .01) / 2, 0, 0), .010 * s, 1), rbox("BELT BOX", "body", (R * 1.6 + .16 * s, .06 * s, .20 * s), (x - R * .4, -h - .045 * s - t, 0), .025 * s, 2))
    if v.near:
        motor(b, (x - R - .01 * s, -h - .07 * s - t, 0), .075 * s, .16 * s, side=-1)
        k = round(W / .10)
        w = (W - .02) / k
        b.add(*(plate("MOWER FLAP", "rubber", [(x + R * .30, q - .006), (x + R * .30, q + .004), (x + R * 1.12, q + .010), (x + R * 1.12, q + .002)], SIDE, -h + .01 + i * w + .003, -h + .01 + (i + 1) * w - .003, 0) for i in range(k)))
        b.add(rbox("FLAP RAIL", "steel", (.03, W - .01, .012), (x + R * .32, 0, q + .012), .002, 1))
    b.boxes.append(((2 * R, W, 2.6 * R), (x, 0, -.3 * R)))
    return b.done()


def d_flailrotor(v):
    """Its shaft with loose hammers, 0 = its middle."""
    b, (W, R, s) = Bench(v), v.sizes
    L, r = W - .05, R * .42
    b.add(revolve("FLAIL ROTOR", "castiron", [(0, -L / 2 - .025), (r * .5, -L / 2 - .025), (r * .5, -L / 2), (r, -L / 2), (r, L / 2), (r * .5, L / 2), (r * .5, L / 2 + .025), (0, L / 2 + .025)], v.pick(24, 14, 6)))
    k = R - r

    def hammer():
        return [rbox("HAMMER LUG", "castiron", (.030, .036, .030), (.010, 0, 0), .003, 0), *(plate("FLAIL HAMMER", "steel", [(.008, -.010), (k * .80, -.012), (k, .012 + .02 * s), (k * .92, .020 + .02 * s), (.008, .010)], SIDE, a, c, 0) for a, c in ((-.026, -.018), (.018, .026)))]
    picks(b, "HAMMER", "steel", r, -L / 2 + .04, L / 2 - .04, max(8, round(L / .065)), 2.0, hammer)
    b.boxes.append(((1.4 * R, L, 1.4 * R), (0, 0, 0)))
    return b.done()


def d_mowroller(v):
    b, (W, r) = Bench(v), v.sizes
    b.add(revolve("MOWER ROLLER", "steel", [(0, -W / 2), (r, -W / 2), (r, W / 2), (0, W / 2)], v.pick(28, 16, 7)), tube("ROLLER PIN", "castiron", [(0, -W / 2 - .02, 0), (0, W / 2 + .02, 0)], r * .30, v.pick(12, 8, 4)))
    return b.done()


GLIDE = spin("Roller turned", "roll_on")


def r_flail(v, base, at):
    W, R, x, s = drum(v, "flail")
    C = front(at, s)
    r = round(R * .42, 3)
    P = plus(C, x + R * .62, 0, -R * 1.82)
    return Rig([ROTOR, GLIDE], [turning("flail_rotor", "Mower's rotor", base, plus(C, x), move="rotor_on"), turning("mow_roller", "Roller behind it", base, P, move="roll_on")],
               [plain(s, base, at), put("green", "flailbox", (W, R, x, s), base, C), put("green", "flailrotor", (W, R, s), "flail_rotor", plus(C, x)), put("green", "mowroller", (W - .03, r), "mow_roller", P)])


# --------------------------------------------------------------------------------------------- mowing bucket
def mow(v):
    s = dig_scale(v)
    return wide(v, *MOW), max(.55, round(.95 * s, 3)), s


def basket_way(D, s):
    """Its bars' way: from the upper tube round to the lip in front, the tool's frame."""
    return np.concatenate([[(.17 * s, .10 * s)], arc((.17 * s + D * .42, D * .02), D * .46, 118, 8, 9), [(.17 * s + D * .92, -D * .42)]])


def d_basket(v):
    """A bucket of bars, open to -z, a bar with double fingers along its lip. 0 = the end pin."""
    b, (W, D, s) = Bench(v), v.sizes
    bucket_ears(b, s, t=.030)
    P = basket_way(D, s)
    h = W / 2
    b.add(tube("BASKET TUBE", "body", [(.17 * s, -h, .10 * s), (.17 * s, h, .10 * s)], .055 * s, v.pick(16, 10, 5)), tube("BASKET TUBE", "body", [(P[3][0], -h, P[3][1]), (P[3][0], h, P[3][1])], .032 * s, v.pick(12, 8, 4)), rbox("BASKET SADDLE", "body", (.05 * s, .56 * s, .42 * s), (.135 * s, 0, .26 * s), .008 * s, 1))
    n = max(6, round(W / (.115 if v.near else .30)))
    b.add(*(tube("BASKET BAR", "body", [(x, y, z) for x, z in P], .011 * s + .003, v.pick(8, 5, 3)) for y in np.linspace(-h + .05, h - .05, n)))
    e = P[-1]
    side = np.concatenate([P, [(P[-1][0] - D * .16, P[-1][1] - .02 * D), (.17 * s + D * .10, -D * .12)]])
    b.add(*(plate("BASKET CHEEK", "body", side, SIDE, *sorted((q * h, q * (h + .012 * s + .004))), 0) for q in BOTH))
    b.add(rbox("CUTTER BEAM", "steel", (.030 * s + .01, W, .075 * s), (e[0], 0, e[1] - .02 * s), .004, 1), *(plate("CUTTER SHOE", "steel", [(e[0] - .05 * s, e[1] + .06 * s), (e[0] + .03 * s, e[1] + .06 * s), (e[0] + .03 * s, e[1] - .10 * s), (e[0] - .01 * s, e[1] - .19 * s)], SIDE, *sorted((q * (h - .02), q * (h + .03 * s))), 0) for q in BOTH))
    if v.near:
        m = max(8, round(W / .0762 / (1 if v.close else 2)))
        w = W / m
        b.add(*(plate("GUARD FINGER", "castiron", [(-w * .26, .0), (w * .26, .0), (w * .10, -.065 - .02 * s), (0, -.085 - .02 * s), (-w * .10, -.065 - .02 * s)], FRONT, -.012, .006, 0).moved(t=(e[0], -h + (i + .5) * w, e[1] - .05 * s)) for i in range(m)))
    # the box with the crank at the left end
    b.add(rbox("CRANK BOX", "castiron", (.16 * s, .12 * s, .20 * s), (e[0] - .09 * s, h + .075 * s, e[1] + .06 * s), .02 * s, 2))
    motor(b, (e[0] - .16 * s, h + .075 * s, e[1] + .08 * s), .055 * s, .14 * s, "x", -1)
    if v.near:
        b.add(tube("OIL PIPE", "steel", [(.23 * s, .10 * s, .10 * s), (.23 * s, h * .92, .10 * s), (P[3][0] + .02 * s, h + .035 * s, P[3][1] + .01), (e[0] - .26 * s, h + .075 * s, e[1] + .12 * s)], .014 * s, v.pick(8, 5, 3)))
    b.boxes += [((.05, W, .5 * D), (.17 * s + D * .8, 0, 0)), ((D * .8, W, .05), (.17 * s + D * .45, 0, D * .40))]
    return b.done()


def d_mowknife(v):
    """The knife that goes to and fro: a flat bar with triangles, 0 = its middle at the lip."""
    b, (W, s) = Bench(v), v.sizes
    b.add(rbox("KNIFE BAR", "steel", (.008, W - .10, .024), (0, 0, 0), 0, 0))
    m = max(8, round(W / .0762 / (1 if v.close else 2)))
    w = (W - .10) / m
    if v.near:
        o = [q for i in range(m) for q in ((-W / 2 + .05 + i * w, -.008), (-W / 2 + .05 + (i + .5) * w, -.062 - .02 * s))] + [(W / 2 - .05, -.008), (W / 2 - .05, .008), (-W / 2 + .05, .008)]
        b.add(plate("KNIFE BLADES", "steel", o, FRONT, .0045, .0075, 0))
    return b.done()


STROKE = Move("stroke", "Knife to and fro", -.038, .038, "m", .002)


def r_mow(v, base, at):
    W, D, s = mow(v)
    e = basket_way(D, s)[-1]
    P = plus(at, e[0] + .008, 0, e[1] - .055 * s)
    return Rig([STROKE], [Node("mow_knife", "Knife", base, P, "slide", lambda p, _a: p["stroke"], (0.0, 1.0, 0.0))], [put("green", "basket", (W, D, s), base, at), put("green", "mowknife", (W, s), "mow_knife", P)])


# --------------------------------------------------------------------------------------------- hedge cutter
def d_hedgebeam(v):
    """A long bar with fixed teeth to both sides, held near one end. 0 = the head plate's front; the bar runs along y at ``x``."""
    b, (L, x, s) = Bench(v), v.sizes
    frame(b, s, .17 * s, .14 * s, .22, "body")
    y0, y1 = -.22 * L, .78 * L
    b.add(rbox("CUTTER ARM", "body", (x - .06 * s, .16 * s, .16 * s), (x / 2, 0, 0), .015 * s, 1), rbox("BAR GEARBOX", "castiron", (.13 * s, .30 * s, .17 * s), (x - .02 * s, 0, 0), .025 * s, 2))
    motor(b, (x - .02 * s, -.02 * s, .075 * s), .070 * s, .15 * s, "z")
    b.add(rbox("HEDGE BAR", "body", (.045 * s + .01, L, .055 * s), (x + .06 * s, (y0 + y1) / 2, 0), .006 * s, 1), rbox("BAR END", "castiron", (.05 * s, .04, .10 * s), (x + .06 * s, y1, 0), .008, 1))
    if v.near:
        n = round(L / .10)
        for i in range(n):
            y = y0 + (i + .5) * L / n
            b.add(*(plate("FIXED TOOTH", "steel", [(-.018, 0), (.018, 0), (.010, q * .125 * s), (-.010, q * .125 * s)][::q], np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]), 0, .008, 0).moved(t=(x + .085 * s + .006, y, q * .02 * s)) for q in BOTH))
        b.add(rbox("BRUSH RAIL", "body", (.012 * s, L * .72, .12 * s), (x + .02 * s, (y0 + y1) / 2 + .10 * L, 0), .003, 1))
    b.boxes.append(((.06 * s, L, .18 * s), (x + .06 * s, (y0 + y1) / 2, 0)))
    return b.done()


def d_hedgeknife(v):
    """The knife that slides on it, 0 = under the head."""
    b, (L, s) = Bench(v), v.sizes
    y0, n = -.22 * L, round(L / .10)
    b.add(rbox("KNIFE BAR", "steel", (.008, L - .10, .040 * s), (0, y0 + L / 2, 0), 0, 0))
    if v.near:
        for i in range(n):
            y = min(y0 + L - .09, max(y0 + .09, y0 + (i + .5) * L / n))
            b.add(*(plate("KNIFE TOOTH", "steel", [(-.022, 0), (.022, 0), (.008, q * .115 * s), (-.008, q * .115 * s)][::q], np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]), -.004, .004, 0).moved(t=(0, y, q * .015 * s)) for q in BOTH))
    return b.done()


def hedge(v):
    s = dig_scale(v)
    return (v.wide or by(v, *BAR, step=.05)), round(.34 * s, 3), s


def r_hedge(v, base, at):
    L, x, s = hedge(v)
    P = front(at, s, x + .085 * s + .019)
    return Rig([STROKE], [Node("hedge_knife", "Knife", base, P, "slide", lambda p, _a: p["stroke"], (0.0, 1.0, 0.0))], [plain(s, base, at), put("green", "hedgebeam", (L, x, s), base, front(at, s)), put("green", "hedgeknife", (L, s), "hedge_knife", P)])


# --------------------------------------------------------------------------------------------- saw blades on a beam
def saws(v):
    """(long, blades, their radius, scale)"""
    L, n = wide(v, *BEAM), int(v.blades)
    return L, n, round((L / n + .05) / 2, 3), dig_scale(v)


def saw_at(L, n, R, s, i):
    return (.42 * s + R * .55, (i - (n - 1) / 2) * (L - 2 * R) / (n - 1), (.030 * (i % 2) - .015) * 1.0 + .10 * s)


def d_sawbeam(v):
    """The beam along y with a bearing for every blade, its belt inside; a guard behind them. 0 = the head plate's front."""
    b, (L, n, R, s) = Bench(v), v.sizes
    n = int(n)
    frame(b, s, .20 * s, .16 * s, .26, "body")
    P = [saw_at(L, n, R, s, i) for i in range(n)]
    x = P[0][0]
    y0 = P[-1][1] + .14 * s
    b.add(rbox("SAW BEAM", "body", (.17 * s, 2 * y0, .11 * s), (x, 0, -.03 * s), .015 * s, 2), rbox("SAW ARM", "body", (x, .30 * s, .10 * s), (x / 2, 0, -.03 * s), .015 * s, 1))
    b.add(*(tube("SAW BEARING", "castiron", [(p[0], p[1], .02 * s), (p[0], p[1], p[2] - .004)], .060 * s, v.pick(20, 12, 6)) for p in P))
    motor(b, (x, 0, -.08 * s), .080 * s, .17 * s, "z", -1)
    b.add(rbox("SAW GUARD", "body", (.02 * s, L * .96, .20 * s), (max(.10 * s, x - R - .035), 0, .10 * s), .004, 1), *(rbox("GUARD ARM", "body", (max(.05, R - .03 * s), .05 * s, .05 * s), (x - max(.05, R) / 2, q * y0 * .60, .02 * s), .005, 1) for q in BOTH))
    if v.near:
        b.add(*(rbox("BEAM COVER", "castiron", (.10 * s, .16 * s, .012 * s), (x, (p[1] + q[1]) / 2, .028 * s), .003, 1) for p, q in zip(P, P[1:])))
    b.boxes.append(((.2 * s, L * .8, .12 * s), (x, 0, 0)))
    return b.done()


def d_sawblade(v):
    """A circular saw about z, 0 = its middle."""
    b, (R, s) = Bench(v), v.sizes
    n = v.pick(36, 28, 12)
    o = []
    for i in range(n):
        a = 2 * math.pi * i / n
        o += [(R * math.cos(a), R * math.sin(a)), (R * .93 * math.cos(a + 4.6 / n), R * .93 * math.sin(a + 4.6 / n))]
    b.add(plate("SAW BLADE", "steel", o, TOP, -.003, .003, 0), tube("BLADE NUT", "castiron", [(0, 0, -.004), (0, 0, .022)], .055 * s, v.pick(6, 6, 5)), tube("BLADE PLATE", "castiron", [(0, 0, .002), (0, 0, .010)], .11 * s, v.pick(28, 16, 7)))
    b.boxes.append(((1.6 * R, 1.6 * R, .01), (0, 0, 0)))
    return b.done()


SAWS = spin("Blades turned", "blades_on")


def r_saws(v, base, at):
    L, n, R, s = saws(v)
    C = front(at, s)
    N = [turning(f"blade_{i + 1}", f"Saw blade {i + 1}", base, plus(C, *saw_at(L, n, R, s, i)), "z", "blades_on") for i in range(n)]
    return Rig([SAWS], N, [plain(s, base, at), put("green", "sawbeam", (L, n, R, s), base, C), *(put("green", "sawblade", (R, s), q.id, q.at) for q in N)])


S = dig_scale
MODULES = (
    pieces("green", "Tools for green work", {"mulchbox": d_mulchbox, "mulchrotor": d_mulchrotor, "flap": d_flap, "flapears": d_flapears, "flailbox": d_flailbox, "flailrotor": d_flailrotor, "mowroller": d_mowroller, "basket": d_basket, "mowknife": d_mowknife,
                                             "hedgebeam": d_hedgebeam, "hedgeknife": d_hedgeknife, "sawbeam": d_sawbeam, "sawblade": d_sawblade}),
    T("mulcher", "Mulcher", fed(r_mulcher, 2, True), boxed(0, lambda v: drum(v, "mulch")[2] + 1.15 * drum(v, "mulch")[1], lambda v: drum(v, "mulch")[0] / 2 + .30 * S(v), lambda v: -1.4 * drum(v, "mulch")[1] - .05, lambda v: 1.5 * drum(v, "mulch")[1] + .05), under=0, moves=(ROTOR, FLAP),
      fields=(Number("wide", "Width it mulches", .50, 2.20, .05),), fits=between(*MULCH, what="A mulcher"), takes=(3.0, 45.0), mass=lambda v: by(v, (3, .28), (8, .62), (14, 1.04), (22, 1.5), (33, 2.2))),
    T("flail", "Flail mower", fed(r_flail, 2, True), boxed(0, lambda v: drum(v, "flail")[2] + 1.2 * drum(v, "flail")[1], lambda v: drum(v, "flail")[0] / 2 + .24 * S(v), lambda v: -2.4 * drum(v, "flail")[1], lambda v: 1.3 * drum(v, "flail")[1] + .04), under=10, moves=(ROTOR, GLIDE),
      fields=(Number("wide", "Width it mows", .50, 2.20, .05),), fits=between(*FLAIL, what="A flail mower"), takes=(1.0, 30.0), mass=lambda v: by(v, (1.5, .105), (4, .26), (8, .40), (15, .65), (24, .9))),
    T("mowing", "Mowing bucket", fed(r_mow, 2), lambda v: ((-.07 * S(v), -mow(v)[0] / 2 - .2 * S(v), -.75 * S(v)), (.20 * S(v) + mow(v)[1], mow(v)[0] / 2 + .2 * S(v), .56 * S(v))), under=0, moves=(STROKE,), fields=(Number("wide", "Width it mows", 1.20, 5.00, .10),), fits=between(*MOW, what="A mowing bucket"), weight=1.5, takes=(2.5, 45.0),
      mass=lambda v: by(v, (3, .22), (8, .45), (15, .80), (22, 1.0), (35, 1.4)), tip=lambda v: (.17 * S(v) + mow(v)[1] * .92, 0.0, -mow(v)[1] * .42 - .15 * S(v)), points=(0.0, 0.0, -1.0)),
    T("hedge", "Hedge cutter", fed(r_hedge), boxed(0, lambda v: hedge(v)[1] + .12 * S(v), lambda v: .80 * hedge(v)[0], lambda v: -.18 * S(v), lambda v: .28 * S(v)), moves=(STROKE,), fields=(Number("wide", "Length of the bar", 1.20, 3.00, .05),), takes=(1.2, 24.0), mass=lambda v: by(v, (1.5, .10), (8, .145), (14, .255))),
    T("saws", "Saw blades on a beam", fed(r_saws), boxed(0, lambda v: .45 * S(v) + 1.6 * saws(v)[2], lambda v: saws(v)[0] / 2 + .05, lambda v: -.30 * S(v), lambda v: .24 * S(v)), under=0, moves=(SAWS,), fields=(Number("wide", "Length it cuts", 1.40, 3.60, .10), Field("blades", "Blades", (Option("4", "Four", 3), Option("3", "Three", 1), Option("5", "Five", 1)))), fits=between(*BEAM, what="A beam with saws"),
      takes=(6.0, 36.0), weight=.7, mass=lambda v: by(v, (7, .22), (14, .32), (25, .48))))
