"""Small CPU views of the standing place. No viewport, camera, temporary files or render handlers."""
from __future__ import annotations

import base64
import math
from collections import Counter

import numpy as np
from mathutils.bvhtree import BVHTree

from ..core import quick_look, world_tools
from . import maker_extras, maker_roads, maker_scatter, maker_terrain, maker_things, maker_water, maker_workshop


class Geometry:
    """The visible face index supplies the colour, map name and wall in a single pass."""
    def __init__(self):
        self.vertices, self.faces, self.tags, self.colours = [], [], [], []

    def mesh(self, ob, tag=("", ""), colour=None):
        if ob.type != "MESH" or ob.hide_render:
            return
        me = ob.data
        # Distant kit details (individual twigs, bolts and pebbles) need not
        # fill the eye's memory. Garden boundaries are supplied separately.
        if len(me.polygons) > 25000 and not tag[0]:
            return
        n = len(me.loop_triangles)
        if not n:
            return
        xyz = np.empty((len(me.vertices), 3), np.float32)
        me.vertices.foreach_get("co", xyz.ravel())
        matrix = np.array(ob.matrix_world, np.float32)
        triangles = np.empty((n, 3), np.int32)
        me.loop_triangles.foreach_get("vertices", triangles.ravel())
        self.faces.extend((triangles + len(self.vertices)).tolist())
        self.vertices.extend((xyz @ matrix[:3, :3].T + matrix[:3, 3]).tolist())
        self.tags.extend([tag] * n)
        if colour is not None or not me.materials:
            self.colours.extend([colour or (160, 159, 154)] * n)
        else:
            palette = np.array([m.diffuse_color[:3] if m else (.4, .4, .4) for m in me.materials])
            slots = np.empty(n, np.int32)
            me.loop_triangles.foreach_get("material_index", slots)
            self.colours.extend((255 * np.clip(palette, 0, 1) ** (1 / 2.2))[slots.clip(0, len(palette)-1)].tolist())

    def edge(self, t, points, height, style, name=""):
        for a, b in zip(points, points[1:]):
            i = len(self.vertices)
            for x, y in (a, b):
                z = float(t.height(x, y))
                self.vertices.extend([(x,y,z), (x,y,z+height)])
            self.faces.extend([(i,i+2,i+1), (i+1,i+2,i+3)])
            self.tags.extend([(name, "")]*2)
            self.colours.extend([(62,101,46) if style == "hedge" else (130,117,95)]*2)

    def plants(self, sc, x, y, book):
        """Silhouettes of the actual scatter, near the eye first. Never sample a custom model."""
        if sc is None:
            return
        from ..core import scatter
        named = {tuple(p.refs["cell"]): p.name for p in book if "cell" in p.refs}
        for ly in sc.layers:
            if ly.kind not in ("broadleaf", "conifer", "bush"):
                continue
            p = sc.layer_points(ly.id)
            ds = (p["x"] - x)**2 + (p["y"] - y)**2
            near = np.flatnonzero(ds < 350**2)
            if len(near) > 1600:
                near = near[np.argpartition(ds[near], 1600)[:1600]]
            if not len(near):
                continue
            h = p["tall"][near] * scatter.KINDS[ly.kind].height
            origin = np.stack([p[k][near] for k in ("x", "y", "z")], axis=1)
            r = .22 if ly.kind == "conifer" else .36
            level = .35 if ly.kind == "conifer" else .58
            shape = np.array([(0, 0, 0), (r, 0, level), (0, r, level), (-r, 0, level), (0, -r, level), (0, 0, 1)])
            faces = np.array([(a, b, 5) for a, b in ((1,2), (2,3), (3,4), (4,1))] +
                             [(b, a, 0) for a, b in ((1,2), (2,3), (3,4), (4,1))])
            offsets = len(self.vertices) + np.arange(len(near))*6
            self.faces.extend((offsets[:, None, None] + faces).reshape(-1, 3).tolist())
            self.vertices.extend((origin[:, None, :] + h[:, None, None]*shape).reshape(-1, 3).tolist())
            cell = scatter.KINDS[ly.kind].cell
            for a, b, _ in origin:
                key = named.get((a, b)) if ly.id == "trees" else None
                if not key:
                    key = f"tree/{ly.id}:{math.floor(a/cell)},{math.floor(b/cell)}"
                self.tags.extend([(key, "")]*8)
            self.colours.extend([(51, 90, 62) if ly.kind == "conifer" else (80, 121, 55)] * (len(near)*8))

    def proposed(self, th):
        """Draw the same loose shape as Make without creating any Blender data."""
        if th.shape[0] == "plant":
            _, kind, variant = th.shape
            xyz, loops, sizes, _, _, _ = maker_scatter._buf(kind, variant, maker_things.LOD).arrays()
            high = float(xyz[:, 2].max())
            tag = (th.id[5:], "")
            colour = (51, 90, 62) if kind == "conifer" else (80, 121, 55)
            colours = np.broadcast_to(colour, (len(sizes), 3))
        else:
            from ..core import car_park_cars, car_park_shapes
            from . import maker_car_park as CP
            data = car_park_cars.shape(th.shape[1], True).arrays()
            xyz, loops, sizes = data["co"], data["loops"], data["sizes"]
            high, tag = 0., ("", "")
            palette = [CP._lin(th.colour if k == "paint" else CP.PLAIN.get(k, CP.PLAIN["panel"])[0])[:3]
                       for k in car_park_shapes.KINDS]
            colours = 255 * np.asarray(palette)[data["mat"]] ** (1 / 2.2)
        matrix = np.asarray(maker_things.matrix(th, high))
        first = np.cumsum(sizes) - sizes
        for i in range(1, int(max(sizes))-1):
            use = sizes > i+1
            start = first[use]
            faces = loops[np.column_stack((start, start+i, start+i+1))]
            self.faces.extend((faces + len(self.vertices)).tolist())
            self.tags.extend([tag] * len(faces))
            self.colours.extend(colours[use].tolist())
        self.vertices.extend((xyz @ matrix[:3, :3].T + matrix[:3, 3]).tolist())

    def ground(self, t):
        # A coarser surface keeps a large map affordable. Streets have their own fitted meshes.
        step = 1 if max(t.shape) <= 256 else math.ceil(max(t.shape) / 140)
        rows, cols = (np.unique(np.r_[0:n:step, n-1]) for n in t.shape)
        # Centre each coloured square on its terrain sample. A corner sample
        # can move a narrow driveway off its car by a whole grid step.
        def edges(q):
            return np.r_[q[0], (q[:-1]+q[1:])*.5, q[-1]]
        i, j = np.meshgrid(edges(cols), edges(rows))
        x, y = t.origin
        xx, yy = x + i.ravel()*t.step, y + j.ravel()*t.step
        self.vertices.extend(np.column_stack((xx, yy, t.height(xx, yy) - .04)).tolist())
        k = np.arange(i.size).reshape(i.shape)[:-1, :-1].ravel()
        w = i.shape[1]
        faces = np.vstack([np.column_stack((k, k+1, k+w)), np.column_stack((k+1, k+w+1, k+w))])
        self.faces.extend(faces.tolist())
        self.tags.extend([("", "")] * len(faces))
        ground = {"asphalt": (87, 87, 85), "concrete": (155, 151, 141), "gravel": (144, 136, 121),
                  "sand": (211, 191, 147), "mud": (125, 97, 70)}
        palette = np.array([ground.get(slot.kind, (121, 145, 86)) for slot in t.slots])
        slots = t.shares[:, rows[:, None], cols].argmax(0).ravel()
        self.colours.extend(palette[slots].tolist() * 2)


def _houses(ws, book):
    if ws is None:
        return {}
    rooms = {rid: p for p in book if p.kind == "building" for rid in p.refs["rooms"]}
    for r in ws.rooms:
        if r.id.startswith("plot:"):
            parent = book.piece(r.id.split(":", 1)[1].rsplit(":", 1)[0])
            if parent:
                rooms[r.id] = parent
    tags = {f"roof {rid}": (p.name, "") for rid, p in rooms.items()}
    at = {node: rooms[r.id] for r in ws.rooms if r.id in rooms for node in r.nodes}
    for wall in ws.walls:
        p = at.get(wall.a)
        if p is None:
            continue
        a, b = ws.nodes[wall.a], ws.nodes[wall.b]
        # Choose the collinear outer face containing this segment (the book joins adjacent spans).
        def distance(face):
            _, _, u, v = face
            return sum(abs(math.dist(pt, u) + math.dist(pt, v) - math.dist(u, v)) for pt in (a, b))
        side = min(p.walls, key=distance, default=None)
        tags["wall " + wall.id] = (p.name, side[0] if side and distance(side) < .1 else "")
    return tags


def _geometry(scene, book, model, preview, t, sc, x, y, ready):
    g = Geometry()
    g.ground(t)
    g.plants(sc, x, y, book)
    tags = _houses(maker_workshop.get(scene), book)
    for key, ob in maker_workshop.objects(scene).items():
        if key in tags:
            tag = tags[key]
            if preview and tag[0] in preview:
                continue
            g.mesh(ob, tag)
    if preview:
        for draw in preview.values():
            if draw:
                draw(g, tags)
    streets = {p.refs["stamp"]: p for p in book if p.kind == "street"}
    surfaces = {"concrete": (164, 161, 154), "gravel": (148, 135, 120), "sand": (210, 190, 149)}
    for ob in maker_roads.ribbons(scene):
        p = streets.get(ob[maker_roads.TAG])
        surface = p.values.get("surface") if p else None
        g.mesh(ob, (p.name if p else "", ""), surfaces.get(surface, (85, 86, 91)))
    for ob in maker_water.objects(scene).values():
        g.mesh(ob, colour=(61, 133, 160))
    extras = {st.id: st for st in t.stamps}
    have = {ob[maker_extras.TAG]: ob for ob in maker_extras.objects(scene)}
    for key, st in extras.items():
        if hasattr(st, "edges") and hasattr(st, "height"):
            if st.style != "none":
                for edge in st.edges:
                    g.edge(t, edge, st.height, st.style)
        elif st and hasattr(st, "style") and hasattr(st, "points") and hasattr(st, "height"):
            g.edge(t, st.points, st.height, st.style, key if key in book.pieces else "")
        elif key in have:
            g.mesh(have[key])
    for ob in maker_things.objects(scene):
        key = ob[maker_things.TAG]
        if ready and key.startswith("plot:"):
            continue
        tag = key[5:] if key.startswith("plot:tree/") else ""
        g.mesh(ob, (tag, ""))
    if ready:
        for th in ready.things:
            if th.id.startswith("plot:"):
                g.proposed(th)
    if model:
        from . import build
        for ob in scene.objects:
            if build.PROP_UID in ob:
                g.mesh(ob)
    return g


def picture(scene, book, x, y, height, direction, angle, width, view="street", *, preview=None, ready=None):
    """Metres above the ground. Above looks straight down, fronts is orthographic."""
    t = ready.place.terrain if ready else maker_terrain.current(scene)
    sc = ready.scatter if ready else maker_scatter.live(scene)
    model = not scene.fresing.world_hide_model and preview is None
    g = _geometry(scene, book, model, preview, t, sc, x, y, ready)
    tree = BVHTree.FromPolygons(g.vertices, g.faces, all_triangles=True)
    s, c = math.sin(math.radians(direction)), math.cos(math.radians(direction))
    z = float(t.height(x, y)) + height
    spread = math.tan(math.radians(angle) / 2)
    offsets = ((np.arange(width) + .5) / width * 2 - 1) * spread
    origin = (x, y, z)
    ray = tree.ray_cast
    sun = (.42, -.52, .74)
    hits, shade = [], []
    across = offsets.tolist()
    for v in across:
        for u in across:
            if view == "fronts":
                point = (x + 25*u*c, y - 25*u*s, z + 25*v)
                vector = (s, c, 0.)
            elif view == "above":
                point, vector = origin, (u*c + v*s, -u*s + v*c, -1.)
            else:
                point, vector = origin, (s + u*c, c - u*s, v)
            _, normal, idx, _ = ray(point, vector)
            if idx is None:
                hits.append(-1)
                shade.append(1.)
            else:
                hits.append(idx)
                shade.append(.68 + .40 * max(0., normal.dot(sun)))
    colours = np.array([*g.colours, (184, 211, 236)], dtype=np.float32)
    rgb = colours[hits] * np.asarray(shade, np.float32)[:, None]
    image = np.clip(rgb, 0, 255).astype(np.uint8).reshape(width, width, 3)
    if preview is not None:
        return image
    counts, walls = Counter(), {}
    for idx, n in Counter(hits).items():
        if idx >= 0:
            name, face = g.tags[idx]
            if name:
                counts[name] += n
                if face:
                    walls.setdefault(name, set()).add(face)
    seen = [{"name": name, "walls_seen": sorted(walls.get(name, ())), "pixels": pixels,
             "values": p.values} for name, pixels in counts.most_common(world_tools.SHOWN)
            if (p := book.piece(name)) is not None]
    return {"picture": base64.b64encode(quick_look.png_bytes(image)).decode("ascii"), "type": "image/png",
            "width": width, "height": width, "view": view, "seen": seen, "found": len(counts),
            "model_hidden": not model, "note": "Solid colours, simplified ground. Only visible mapped walls and roofs "
            "street surfaces and named plants are identified. Do not infer openings from a blank wall."}


def compare(scene, before, after, ws, ids, ready, rows, marks):
    """Two solid views from one spot. Generate proposed parts in memory, never install them."""
    from . import maker_looks as ML, world_ai
    from ..core import workshop as W
    if not marks:
        raise ValueError("This change has no position on the map. Read the values on the card.")
    name, x, y = marks[0]
    p = before.piece(name) or after.piece(name)
    view = (x, y, 42, 0, 60, 256, "above")
    if p and p.walls and rows[0].field not in (*world_tools.WE.world_plots.FIELDS, "roof", "pitch", "roof_look", "gone"):
        side = rows[0].wall or (p.front[0] if p.front else "")
        _, compass, a, b = next((w for w in p.walls if w[0] == side), p.walls[0])
        distance = max(8., math.dist(a, b), p.values.get("eaves", 0))
        x = (a[0]+b[0])/2 + distance*math.sin(math.radians(compass))
        y = (a[1]+b[1])/2 + distance*math.cos(math.radians(compass))
        view = (x, y, max(2, p.values.get("eaves", 0)/2), compass+180, 68, 256, "street")
    replacement = {}
    if ids:
        small = world_ai._subset(ws, ids)
        ctx = ML.WL.Context(small)
        tags = _houses(small, after)
        parts = W.parts(small, detail=maker_workshop.detail(scene))
        for piece in before:
            if ids.intersection(piece.refs.get("rooms", ())):
                replacement[piece.name] = None

        def draw(g, _):
            for key, part in parts.items():
                if key not in tags:
                    continue
                for points, _, kind, material in part.faces():
                    look = ctx.face(key, kind, material)
                    colour = tuple(255 * v ** (1 / 2.2) for v in ML.colour_for_view(look)[:3])
                    i = len(g.vertices)
                    g.vertices.extend(points)
                    for j in range(1, len(points)-1):
                        g.faces.append((i, i+j, i+j+1))
                        g.colours.append(colour)
                        g.tags.append(tags[key])

        replacement[name] = draw
    return (picture(scene, before, *view, preview={}),
            picture(scene, after, *view, preview=replacement, ready=ready))
