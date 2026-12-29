"""A suction pipe on a dredger's side deck (task 0890e2): the pipe with its pump, joint and draghead, the frames that put it over the side, their winches, the rails it goes down by. Drawn as it is
asked for: on its rests, over the side, or digging; from there every part can be moved. Shapes: ``dredge_gear.py``."""
import math

import numpy as np

from .. import dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from .deck_things import SIDE, X

E = np.array
G = "On deck"
STRIP = 5.6                                                             # its strip of deck, by the size of its gear
REST = 4.6                                                              # the pipe's middle over the deck
BIG = 1.24                                                              # the frame over the slide carries most: so much larger than the others


def sizes(v) -> dict:
    """Everything the shape and the rooms need: where the pipe hangs, how it slopes, where its frames stand."""
    k, W, L = v.size, STRIP * v.size, v.long
    xt = v.bed_ / 2 - 4.5 * k
    y, z = W / 2 - 1.55 * k, REST * k
    out = W / 2 + .42 * k - (y - 1.50 * k - .30 * k)                    # until the slide's plate stands before the ship's side
    low = -(v.tall + .55 * v.draught)                                   # the opening in her side
    a = 0.0
    if v.state == "dig":
        a = math.degrees(math.asin(float(np.clip((v.depth_to + low + v.tall) / (L + 1.4 * k), .05, .82))))
    at = (xt, y + (out if v.state != "deck" else 0), z if v.state != "dig" else low)
    long = L > 62 * k
    holds = [q * L for q in ((.335, .63, .94) if long else (.40, .92))]
    return {"k": k, "W": W, "L": L, "xt": xt, "y": y, "z": z, "out": out, "low": low, "a": a, "at": at, "swing": D.swing_for(k, W, out) if v.state != "deck" else 0.0, "most": D.swing_for(k, W, out), "holds": holds, "mid": L * (.505 if long else .62), "pump": (4.2 * k, 12.2 * k) if long else (3.6 * k, 10.0 * k)}


class _V:
    """The module's values with the two numbers its shape goes by."""

    def __init__(self, v):
        self.size, self.long, self.tall, self.draught, self.state, self.depth_to = v.size, v.long, v.tall, v.draught, v.state, v.depth
        self.bed_ = length(v)


def length(v) -> float:
    return v.long + 9.9 * v.size


def _make(v):
    q = sizes(_V(v))
    k, W, L, xt = (q[n] for n in ("k", "W", "L", "xt"))
    parts, many, moves = [], [], {}
    at, a = E(q["at"], float), q["a"]
    y_in = -W / 2
    # ---- the frames: one over the slide, the others over the pipe's rings
    places = [(xt, 1.35)] + [(xt - s, 1.0) for s in q["holds"]]
    big = (-W / 2, W / 2 + 1.55 * (BIG - 1) * k)
    for i, (x, heavy) in enumerate(places):
        n = f"pipe_frame_{i + 1}"
        kf, wf = (k, W) if i else (k * BIG, big)
        pin, now, most = D.frame_line(kf, wf)[0], D.swing_for(kf, wf, q["out"]) if v.state != "deck" else 0.0, D.swing_for(kf, wf, q["out"])
        parts += D.frame(x, kf, wf, n, now, heavy)
        moves[n] = Move((x, *pin), (-1, 0, 0), "turn", -now, most + 4 - now, title=f"Pipe frame {i + 1}")
        xw = x - 7.2 * k if i == 0 else x + (6.9 * k if i < len(places) - 1 or len(places) < 4 else 7.4 * k)
        w = 1 if i == 0 else -1
        parts += D.hoist_winch(xw, y_in + 1.75 * k, k * .92, w)
        if not K.light():                                              # from the drum to the wheel at the frame's pin
            parts += [D.tube("HOIST ROPE", "steel", [(xw + w * .3 * k, y_in + 1.75 * k, 1.78 * k), (x - w * .75 * k, pin[0] - .30 * k, 1.10 * k)], .032, 5), *D.wheel(x - w * .75 * k, pin[0] - .30 * k, .72 * k, .36 * k, .06 * k, along="y"),
                      PL.slab("SHEAVE FOOT", D.C, x - w * .75 * k - .4 * k, x - w * .75 * k + .4 * k, pin[0] - .62 * k, pin[0] + .02, 0, .10, .01)]
            parts += [PL.slab("SHEAVE FOOT", D.C, x - w * .75 * k - .16 * k, x - w * .75 * k + .16 * k, pin[0] - .30 * k + s * .24 * k - .03, pin[0] - .30 * k + s * .24 * k + .03, 0, .95 * k, .01) for s in (-1, 1)]
    # ---- the slide and the rails in her side
    bottom = q["low"] - 2.4 * k
    parts += [p.moved(t=at, node="pipe_slide") for p in D.elbow(k, "pipe_slide")]
    face = W / 2 + .02
    for s in (-1, 1):
        parts.append(PL.slab("SLIDE RAIL", "steel", xt + s * 1.60 * k - .30 * k, xt + s * 1.60 * k + .30 * k, face - .8, face + .10 * k, bottom, .9 * k, .02))
        parts.append(PL.slab("SLIDE RAIL", D.C, xt + s * 1.60 * k + s * .06 * k - .10 * k, xt + s * 1.60 * k + s * .06 * k + .10 * k, face - .1, face + .30 * k, bottom, .9 * k, .02))
    parts.append(PL.slab("SUCTION INLET", "shell", xt - 1.5 * k, xt + 1.5 * k, face - 1.6, face + .03, bottom, -.3, .02))
    if not K.light():
        parts += [D.cyl("SUCTION INLET", "dark", (xt, face - .2, q["low"]), (xt, face + .06, q["low"]), .80 * k, 30), D.cyl("SUCTION INLET", "steel", (xt, face - .2, q["low"]), (xt, face + .045, q["low"]), 1.0 * k, 34)]
        parts += [PL.slab("SLIDE STOP", D.C, xt - 1.9 * k, xt + 1.9 * k, face - .1, face + .24 * k, bottom - .3 * k, bottom, .02)]
    # ---- the pipe: from the slide to the joint, from the joint to the head
    m, end = q["mid"], L
    n1, n2, n3 = "pipe_upper", "pipe_lower", "draghead"
    p0, p1 = q["pump"]
    up = D.knee_bend(k, n1) + D.pipe_run(2.0 * k, p0, k, n1) + D.pump(p0, p1, k, n1) + D.pipe_run(p1, m - 1.3 * k, k, n1)
    down = D.joint(m, k, n1, n2) + D.pipe_run(m + 1.3 * k, end - .2 * k, k, n2)
    for s in q["holds"]:
        (up if s < m else down).extend(D.eye(s, k, n1 if s < m else n2))
    R = D.about((0, -1, 0), a)
    parts += [p.moved(R, at, node=p.node) for p in (*up, *down)]
    mid_at, end_at = at + R @ E([-m, 0, 0]), at + R @ E([-end, 0, 0])
    head = D.draghead(k, n3)
    parts += [p.moved(D.about((0, -1, 0), a * .97), end_at, node=n3) if a == 0 else p.moved(None, end_at, node=n3) for p in head]
    # ---- the ropes from the frames to the pipe
    if v.wires == "yes":
        for i, (x, _h) in enumerate(places):
            h = D.head_at(x, k, W, q["swing"]) if i else D.head_at(x, k * BIG, big, D.swing_for(k * BIG, big, q["out"]) if v.state != "deck" else 0.0)
            s = 0.0 if i == 0 else q["holds"][i - 1]
            b = at + E([0, 0, 2.05 * k]) if i == 0 else at + R @ E([-s, 0, 1.42 * k])
            parts += D.rope(h, b, k * (.9 if i else 1.0), "pipe_slide" if i == 0 else n1 if s < m else n2)
    drop = REST * k - q["low"]
    done = q["out"] if v.state != "deck" else 0.0
    sunk = drop if v.state == "dig" else 0.0
    moves["pipe_out"] = Move(tuple(at), (0, 1, 0), "slide", -done, q["out"] - done, title="Suction pipe: over the side")
    moves["pipe_slide"] = Move(tuple(at), (0, 0, -1), "slide", -sunk, drop - sunk, on="pipe_out", title="Suction pipe: down her side")
    moves[n1] = Move(tuple(at), (0, -1, 0), "turn", -a, 55 - a, on="pipe_slide", title="Suction pipe: slope")
    moves[n2] = Move(tuple(mid_at), (0, -1, 0), "turn", -12, 12, on=n1, title="Suction pipe: lower half")
    moves[n3] = Move(tuple(end_at), (0, -1, 0), "turn", -50, 15, on=n2, title="Draghead")
    if not K.light():
        parts += _fixed(v, q, many)
    return PL.trimmed(Model(S._joined(parts), moves=moves, many=K.gather(many)))


def _fixed(v, q, many) -> list:
    """What stands on the deck under it: rests with rubber, a spring for the head's rope, the jet water's hose, posts with lamps, valves, a walk."""
    k, W, L, xt, y, z = (q[n] for n in ("k", "W", "L", "xt", "y", "z"))
    out, r = [], .55 * k
    for s in ((q["pump"][1] + 2.5 * k), q["mid"] + 5.0 * k, L - 5.2 * k):
        x = xt - s
        top = z - r
        out += [D.beam("PIPE REST", D.C, (x, y + g * 1.05 * k, 0), (x, y + g * .62 * k, top - .15 * k), .30 * k, .30 * k) for g in (-1, 1)] + [PL.slab("PIPE REST", D.C, x - .22 * k, x + .22 * k, y - 1.0 * k, y + 1.0 * k, top - .45 * k, top - .12 * k, .03), PL.slab("PIPE REST PAD", "rubber", x - .24 * k, x + .24 * k, y - .55 * k, y + .55 * k, top - .13 * k, top + .02, .02)]
        out += [K.side("PIPE REST CHEEK", D.C, [(x - .2 * k, top - .2 * k), (x + .2 * k, top - .2 * k), (x + .14 * k, top + .34 * k), (x - .14 * k, top + .34 * k)], y + g * .80 * k - .06 * k, y + g * .80 * k + .06 * k) for g in (-1, 1)]
    # the spring: two rams upright with a wheel on them, so that the head stays on the ground when she heaves
    x = xt - q["holds"][-1] + 4.1 * k
    yy = -W / 2 + .75 * k
    out += [D.cyl("SWELL RAM", D.C, (x + g * .42 * k, yy, 0), (x + g * .42 * k, yy, 4.4 * k), .27 * k, 22) for g in (-1, 1)] + [D.cyl("SWELL ROD", "chrome", (x + g * .42 * k, yy, 4.4 * k), (x + g * .42 * k, yy, 5.7 * k), .17 * k, 16) for g in (-1, 1)]
    out += [PL.slab("SWELL HEAD", D.C, x - .75 * k, x + .75 * k, yy - .30 * k, yy + .30 * k, 5.65 * k, 5.95 * k, .03), *D.wheel(x, yy, 6.35 * k, .46 * k, .07 * k, along="y")] + [PL.slab("SWELL HEAD", D.C, x - .20 * k, x + .20 * k, yy + g * .22 * k - .03, yy + g * .22 * k + .03, 5.9 * k, 6.7 * k, .01) for g in (-1, 1)]
    out += [D.cyl("SWELL BOTTLE", "gear", (x - 1.4 * k - .55 * k * i, yy, .1), (x - 1.4 * k - .55 * k * i, yy, 2.9 * k), .22 * k, 16, bevel=.06) for i in range(3)] + [PL.slab("SWELL RACK", D.C, x - 2.9 * k, x - 1.1 * k, yy - .30 * k, yy + .30 * k, h * k, (h + .10) * k, .01) for h in (.7, 2.2)]
    # jet water: a stand of pipe out of the deck and its hose to the slide
    if v.state == "deck":
        x = xt + 2.35 * k
        out += [D.tube("JET STAND", D.W, [(x, -W / 2 + 1.2 * k, 0), (x, -W / 2 + 1.2 * k, 6.3 * k), (x, -W / 2 + 1.7 * k, 7.0 * k)], .24 * k, 16, spline=3)]
        out.append(D.tube("JET HOSE", "rubber", [(x, -W / 2 + 1.7 * k, 7.0 * k), (x, -W / 2 + 2.6 * k, 7.2 * k), (x + .1 * k, -W / 2 + 3.2 * k, 5.6 * k), (x - .4 * k, y - .6 * k, 4.4 * k), (x - 1.0 * k, y - .7 * k, 4.9 * k)], .22 * k, 14, spline=5))
        out += [D.beam("JET STAY", D.C, (x + .9 * k, -W / 2 + .5 * k, 0), (x, -W / 2 + 1.2 * k, 5.0 * k), .16 * k, .16 * k)]
    # what lies along the deck: pipes for oil and water on their blocks, valve boxes, lamps on posts, hoses on a reel
    x0, x1 = xt - L - 1.0 * k, xt - 3.4 * k
    for j, (r_, mat) in enumerate(((.09, "red"), (.06, "gear"), (.06, "gear"), (.12, "casing"))):
        out.append(D.tube("DECK PIPE", mat, [(x0, -W / 2 + .20 + .20 * j, .30), (x1, -W / 2 + .20 + .20 * j, .30)], r_, 8))
    out += [PL.rbox("PIPE BLOCK", "gear", (.12, .9, .20), (x, -W / 2 + .5, .10), 0, 0) for x in np.arange(x0 + 1, x1, 4.8) if not PL.plain()]
    taken = [xt - s for s in (0.0, *q["holds"])]
    free = lambda x, d: all(abs(x - t) > d * k for t in taken)          # noqa: E731
    for i, x in enumerate(np.arange(x0 + 3.0, x1 - 2.0, 9.6)):
        if free(x, 3.4):
            out += [D.tube("LAMP POST", "crane", [(x, -W / 2 + .12, 0), (x, -W / 2 + .12, 5.4 * k)], .07, 8), PL.rbox("DECK LAMP", "gear", (.42, .24, .20), (x, -W / 2 + .30, 5.4 * k), .03, 1), PL.slab("DECK LAMP", "white", x - .16, x + .16, -W / 2 + .22, -W / 2 + .38, 5.4 * k - .12, 5.4 * k - .10, 0)]
            out += S.cabinet((x + 1.0, -W / 2 + .22, .05), (.8, .35, 1.25), 90, ("white", "red", "casing")[i % 3])
    many += [("bitts", {"high": round(.7 * k, 1)}, [(xt - q["mid"] + 9.0 * k * g, W / 2 - .75, 0, 0.0) for g in (-1, 1) if free(xt - q["mid"] + 9.0 * k * g, 3.4)])]
    return out


def _rooms(v):
    q = sizes(_V(v))
    k, W, xt, L = q["k"], q["W"], q["xt"], q["L"]
    l = length(v) / 2
    out = [(-l, l, -W / 2, W / 2 + .50 * k, 0, 7.6 * k)]
    lean = q["out"] + 1.2 * k if v.state != "deck" else .1
    for s in (0.0, *q["holds"]):
        w, g = (1.75 * k, 1) if s else (2.4 * k, BIG)
        out.append((xt - s - w, xt - s + w, -W / 2, W / 2 + lean, 6.0 * k, 12.6 * g * k))
    out.append((xt - 2.2 * k, xt + 2.2 * k, W / 2 - .4, W / 2 + .5 * k, q["low"] - 2.8 * k, 1.0 * k))
    if v.state != "deck":
        a = math.radians(q["a"])
        x, y, z = q["at"]
        n = 1 if v.state == "out" else 6
        for i in range(n):
            s0, s1 = (L + 5 * k) * i / n, (L + 5 * k) * (i + 1) / n
            out.append((x - s1 * math.cos(a) - .4 * k, x - s0 * math.cos(a) + 1.8 * k, W / 2, y + 1.9 * k, z - s1 * math.sin(a) - 1.9 * k, z - s0 * math.sin(a) + (2.6 if i else 4.2) * k))
    return tuple(out)


def _mass(v):
    k = v.size
    return 1.15 * v.long * k ** 2 + (95 + 40) * k ** 3 + 38 * k ** 2 * (3 if v.long > 62 * k else 2)


MODULE = Thing("suction_pipe", "Suction pipe with its frames", _make, normal=5.0, fine=5.4, where="edge", most=2, likes=1.0, ships=(65, 240), over=True, asks=("tall", "draught"), size=lambda v: (length(v), STRIP * v.size, 12.6 * BIG * v.size), rooms=_rooms, mass=_mass, high=lambda v: 3.6 * v.size, far="crane",
               fields=(X, SIDE, Number("long", "Length of the pipe", 18, 160, .5, "m", True, G), Number("size", "Size of its gear", .5, 1.4, .01, "", True, G), Field("state", "Where it is", (Option("deck", "On its rests"), Option("out", "Over the side"), Option("dig", "Digging")), True, G),
                       Number("depth", "Digs to, below the water", 8, 155, .5, "m", True, G), Field("wires", "Its ropes", (Option("yes", "Shown: it hangs still"), Option("no", "None: to move it in a film")), True, G)),
               auto={"long": lambda f: float(np.clip(min(.50 * f["length"], .75 * f["length"] - 24), 24, 120)), "size": lambda f: float(np.clip((f["length"] / 192) ** .60, .55, 1.1)), "depth": lambda f: round(float(np.clip(.27 * f["length"], 14, 60)), 1)})
