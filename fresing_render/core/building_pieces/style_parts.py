"""1018t. Pieces whose dimensions come from several bays, or from the frame of a whole part."""
from bisect import bisect_right

from .. import building as B
from ..building_styles import layout
from . import LIGHT
from .mesh import Mesh

CONCRETE = ("plinth", "concrete grey")
FRAME = ("frame", "{frame}")


def prepare(sh):
    sh.layout = layout.of(sh.b, sh.p)
    sh.front = layout.main(sh.b, sh.p)
    sh.continues = False
    if sh.p.body == "round" and "layout" in sh.b.details:
        sh.continues = any(q.on == sh.p.id and "_stage" in q.id for q in sh.b.parts)
        if sh.p.on and "_stage" in sh.p.id:
            sh.foot = sh.p.base
    sh.runs = []
    if "runs" in sh.layout:
        for st, row in enumerate(sh.walls[sh.front].rows):
            sh.runs.extend(layout.runs(sh.layout, st, row))
    if "corners" in sh.layout:
        sh.det = {**sh.det, "corners": "none"}


def opening(sh, i, q, words):
    levels = sh.layout.get("levels", ())
    if 0 <= q.storey < len(levels) and "wall" in levels[q.storey]:
        words["depth"] = min(.8, levels[q.storey]["wall"] * .5)
    if i != sh.front:
        return
    for run in sh.runs:
        if run["storey"] != q.storey or not run["first"] <= q.bay <= run["last"]:
            continue
        if run["kind"] in layout.DECKS:
            words.pop("balcony", None)
            words["rail"] = "none"
        elif run["kind"] == "canopy":
            words["over"] = "none"
        elif run["kind"] == "entrance":
            words.update(leaves=max(2, words.get("leaves", 2)), panel="glazed", opens="slide", beside="none")
    if layout.step(sh.layout, q.storey, q.bay):
        words["landing"] = True


def finishes(sh, i, breaks, ordinary):
    levels = sh.layout.get("levels", ())
    facing = next((r["finish"] for r in sh.layout.get("cladding", ()) if r["wall"] == i), None)
    if levels:
        breaks.extend(sh.floors[1:-1])

    def look(z):
        old = ordinary(z)
        if facing and old[0] == "wall":
            return "wall", ("wall", facing)
        st = min(len(sh.p.heights) - 1, bisect_right(sh.floors, z) - 1)
        if old[0] == "wall" and 0 <= st < len(levels) and "finish" in levels[st]:
            return "wall", ("wall", levels[st]["finish"])
        return old
    return look


def posts(sh):
    axes = sh.layout.get("axes")
    grid = layout.grid(sh.p, axes) if axes else None
    if not grid:
        return False
    xs, ys, size = grid
    r = size / 2
    sh.tag("post", sh.p.id)
    low = sh.p.base if sh.p.on else -.1
    z = sh.eaves
    for x in xs:
        for y in ys:
            sh.m.box(x-r, x+r, y-r, y+r, low, z, FRAME, skip="d")
            if sh.near and "pad" in axes:
                pad = axes["pad"]/2
                sh.m.box(x-pad, x+pad, y-pad, y+pad, low-.01, low+.22, CONCRETE, skip="d")
    if sh.near:
        for a, c in zip(xs, xs[1:]):
            for y in ys:
                sh.m.box(a+r, c-r, y-r, y+r, z-1.6*size, z, FRAME, skip="lr")
        for a, c in zip(ys, ys[1:]):
            for x in xs:
                sh.m.box(x-r, x+r, a+r, c-r, z-1.6*size, z, FRAME, skip="fb")
    if sh.full and "knee" in axes:
        for x in xs:
            for a, c in zip(ys, ys[1:]):
                reach = min(axes["knee"], (c-a-size)/2, (z-low)*.4)
                for y, sign in ((a+r, 1), (c-r, -1)):
                    sh.m.tube([(x, y, z-1.6*size-reach), (x, y+sign*reach, z-1.6*size)],
                              .4*size, FRAME, n=4, caps=(True, True), smooth=False)
    return True


def _steps(sh, i, o, spec):
    z, mid = o.z0, (o.x0 + o.x1) / 2
    half = spec.get("w", 1.4) / 2
    n, rise, depth = layout.flight(spec, z)
    sh.tag("step", o.slot)
    m = Mesh(sh.m.tag)
    if sh.near:
        for k in range(n):
            start = 0 if not k else spec.get("landing", 1.) + (k-1) * spec.get("going", .28)
            end = spec.get("landing", 1.) + k * spec.get("going", .28)
            top = z - k * rise
            m.box(mid-half, mid+half, -end, -start, top-abs(rise)-.04, top, CONCRETE,
                  skip="b" if rise >= 0 or not k else "f")
    else:
        m.box(mid-half, mid+half, -depth, 0, min(z, z-n*rise)-.05, max(z, z-n*rise), CONCRETE, skip="b")
    sh.m.add(m, (*sh.edges[i][0], 0), sh.d[i])


def _landing(sh, run, z):
    """Continue the open deck to the actual stair door, including on a mirrored block."""
    stairs = B.part(sh.b, "stairs")
    if not stairs:
        return None
    i = sh.front
    origin, (dx, dy) = sh.edges[i][0], sh.d[i]
    for j, (a, c) in enumerate(B.wall_edges(stairs)):
        if abs((a[0]-origin[0])*dy-(a[1]-origin[1])*dx) > .01:
            continue
        x = (a[0]-origin[0])*dx + (a[1]-origin[1])*dy
        for door in B.openings(sh.b, stairs, j):
            if door.letter == "a" and abs(door.z0 - z) < .1:
                return x + (door.u0-.25 if run["exit"] == "first" else door.u1+.25)
    return None


def _fins(sh, holes):
    """Split each pair of lights and put a deeper blade at each third bay."""
    for i, row in enumerate(holes):
        if sh.role[i] in ("joint", "party"):
            continue
        lights = [o for o in row if o.q.storey == 1 and o.q.kind == "window"]
        if not lights:
            continue
        sh.tag("post", f"{sh.p.id}/{i}")
        m = Mesh(sh.m.tag)
        for k, o in enumerate(lights):
            mid = (o.x0+o.x1)/2
            m.box(mid-.0325, mid+.0325, -.15, .12, sh.floors[1], sh.eaves, FRAME)
            if k:
                x = (lights[k-1].x1 + o.x0)/2
                m.box(x-.0325, x+.0325, -.30 if k % 3 == 0 else -.15, -.04, sh.floors[1], sh.eaves, FRAME)
        sh.m.add(m, (*sh.edges[i][0], 0), sh.d[i])


def extras(sh, holes):
    i, h = sh.front, sh.house
    if sh.layout.get("fins") and sh.near and h.thin < 2:
        _fins(sh, holes)
    for r in sh.runs:
        st, first, last = r["storey"], r["first"], r["last"]
        if r["kind"] in layout.WIDE:
            continue
        edges = layout.limits(sh.layout, sh.n[i], sh.walls[i].margin, len(sh.walls[i].rows[st]))
        a, c = layout.span(r, edges, sh.n[i])
        d = r.get("d", 1.2)
        row = [o for o in holes[i] if o.q.storey == st and first <= o.q.bay <= last]
        if not row:
            continue
        slot = f"{sh.p.id}/{i}/{st}"
        if r["kind"] in layout.DECKS and sh.level > LIGHT and "exit" not in r:
            h.one(sh, i, "gallery", round(c-a, 3), d, r.get("rail", "bars") if h.thin < 1 else "sheet",
                  1.05, x=a, z=sh.floors[st], slot=slot)
        else:
            canopy = r["kind"] == "canopy"
            z = sh.floors[st]
            if "exit" in r:
                landing = _landing(sh, r, z)
                if landing is not None:
                    if r["exit"] == "first":
                        a = landing
                    else:
                        c = landing
            if canopy:
                head = max(o.z1 for o in row)
                z = head + .18
                if any(t["storey"] == st+1 and t["kind"] in layout.DECKS and
                       t["last"] >= first and t["first"] <= last for t in sh.runs):
                    z = min(z, sh.floors[st+1] - .21)
            sh.tag("canopy" if canopy else "balcony", slot)
            m = Mesh(sh.m.tag)
            if sh.level < LIGHT and h.thin >= 2:
                edge = [(a, -d, z-.15), (c, -d, z-.15), (c, -d, z), (a, -d, z)]
                m.face(edge, FRAME if canopy else CONCRETE)
                if h.thin < 4:
                    m.face([(x, y+.00004, t) for x, y, t in reversed(edge)], FRAME if canopy else CONCRETE)
            else:
                m.box(a, c, -d, 0, z-.15, z, FRAME if canopy else CONCRETE, skip="b")
            if not canopy and sh.near:
                sh.tag("rail", slot)
                m.tag = sh.m.tag
                word = r.get("rail", "bars")
                look = ("panel", "bars {rail}") if word == "bars" else ("panel", "glass") if word == "glass" else CONCRETE
                path = [(a+.04, -.01), (a+.04, .04-d), (c-.04, .04-d), (c-.04, -.01)]
                if "exit" in r and landing is None:
                    path = path[1:] if r["exit"] == "first" else path[:-1]
                if sh.level > LIGHT and h.thin < 1:
                    from .balconies import railing
                    railing(m, word, path, z, z+1.05, sh.level, h.said)
                    path = []
                for u, v in zip(path, path[1:]):
                    m.plank(u, v, -.01, .01, z, z+1., look, skip="ud")
                    m.plank(u, v, -.02, .02, z+1., z+1.05, ("rail", "{rail}"))
            sh.m.add(m, (*sh.edges[i][0], 0), sh.d[i])
    for o in holes[i]:
        if o.words.get("landing") and o.q.kind == "door":
            _steps(sh, i, o, layout.step(sh.layout, o.q.storey, o.q.bay))
    if "corners" in sh.layout and sh.level >= LIGHT and sh.p.body == "walls" and sh.p.taper == 1:
        spec = sh.layout["corners"]
        w, d = spec.get("w", .12), spec.get("d", .022)
        for i, n in enumerate(sh.n):
            if n < 2*w or sh.role[i] in ("party", "joint"):
                continue
            sh.tag("corner", f"{sh.p.id}/{i}")
            for a, c, j in ((0, w, sh.prev[i]), (n-w, n, sh.next[i])):
                if sh.role[j] in ("party", "joint") or any(o.x1 > a and o.x0 < c for o in holes[i]):
                    continue
                m = Mesh(sh.m.tag)
                m.box(a, c, -d, 0, max(0, sh.foot), sh.eaves, ("trim", "{trim}"), skip="b")
                sh.m.add(m, (*sh.edges[i][0], 0), sh.d[i])
