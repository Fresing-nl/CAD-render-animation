"""Curtain side: cloth from the roof to the sill, on straps, smooth, or over drop sides; pushed to the front when open (task 0883g). Its roof slides together or lifts, or sides
and roof are one cover on hoops (0893b: ``_sliding_roof.py``); front and rear wall take doors, windows … (``_places.py``)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _fittings as H, _places as S, _sliding_roof as R
from ._closed import CARGO, FLOOR, OPEN, REAR, SUB, W, Closed, base, bearing, bunch, cloth, cloth_roof, front, height, loading, rear, tape, tape_rear
from ._inside import MORE

USUAL, BOARD, LIFT = 2.60, .60, .45                      # its height · of its boards · how far the roof lifts


def high(v):
    return v.height or USUAL


def roof_open(v) -> float:
    """How far the roof stands open, 0 … 1; with one cover for sides and roof every "open" is that."""
    if v.roof == "fixed":
        return 0.0
    usual = v.open == "all" or v.roof == "cover" and v.open != "closed"
    return (100 if usual else 0) / 100 if v.roof_open is None else v.roof_open / 100


def lifted(v) -> float:
    return LIFT * roof_open(v) if v.roof == "lifts" else 0.0


def drop_sides(b, h=BOARD, down=False):
    """Boards of hollow aluminium between short posts: their latches, their hinges along the floor."""
    n = max(1, round((b.L - .2) / 2.45))
    at = np.linspace(.09, b.L - .10, n + 1)
    y, z0 = b.h - .012, FLOOR + .035
    for k, (a, e) in enumerate(zip(at, at[1:])):
        node = f"side_{k + 1}_l"
        rows = 3 if b.near else 1
        for q in range(rows):
            z = z0 + h * q / rows
            b.box("DROP SIDE", "alu", (a + .045, e - .045), (y - .026, y), (z + .0015, z + h / rows - .0015), .005, both=True, node=node)
            if b.v.close:
                b.box("DROP SIDE", "alu", (a + .046, e - .046), (y - .002, y + .0035), (z + h / rows / 2 - .012, z + h / rows / 2 + .012), 0, both=True, node=node, seg=0)
        if b.near:
            for d in np.linspace(a + .35, e - .35, 3):
                b.box("SIDE HINGE", "galv", (d - .03, d + .03), (y - .002, y + .010), (z0 - .07, z0 + .11), .004, both=True, node=node)
            for d in (a + .10, e - .10):
                b.box("SIDE LATCH", "galv", (d - .03, d + .03), (y - .002, y + .014), (z0 + h - .17, z0 + h - .03), .006, both=True, node=node)
        b.hinge(node, (0, y + .006, z0 - .03), "x", -174, 1.0 if down else 0.0)
    for d in at[1:-1] if b.near else ():
        b.box("STANCHION", "galv", (d - .040, d + .040), (y - .034, y - .002), (FLOOR - .05, b.top - .12), .006, both=True)


def make(v, w=W, board=BOARD, more=None):
    if v.roof == "cover":
        return covered(v)
    b = Closed(v, high(v), w)
    behind, sides = v.open in ("rear", "all"), {"left": (1,), "both": (1, -1), "all": (1, -1)}.get(v.open, ())
    share, up, things = roof_open(v), lifted(v), S.Things(b, v)
    base(b)
    front(b, mat="body")
    S.cut_front(b, things)
    t = b.top + up
    arc = [(b.h - .050 + .048 * np.sin(a), t - .050 + .048 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 5 if b.near else 3)]
    b.run("CANT RAIL", "alu", [(b.h - .10, t - .008), *arc, (b.h - .002, t - .155), (b.h - .014, t - .155), (b.h - .014, t - .045), (b.h - .10, t - .030)], .05, b.L - .09, both=True)
    if v.roof == "fixed":
        cloth_roof(b)
    else:
        R.roof(b, share if v.roof == "slides" else 0.0, v.roof_to, up)
        if b.near:
            R.rails(b, up)
        R.struts(b, up)
        for d in (.036, b.L - .085) if up else ():                           # what closes the gap at the front and the rear
            b.box("ROOF SKIRT", "tarp", (d - .003, d + .003), (-b.h + .06, b.h - .06), (b.top - .008, t - .074), 0, seg=0)
            b.box("CANT RAIL", "alu", (d - .020, d + .030), (-b.h + .09, b.h - .09), (t - .075, t - .012), .008)
    if v.rear == "double":
        fr = rear(b, "double", behind, head=.18)
    else:
        fr = S.rear_wall(b, things, "alu", head=.18) if v.rear == "wall" else rear(b, "roller", behind, head=.18)
    low = FLOOR + board + .02 if v.look == "boards" else b.hem(.080)
    far = 1.0 if v.side_open is None else v.side_open / 100
    for s in (1, -1):
        with b.only(s):
            if v.look == "boards":
                drop_sides(b, board, down=s in sides)
            if s in sides and far > 0:
                pushed(b, v, far, low, up)
            else:
                shut(b, v, low, up, .085, b.L - .100)
    if v.look != "smooth":
        tape(b, b.h + (.0045 if v.look != "boards" and len(sides) < 2 else -.0015), .175, wall=None if sides or up else b.h + .0045)
    if v.rear == "wall":
        S.tape_wall(b, things, fr[0], FLOOR + .10, fr[2] - .07)
    elif not behind and v.rear == "double":
        tape_rear(b, b.L + .010, fr[0], FLOOR + .10, fr[2] - .07)
    seen = behind or bool(sides) or share > .05 or S.shows(v)
    n = 0 if v.post_kind != "slide" or v.look == "boards" or v.open not in ("left", "right", "all") else max(1, round(b.L / 3.3)) - 1 if v.posts is None else int(v.posts)
    room = min(.75, .10 * b.L) + .22 + .13 * n if n else 0                    # posts pushed to one end stand in the load's way there
    loading(b, v, .16 + (room if v.curtain_to != "rear" else 0), b.L - .2 - (room if v.curtain_to == "rear" else 0), seen)
    if seen:
        fitted(b, v)
    things.draw()
    boxes = [((0, b.L), (-b.h, b.h), (.04, b.top)), *more(b)] if more else ()
    return b.finish(boxes, logo=.006 if not sides and not up else False)


def shut(b, v, low, up, d0, d1):
    """A curtain, or what is still drawn of it, from ``d0`` to ``d1``."""
    cloth(b, d0, d1, b.h - .014, low + up, b.top + up - .13, .62 if v.look == "straps" else .74 if v.look == "boards" else 1.24, v.look != "smooth", .016 if v.look != "smooth" else .006)
    if b.v.close and v.open != "closed" and v.look != "boards":              # the webbing sewn on its inside
        for d in np.arange(d0 + .31, d1 - .1, .62):
            b.box("CURTAIN WEBBING", "black", (d - .025, d + .025), (b.h - .020, b.h - .0165), (low + up + .01, b.top + up - .15), 0, both=True, seg=0)
    if v.look == "smooth" and not up:                                        # pulled tight by a rail along its foot
        b.box("CURTAIN RAIL", "alu", (d0, d1), (b.h - .020, b.h + .004), (low - .010 * (not b.tyres), low + .055), .008, both=True)


def pushed(b, v, far, low, up):
    """The curtain pushed together at the front or the rear, by the share ``far``; the posts and boards behind it."""
    wide = min(.75, .10 * b.L)
    n = max(1, round(b.L / 3.3)) if v.posts is None else int(v.posts) + 1
    at = np.linspace(.09, b.L - .10, n + 1)[1:-1]
    if v.look == "boards":
        at = ()
    aft = v.curtain_to == "rear"
    if far < 1:                                                              # half drawn: a part of it hangs as before
        free = (b.L - .185 - wide) * far
        a, e = (.085 + free + wide, b.L - .100) if not aft else (.085, b.L - .100 - free - wide)
        for q in at if v.post_kind != "slide" else ():                      # the bundle hangs beside a post, not in it
            if not aft and a - wide - .06 < q < a + .06:
                a = max(q - .06, .10 + wide)
            elif aft and e - .06 < q < e + wide + .06:
                e = min(q + .06, b.L - .115 - wide)
        if e - a > .5:
            shut(b, v, low, up, a, e)
        start = a - wide if not aft else e
    else:
        start = .10 if not aft else b.L - .115 - wide
    if up:                                                                   # clear of the rams at the corners
        start += .07 if not aft else -.07
    bunch(b, start, b.h + .050, max(low, FLOOR + .036) + up, b.top + up - .13, wide)
    if v.post_kind == "slide" and len(at):                                   # they run in the rail too: pushed to the end, beside the curtain
        at = [(.10 + wide + .12 + .13 * k) if not aft else b.L - .115 - wide - .12 - .13 * k for k in range(len(at))]
    for d in at:
        if up or v.post_kind == "slide":                                     # two pieces, one in the other: it reaches the rail wherever the roof stands
            m = b.top - .12 - .65
            b.box("STANCHION", "galv", (d - .045, d + .045), (b.h - .10, b.h - .03), (FLOOR - .05, m), .008, both=True)
            b.box("STANCHION INSERT", "alu", (d - .035, d + .035), (b.h - .090, b.h - .040), (m - .20, b.top + up - .126), .005, both=True)
            b.rod("STANCHION PIN", "red_hose", [(d, b.h - .108, m - .06), (d, b.h - .022, m - .06)], .008, 8, both=True) if b.near else None
        else:
            b.box("STANCHION", "galv", (d - .045, d + .045), (b.h - .10, b.h - .03), (FLOOR - .05, b.top - .12), .008, both=True)
        if v.post_kind == "slide" and b.near:                                # its trolley above, the lever that locks it below
            b.box("POST TROLLEY", "bar_cast", (d - .055, d + .055), (b.h - .105, b.h - .025), (b.top + up - .185, b.top + up - .1245), .006, both=True)
            b.box("POST LEVER", "red_hose", (d - .012, d + .012), (b.h - .032, b.h - .018), (FLOOR + .10, FLOOR + .46), .005, both=True)
    ends = [.09 if aft else start + wide + .03, *([q for q in sorted(at) if (q > start + wide + .3 if not aft else q < start - .3)] if v.post_kind != "slide" else ()), b.L - .10 if not aft else start - .03]      # (beside the gathered curtain)
    for k in range(int(v.rows or 0)):                                        # slats in pockets on the posts
        z = FLOOR + .30 + .42 * k
        for a, e in zip(ends, ends[1:]):
            if e - a > .3:
                b.box("SIDE SLAT", "alu", (a + .02, e - .02), (b.h - .080, b.h - .052), (z, z + .125), .004, both=True)
                for q in (a + .035, e - .035) if b.near else ():
                    b.box("SLAT POCKET", "galv", (q - .030, q + .030), (b.h - .088, b.h - .044), (z - .020, z + .040), .003, both=True)


def fitted(b, v):
    """What is screwed in: lashing points along the floor, a kick plate on the front wall."""
    if not b.near:
        return
    n = int(v.rings or 0) // 2
    H.lashing(H.Face(b), [(d, b.h - .16) for d in (np.linspace(.45, b.L - .45, n) if n > 1 else [b.L / 2] * n)], FLOOR)
    if v.kick:
        b.box("KICK PLATE", "alu", (.050, .056), (-b.h + .08, b.h - .08), (FLOOR + .002, FLOOR + v.kick), 0, seg=0)


def covered(v):
    """Sides and roof one cover on hoops over a flat bed, behind a front wall that stays."""
    b = Closed(v, high(v))
    share, things = roof_open(v), S.Things(b, v)
    base(b)
    front(b, mat="body", z1=b.top - .10)
    S.cut_front(b, things)
    R.cover(b, share, v.roof_to)
    ends = [d for d, _f in R.bows(b.L + .08, share, v.roof_to, .03)]
    for d in (ends[-1], *((ends[len(ends) // 2], ends[len(ends) // 2 + 1]) if v.roof_to == "both" and share > 0 else (ends[0],) if v.roof_to == "rear" and share > 0 else ())):
        R.end_wall(b, d)
    b.across("REAR SILL", "alu", [(b.L - .06, .03), (b.L + .010, .03), (b.L + .022, .05), (b.L + .022, .14), (b.L, .16), (b.L, FLOOR + .004), (b.L - .06, FLOOR + .004)], -b.h + .05, b.h - .05)
    if b.near:
        f = H.Face(b, rear=True)
        H.buffer(f, b.h - .16, .085, b.L + .018, .14, .10)
    for nm, kind, x, lens, a, z in (("outline_rear", "outline_rear", -b.L - .024, "lens_red", -1, .10), ("outline_box", "outline_front", .004, "lens_white", 1, b.top - .20)):
        b.lamp("END MARKER", nm + ".L", kind, (.022, .11, .042) if a < 0 else (.022, .042, .09), (x, b.h - .30 if a < 0 else b.h - .10, z), (a, 0, 0), .008 if v.close else 0, lens, both=True)
    seen = share > 0 or S.shows(v)
    loading(b, v, .16, b.L - .2, seen)
    if seen:
        fitted(b, v)
    things.draw()
    return b.finish(logo=.004 if not share else False)


def check(v, lay):
    if v.roof == "cover" and v.rear != "double":
        yield "The cover over sides and roof closes the rear too: there is no other rear with it", ("body_rear", "body_roof")
    if v.roof == "slides" and roof_open(v) > 0 and lay.bed < 2 * R.packed(lay.bed, v.roof_to):
        yield "This body is too short for a roof that slides together", ("body_roof",)


def walls(v, lay):
    out = S.walls(v, lay, high(v), W, top=.24)
    for i in ("left", "right"):
        out[i] = replace(out[i], closed="The side is a curtain; doors, windows and hatches go in the front wall and in a closed rear wall (Rear)")
    out["roof"] = replace(out["roof"], closed="The roof is cloth: nothing can be set in it")
    if v.roof == "cover":
        out["rear"] = replace(out["rear"], closed="The cover closes the rear: nothing can be set in it")
    return out


def says(v):
    n = max(1, round(v.bed / 3.3)) - 1 if v.look != "boards" else 0
    return {"roof_open": round(100 * roof_open(v)), "side_open": 100, "posts": n, "rows": 0, "rings": 0, "kick": 0.0}


FIELDS = (Field("look", "Sides", (Option("straps", "Curtain with straps", 5), Option("boards", "Curtain over drop sides", 2), Option("smooth", "Smooth, tight curtain", 1.5))),
          Field("roof", "Roof", (Option("fixed", "Fixed", 1), Option("slides", "Slides together", 0), Option("lifts", "Lifts for loading", 0), Option("cover", "One cover for sides and roof", 0))),
          Field("roof_to", "Slides to", (Option("front", "The front", 1), Option("rear", "The rear", 0), Option("both", "Both ends", 0))),
          Number("roof_open", "Roof open", 0, 100, 5, "%"),
          Field("rear", "Rear", (Option("double", "Two doors", 1), Option("roller", "Roller door", 0), S.CLOSED)),
          height(2.2, 3.0), OPEN(Option("left", "Left side open", 0), Option("both", "Both sides open", 0), Option("all", "Everything open", 0)), CARGO, S.PLACES,
          Number("side_open", "Curtain pushed open", 0, 100, 5, "%", True, MORE), Field("curtain_to", "Curtain gathers at", (Option("front", "The front", 1), Option("rear", "The rear", 0)), group=MORE),
          Number("posts", "Posts in each side", 0, 5, 1, "", True, MORE), Field("post_kind", "Posts", (Option("fixed", "Stand fast", 1), Option("slide", "Slide away", 0)), group=MORE),
          Number("rows", "Side boards between the posts", 0, 4, 1, "", True, MORE), Number("rings", "Lashing points in the floor", 0, 24, 2, "", True, MORE),
          Number("kick", "Kick plate on the front wall", 0, 1.2, .05, "m", True, MORE))
MODULE = Body("curtain", "Curtain side", make, version=4, weight=5, fields=FIELDS, length=(4.2, 9.6, .05, 7.3), high=lambda v: SUB + high(v) + lifted(v) + (.11 if v.roof == "slides" and roof_open(v) > .2 else 0), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .55 + .20 * v.bed + {"fixed": 0, "slides": .12, "lifts": .20, "cover": .10}[v.roof], asks=("bed", "tyres_up"), over_tyres=.10, usual=REAR, check=check, walls=walls, says=says,
              standing=lambda v: lifted(v) > 0 or v.roof == "slides" and roof_open(v) > 0)
