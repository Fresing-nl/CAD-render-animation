"""1046a. Fit 1018 walls into the exposed polygons of an editable block body.

Work in the wall's (distance, height) plane. Only complete rectangles get
openings. The rest (including triangles under sloping roofs) closes in the
same finish. A side/storey choice lives on the source, even when covered.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import manifold3d as m
import numpy as np

from . import block_body as body, building as B, building_draw as D
from . import building_gen as G, building_kinds as K, building_styles as ST
from .building_pieces import looks as LK
from .building_pieces.mesh import Mesh, Pack

EPS = body.EPS
CS = m.CrossSection
KINDS = {"office": "Office", "industry": "Hall", "row": "House", "school": "School",
         "shop": "Shop", "flats": "Flats", "hotel": "Hotel", "detached": "Detached house"}


def choices(blocks, kind="", style="", country=""):
    w, d, h = np.ptp(np.concatenate([b["v"] for b in blocks]), axis=0)
    if not kind:
        kind = ("industry" if w*d >= 280 and h < 10 else
                "office" if w*d >= 160 or h > 10 else "row")
    if not style:
        default = {"office": "town_ribbon", "industry": "sheet_depot", "school": "town_campus",
                   "flats": "town_gallery"}.get(kind, "nl_today")
        fits = dict(ST.fitting(kind, country)) if country else {}
        style = default if not fits or default in fits else max(fits, key=fits.get)
    return kind, style


@dataclass
class Panel:
    key: str
    outline: list
    bottom: float
    height: float
    width: float
    near: list

    def clear(self, start, end):
        return not any((not z or self.bottom < z) and a < end and b > start
                       for i, a, b, z, gap in self.near if i == 0 and gap < 2)


def _walls(f, source, kind, neighbours):
    normal = f.normal[:2]
    along = np.array([-normal[1], normal[0]])
    origin = normal * (f.points[0, :2] @ normal)
    local = np.column_stack((f.points[:, :2] @ along, f.points[:, 2]))
    poly = CS(local.reshape(-1, 3, 2), m.FillRule.Positive).simplify(EPS)
    # Levels come from the uncut side. A new wing cannot renumber the floors.
    t = int(f.key.split(".")[1])
    v, tri, _, ids = source
    zs = v[tri[ids == t], 2]
    base = float(zs.min())
    top = float(zs.max())
    levels = sorted(set(zs.ravel()))
    if len(levels) == 3 and levels[1]-base >= 2.4:
        top = levels[1]
    count = max(1, min(int((top-base)/2.85), round((top-base) / (6 if kind == "industry" else 3.25))))
    if count > 100 or top-base > 500:
        raise B.BuildingError("This building is too high. Check the units of the block.")
    dz = (top-base)/count
    remaining = poly
    panels = []
    left, _, right, _ = poly.bounds()
    for floor in range(count):
        z = base + floor*dz
        band = CS.square((right-left+2, dz)).translate((left-1, z))
        for piece in (poly ^ band).decompose():
            if piece.is_empty():
                continue
            a, low, b, high = piece.bounds()
            if high-low < 2.25 or b-a < 1.15:
                continue
            # A cut-out in the middle must not be bridged by a window.
            # Remove its entire horizontal span from this row.
            frame = CS.square((b-a, high-low)).translate((a, low))
            for gap in (frame-piece).decompose():
                if gap.is_empty():
                    continue
                x, _, y, _ = gap.bounds()
                if y-x > EPS:
                    frame -= CS.square((y-x, high-low)).translate((x, low))
            for rect in frame.decompose():
                if rect.is_empty():
                    continue
                x, _, y, _ = rect.bounds()
                if y-x < 1.15:
                    continue
                start, end = origin + x*along, origin + y*along
                outline = [tuple(q) for q in (start, end, end-normal, start-normal)]
                near = G.near(outline, (), neighbours) if neighbours else []
                panels.append(Panel(f"{f.key}.{floor}", outline, low, high-low, y-x, near))
                remaining -= rect
    rest = []
    rings = remaining.to_polygons()
    if rings:
        coords = np.concatenate(rings)
        xyz = np.column_stack((origin + coords[:, :1]*along, coords[:, 1]))
        rest = xyz[m.triangulate(rings)]
    return panels, rest


def _design(kind, style, number, level):
    b = G.varied(G.make(kind, number, style))
    b.details.pop("layout", None)
    b.details.update(corners="none", plinth="flush")
    b.openings.setdefault("G", B.Opening("gate", 2.7, 2.65, 0))
    b.openings.setdefault("S", B.Opening("shop", 1.6, 2.45, .2, .85))
    b.openings["V"] = B.Opening("window", .7, 2.45, .23, .94,
                               dict(leaves=2, frame=.05, depth=.08, opens="fixed"))
    h = D._House(b, level, thin=1 if level == D.LIGHT else 0)
    h.things.clear()
    return h


def _row(h, panel, mode, entrance, said):
    b = h.b
    width, height = panel.width-.36, panel.height
    ground = abs(panel.bottom) < EPS
    if mode == "blank":
        return ""
    if mode == "gate" and not ground:
        said.add("A gate needs a ground floor. The choice is kept.")
        return ""
    letter = {"glass": "V", "shop": "S", "gate": "G"}.get(mode, "W")
    if not mode and ground:
        if b.kind == "shop" or b.style == "town_ribbon":
            letter = "S"
        if b.kind == "industry" and panel.width > 5 and entrance:
            letter = "G"
    o = b.openings[letter]
    if o.sill+o.h > height-.09 or width < o.w+.16:
        if mode:
            said.add(f"The {mode} does not fit here. The choice is kept.")
            return ""
        letter = "W"
        o = b.openings[letter]
    bay = K.spec(b.kind, b.style)["bay"]
    pitch = float(np.mean(bay)) if not mode else 2.8
    n = max(1, min(round(width/pitch), math.floor(width/(o.w+.22))))
    if n > 150:
        raise B.BuildingError("This side is too long. Check the units of the block.")
    if entrance and letter != "G":
        n = max(1, min(n, math.floor(width/(b.openings["D"].w+.22))))
    available = [i for i in range(n) if panel.clear(.18+i*width/n, .18+(i+1)*width/n)]
    row = ["-"]*n
    if height >= o.sill+o.h+.09 and width/n >= o.w+.16:
        for i in available:
            row[i] = letter
    if entrance and available:
        door = b.openings["D"]
        if height >= door.h+.05 and width/n >= door.w+.14 and (letter != "G" or len(available) > 1):
            row[min(available, key=lambda k: abs(k-(n-1)/2))] = "D"
    if mode and not available:
        said.add("The neighbour leaves no room for that opening.")
    return "".join(row)


def _panel(h, panel, row, fittings, used, part, cache):
    """Reuse the actual 1018 reveal, glazing, hardware and far pane drawers."""
    p = B.Part(id=part, outline=panel.outline, base=panel.bottom, heights=[panel.height],
               on="upper" if panel.bottom > EPS else "",
               walls=[B.Wall("front", [row], margin=.18)] + [B.Wall("joint") for _ in range(3)])
    sh = D.SH.Shell(h, p)
    D.SP.prepare(sh)
    sh.foot = panel.bottom
    sh.lean = [0.]*4
    sh.open = [h.openings(p, 0), [], [], []]
    holes = D._holes(h, sh, 0)
    if fittings and h.level >= D.LIGHT:
        _fit(h, panel, holes, fittings, used, cache)
    sh.blocked = [[(o.x0, o.x1, o.z0, o.z1) for o in holes], [], [], []]
    D._wall(h, sh, 0, holes, None, None, (), lambda lo, hi: [
        (a, b) for a, b, z, t in sh.blocked[0] if z < hi and t > lo])
    h.done(sh)
    return sh.open[0]


def draw(blocks, kind="", style="", *, number=113, level="full", edits=None, country="",
         neighbours=(), street=None, ground=None, fittings=None, used=None):
    """edits maps 'block.triangle.storey' to a style id, blank, glass, gate or shop.
    Coordinates, neighbour roofs, street point and ground(x, y) are local metres.
    """
    edits = edits or {}
    kind, style = choices(blocks, kind, style, country)
    level = D.LEVELS.get(level, level)
    skin = body.envelope(blocks)
    sources = [body._planes(b) for b in blocks]
    main = _design(kind, style, number, level)
    designs = {(kind, style): main}
    m0, panels, said = Mesh(), [], set()
    for f in skin:
        z = f.normal[2]
        if abs(z) < EPS:
            idx = int(f.key.split(".")[0])
            rows, triangles = _walls(f, sources[idx], blocks[idx].get("kind", kind), neighbours)
            panels.extend(rows)
            if ground is not None:
                _plinth(m0, main, f, ground)
            slot, field, what = "wall", "wall", "wall"
        else:
            triangles = f.triangles
            slot, field, what = ("flat" if z > .999 else "roof", "roof", "roof") if z > 0 else ("base", "wall", "wall")
        m0.tag = main.slot(f.key)*D.STEP + D.WHAT[what]
        for tri in triangles:
            m0.face(tri, LK.choice(field, main.look(main.b.parts[0], slot)))
    if level >= D.LIGHT:
        _edges(m0, main, skin)

    def score(p):
        a, b = p.outline[:2]
        if street is None:
            return round((b[0]-a[0])/p.width, 4), -a[1], p.width
        return -math.dist(street, np.mean([a, b], axis=0)), p.width

    possible = [p for p in panels if abs(p.bottom) < EPS and edits.get(p.key) not in ("blank", "gate")
                and p.width > 1.55 and p.clear(0, p.width)]
    front = max(possible, key=score, default=None)
    seen, entered = set(), False
    counts, cache = {}, {}
    if used is None:
        used = set()
    for p in panels:
        seen.add(p.key)
        mode = edits.get(p.key, "")
        block = blocks[int(p.key.split(".")[0])]
        finish = block.get("style", style)
        if mode and mode in ST.ids():
            finish, mode = mode, ""
        design = block.get("kind", kind), finish
        if design not in designs:
            other = _design(*design, number, level)
            other.slots, other._slot = main.slots, main._slot
            designs[design] = other
        h = designs[design]
        row = _row(h, p, mode, p is front, said)
        count = counts.get(p.key, 0)
        counts[p.key] = count+1
        part = p.key if not count else f"{p.key}~{count}"
        openings = _panel(h, p, row, fittings, used, part, cache)
        entered |= any(o.kind in ("door", "gate") for o in openings)
        if ground is not None and abs(p.bottom) < EPS:
            _steps(m0, main, p, openings, ground, said)
    if not entered:
        said.add("There is no clear ground floor bay for an entrance.")
    if set(edits)-seen:
        said.add("A changed wall is covered or too small. Its choice is kept.")
    packs, puts = [m0.pack()], []
    for h in designs.values():
        packs.extend(h.packs)
        puts.extend(h.puts)
        said.update(h.said)
    return D.Drawn(level, Pack.join(packs), puts, main.slots, said, main.number("house"))


def _edges(mesh, h, skin):
    """Only edges shared by two outside faces. Never cap a wall inside another block."""
    edges = {}
    metal = LK.choice("gutter", h.b.looks["gutter"])
    trim = LK.choice("frame", h.b.looks["trim"])
    for f in skin:
        for tri in f.triangles:
            for a, b in zip(tri, (tri[1], tri[2], tri[0])):
                other = edges.pop((tuple(b), tuple(a)), None)
                if other is None:
                    edges[tuple(a), tuple(b)] = f
                    continue
                if f.key == other.key:
                    continue
                wall, roof = sorted((f, other), key=lambda q: q.normal[2])
                if abs(wall.normal[2]) > EPS:
                    continue
                if roof.normal[2] > EPS:
                    # At an inside edge the roof ends against a higher wall.
                    if np.cross(f.normal, b-a) @ other.normal > 0:
                        continue
                    mesh.tag = h.slot(roof.key)*D.STEP + D.WHAT["coping"]
                    mesh.tube([a, b], .076, metal, n=4, caps=(True, True))
                elif abs(wall.normal @ roof.normal) < .8 and abs(a[2]-b[2]) > .2:
                    mesh.tag = h.slot(wall.key)*D.STEP + D.WHAT["corner"]
                    mesh.tube([a, b], .065, trim, n=4, caps=(True, True))


def _plinth(mesh, h, face, ground):
    """Continue the whole bottom seam, even round facets too narrow for a bay."""
    mat = LK.choice("plinth", h.b.looks["base"])
    mesh.tag = h.slot(face.key)*D.STEP + D.WHAT["plinth"]
    for tri in face.triangles:
        for a, b in zip(tri, (tri[1], tri[2], tri[0])):
            if max(abs(a[2]), abs(b[2])) > EPS:
                continue
            a, b = a[:2], b[:2]
            depth = min(ground(*q) for q in (a, b, (a+b)/2))
            if depth < -.01:
                mesh.plank(a, b, 0, .18, depth-.15, 0, mat, skip="u")


def _steps(mesh, h, panel, openings, ground, said):
    a, b = np.array(panel.outline[:2])
    d = (b-a)/panel.width
    out = np.array([d[1], -d[0]])
    mat = LK.choice("plinth", h.b.looks["base"])
    for o in openings:
        if o.kind != "door":
            continue
        mid = a+d*((o.u0+o.u1)/2)
        drop = -ground(*(mid+.4*out))
        if drop < .04:
            continue
        if drop > 2.4:
            said.add("The ground drops too far at the door for a short flight of steps.")
            continue
        mesh.tag = h.slot(panel.key)*D.STEP + D.WHAT["step"]
        n = math.ceil(drop/.18)
        for k in range(n):
            mesh.plank(a+d*(o.u0-.1), a+d*(o.u1+.1), -.3*(k+1), -.3*k,
                       -drop-.15, -drop*k/n, mat)


def _fit(h, panel, holes, fittings, used, cache):
    """The most local choice wins. Fit against the original bay and the neighbouring holes."""
    from . import own_opening as own
    a, b = np.array(panel.outline[:2])
    d = (b-a)/panel.width
    side = panel.key.rsplit(".", 1)[0]
    reserved = .10
    for o in sorted(holes, key=lambda hole: hole.x0):
        rules = {}
        for key in ("style:"+h.b.style, "side:"+side, "floor:"+panel.key, "one:"+o.slot):
            for kind, p in fittings.get(key, {}).items():
                rules[kind] = key, p

        def place(kind, x, z, width, height):
            key, p = rules[kind]
            shape = id(p), width, height
            if shape not in cache:
                cache[shape] = own.piece(p, width, height, light=h.level == D.LIGHT).pack()
            h.packs.append(cache[shape].moved((*map(float, a+d*x), z), d, tag=h.slot(o.slot)*D.STEP))
            used.add((key, kind))

        q = o.q
        centre = (q.u0+q.u1)/2
        left = max([reserved]+[r.x1+.17 for r in holes if r.x1 <= o.x0])
        right = min([panel.width-.10]+[r.x0-.17 for r in holes if r.x0 >= o.x1])
        kind = "window" if q.kind == "shop" else q.kind
        if kind in rules and kind in ("window", "gate", "door"):
            p = rules[kind][1]
            w, height = own.dimensions(p, q.u1-q.u0, q.z1-q.z0)
            lo, hi = centre-w/2, centre+w/2
            if lo < left or hi > right or q.z0+height+.10 > panel.bottom+panel.height:
                h.said.add(f"The wall is too narrow or low for this {kind}. The original stays.")
            else:
                o.fitted, o.box, o.words = True, False, {}
                o.x0 = q.u0 = lo
                o.x1 = q.u1 = hi
                o.z0, o.z1 = q.z0, q.z0+height
                q.z1 = o.z1
                place(kind, centre, q.z0, w, height)
        if "balcony" in rules and panel.bottom > EPS and kind == "window":
            p = rules["balcony"][1]
            w, height = own.dimensions(p, o.x1-o.x0+.45, 1.18)
            if centre-w/2 < left or centre+w/2 > right or height > panel.height:
                h.said.add("The wall is too narrow or low for this balcony.")
            else:
                if not o.fitted:
                    # Glazed access down to the slab. Do not retain a projecting bay.
                    q.z0 = o.z0 = panel.bottom+.065
                    o.box = False
                    o.words = dict(leaves=2, frame=.055, depth=.09, opens="fixed")
                place("balcony", centre, panel.bottom-.14, w, height)
                reserved = max(reserved, centre+w/2+.09)
        if "lamp" in rules:
            p = rules["lamp"][1]
            w, _, height = p["size"]
            x = o.x1+.16+w/2
            z = panel.bottom+min(1.95, panel.height-.10-height/2)-height/2
            if x+w/2 > right or z < panel.bottom:
                h.said.add("The wall beside the opening is too narrow or low for this lamp.")
            else:
                place("lamp", x, z, w, height)
                reserved = max(reserved, x+w/2+.09)
