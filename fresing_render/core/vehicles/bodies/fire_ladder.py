"""Turntable ladder (task 0894d): four ladders one in the other on a turntable over the rear wheels, the last piece of the upper one bends down over an edge, the rescue
cage before the cab stays level; a tall locker behind the cab, a low podium one walks on, four legs that slide out near the ground.

Sizes, photographs and rules: ``tasks/0894/REF-special.md``. A ladder of 32 m working height on two axles: 10.2 m long with its cage, 3.3 m high.

The ladder is drawn flat, pointing forward; ``turret`` turns it, ``raise`` lifts it, ``reach_1`` … ``reach_3`` draw it out, ``bend`` lowers the last piece, ``cage`` keeps level."""
from __future__ import annotations

from types import SimpleNamespace

from ..parts import lamp_box, number_plate
from ..spec import Field, Number, Option
from ..truck_frame import Body
from ._fire import SIGNS, W, Fire, _edge, circle, math, np, open_sides, ready, rect, rounded

ASKS = ("bed", "gap", "nose", "cab_roof", "wheels", "tyre_r", "axle_z", "frame_z", "waist")
BOX = 2.02                                                         # the tall locker's length
P, LOW = .46, -.50                                                 # the podium's height, its sides' lower edge
HALF, TALL, RISE = (.50, .415, .335, .260), (.50, .44, .385, .335), (0.0, .045, .090, .130)       # each ladder: half its width, its height, how much higher it lies
LEG_AT, LEG_BY = (BOX + .27, -.34), .085                           # the legs' places: behind the locker's front, before the rear end; how far left and right ones stand apart
SWEEP = 1.36                                                       # metres before the turntable's middle nothing may stand on the deck beside it
BENT = 4.7                                                         # the piece that bends down
PAD = .045                    # thickness of the loose boards
# Inside the published projections, with allowance for the shorter jack spread.
# A drawing limit for a loaded basket, see tasks/1037/d/REF.md.
REACH = {"three": 19.8, "five": 18.0}
LEVELS = {"road": 0, "legs": 1, "work": 2}


def shape(v):
    """Where everything stands, and how the ladder lies: over the cab with what is on its roof."""
    L, r = v.length, v.tyre_r or .5
    up = (v.axle_z - v.frame_z if v.axle_z and v.frame_z else -.46) + r
    ws = [d for d in (v.wheels or (L * .74,)) if d > BOX] or [L * .74]
    g = SimpleNamespace(L=L, low=LOW, P=P, end=L - .06, arch=up + .10, waist=v.waist or .35)
    g.wheel = (ws[0] - r - .16, min(L - .62, ws[-1] + r + .16))
    g.sill = g.arch + .08
    g.roof = (v.cab_roof - v.frame_z) if v.cab_roof and v.frame_z else 1.80
    g.box = max(1.55, min(2.0, g.roof - .06))                                     # the tall locker's top
    g.p = min(L - 1.30, max(3.6, ws[-1] - .02))                                   # the turntable's middle
    g.hd = g.p + .72                                               # what the ladder is raised about
    g.nose = v.nose or 2.10
    g.tip = -(g.nose - .10)                                                       # the ladder's tip: over the cab's front edge
    over = max(g.box + .06, g.roof + .09)                                         # its lower edge there: between the blue lights, not over them
    g.lies = 3.0
    g.hz = max(P + .98, over - .055 - math.tan(math.radians(g.lies)) * (g.hd - .1))
    g.back = L - .02                                                              # the ladder's rear end
    g.one = (g.hd - g.tip) - .62                                                  # metres each ladder comes out of the one before
    pose = LEVELS.get(v.pose, 0)
    work = pose == 2
    q = lambda x, usual: float(usual if x is None else x)                         # noqa: E731
    g.turn = q(v.turned, 35) if work else 0.0
    g.raised = q(v.raised, 58) if work else g.lies
    g.out = q(v.out, 60) / 100 if work else 0.0
    # Extend the top fly first. Do not bend it while its joint is still captive.
    total = g.out * 3 * g.one
    g.fly = min(total, g.one)
    g.lower = (total - g.fly) / 2
    g.bend = q(v.bend, 0) if work else 0.0
    g.legs = 1.0 if pose else 0.0
    g.h = math.sin(math.radians(g.raised))
    return g


def make(v):
    b, g = Fire(v), shape(v)
    b.keep = ("SHUTTER", "SIDE PANEL", "LADDER RAIL", "TALL LOCKER", "PODIUM EDGE", "LADDER CLADDING", "CAGE FLOOR", "CAGE SIDE", "CAGE FRONT", "WHEEL ARCH", "TURRET", "TURRET CHEEK", "TURRET BLOCK", "SEAT", "LADDER RUNG", "CAGE DOOR", "LEG CASE", "LEG", "LEG STRIPES", "HATCHED REAR", "LADDER END", "TURNTABLE RING", "LEG FOOT", "LEG END", "CYLINDER", "CYLINDER ROD", "SEAT HOUSING", "TURRET CABINET", "CAGE RAIL", "SEAT SHELL", "LEG BEAM", "CONTROL STAND", "CYLINDER EYE", "CYLINDER BEAM", "CAGE ARM", "LEG HOUSING", "STEP", "LADDER LINE", "LADDER LATTICE", "CAGE STRIPES") if v.near else ()
    left, right = open_sides(v.shutters)
    if b.near:
        b.keep += ("GROUND PAD", "LEG ANKLE", "LIFT PIN", "CYLINDER STAGE")
    b.open = v.pose == "work"
    b.subframe(BOX + .1, g.p - .7, mat="chassis")
    locker(b, v, g, left, right)
    podium(b, v, g, left, right)
    behind(b, v, g)
    legs(b, g)
    turret(b, v, g)
    b.boxes = [((BOX, 2 * W, g.box), (-BOX / 2, 0, g.box / 2)), ((g.L - BOX, 2 * W, P), (-(g.L + BOX) / 2, 0, P / 2))]
    return b.finish(g, ("CAGE SKIRT", "CAGE SIDE", "CAGE FRONT", "CAGE STAND"), ("ROOF EDGE", "ARCH FLARE", "UNDERRUN BAR"))


def locker(b, v, g, left, right):
    """The tall locker behind the cab: round shoulders, its rear edge leans, a shutter each side; on its roof the ladder's rest."""
    T, w, near = g.box, W - .004, b.near
    n = 6 if b.close else 2 if near else 0
    o = [(.02, .04), (BOX - .02, .04), (BOX - .02, .95), (BOX - .34, T), (.02, T)]
    c = .16 if near else .05
    # the shell: sides, roof with round shoulders, front and rear walls
    side = [(.02, .04), (BOX - .02, .04), (BOX - .02, .95), (BOX - .34 + .02, T - c), (.02, T - c)]
    d0, d1, z0, z1 = .46, 1.52, .16, T - .30
    for s, on in ((1, left), (-1, right)):
        y = sorted((s * (w - .04), s * w))
        b.sheet("TALL LOCKER", "body", side, "side", *y, holes=[rect(d0, z0, d1, z1, 0)] if near else [])
    a = np.linspace(0, math.pi / 2, n + 2)
    top = [(w - c + c * math.cos(t), T - c + c * math.sin(t)) for t in a]
    b.sheet("TALL LOCKER", "body", [*top, *[(-y, z) for y, z in top[::-1]]], "front", .02, BOX - .34)
    b.box("TALL LOCKER", "body", (.02, .05), (-w + .02, w - .02), (.04, T - c), 0)
    b.sheet("TALL LOCKER", "body", [(BOX - .05, .04), (BOX - .02, .04), (BOX - .02, .95), (BOX - .33, T - .02), (BOX - .36, T - .02), (BOX - .05, .93)], "side", -w + .02, w - .02)
    b.box("LOCKER FLOOR", "alu", (.05, BOX - .06), (-w + .04, w - .04), (.06, .08), 0)
    n0, h0 = len(b.out), dict(b.doors)
    for side, on, load in ((1, left, "rescue"), (-1, right, "air")):
        n0, h0 = len(b.out), dict(b.doors)
        q = SimpleNamespace(d=(d0, d1), z=z0, k=1)
        if on:
            b.locker(q, SimpleNamespace(head=z1), w - .60, w - .05, load)
        b.shutter(d0, d1, z0, z1, w, "body" if v.shutter_look == "paint" else "slats", up=1.0 if on else 0.0)
        if near:
            for a_, e_, za, zb in ((d0 - .03, d1 + .03, z1, z1 + .035), (d0 - .03, d1 + .03, z0 - .035, z0)):
                b.on("LOCKER FRAME", "alu", (a_, e_), (-.01, .010), (za, zb), w, r=.004)
        if v.marks != "none" and v.shutter_look != "paint" and not on:
            b.mark(v.marks, d0 + .041, d1 - .041, z0 + .087, z1, w + .0016, g, False)
        if near:                                                                       # what one climbs up by, along the leaning edge
            b.pipe("GRAB RAIL", "black", [(BOX - .16, w + .002, .62), (BOX - .16, w + .045, .66), (BOX - .17, w + .045, .96), (BOX - .30, w + .045, T - .36), (BOX - .31, w + .002, T - .32)], .016, 8, bend=.04)
        if side < 0:
            b.flip(n0, h0)
    if near:
        b.box("CREW BELLOWS", "black", (-max(.02, min(.45, (v.gap or .1) - .045)), .03), (-w + .16, w - .16), (.10, min(T, g.roof) - .22), .03, 1)
    # the rest: a cradle the ladder lies in
    z = g.hz + .055 + math.tan(math.radians(g.lies)) * (g.hd - 1.0) - .012
    for y in (-.50, .50):
        b.pipe("LADDER CRADLE", "black", [(1.0, y, T - .02), (1.0, y, z - .01)], .030, 8)
    b.box("LADDER CRADLE", "rubber", (.93, 1.07), (-.58, .58), (z - .05, z - .012), .010)


def podium(b, v, g, left, right):
    """The podium: steps up behind the tall locker, shutters before and behind the wheels, the frame round them, its deck of chequer plate with the coloured edge."""
    w, z0, z1 = W, g.low, g.P - .075
    a, e = g.wheel
    s0, s1 = BOX + .04, BOX + .48
    r1 = g.L - .13
    r0 = r1 - .40 if r1 - e > .95 else r1
    mat = "body" if v.shutter_look == "paint" else "slats"
    for side, on in ((1, left), (-1, right)):
        n0, h0 = len(b.out), dict(b.doors)
        for j, (d0, d1) in enumerate(((s0, s1), (r0, r1))):                             # steps in a recess, below them the case one of the legs comes out of
            if d1 - d0 < .2:
                continue
            b.box("STEP RECESS", "alu", (d0, d1), (w - .34, w - .33), (z0, z1), 0)
            for d in (d0, d1 - .03):
                b.box("STEP CHEEK", "alu", (d, d + .03), (w - .33, w - .004), (z0, z1), .004)
            c = (LEG_AT[0] if j == 0 else g.L + LEG_AT[1]) + LEG_BY * side * (1 if j == 0 else -1)          # the leg's middle
            zt = z0 + .27
            if b.near:
                for a_, e_ in ((d0 + .03, max(d0 + .03, c - .088)), (min(d1 - .03, c + .088), d1 - .03)):
                    if e_ - a_ > .13:                                                   # beside the leg the first step, open below
                        b.box("STEP", "alu", (a_, e_), (w - .26, w - .012), (z0 + .012, z0 + .036), .004)
                b.box("LEG HOUSING", "black", (max(d0 + .03, c - .086), min(d1 - .03, c - .078)), (w - .32, w - .020), (z0, zt - .028), 0)
                b.box("LEG HOUSING", "black", (max(d0 + .03, c + .078), min(d1 - .03, c + .086)), (w - .32, w - .020), (z0, zt - .028), 0)
                b.box("LEG HOUSING", "black", (max(d0 + .03, c - .086), min(d1 - .03, c + .086)), (w - .10, w - .020), (zt - .075, zt - .028), 0)
                for z in (zt, (zt + z1 - .02) / 2 + .010):
                    b.box("STEP", "alu", (d0 + .03, d1 - .03), (w - .31, w - .012), (z - .028, z), .004)
                    b.box("STEP EDGE", "yellow_hose", (d0 + .03, d1 - .03), (w - .014, w - .006), (z - .030, z + .002), 0)
                    if b.close:
                        b.chequer((d0 + .05, d1 - .05), (w - .24, w - .03), z, pitch=.055)
                if b.close:
                    for h in (zt + .08, z1 - .08):
                        b.box("RAIL SOCKET", "black", (d1 - .078, d1 - .027), (w - .12, w - .07), (h - .026, h + .026), .005)
                        b.pipe("SOCKET BOLT", "steel", [(d1 - .086, w - .095, h), (d1 - .03, w - .095, h)], .008, 4)
                b.pipe("GRAB RAIL", "slats", [(d1 - .055, w - .10, zt + .08), (d1 - .055, w + .010, zt + .10), (d1 - .055, w + .010, z1 - .10), (d1 - .055, w - .10, z1 - .08)], .013, 8, bend=.03)
        for k, (d0, d1) in enumerate(((s1, a), (e, r0))):
            if d1 - d0 < .34:
                b.on("SIDE PANEL", "body", (d0, d1), (-.03, -.002), (z0, z1), w, r=.004)
                continue
            b.on("LOCKER SILL", "alu", (d0, d1), (-.06, .006), (z0, z0 + .045), w, r=.004)
            if on:
                low_locker(b, d0, d1, w - .62, w - .05, z0 + .045, z1, k)
            b.shutter(d0, d1, z0 + .045, z1, w, mat, up=1.0 if on else 0.0)
            if v.marks != "none" and v.shutter_look != "paint" and not on:
                b.mark(v.marks, d0 + .041, d1 - .041, z0 + .132, z1, w + .0016, g, False)
        # the frame round the wheels: a wide round arch that stands out a little
        r = (e - a) / 2 - .085
        m = (a + e) / 2
        t = np.linspace(0, math.pi, 15 if b.close else 7 if b.near else 5)
        hi = g.arch
        wheel = [(m + r * math.cos(q), max(z0, hi - r * .80 + r * .80 * math.sin(q))) for q in t]
        o = [(a, z0), (a, z1), (e, z1), (e, z0), (m + r, z0), *wheel, (m - r, z0)]
        b.sheet("WHEEL ARCH", "body", o[::-1], "side", w - .035, w + .002, .003)
        if b.near:
            R = r + .075
            out = [(m + R * math.cos(q), min(z1 - .01, hi - r * .80 + (r * .80 + .070) * math.sin(q))) for q in t]
            for i in range(len(t) - 1):
                b.sheet("ARCH FLARE", "body", [wheel[i], out[i], out[i + 1], wheel[i + 1]], "side", w - .01, w + .020)
        b.box("LOCKER WALL", "alu", (a, a + .015), (w - .62, w - .04), (z0 + .02, z1), 0), b.box("LOCKER WALL", "alu", (e - .015, e), (w - .62, w - .04), (z0 + .02, z1), 0)
        # its upper edge
        b.on("PODIUM EDGE", "alu", (BOX, g.L - .04), (-.06, .006), (z1, z1 + .040), w, r=.005)
        b.sheet("ROOF EDGE", "body", _edge(w + .010, g.P - .032, 4 if b.close else 1 if b.near else 0), "front", BOX, g.L - .02)
        if side < 0:
            b.flip(n0, h0)
    if b.close:
        b.sheet("PODIUM DECK", "alu", rect(BOX, -w + .10, g.L - .03, w - .10, 0), "top",
                g.P - .035, g.P - .012, holes=[circle(g.p, 0, .185, 24)])
    else:
        b.box("PODIUM DECK", "alu", (BOX, g.L - .03), (-w + .10, w - .10), (g.P - .035, g.P - .012), 0)
    if b.close:
        b.chequer((BOX + .06, g.p - .72), (-w + .16, w - .16), g.P - .012, pitch=.115)
    for k, d in enumerate((s1 + .10, e + .05)):
        b.lamp("SIDE MARKER", f"side_{5 + k}.L", "side_marker", (.085, .012, .034), (-d, w + .008, z1 + .020), (0, 1, 0), .004 if b.close else 0, "reflex_amber", both=True)
    if b.near:
        for y in (-.98, .98):                                                           # boxes on the podium between locker and turntable
            q, d1 = sorted((y - .20, y + .20)), min(g.p - SWEEP, BOX + 1.0)                # (clear of what turns)
            if d1 < BOX + .5:
                continue
            b.box("DECK BOX", "alu", (BOX + .10, d1), tuple(q), (g.P - .012, g.P + .265), .010)
            b.box("DECK BOX LID", "alu", (BOX + .088, d1 + .012), (q[0] - .012, q[1] + .012), (g.P + .27, g.P + .30), .006)
            for d in (BOX + .24, d1 - .14):
                o = q[1] if y > 0 else q[0]
                s = 1 if y > 0 else -1
                b.box("DECK BOX LATCH", "black", (d - .025, d + .025), tuple(sorted((o + s * .001, o + s * .020))), (g.P + .19, g.P + .285), .004)


def low_locker(b, d0, d1, y0, y1, z0, z1, k):
    """One of the podium's lockers: crates on a shelf, hose and cones below."""
    b.open = True
    b.box("LOCKER BACK", "light_grey", (d0, d1), (y0, y0 + .012), (z0, z1), 0)
    b.box("LOCKER FLOOR", "alu", (d0, d1), (y0, y1), (z0 - .015, z0), 0)
    for d in (d0, d1 - .014):
        b.box("LOCKER WALL", "alu", (d, d + .014), (y0, y1), (z0, z1), 0)
    n = max(1, int((d1 - d0 - .06) / .38))
    for i in range(n):
        m = d0 + (d1 - d0) * (i + .5) / n
        if (i + k) % 2:
            b.crate(m - .17, m + .17, y0 + .05, y1 - .04, z0, .30, "mark_blue" if i % 3 else "red_hose")
        else:
            b.hose_roll(m, y1 - .12, z0 + .17, .165, .10, "hose_white"), b.hose_roll(m, y1 - .28, z0 + .17, .165, .10, "red_hose")
    b.shelf(d0 + .04, d1 - .04, y0, y1, z0 + .40)
    for i in range(n):
        m = d0 + (d1 - d0) * (i + .5) / n
        b.crate(m - .17, m + .17, y0 + .05, y1 - .04, z0 + .40, .20, ("light_grey", "mark_blue")[(i + k) % 2])


def behind(b, v, g):
    """The podium's rear: a painted apron with its lamps in the corners, hatched, the plate, the bar that keeps a car out."""
    L, w, z0, z1 = g.L + .040, W, g.low, g.P                                       # (over the frame's last beam)
    d = L - .03
    o = [(-w + .02, z0 + .12), (-w + .02, z1 - .03), (w - .02, z1 - .03), (w - .02, z0 + .12), (.62, z0 + .12), (.48, z0 + .34), (-.48, z0 + .34), (-.62, z0 + .12)]
    b.sheet("REAR PANEL", "body", o[::-1], "front", d - .03, d)
    b.box("REAR CORNER", "body", (L - .13, L - .03), (w - .12, w), (z0, z1 - .03), .02, 3, both=True)
    mats = {"yellow": ("lens_red", "bright_yellow"), "white": ("lens_red", "plate_white"), "blue": ("mark_blue", "plate_white")}.get(v.hatch)
    if mats:
        for y0, y1, k in ((.34, w - .20, -1), (-w + .20, -.34, 1)):
            if b.close:
                b.stripes("front", (y0, y1), (z0 + .37, z1 - .12), d, mats, step=.105, lean=k, name="HATCHED REAR", thick=.0016, out=-1)
            else:
                b.flat_stripes((y0, y1), (z0 + .37, z1 - .12), d + .004, mats, .105, k)
    for nm, kind, z, mt, fn in (("turn_rear.L", "indicator", .20, "lens_amber", "left"), ("tail.L", "tail", .085, "lens_red", ""), ("stop.L", "stop", -.03, "lens_red", ""), ("reverse.L", "reversing", -.145, "lens_white", "")):
        b.round("REAR LAMP", nm, kind, L - .031, w - .105, z, .050, mt, True, fn)
    b.lamp("REAR FOG LAMP", "rear_fog", "rear_fog", (.02, .10, .06), (-(L - .02), w - .105, -.25), (-1, 0, 0), .006 if b.close else 0, "lens_red")
    p, q = lamp_box("REAR REFLECTOR", "reflex.L", "reflector_red", (.010, .09, .045), (-(L - .026), w - .105, -.33), (-1, 0, 0), .004 if b.close else 0)
    b.pair([p], [q])
    b.add(*number_plate(np.array([-(d + .004), 0.0, .10]), np.array([-1.0, 0, 0])))
    b.lamp("PLATE LAMP", "plate", "plate", (.014, .10, .006), (-(d + .045), 0, .175), (0, 0, -1), .002 if b.close else 0, "white_lamp")
    b.box("PLATE LAMP HOUSING", "black", (d, d + .058), (-.09, .09), (.178, .197), .005)
    if v.bar == "yes":
        b.box("WARNING BAR", "black", (d - .001, d + .030), (-.50, .50), (z1 - .115, z1 - .035), .008)
        for k in range(3):
            b.lamp("WARNING LAMP", f"body_beacon_{k + 1}.L", "beacon", (.012, .125, .050), (-(d + .034), .085 + .16 * k, z1 - .075), (-1, 0, 0), .004 if b.close else 0, "lens_amber", both=True)
    if v.blue == "yes":
        b.lamp("BLUE LIGHT", "blue_rear.L", "beacon_blue", (.016, .22, .062), (-(d + .006), w - .28, z1 - .075), (-1, 0, 0), .006 if b.close else 0, "lens_blue", both=True)
    zu = z0 - .02
    b.beam("UNDERRUN BAR", "body", (L - .07, -1.12, zu), (L - .07, 1.12, zu), .07, .12, .010)
    if b.near:
        for s in (1, -1):
            b.stripes("front", tuple(sorted((s * .62, s * 1.11))), (zu - .055, zu + .055), L - .035, ("lens_red", "plate_white"), step=.08, lean=-s, name="BAR STRIPES", thick=.0016, out=-1)
    for y in (-.45, .45):
        b.box("UNDERRUN STAY", "chassis", (L - .14, L - .08), (y - .035, y + .035), (zu, z0 + .36), .006)


def legs(b, g):
    """Four legs: beams that slide out sideways and down until their feet stand on the ground."""
    ground = -(b.v.frame_z or 1.0)
    for k, d in enumerate((LEG_AT[0], g.L + LEG_AT[1])):
        for s in (1, -1):
            c = d + LEG_BY * s * (1 if k == 0 else -1)
            y1, z1 = 1.215, LOW + .035
            foot = z1 - .115                                                           # the foot's underside, drawn in
            out = 1.12
            drop = foot - ground - (PAD if b.near else 0)
            lean = drop / out
            # Staggered left and right cases pass one another across the centre.
            y0 = -.42
            if g.legs and b.near:
                y = s * (y1 + out - .063)
                b.box("GROUND PAD", "rubber", (c - .25, c + .25), (y - .24, y + .24), (ground, ground + PAD), .008)
                if b.close:
                    for side in (-1, 1):
                        b.box("PAD GRIP", "yellow_hose", (c - .07, c + .07), (y + side * .21 - .013, y + side * .21 + .013), (ground + PAD, ground + PAD + .004), 0)
            end, inner = (c, s * y1, z1), (c, s * y0, z1 + (y1 - y0) * lean)
            b.beam("LEG CASE", "chassis", (c, s * (y0 - .04), z1 + (y1 - y0 + .04) * lean), (c, s * 1.13, z1 + (y1 - 1.13) * lean), .150, .150, .006 if b.close else 0, wall=.012 if b.close else 0)
            with b.move(f"leg_{k + 1}" + (".L" if s > 0 else ".R"), end, "slide", (0.0, s * out, -drop), g.legs):
                b.beam("LEG", "black", inner, end, .110, .110, .006)
                if not b.close and b.near:
                    leg_marks(b, c, s, y1, z1, lean)
                if b.close:
                    q = [(y1 - .05 - t, z1 + (.05 + t) * lean) for t in (0.0, .92)]
                    for face in (1, -1):
                        n = 9
                        for i in range(n):
                            t0, t1 = i / n, (i + 1) / n
                            ya, yb = q[0][0] + (q[1][0] - q[0][0]) * t0, q[0][0] + (q[1][0] - q[0][0]) * t1
                            za, zb = q[0][1] + (q[1][1] - q[0][1]) * t0, q[0][1] + (q[1][1] - q[0][1]) * t1
                            o = [(s * ya, za - .045), (s * yb, zb - .045), (s * (yb - .035), zb + .045), (s * (ya - .035), za + .045)]
                            o = o if s < 0 else o[::-1]
                            e = c + face * .0555
                            b.sheet("LEG STRIPES", "plate_white" if i % 2 else "lens_red", o, "front", min(e, e + face * .0015), max(e, e + face * .0015))
                b.box("LEG END", "black", (c - .075, c + .075), tuple(sorted((s * (y1 - .03), s * (y1 + .030)))), (z1 - .07, z1 + .07), .010)
                b.box("LEG FOOT", "steel", (c - .13, c + .13), tuple(sorted((s * (y1 - .16), s * (y1 + .034)))), (foot, foot + .018), .004)
                b.pipe("LEG ANKLE", "steel", [(c, s * (y1 - .04), foot + .01), (c, s * (y1 - .04), z1)], .035, 8)
                if b.close:
                    b.pipe("ANKLE PIN", "chrome", [(c - .09, s * (y1 - .04), z1 - .044), (c + .09, s * (y1 - .04), z1 - .044)], .021, 8)
                    for side in (-1, 1):
                        b.box("FOOT EAR", "steel", (c + .05 * side - .01, c + .05 * side + .01),
                              tuple(sorted((s * (y1 - .084), s * (y1 - .016)))), (foot + .018, z1 - .012), .005)
                p, q_ = lamp_box("LEG LAMP", f"leg_{k + 1}" + (".L" if s > 0 else ".R"), "beacon", (.05, .010, .03), (-c, s * (y1 + .034), z1 + .03), (0, s, 0), .002 if b.close else 0, "lens_amber")
                b.add(p), b.lamps.append(q_)


def turret(b, v, g):
    """What turns: the ring, the base with the stand one drives it from, the cheeks that carry the ladder, the two cylinders that raise it."""
    p, z = g.p, g.P
    b.lathe("TURNTABLE RING", "black", [(.53, -.02), (.66, -.02), (.66, .03), (.60, .035), (.60, .115), (.53, .115), (.53, -.02)] if b.close else [(.66, -.02), (.64, .115)], (p, 0, z), "z", 40)
    if b.close:
        b.pipe("ROTARY CORE", "steel", [(p, 0, z - .36), (p, 0, z + .43)], .080, 12)
        for y, mat in ((-.23, "black"), (.23, "rubber"), (0, "black")):
            b.pipe("FIXED SUPPLY", mat, [(p - 1.15, y, z - .35), (p - .23, y, z - .35), (p, 0, z - .31)], .021, 6, bend=.07)
        b.bolts([(p + .63 * math.cos(t), .63 * math.sin(t), z + .03) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], "z")
    with b.move("turret", (p, 0, z), "z", 360.0, g.turn):
        zt = z + .115
        b.sheet("TURRET", "body", rounded([(p - .92, -.50), (p + .60, -.72), (p + .80, -.50), (p + .80, .50), (p + .60, .72), (p - .92, .50)], .12, 3 if b.close else 1), "top", zt, zt + .10, .012,
                holes=[circle(p, 0, .19, 24)] if b.close else ())
        if b.close:
            for name, material, radius, dz in (("OIL SWIVEL", "steel", .145, .10), ("SLIP RING", "black", .105, .21)):
                b.lathe(name, material, [(.081, 0), (radius, 0), (radius, .020), (radius - .012, .023),
                                         (radius - .012, .087), (radius, .09), (radius, .10), (.081, .10), (.081, 0)],
                        (p, 0, zt + dz), "z", 10)
            for y in (-.08, .08):
                b.pipe("ROTARY TAIL", "black", [(p, y, zt + .15), (p - .20, y, zt + .15), (p - .20, 2 * y, zt + .30), (p + .18, 2 * y, zt + .30)], .017, 6, bend=.045)
            b.pipe("CONTROL CABLE", "rubber", [(p, 0, zt + .26), (p, .20, zt + .26), (p + .20, .30, zt + .28)], .013, 6, bend=.045)
        if b.near:
            b.pipe("LIFT PIN", "steel", [(g.hd, -.696, g.hz), (g.hd, .696, g.hz)], .05, 10)
        for s in (1, -1):                                                              # the cheeks, leaning back up to the ladder's hinge
            o = [(p - .30, zt + .09), (p + .62, zt + .09), (g.hd + .17, g.hz - .10), (g.hd + .14, g.hz + .12), (g.hd - .12, g.hz + .14), (g.hd - .22, g.hz - .10), (p - .10, zt + .34)]
            b.sheet("TURRET CHEEK", "body", rounded(o, .06, 3) if b.close else o, "side", *sorted((s * .55, s * .655)), .03 if b.close else 0)
            b.lathe("HINGE COVER", "black", [(0, .0), (.125, 0), (.125, .012), (.105, .024), (0, .024)], (g.hd, s * .655, g.hz), "y" if s > 0 else (0, -1, 0), 16)
            b.lathe("HINGE PIN", "steel", [(0, .0), (.050, 0), (.050, .014), (.03, .02), (0, .02)], (g.hd, s * .679, g.hz), "y" if s > 0 else (0, -1, 0), 14)
        b.box("TURRET BLOCK", "castiron", (p + .17, p + .55), (-.48, .48), (zt + .10, zt + .42), .03, 2)
        stand(b, v, g, zt)
        for k in range(4) if b.close else ():                                            # oil and current go up to the ladder
            y = -.44 + .045 * k
            b.pipe("HOSE BUNDLE", "black", [(p + .45, y, zt + .40), (p + .62, y, zt + .62), (g.hd + .10, y, g.hz - .16), (g.hd - .10, y, g.hz - .02)], .016, 6, bend=.10)
        # the cylinders
        a = math.radians(g.raised)
        reach = 2.05
        foot = (p - .50, zt + .20)
        eye = (g.hd - reach * math.cos(a) - .02 * math.sin(a), g.hz + reach * math.sin(a) - .02 * math.cos(a))
        for s in (1, -1):
            y = s * .30
            b.box("CYLINDER FOOT", "body", (foot[0] - .10, foot[0] + .10), (y - .075, y + .075), (zt + .08, foot[1] + .05), .012)
            cylinder(b, foot, eye, y, s, g)
            if b.close:
                # Supply and return flex over the outside of each foot to ports on the moving barrel.
                for i, t in enumerate((.13, .22)):
                    q = y + s * (.12 + i * .058)
                    f = t / math.dist(foot, eye)
                    d, h = (a + f * (e - a) for a, e in zip(foot, eye))
                    b.pipe("RAM UNION", "steel", [(d, y + s * .06, h), (d, q, h)], .022, 6)
                    b.pipe("RAM HOSE", "black", [(p + .19, q, zt + .24), (p - .05, q, zt + .20),
                                                (p - .32, q, zt + .145), (d - .06, q, h - .06), (d, q, h)], .014, 6, bend=.065)
        with b.move("raise", (g.hd, 0, g.hz), "y", -75.0, -g.raised):
            ladders(b, v, g)


def cylinder(b, foot, eye, y, s, g):
    """A raising cylinder; the animation of the ladder turns it about its foot and draws its rod."""
    (d0, z0), (d1, z1) = foot, eye
    length = math.dist(foot, eye)
    # A fixed barrel with four nested stages. The gland does not move with the eye.
    k = .69 / length
    m = (d0 + (d1 - d0) * k, z0 + (z1 - z0) * k)
    tail = ".L" if s > 0 else ".R"
    with b.move("cylinder" + tail, (d0, y, z0), "y", 80.0, 0.0):
        b.pipe("CYLINDER", "body", [(d0, y, z0), (m[0], y, m[1])], .068, 14)
        if b.near:
            for i, radius in enumerate((.057, .048, .040)):
                t = k + (1 - k) * (i + 1) / 4
                b.pipe("CYLINDER STAGE", "steel" if i == 0 else "chrome",
                       [(m[0], y, m[1]), (d0 + (d1 - d0) * t, y, z0 + (z1 - z0) * t)], radius, 10)
        if b.close:
            b.pipe("GLAND", "black", [(m[0], y, m[1]), (m[0] + (d0 - d1) * .045 / length, y, m[1] + (z0 - z1) * .045 / length)], .073, 10)
            b.pipe("RAM PIN", "steel", [(d0, y - .086, z0), (d0, y + .086, z0)], .034, 8)
        with b.move("rod" + tail, (d0, y, z0), "slide", (-(d1 - d0) / max(.2, math.dist(foot, eye)), 0.0, (z1 - z0) / max(.2, math.dist(foot, eye))), 0.0):
            if b.close:
                b.pipe("ROD EYE", "steel", [(d1, y - .025, z1), (d1, y + .025, z1)], .052, 10)
                b.pipe("RAM PIN", "chrome", [(d1, y - .070, z1), (d1, y + .070, z1)], .029, 10)
            b.pipe("CYLINDER ROD", "chrome", [(m[0], y, m[1]), (d1, y, z1)], .032, 12)


def stand(b, v, g, z):
    """The stand on the turret's left: seat with its high shell, the panel with its screen, levers, the step round it; a cabinet on the right."""
    d0, d1 = g.p - .30, g.p + .95
    for s, a, e in ((1, d0 - .55, d1), (-1, d0 + .25, d1 - .15)):                                         # the step plate each side, a red and white edge
        y = sorted((s * .60, s * 1.17))
        b.box("STAND FLOOR", "alu", (a, e), tuple(y), (z + .02, z + .05), .006)
        if b.near:
            for q0, q1, mat in ((a, a + .30, "plate_white"), (a + .30, e - .25, "red_hose"), (e - .25, e, "plate_white")):
                b.box("STAND EDGE", mat, (q0, q1), tuple(sorted((s * 1.168, s * 1.180))), (z - .035, z + .055), .003)
        if b.close:
            b.chequer((a + .04, e - .05), (y[0] + .03, y[1] - .03), z + .05, pitch=.085)
    y0, y1 = .66, 1.12
    # the seat: a shell as high as one's head, cushions, the arm with its lever
    q = d0 + .74
    shell = [(q + .02, z + .42), (q + .34, z + .42), (q + .50, z + 1.42), (q + .42, z + 1.52), (q + .27, z + 1.50), (q + .13, z + .66), (q - .30, z + .60), (q - .34, z + .47)]
    b.sheet("SEAT SHELL", "body", rounded(shell, .05, 4 if b.close else 1), "side", y0 + .02, y1 - .02, .03 if b.close else .015)
    b.box("SEAT FOOT", "body", (q - .10, q + .20), (y0 + .10, y1 - .10), (z + .05, z + .45), .03)
    b.box("SEAT", "seat", (q - .33, q + .12), (y0 + .06, y1 - .06), (z + .59, z + .67), .03 if b.close else 0, 2)
    b.beam("SEAT", "seat", (q + .15, (y0 + y1) / 2, z + .66), (q + .27, (y0 + y1) / 2, z + 1.44), .07, y1 - y0 - .12, .025 if b.close else 0)
    arm = [(q - .28, z + .74), (q + .20, z + .70), (q + .28, z + 1.02), (q - .22, z + .98), (q - .34, z + .90)]
    b.sheet("SEAT ARM", "body", rounded(arm, .06, 4 if b.close else 1), "side", y1 - .02, y1 + .055, .02 if b.close else .01)
    if b.near:
        b.sheet("ARM EDGE", "seat", rounded(arm, .06, 4 if b.close else 1), "side", y1 + .040, y1 + .060, holes=[rounded([(d * .72 + (q - .06) * .28, w_ * .66 + (z + .87) * .34) for d, w_ in arm], .04, 4 if b.close else 1)])
        for y in (y0 + .02, y1 + .02):
            b.pipe("JOYSTICK", "black", [(q - .30, y, z + .95), (q - .32, y, z + 1.06)], .014, 6)
            b.lathe("JOYSTICK KNOB", "black", [(0, 0), (.026, .005), (.030, .05), (.018, .075), (0, .08)], (q - .32, y, z + 1.05), "z", 8)
    # the panel before it, and the low housing that runs from there round the seat
    k = d0 - .12
    low = [(k - .02, z + .05), (q + .46, z + .05), (q + .52, z + .60), (q + .20, z + .56), (q + .04, z + .34), (k + .20, z + .24), (k - .02, z + .24)]
    b.sheet("SEAT HOUSING", "body", rounded(low, .05, 4 if b.close else 1), "side", y1 - .06, y1 + .02, .02 if b.close else 0)
    b.box("SEAT HOUSING", "body", (q + .30, q + .50), (y0 + .0, y1 - .05), (z + .05, z + .60), .04, 2) if b.near else None
    b.sheet("CONTROL STAND", "body", rounded([(k - .10, z + .05), (k + .12, z + .05), (k + .06, z + .72), (k + .12, z + 1.28), (k - .16, z + 1.28), (k - .20, z + .80)], .03, 3 if b.close else 1), "side", y0 + .06, y1 - .02, .012 if b.near else 0)
    b.box("CONTROL SCREEN", "black", (k + .118, k + .135), (y0 + .11, y1 - .07), (z + .92, z + 1.23), .008)
    if b.near:
        b.box("CONTROL SCREEN", "glass", (k + .135, k + .138), (y0 + .14, y1 - .10), (z + .97, z + 1.20), 0)
        b.pipe("STAND RAIL", "black", [(k - .36, y1 + .02, z + .05), (k - .36, y1 + .02, z + .78), (k - .28, y1 + .02, z + .92), (k + .10, y1 + .02, z + .90)], .020, 8, bend=.08)
        b.pipe("STAND RAIL", "black", [(d1 - .05, y1 + .02, z + .05), (d1 - .05, y1 + .02, z + .60), (d1 - .30, y1 + .02, z + .60)], .020, 8, bend=.08)
    # the cabinet on the other side: valves, the cable drum, the way for the air
    b.box("TURRET CABINET", "body", (d0 + .30, d1 - .20), (-1.10, -.64), (z + .05, z + .95), .05, 3)
    if b.near:
        b.box("CABINET DOOR", "body", (d0 + .36, d1 - .26), (-1.106, -1.098), (z + .13, z + .87), .004)
        for i in range(6 if b.close else 0):
            b.box("CABINET SLOT", "black", (d0 + .45, d0 + .75), (-1.108, -1.104), (z + .60 + .035 * i, z + .615 + .035 * i), 0)
        b.box("CABINET LOCK", "black", (d1 - .34, d1 - .30), (-1.114, -1.104), (z + .45, z + .55), .004)
    b.work_lamp(d1 - .02, .80, z + .22, "turret_work", (-1, 0, -.2), size=.09)


def ladders(b, v, g):
    """The four ladders, drawn drawn-in; each slides out of the one before."""
    z0 = g.hz + .055
    for s in (1, -1):                                                              # what the cylinders push against
        if b.close:
            b.box("LIFT EAR", "alu", (g.hd - .09, g.hd + .09), tuple(sorted((s * .47, s * .52))), (g.hz - .065, z0 + .045), .03, 2)
        b.sheet("CYLINDER EYE", "alu", rounded([(g.hd - 1.88, z0 + .02), (g.hd - 2.24, z0 + .02), (g.hd - 2.11, g.hz - .09), (g.hd - 1.99, g.hz - .09)], .03, 2 if b.close else 0), "side", *sorted((s * .255, s * .275)))
        b.box("CYLINDER BEAM", "alu", (g.hd - 2.24, g.hd - 1.88), tuple(sorted((s * .24, s * HALF[0]))), (z0 - .012, z0 + .03), 0)
    with_line = {"yellow": "bright_yellow", "white": "plate_white", "red": "red_hose"}.get(v.line)
    stack = []
    for k in range(4):
        w, h, z = HALF[k], TALL[k], z0 + RISE[k]
        back, tip = g.back - .10 * k, g.tip + .34 - .115 * k                            # each a little longer than the one it lies in
        if k:
            m = b.move(f"reach_{k}", (g.hd, 0, g.hz), "slide", (g.one, 0.0, 0.0), (g.fly if k == 3 else g.lower) / g.one)
            m.__enter__()
            stack.append(m)
        cut = tip + BENT if k == 3 else None
        for part, (a, e) in enumerate(((cut, back),) if k == 3 else ((tip, back),)):
            lattice(b, a, e, w, h, z, k, with_line)
        if k == 0:
            cladding(b, v, g, w, h, z)
    # the last piece of the upper ladder hangs on a hinge of its own
    w, h, z = HALF[3], TALL[3], z0 + RISE[3]
    tip = g.tip + .34 - .115 * 3
    hinge = tip + BENT
    for s in (1, -1):
        b.sheet("BEND PLATE", "alu", rounded([(hinge - .16, z - .03), (hinge + .22, z - .03), (hinge + .22, z + h * .55), (hinge, z + h), (hinge - .16, z + h * .55)], .03, 2 if b.close else 0), "side", *sorted((s * (w + .012), s * (w + .026))))
    if b.close:
        b.pipe("BEND PIN", "steel", [(hinge, -w - .042, z + .02), (hinge, w + .042, z + .02)], .033, 8)
    if b.near:
        # Fixed clevis on the top rail behind the hinge. The other end travels
        # with the articulated section. Pin heights are relative to the hinge.
        a = math.radians(g.bend)
        nose = hinge - .36 * math.cos(a) - .29 * math.sin(a)
        height = z + .02 - .36 * math.sin(a) + .29 * math.cos(a)
        for side in (-1, 1):
            y = side * (w - .07)
            start, end = (hinge + .30, y, z + .31), (nose, y, height)
            t = .49 / math.dist(start, end)
            gland = tuple(u + (v - u) * t for u, v in zip(start, end))
            b.pipe("BEND RAM", "steel", [start, gland], .028, 8)
            b.pipe("BEND ROD", "chrome", [gland, end], .018, 8)
            if b.close:
                for d, _, h_pin in (start, end):
                    b.pipe("BEND CLEVIS", "steel", [(d, y - .045, h_pin), (d, y + .045, h_pin)], .020, 6)
    with b.move("bend", (hinge, 0, z + .02), "y", 75.0, g.bend):
        lattice(b, tip, hinge - .02, w, h, z, 3, with_line)
        if b.near:
            b.pipe("WATER PIPE", "alu", [(hinge - .1, 0, z - .045), (tip + .2, 0, z - .045)], .036, 10)
        level = -(g.raised - g.bend)
        with b.move("cage", (tip - .10, 0, z + .12), "y", 90.0, -level):
            cage(b, v, tip - .10, z + .12)
    for m in reversed(stack):
        m.__exit__(None, None, None)


def leg_marks(b, c, s, y1, z1, lean, n=9):
    """The red and white of a leg from 5 m: flat, two triangles a field."""
    for i, mat in enumerate(("lens_red", "plate_white")):
        V, T, N = [], [], []
        for j in range(i, n, 2):
            a, e = (.05 + .92 * j / n, .05 + .92 * (j + 1) / n)
            for face in (1, -1):
                k = len(V)
                V += [(-c - face * .058, s * (y1 - u - v), z1 + u * lean + w) for u, v, w in ((a, 0, -.045), (e, 0, -.045), (e, .035, .045), (a, .035, .045))]
                N += [(-face, 0.0, 0.0)] * 4
                T += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
        b.lay("LEG STRIPES", mat, V, N, T)


def lattice(b, a, e, w, h, z, k, line):
    """One ladder from ``a`` (its tip) to ``e``: two lower rails, two upper ones, posts and diagonals between them, rungs across."""
    m = "alu" if k else "slats"
    rail, top = (.050, .095 - .010 * k), (.040, .045)
    for s in (1, -1):
        b.box("LADDER RAIL", m, (a, e), tuple(sorted((s * (w - rail[0]), s * w))), (z, z + rail[1]), .006 if b.close else 0)
        b.box("LADDER RAIL", m, (a + .25, e), tuple(sorted((s * (w - top[0]), s * w))), (z + h - top[1], z + h), .005 if b.close else 0)
        if line and b.near and k in (0, 3):
            b.box("LADDER LINE", line, (a + .27, e - .02), tuple(sorted((s * (w - .034), s * (w + .003)))), (z + h - .022, z + h + .004), 0)
    pitch = .60 if b.near else 1.6
    n = max(1, round((e - a - .25) / pitch))
    y = w - .022
    far = []
    for s in (1, -1):
        for i in range(n):
            p, q = a + .25 + (e - a - .25) * i / n, a + .25 + (e - a - .25) * (i + 1) / n
            c = (p + q) / 2
            lo, hi = z + rail[1] - .01, z + h - top[1] + .01
            for u, v_ in (((p, hi), (c, lo)), ((c, lo), (q, hi))):
                A, E = (u[0], s * y, u[1]), (v_[0], s * y, v_[1])
                b.beam("LADDER LATTICE", m, A, E, .030, .030, 0) if b.close else far.append((A, E))
    if far:
        b.bars("LADDER LATTICE", m, far, .020)
    if b.near and k != 0 or b.close:
        r = max(2, round((e - a - .1) / (.30 if b.close else .60)))
        for i in range(r):
            d = a + .08 + (e - a - .16) * i / (r - 1)
            across = (d, -w + .03, z + .055), (d, w - .03, z + .055)
            b.pipe("LADDER RUNG", m, across, .016, 8) if b.close else b.bars("LADDER RUNG", m, [across], .018)
            if b.close and k == 3:
                b.pipe("RUNG GRIP", "black", [(d, -w + .06, z + .055), (d, w - .06, z + .055)], .0185, 8)


def cladding(b, v, g, w, h, z):
    """The covers over the lowest ladder's rear part: painted below, dark with slots above, the way for hoses and cables at its end."""
    a, e = g.hd - 1.95, g.back
    for s in (1, -1):
        y = sorted((s * (w + .004), s * (w + .020)))
        b.sheet("LADDER CLADDING", "body", [(a, z + h * .98), (a + .34, z + h * .98), (a + .62, z + h * .42), (e - .02, z + h * .42), (e - .02, z - .04), (g.hd + .16, z - .04), (g.hd - .9, z - .02), (a + .66, z - .02)], "side", *y)
        if b.near:
            b.sheet("LADDER SCREEN", "frame_grey", [(a + .36, z + h * .98), (e - .05, z + h * .98), (e - .02, z + h * .44), (a + .64, z + h * .44)], "side", *y)
        for i in range(16 if b.close else 0):
            d = a + .78 + (e - a - 1.0) * i / 15
            for j in range(2):
                b.sheet("SCREEN SLOT", "black", [(d, z + h * (.54 + .20 * j)), (d + .055, z + h * (.54 + .20 * j)), (d + .085, z + h * (.68 + .20 * j)), (d + .030, z + h * (.68 + .20 * j))], "side", *sorted((s * (w + .0195), s * (w + .0212))))
    if b.near:
        b.box("LADDER WINCH", "castiron", (e - .55, e - .15), (-w + .10, w - .10), (z - .02, z + .20), .02)
        b.lathe("WINCH DRUM", "steel", [(0, -.26), (.13, -.26), (.13, -.24), (.085, -.24), (.085, .24), (.13, .24), (.13, .26), (0, .26)], (e - .35, 0, z + .28), "y", 14)
        for s in (1, -1):
            if b.close:
                b.stripes("front", tuple(sorted((s * .06, s * (w - .02)))), (z - .02, z + .34), e + .006, ("lens_red", "plate_white"), step=.08, lean=-s, name="LADDER END", thick=.002, out=-1)
            else:
                b.flat_stripes(tuple(sorted((s * .06, s * (w - .02)))), (z - .02, z + .34), e + .010, ("lens_red", "plate_white"), .08, -s, "LADDER END")
        b.box("LADDER END PLATE", "black", (e - .004, e + .006), (-w + .01, w - .01), (z - .03, z + .36), .004)


def cage(b, v, d, z):
    """The rescue cage, drawn level: floor with round front corners, panels, the middle stand with its levers, doors of tube in the corners, lamps, a water cannon."""
    big = v.cage == "five"
    w, deep, h = (1.10 if big else .98), (1.10 if big else .98), 1.04
    f = z - .62                                                                    # its floor
    d1, d0 = d - .16, d - .16 - deep                                               # the side to the ladder, the front
    c = .30
    o = [(d1, -w), (d1, w), (d0 + c, w), (d0, w - c), (d0, -w + c), (d0 + c, -w)]
    o = rounded(o, .06, 3 if b.close else 0)
    b.sheet("CAGE FLOOR", "alu", o, "top", f, f + .03)
    if b.close:
        b.chequer((d0 + .06, d1 - .04), (-w + c, w - c), f + .03, pitch=.085)
    rim = [(p, q) for p, q in ((d1, w), (d0 + c, w), (d0, w - c), (d0, -w + c), (d0 + c, -w), (d1, -w))]
    for (p0, q0), (p1, q1) in zip(rim, rim[1:]):
        b.beam("CAGE SKIRT", "body", (p0, q0, f + .04), (p1, q1, f + .04), .026, .20, .003)
    for s in (1, -1):                                                              # the sides: a panel with slanting slots, its handrail
        y = tuple(sorted((s * (w - .015), s * w)))
        side = [(d1, f + .12), (d1, f + .70), (d1 - .16, f + .94), (d0 + c + .20, f + .94), (d0 + c, f + .70), (d0 + c, f + .12)]
        holes = []
        if b.close:
            for i in range(5):
                q = f + .22 + .115 * i
                x0 = d1 - .09
                holes.append([(x0, q), (x0 - .36, q), (x0 - .39, q + .05), (x0 - .03, q + .05)])
        b.sheet("CAGE SIDE", "body", side, "side", *y, holes=holes)
        b.pipe("CAGE RAIL", "slats", [(d1, s * (w - .01), f + .12), (d1, s * (w - .01), f + h), (d0 + c, s * (w - .01), f + h), (d0 + .02, s * (w - c - .01), f + h)], .021, 10, bend=.08)
        if b.near:                                                                 # the corner's door: tubes
            at = lambda u, t: (d0 + c - c * u + .01, s * (w - .012 - c * u), f + t)                       # noqa: E731
            b.pipe("CAGE DOOR", "slats", [at(.10, .16), at(.90, .16), at(.90, .92), at(.10, .92), at(.10, .16)], .017, 8, bend=.07)          # one bent tube, a bar across, its net
            b.pipe("CAGE DOOR", "slats", [at(.10, .54), at(.90, .54)], .014, 6)
            for u in (.30, .50, .70) if b.close else ():
                b.pipe("CAGE DOOR BAR", "slats", [at(u, .16), at(u, .92)], .007, 5)
            b.box("CAGE DOOR HINGE", "steel", (at(.06, 0)[0] - .02, at(.06, 0)[0] + .02), tuple(sorted((s * (w - .035), s * (w - .005)))), (f + .50, f + .58), .004)
        b.lamp("CAGE LAMP", "cage_work" + (".L" if s > 0 else ".R"), "work", (.030, .15, .10), (-(d0 - .012), s * (w - c - .10), f + .10), (1, 0, -.25), .006 if b.close else 0, "lens_white")
    # the front: panels with hatched corners, the stand with levers behind it
    m = w - c
    b.sheet("CAGE FRONT", "body", rounded(rect(-m, f + .14, m, f + .92, 0), .03, 2 if b.close else 0), "front", d0 - .002, d0 + .014)
    b.pipe("CAGE RAIL", "slats", [(d0 + .01, -m, f + h), (d0 + .01, m, f + h)], .021, 10)
    if b.near:
        for s in (1, -1):
            if b.close:
                b.stripes("front", tuple(sorted((s * (m - .20), s * (m - .015)))), (f + .19, f + .88), d0 - .002, ("lens_red", "plate_white"), step=.105, lean=s, name="CAGE STRIPES", thick=.002, out=1)
            else:
                b.flat_stripes(tuple(sorted((s * (m - .20), s * (m - .015)))), (f + .19, f + .88), d0 - .004, ("lens_red", "plate_white"), .105, s, "CAGE STRIPES", 1)
        b.box("CAGE STAND", "body", (d0 + .02, d0 + .24), (-.24, .24), (f + .03, f + .98), .02, 2)
        b.beam("CAGE PANEL", "black", (d0 + .13, -.20, f + 1.02), (d0 + .13, .20, f + 1.02), .22, .06, .012)
        for y in (-.12, .12):
            b.pipe("JOYSTICK", "black", [(d0 + .15, y, f + 1.04), (d0 + .15, y, f + 1.13)], .013, 6)
        b.box("CAGE SCREEN", "glass", (d0 + .08, d0 + .19), (-.055, .055), (f + 1.050, f + 1.056), .004)
        for s in (1, -1):                                                          # what carries it at the ladder's tip
            b.sheet("CAGE ARM", "alu", rounded([(d + .06, z - .07), (d + .06, z + .07), (d1 - .02, f + .34), (d1 - .02, f + .04), (d1 + .05, f + .04)], .02, 2 if b.close else 0), "side", *sorted((s * .20, s * .222)))
        b.pipe("LEVEL CYLINDER", "black", [(d + .02, 0.0, z + .05), (d - .06, 0.0, f + .46)], .038, 10)             # keeps it level
        b.pipe("LEVEL ROD", "chrome", [(d - .05, 0.0, f + .50), (d1 - .01, 0.0, f + .16)], .020, 8)
    b.pipe("CAGE AXLE", "steel", [(d, -.30, z), (d, .30, z)], .035, 10)
    b.beam("CAGE BACK", "alu", (d1 - .01, -w + .02, f + .10), (d1 - .01, w - .02, f + .10), .05, .10, .006)
    if v.monitor == "yes":
        b.monitor(d0 + .10, -.44, f + h - .02, 0.0, 0.0, node="cage_monitor", size=.72, mark="Water cannon of the cage")


def high(v):
    g = shape(v)
    a = math.radians(g.lies)
    top = lambda d, z: g.hz + (z - g.hz) * math.cos(a) + (g.hd - d) * math.sin(a)                 # noqa: E731
    tip = g.tip + .34 - .115 * 3
    pivot = top(tip - .10, g.hz + .055 + RISE[3] + .12)
    return max(top(tip + .3, g.hz + .055 + RISE[3] + TALL[3]), top(g.tip + .4, g.hz + .055 + TALL[0]), pivot - .62 + 1.13 + (.16 if v.monitor == "yes" else 0), g.P + .115 + 1.53)


def ahead(v):
    g = shape(v)
    return -(g.tip + .34 - .345 - .26 - (1.10 if v.cage == "five" else .98)) + (.42 if v.monitor == "yes" else .02)


def letters(v):
    g = shape(v)
    return [["side", -(BOX - .42), -.10, g.box - .27, g.box - .19, W - .004]]


def cage_position(g, big=False):
    """Furthest floor edge from the slew axis and its height above frame, metres."""
    a, tip = math.radians(g.raised), math.radians(g.raised - g.bend)
    length = g.hd - (g.tip + .34 - .115 * 3 + BENT) + 2 * g.lower + g.fly
    lift = .055 + RISE[3] + .02
    x = length * math.cos(a) - lift * math.sin(a) + (BENT + .10) * math.cos(tip) - .10 * math.sin(tip)
    z = length * math.sin(a) + lift * math.cos(a) + (BENT + .10) * math.sin(tip) + .10 * math.cos(tip)
    half = 1.10 if big else .98
    # Include the cage width. Bound its rounded corners by the full enclosing rectangle.
    return math.hypot(x - (g.hd - g.p) + .16 + half, half), g.hz + z - .62


def check(v, lay):
    g = shape(v)
    if v.pose == "work" and g.bend > 1 and g.fly < BENT + .20 - .115:
        return ((f"The last piece bends only when it is out of the ladder below it: draw the ladder out to {math.ceil(100 * (BENT + .20 - .115) / (3 * g.one) / 5) * 5:.0f} % or more", ("body_bend", "body_out")),)
    if v.pose == "work" and g.raised < 8 and abs(math.sin(math.radians(g.turn))) < .5 and math.cos(math.radians(g.turn)) > 0:
        return (("So low the ladder would lie in the cab: raise it to 8° or more, or turn it to the side", ("body_raised", "body_turned")),)
    if v.pose == "work":
        reach, floor = cage_position(g, v.cage == "five")
        if floor + (v.frame_z or .825) < 0:
            return (("The cage would go below ground. Raise the ladder or draw it in.", ("body_raised", "body_bend", "body_out")),)
        limit = REACH[v.cage]
        if reach > limit or floor + (v.frame_z or .825) > 30.9:
            return ((f"Outside the ladder's reach with this cage ({limit:g} m across, 30.9 m high). Draw it in.", ("body_out", "body_raised", "body_bend", "body_cage")),)
    if lay is not None and any(p.thing.id in ("blue_bar", "light_bar") for p in getattr(lay, "puts", ())):
        return (("The ladder lies low between the lights on the cab: a bar across the whole roof stands in its way (take the beacons)", ("roof", "body")),)
    if lay is not None and v.wheels and v.frame_z:
        if v.frame_z + high(v) > 4.0:
            return ((f"With the ladder over this cab the truck would be {v.frame_z + high(v):.2f} m high: a lower cab is needed (4.00 m)", ("body", "cab", "height", "design")),)
        if g.wheel[1] > v.length - .30 or g.wheel[0] < BOX + .9:
            return (("The podium has no room for its lockers and legs with the wheels here", ("body_length", "wheelbase", "overhang", "axles")),)
    return ()


O = Option
READY = (
    ready("german", "German: red, white below, a white line", "fire_line", "RAL 3000", "RAL 9010", works="RAL 3000", name="FEUERWEHR", marks="line", second="RAL 7035", hatch="white"),
    ready("german_day", "German: day-glow red, a yellow line", "fire_line", "RAL 3024", "RAL 1026", works="RAL 3024", second="RAL 9010", low="", name="FEUERWEHR", marks="line", hatch="yellow"),
    ready("dutch", "Dutch: red with blue and white stripes", "fire_slant", "RAL 3000", "RAL 9010", works="RAL 3000", second="RAL 9010", low="", name="BRANDWEER", marks="slant", hatch="blue"),
    ready("british", "British: red with yellow squares", "rescue", "RAL 3020", "RAL 1026", works="RAL 3020", second="RAL 7035", low="", name="FIRE", marks="squares", hatch="yellow"),
    ready("red_white", "Red below, white above", "broad", "RAL 3000", "RAL 9010", works="RAL 9010", second="RAL 3000", low="", marks="none", hatch="white"),
    ready("plain", "All red, no marks", "one", "RAL 3000", works="RAL 3000", second="RAL 7035", low="", marks="none", hatch="white"),
)
YES = (O("yes", "Yes", 6), O("no", "No", 3))
MODULE = Body("fire_ladder", "Turntable ladder", make, weight=0, version=2, length=(5.7, 7.2, .05, 6.3), high=high, needs=(("-4_axles", "A truck of the fire service stands on two or three axles"),), gives=("closed", "low_tail", "emergency"), least=lambda v: .5,
              fields=(Field("pose", "Ladder and legs", (O("road", "On the road", 9), O("legs", "Legs out", 0), O("work", "At work", 0))),
                      Number("turned", "Ladder turned", -180, 180, 5, "°", True), Number("raised", "Ladder raised", -15, 75, 1, "°", True), Number("out", "Ladder drawn out", 0, 100, 5, "%", True),
                      Number("bend", "Last piece bent down", 0, 75, 5, "°", True),
                      Field("cage", "Rescue cage", (O("three", "For three", 6), O("five", "For five", 3))), Field("monitor", "Water cannon on the cage", (O("no", "No", 6), O("yes", "Yes", 3))),
                      Field("line", "Line along the ladder", (O("yellow", "Bright yellow", 6), O("white", "White", 2), O("red", "Red", 1), O("none", "None", 2))),
                      Field("shutters", "Shutters", (O("shut", "Shut", 9), O("left", "Open on the left", 0), O("right", "Open on the right", 0), O("open", "Open on both sides", 0))),
                      Field("shutter_look", "Shutters' look", (O("alu", "Aluminium", 7), O("paint", "In the body's colour", 3))), *(f for f in SIGNS if f.id != "scene")),
              usual={"left": ("tank",), "right": ("battery",), "roof": ("blue_beacons",), "front": ("blue_grille",)}, check=check, mass=lambda v: 6.4 + .2 * v.bed, asks=ASKS, letters=letters, ready=READY,
              beside=lambda v: ((BOX + .02, 99.0),), ahead=ahead, standing=lambda v: v.pose != "road", painted={"second": "Rescue cage", "works": "Edges and wheel arches"})
