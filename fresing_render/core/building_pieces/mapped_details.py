"""Small parts attached to mapped walls. Local x follows the wall and -y faces the street."""
import math

from .. import building_shape as S
from . import Mesh, STEP, WHAT, buttress, domes, tower_tops
from .church_windows import DARK, GOLD, IRON, STONE, WOOD, bay, pane
from .looks import choice

ZINC = choice("gutter", "zinc #59656a")
RED = choice("beam", "timber #963828")
PAPER = choice("door", "timber #e9dec5")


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
    for sign in (-1, 1):
        a = sign*(width-.065)
        for y, h in ((-1.19, .10), (-.59, .30)):
            m.lathe([(.068, h), (.068, h+.04), (.027, h+.07), (.024, h+.88)], IRON, (a, y), 8)
        m.tube([(a, -1.27, .88), (a, -1.27, .95), (a, -.59, 1.18), (a, -.18, 1.18)], .034, IRON)
        for y in (-1.04, -.89, -.74):
            m.tube([(a, y, .1), (a, y, .98+(y+1.19)/3)], .012, IRON, 6)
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
    blocked = record.get("blocked", {}).get(i, ())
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
            for j in range(len(row)+1):
                u = margin+j*pitch
                if "D" in row and abs(u-x) < 1.85:
                    continue
                q = site.piece(f"{name}/{j}/buttress")
                buttress.pier(q, min(12., (z-base)*.81), wall, site.level)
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
        m.box(-.14, u+.14, -.54, -.46, a+.82, a+.92, STONE)
        for j in range(max(1, math.ceil(u/.2))):
            x = j*u/math.ceil(u/.2)
            m.lathe([(.032, a), (.032, a+.84)], IRON, (x, -.5), 6)
    else:
        m = site.piece(name+"/drum", "band")
        m.box(0, u, -.09, 0, z-.20, z-.045, STONE)
        if u > .42 and not record.get("blocked", {}).get(i):
            w = min(.55*u, .85, .24*h)
            bay(m, u, low, z, w, z-min(h*.8, 2.45), min(h*.54, 1.83), "round",
                wall, site.level, overlay=True)
    site.mesh.add(m, (*edge[0], 0), S.direction(edge))
