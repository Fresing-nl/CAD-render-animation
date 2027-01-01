"""A telehandler's boom (task 0891a, drawn after real ones in 0891d): two to seven sections that slide out, the bent head, the carriage that stays level, its
cylinders and hoses.

The first section is as long as the machine has room for (``Plan.face`` = where the forks' front face is, lowered); "Lifts to" says how far the
others come out. Each section is smaller than the one it slides in, and enough of it stays inside at the far end.

**A real machine's boom** comes from its size class's numbers (``Klass.n``; all optional, metres and degrees; what is missing is worked out from the load):

| Key | |
| --- | --- |
| ``bh`` ``bw`` | the first section, high and wide outside |
| ``bstep`` ``bwall`` | how much lower each next section is (its width: .9 of that) · the wall |
| ``bform`` | its cross section: 0 box, 1 the lower corners cut off, 2 a bent belly |
| ``blow`` | how far its middle line lies below its pin |
| ``bdown`` ``bup`` | the boom's angle, right down and right up |
| ``bnose`` | how much of the last section one sees when all is in |
| ``bpin`` | the carriage's pin this far ahead of the last section's end: the head bends forward; its height follows from ``bdown`` |
| ``bpz`` | that pin above the road, lowered |
| ``bhx`` ``bhz`` | from that pin to the forks' front face · to their underside |
| ``bback`` ``bdump`` | the forks tipped back · forward, against a boom that lies right down |
| ``btilt`` | the tipping cylinder: 0 inside the head, 1 on top of it, 2 behind it, over the front axle |
| ``bneck`` | the head's height where it leaves the last section, as a share of that |
| ``btone`` | 0 the inner sections grey and the head black, 1 all painted, 2 the inner sections grey and the head painted |
| ``brams`` ``br`` ``bry`` | lifting cylinders: how many (1 or 2) · their radius · two: each this far from the boom's middle |
| ``bfx`` ``bfz`` ``btx`` ``btz`` | its foot and its upper pin, ahead of (x) and above (z) the boom's pin, the boom level |
| ``bout`` | the cylinder that pushes the sections out: 0 inside, 1 on top, 2 below |
| ``bcar`` ``bmid`` | half the carriage's width · 1: the carriage stands on the machine's middle, however far the boom is beside it |
| ``bpipes`` | the side its pipes and hoses run on: 1 left, -1 right (usual), 0 none |
| ``bhoses`` | 0: no hoses beside its foot (they run inside), 1 usual |
| ``bname`` | 1: "FR 4017" on its sides (4.0 t, 17 m) |
"""
from __future__ import annotations

from dataclasses import replace

from . import _tele as T, telehandler_17 as T17
from ._kit import back_of, hooks_at, SIDE, Arm, Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, angle_xz, hose, math, np  # noqa: F401
from ._lift import FLAT, FRONT, K, drawn, few, laid, letters, prism, cross, plane, rbox, rounded, slab, soft, solid, tube, turned, wide  # noqa: F401

LOW, HIGH = -4.0, 75.0
UNDER = .30                             # the forks' underside below the head's pin
NOSE, PIN = .16, .31                    # the head's pin beyond the last section's end
TURNS = 150.0                           # degrees one cylinder can tip the forks
TOWER = .278                            # the outside of the plate a turning one's boom hangs in, from the middle
DEAD = 14.0                             # … and how far it stays from pulling straight at the pin
FORMS = ("box", "eight", "u")
WORDS = {2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven"}


def own(v, name, usual):
    """A number of the size class, or the usual one."""
    for k, x in v.n:
        if k == name:
            return x
    return usual


def scale(v) -> float:
    return max(.75, min(1.7, (v.lifts / 4.0) ** .4))


def down(v) -> float:
    return own(v, "bdown", LOW)


def up(v) -> float:
    return own(v, "bup", HIGH)


def base_size(v) -> tuple:
    s = scale(v)
    return round(own(v, "bh", .40 * s), 3), round(own(v, "bw", .32 * s), 3), s                    # the first section, high and wide


def step(v, n) -> tuple:
    """How much smaller each section is, and its wall."""
    h, _w, s = base_size(v)
    d = min(own(v, "bstep", .050 * s), (h - .16 * s) / max(n - 1, 1))
    return d, own(v, "bwall", max(.006, d * .24))


def under(v) -> float:
    return own(v, "bhz", UNDER)


def sizes(v, n) -> dict:
    """Lengths along the boom with everything in: {"first", "tail" (where each begins), "end" (where each ends), "nose", "drop"}."""
    x, _y, z = v.arm
    a = math.radians(down(v))
    pin, high = own(v, "bpin", PIN), own(v, "bpz", .42)
    nose, fx = own(v, "bnose", .42 + .20 * (scale(v) - .75)), v.face - own(v, "bhx", .30) - x         # the head's pin stands under the boom's end: forward by fx, ``high`` above the road
    least = own(v, "blow", 0.0) + base_size(v)[0] * .5 + .15 if own(v, "bpin", None) is not None else .55
    drop = max(least, min((z - high) * math.cos(a) + fx * math.sin(a), 9.0 if own(v, "bpin", None) is not None else 1.45))
    end = (fx - drop * math.sin(a)) / math.cos(a) - pin
    first = end - nose - .07 * (n - 2)
    return {"first": first, "nose": nose, "drop": drop, "pin": pin, "tail": [-.12] + [.10 + .05 * k for k in range(1, n)], "end": [first + .07 * k for k in range(n - 1)] + [end], "a": a}


def way(v, n) -> float:
    """The most one section can slide out of the one before it."""
    q = sizes(v, n)
    return min(q["end"][k - 1] - q["tail"][k] - max(.12 * q["first"], .36) for k in range(1, n))


def tip(v, n, out, angle) -> tuple:
    q, (x, _y, z), a = sizes(v, n), v.arm, math.radians(angle)
    end = q["end"][-1] + q["pin"] + out
    return x + end * math.cos(a) + q["drop"] * math.sin(a), z + end * math.sin(a) - q["drop"] * math.cos(a)


def highest(v, n) -> float:
    return tip(v, n, way(v, n) * (n - 1), up(v))[1] - under(v)


def work(v):
    if T17.finished(v):
        return T17.work(v)
    bad, want, n, top = [], v.height, None if v.sections == "auto" else int(v.sections), up(v)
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
    least = tip(v, n, .05 * (n - 1), top)[1] - under(v)
    if want < least - .005:
        bad.append((f"This boom reaches {least:.1f} m with hardly anything slid out: it cannot be made for {want:g} m", ("height",)))
        want = np.ceil(least * 10) / 10
    out = max(.05 * (n - 1), min(way(v, n) * (n - 1), (want + under(v) - tip(v, n, 0.0, top)[1]) / math.sin(math.radians(top))))
    return {"height": round(float(want), 3), "sections": str(n), "out": round(float(out), 3)}, bad


def settled(v) -> tuple:
    n = int(v.sections) if v.sections != "auto" else int(work(v)[0]["sections"])
    return n, work(v)[0]["out"]


def foot_at(v, first, h, s, least=0.0) -> float:
    """Where the lifting cylinder stands, as a share of the first section: as far forward as one or two rods still lift it all the way; not before ``least``."""
    c, d = .56 * first, h / 2 + .06 * s                               # its upper pin, from the boom's
    for f in (.33, .30, .27, .24, .21, .18):
        ends = [math.dist((c * math.cos(a) + d * math.sin(a), c * math.sin(a) - d * math.cos(a)), (f * first, -h / 2 - .52 * s)) for a in np.radians([down(v), 0, up(v)])]
        if max(ends) < 2.25 * min(ends):
            break
    return max(f, least)


def lift_pins(v, q, h, s) -> tuple:
    """The lifting cylinder's two pins, from the boom's: ((x, z) of its foot, (x, z) under the boom)."""
    low = own(v, "blow", 0.0)
    if own(v, "bfx", None) is not None:
        return (own(v, "bfx", 0), own(v, "bfz", 0)), (own(v, "btx", 0), own(v, "btz", 0))
    f = foot_at(v, q["first"], h, s, (v.seat[0] - v.room[0] / 2 + .10 + .09 * s - v.arm[0]) / q["first"] if v.ring else 0.0)
    return (f * q["first"], -low - h / 2 - .52 * s), (.56 * q["first"], -low - h / 2 - .06 * s)


def on_neck(B, D, h, rr, neck, low) -> tuple:
    """Where a cylinder that lies on top of the bent head is hung up: over its bend, clear of its edge."""
    kn = np.array((min(.14, .36 * B), -low))
    u = np.array((B, -D)) - kn
    u = u / np.linalg.norm(u)
    return tuple((kn + np.array((-u[1], u[0])) * (h * .46 * neck + rr * 1.15 + .032) + u * .08).tolist())


def tipping(v, q, h, rr) -> tuple:
    """The tipping cylinder: (its upper pin from the end of the last section (x, z; z from the boom's pin line), its lower pin from the carriage's pin, how far the
    carriage turns against the boom, back and forward). One cylinder, never pulling straight at the pin."""
    low, where = own(v, "blow", 0.0), own(v, "btilt", 0)
    B, D = q["pin"], q["drop"]
    A = on_neck(B, D, h, rr, own(v, "bneck", 1.0), low) if where == 1 else (max(rr * 1.15 + .012, .26 * B), -low + h * .22) if where == 2 else (rr * 1.15 + .012, -low - h * .10)
    d = np.subtract(A, (B, -D))
    far = float(np.hypot(*d))
    r = min(.24 * far, .115 + .12 * h) * (1.18 if where == 1 else 1.0)
    back = 12.0 - down(v) if own(v, "bback", None) is None else own(v, "bback", 12.0) - down(v)
    front = min(TURNS + 2 - back, own(v, "bdump", 999.0) + down(v))
    a, free = math.degrees(math.atan2(d[1], d[0])), max(DEAD, (180 - back - front) * .45)
    a = a + free + front if where == 2 else a - free - back
    return A, (round(r * math.cos(math.radians(a)), 4), round(r * math.sin(math.radians(a)), 4)), back, front


def rig(v, base) -> Rig:
    if T17.finished(v):
        return T17.rig(v, base, (*MOVES[:2], replace(MOVES[2], hi=12.0)))
    (n, out), (x, y, z) = settled(v), v.arm
    q, (h, w, s), (d, t) = sizes(v, n), base_size(v), step(v, n)
    each, low, z0 = out / (n - 1), own(v, "blow", 0.0), z
    z = z0 - low                                                       # the boom's middle line
    form, tone, pipes = own(v, "bform", 0), own(v, "btone", 0), own(v, "bpipes", -1)
    A, lever, back, front = tipping(v, q, h - (n - 1) * d, ram_r(v, w - (n - 1) * d * .9, s))
    name_ = int(round(v.lifts * 10)) * 100 + int(round(work(v)[0]["height"])) if own(v, "bname", 0) else 0
    nodes = [Node("boom", "Boom", base, (x, y, z0), "y", lambda p, at: p["raise"])]
    puts, marks = [], [("boom", (x, y, z + h / 2))]
    neck = own(v, "bneck", 1.0)
    for k in range(n):
        name = "boom" if k == 0 else f"boom_{k + 1}"
        if k:
            nodes.append(Node(name, f"Boom, section {k + 1}", "boom" if k == 1 else f"boom_{k}", (x + q["tail"][k], y, z), "slide", lambda p, at: p["extend"] / (n - 1), (1.0, 0.0, 0.0)))
        hh, ww = h - k * d, w - k * d * .9
        long, last_ = q["end"][k] - q["tail"][k], k == n - 1
        more = (form, tone, pipes if k == 0 else 0, name_ if k == 0 else 0, round(d, 4), own(v, "bout", 0), round(low, 4) if k == 0 else 0.0, *((round(A[0], 4), round(A[1] + low, 4), own(v, "btilt", 0), neck, round(ram_r(v, ww, s), 4), round(math.hypot(*lever), 4)) if last_ else ()))
        puts.append(Put("boom_section", {"long": round(long, 4), "high": round(hh, 4), "wide": round(ww, 4), "thick": round(t, 4), "part": 0 if k == 0 else 2 if last_ else 1, "drop": round(q["drop"] - low, 4) if last_ else 0.0,
                                         "bore": round(-q["tail"][0], 3) if k == 0 else 0.0, "bend": round(q["pin"], 4) if last_ else 0.0, "sizes": more}, name, (x + q["tail"][k], y, z), "arm"))
        if last_:
            marks += [(name, (x + q["end"][k] + .15, y, z + hh / 2)), (name, (x + q["end"][k] + max(.36, q["pin"] * .8), y, z + hh * .1 - (0 if q["pin"] < .45 else .4 * q["drop"])))]
        marks.append((name, (x + q["end"][k] - (.12 if last_ else 0), y, z + hh / 2)))
    last, end, ww = f"boom_{n}", q["end"][-1], w - (n - 1) * d * .9
    pin = (x + end + q["pin"], y, z0 - q["drop"])
    nodes.append(Node("head", "Head", last, pin, "y", lambda p, at: max(-front, min(back, p["tip"] - p["raise"]))))
    fx, fz = own(v, "bhx", .30), -under(v)                              # from the pin to the forks' face and underside, level
    half = own(v, "bcar", hooks_at(v)[0] + .06)
    puts.append(Put("fork_head", {"wide": round(ww, 4), "high": round(hooks_at(v)[2] + .06, 3), "long": round(fx - back_of(v), 4), "bend": round(half, 3), "sizes": (*lever, round(fz, 4), tone, round(hooks_at(v)[1], 4), round(s, 3), round(-y, 4) if own(v, "bmid", 0) else 0.0)}, "head", pin, "arm"))
    (fx_, fz_), (tx, tz) = lift_pins(v, q, h, s)
    r, two = own(v, "br", .075 * s), own(v, "brams", 1) == 2
    side = own(v, "bry", w * .5 + r * 1.6)
    rams, across = [], [side, -side] if two else [0.0]
    for k, dy in enumerate(across):
        rams.append(Ram("raise" + ("_2" if k else ""), "Lifting cylinder" + ((", left" if dy > 0 else ", right") if two else ""), (base, (x + fx_, y + dy, z0 + fz_)), ("boom", (x + tx, y + dy, z0 + tz)), r))
    rams.append(Ram("tip", "Tipping cylinder", (last, (x + end + A[0], y, z0 + A[1])), ("head", (pin[0] + lever[0], y, pin[2] + lever[1])), ram_r(v, ww, s)))
    foot = round(z0 + tz - (z - h / 2), 4)                              # the upper pin against the boom's underside
    puts += [Put("ram_ears", {"r": round(r, 4), "high": round(-foot, 4), "wide": round(w, 4), "part": 2 if two else 1, "sizes": (round(side, 4), form)}, "boom", (x + tx, y, z0 + tz), "arm")]
    if own(v, "bout", 0):                                               # the cylinder that pushes: its foot at the first section's rear, its rod on the second one's mouth
        up_, ro = 1 if own(v, "bout", 0) == 1 else -1, .052 * s
        zc = z + up_ * (h / 2 + ro * 1.55 + .012)
        x0, x1 = x + .22 * q["first"], x + q["end"][1] - (.03 if n > 2 else q["nose"] * .45)
        rams.append(Ram("extend", "Cylinder that slides it out", ("boom", (x0, y, zc)), ("boom_2", (x1, y, zc)), ro))
        for node, xx, h_ in (("boom", x0, h), ("boom_2", x1, h - d)):
            puts.append(Put("ram_ears", {"r": round(ro, 4), "high": round((abs(zc - z) - h_ / 2), 4), "wide": round(w, 4), "part": 0, "sizes": (0.0, up_)}, node, (xx, y, zc), "arm"))
    lines = []
    g = pipes or -1
    if own(v, "bhoses", 1):                                            # to the boom beside its foot: from an angle on the chassis to one on the boom's cheek
        a, b, off = (x + .16, y, z - h * .5 - .30 * s), (x + .55, y, z - h * .15), w * .5 + .13
        if v.ring:                                                    # outside the tower's plate, from its foot; the one on the boom reaches over the plate's edge
            a, b, off = (x + .10, y, z0 - .30), (x + .80, y, z + h * .40), TOWER + .055
        lines += [hose(f"boom_hose_{k + 1}", "Hose to the boom", base, (base, (a[0], y + g * (off + .03 * k), a[2])), (-.1 if v.ring else -.6, 0, 1), ("boom", (b[0], y + g * (off + .03 * k), b[2])), (-1, 0, 0), .012, 1.10) for k in range(2)]
        for node, p, way, foot in ((base, a, "z", TOWER - .002 if v.ring else w * .5 + .066), ("boom", b, "x", w * .5 - .002)):
            puts.append(Put("ram_ears", {"r": .012, "high": 0.0, "wide": round(w, 4), "part": 3, "sizes": (round(foot, 4), round(off, 4), .03, g, way)}, node, p, "arm"))
    cx, cz = on_cheek(q["pin"], q["drop"] - low)
    hy = ww * .4 + T.TIP[1]
    px, py, pz = parked_at(fx - back_of(v), ww * .4, fz + hooks_at(v)[2])
    lines += [hose(f"head_hose_{k + 1}", "Hose to the head", last, (last, (pin[0] + cx + T.TIP[0], y + hy * (1 - 2 * k), pin[2] + cz)), (1, .5 - k, -.4), ("head", (pin[0] + px, y + py * (1 - 2 * k), pin[2] + pz)), (-.6, .5 - k, 1), .010, 1.06) for k in range(2)]
    moves = [Move("raise", "Boom at", down(v), up(v), "°", .5, down(v)), Move("extend", "Boom out", 0.0, round(out, 2), "m", .05), Move("tip", "Forks tipped up", max(MOVES[2].lo, -math.floor(front - 45.0)), round(back + down(v)), "°", 1.0)]
    return Rig(moves, nodes, puts, rams, lines, ("head", (pin[0] + fx, 0.0 if own(v, "bmid", 0) else y, pin[2] + fz)), marks)


def ram_r(v, ww, s) -> float:
    """The tipping cylinder's radius: it has room between the head's cheeks, or lies on top of it."""
    return min(.045 * s, (ww * .40 - .022) / 1.12)


def poses(v, pose):
    """The forks turn only so far against the boom."""
    if T17.finished(v):
        front = T17.FRONT
    else:
        n, _out = settled(v)
        (h, w, s), d = base_size(v), (n - 1) * step(v, n)[0]
        front = tipping(v, sizes(v, n), h - d, ram_r(v, w - d * .9, s))[3]
    most = front - pose.get("raise", 0.0)
    if pose.get("tip", 0.0) < -most - .5:
        return [(f"With the boom at {pose['raise']:g}° its forks tip forward {max(most, 0):.0f}° at most", ("to_tip", "to_raise"))]
    return []


MOVES = (Move("raise", "Boom at", -12.0, 82.0, "°", .5, LOW), Move("extend", "Boom out", 0.0, 45.0, "m", .05), Move("tip", "Forks tipped up", -75.0, 25.0, "°", 1.0))


# --------------------------------------------------------------------------------------------- its shapes
def paint(tone, part) -> str:
    """The first section, the ones that slide out, the head."""
    return "body" if part == 0 or tone == 1 or (tone == 2 and part == 2) else "greypaint" if part == 1 else "blackpaint"


def on_cheek(B, D) -> tuple:
    """Where the hoses to the head are plugged in, from the pin: up the middle of the bent head."""
    kx = min(.14, .36 * B)
    far = math.hypot(B - kx, D)
    f = min(.78, max(.50, .36 / far))
    return -(B - kx) * f, D * f


def parked_at(x, half, zu) -> tuple:
    """Where the hoses for the tool end on the carriage, from its pin: on a block on the outside of each arm (``x`` = the frame, ``half`` = the boom's cheek, ``zu`` = the
    upper hook)."""
    a = max(x - .125, .06)
    t = min(1.0, max(0.0, (a - .075) / max(x - .145, .01)))
    return a, half + .081, .055 + t * (zu - .035) + .004                # just under the arm's upper edge there (``head``)


def neck_line(L, h, B, D, neck=1.0) -> list:
    """The bent head from the side: the last section's outline goes over into two edges that run down to the pin at (L + B, -D). -> its corners, clockwise from
    the upper rear one, and their rounds."""
    P = np.array((L + B, -D))
    kn = np.array((L + min(.14, .36 * B), 0.0))                      # where the middle line bends
    u = (P - kn) / np.linalg.norm(P - kn)
    out = np.array((-u[1], u[0]))                                       # away from the machine
    a, b = h * .46 * neck, max(.085, min(.125, .30 * h))
    def cut_(p, q, z):
        """Where the line p – q crosses a height."""
        t = (z - p[1]) / (q[1] - p[1])
        return p + (q - p) * t
    o0, o1, i0, i1 = kn + out * a, P + out * b, kn - out * a, P - out * b
    top, low = cut_(o0, o1, h / 2 - .004), cut_(i0, i1, -h / 2 + .004)
    if low[0] < L - .02:                                               # (a head that goes straight down: its rear edge stands under the section's end)
        low = np.array((L - .02, -h / 2 + .004))
    e = b * .92
    pts = [(L - .10, h / 2 - .004), tuple(top), tuple(P + out * b), tuple(P + out * b * .45 + u * e), tuple(P - out * b * .45 + u * e), tuple(P - out * b), tuple(low), (L - .10, -h / 2 + .004)]
    return pts, [.004, min(.16, .5 * abs(top[0] - L + .10)), .05, .055, .055, .05, min(.18, .30 * D), .004]


@drawn("arm")
def section(m, v):
    """One section along x from 0, hollow, its middle at y = z = 0. ``part`` 0 = the first (``bore`` = where its pin is), 2 = the last, with the bent head.
    ``sizes`` = form, colours, the pipes' side, its name, how much smaller the next one is, the pushing cylinder, how far the pin is above; the last one: the tipping
    cylinder's upper pin from the end, on top?, the neck, that cylinder's radius."""
    L, h, w, t = v.long, v.high, v.wide, v.thick
    form, tone, side, name, d, _push, low = v.sizes[:7]
    form, mat = FORMS[int(form)], paint(tone, min(v.part, 1))
    T.section(m, "BOOM", mat, 0, L, h, w, t, form, open_=(True, True), deep=99.0)
    if v.part < 2:                                                    # the collar at its mouth, the pads the next one runs on
        if m.light:
            T.collar(m, L, h, w, mat, grow=.013)
        else:                                                         # (all in, each stands clear ahead of the pads of the one before)
            T.collar(m, L, h + .0015, w + .0015, mat, form, inner=(h - d, w - .9 * d), grow=.012, long=.09 if v.part == 0 else .058)
            for k, p in enumerate(m.parts):                             # (the pads a hair further in: they stood 2 mm in the ring)
                if p.name == "WEAR PAD":
                    lo, hi = p.V.min(0), p.V.max(0)
                    q = (lo + hi) / 2
                    p = p if m.close else rbox("WEAR PAD", "plastic", tuple(hi - lo), tuple(q), 0, 0)
                    m.parts[k] = p.moved(t=(0, 0, -math.copysign(.0004, q[2])) if abs(q[2]) > (h - d) / 2 else (0, -math.copysign(.0004, q[1]), 0))
    if v.part and mat == "body":                                       # what the pads of the section before have rubbed off
        T.lanes(m, .10, L - (.12 if v.part == 1 else .02), h, w, form)
    if v.part == 0:
        rear_end(m, v, mat, low)
        if side:
            T.pipes(m, .55, L - .22, side * w / 2, -h * .15, 2, side=side)
            if m.near:
                m.add(rbox("HOSE BLOCK", "blackpaint", (.07, .05, .12), (.55, side * (w / 2 + .024), -h * .15 + .014), .004, 1))
        if name and m.near:
            high = min(.42 * h, .17)
            for s in (1, -1):
                U = plane((L * .60 - s * wide(f"FR {name}", high) / 2, s * (w / 2 + .0006), .06 * h if s == side else -high / 2 + .02 * h), (s, 0, 0) if s < 0 else (-1, 0, 0), (0, 0, 1))
                U = plane((L * .62 + s * wide(f"FR {name}", high) / 2, s * (w / 2 + .0006), .03 * h if s == side else -high / 2), (-s, 0, 0), (0, 0, 1))
                m.add([laid(p, U) for p in letters(f"FR {name}", high, "white", .19, .0014, .16)])
    if v.drop:
        gooseneck(m, v, paint(tone, 2))
    m.box(0, L, w / 2, -h / 2, h / 2)
    if v.drop:
        m.box(L - .06, L + max(.34, v.bend + .08), w * .4, -v.drop, h * .1)


def rear_end(m, v, mat, low):
    """What holds the first section on its pin: a cheek on each side, a tube right through, bosses."""
    h, w, x, z = v.high, v.wide, v.bore, v.low if hasattr(v, "low") else 0.0
    z = low
    R = max(.085, .22 * h)
    n = 5 if m.close else 3
    far = min(1.05 + 1.3 * low, v.long * .45)
    if low > .02:                                                     # the pin lies above the middle line: the cheeks rise to it
        o = rounded([(0.0, -h * .42), (0.0, z - R * .4), (x - R * .75, z + R * .72), (x, z + R), (x + R * .75, z + R * .72), (x + far * .45, h * .5 + .3 * max(z - h * .5, 0)), (far, h * .30), (far + .12, -h * .1), (far * .8, -h * .42)],
                    [.05, .08, .06, .08, .10, .30, .10, .06, .30], n)
    else:
        o = rounded([(0.0, -h * .44), (0.0, h * .44), (x + R * 1.2, h * .44), (far * .7, h * .22), (far * .7, -h * .22), (x + R * 1.2, -h * .44)], [.04, .04, .10, .06, .06, .10], n)
    left = [slab("BOOM CHEEK", mat, o, SIDE, w / 2 - .003, w / 2 + .016, .004)]
    if m.near:
        left.append(turned("BOOM PIN BOSS", mat, [(.0, 0), (.0, .020), (R * .72, .020), (R * .78, .014), (R * .78, 0)], 36 if m.close else 18).moved(t=(x, w / 2 + .014, z)))
    m.two(*left)
    m.add(K.pin((x, -w / 2 - .05, z), (x, w / 2 + .05, z), max(.035, h * .10)))
    for q in (1, -1):
        T.keeper(m, (x, q * (w / 2 + .034), z), q, max(.035, h * .10), math.pi * .5)
    if low > .02 and m.near:                                           # closed between the cheeks
        m.add(tube("BOOM PIN TUBE", mat, [(x, -w / 2 + .001, z), (x, w / 2 - .001, z)], R * .74, 28 if m.close else 14))


def gooseneck(m, v, mat):
    """The bent head: two cheeks, what closes it in front and behind, a boss at the pin, the ears or the slot of its cylinder."""
    L, h, w, B, D = v.long, v.high, v.wide, v.bend, v.drop
    ax, az, where, neck, rr, lever = v.sizes[7:13]
    pts, r = neck_line(L, h, B, D, neck)
    n = 8 if m.close else 4
    o = rounded(pts, r, n) if not m.light else np.array(pts)
    half = w * .40
    P = np.array((L + B, -D))
    if m.light:
        # Leave the space between the cheeks clear for the tip lever and its pin.
        m.two(solid("BOOM NOSE", mat, prism(cross(o), SIDE, half - .014, half), 40))
        return
    # two cheeks right down; between them a box that stands back a little and leaves the cylinder its way
    gap = rr * 1.12 + .008
    m.two(slab("BOOM NOSE", mat, o, SIDE, half - .020, half, .004))
    A = np.array((L + ax, az))
    way_ = P - A
    u = way_ / np.linalg.norm(way_)
    out = np.array((-u[1], u[0]))
    q = -out if where == 2 else out                                     # the side it opens to
    more = .055 if rr >= .045 else .012                               # room for the valve on its cap (``shapes.ram_tube``)
    free = cross(np.array([A - u * (rr * 2.6) + q * rr * 1.5, A - u * (rr * 2.6) - q * rr * 1.7, P + u * .4 - q * rr * 1.7, P + u * .4 + q * 9, A + way_ * .24 + q * (rr * 1.7 + more), *((A + u * rr * .5 + q * (rr * 1.6 + more), A + u * rr * .5 + q * rr * 1.55) if more else ())]))
    core = cross(o).offset(-.010, K.m3.JoinType.Miter, 4.0)
    rest = core - cross(K.circle(*P, lever + .065, 32))              # (the carriage's lever swings there)
    m.add(solid("BOOM NOSE", mat, prism(rest if where == 1 else rest - free, SIDE, -half + .021, half - .021), 34))
    if where != 1:                                                     # beside the cylinder it is closed too
        m.two(solid("BOOM NOSE", mat, prism(rest ^ free, SIDE, gap, half - .021), 34)) if half - .021 - gap > .006 else None
        m.add(K.pin((A[0], -half - .012, A[1]), (A[0], half + .012, A[1]), max(.018, rr * .5)))
    else:
        R, k = rr * 1.5, rr * 1.15 + .048
        e = rounded([tuple(A + a * u + b * out) for a, b in ((-R * 2.0, -k), (-R * .9, R * .6), (0, R), (R * .9, R * .6), (R * 1.6, -k))], [0, .03, .03, .03, 0], n)
        e = e if cross(e).area() > 0 else e[::-1]
        m.two(slab("BOOM EAR", mat, e, SIDE, gap, gap + .016, .003))
        m.add(K.pin((A[0], -gap - .028, A[1]), (A[0], gap + .028, A[1]), max(.018, rr * .5)))
    b = max(.085, min(.125, .30 * h))
    m.two(turned("HEAD BOSS", mat, [(0, .012), (b * .62, .012), (b * .68, .007), (b * .68, 0), (0, 0)], 32 if m.close else 16).moved(t=(P[0], half - .001, P[1])))
    if where == 0:                                                    # the cylinder's rod passes between the two halves of the head's pin when the forks are tipped right forward
        m.add([p for q in (1, -1) for p in K.pin((P[0], q * (rr * .56 + .006), P[1]), (P[0], q * (half + .062), P[1]), .036) if p.name == "PIN" or abs(p.V[:, 1]).mean() > half])
    else:
        m.add(K.pin((P[0], -half - .062, P[1]), (P[0], half + .062, P[1]), .036))
    c = on_cheek(B, D)
    for q in (1, -1):
        T.coupling(m, (L + B + c[0], q * half, -D + c[1]), q)


@drawn("arm")
def head(m, v):
    """The carriage from its pin at 0: what turns on the pin, a lever for the cylinder, the frame the tool hangs on. What holds the tool ends at x = ``long``, ``bend``
    to each side of its middle; ``sizes`` = the lever's pin (x, z), the forks' underside, colours, the lower hook, the class's scale, how far that middle is to the left."""
    lx, lz, z, _tone, low, s, mid = v.sizes
    x, W, H, half = v.long, v.bend, v.high, v.wide * .40
    mat = "blackpaint"
    n = 5 if m.close else 2
    y = half + .035                                                    # the two arms beside the boom's head
    zu, zl = z + H - .06, z + low                                      # the bars at the two hooks
    # ---- the arms: round the pin, out to the frame
    o = rounded([(-.075, -.03), (-.03, -.085), (x - .10, min(-.10, zl - .05)), (x - .015, zl - .05), (x - .015, zu + .02), (x - .07, zu + .02), (.075, .055), (-.02, .080), (-.07, .045)], [.05, .05, .10, .01, .01, .06, .10, .04, .04], n)
    m.two(slab("FORK HEAD", mat, o, SIDE, y - .012, y + .014, .004))
    # ---- the lever between them, on the boss
    yl = half - .021
    c = np.array((lx, lz))
    r = np.linalg.norm(c)
    u = c / r
    p = np.array((-u[1], u[0]))
    if yl > .02:
        e = rounded([tuple(-u * .06 + p * .060), tuple(-u * .06 - p * .060), tuple(c * .6 - p * .056), tuple(c + u * .045 - p * .034), tuple(c + u * .045 + p * .034), tuple(c * .6 + p * .056)], [.05, .05, .1, .03, .03, .1], n)
        w0 = min(.030 * s, yl - .003)
        ys = yl                                                       # as thick as the eye of the cylinder's rod leaves room for
        m.two(slab("TIP LEVER", mat, e, SIDE, ys - min(.018, w0 * .8, max(.009, yl - .9 * ram_r(v, v.wide, s) - .0015)), ys, .003))
        m.add(K.pin((lx, -ys - .004, lz), (lx, ys + .004, lz), .024))
    # ---- where the hoses for the tool are plugged in: a block on the outside of each arm, its stub on top
    if m.near:
        a, b, c_ = parked_at(x, half, zu)
        for q in (1, -1):
            m.add(rbox("TOOL BLOCK", "zinc", (.055, .064, .060), (a, q * (y + .0137 + .032), c_ - .048), .003 if m.close else 0, 1), tube("COUPLING", "steel", [(a, q * b, c_ - .020), (a, q * b, c_ + .004)], .015, 14 if m.close else 7))
            if m.close:
                m.add(*(K.bolt((a + d, q * (y + .0775), c_ - .048), (0, q, 0), .008) for d in (-.015, .015)))
    # ---- the frame: two bars where the hooks grip, a plate at each end, a sheet between the arms
    R = .034
    m.add(tube("COUPLER BAR", "worn", [(x - R, mid - W, zu), (x - R, mid + W, zu)], R, 24 if m.close else 12 if m.near else 6), rbox("COUPLER FOOT", mat, (.045, 2 * W, .085), (x - .0225, mid, zl), .006, 2 if m.close else 1))
    if m.near:
        e = rounded([(x - .085, zl - .055), (x + .001, zl - .055), (x + .001, zu + .012), (x - .02, zu + .046), (x - .060, zu + .046), (x - .085, zu)], [.02, .004, .02, .02, .03, .04], n)
        for q in (1, -1):
            m.add(slab("CARRIAGE END", mat, e, SIDE, *sorted((mid + q * (W - .016), mid + q * W)), .003), tube("LOCK PIN", "zinc", [(x - .052, mid + q * (W - .02), zl + .075), (x - .052, mid + q * (W + .022), zl + .075)], .010, 10))
            a, c = q * (y + .014), mid + q * (W - .016)
            if q * (c - a) > .14:                                       # a stay from the arm to the end
                m.add(rbox("CARRIAGE STAY", mat, (.014, abs(c - a), .06), (x - .030, (a + c) / 2, (zu + zl) / 2), .003, 1))
        m.add(rbox("CARRIAGE SHEET", mat, (.012, 2 * y - .022, max(zu - zl - .12, .05)), (x - .024, 0, (zu + zl) / 2), .003, 1))
    m.box(x - .07, x, W, zl - .04, zu + .03, mid)


@drawn("arm")
def ears(m, v):
    """What holds a cylinder's pin (at 0): ``part`` 1 = two ears under the boom, their feet ``high`` above; 2 = one beam right through under the boom, a cylinder on each
    side; 0 = a pair for the cylinder that slides it out, on top (``sizes[1]`` 1) or below (-1) of the boom, their feet ``high`` away."""
    r, H = v.r, v.high
    if v.part == 3:                                                    # an angle that stands out from a wall, two hoses screwed on it: ``sizes`` = where it starts and the first hose is (across), their pitch, the side, which way the hoses look
        a, b, gap, g, way = v.sizes
        if m.near:
            c, wide_ = b + gap + .030 - a, .060
            one, two_ = ((c, wide_), (wide_, c))
            mid = g * (a + c / 2)
            m.add(rbox("SERVICE BRACKET", "blackpaint", (.006, *one) if way == "x" else (*two_, .006), (.016, mid, 0) if way == "x" else (0, mid, -.016), .001, 1))
            m.add(rbox("SERVICE BRACKET", "blackpaint", (wide_, .006, wide_), (.016 - wide_ / 2 if way == "x" else 0, g * (a + .003), 0 if way == "x" else -.016 - wide_ / 2), .001, 1))
            for k in range(2):
                yk = g * (b + gap * k)
                P = [(-.002, yk, 0), (.030, yk, 0)] if way == "x" else [(0, yk, -.030), (0, yk, .002)]
                m.add(tube("SERVICE UNION", "zinc", P, r * 1.25, 6))
        return
    if v.part == 0:
        up_ = v.sizes[1]
        q = max(r * 1.5, .05)
        o = np.array(rounded([(-q * 1.6, -H - .004), (-r * .8, r * .7), (0, r * 1.05), (r * .8, r * .7), (q * 1.6, -H - .004)], [0, .03, .03, .03, 0], 4)) * [1, up_]
        m.two(slab("CYLINDER EAR", "blackpaint", o, SIDE, r * 1.02, r * 1.02 + .014, .003))
        m.add(K.pin((0, -r * 1.02 - .024, 0), (0, r * 1.02 + .024, 0), r * .5))
        return
    if v.part == 2:
        yc = v.sizes[0]
        o = rounded([(-1.5 * r, H + .02), (-1.2 * r, -.5 * r), (-.5 * r, -1.1 * r), (.5 * r, -1.1 * r), (1.2 * r, -.5 * r), (1.5 * r, H + .02)], [0, .04, .04, .04, .04, 0], 4)
        m.two(slab("CYLINDER EAR", "body", o, SIDE, v.wide / 2 - .03, v.wide / 2 - .008, .004) if H > -.02 else None)
        m.add(K.pin((0, -yc - r * 1.15, 0), (0, yc + r * 1.15, 0), r * .52))
        return
    y = r * 1.35
    o = rounded([(-2.1 * r, H + .004), (-.95 * r, -.55 * r), (0, -1.05 * r), (.95 * r, -.55 * r), (2.1 * r, H + .004)], [0, .03, .04, .03, 0], 4)
    m.two(slab("CYLINDER EAR", "body", o, SIDE, y - .012, y + .012, .003))
    m.add(K.pin((0, -y - .02, 0), (0, y + .02, 0), r * .5))
    T.keeper(m, (0, y + .012, 0), 1, r * .5, math.pi * .5, most=H - .003)


MODULES = (
    Arm("boom", "Boom that slides out", None, version=2, asks=("n", "lifts", "arm", "face", "seat", "room", "ring", "look"), work=work, rig=rig, moves=MOVES, poses=poses, head="coupler", gives=("lifts_forks",),
        stands={"half": {"raise": .45, "extend": .3}, "up": {"raise": .95, "extend": 1.0}, "out": {"raise": .35, "extend": .85}},
        fields=(Field("sections", "Sections", (Option("auto", "As many as it needs", 9), *(Option(str(k), WORDS[k], 1) for k in range(2, 8)))), Number("height", "Lifts to", 4.0, 35.0, .1))),
    Shape("boom_section", "Boom section", section, version=2, asks=("long", "high", "wide", "thick", "part", "drop", "bore", "bend", "sizes")), Shape("fork_head", "Boom head", head, version=2, asks=("wide", "high", "long", "bend", "sizes")),
    Shape("ram_ears", "Cylinder ears", ears, version=3, asks=("r", "high", "wide", "part", "sizes")))
