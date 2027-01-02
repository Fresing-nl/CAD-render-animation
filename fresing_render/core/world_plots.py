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


def obstacle(laid, house, field, ring):
    book = laid.book
    low, high = ring.min(0), ring.max(0)
    if (low < book.rect[:2]).any() or (high > book.rect[2:]).any():
        return "the edge of the map"
    if any(book.is_wet(*v) for v in (*ring, ring.mean(0))):
        return "water"
    if laid.rules.rails and laid.rules.rails.hit(ring, house.values["eaves"] if field == "setback" else 3):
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
            return plan, ("path", "needs a front door on the street wall", ("windows", side))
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
            why = obstacle(laid, p, field, ring)
            if why:
                return plan, (field, f"would run into {why}")
            for name, kind, other in taken:
                if name == p.name and {kind, field} <= {"drive", "parked"}:
                    continue
                if not P.apart(ring, other, .04):
                    conflict = [(kind, "")] if name == p.name else []
                    return plan, (field, f"would run into the {kind} of {name}", *conflict)
            if field != "setback":
                taken.append((p.name, field, ring))
    reserved.extend(taken[len(reserved):])
    if delta:
        reserved.append((p.name, "setback", parts["setback"][0]))
    return parts, None


def child(name, field):
    return "plot:" + name + ":" + field


def build(laid, place, out, rects):
    """The extra rooms belong to their parent's edit, never to a new map number."""
    from . import extra_pieces, terrain, workshop as W, workshop_site
    ws, t = place.workshop, place.terrain
    rooms = {r.id: r for r in ws.rooms}
    raw = {h.id: h for h in place.raw.houses}
    for name, parts in laid.plots.items():
        p, v = laid.book.piece(name), laid.changed[name]
        r = rooms[p.refs["rooms"][0]]
        h = raw.get(r.id)
        if h:
            h.plot_parts = set(parts)
        if "setback" in parts:
            shift = parts["setback"][0][0] - p.shape[0][0]
            # The original centre seeds the finish. A move alone should not repaint the house.
            for rid in p.refs["rooms"]:
                out._centres[rid] = np.mean([ws.nodes[i] for i in rooms[rid].nodes], axis=0)
            for k in {i for rid in p.refs["rooms"] for i in rooms[rid].nodes}:
                ws.nodes[k] = tuple(np.add(ws.nodes[k], shift).tolist())
            if h:
                h.ring = h.ring + shift
        for field in ("volume", "shed"):
            if field not in parts:
                continue
            key, q = child(name, field), parts[field][0]
            nodes = tuple(f"{key}.{i}" for i in range(4))
            ws.nodes.update(zip(nodes, map(tuple, q.tolist())))
            garage = v[field] == "garage"
            shed = field == "shed"
            height = 2.4 if shed else 3.
            level = float(t.height(*q.mean(0))) if shed else r.level
            material = "timber" if v[field] == "timber" else "brick red"
            ws.rooms.append(W.Room(key, nodes, "Shed" if shed else v[field].capitalize(), height,
                                   "pitched" if shed else "flat", pitch=25 if shed else 0, level=level))
            for i, a in enumerate(nodes):
                ws.walls.append(W.Wall("wall:"+a, a, nodes[(i+1) % 4], thickness=.18, material=material))
            i = 0 if shed else 2
            ws.openings.append(W.Opening("opening:"+key, "wall:"+nodes[i], math.dist(q[0], q[1])/2,
                                         2.5 if garage else .95, 2.1, kind="roller" if garage else "door"))
        if "boundary" in parts:
            side, kind = v["boundary"].split()
            q = parts["boundary"][0]
            ends = q+np.roll(q, -1, axis=0)
            line = (ends[[1, 3]] if side == "back" else ends[[0, 2]])/2
            st = extra_pieces.Barrier(id=child(name, "boundary"), style="hedge" if kind == "hedge" else "picket",
                                     points=tuple(map(tuple, line.tolist())), height=1.3)
            terrain._checked(st)
            t.stamps.append(st)
            rects.extend(st.areas())
    if laid.plots:
        workshop_site.sync(t, ws)


def _entrances(out):
    """Where there was no specified row, keep the mapped glazing and fit a
    framed door at the checked end of the walk. Explicit openings win."""
    ws, laid = out._place.workshop, out._laid
    rooms = {r.id: r for r in ws.rooms}
    walls = {(w.a, w.b): w for w in ws.walls}
    for name, parts in laid.plots.items():
        if "path" not in parts:
            continue
        p = laid.book.piece(name)
        if p.front[0] in wall_rows(p, laid.changed[name]):
            continue
        door = parts["path"][0][2:].mean(0)
        for rid in p.refs["rooms"]:
            ns = rooms[rid].nodes
            for a, b in zip(ns, ns[1:]+ns[:1]):
                w = walls.get((a, b)) or walls.get((b, a))
                if w and math.dist(door, np.add(ws.nodes[a], ws.nodes[b])/2) < .02:
                    bays = w.more.get("place_bays", [])
                    span = math.dist(ws.nodes[a], ws.nodes[b])
                    w.more["place_bays"] = [[.5, 1., 0., 2.15, "door"]] + [
                        q for q in bays if q[-1] != "door" and
                        (q[2] >= 2.15 or abs(q[0]-.5)*span > .56+q[1]/2)]


def reserve_access(out, drawing):
    """Keep planted ground and late street trees off explicit approaches, even with automatic drives off."""
    for parts in out._laid.plots.values():
        for field in ("path", "drive", "terrace", "parked"):
            for ring in parts.get(field, ()):
                if drawing.access is None:
                    drawing.access = np.zeros_like(drawing.off)
                y, x, mask = P.fill(drawing.g, [ring])
                drawing.access[y, x] |= mask
                # Dense grass interpolates from the neighbouring grid points too.
                drawing.reserve(np.vstack((ring, ring[0])), 0, drawing.access)
    if drawing.access is not None:
        drawing.off |= drawing.access


def paint(out, t):
    """Detailed land can replace the initial paint. Apply the user's choice last."""
    from .world_names import SLOT_KINDS
    _entrances(out)
    g, laid = P.Grid.of(t), out._laid
    rects = []
    for (name, field), (indices, channels) in out._paint.items():
        if field == "ground" and len(indices):
            for a in t.paint:
                a.flat[indices] = 0
            for slot, share in channels.items():
                t.paint[slot].flat[indices] = share
            rects.append(laid.book.piece(name).bounds())
    for name, parts in laid.plots.items():
        for field in ("drive", "path", "terrace", "lawn"):
            if field not in parts:
                continue
            q = parts[field][0]
            rs, cs, mask = P.fill(g, [q])
            j, i = np.nonzero(mask)
            indices = (j+rs.start)*t.shape[1] + i+cs.start
            slot = SLOT_KINDS.index(laid.changed[name][field])
            for a in t.paint:
                a.flat[indices] = 0
            t.paint[slot].flat[indices] = 1
            for ly in out._place.scatter.layers:
                if ly.id != "trees" and ly.channel in t.channels:
                    t.channels[ly.channel].flat[indices] = 0
            out._paint[name, field] = indices, {slot: 1.}
            rects.append((*q.min(0), *q.max(0)))
    if rects:
        t.refresh_areas(rects)


def loose(out, ready):
    from . import car_park_cars, place_things
    laid, t = out._laid, ready.place.terrain
    for name, parts in laid.plots.items():
        for i, q in enumerate(parts.get("parked", ())):
            x, y = q.mean(0).tolist()
            u, v = q[0] - q[3]
            key = child(name, f"car.{i}")
            colour = car_park_cars.COLOURS["car"][(i*3+5) % 12]
            ready.things.append(place_things.Thing(key, ("car", "hatch" if i%2 else "small"),
                                (x, y, float(t.height(x, y))), math.atan2(v, u), colour=colour))
    for name, (x, y, kind, height) in out._trees.items():
        ready.things.append(place_things.Thing("plot:"+name, ("plant", kind, 0), (x, y, float(t.height(x, y))), high=height))


def confirmed(row, out, ready, rooms, stamps, things):
    name, f, to = row.piece, row.field, row.to
    key = child(name, f)
    if f in ("volume", "shed"):
        return key in rooms and "bld "+key in stamps and "roof "+key in ready.parts
    if f == "boundary":
        return key in stamps and key in ready.pieces
    if f == "setback":
        p = out._laid.book.piece(name)
        ws = ready.place.workshop
        r = rooms.get(p.refs["rooms"][0])
        return r and np.allclose(np.mean([ws.nodes[n] for n in r.nodes], 0),
                                 out._laid.plots[name][f][0].mean(0), atol=.02)
    if f == "parked":
        return all(child(name, f"car.{i}") in things for i in range(to))
    return False
