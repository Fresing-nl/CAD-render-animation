"""Small changes in the frame of a house. All dimensions in metres.

There is no cadastral boundary in the book. Use the house width for the
forecourt and garden, test every footprint, and decline uncertain fronts.
"""
from __future__ import annotations

import math

import numpy as np

from . import real_shapes as P
from .world_names import to_segments
from .world_rules import front_doors, gap, wall_rows

PAVING = ("gravel", "concrete", "asphalt")
OPTIONS = {
    "drive": PAVING, "path": PAVING, "terrace": (*PAVING, "sand"),
    "lawn": ("grass", "sand", "gravel"), "shed": ("timber", "brick"),
    "volume": ("extension", "garage"),
    "boundary": tuple(f"{side} {kind}" for side in ("left", "right", "back") for kind in ("hedge", "fence")),
}
FIELDS = (*OPTIONS, "setback", "parked")


def obstacle(laid, house, field, ring, reserved):
    book = laid.book
    low, high = ring.min(0), ring.max(0)
    if (low < book.rect[:2]).any() or (high > book.rect[2:]).any():
        return "the edge of the map"
    if any(book.is_wet(*v) for v in (*ring, ring.mean(0))):
        return "water"
    if book._rails and book._rails.hit(ring, house.values["eaves"] if field == "setback" else 3):
        return "the railway clearance"
    for p in book.in_box(*(low-.5), *(high+.5), ("building", "fence", "street", "water", "tree")):
        if p.name == house.name or p.name in laid.gone:
            continue
        if p.kind == "tree":
            if P.inside(ring, *map(np.atleast_1d, p.at))[0]:
                return p.name
        elif p.closed:
            if any(not P.apart(ring, q, .35) for q in p.shape):
                return p.name
        else:
            width = p.refs.get("outer", p.refs.get("wide", .3))
            if p.name == house.street and field in ("path", "drive"):
                width = p.refs["wide"] - .2
            if gap(ring, True, *book.segs(p)) < width/2 + .05:
                return p.name
    for name, kind, other in reserved:
        if name == house.name and {kind, field} <= {"drive", "parked"}:
            continue
        if not P.apart(ring, other, .04):
            return f"the {kind} of {name}"
    return ""


def plan(laid, p, v, reserved):
    """Return a plan and, on failure, the field and the obstruction."""
    plan = {}
    if not p.front or len(p.shape) != 1 or len(p.walls) != 4 or p.refs.get("fill", 0) < .98:
        return plan, (next(k for k in FIELDS if k in v), "needs a rectangular house with a clear street front")
    side, street, distance = p.front
    _, _, a, b = next(w for w in p.walls if w[0] == side)
    span = math.dist(a, b)
    u = np.subtract(b, a) / span
    back = np.array([-u[1], u[0]])
    depth = float(np.ptp(p.shape[0] @ back))
    # A proposal on a standing place uses the delta. At Make the base is the map.
    delta = v.get("setback", 0) - p.values.get("setback", 0)
    shift = back * delta
    origin = np.add(a, b)/2 + shift
    half = span/2
    distance += delta

    def box(x, y, w, d):
        return np.array([origin + a*u + b*back for a, b in
                         ((x-w/2, y), (x+w/2, y), (x+w/2, y+d), (x-w/2, y+d))])

    parts = {}
    if "setback" in v:
        parts["setback"] = [p.shape[0] + shift]
    if "volume" in v:
        if span < 4:
            return plan, ("volume", "needs at least four metres of back wall")
        garage = v["volume"] == "garage"
        w = 3.4 if garage else min(span-.5, 5.)
        parts["volume"] = [box(half-w/2-.25, depth+.01, w, 5.6 if garage else 3.)]
    if "terrace" in v:
        parts["terrace"] = [box(-span/4, depth+.2, half-.4, 2.8)]
    if "lawn" in v:
        parts["lawn"] = [box(0, depth+3.2, span-.5, 3.5)]
    if "shed" in v:
        parts["shed"] = [box(-half+1.6, depth+7, 2.5, 2.)]
    if "boundary" in v:
        edge, _ = v["boundary"].split()
        if edge == "back":
            ring = box(0, depth+9.5, span, .4)
        else:
            ring = box((half+.7)*(-1 if edge == "left" else 1), 0, .4, depth+9)
        parts["boundary"] = [ring]
    if "drive" in v or v.get("parked"):
        count = v.get("parked", 0)
        width = 2.6 * max(1, count)
        if half < width+.9 or distance < (5 if count else 1.5):
            return plan, ("parked" if count else "drive", "needs more clear space beside the door or before the pavement")
        if "drive" in v:
            parts["drive"] = [box(half-width/2-.2, -distance, width, distance-.2)]
        if count:
            parts["parked"] = [box(half-1.5-2.6*i, -4.8, 2.1, 4.4) for i in range(count)]
    if "path" in v:
        rows = wall_rows(p, v).get(side)
        if rows and "D" not in rows[0]:
            return plan, ("path", "needs a front door on the street wall")
        door = next(np.array(q)+shift for q, _, front in front_doors(p, v) if front)
        road = laid.book.piece(street)
        ds, on = to_segments(door, *laid.book.segs(road))
        k = ds.argmin()
        if ds[k] < road.refs["wide"]/2 + 1.2:
            return plan, ("path", "needs room between the door and the street")
        end = on[k] + (door-on[k]) * (road.refs.get("outer", road.refs["wide"])/2 / ds[k])
        if (door-end) @ back < 1:
            return plan, ("path", "needs a door facing a free stretch of pavement")
        parts["path"] = [np.array([end-u*.65, end+u*.65, door+u*.65, door-u*.65])]
    if span < 3.5 or max(span, depth, distance) > 80:
        return plan, (next(iter(parts), "parked"), "needs a smaller plot or a wider front")
    taken = list(reserved)
    for field, rings in parts.items():
        for ring in rings:
            why = obstacle(laid, p, field, ring, taken)
            if why:
                return plan, (field, f"would run into {why}")
            if field != "setback":
                taken.append((p.name, field, ring))
    reserved.extend(taken[len(reserved):])
    if delta:
        reserved.append((p.name, "setback", parts["setback"][0]))
    return parts, None
