"""Optional style geometry. Generation, checking and drawing use the same bay boundaries."""
from __future__ import annotations

import math

from .. import building as B
from .. import building_shape as S

WIDE = {"shop": "S", "entrance": "D"}
DECKS = ("gallery", "balcony")
_INDEX = (0, 199)
_STOREY = (0, 39)
_FIELDS = {
    "cladding": {"wall": _INDEX, "finish": "look"},
    "levels": {"h": (1.8, 40.), "wall": (.02, 2.), "finish": "look"},
    "runs": {"kind": (*WIDE, *DECKS, "canopy"), "storey": _STOREY, "first": _INDEX, "last": _INDEX,
             "d": (.2, 6.), "rail": ("bars", "glass", "parapet"), "exit": ("first", "last")},
    "steps": {"storey": _STOREY, "bay": _INDEX, "ground": (-5., 40.), "w": (.5, 12.),
              "landing": (.4, 6.), "going": (.15, .6)},
    "axes": {"x": (0., 400.), "y": (0., 400.), "size": (.05, 2.), "pad": (.08, 3.), "knee": (.1, 3.)},
    "balcony": {"d": (.2, 2.), "rail": ("bars", "glass", "parapet")},
    "gallery": {"d": (.8, 2.), "rail": ("bars", "glass", "parapet")},
    "corners": {"w": (.025, .8), "d": (.005, .15)},
    "verges": {"front": (0., 3.), "back": (0., 3.)},
    "thresholds": {"bay": _INDEX, "z": (0., 2.5)},
    "angles": {"storey": _STOREY, "angle": (0., 360.), "put": "letter"},
}
_NEED = {"cladding": ("wall", "finish"), "thresholds": ("bay", "z"), "runs": ("kind", "first", "last", "storey"), "steps": ("storey", "bay"),
         "axes": ("x", "y"), "angles": ("storey", "angle", "put")}


def problems(data, letters, where="layout"):
    from . import _isnum, look_problem
    errors = []

    def number(x, limits):
        return _isnum(x) and limits[0] <= x <= limits[1] and (limits not in (_STOREY, _INDEX) or isinstance(x, int))

    def series(v, limits, n):
        return isinstance(v, list) and 0 < len(v) <= n and all(number(x, limits) for x in v)

    if not isinstance(data, dict):
        return [f"{where} needs named values."]
    for name, value in data.items():
        w = f"{where}, {name}"
        if name in ("bays", "profile"):
            if not series(value, (.3, 1.5) if name == "profile" else (.01, 400.), 40 if name == "profile" else 200):
                errors.append(f"{w} needs a list of positive sizes within its limits.")
            elif name == "profile" and any(not .3 <= c / a <= 1.5 for a, c in zip(value, value[1:])):
                errors.append(f"{w} changes too sharply between floors.")
            continue
        if name in ("sealed", "apron", "inscribe", "fins", "lobby"):
            if not isinstance(value, bool):
                errors.append(f"{w} must be true or false.")
            continue
        if name == "sides":
            if type(value) is not int or value not in (16, 48, 64):
                errors.append(f"{w} needs 16, 48 or 64 sides.")
            continue
        if name == "pier":
            if not number(value, (.02, 5.)):
                errors.append(f"{w} must be between 0.02 and 5 m.")
            continue
        if name not in _FIELDS:
            errors.append(f"{w} is unknown.")
            continue
        rows = [value] if name in ("axes", "corners", "verges", "gallery", "balcony") else value
        if not isinstance(rows, list) or not 1 <= len(rows) <= (40 if name == "levels" else 200):
            errors.append(f"{w} needs a non-empty list within its limits.")
            continue
        for i, row in enumerate(rows):
            at = f"{w} {i + 1}"
            if not isinstance(row, dict) or not set(_NEED.get(name, ())) <= row.keys():
                errors.append(f"{at} needs named values including {', '.join(_NEED.get(name, ()))}.")
                continue
            for key, x in row.items():
                rule = _FIELDS[name].get(key)
                if rule is None:
                    errors.append(f"{at}, {key} is unknown.")
                elif rule == "look":
                    if bad := look_problem("wall", x):
                        errors.append(f"{at} – {bad}")
                elif rule == "letter":
                    if not isinstance(x, str) or x == "-" or x not in letters:
                        errors.append(f"{at} needs a known opening letter.")
                elif key in ("x", "y"):
                    if not series(x, rule, 32) or any(b - a < .05 for a, b in zip(x, x[1:])):
                        errors.append(f"{at}, {key} needs increasing post positions.")
                elif not (x in rule if isinstance(rule[0], str) else number(x, rule)):
                    errors.append(f"{at}, {key} is outside its choices or limits.")
            if name == "axes" and not errors and row.get("pad", 3.) < row.get("size", .18):
                errors.append(f"{at}, the pad is narrower than the post.")
            if name in ("steps", "thresholds") and not errors and any(
                    r["bay"] == row["bay"] and r.get("storey") == row.get("storey") for r in rows[:i]):
                errors.append(f"{at} repeats a bay.")
            if name == "cladding" and not errors and any(r["wall"] == row["wall"] for r in rows[:i]):
                errors.append(f"{at} repeats a wall.")
            if name == "runs" and not errors:
                if "exit" in row and row["kind"] != "gallery":
                    errors.append(f"{at} only a gallery can open onto a stair.")
                if row["last"] <= row["first"] or row["kind"] in WIDE and row["storey"]:
                    errors.append(f"{at} needs two or more bays, and shops and entrances belong at ground level.")
                for other in rows[:i]:
                    if other["storey"] == row["storey"] and other["first"] <= row["last"] and row["first"] <= other["last"] and \
                            any(other["kind"] in group and row["kind"] in group for group in (WIDE, DECKS, ("canopy",))):
                        errors.append(f"{at} overlaps an earlier run.")
    return errors


def of(b, p):
    return b.details.get("layout", {}).get(p.id, {})


def main(b, p):
    return b.details.get("layout_front", {}).get(p.id, 0)


def limits(layout, length, margin, n):
    weights = layout.get("bays", ())
    if len(weights) != n:
        weights = [1] * n
    scale = (length - 2 * margin) / sum(weights)
    edges = [margin]
    for w in weights:
        edges.append(edges[-1] + w * scale)
    return edges


def runs(layout, st, row):
    for r in layout.get("runs", ()):
        if r["storey"] != st or r["last"] >= len(row):
            continue
        if r.get("exit") == "first" and r["first"] or r.get("exit") == "last" and r["last"] != len(row)-1:
            continue
        group = row[r["first"]:r["last"] + 1]
        if r["kind"] in WIDE:
            if "".join(group).strip("-") != WIDE[r["kind"]] or "-" == group[0] == group[-1]:
                continue
        elif r["kind"] in DECKS:
            if not any(c in "AB" for c in group):
                continue
        elif all(c == "-" for c in group):
            continue
        yield r


def span(r, edges, length):
    a = 0 if r.get("exit") == "first" else edges[r["first"]]
    c = length if r.get("exit") == "last" else edges[r["last"] + 1]
    return a, c


def step(layout, st, k):
    return next((r for r in layout.get("steps", ()) if r["storey"] == st and r["bay"] == k), None)


def threshold(data, k, default):
    return next((r["z"] for r in data.get("thresholds", ()) if r["bay"] == k), default)


def placed(b, p, i, layout, length):
    """The actual openings, including hand changes. Never cover a new letter by an old run."""
    wall = p.walls[i]
    out = []
    for st, (row, z) in enumerate(zip(wall.rows, B.floors(p))):
        if not row:
            continue
        edges = limits(layout, length * B.shrink(p, z), wall.margin, len(row))
        joined = {}
        for r in runs(layout, st, row):
            if r["kind"] in WIDE:
                a, c = r["first"], r["last"]
                joined[a if row[a] != "-" else c] = (a, c)
        for k, ch in enumerate(row):
            o = b.openings.get(ch)
            if not o:
                continue
            first, last = joined.get(k, (k, k))
            a, c = edges[first], edges[last + 1]
            width = max(o.w, o.share * (c - a))
            if k in joined:
                width = max(o.w, c - a - layout.get("pier", .24))
            mid = (a + c) / 2
            sill = threshold(layout, k, z+o.sill) if not st and o.kind in ("gate", "door") else z + o.sill
            out.append(B.Placed(ch, o.kind, st, k, mid - width / 2, mid + width / 2, sill, sill + o.h))
    return out


def grid(p, axes):
    """Reject the entire grid if a column or a beam would stand outside the roof."""
    x0, y0, _, _ = S.bbox(p.outline)
    size = axes.get("size", .18)
    pad = axes.get("pad", size)
    xs = [x0 + x for x in axes["x"]]
    ys = [y0 + y for y in axes["y"]]
    if p.body != "posts" or any(c - a <= pad for line in (xs, ys) for a, c in zip(line, line[1:])):
        return None
    if any(not S.inside_shape((x + dx, y + dy), p.outline, p.yards)
           for x in xs for y in ys for dx in (-pad/2, pad/2) for dy in (-pad/2, pad/2)):
        return None
    if any(S.cross(a, c, u, v) for a, c in B.wall_edges(p)
           for u, v in ([((x, ys[0]), (x, ys[-1])) for x in xs] + [((xs[0], y), (xs[-1], y)) for y in ys])):
        return None
    return xs, ys, size


def openings(b, p, wall, length):
    data = of(b, p)
    if "angles" in data:
        w = p.walls[wall]
        out = []
        for st, (row, z) in enumerate(zip(w.rows, B.floors(p))):
            placed_here = False
            for r in data["angles"]:
                if r["storey"] != st or row != r["put"] or row not in b.openings:
                    continue
                o = b.openings[row]
                for i, a, c in angle_pieces(p, r["angle"], st, o.w):
                    if i == wall:
                        out.append(B.Placed(row, o.kind, st, 0, a, c, z + o.sill, z + o.sill + o.h))
                        placed_here = True
            if not placed_here:
                out.extend(B._row(b, row, st, length * B.shrink(p, z), w.margin, z))
        return out
    if data and wall == main(b, p) and ("bays" in data or "runs" in data or "thresholds" in data):
        return placed(b, p, wall, data, length)
    return None


def clear(b, p, i, a, c, depth, near):
    edge = B.wall_edges(p)[i]
    (x, y), (dx, dy), (nx, ny) = edge[0], S.direction(edge), S.outward(edge)
    path = [(x + u * dx + d * nx, y + u * dy + d * ny)
            for u, d in ((a, .01), (a, depth), (c, depth), (c, .01))]
    return not any(S.overlap(path, part.outline) for part in b.parts if not part.on) and not any(
        wall == i and lo < c and hi > a and away < depth for wall, lo, hi, _, away in near)


def flight(step, z):
    rise = z - step.get("ground", 0)
    count = max(1, math.ceil(abs(rise) / .18 - 1e-8))
    return count, rise / count, step.get("landing", 1.) + (count - 1) * step.get("going", .28)


def fit_steps(f):
    layout = f.layout
    if "steps" not in layout:
        return
    p, b, i = f.p, f.b, f.main
    good = []
    occupied = []
    for r in layout["steps"]:
        st, k = r["storey"], r["bay"]
        row = f.rows[i][st] if st < len(p.heights) else []
        o = b.openings.get(row[k]) if k < len(row) else None
        if o and o.kind == "door":
            edges = limits(layout, S.length(f.edges[i]), f.s["margin"], len(row))
            entrance = next((t for t in runs(layout, st, row) if t["kind"] == "entrance" and t["first"] == k), None)
            end = entrance["last"] if entrance else k
            available = edges[end + 1] - edges[k]
            width = max(o.w, available - f.pier if entrance else available * o.share)
            u = (edges[k] + edges[end + 1]) / 2
            half = r.get("w", 1.4) / 2
            z = f.floors[st] + o.sill
            if not st:
                z = threshold(layout, k, z)
            depth = flight(r, z)[2]
            if width <= 2 * half <= available + 1e-8 and not any(
                    a < u + half and c > u - half for a, c in occupied) and clear(
                    b, p, i, u - half, u + half, depth, f.near):
                good.append(r)
                occupied.append((u - half, u + half))
                continue
            if st:
                row[k] = "-"
        b.left_out.append(f"{p.id}: no free landing at door {k + 1} on storey {st + 1}.")
    if good:
        layout["steps"] = good
    else:
        del layout["steps"]


def exposed(p, i):
    return p.body == "walls" and i < len(p.walls) and p.walls[i].role not in ("party", "joint")


def finish(b, p, f, left):
    layout = f.layout
    if "cladding" in layout:
        good = []
        for r in layout.pop("cladding"):
            if exposed(p, r["wall"]):
                good.append(r)
            else:
                left.append(f'{p.id}: no exposed wall {r["wall"]} for that cladding.')
        if good:
            layout["cladding"] = good
    if "thresholds" in layout:
        rows = p.walls[f.main].rows
        good = []
        for r in layout["thresholds"]:
            ch = rows[0][r["bay"]] if rows and r["bay"] < len(rows[0]) else "-"
            if ch in b.openings and b.openings[ch].kind in ("door", "gate") and r["z"]+b.openings[ch].h <= p.base+p.heights[0]-.02:
                good.append(r)
            else:
                left.append(f'{p.id}: no suitable gate or door in bay {r["bay"]+1} for that threshold.')
        if good:
            layout["thresholds"] = good
        else:
            del layout["thresholds"]
    if "profile" in layout or "angles" in layout:
        tower(b, p, f, left)
    balcony = layout.pop("balcony", None)
    if balcony and p.id == "main" and len(p.walls[f.main].rows) > 1:
        row = p.walls[f.main].rows[1]
        if "B" in row and len(row) > 1:
            layout.setdefault("runs", []).append(dict(balcony, kind="balcony", storey=1,
                                                       first=0, last=len(row)-1))
    gallery = layout.pop("gallery", None)
    if gallery and p.id == "main" and B.part(b, "stairs"):
        for st, row in enumerate(p.walls[f.main].rows):
            if st and "A" in row and len(row) > 1:
                layout.setdefault("runs", []).append(dict(gallery, kind="gallery", storey=st,
                                                          first=0, last=len(row)-1, exit="first"))
    if "runs" in layout:
        good = []
        wall = p.walls[f.main]
        for r in layout["runs"]:
            st = r["storey"]
            row = wall.rows[st] if st < len(wall.rows) else ""
            if r in runs(layout, st, row):
                length = S.length(f.edges[f.main])
                edges = limits(layout, length, wall.margin, len(row))
                if r["kind"] in WIDE or clear(b, p, f.main, *span(r, edges, length), r.get("d", 1.2), f.near):
                    good.append(r)
                    continue
            left.append(f'{p.id}: no room or access for the {r["kind"]} across those bays.')
        if good:
            layout["runs"] = good
        else:
            del layout["runs"]


def mirror(b, p, old):
    data = of(b, p)
    if not data:
        return
    i = main(b, p)
    b.details["layout_front"][p.id] = old[i]
    if "bays" in data:
        data["bays"].reverse()
    for r in data.get("cladding", ()):
        r["wall"] = old[r["wall"]]
    rows = p.walls[i].rows
    for r in data.get("runs", ()):
        if "exit" in r:
            r["exit"] = "last" if r["exit"] == "first" else "first"
        n = len(rows[r["storey"]])
        r["first"], r["last"] = n - r["last"] - 1, n - r["first"] - 1
    for r in data.get("thresholds", ()):
        r["bay"] = len(rows[0]) - r["bay"] - 1
    for r in data.get("steps", ()):
        r["bay"] = len(rows[r["storey"]]) - r["bay"] - 1
    if "axes" in data:
        x0, _, x1, _ = S.bbox(p.outline)
        data["axes"]["x"] = [round(x1 - x0 - x, 6) for x in reversed(data["axes"]["x"])]
    for r in data.get("angles", ()):
        r["angle"] = (-r["angle"]) % 360


def angle_pieces(p, angle, st, width):
    """Intersect a ray from the axis with the ring. Walk half the width in each direction,
    including on both sides of the seam. Distances along the walls are at floor height."""
    z = B.floors(p)[st]
    edges = S.edges(B.rings_at(p, z)[0])
    x, y = S.centre(p.outline)
    u, v = math.sin(math.radians(angle)), -math.cos(math.radians(angle))
    start = 0.
    centre = None
    lengths = []
    for edge in edges:
        (a, c), (dx, dy) = edge[0], S.direction(edge)
        n = S.length(edge)
        lengths.append(n)
        det = dx*v - dy*u
        if det < -1e-8:
            along = ((x-a)*v - (y-c)*u) / det
            if -.00001 <= along <= n + .00001:
                centre = start + along
        start += n
    if centre is None or width >= start/2:
        return []
    cuts = []
    past = 0.
    for i, n in enumerate(lengths):
        for at in (centre-start, centre, centre+start):
            a, c = max(0., at-width/2-past), min(n, at+width/2-past)
            if c - a > .001:
                cuts.append((i, a, c))
        past += n
    return cuts


def angles(b, p, data, near, left):
    accepted = []
    for r in data.pop("angles", ()):
        st, ch = r["storey"], r["put"]
        o = b.openings.get(ch)
        if p.body != "round" or st >= len(p.heights) or not o or o.h + o.sill > p.heights[st] - .1:
            left.append(f'{p.id}: the cut at {r["angle"]} degrees has no suitable storey.')
            continue
        cuts = angle_pieces(p, r["angle"], st, o.w)
        if not cuts or any(p.walls[i].role in ("joint", "party") or
                           p.walls[i].rows and p.walls[i].rows[st].strip("-") or
                           any(w == i and lo < c and hi > a for w, lo, hi, _, _ in near)
                           for i, a, c in cuts):
            left.append(f'{p.id}: the cut at {r["angle"]} degrees has no free wall.')
            continue
        for i, _, _ in cuts:
            if not p.walls[i].rows:
                p.walls[i].rows = [""] * len(p.heights)
            p.walls[i].rows[st] = ch
        accepted.append(r)
    if accepted:
        data["angles"] = accepted


def tower(b, p, f, left):
    """Each change of slope is a real part with its own local taper. Only the last carries the cap."""
    data = f.layout
    profile = data.get("profile")
    if not profile:
        angles(b, p, data, f.near, left)
        return
    if p.body != "round" or len(p.heights) != len(profile) or p.on or any(q.on == p.id for q in b.parts):
        left.append(f"{p.id}: the taper needs a round wall and one size per storey.")
        del data["profile"]
        angles(b, p, data, f.near, left)
        return
    hs, walls, knee, cap = p.heights, p.walls, p.knee, p.roof
    requests = data.pop("angles", [])
    levels = data.pop("levels", [])
    q = p
    scale = 1.
    for st, ratio in enumerate(profile):
        if st:
            ring = [(round(x, 3), round(y, 3)) for x, y in B.rings_at(q, B.eaves(q))[0]]
            q = B.Part(f"{p.id}_stage{st}", ring, base=round(B.eaves(q), 3), body="round", on=q.id)
            b.parts.append(q)
            data = b.details["layout"][q.id] = {}
            b.details["layout_front"][q.id] = f.main
        q.walls = [B.Wall(w.role, w.rows[st:st+1], margin=w.margin) for w in walls]
        q.heights = [hs[st]]
        q.taper = round(ratio/scale, 3)
        scale = ratio
        q.knee = knee if st == len(hs)-1 else 0.
        q.roof = cap if st == len(hs)-1 else B.Roof()
        if st < len(levels):
            data["levels"] = [levels[st]]
        data["angles"] = [dict(r, storey=0) for r in requests if r["storey"] == st]
        angles(b, q, data, f.near, left)
    if any(r["storey"] >= len(hs) for r in requests):
        left.append(f"{p.id}: an angular cut is above the last storey.")


def inscribe(plot, yards, width, profile, sides=None):
    """Fit even the widest rim inside the usable land, including the corners of its facets."""
    a, b, c, d = S.bbox(plot)
    candidates = [S.centre(plot)]
    candidates.extend((a + (c-a)*i/10, b + (d-b)*j/10) for i in range(1, 10) for j in range(1, 10))
    room, centre = max(((min(S.to_ring(q, r) for r in [plot, *yards]), q) for q in candidates
                        if S.inside_shape(q, plot, yards)), default=(0., None))
    n = sides or (12 if width < 6 else 16)
    radius = min(width/2 / math.cos(math.pi/n), (room-.01) / max([1., *profile]))
    if radius < 1.05:
        raise B.BuildingError("There is no room for a round body on this plot.")
    points = S.ring(*centre, radius, n)
    k = 3*n//4 - 1
    return [(round(x, 3), round(y, 3)) for x, y in points[k:] + points[:k]]
