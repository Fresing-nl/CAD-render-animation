"""Closed bodies behind a car (task 0884i): the closed box, the horse trailer, the site hut (also as a welfare unit or a toilet) and the caravan. Each is
hollow: what opens shows what is inside. Real sizes: tasks/0884/REF-trailers.md i. x = 0 the bed's front edge, z = 0 its top."""
from __future__ import annotations

import math

import numpy as np

from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, revolve
from ..trailer_frame import Body
from . import _small as K, _tools as G

OWN = (("own_floor", "It stands on the light frame without a floor"),)
_opt = lambda i, label, *o: Field(i, label, tuple(Option(*q) for q in o))                              # noqa: E731
_SHUT = lambda i, label, *o: Field(i, label, (Option("shut", "Shut", 1), *(Option(*q) for q in o)))    # noqa: E731


def _seg(s, more=6):
    return more if s.v.close else 3 if s.near else 1


# --------------------------------------------------------------------------------------------- the closed box
def _door_place(v, wide):
    """Where the side door begins: said, else a third back."""
    return min(v.long - wide - .25, max(.20, v.door_at if v.door_at is not None else .22 * v.long + .10))


def car_closed(v):
    s = Bench(v, zone=1)
    L, w, H, t = v.long, v.wide, v.height, .030
    if v.nose == "round":
        line = K.curve((0, -.02, 0), (0, H * .52, .5), (.34, H, .30), (L, H, 0), seg=_seg(s))
    else:
        line = [(0, -.02), (0, H), (L, H)]
    out = [*line[:-1], (L - .003, H), (L - .003, -.02)]
    right, d0 = [], _door_place(v, .75)
    if v.side == "yes":
        right = [K.hole(d0, d0 + .75, .05, min(H - .10, 1.95), .06, _seg(s))]
    K.sides(s, "BOX WALL", "body", out, w, t, (), right)
    K.bent(s, "BOX ROOF", "body", line, w - 2 * t, t)
    s.box("BOX FLOOR", "plywood", (.01, L - .01), (-w / 2 + t - .004, w / 2 - t + .004), (-.004, .012), .002, 0)
    if s.near:                                                        # lined with plywood; rails to lash to
        s.box("BOX LINING", "wood", (.40 if v.nose == "round" else .035, L - .06), (w / 2 - t - .006, w / 2 - t - .001), (.012, H - .05), 0, 0, both=False)
        if v.side != "yes":
            s.box("BOX LINING", "wood", (.40 if v.nose == "round" else .035, L - .06), (-w / 2 + t + .001, -w / 2 + t + .006), (.012, H - .05), 0, 0)
        for z in (.45, .95) if H > 1.2 else (.45,):
            s.box("LASHING RAIL", "alu", (.40, L - .10), (w / 2 - t - .018, w / 2 - t - .006), (z - .02, z + .02), .002, 0)
    edge = "alu" if v.look == "panel" else "body"
    K.edging(s, "BOX EDGE", edge, line, w, .020)
    for d in (.0, L - .036) if v.nose != "round" else (L - .036,):
        s.box("BOX EDGE", edge, (d - .003, d + .037), (w / 2 - .038, w / 2 + .004), (-.03, H + .004), .010, 2 if v.close else 1, both=True)
    s.box("BOX SILL", "alu", (.001, L - .001), (w / 2 - .006, w / 2 + .008), (-.06, .03), .003, both=True)
    if v.look == "panel" and s.near:                                  # pop rivets along the sill
        for d in np.arange(.08, L - .04, .10 if v.close else .30):
            s.add(revolve("RIVET", "alu", [(0, .003), (.006, .002), (.007, 0)], 6, "y").moved(t=(s.x(d), w / 2 + .008, .012)), both=True)
    if right:
        K.side_leaf(s, "door_side", -1, w / 2, d0, d0 + .75, .05, min(H - .10, 1.95), r=.06)
        s.box("SIDE STEP", "galv", (d0 + .10, d0 + .65), (-w / 2 - .02, -w / 2 + .10), (-.09, -.065), .006)
    f = .045                                                          # the rear frame, then what closes it
    s.box("REAR FRAME", edge, (L - f, L), (w / 2 - .055, w / 2 - .031), (-.02, H - .032), .004, both=True)
    s.box("REAR FRAME", edge, (L - f, L - .001), (-w / 2 + .054, w / 2 - .054), (H - .075, H - .032), .004)
    s.box("REAR FRAME", "alu", (L - f, L), (-w / 2 + .05, w / 2 - .05), (-.05, .008), .004)
    z0, z1, W = .010, H - .078, w - .115
    if v.rear == "two":
        G.door_leaves(s, L + .010, W + .10, z0, z1, "body", thick=.030, bars=1, zone=1)
    elif v.rear == "ramp":
        K.rear_ramp(s, "ramp", L + .010, W, z0, z1 - z0, "body", K.GROUND(v), thick=.035)
    else:
        K.rear_flap(s, "flap_rear", L + .010, W, z0 + (.36 if H > 1.2 else 0), z1)
        if H > 1.2:
            G.end_board(s, "board_rear", L + .012, W, z0, .35, "body", 1)
    return s.ready([(0 if v.nose != "round" else .15, L, w / 2, 0, H)])


_BOX_AWAY = {("doors", "rear"): {"door_rl": 1.0, "door_rr": 1.0, "ramp": 1.0, "flap_rear": 1.0, "board_rear": 1.0}, ("doors", "side"): {"door_side": 1.0}, ("doors", "all"): {"door_rl": 1.0, "door_rr": 1.0, "ramp": 1.0, "flap_rear": 1.0, "board_rear": 1.0, "door_side": 1.0}}


# --------------------------------------------------------------------------------------------- horses
def horse(v):
    """Polyester front and roof on aluminium plank sides; two stalls, a ramp behind, a small door or a second ramp in front."""
    s = Bench(v, zone=1)
    L, w, H, t = v.long, v.wide, v.height, .030
    sg = _seg(s, 7)
    line = K.curve((.02, -.04, 0), (-.0, H * .34, .5), (.42, H * .80, .55), (.80, H, .35), (L, H * .985, 0), seg=sg)
    low = [(L, -.04), (.02, -.04)]
    mid = H * .60                                                     # planks up to here, polyester above
    d0 = min(.62, L * .22)
    win = [K.hole(1.25, 1.25 + .46, mid + .16, mid + .40, .06, _seg(s))] if L > 2.6 else []
    door = K.hole(d0, d0 + .60, .06, H * .82, .08, _seg(s))
    front = [door] if v.front == "door" else [K.hole(d0, d0 + .80, .06, H * .80, .06, _seg(s))]
    K.sides(s, "HORSE WALL", "body", [*line[:-1], (L - .004, H * .985), (L - .004, -.04), low[1]], w, t, win, [*win, *front] if d0 + .8 < 1.2 or not win else front)
    K.bent(s, "HORSE HOOD", "body", line, w - 2 * t, t)
    K.edging(s, "HORSE EDGE", "body", line, w, .030)
    s.box("BOX FLOOR", "rubber", (.04, L - .02), (-w / 2 + t, w / 2 - t), (-.02, .012), .002, 0)
    n = max(3, round((mid - .02) / .165)) if s.near else 1
    look = {"alu": "alu", "wood": "plywood", "plain": "body"}[v.look]
    right_from = (d0 + (.60 if v.front == "door" else .80) + .06)
    if look != "body":
        for q, a in ((1, .30), (-1, right_from)):                     # the planks lie on the wall
            for k in range(n):
                s.box("HORSE PLANK", look, (a, L - .05), K.span(q, w / 2 - .002, w / 2 + .012), (-.03 + (mid + .03) * k / n + .002, -.03 + (mid + .03) * (k + 1) / n - .002), .004)
    for o in win:
        a, b = min(p[0] for p in o), max(p[0] for p in o)
        z0, z1 = min(p[1] for p in o), max(p[1] for p in o)
        K.window(s, 1, w / 2, a, b, z0, z1)
        if d0 + .8 < 1.2:
            K.window(s, -1, w / 2, a, b, z0, z1)
    if v.front == "door":
        K.side_leaf(s, "door_front", -1, w / 2, d0, d0 + .60, .06, H * .82, r=.08, hinge="front", glass=(d0 + .13, d0 + .47, H * .56, H * .56 + .26))
    else:
        s.box("FRONT RAMP", "body", (d0 + .006, d0 + .794), K.span(-1, w / 2 - .04, w / 2 + .002), (.066, H * .80 - .006), .012, 1, node="ramp_front")
        if s.near:
            for z in np.arange(.22, H * .72, .22):
                s.box("RAMP TREAD", "alu", (d0 + .10, d0 + .70), K.span(-1, w / 2 - .052, w / 2 - .040), (z - .012, z + .012), .003, 0, node="ramp_front")
        drop = min(.95, (.06 + v.floor) / (H * .80 - .06))
        s.m.doors["ramp_front"] = G.Door((s.x(d0 + .4), -w / 2 - .002, .06), "x", 90.0 + math.degrees(math.asin(drop)))
    # inside: the partition, the bars before the breast and behind
    if s.near:
        s.box("STALL PARTITION", "grey", (1.05, L - .35), (-.018, .018), (.50, 1.25), .012, 2 if v.close else 1)
        s.tube("STALL POST", "galv", [(1.05, 0, .012), (1.05, 0, H - .10)], .024, 10)
        for d, z in ((1.05, 1.0), (L - .35, .95)):
            s.tube("STALL BAR", "black", [(d, -w / 2 + t, z), (d, w / 2 - t, z)], .032, 10)
    rh = H * .60                                                      # the ramp, above it cloth or two small doors
    K.rear_ramp(s, "ramp", L + .012, w - .10, .0, rh, "body", K.GROUND(v), thick=.05, skin="rubber")
    for q in (1, -1):
        s.box("REAR FRAME", "alu", (L - .06, L), K.span(q, w / 2 - .055, w / 2 + .004), (-.05, H * .985 + .004), .010)
    s.box("REAR FRAME", "alu", (L - .06, L), (-w / 2 + .053, w / 2 - .053), (H * .985 - .07, H * .985 + .003), .008)
    if v.top == "doors":
        for q, i in ((1, "door_top_l"), (-1, "door_top_r")):
            s.box("TOP DOOR", "body", (L - .03, L + .004), K.span(q, .004, w / 2 - .055), (rh + .008, H * .985 - .075), .010, node=i)
            s.m.doors[i] = G.Door((s.x(L + .006), q * (w / 2 - .055), rh + .3), "z", -q * 185.0)
    else:                                                             # rolled up under the roof
        s.tube("REAR CLOTH", "tarp", [(L - .02, -w / 2 + .08, H * .985 - .13), (L - .02, w / 2 - .08, H * .985 - .13)], .045, 14)
        for y in (-w * .28, w * .28) if s.near else ():
            s.tube("CLOTH STRAP", "black", [(L + .028, y, H * .985 - .06), (L + .030, y, H * .985 - .18)], .008, 4)
    return s.ready([(.15, L, w / 2, 0, H)])


_HORSE_AWAY = {("doors", "rear"): {"ramp": 1.0, "door_top_l": 1.0, "door_top_r": 1.0}, ("doors", "all"): {"ramp": 1.0, "door_top_l": 1.0, "door_top_r": 1.0, "door_front": 1.0, "ramp_front": 1.0}}


# --------------------------------------------------------------------------------------------- the hut
def _hut_door(v):
    return min(v.long - 1.15, max(.25, v.door_at if v.door_at is not None else {"mess": v.long - 1.35, "welfare": .40, "toilet": .35}[v.use]))


def hut(v):
    s = Bench(v, zone=1)
    L, w, H, t = v.long, v.wide, v.height, .045
    dd, dw = _hut_door(v), .88
    wins = []                                                         # what is free of the door gets windows
    if v.use != "toilet":
        ww = .95
        for a, b in ((.35, dd - .20), (dd + dw + .20, L - .35)):
            k = int((b - a + .5) / (ww + .5))
            wins += [a + (b - a) * (j + .5) / k - ww / 2 for j in range(k)] if k > 0 else []
    z0, z1 = H * .42, H * .80
    slits = [K.hole(d, d + .40, H - .52, H - .26, .02, 1) for d in np.arange(.45, L - .5, 1.1)] if v.use == "toilet" else []
    right = [K.hole(dd, dd + dw, .035, 2.02, .01, 1), *(K.hole(a, a + .95, z0, z1, .02, 1) for a in wins), *[o for o in slits if o[0][0] > dd + dw + .15 or o[0][0] < dd - .6]]
    back = [K.hole(L / 2 - .5, L / 2 + .5, z0, z1, .02, 1)] if v.use != "toilet" else slits
    rect = [(0, 0), (0, H), (L, H), (L, 0)]
    mat = {"metal": "body", "wood": "wood", "smooth": "body"}[v.look]
    K.sides(s, "HUT WALL", mat, rect, w, t, back, right)
    for d in (0, L - t):
        s.box("HUT END", mat, (d, d + t), (-w / 2 + t, w / 2 - t), (0, H), .004, 0)
    s.box("HUT FLOOR", "grey", (.02, L - .02), (-w / 2 + .02, w / 2 - .02), (-.03, .025), .004, 0)
    rise = .10
    s.add(G.loft("HUT ROOF", "grey" if v.look == "wood" else "body", [np.array([(s.x(d), -w / 2 - .05, H - .02), (s.x(d), -w / 2 - .05, H + .03), (s.x(d), -w * .25, H + .03 + rise * .8), (s.x(d), 0, H + .03 + rise), (s.x(d), w * .25, H + .03 + rise * .8), (s.x(d), w / 2 + .05, H + .03), (s.x(d), w / 2 + .05, H - .02)]) for d in (-.05, L + .05)], angle=30))
    # the skin: upright folds or boards lying across
    keep = [(dd - .07, dd + dw + .07, 0, 2.09), *((a - .07, a + 1.02, z0 - .07, z1 + .07) for a in wins)]
    keep2 = [(L / 2 - .57, L / 2 + .57, z0 - .07, z1 + .07)] if v.use != "toilet" else []
    if s.near and v.look != "smooth":
        for q, no in ((-1, keep), (1, keep2)):
            if v.look == "metal":
                for d in np.arange(.10, L - .06, .115 if v.close else .23):
                    cuts = sorted((c, e) for a, b, c, e in no if a < d + .03 and b > d - .03)
                    at = .02
                    for c, e in [*cuts, (H - .03, H)]:
                        if c - at > .10:
                            s.box("WALL FOLD", "body", (d - .022, d + .022), K.span(q, w / 2, w / 2 + .014), (at, c), .003, 0)
                        at = max(at, e)
            else:
                for z in np.arange(.10, H - .05, .14):
                    cuts = sorted((a, b) for a, b, c, e in no if c < z + .06 and e > z - .06)
                    at = .01
                    for a, b in [*cuts, (L - .01, L)]:
                        if a - at > .06:
                            s.box("WALL BOARD", "wood", (at, a), K.span(q, w / 2, w / 2 + .016), (z - .064, z + .064), .004)
                        at = max(at, b)
        for d, e in ((-.014, 0), (L, L + .014)):
            if v.look == "metal":
                for y in np.arange(-w / 2 + .12, w / 2 - .06, .115 if v.close else .23):
                    s.box("WALL FOLD", "body", (d, e), (y - .022, y + .022), (.02, H - .03), .003, 0)
            else:
                for z in np.arange(.10, H - .05, .14):
                    s.box("WALL BOARD", "wood", (d, e), (-w / 2 - .01, w / 2 + .01), (z - .064, z + .064), .004)
    trim = "trim" if v.look == "wood" else "body"
    for d in (-.010, L - .070):
        for q in (1, -1):
            s.box("HUT CORNER", trim, (d, d + .080), K.span(q, w / 2 - .06, w / 2 + .020), (-.032, H - .003), .006)
    # windows with their shutters, the door, a step
    for q, a, i in [(-1, a, f"shutter_{k + 1}") for k, a in enumerate(wins)] + ([(1, L / 2 - .475, "shutter_back")] if v.use != "toilet" else []):
        b = a + .95
        for lo, hi, c, e in ((a + .05, b - .05, z0, z0 + .05), (a + .05, b - .05, z1 - .05, z1), (a, a + .05, z0, z1), (b - .05, b, z0, z1), ((a + b) / 2 - .025, (a + b) / 2 + .025, z0 + .05, z1 - .05)):
            s.box("HUT WINDOW FRAME", "plate_white", (lo, hi), K.span(q, w / 2 - .055, w / 2 + .012), (c, e), .004, 0)
        s.box("HUT WINDOW", "glass", (a + .04, b - .04), K.span(q, w / 2 - .028, w / 2 - .022), (z0 + .04, z1 - .04), 0, 0)
        if v.shutters == "yes":                                       # up under the roof while someone is in it
            K.flap_up(s, i, q, w / 2 + .045, a - .05, b + .05, z0 - .05, z1 + .05, "galv", 88.0, .022, "SHUTTER")
    for lo, hi, c, e in ((dd - .05, dd + .002, .002, 2.07), (dd + dw - .002, dd + dw + .05, .002, 2.07), (dd - .048, dd + dw + .048, 2.018, 2.072)):
        s.box("HUT DOOR FRAME", "galv", (lo, hi), (-w / 2 - (.022 if hi - lo < .1 else .021), -w / 2 + (.05 if hi - lo < .1 else .049)), (c, e), .002)
    K.side_leaf(s, "door", -1, w / 2 + .010, dd, dd + dw, .035, 2.02, "body" if v.look != "wood" else "grey", "front", 105.0, .01, name="HUT DOOR")
    if v.use == "toilet":
        s.box("SIGN", "plate_white", (dd + .29, dd + .59), (-w / 2 - .018, -w / 2 - .011), (1.40, 1.60), .001, 0, node="door")
        for d in np.arange(.45, L - .5, 1.1):
            for q, no in ((1, False), (-1, dd - .6 < d < dd + dw + .15)):
                if not no:
                    s.box("HUT WINDOW", "trim", (d, d + .40), K.span(q, w / 2 - .03, w / 2 - .02), (H - .52, H - .26), 0, 0)
    g = K.GROUND(v)
    k = max(1, round(-g / .22) - 1)                                   # loose steps to the door, taken along inside
    if v.steadies == "down":
        for j in range(k):
            z = g + (-g) * (j + 1) / (k + 1)
            y = -w / 2 - .02 - .27 * (k - j)
            s.box("STEP TREAD", "galv", (dd + .05, dd + dw - .05), (y, y + .27), (z - .03, z), .003, 0)
        for d in (dd + .05, dd + dw - .05):
            s.tube("STEP SIDE", "galv", [(d, -w / 2 - .05 - .27 * k, g + .01), (d, -w / 2 - .06, -.06)], .022, 6)
    K.steadies(s, .22, L - .22, w / 2 - .14, -.03, g)
    # inside: a table and benches, a kitchen, or cubicles
    if s.near:
        if v.use == "toilet":
            for d in np.arange(dd + dw + .25, L - .5, 1.0):
                s.box("CUBICLE", "plate_white", (d, d + .03), (-w / 2 + .10, w / 2 - .08), (.12, 2.0), .002, 0)
        else:
            a, b = (.10, max(.9, dd - .15)) if dd > L / 2 else (dd + dw + .3, L - .10)
            s.box("HUT TABLE", "wood", (a + .25, b - .2), (.15, .80), (.72, .75), .006)
            for y in (-.10, .95):
                s.box("HUT BENCH", "wood", (a + .25, b - .2), (y - .14, y + .14), (.42, .45), .006)
            for d in (a + .4, b - .35):
                s.box("TABLE LEG", "galv", (d - .02, d + .02), (.42, .52), (.025, .72), .002, 0)
                s.box("TABLE LEG", "galv", (d - .02, d + .02), (-.16, -.04), (.025, .42), .002, 0)
                s.box("TABLE LEG", "galv", (d - .02, d + .02), (.89, 1.01), (.025, .42), .002, 0)
            if v.use == "welfare":                                    # a generator behind its own grille at the far end
                for z in np.arange(.35, 1.35, .09):
                    s.box("LOUVRE", "black", (L + .014, L + .030), (-.55, .55), (z - .012, z + .022), .003, 0)
                s.tube("EXHAUST", "steel", [(L + .02, .75, .9), (L + .07, .75, .9), (L + .07, .75, H + .35)], .030, 10)
    if v.use == "mess":
        s.tube("STOVE PIPE", "galv", [(.45, .55, H), (.45, .55, H + .52)], .055, 14)
        s.add(revolve("STOVE PIPE CAP", "galv", [(0, .06), (.11, .0), (.0, .0)], 14, "z").moved(t=(s.x(.45), .55, H + .54)))
    return s.ready([(0, L, w / 2, -.03, H), (0, L, w * .3, H, H + .10)])


_HUT_AWAY = {("doors", "door"): {"door": 1.0}, ("doors", "all"): {"door": 1.0, "shutter_back": 1.0, **{f"shutter_{k}": 1.0 for k in range(1, 6)}}, ("doors", "shutters"): {"shutter_back": 1.0, **{f"shutter_{k}": 1.0 for k in range(1, 6)}}, **K.STEADY_AWAY}


# --------------------------------------------------------------------------------------------- the caravan
def _profile(v, L, H, seg):
    """(the line from the front's foot over the roof to the rear's foot, where the gas box is)."""
    if v.shape == "round":                                            # an older one, like an egg
        return K.curve((.05, .0, 0), (-.02, H * .55, .7), (.42, H, .62), (L - .42, H, .62), (L + .02, H * .55, .7), (L - .05, .0, 0), seg=seg)
    if v.shape == "square":                                           # as big inside as it can be
        return K.curve((.0, .0, 0), (.0, H * .42, .10), (.16, H, .16), (L - .05, H, .12), (L, .0, 0), seg=seg)
    return K.curve((.0, .0, 0), (.0, H * .36, .18), (.62, H * .93, .50), (1.0, H, .5), (L - .10, H, .20), (L, H * .35, .3), (L - .02, .0, 0), seg=seg)


def caravan(v):
    s = Bench(v, zone=1)
    L, w, H, t = v.long, v.wide, v.height, .032
    line = _profile(v, L, H, _seg(s, 8))
    dd = min(L - 1.1, max(.6, v.door_at if v.door_at is not None else L * .60))
    dw, dh = .62, min(1.84, H - .16)
    a = K.arches(v, .05, -1.0)
    ax = [d + v.ahead for d in v.axles]
    axles = (ax[0] - v.tyre_r - .10, ax[-1] + v.tyre_r + .10)
    if v.door_at is None and dd + dw > axles[0] and dd < axles[1]:       # beside the wheels, not over them
        dd = axles[1] + .04 if axles[1] + dw + .35 < L else axles[0] - dw - .04
    z0, z1 = H * .44, H * .76
    slope = 1.05 if v.shape == "slim" else .75
    spots = {1: [(slope, slope + .85)], -1: []}                       # windows: (from, to) on each side
    spots[1] += [(L * .46, L * .46 + .70)] if L > 4.2 else []
    spots[1] += [(L - 1.45, L - .55)] if L > 5.2 else []
    spots[-1] = [q for q in [(slope, slope + .85), (L * .42, L * .42 + .55), (L - 1.35, L - .55)] if (q[1] < dd - .10 or q[0] > dd + dw + .10) and q[1] < L - .3]
    for q, got in spots.items():                                      # (on a short one some would lie over each other)
        spots[q] = [w for k, w in enumerate(got) if all(w[0] > b + .12 or w[1] < a - .12 for a, b in got[:k])]
    seg = _seg(s, 5)
    holes = {q: [*a, *(K.hole(b, c, z0, z1, .07, seg) for b, c in spots[q])] for q in spots}
    holes[-1].append(K.hole(dd, dd + dw, .06, dh, .09, seg))
    outline = [*line]
    K.sides(s, "CARAVAN WALL", "body", outline, w, t, holes[1], holes[-1])
    K.bent(s, "CARAVAN ROOF", "body", line, w - 2 * t, t)
    K.edging(s, "CARAVAN EDGE", "alu" if v.shape != "round" else "chrome", line, w, .014)
    mid, r = w / 2 - v.tyre_w - .10, v.tyre_r + .05                   # the floor, open where the wheels stand
    s.box("CARAVAN FLOOR", "wood", (.05, L - .05), (-mid, mid), (-.02, .012), .002, 0)
    for b, c in ((.05, v.axles[0] + v.ahead - r), (v.axles[-1] + v.ahead + r, L - .05)):
        s.box("CARAVAN FLOOR", "wood", (b, c), (mid, w / 2 - t), (-.02, .012), .002, 0, both=True)
    K.wheel_boxes(s, v, w - .02, .07, "black")
    K.guard_lips(s, v, w, "body" if v.shape == "round" else "grey", .05)
    if v.look == "ribbed" and s.near:                                 # hammered sheet with lines pressed along it
        for z in (.16, .30, H * .82, H * .87):
            for q in (1, -1):
                at, cuts = .25 if z < 1 else 1.05, sorted([axles] * (z < .4) + [(dd - .05, dd + dw + .05)] * (q < 0))
                for b, c in [*cuts, (L - .25, L)]:
                    if b - at > .1:
                        s.box("CARAVAN RIB", "body", (at, b), K.span(q, w / 2, w / 2 + .007), (z - .012, z + .012), .003, 0)
                    at = max(at, c)
    band = {"plain": (), "band": ((z0 - .24, z0 - .10, "grey"),), "ribbed": ((z0 - .20, z0 - .13, "trim"),)}[v.look]
    for lo, hi, m in band:
        for q in (1, -1):
            at, cuts = .10, [(dd - .02, dd + dw + .02)] if q < 0 else []
            for b, c in [*cuts, (L - .08, L)]:
                if b - at > .1:
                    s.box("CARAVAN BAND", m, (at, b), K.span(q, w / 2 - .001, w / 2 + .0015), (lo, hi), 0, 0)
                at = max(at, c)
    for q in spots:
        for b, c in spots[q]:
            K.window(s, q, w / 2, b, c, z0, z1, r=.07, out=.022)
    K.side_leaf(s, "door", -1, w / 2, dd, dd + dw, .06, dh, hinge="rear", far=165.0, r=.09, glass=(dd + .14, dd + dw - .14, dh * .60, dh * .82))
    if s.near:                                                        # lights at the door, the rail an awning hangs in, the service flaps
        s.box("DOOR LAMP", "white_lamp", (dd + dw + .10, dd + dw + .28), (-w / 2 - .035, -w / 2), (dh - .12, dh - .07), .010)
        s.box("SERVICE FLAP", "plate_white", (L - .62, L - .22), K.span(1, w / 2 - .001, w / 2 + .010), (.24, .58), .008)
        s.box("SERVICE FLAP", "plate_white", (axles[1] + .05, axles[1] + .30), K.span(1, w / 2 - .001, w / 2 + .010), (.30, .52), .008)
        s.tube("GRAB RAIL", "alu", [(dd + dw + .05, -w / 2, .75), (dd + dw + .05, -w / 2 - .05, .80), (dd + dw + .05, -w / 2 - .05, 1.10), (dd + dw + .05, -w / 2, 1.15)], .011, 8)
        for y in (-w * .32, w * .32):                                 # handles to push it by hand
            s.tube("PUSH HANDLE", "black", [(L - .005, y - .09, .52), (L + .05, y - .09, .52), (L + .05, y + .09, .52), (L - .005, y + .09, .52)], .012, 8)
    nose = K.grown(line, .004)                                        # a window in the slope at the front, one in the rear wall
    k = [i for i, (d, z) in enumerate(nose) if d < L / 2 and H * .46 < z < H * .78]
    if len(k) > 1 and v.shape != "round" or v.shape == "round":
        lo, hi = (nose[k[0]], nose[k[-1]]) if len(k) > 1 else ((-.01, H * .50), (.10, H * .74))
        n = 6 if s.near else 2
        P = [np.interp(np.linspace(lo[1], hi[1], n), nose[:len(nose) // 2, 1], nose[:len(nose) // 2, 0]), np.linspace(lo[1], hi[1], n)]
        K.bent(s, "FRONT WINDOW", "smoke", list(zip(*P)), w * .78, -.012)
        if s.near:
            K.bent(s, "WINDOW RUBBER", "black", list(zip(*P)), w * .78 + .05, -.004)
    s.box("REAR WINDOW", "smoke", (L - .012, L + .012), (-w * .34, w * .34), (H * .50, H * .76), .010, 1) if v.shape != "slim" else None
    # on the roof: a hatch and a chimney
    for d in ((L * .55,) if L < 5 else (L * .40, L * .72)):
        s.box("ROOF HATCH", "white_lamp", (d - .22, d + .22), (-.22, .22), (H - .01, H + .055), .025, 2 if v.close else 1)
    s.add(revolve("ROOF VENT", "plate_white", [(0, .09), (.05, .085), (.06, .05), (.035, .045), (.035, 0), (0, 0)], v.pick(16, 10, 5), "z").moved(t=(s.x(L * .30), w * .30, H - .005)))
    # over the drawbar: a cover, under it the gas bottles
    s.box("GAS BOX", "body", (-.52, -.01), (-w * .22, w * .22), (.02, .56), .05, 3 if v.close else 1)
    if s.near:
        s.box("GAS BOX LID", "body", (-.535, .0), (-w * .22 - .012, w * .22 + .012), (.53, .60), .025, 2)
        s.box("DOOR HANDLE", "black", (-.545, -.53), (-.06, .06), (.46, .50), .006)
    g = K.GROUND(v)
    if v.steadies == "down":
        s.box("STEP TREAD", "black", (dd + .06, dd + dw - .06), (-w / 2 - .36, -w / 2 - .06), (g + .20, g + .225), .008)
        for d in (dd + .10, dd + dw - .10):
            s.tube("STEP SIDE", "black", [(d, -w / 2 - .38, g + .01), (d, -w / 2 - .33, g + .20), (d, -w / 2 - .09, g + .20), (d, -w / 2 - .04, g + .01)], .012, 6)
    K.steadies(s, .30, L - .30, w / 2 - .22, -.03, g)
    if s.near:                                                        # inside: benches with a table in front, a kitchen, a bed behind
        c = w / 2 - t
        s.box("CARAVAN BED", "seat", (L - 1.25 if dd + dw < L - 1.3 else .55, L - .10 if dd + dw < L - 1.3 else 1.35), (-c + .03, c - .03), (.36, .50), .04, 2 if v.close else 1)
        s.box("CARAVAN BENCH", "wood", (.40, 1.35), (c - .62, c - .02), (.012, .38), .004, 0)
        s.box("CARAVAN KITCHEN", "plate_white", (dd - .10, dd + dw + .10), (c - .52, c - .02), (.012 if axles[0] > dd + dw or axles[1] < dd else .30, .86), .006, 0)
        s.box("CARAVAN WORKTOP", "wood", (dd - .12, dd + dw + .12), (c - .55, c - .01), (.86, .89), .004)
        s.box("CARAVAN CUPBOARD", "wood", (.9, L - .4), (c - .32, c - .02), (H - .42, H - .10), .006, 0)
    return s.ready([(.1, L, w / 2, 0, H * .62), (.45, L - .08, w / 2, H * .62, H)])


_CARAVAN_AWAY = {("doors", "door"): {"door": 1.0}, **K.STEADY_AWAY}
_legs_down = lambda v: v.steadies == "down"                            # noqa: E731
_lie = lambda v, n: math.sqrt(max(.01, n * n - min(n, v.floor) ** 2))  # noqa: E731

MODULES = (
    Body("car_closed", "Closed box behind a car", G.opens(_BOX_AWAY)(car_closed), weight=.3, asks=("long", "wide", "height", "floor"), height=(.80, 2.20, .01, 1.55), high=lambda v: v.height + .01, dense=.45, needs=OWN,
         fields=(_opt("look", "Walls", ("panel", "Panels with aluminium edges", 2), ("smooth", "Smooth, one colour", 1)), _opt("nose", "Front", ("flat", "Straight", 2), ("round", "Rounded", 1)), _opt("rear", "At the rear", ("two", "Two doors", 2), ("ramp", "A ramp", 1), ("flap", "A flap that swings up", 1)),
                 _opt("side", "Side door", ("no", "None", 2), ("yes", "One, on the right", 1)), Number("door_at", "Side door, from the front", .2, 5.0, .05, "m")),
         states=(_SHUT("doors", "Doors", ("rear", "Rear open", 0), ("side", "Side door open", 0), ("all", "All open", 0)),), away=_BOX_AWAY, special=lambda v: v.doors != "shut",
         back=lambda v: _lie(v, v.height - .1) + .04 if v.doors in ("rear", "all") and v.rear == "ramp" else v.height - .1 if v.doors in ("rear", "all") and v.rear == "flap" else .06, aside=lambda v: .80 if v.doors in ("side", "all") else .06 if v.doors == "rear" else .012, mass=lambda v: .02 + .06 * v.long,
         moving={"door_rl": "Rear door, left", "door_rr": "Rear door, right", "ramp": "Ramp", "flap_rear": "Rear flap", "board_rear": "Rear board", "door_side": "Side door"}),
    Body("horse", "Horse trailer", G.opens(_HORSE_AWAY)(horse), weight=.3, asks=("long", "wide", "height", "floor"), height=(1.95, 2.40, .01, 2.18), high=lambda v: v.height + .03, dense=.40, needs=OWN,
         fields=(_opt("look", "Sides", ("alu", "Aluminium planks", 2), ("wood", "Brown plywood", 1), ("plain", "Smooth", 1)), _opt("front", "At the front", ("door", "A door on the right", 2), ("ramp", "A second ramp on the right", 1)), _opt("top", "Above the ramp", ("cloth", "A rolled cloth", 1), ("doors", "Two small doors", 1))),
         states=(_SHUT("doors", "Doors and ramps", ("rear", "Rear ramp down", 0), ("all", "All open", 0)),), away=_HORSE_AWAY, special=lambda v: v.doors != "shut", back=lambda v: _lie(v, v.height * .6) + .06 if v.doors != "shut" else .06,
         aside=lambda v: (1.75 if v.front == "ramp" else .62) if v.doors == "all" else .76 if v.doors == "rear" and v.top == "doors" else .02, mass=.45,
         moving={"ramp": "Rear ramp", "door_top_l": "Small door, left", "door_top_r": "Small door, right", "door_front": "Front door", "ramp_front": "Front ramp"}),
    Body("hut", "Site hut", G.opens(_HUT_AWAY)(hut), weight=.3, asks=("long", "wide", "height", "floor"), height=(2.10, 2.45, .01, 2.25), dense=.25, needs=OWN,
         fields=(_opt("use", "Used as", ("mess", "A hut to eat and get changed", 3), ("welfare", "A welfare unit with its own power", 1), ("toilet", "Toilets", 1)), _opt("look", "Walls", ("metal", "Folded sheet", 2), ("smooth", "Smooth panels", 1), ("wood", "Boards, older", 1)),
                 _opt("shutters", "Shutters", ("yes", "Yes", 2), ("no", "No", 1)), Number("door_at", "Door, from the front", .2, 6.0, .05, "m")),
         high=lambda v: v.height + (.62 if v.use == "mess" else .38 if v.use == "welfare" else .14), states=(_SHUT("doors", "Door and shutters", ("shutters", "Shutters up", 0), ("door", "Door open", 0), ("all", "All open", 0)), K.STEADIES), away=_HUT_AWAY,
         special=lambda v: v.doors != "shut" or _legs_down(v), aside=lambda v: .98 if v.doors != "shut" else .85 if _legs_down(v) else .08, back=lambda v: .12, mass=lambda v: .25 + .19 * v.long,
         moving={"door": "Door", "shutter_back": "Shutter, left side", **{f"shutter_{k}": f"Shutter {k}" for k in range(1, 6)}, **K.STEADY_NAMES}),
    Body("caravan", "Caravan", G.opens(_CARAVAN_AWAY)(caravan), weight=.3, asks=("long", "wide", "height", "floor", "axles", "ahead", "tyre_r", "tyre_w"), height=(1.70, 2.25, .01, 2.05), high=lambda v: v.height + .10, dense=.05, needs=(*OWN, ("wheel_room", "Its wheels stand in boxes of the body: choose that axle")),
         fields=(_opt("shape", "Shape", ("slim", "Sloped at the front", 3), ("square", "Upright, roomy", 1), ("round", "Round, an older one", 1)), _opt("look", "Outside", ("plain", "Smooth and plain", 2), ("band", "With a grey band", 2), ("ribbed", "Sheet with pressed lines", 1)),
                 Number("door_at", "Door, from the front", .6, 7.0, .05, "m")),
         states=(_SHUT("doors", "Door", ("door", "Open", 0)), K.STEADIES), away=_CARAVAN_AWAY, special=lambda v: v.doors != "shut" or _legs_down(v), aside=lambda v: .66 if v.doors != "shut" else .40 if _legs_down(v) else .035, back=lambda v: .06, mass=lambda v: .25 + .17 * v.long,
         usual={"axle": "inside"}, moving={"door": "Door", **K.STEADY_NAMES}),
)
