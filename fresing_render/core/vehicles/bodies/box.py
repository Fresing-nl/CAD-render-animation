"""The dry-freight box: smooth, sheet between posts, or pressed ribs; two doors or a roller door; doors in the side (task 0883g),
and whatever else one sets in its walls (0893a)."""
from __future__ import annotations

from . import _inside as I, _places as S
from ..truck_frame import Body, Field, Number, Option
from ._closed import CARGO, FLOOR, OPEN, REAR, SUB, W, Closed, base, bearing, front, height, roof, side_door, wall

USUAL = 2.50


def high(v):
    return v.height or USUAL


def make(v, w=W, over=None):
    b = Closed(v, high(v), w)
    behind, beside = v.open in ("rear", "all"), v.open in ("side", "all")
    things, holes, look = S.Things(b, v), {}, {"smooth": "plain"}.get(v.look, v.look)
    inner = "ply_wall" if look == "posts" else "plate_white"                 # (sheets between posts: lined with plywood)
    base(b)
    front(b, z1=over[0] if over else None)
    S.cut_front(b, things)
    for s, name in ((1, "left"), (-1, "right")):
        with b.only(s):
            hole = holes[name] = things.holes(name) if v.places is not None else (side_door(b, .38, min(b.top - .22, FLOOR + 2.02), share=1.0 if beside else 0.0),) if v.side_door in (name, "both") else ()
            if v.places is None and not v.posts:
                wall(b, look, hole, d0=0.0 if over else .07, inside=inner)
            else:
                S.side_wall(b, look, hole, int(v.posts or 0), inside=inner)
    roof(b, "milk" if v.skin == "light" else "body")
    S.cut_roof(b, things)
    fr = S.rear_of(b, v, things, behind, "alu" if v.frame == "usual" else v.frame, face={"posts": .0015, "ribbed": -.0045}.get(v.look, -.0105), **({"hinges": 5 if b.top > 2.8 else 4} if v.rear != "wall" else {}))
    if S.shows(v):
        I.inside(b, v, .056 if look == "ribbed" else .047, .051, holes, fr[0], fr[2])
        I.load(b, v, .15, b.L - .2)
    things.draw()
    boxes = []
    if over:
        from .furniture import nose
        nose(b, *over)
        boxes = [((0, b.L), (-b.h, b.h), (.04, b.top)), ((-over[1], 0), (-b.h, b.h), (over[0], b.top))]
    m = b.finish(boxes, logo=-.0115 if v.look != "posts" else .002)
    if v.places is not None:
        things.sticker(m)
    return m


FIELDS = (Field("look", "Walls", (Option("smooth", "Smooth", 5), Option("posts", "Sheets between posts", 2), Option("ribbed", "Pressed ribs", 1))),
          Field("rear", "Rear", (Option("double", "Two doors", 4), Option("roller", "Roller door", 2), S.CLOSED)),
          Field("side_door", "Door in the side", (Option("none", "None", 5), Option("right", "On the right", 2), Option("left", "On the left", .5), Option("both", "On both sides", .3))),
          height(2.0, 3.0), OPEN(Option("side", "Side doors open", 0), Option("all", "Everything open", 0)), CARGO, S.PLACES,
          *I.fields(Number("posts", "Posts in each wall (sheets between posts)", 3, 20, 1, "", True, I.MORE)))


def check(v, lay):
    yield from S.nothing_opens(v)
    yield from I.check(v, high(v))


def walls(v, lay):
    return S.walls(v, lay, high(v), W)


def stands(v):
    return [["door", {"wall": w, "at": .38}] for w in ("right", "left") if v.side_door in (w, "both")]


def says(v):
    return {**I.says(v, high(v)), **({"posts": max(2, round((v.bed - .16) / .61)) - 1} if v.look == "posts" else {})}


MODULE = Body("box", "Box", make, version=3, weight=5, fields=FIELDS, length=(3.8, 9.6, .05, 6.2), high=lambda v: SUB + high(v) + S.tops(v), width=lambda v: W, floor_at=FLOOR, bearing=bearing,
              gives=("floor", "closed"), mass=lambda v: .45 + .22 * v.bed + I.heavier(v), asks=("bed", "tyres_up", "side_steps"), over_tyres=.10, usual=REAR, check=check, walls=walls, stands=stands, short=("side_door",), says=says)
