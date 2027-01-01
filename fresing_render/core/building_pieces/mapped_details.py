"""Small parts attached to mapped walls. Local x follows the wall and -y faces the street."""
import math

from .. import building_shape as S
from . import Mesh, STEP, WHAT, buttress, domes, outline, tower_tops
from .church_windows import DARK, GOLD, IRON, STONE, WOOD, bay
from .looks import choice

ZINC = choice("gutter", "zinc #59656a")
RED = choice("beam", "timber #963828")
PAPER = choice("door", "timber #e9dec5")


class DetailMesh:
    """A stable face slot independent of how finely the piece is drawn."""

    def __init__(self, level, names=None):
        self.level = level
        self.names = [] if names is None else names
        self.indices = {name: i for i, name in enumerate(self.names)}
        self.said, self.mesh = set(), Mesh()

    def piece(self, name, what="wall"):
        if name not in self.indices:
            self.indices[name] = len(self.names)
            self.names.append(name)
        return Mesh(self.indices[name] * STEP + WHAT[what])

def edited(site, edits):
    m = site.mesh
    if edits:
        out = Mesh()
        c = 0
        for i, n in enumerate(m.N):
            name = site.names[m.tags[i] // STEP]
            rules = [edit for prefix, edit in edits.items() if name == prefix or name.startswith(prefix + "/")]
            pts = m.V[c : c + n]
            uv = m.UV[c : c + n]
            c += n
            if any(rule.get("delete") for rule in rules):
                continue
            look = m.looks[m.look[i]]
            for rule in rules:
                if "move" in rule:
                    dx, dy, *up = rule["move"]
                    dz = up[0] if up else 0
                    pts = [(x + dx, y + dy, z + dz) for x, y, z in pts]
                if "look" in rule:
                    look = choice(look[0], rule["look"])
            out.tag, out.one = m.tags[i], m.own[i]
            out.face(pts, look, uv, m.top[i], m.smooth[i])
        m = out
    # Continuous horizontal courses across bay boundaries. Mesh's generic UV follows
    # the longest edge, which is upright for a church window or tower.
    c = 0
    for i, n in enumerate(m.N):
        if m.looks[m.look[i]][0] == "wall":
            pts = m.V[c : c + n]
            a, b = max(zip(pts, pts[1:] + pts[:1]), key=lambda e: math.dist(e[0][:2], e[1][:2]))
            if math.dist(a[:2], b[:2]) > 0.01 and max(q[2] for q in pts) - min(q[2] for q in pts) > 0.01:
                dx, dy = S.direction((a[:2], b[:2]))
                if dx < 0 or (dx == 0 and dy < 0):
                    dx, dy = -dx, -dy
                m.UV[c : c + n] = [(x * dx + y * dy, z) for x, y, z in pts]
        c += n
    return m.pack()


def lattice(m, pitch, width, sill, height, level):
    """Twin timber leaves with a light screen above the kick panels."""
    a, b = (pitch-width)/2, (pitch+width)/2
    top = sill+height
    m.box(a, b, -.06, 0, sill, top, WOOD)
    m.box(a-.18, b+.18, -.35, 0, top-.08, top+.08, RED)
    for x in (a, pitch/2, b):
        m.box(x-.055, x+.055, -.16, -.06, sill, top, RED)
    if level == 2:
        for x in (a, pitch/2):
            end = x+width/2
            m.box(x+.055, end-.055, -.078, -.06, sill+.32*height, top-.1, PAPER)
            for i in range(1, 5):
                u = x+i*width/10
                m.box(u-.014, u+.014, -.11, -.078, sill+.32*height, top-.1, RED)
            for i in range(7):
                z = sill+.32*height+i*(.68*height-.1)/6
                m.box(x, end, -.115, -.078, z-.02, z+.02, RED)


def entrance(site, name, edge, x, span, door, temple=False):
    """Steps, handrails and wall-mounted fittings. Leave a clear walk between the rails."""
    dx, dy = S.direction(edge)
    at = (edge[0][0]+dx*x, edge[0][1]+dy*x, 0)
    width = min(span*.46, door/2+.38)
    m = site.piece(name+"/steps", "step")
    for j in range(3):
        m.box(-width, width, -1.32+.30*j, 0, .10*j, .10*(j+1), STONE)
        m.box(-width-.02, width+.02, -1.35+.30*j, -1.24+.30*j, .10*j+.075, .10*j+.105, STONE)
    site.mesh.add(m, at, (dx, dy))
    if site.level < 2:
        return
    m = site.piece(name+"/rail", "rail")
    rail = RED if temple else IRON
    for sign in (-1, 1):
        a = sign*(width-.065)
        for y, h in ((-1.19, .10), (-.59, .30)):
            m.lathe([(.068, h), (.068, h+.04), (.027, h+.07), (.024, h+.88)], rail, (a, y), 8)
        m.tube([(a, -1.27, .88), (a, -1.27, .95), (a, -.59, 1.18), (a, -.18, 1.18)], .034, rail)
        for y in (-1.04, -.89, -.74):
            m.tube([(a, y, .1), (a, y, .98+(y+1.19)/3)], .012, rail, 6)
    site.mesh.add(m, at, (dx, dy))
    reach = min(x, S.length(edge)-x)
    u = max(door*.5+.48, width+.20)
    if reach < u+.18:
        return
    m = site.piece(name+"/plate", "sign")
    m.box(u-.17, u+.17, -.06, 0, 1.29, 1.53, GOLD)
    for a in (u-.14, u+.14):
        for z in (1.32, 1.5):
            m.box(a-.01, a+.01, -.07, -.06, z-.01, z+.01, IRON)
    site.mesh.add(m, at, (dx, dy))
    m = site.piece(name+"/lamp", "sign")
    m.box(u-.08, u+.08, -.08, 0, 1.98, 2.43, IRON)
    m.tube([(u, 0, 2.21), (u, -.14, 2.34), (u, -.38, 2.34), (u, -.38, 2.25)], .026, IRON)
    m.lathe([(.17, 1.91), (.17, 2.19), (.21, 2.19), (.07, 2.28)], IRON, (u, -.38), 6, False)
    m.lathe([(.18, 1.95), (.18, 2.16)], GOLD if temple else PAPER, (u, -.38), 6, False)
    for j in range(6):
        a = math.tau*j/6
        m.lathe([(.012, 1.94), (.012, 2.18)], IRON, (u+.18*math.cos(a), -.38+.18*math.sin(a)), 5)
    site.mesh.add(m, at, (dx, dy))
    if reach < u+.85:
        return
    m = site.piece(name+"/notice", "sign")
    m.box(-u-.79, -u, -.135, 0, .97, 1.89, WOOD)
    m.box(-u-.74, -u-.05, -.14, -.13, 1.02, 1.84, DARK)
    for j in range(2):
        a = -u-.70+j*.32
        m.box(a, a+.27, -.147, -.14, 1.34+.05*j, 1.76, PAPER)
        m.box(a+.125, a+.145, -.16, -.147, 1.71, 1.73, GOLD)
    m.box(-u-.84, -u+.05, -.23, 0, 1.89, 1.94, ZINC)
    site.mesh.add(m, at, (dx, dy))


def rain(site, name, length, base, z, end):
    """Half-round trough and bracket straps, with a returned shoe on the downpipe."""
    m = site.piece(name+"/gutter", "gutter")
    for j in range(8):
        def point(x, k):
            return x, -.23+.105*math.cos(k*math.pi/8), z-.14-.105*math.sin(k*math.pi/8)
        m.face([point(0, j), point(length, j), point(length, j+1), point(0, j+1)], ZINC, smooth=True)
    m.tube([(0, -.335, z-.14), (length, -.335, z-.14)], .015, ZINC, 6)
    for j in range(min(32, math.ceil(length/1.6))):
        x = (j+.5)*length/math.ceil(length/1.6)
        m.tube([(x, 0, z-.25), (x, -.26, z-.25), (x, -.33, z-.19)], .017, IRON, 4)
    if end:
        x = length-.22
        m.tag = site.piece(name+"/pipe", "downpipe").tag
        m.tube([(x, -.23, z-.22), (x, -.23, z-.48), (x, -.16, z-.65),
                (x, -.16, base+.29), (x, -.31, base+.14)], .059, ZINC)
        for i in range(min(12, max(1, int((z-base)/2.5)))):
            h = base+.59+2.5*i
            m.lathe([(.069, h), (.069, h+.045)], IRON, (x, -.16), 8)
            m.box(x-.04, x+.04, -.15, 0, h, h+.045, IRON)
    return m


def wall_trim(site, record, i, edge, wall, temple=False, church=False):
    """Keep joints blank. Partial joints take trim only above the adjoining roof."""
    face = record["walls"][i]
    if face.role in ("joint", "party") or not site.level:
        return
    length = S.length(edge)
    base, z = record["base"], record["height"]-record["rise"]
    role = record["role"]
    if length < .26 or z-base < 1.8:
        return
    axis = S.direction(edge)
    name = f'{record["id"]}/edge/{i}'
    blocked = record.get("blocked", {}).get(str(i), ())
    clear = max((high for _, _, _, high in blocked), default=base)
    if clear >= z-.4:
        return
    m = site.piece(name+"/cornice", "band")
    m.box(0, length, -.13, .008, z-.32, z-.16, STONE)
    m.box(0, length, -.19, .008, z-.16, z-.09, wall)
    m.tag = site.piece(name+"/flashing", "flashing").tag
    m.box(0, length, -.205, 0, z-.09, z-.06, ZINC)
    row = face.rows[0] if face.rows else ""
    if not blocked:
        margin = min(face.margin, length*.25)
        pitch = (length-2*margin)/max(1, len(row))
        spans = [(0, length)]
        if "D" in row:
            x = margin+(row.index("D")+.5)*pitch
            half = min(pitch*.46, 1.5)
            spans = [(0, x-half), (x+half, length)]
            if pitch >= 1.3 and z-base > 2.6 and not base:
                entrance(site, name, edge, x, pitch, min(2.2, pitch*.48), temple)
        m.tag = site.piece(name+"/plinth", "plinth").tag
        for a, b in spans:
            if b-a > .03:
                m.box(a, b, -.102, 0, base, base+.35, wall)
                m.box(a, b, -.15, 0, base+.35, base+.42, STONE)
        if church and role in ("tower", "nave", "aisle", "choir") and length > 3 and z-base > 5:
            # The dial spans the full tower stage even when there are two bell openings.
            # Only the outer piers can continue through that stage.
            for j in range(len(row)+1):
                if role == "tower" and 0 < j < len(row):
                    continue
                u = margin+j*pitch
                if "D" in row and abs(u-x) < 1.85:
                    continue
                q = site.piece(f"{name}/{j}/buttress")
                buttress.pier(q, min(28. if role == "tower" else 12., (z-base)*.81), wall, site.level)
                m.add(q, (u, 0, base), (0, 1))
        if tower := role in ("tower", "chimney"):
            m.tag = site.piece(name+"/string", "band").tag
            for high in record["floors"][1:-1:2]:
                m.box(0, length, -.10, 0, high-.13, high, STONE)
        if site.level == 2 and length > 2 and not tower and not temple and role != "dome":
            if i not in record.get("ends", ()) and record["roof"] not in ("flat", "dome", "onion"):
                m.add(rain(site, name, length, base, z, not base))
    if temple and length > 2:
        m.tag = site.piece(name+"/brackets", "timber").tag
        m.box(-.07, length+.07, -.46, 0, z-.2, z-.04, RED)
        for j in range(min(32, max(1, len(row)))+1):
            u = .25+(length-.5)*j/min(32, max(1, len(row)))
            if not blocked:
                m.lathe([(.19, base), (.19, base+.29), (.135, base+.37)], STONE, (u, -.2), 8)
                m.lathe([(.13, base+.37), (.113, z-.44)], RED, (u, -.2), 12)
            for k in range(3):
                w = .14+.105*k
                m.box(u-w, u+w, -.32-.06*k, 0, z-.5+k*.10, z-.4+k*.10, WOOD if k == 1 else RED)
    site.mesh.add(m, (*edge[0], 0), axis)


def shell(site, record, mesh, wall, roof, symbol):
    """Use the cap's actual vertex rings for the metal ribs. Reserve the tip for a sign."""
    import numpy as np

    source = record["id"]
    data = record["shell"].to_mesh64()
    vertices = data.vert_properties[:, :3].copy()
    top, rise = record["height"], record["rise"]
    z = top-rise
    shape = record["roof"]
    peak = vertices[vertices[:, 2].argmax()]
    if site.level and symbol and rise > .8 and shape in ("spire", "pyramidal", "dome", "onion", "cone"):
        sign = site.piece(source+"/"+symbol, "antenna")
        h = min(rise*.17, 1.65)
        domes.sign(sign, *peak[:2], top-h, h, symbol)
        # Keep the bearing ring and total height fixed. The sign replaces the last bit of the apex.
        high = vertices[:, 2] > z
        vertices[high, 2] -= h*(vertices[high, 2]-z)/rise
        sign.V = [(x, y, min(top, t)) for x, y, t in sign.V]
        site.mesh.add(sign)
    tris = vertices[data.tri_verts]
    normals = np.cross(tris[:, 1]-tris[:, 0], tris[:, 2]-tris[:, 0])
    for tri, (nx, ny, nz) in zip(tris, normals):
        vertical = abs(nz) < 1e-8
        lid = not vertical and nz > 0 and tri[:, 2].min() >= z-.001
        kind = "roof" if lid else "gable" if vertical and tri[:, 2].max() > z+.001 else "wall"
        mesh.tag = mesh.tag//STEP*STEP+WHAT[kind]
        uv = None
        run = math.hypot(nx, ny)
        if lid and run > 1e-10:
            u, v = -ny/run, nx/run
            norm = math.hypot(nz, run)
            uv = [(x*u+y*v, (t*run-(x*v-y*u)*nz)/norm) for x, y, t in tri]
        mesh.face(tri.tolist(), roof if lid else wall, uv, smooth=lid and shape in ("dome", "onion") and run > 1e-8)
    if site.level != 2 or shape not in ("dome", "onion", "spire", "cone") or rise < 1:
        return
    # In a cut cap a rib could cross a courtyard. Only follow concentric complete courses.
    if record.get("yards") or not S.inside(peak[:2], record["outline"]):
        return
    levels = sorted(set(vertices[vertices[:, 2] > z+.001, 2]))
    if len(levels) > 24:
        return
    rings = [vertices[abs(vertices[:, 2]-t) < .0001] for t in (z, *levels)]
    m = site.piece(source+"/ribs", "flashing")
    foot = rings[0]
    if len(foot) > len(record["outline"]):
        foot = foot[len(record["outline"]):]
    for j in range(0, len(foot), max(1, math.ceil(len(foot)/16))):
        start = foot[j]
        direction = start[:2]-peak[:2]
        path = [start]
        for course in rings[1:]:
            delta = course[:, :2]-peak[:2]
            k = np.argmax((delta@direction)/np.maximum(np.linalg.norm(delta, axis=1), 1e-8))
            path.append(course[k])
        if len(path) > 1:
            m.tube(path, .038, ZINC, 6)
    site.mesh.add(m)


def drum(site, record, i, edge, wall, minaret):
    """One facet of a drum or minaret. The balcony follows the shaft, including polygonal shafts."""
    name = f'{record["id"]}/edge/{i}'
    u = S.length(edge)
    z = record["height"]-record["rise"]
    low = record["base"]
    h = z-low
    if u < .22 or h < 1.5 or not site.level:
        return
    if minaret:
        m = site.piece(name+"/gallery", "balcony")
        a = low+h*.78
        m.box(-.16, u+.16, -.57, 0, a-.19, a, STONE)
        m.box(-.10, u+.10, -.35, 0, a-.37, a-.19, wall)
        m.box(-.065, u+.065, -.23, 0, a-.52, a-.37, STONE)
        m.box(-.045, u+.045, -.16, 0, z-.47, z-.31, wall)
        m.box(-.06, u+.06, -.22, 0, z-.31, z-.18, STONE)
        m.box(-.14, u+.14, -.54, -.46, a+.82, a+.92, STONE)
        for j in range(max(1, math.ceil(u/.2))):
            x = j*u/math.ceil(u/.2)
            m.lathe([(.032, a), (.032, a+.84)], IRON, (x, -.5), 6)
    else:
        m = site.piece(name+"/drum", "band")
        m.box(0, u, -.09, 0, z-.20, z-.045, STONE)
        m.box(0, u, -.085, 0, low, low+.28, wall)
        m.box(0, u, -.13, 0, low+.28, low+.38, STONE)
        if u > .42 and h > 1.85 and not record.get("blocked", {}).get(str(i)):
            w = min(.55*u, .85, .24*h)
            sill, height = z-min(h*.8, 2.45), min(h*.54, 1.83)
            bay(m, u, low, z, w, sill, height, "round", wall, 1, overlay=True)
            if site.level == 2:
                frame = Mesh(m.tag)
                frame.ring(outline(w, height, "round", -.055, n=6), outline(w, height, "round", n=6),
                           -.11, 0, STONE, y_in=-.02, out=True)
                frame.box(w*.5-.014, w*.5+.014, -.065, -.02, 0, height, IRON)
                frame.box(0, w, -.065, -.02, height-w*.5-.02, height-w*.5+.02, IRON)
                frame.box(-.07, w+.07, -.15, 0, -.08, 0, STONE)
                m.add(frame, (.5*(u-w), 0, sill))
    site.mesh.add(m, (*edge[0], 0), S.direction(edge))


def seating(site, name, edge, a, b):
    """Tiers face into a verified empty court. Leave gangways between groups of seats."""
    m = site.piece(name+"/seats", "chairs")
    count = min(180, int((b-a)/.54))
    start = (a+b-count*.54)/2
    for j in range(6):
        y, z = -4.8+.8*j, .32*(j+1)
        m.box(a, b, y, y+.8, 0, z, STONE, skip="d")
        colour = choice("frame", "steel #355681" if j < 4 else "steel #933d2e")
        for k in range(count):
            if k % 16 in (0, 1):
                continue
            x = start+.54*(k+.5)
            if site.level == 2:
                m.box(x-.08, x+.08, y+.39, y+.52, z, z+.36, IRON)
                m.box(x-.22, x+.22, y+.18, y+.62, z+.35, z+.42, colour)
            m.box(x-.22, x+.22, y+.59, y+.66, z+(.39 if site.level == 2 else 0), z+.79, colour)
    site.mesh.add(m, (*edge[0], 0), S.direction(edge))


def stands(site, parts, data):
    import manifold3d as md
    from .. import building as B

    occupied = md.CrossSection.batch_boolean([md.CrossSection(B.rings(p), md.FillRule.EvenOdd)
                                             for p in parts if not p.base], md.OpType.Add)
    for court in occupied.to_polygons():
        ring = court.tolist()
        if S.area(ring) >= 0:
            continue
        for p in parts:
            if p.base:
                continue
            for i, edge in enumerate(B.wall_edges(p)):
                # Project the two ends of the court edge onto the stand. A single stand can
                # extend past the corner. Keep five metres clear at both ends for the returns.
                dx, dy = S.direction(edge)
                x, y = edge[0]
                for left, right in S.edges(ring):
                    if any(abs((u-x)*dy-(v-y)*dx) > .005 for u, v in (left, right)):
                        continue
                    a, b = [(u-x)*dx+(v-y)*dy for u, v in (left, right)]
                    a, b = max(0, a)+5, min(S.length(edge), b)-5
                    if b-a < 4:
                        continue
                    corners = [(x+dx*t-dy*s, y+dy*t+dx*s) for t, s in S.rect(a, -4.8, b, 0)]
                    area = md.CrossSection([corners])
                    if (area ^ occupied).area() > .001:
                        continue
                    seating(site, f'{data[p.id]["source"]}/edge/{i}', edge, a, b)
                    occupied += area


CIVIC = {"townhall", "town_hall", "train_station", "station", "castle", "stadium", "museum",
         "water_tower", "industrial", "mill"}


def civic(b, drawing, edits):
    """Add attachments to the core drawing. Its doors and windows stay the only ones."""
    from .. import building as B
    from .mesh import Pack

    tags = b.more.get("map_context", {}).get("tags", {})
    use = next((tags.get(k) for k in ("building", "amenity", "historic", "man_made", "tourism", "railway")
                if tags.get(k) in CIVIC), None)
    if not use or not drawing.level:
        return
    data = b.more["real_parts"]
    site = DetailMesh(drawing.level, drawing.slots)
    if use == "stadium":
        stands(site, b.parts, data)
    for p in b.parts:
        info = data[p.id]
        source, role = info["source"], info["role"]
        z = B.eaves(p)
        wall = choice("wall", p.looks["wall"])
        record = dict(info, id=source, base=p.base, height=z+info["rise"], walls=p.walls,
                      floors=B.floors(p), ends=p.roof.ends, roof=info["shape"])
        for i, edge in enumerate(B.wall_edges(p)):
            face = p.walls[i]
            if face.role in ("joint", "party"):
                continue
            name = f"{source}/edge/{i}"
            length = S.length(edge)
            if site.level == 2 and use != "stadium":
                wall_trim(site, record, i, edge, wall)
            if info.get("blocked", {}).get(str(i)) or z-p.base < 4:
                continue
            m = site.piece(name+"/courses", "band")
            if role == "chimney" or use == "water_tower" and role == "tower":
                for t in (z-.24, z-.61, z-1.42):
                    m.box(0, length, -.14, 0, t-.1, t, STONE)
                if use == "water_tower":
                    m.box(-.07, length+.07, -.5, .02, z-4, z-.64, wall)
                    m.box(-.1, length+.1, -.62, 0, z-4.1, z-3.89, STONE)
                    m.box(-.08, length+.08, -.57, 0, z-.75, z-.56, STONE)
            elif role == "tower" and use in ("townhall", "town_hall") and length > 3:
                tower_tops.clock(m, length/2, z*.55, min(length*.19, z*.10), site.level == 2)
            elif use == "castle" and length > 1:
                for j in range(min(48, int(length/1.1))):
                    u = (j+.5)*length/int(length/1.1)
                    m.box(u-.17, u+.17, -.27, 0, z-.67, z-.26, wall)
                m.box(0, length, -.38, 0, z-.31, z-.12, STONE)
            elif use in ("station", "train_station", "museum") and length > 7 and not p.base:
                n = max(2, min(32, round(length/4)))
                high = min(z-.45, 4.5)
                m.box(0, length, -2.05, 0, high, high+.17, ZINC)
                for j in range(n+1):
                    x = .35+(length-.7)*j/n
                    m.lathe([(.22, 0), (.22, .39), (.14, .49), (.12, high-.3), (.25, high)],
                            STONE if use == "museum" else IRON, (x, -1.65), 10)
                    m.tube([(x, -1.65, high-.8), (x, -.72, high)], .065, IRON)
            site.mesh.add(m, (*edge[0], 0), S.direction(edge))
        if role in ("tower", "chimney") and site.level == 2 and info["rise"] > 1:
            # From the eave up to the mapped ridge. The copper conductor stops at the stated top.
            x, y = p.outline[0]
            m = site.piece(source+"/lightning-rod", "antenna")
            m.lathe([(.065, z-.25), (.062, z+.15), (.014, z+min(1.65, info["rise"]))], ZINC, (x, y), 8)
            site.mesh.add(m)
    drawing.said.add(f"Guessed {use} fittings from use and wall lengths.")
    sources = {i["source"] for i in data.values()} | {b.more["map_context"]["outline"]}
    trim_edits = {k: v for k, v in (edits or {}).items() if k not in sources}
    drawing.mesh = Pack.join([drawing.mesh, edited(site, trim_edits)])
