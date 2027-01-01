"""1035k. Projected map outlines and parts to one 1018 Building. See tasks/1035/k-API.md."""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from functools import lru_cache

from . import building as B
from . import building_kinds, building_shape, parts_roofs, place_region
from .parts_roofs import solid as solid

WALL = {"bricks": "brick", "brick": "brick", "stone": "stone_ashlar", "sandstone": "stone_ashlar",
        "limestone": "stone_ashlar", "granite": "stone_rubble", "plaster": "render_smooth",
        "stucco": "render_rough", "render": "render_smooth", "wood": "boards_upright",
        "timber_framing": "half_timber", "glass": "curtain_wall", "concrete": "concrete",
        "concrete_block": "block", "metal": "sheet", "steel": "sheet", "wooden": "boards_lying"}
ROOF = {"tiles": "tiles_pan", "roof_tiles": "tiles_pan", "tile": "tiles_flat", "slate": "slate",
        "metal": "sheet_seam", "steel": "sheet", "zinc": "sheet_seam", "copper": "sheet_seam",
        "glass": "glass", "thatch": "reed", "grass": "green_roof", "gravel": "gravel",
        "bitumen": "bitumen", "tar_paper": "bitumen", "asphalt": "bitumen", "concrete": "tiles_concrete",
        "shingles": "shingles", "wood": "shingles", "eternit": "fibre_cement"}
COLOURS = {"gray": "grey", "darkgrey": "#505458", "lightgrey": "#cdcdcd", "beige": "#e6dac0",
           "silver": "#c0c0c0", "maroon": "#800000", "pink": "#ffc0cb", "purple": "#800080",
           "tan": "#d2b48c", "bronze": "#91613c", "copper": "#9e684c", "teal": "#008080"}
ROLES = {"nave", "aisle", "tower", "choir", "dome", "porch", "wing", "stair_tower", "chimney"}
CHURCH = {"church", "chapel", "cathedral", "basilica"}
KINDS = {"apartments": "block", "commercial": "office", "industrial": "industry",
         "warehouse": "industry", "train_station": "station", "mosque": "church", "temple": "church",
         **dict.fromkeys(CHURCH, "church")}


def _number(value, length=False):
    """No prefix match. A range or a second answer is not one measurement."""
    s = str(value).strip().lower().replace(",", ".").replace("′", "'").replace("″", '"')
    m = re.fullmatch(r"""(\d+(?:\.\d+)?)\s*(m|metres?|meters?|ft|feet|foot|'|")?(?:\s*(\d+(?:\.\d+)?)\s*")?""", s)
    if not m:
        return None
    n, unit, inches = m.groups()
    if unit and not length or inches and unit not in ("ft", "feet", "foot", "'"):
        return None
    v = float(n)
    if unit in ("ft", "feet", "foot", "'"):
        v = (v*12+float(inches or 0))*.0254
    elif unit == '"':
        v *= .0254
    return v if v <= (1200 if length else 400) else None


def _dimensions(tags, fallback, guesses):
    def read(key, length=False):
        v = _number(tags.get(key), length)
        if v is None and key in tags:
            guesses.append("ignored " + key)
        return v

    base = read("min_height", True)
    low = read("building:min_level") or 0
    if base is None:
        base = 3*low
        if low:
            guesses.append("base from levels")
    top = read("height", True)
    levels = read("building:levels")
    rise = read("roof:height", True)
    if rise is None and (roof_levels := read("roof:levels")):
        rise = 3*roof_levels
        guesses.append("rise from levels")
    if top is None:
        if levels:
            top = levels*3 + (rise or 0)
            guesses.append("height from levels")
        else:
            top = fallback or base+6
            guesses.append("height")
    count = round(levels-low) if levels else None
    if count is None:
        guesses.append("storeys")
    return base, top, count, rise


def _colour(word):
    word = word.replace("gray", "grey")
    if re.fullmatch("#[0-9a-f]{3}", word):
        return "#" + "".join(c*2 for c in word[1:])
    if re.fullmatch("#[0-9a-f]{6}", word) or word in "red brown dark yellow white cream grey black oak green blue orange".split():
        return word
    return COLOURS.get(word.replace("_", ""))


def _finishes(use, parent, neighbours, style):
    wall, roof = "brick brown", "tiles_pan red"
    if use in CHURCH or use in ("castle", "townhall"):
        wall, roof = "stone_ashlar #c2b49c", "slate #495564"
    elif use in ("mosque", "temple"):
        wall, roof = "render_smooth cream", "sheet_seam #568780"
    elif use in ("industrial", "warehouse", "train_station", "station", "stadium"):
        wall, roof = "concrete_panel grey", "sheet_seam #77828b"
    elif use in ("office", "tower", "commercial"):
        wall, roof = "curtain_wall #758a96", "bitumen dark"
    elif style == "it_old_town":
        wall, roof = "render_rough cream", "tiles_barrel orange"
    out = {}
    for key, slot, table, default in (("building", "wall", WALL, wall), ("roof", "roof", ROOF, roof)):
        for attr, decode, usual in (("material", table.get, default.split()[0]), ("colour", _colour, default.split()[1])):
            tag = key+":"+attr
            found = Counter(filter(None, (decode(str(t.get(tag, "")).lower()) for t in neighbours)))
            out[tag] = decode(parent.get(tag, "")) or (found.most_common(1)[0][0] if found else usual)
    return out


def _looks(tags, defaults, guesses):
    out = {}
    for key, slot, table in (("building", "wall", WALL), ("roof", "roof", ROOF)):
        pieces = []
        for attr, decode in (("material", table.get), ("colour", _colour)):
            tag = key+":"+attr
            value = decode(tags.get(tag, ""))
            if not value:
                guesses.append(tag)
            pieces.append(value or defaults[tag])
        out[slot] = " ".join(pieces)
    out["flat"] = out["roof"]
    return out


def _role(use, tags, shape, w, h, top, main):
    role = tags.get("building:part", "")
    role = {"steeple": "tower", "minaret": "tower", "stairs": "stair_tower", "staircase": "stair_tower",
            "entrance": "porch", "apse": "choir", "spire": "tower", "transept": "wing"}.get(role, role)
    if role in ROLES:
        return role, 1.
    if tags.get("man_made") == "chimney":
        return "chimney", 1.
    if shape in ("dome", "onion"):
        return "dome", .95
    if top > 3*max(w, h) and max(w, h) < 3 and use not in CHURCH:
        return "chimney", .8
    if shape == "spire" or top > 1.6*max(w, h):
        return ("stair_tower", .6) if use in ("apartments", "office") and max(w, h) < 6 else ("tower", .85)
    if not main and top < 4.5 and w*h < 25:
        return "porch", .6
    if use in CHURCH:
        if main:
            return "nave", .8
        if max(w, h) > 2*min(w, h) or shape == "skillion":
            return "aisle", .75
        return "choir", .5
    return "wing", .5


def evidence(*sources):
    """Plain tags in increasing order of authority. Normalise aliases before merging."""
    out = {}
    aliases = {"year": "start_date", "style": "building:architecture", "architecture": "building:architecture",
               "material": "building:material", "colour": "building:colour", "color": "building:colour",
               "building:color": "building:colour", "roof:color": "roof:colour"}
    for source in sources:
        tags = {k: str(v).strip().lower() for k, v in (source or {}).items() if v is not None}
        for key, value in tags.items():
            name = aliases.get(key, key)
            out[name] = tags.get(name, value)
    return out


def built(tags):
    date = re.fullmatch(r"(?:c\.? *|~)?(\d{3,4})(?:-\d{2}(?:-\d{2})?)?", tags.get("start_date", ""))
    return int(date[1]) if date else 0


def finishes(tags, wall, roof, guesses):
    """Fill just the missing fields of an outline from its family."""
    defaults = {}
    for key, look in (("building", wall), ("roof", roof)):
        defaults[key+":material"], defaults[key+":colour"] = look.split()
    return _looks(tags, defaults, guesses)


def _plan(row, edit):
    import manifold3d as m
    try:
        dx, dy = edit.get("move", (0, 0))
        rings = [[(float(x)+dx, float(y)+dy) for x, y in r] for r in row.get("rings", ())]
        if not rings or any(len(r) < 3 or any(not abs(v) <= 1e6 for q in r for v in q) for r in rings):
            return m.CrossSection()
        return m.CrossSection(rings, m.FillRule.EvenOdd).simplify(.001)
    except (ValueError, TypeError, OverflowError):
        return m.CrossSection()


def _record(b, region, source, tags, dims, guesses, use, defaults, on):
    base, top, count, rise = dims
    # Intersections can leave a backtrack of a few nanometres on a sloped wall.
    clean = region.simplify(.00001)
    rings = [[tuple(xy) for xy in r.tolist()] for r in (region if clean.is_empty() else clean).to_polygons()]
    # Clipper can return holes before the outside after a simplification.
    rings.sort(key=building_shape.area, reverse=True)
    pid = "main" if not b.parts else "part_" + str(len(b.parts))
    p = B.Part(pid, rings[0], rings[1:], base=base, on=on)
    data = parts_roofs.style(p, tags, rise, guesses)
    if "height from levels" in guesses:
        # Levels describe the walls. A pitch adds its own rise above them.
        top = min(1200., top-(rise or 0.)+data["rise"])
    if data["rise"] > top-base-1.8:
        guesses.append("rise limited to fit height")
        rise = min((top-base)*.6, max(0., top-base-1.8))
        data = parts_roofs.style(p, tags, rise, guesses)
    wall = top-base-data["rise"]
    x, y, x1, y1 = region.bounds()
    role, confidence = _role(use, tags, data["shape"], x1-x, y1-y, top-base, not b.parts)
    if len(p.outline) >= 8 and not p.yards:
        # A faceted drum has no long wall. 1018 shades its sides continuously.
        lengths = [math.dist(a, c) for a, c in B.wall_edges(p)]
        if min(lengths) > .85*max(lengths) and min(x1-x, y1-y) > .85*max(x1-x, y1-y):
            p.body = "round"
    hall = role in ("nave", "aisle", "choir", "chimney") or (
        role == "wing" and use in CHURCH | {"temple", "mosque", "synagogue"})
    n = count or (1 if hall else round(wall/3))
    n = min(B.STOREYS_MOST, max(1, math.ceil(wall/40), min(n, int(wall/1.8))))
    if count is not None and n != count:
        guesses.append("storeys limited to fit height")
    p.heights = [wall/n]*n
    p.looks = _looks(tags, defaults, guesses)
    if role == "tower":
        p.looks["frame"] = "timber #362e26"
    data.update(source=source, role=role, confidence=confidence, guesses=list(dict.fromkeys(guesses)))
    b.more["real_parts"][pid] = data
    b.parts.append(p)
    return pid


def _walls(b):
    """Index collinear wall spans once. Blank just the bays hidden by another volume."""
    data = b.more["real_parts"]
    lines = defaultdict(list)
    for p in b.parts:
        for i, (a, c) in enumerate(B.wall_edges(p)):
            length = math.dist(a, c)
            if not length:
                continue
            x, y = (c[0]-a[0])/length, (c[1]-a[1])/length
            sign = 1 if x > 1e-8 or abs(x) <= 1e-8 and y > 0 else -1
            key = (round(x*sign, 6), round(y*sign, 6), round((x*a[1]-y*a[0])*sign, 4))
            start = (a[0]*x+a[1]*y)*sign
            lines[key].append((p, i, start, start+length*sign, sign))
        p.walls = [B.Wall() for _ in B.wall_edges(p)]
    door = None
    for line in lines.values():
        for p, i, a, c, sign in line:
            role = data[p.id]["role"]
            length = abs(c-a)
            blocked = []
            for other, _, end, start, direction in line:
                if direction == sign:
                    continue
                u, v = max(0., (start-a)*sign), min(length, (end-a)*sign)
                if v-u > .001:
                    blocked.append((u, v, other.base, B.eaves(other)+data[other.id]["rise"]))
            if blocked:
                data[p.id].setdefault("blocked", {})[str(i)] = [list(span) for span in blocked]
            w = p.walls[i]
            w.role = "yard" if i >= len(p.outline) else "side"
            bays = min(100, max(0, int((length-.4)/(3.6 if role in ("nave", "choir") else 2.8)+.4)))
            if role == "porch" and bays:
                bays = 1
            if role == "tower" and bays:
                bays = min(2, max(1, int((length-.4)/2.4)))
            for st, z in enumerate(B.floors(p)[:-1]):
                h = p.heights[st]
                letter = {"stair_tower": "C", "tower": "L", "chimney": "-"}.get(role, "W")
                if role in ("nave", "aisle", "choir", "wing") and h >= 5.5:
                    letter = "H"
                if role == "tower":
                    # The bell chamber is open, the shaft below it mostly solid.
                    letter = "L" if st == len(p.heights)-1 else "N" if st == len(p.heights)//2 else "-"
                if h < 2.5:
                    letter = "-"
                row = []
                for j in range(bays):
                    mid = w.margin+(j+.5)*(length-2*w.margin)/bays
                    covered = any(u-1.0 < mid < v+1.0 and z < high-.01 and z+h > low+.01 for u, v, low, high in blocked)
                    row.append("-" if covered else letter)
                    if z == 0 and not covered and letter != "-" and w.role != "yard":
                        rank = (role == "porch", role in ("wing", "nave", "aisle"), length, -abs(2*j+1-bays))
                        if door is None or rank > door[0]:
                            door = rank, w, j
                w.rows.append("".join(row))
            if any(u < .01 and v > length-.01 and lo <= p.base and hi >= B.eaves(p) for u, v, lo, hi in blocked):
                w.role = "joint"
    if b.more["map_context"]["tags"].get("building") == "stadium":
        # Seats rise to 2.71 m. Leave a solid backing below the upper boxes.
        for p in b.parts:
            for w in p.walls:
                for i, z in enumerate(B.floors(p)[:-1]):
                    if z < 2.71:
                        w.rows[i] = "-"*len(w.rows[i])
    if door:
        _, w, j = door
        w.role = "front"
        w.rows[0] = w.rows[0][:j]+"D"+w.rows[0][j+1:]


@lru_cache(maxsize=256)
def _style(country, year):
    return place_region.for_country(country, year)["house_style"]


def make(outline, parts, *, country="", year=0, neighbours=(), edits=None, record=None):
    """Input rows have id, closed rings in local metres and q's unaltered string tags."""
    import manifold3d as m
    edits = edits or {}
    name = str(outline["id"])
    parent = evidence(record, outline.get("tags"), edits.get(name, {}).get("tags"))
    year = year or built(parent)
    context = {"tags": parent, "country": country, "year": year, "outline": name}
    use = parent.get("building", "yes")
    kind = KINDS.get(use, use if use in building_kinds.KINDS else "detached")
    b = B.Building(kind, _style(country, year or 2000), year=year or 2000,
                   more={"real_parts": {}, "map_context": context})
    b.openings = {"W": B.Opening(w=1.2), "D": B.Opening("door", 1., 2.2, 0.),
                  "C": B.Opening(w=.9), "H": B.Opening(w=1.25, h=3.5, sill=1.6),
                  "L": B.Opening("louvre", 1.15, 1.85, .45, words={"depth": .22}),
                  "N": B.Opening("blind", .35, .9, .8)}
    site = _plan(outline, edits.get(name, {}))
    if site.is_empty() or edits.get(name, {}).get("delete"):
        b.left_out.append(f"{name} has no usable outline or was deleted.")
        return b
    parts = sorted(parts, key=lambda row: str(row["id"]))
    nearby = list(neighbours) + [row.get("tags", {}) for row in parts if not edits.get(str(row["id"]), {}).get("delete")]
    defaults = _finishes(use, parent, nearby, b.style)
    b.looks = _looks(parent, defaults, [])
    fallback = _number(parent.get("height"), True) or 3*(_number(parent.get("building:levels")) or 0)
    candidates = []
    seen = set()
    for row in parts:
        source = str(row["id"])
        edit = edits.get(source, {})
        if edit.get("delete"):
            continue
        if source in seen or len(seen) >= 900:
            b.left_out.append(f"{source} repeated or beyond 900 parts.")
            continue
        seen.add(source)
        tags = evidence(row.get("record"), row.get("tags"), edit.get("tags"))
        guesses = []
        dims = _dimensions(tags, fallback, guesses)
        region = _plan(row, edit)
        if edits.get(name, {}).get("move") and source != name:
            region = region.translate(edits[name]["move"])
        if region.is_empty() or dims[1]-dims[0] < .1 or dims[1] > 1200:
            b.left_out.append(f"{source} has no usable plan or height.")
            continue
        # A hand change wins. Otherwise a taller through-tower cuts a lower hall.
        candidates.append(((dims[0], not edit, "height" in guesses, -dims[1], -region.area(), source), source, region, tags, dims, guesses))
    ground = m.CrossSection()
    pieces, upper = [], []
    for _, source, region, tags, dims, guesses in sorted(candidates):
        clipped = region ^ site
        if clipped.area() < region.area()-.001:
            b.left_out.append(f"{source} outside the outline was cut away.")
        if dims[0]:
            upper.append((clipped, source, tags, dims, guesses))
            continue
        clipped -= ground
        if clipped.is_empty():
            b.left_out.append(f"{source} is outside or covered by another part.")
            continue
        pieces.extend((area, source, tags, dims, guesses) for area in clipped.decompose() if not area.is_empty())
        # Keep the original cutting edge. Clipping it twice can round it back
        # inside the site and leave a false courtyard at the front of a tower.
        ground += region

    # Fill survey cracks from one adjacent wall. Preserve every hole in the original site.
    guesses = []
    dims = _dimensions(parent, None, guesses)
    for gap in (site-ground).decompose():
        if gap.is_empty():
            continue
        if pieces and gap.offset(-.04).is_empty() and _join_gap(gap, pieces):
            continue
        if dims[0] or dims[1] < .1 or dims[1] > 1200:
            b.left_out.append(f"{name} has no usable ground height.")
        else:
            pieces.append((gap, name, parent, dims, guesses))

    # Process the largest ground plan first for 1018. A tower can be taller than a nave.
    occupied = []

    def put(area, source, tags, dims, guesses, on=""):
        pid = _record(b, area, source, tags, dims, guesses.copy(), use, defaults, on)
        p = b.parts[-1]
        high = B.eaves(p)+b.more["real_parts"][pid]["rise"]
        occupied.append((high, area, pid, p.roof.type == "flat"))

    for item in sorted(pieces, key=lambda x: -x[0].area()):
        put(*item)
    for clipped, source, tags, dims, guesses in upper:
        # Split at support boundaries too. Each fragment has exactly one 1018 parent.
        base = dims[0]
        bearing = []
        for high, area, pid, flat in occupied:
            if high > base+.000001:
                clipped -= area
            elif flat and abs(high-base) <= .000001:
                bearing.append((area, pid))
        if clipped.is_empty():
            b.left_out.append(f"{source} is outside or covered by another part.")
            continue
        for support, pid in bearing:
            for area in (clipped ^ support).decompose():
                if not area.is_empty():
                    put(area, source, tags, dims, guesses, pid)
            clipped -= support
        if not clipped.is_empty():
            b.left_out.append(f"{source} has an unsupported area at {base:g} m, left out.")
    _walls(b)
    inherited = {key for key, decode in (("building:colour", _colour), ("roof:colour", _colour),
                                          ("building:material", WALL.get), ("roof:material", ROOF.get))
                 if decode(parent.get(key, ""))}
    for info in b.more["real_parts"].values():
        if info["confidence"] < 1:
            info["guesses"].append("role " + info["role"])
        # A known parent material remains a fact on a child without an override.
        info["guesses"] = [g for g in info["guesses"] if g not in inherited]
    return b


def _join_gap(gap, pieces):
    for i, (area, source, tags, dims, guesses) in enumerate(pieces):
        joined = area+gap
        if len(joined.decompose()) == 1:
            pieces[i] = (joined, source, tags, dims, guesses+["closed gap"])
            return True
    return False


def from_map(outline, parts, local, *, relation=None, **options):
    """Adapt q's Things to make(). Pass geo.Local and either nearby parts or an explicit relation."""
    def projected(thing):
        rings = [list(zip(*local.xy(r[:, 0], r[:, 1]))) for r in thing.rings]
        return dict(id=thing.id, rings=rings, tags=thing.tags)

    missing = []
    if relation is not None:
        ids = {key for role, key in relation.members if role == "part"}
        parts = [p for p in parts if p.id in ids]
        missing = sorted(ids.difference(p.id for p in parts))
        options["record"] = evidence(options.get("record"), getattr(relation, "tags", None))
    parent = projected(outline)
    rows = [projected(p) for p in parts]
    # Geographic projection can turn a straight frontage into a hairline courtyard.
    # Snap a whole sub-edge only when both ends lie on the same outline segment
    # within the plan cleaner's 1 mm tolerance. The site itself stays untouched.
    outer = next(iter(parent["rings"]), [])
    step = .00001 if outer and building_shape.area(outer) > 0 else -.00001
    edges = [e for e in building_shape.edges(outer) if math.dist(*e) > .001] if outer else []
    for row in rows:
        for ring in row["rings"]:
            if len(ring)*len(edges) > 50000:
                continue
            for i, point in enumerate(ring):
                other = ring[i-1]
                for a, c in edges:
                    distance, end = building_shape.to_edge(point, a, c)
                    if distance > .001:
                        continue
                    d, start = building_shape.to_edge(other, a, c)
                    if d <= .001 and max(distance, d) > 1e-7:
                        # Cross the boundary by 10 microns so rounding two intersections
                        # cannot leave the whole edge just inside. make clips to the site.
                        dx, dy = building_shape.direction((a, c))
                        ring[i-1], ring[i] = [(x+dy*step, y-dx*step) for x, y in (start, end)]
                        break
    b = make(parent, rows, **options)
    b.left_out.extend(f"{key} is missing from the building relation." for key in missing)
    return b


def draw(b, level="normal", *, edits=None):
    """1018 Drawn with mapped caps. Keep the existing openings, materials, tags and shared pieces."""
    from dataclasses import replace

    import numpy as np

    from . import building_draw as D
    from .building_pieces import looks, mapped_details
    from .building_pieces.mesh import Mesh, Pack

    # Ask for walls up to the eaves only. Remove temporary lids and roof fittings.
    walls = replace(b, parts=[replace(p, roof=B.Roof()) for p in b.parts])
    d = D.draw(walls, {"near": "full", "normal": "light", "far": "block"}[level])
    pack = d.mesh
    skip = {D.WHAT[k] for k in ("roof", "solar", "vents", "roof window", "antenna", "dish")}
    keep = ~np.isin(pack.tag % D.STEP, list(skip))
    corners = np.repeat(keep, pack.N)
    for k in pack.KEYS:
        v = getattr(pack, k)
        if v is not None:
            setattr(pack, k, v[corners if k in ("V", "UV", "D", "P") else keep])
    d.puts = [x for x in d.puts if x.tag % D.STEP not in skip]
    caps = Mesh()
    for p in b.parts:
        if p.id not in d.slots:
            d.slots.append(p.id)
        tag = d.slots.index(p.id)*D.STEP
        eaves = B.eaves(p)
        obj = solid(b, p, level)
        flat = b.more["real_parts"][p.id]["shape"] == "flat"
        # Leave the horizontal shoulders around an inscribed dome in the cut.
        if not flat:
            obj = obj.trim_by_plane((0, 0, 1), eaves-1e-5)
        mesh = obj.to_mesh64()
        if not flat and level != "far":
            # Board or flashing at the wall plate. Leave the sides of a joint clear.
            caps.tag = tag + D.WHAT["eaves"]
            for i, (a, c) in enumerate(B.wall_edges(p)):
                if p.walls[i].role != "joint" and i not in p.roof.ends:
                    caps.plank(a, c, -.17, 0, eaves-.13, eaves, looks.choice("roof", p.looks["roof"]))
        triangles = mesh.vert_properties[mesh.tri_verts]
        normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
        verge = set()
        if level == "near" and p.roof.ends:
            # Only a shared edge of an upright and a sloping face can carry a verge.
            for i, j, k in mesh.tri_verts[normals[:, 2] > 1e-9]:
                verge.update(((j, i), (k, j), (i, k)))
        for ids, tri, normal in zip(mesh.tri_verts, triangles, normals):
            nx, ny, nz = normal
            vertical = abs(nz) < 1e-9
            if tri[:, 2].max() < eaves-1e-6 or vertical and tri[:, 2].max() <= eaves+1e-6:
                continue
            if not flat:
                tri[:, 2] = np.maximum(tri[:, 2], eaves)
            caps.tag = tag + D.WHAT["gable" if vertical else "roof"]
            slot = "wall" if vertical else "roof"
            # Equal planes share a course direction and a common origin, even across a diagonal.
            run = math.hypot(nx, ny)
            if run > 1e-10:
                u, v = -ny/run, nx/run
                norm = math.hypot(nz, run)
                uv = [(x*u+y*v, (z*run-(x*v-y*u)*nz)/norm) for x, y, z in tri]
            else:
                uv = tri[:, :2].tolist()
            caps.face(tri.tolist(), looks.choice(slot, p.looks[slot]), uv, top=eaves)
            if vertical and verge:
                for j, k in ((0, 1), (1, 2), (2, 0)):
                    r, s = tri[j], tri[k]
                    if (ids[j], ids[k]) not in verge or abs(r[2]-s[2]) < .02:
                        continue
                    for i in p.roof.ends:
                        v, w = B.wall_edges(p)[i]
                        dx, dy = w[0]-v[0], w[1]-v[1]
                        length = math.hypot(dx, dy)
                        if (r[0]-s[0])*dx+(r[1]-s[1])*dy <= 0 or p.walls[i].role == "joint":
                            continue
                        if all(abs((q[0]-v[0])*dy-(q[1]-v[1])*dx) < 1e-5 for q in (r, s)):
                            caps.tag = tag + D.WHAT["verge"]
                            caps.tube([q+np.array((.06*dy/length, -.06*dx/length, 0)) for q in (r, s)],
                                      .1, looks.choice("roof", p.looks["roof"]), n=6, caps=(True, True))
                            break
    d.mesh = Pack.join([pack, Pack.of(caps)])
    for info in b.more["real_parts"].values():
        d.said.update(f"{info['source']} guess – {msg}" for msg in info["guesses"])
    mapped_details.civic(b, d, edits)
    return d
