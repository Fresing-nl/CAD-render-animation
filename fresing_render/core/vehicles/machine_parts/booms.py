"""A telehandler's boom (task 0891a): two to seven sections that slide out, the head that stays level, its cylinders and hoses.

The first section is as long as the machine has room for (``Plan.face`` = where the forks' front face is, lowered); "Lifts to" says how far the
others come out. Each section is smaller than the one it slides in, and enough of it stays inside at the far end.
"""
from __future__ import annotations

from dataclasses import replace

from . import telehandler_17 as T17
from ._kit import back_of, hooks_at, SIDE, Arm, Bench, Field, Model, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, box_tube, hose, math, np, pinned, plate, rbox, rounded, tube  # noqa: F401

LOW, HIGH = -4.0, 75.0
UNDER = .30                             # the forks' underside below the head's pin
NOSE, PIN = .16, .31                    # the head's pin beyond the last section's end
WORDS = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven"}


def scale(v) -> float:
    return max(.75, min(1.7, (v.lifts / 4.0) ** .4))


def base_size(v) -> tuple:
    s = scale(v)
    return round(.40 * s, 3), round(.32 * s, 3), s                    # the first section, high and wide


def step(v, n) -> tuple:
    """How much smaller each section is, and its wall."""
    h, _w, s = base_size(v)
    d = min(.050 * s, (h - .16 * s) / max(n - 1, 1))
    return d, max(.006, d * .24)


def sizes(v, n) -> dict:
    """Lengths along the boom with everything in: {"first", "tail" (where each begins), "end" (where each ends), "nose", "drop"}."""
    x, _y, z = v.arm
    a = math.radians(LOW)
    nose, fx = .42 + .20 * (scale(v) - .75), v.face - .30 - x         # the head's pin stands under the boom's end: forward by fx, .42 above the road
    drop = max(.55, min((z - .42) * math.cos(a) + fx * math.sin(a), 1.45))
    end = (fx - drop * math.sin(a)) / math.cos(a) - PIN
    first = end - nose - .07 * (n - 2)
    return {"first": first, "nose": nose, "drop": drop, "tail": [-.12] + [.10 + .05 * k for k in range(1, n)], "end": [first + .07 * k for k in range(n - 1)] + [end], "a": a}


def way(v, n) -> float:
    """The most one section can slide out of the one before it."""
    q = sizes(v, n)
    return min(q["end"][k - 1] - q["tail"][k] - max(.12 * q["first"], .36) for k in range(1, n))


def tip(v, n, out, angle) -> tuple:
    q, (x, _y, z), a = sizes(v, n), v.arm, math.radians(angle)
    end = q["end"][-1] + PIN + out
    return x + end * math.cos(a) + q["drop"] * math.sin(a), z + end * math.sin(a) - q["drop"] * math.cos(a)


def highest(v, n) -> float:
    return tip(v, n, way(v, n) * (n - 1), HIGH)[1] - UNDER


def work(v):
    if T17.finished(v):
        return T17.work(v)
    bad, want, n = [], v.height, None if v.sections == "auto" else int(v.sections)
    usual = dict(v.n).get("lift") or 1.55 * (v.face - v.arm[0]) + 1.0
    if want is None:
        want = np.floor(min(highest(v, n) if n else usual, highest(v, n or 7)) * 10 + 1e-6) / 10
    fits = [k for k in range(2, 8) if highest(v, k) >= want - .005]
    if n is None:
        n = fits[0] if fits else 7
    if highest(v, n) < want - .005:
        more = f"take {WORDS[fits[0]].lower()}" if fits and fits[0] > n else f"at most {highest(v, 7):.1f} m with this length of machine" if not fits else "take more"
        bad.append((f"{WORDS[n]} sections do not reach {want:g} m: {more}", ("height", "sections")))
        want = np.floor(highest(v, n) * 10) / 10
    least = tip(v, n, .05 * (n - 1), HIGH)[1] - UNDER
    if want < least - .005:
        bad.append((f"This boom reaches {least:.1f} m with hardly anything slid out: it cannot be made for {want:g} m", ("height",)))
        want = np.ceil(least * 10) / 10
    out = max(.05 * (n - 1), min(way(v, n) * (n - 1), (want + UNDER - tip(v, n, 0.0, HIGH)[1]) / math.sin(math.radians(HIGH))))
    return {"height": round(float(want), 3), "sections": str(n), "out": round(float(out), 3)}, bad


def settled(v) -> tuple:
    n = int(v.sections) if v.sections != "auto" else int(work(v)[0]["sections"])
    return n, work(v)[0]["out"]


def foot_at(first, h, s, least=0.0) -> float:
    """Where the lifting cylinder stands, as a share of the first section: as far forward as one or two rods still lift it all the way; not before ``least``."""
    c, d = .56 * first, h / 2 + .06 * s                               # its upper pin, from the boom's
    for f in (.33, .30, .27, .24, .21, .18):
        ends = [math.dist((c * math.cos(a) + d * math.sin(a), c * math.sin(a) - d * math.cos(a)), (f * first, -h / 2 - .52 * s)) for a in np.radians([LOW, 0, HIGH])]
        if max(ends) < 2.25 * min(ends):
            break
    return max(f, least)


def rig(v, base) -> Rig:
    if T17.finished(v):
        return T17.rig(v, base, MOVES)
    (n, out), (x, y, z) = settled(v), v.arm
    q, (h, w, s), (d, t) = sizes(v, n), base_size(v), step(v, n)
    each = out / (n - 1)
    nodes = [Node("boom", "Boom", base, (x, y, z), "y", lambda p, at: p["raise"])]
    puts, marks = [], [("boom", (x, y, z + h / 2))]
    for k in range(n):
        name = "boom" if k == 0 else f"boom_{k + 1}"
        if k:
            nodes.append(Node(name, f"Boom, section {k + 1}", "boom" if k == 1 else f"boom_{k}", (x + q["tail"][k], y, z), "slide", lambda p, at: p["extend"] / (n - 1), (1.0, 0.0, 0.0)))
        hh, ww = h - k * d, w - k * d * .9
        long = q["end"][k] - q["tail"][k]
        puts.append(Put("boom_section", {"long": round(long, 4), "high": round(hh, 4), "wide": round(ww, 4), "thick": round(t, 4), "part": 0 if k == 0 else 2 if k == n - 1 else 1, "drop": round(q["drop"], 4) if k == n - 1 else 0.0,
                                         "bore": round(-q["tail"][0], 3) if k == 0 else 0.0}, name, (x + q["tail"][k], y, z), "arm"))
        if k == n - 1:
            marks += [(name, (x + q["end"][k] + .15, y, z + hh / 2)), (name, (x + q["end"][k] + .36, y, z + hh * .1))]
        marks.append((name, (x + q["end"][k] - (.12 if k == n - 1 else 0), y, z + hh / 2)))
    last, end, ww = f"boom_{n}", q["end"][-1], w - (n - 1) * d * .9
    pin = (x + end + PIN, y, z - q["drop"])
    nodes.append(Node("head", "Head", last, pin, "y", lambda p, at: p["tip"] - p["raise"]))
    fx, fz = .30, -UNDER                                                # from the pin to the forks' face and underside, level
    puts.append(Put("fork_head", {"wide": round(ww, 4), "high": round(hooks_at(v)[2] + .06, 3), "long": round(fx - back_of(v), 4), "bend": round(hooks_at(v)[0] + .06, 3)}, "head", pin, "arm"))
    rams = [Ram("raise", "Lifting cylinder", (base, (x + foot_at(q["first"], h, s, (v.seat[0] - v.room[0] / 2 + .10 + .09 * s - x) / q["first"] if v.ring else 0.0) * q["first"], y, z - h / 2 - .52 * s)), ("boom", (x + .56 * q["first"], y, z - h / 2 - .06 * s)), .075 * s),
            Ram("tip", "Tipping cylinder", (last, (x + end - .02, y, z - (h - (n - 1) * d) * .12 - .16 * q["drop"])), ("head", (pin[0] + .10, y, pin[2] + .17)), min(.045 * s, (ww * .40 - .022) / 1.12))]
    puts += [Put("ram_ears", {"r": round(.075 * s, 4), "high": round(.06 * s, 4), "wide": round(w, 4)}, "boom", (x + .56 * q["first"], y, z - h / 2 - .06 * s), "arm")]
    lines = [hose(f"boom_hose_{k + 1}", "Hose to the boom", base, (base, (x + .16, y - (w * .5 + .13 + .03 * k), z - h * .5 - .30 * s)), (-.6, 0, 1), ("boom", (x + .55, y - (w * .5 + .13 + .03 * k), z - h * .15)), (-1, 0, 0), .012, 1.10) for k in range(2)]
    lines += [hose(f"head_hose_{k + 1}", "Hose to the head", last, (last, (pin[0] - .05, y + max(ww / 2 + .035, ww * .4 + .085) * (1 - 2 * k), pin[2] + .34)), (.5, 0, -1), ("head", (pin[0], y + max(ww / 2 + .035, ww * .4 + .085) * (1 - 2 * k), pin[2] + .20)), (-.5, 0, 1), .010, 1.10) for k in range(2)]
    moves = [replace(MOVES[0], lo=LOW), Move("extend", "Boom out", 0.0, round(out, 2), "m", .05), MOVES[2]]
    return Rig(moves, nodes, puts, rams, lines, ("head", (pin[0] + fx, y, pin[2] + fz)), marks)


MOVES = (Move("raise", "Boom at", -6.0, HIGH, "°", .5, LOW), Move("extend", "Boom out", 0.0, 45.0, "m", .05), Move("tip", "Forks tipped up", -75.0, 12.0, "°", 1.0))


# --------------------------------------------------------------------------------------------- its shapes
def section(v):
    """One section along x from 0, hollow, its middle at y = z = 0. ``part`` 0 = the first (``bore`` = where its pin is), 2 = the last, with the bent nose."""
    b, L, h, w, t = Bench(v), v.long, v.high, v.wide, v.thick
    mat = "body" if v.part == 0 else "chassis"
    r = min(h, w) * .16
    b.add(box_tube(v, "BOOM", mat, 0, L, h, w, t, r))
    if v.part < 2:                                                    # the collar at its mouth, within what the next one leaves
        q = .014
        b.add(box_tube(v, "BOOM COLLAR", mat, L - .09, L, h + 2 * q, w + 2 * q, q + t, r + q))
        if v.near:
            b.add(*(rbox("WEAR PAD", "black", (.014, .06, .010), (L + .004, sy * w * .26, sz * (h / 2 - t * .6)), .003, 1) for sy in (1, -1) for sz in (1, -1)))
    if v.part == 0:
        b.add(pinned(v, "BOOM PIN", (v.bore, 0, 0), w / 2 + .05, h * .14))
        for s in (1, -1):
            b.add(tube("BOOM PIN BOSS", mat, [(v.bore, s * w / 2, 0), (v.bore, s * (w / 2 + .03), 0)], h * .24, v.pick(24, 14, 6)))
        if v.near:
            for k in (0, 1):
                b.add(tube("BOOM PIPE", "steel", [(.55, w / 2 + .015, -h * .15 + .05 * k), (L - .25, w / 2 + .015, -h * .15 + .05 * k)], .009, 6))
            b.add(*(rbox("PIPE CLIP", "black", (.04, .03, .10), (x, w / 2 + .012, -h * .15 + .025), .004, 1) for x in np.linspace(.8, L - .4, v.pick(6, 3, 2))))
    if v.drop:                                                        # the bent nose down to the head's pin
        D = v.drop
        o = rounded([(L - .10, h / 2 - .004), (L + .10, h / 2 - .004), (L + .34, h * .1), (L + .39, -D + .07), (L + .34, -D - .08), (L + .22, -D - .05), (L + .08, -h * .5 - .10), (L - .10, -h / 2 + .004)], [.01, .10, .16, .08, .06, .06, .14, .01], v.pick(8, 5, 1))
        slot = w * .40 - .016 if v.near else 0.0         # two cheeks, the tipping cylinder between them
        b.add(*(plate("BOOM NOSE", mat, o, SIDE, *sorted((s * slot, s * w * .40)), .006 if v.near else 0) for s in ((1, -1) if v.near else (1,))), *(() if v.near else (plate("BOOM NOSE", mat, o, SIDE, -w * .40, 0, 0),)), pinned(v, "HEAD PIN", (L + PIN, 0, -D), w * .40 + .062, .036))
    b.boxes = [((L, w, h), (L / 2, 0, 0))] + ([((.40, w * .8, v.drop + h * .5), (L + .14, 0, -v.drop / 2))] if v.drop else [])
    return b.done()


def head(v):
    """The head from its pin at 0: two plates and what the tool hangs on, what holds the tool ends at x = ``long``, ``bend`` to each side, the forks' underside at z = -.30."""
    b, w, x, z, bar = Bench(v), v.wide * .40 + .035, v.long, -.30, max(v.bend, v.wide * .40 + .10)
    for s in (1, -1):
        o = rounded([(-.09, -.10), (.10, -.16), (x - .02, z + .05), (x - .02, z + v.high), (.02, .24), (-.09, .10)], .035, v.pick(5, 3, 1))
        b.add(plate("FORK HEAD", "chassis", o, SIDE, s * w - .018, s * w + .018, .004 if v.near else 0))
    b.add(tube("COUPLER BAR", "castiron", [(x - .033, -bar, z + v.high - .06), (x - .033, bar, z + v.high - .06)], .035, v.pick(20, 12, 6)),
          rbox("COUPLER FOOT", "chassis", (.05, 2 * bar, .09), (x - .023, 0, z + (v.high - .06) * .286), .008, 1), pinned(v, "TIP PIN", (.10, 0, .17), w + .03, .026))
    return b.done()


def ears(v):
    """Two ears under a boom for the cylinder's rod, the pin at 0; their feet ``high`` above it."""
    b, r = Bench(v), v.r
    for s in (1, -1):
        o = rounded([(-1.5 * r, v.high + .004), (-.8 * r, -.6 * r), (0, -r), (.8 * r, -.6 * r), (1.5 * r, v.high + .004)], [0, .02, .03, .02, 0], 3)
        b.add(plate("CYLINDER EAR", "body", o, SIDE, s * r * 1.35 - .012, s * r * 1.35 + .012, .003 if v.near else 0))
    b.add(pinned(v, "CYLINDER PIN", (0, 0, 0), r * 1.35 + .02, r * .5))
    return b.done()


MODULES = (
    Arm("boom", "Boom that slides out", None, asks=("n", "lifts", "arm", "face", "seat", "room", "ring", "look"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("lifts_forks",),
        stands={"half": {"raise": .45, "extend": .3}, "up": {"raise": .95, "extend": 1.0}, "out": {"raise": .35, "extend": .85}},
        fields=(Field("sections", "Sections", (Option("auto", "As many as it needs", 9), *(Option(str(k), WORDS[k], 1) for k in range(2, 8)))), Number("height", "Lifts to", 4.0, 35.0, .1))),
    Shape("boom_section", "Boom section", section, asks=("long", "high", "wide", "thick", "part", "drop", "bore")), Shape("fork_head", "Boom head", head, asks=("wide", "high", "long", "bend")),
    Shape("ram_ears", "Cylinder ears", ears, asks=("r", "high", "wide")))
