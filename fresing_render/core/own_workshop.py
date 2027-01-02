"""Use the same upright inserts on real Workshop walls and site buildings."""
from . import own_opening as own, workshop as W, workshop_far


def family(o):
    return {"double": "door", "roller": "gate", "sectional": "gate"}.get(o.kind, o.kind)


def targets(ws, picked, scope):
    if scope == "one":
        return [picked]
    if scope == "style":
        site = workshop_far.Site(ws)
        key = site.of.get(("openings", picked.id))
        return site.pieces[key].openings if key is not None else [picked]
    return [o for o in ws.openings if o.wall == picked.wall and
            (scope == "side" or abs(o.sill-picked.sill) < 1.6)]


def change(ws, oid, scope, p, protected=()):
    """Apply to a scratch copy. A refusal must never change the live workshop."""
    changed = []
    for o in targets(ws, ws.opening(oid), scope):
        if p is None:
            if "fittings" not in o.more:
                continue
            o.more.pop("fittings")
            if "original_size" in o.more:
                o.width, o.height = o.more.pop("original_size")
        else:
            kind = p["kind"]
            if kind == "balcony":
                if o.sill < 2.4:
                    continue
            elif kind != "lamp":
                if family(o) != kind:
                    continue
                if o.id in protected or o.open:
                    raise W.WorkshopError("Close this door and keep doors used by a film in their original style.")
                o.more.setdefault("original_size", [o.width, o.height])
                o.width, o.height = own.dimensions(p, o.width, o.height)
            o.more["fittings"] = {**o.more.get("fittings", {}), kind: p}
        changed.append(o)
    if not changed:
        raise W.WorkshopError("Pick a matching opening first. A balcony needs an upper opening.")
    topo = W._Topo(ws)
    for o in changed:
        check(topo, o)
    return changed


def check(topo, o):
    sp = W.opening_spec(topo.ws, o.id, topo, o)
    seg = topo.segs[topo.of_wall[o.wall][0]]
    la, ra, lb, rb = W._ends(seg)
    lo, hi = max(la, ra)+.09, min(lb, rb)-.09
    z0, z1 = o.sill, o.sill+o.height+.10
    left, right = o.at-o.width/2, o.at+o.width/2
    for kind, p in o.more.get("fittings", {}).items():
        w, h = own.dimensions(p, o.width, o.height)
        if kind == "lamp":
            ext = w+.16
            if topo.inner_side(o) > 0:
                right += ext
            else:
                left -= ext
            z1 = max(z1, o.sill+min(1.9, o.height*.72)+h/2)
        elif kind == "balcony":
            w, h = own.dimensions(p, o.width+.45, 1.2)
            left, right = min(left, o.at-w/2), max(right, o.at+w/2)
            z1 = max(z1, o.sill+h)
        elif abs(w-o.width)+abs(h-o.height) > .00001 or kind != family(o):
            raise W.WorkshopError("Reset this fitting before changing its fixed size or kind.")
        own.stretched(p, w, h)
    if left < lo or right > hi or z0 < 0 or z1 > sp["wall_height"]:
        raise W.WorkshopError("The wall is too narrow or low for this fitting.")
    for r in topo.openings:
        if r.wall == o.wall and r.id != o.id and r.sill < z1 and r.sill+r.height > z0:
            if r.at-r.width/2 < right+.09 and r.at+r.width/2 > left-.09:
                raise W.WorkshopError("The wall is too narrow between these openings.")


def draw(topo, o, frame, leaf):
    sp = W.opening_spec(topo.ws, o.id, topo, o)
    ix, iy = sp["inner"]
    cx, cy = sp["centre"]
    rules = o.more["fittings"]
    if family(o) in rules:
        frame = W.Part(frame.name, "openings")
        if leaf is not None:
            leaf = W.Part(leaf.name, "openings")
    for kind, p in rules.items():
        w, h = own.dimensions(p, o.width, o.height)
        x, z = 0., o.sill
        if kind == "lamp":
            w, _, h = p["size"]
            x, z = o.width/2+.16+w/2, z+min(1.9, o.height*.72)-h/2
        if kind == "balcony":
            w, h = own.dimensions(p, o.width+.45, 1.2)
            z -= .14
        depth = max(0., min(.10, (sp["thickness"]-p["size"][1])/2))
        m = own.piece(p, w, h, surround=False, depth=depth)
        origin = (cx+iy*x-ix*sp["thickness"]/2, cy-ix*x-iy*sp["thickness"]/2, z)
        world = own.Mesh()
        world.add(m, origin, (iy, -ix))
        start = 0
        for i, n in enumerate(world.N):
            part = leaf if leaf is not None and world.tags[i] in (own.WHAT["door"], own.WHAT["gate"]) else frame
            field, colour = world.looks[world.look[i]]
            glass = field == "glass"
            part.poly(world.V[start:start+n], world.UV[start:start+n], "glass" if glass else "frame",
                      "" if glass else field+colour)
            start += n
    return frame, leaf
