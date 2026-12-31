"""Braced framing on the axes of the actual open bays, including a boarded sliding end."""
import math

from .. import building as B
from .. import building_shape as S
from .g4_parts import Detail
from .mesh import Mesh

OAK = ("beam", "{trim}")
STRAP = ("frame", "iron black")
STONE = ("sill", "stone grey")


def _storage(m, q, seed):
    """Short stacks of rough-sawn boards in selected bays. Leave the sill open to the yard."""
    w = q.u1-q.u0
    if w < 1.6:
        return
    depth = .34 + seed*1.3
    for j in range(3 + int(12*seed)):
        z = .08 + j*.104
        left = q.u0 + .18 + .035*(j % 3)
        m.box(left, q.u1-.21-(j % 2)*.08, depth+.04*(j%3), 1.49, z, z+.097,
              ("beam", "timber brown" if j % 3 else "timber oak"))
    for x in (q.u0+.4, q.u1-.4):
        m.box(x-.08, x+.08, depth-.03, 1.49, .012, .079, OAK)


def _posts(m, posts, z, full):
    for x, left, right in posts:
        m.box(x-.09, x+.09, -.172, .008, .14, z+.01, OAK)
        m.box(x-.16, x+.16, -.22, -.012, -.02, .153, STONE)
        for side, clear in ((-1, left), (1, right)):
            if clear < .55:
                continue
            reach = min(.75, clear*.43)
            m.tube([(x+side*.04, -.081, z-reach), (x+side*reach, -.081, z+.03)],
                   .106, OAK, 4, (True, True))
        if full:
            m.box(x-.095, x+.095, -.181, .016, .2, .28, STRAP)
            for h in (.24, z-.64, z+.12):
                m.tube([(x, -.156, h), (x, -.20, h)], .023, STRAP, 8, (True, True))


def shed(b, d):
    if b.kind != "cart_shed":
        return
    p, mesh = b.parts[0], Detail(b, d)
    for i, edge in enumerate(B.wall_edges(p)):
        row = B.openings(b, p, i)
        bays = [q for q in row if q.kind == "open" and q.storey == 0]
        if not bays or p.walls[i].role != "front":
            continue
        z = bays[0].z1
        posts = [(bays[0].u0-.1, 0, bays[0].u1-bays[0].u0)]
        for j, q in enumerate(bays):
            other = bays[j+1] if j+1 < len(bays) else None
            x = (q.u1 + other.u0)/2 if other else q.u1+.1
            posts.append((x, q.u1-q.u0, other.u1-other.u0 if other else 0))
        mesh.mark(f"{p.id}/{i}", "post")
        m = Mesh(mesh.tag)
        m.box(posts[0][0]-.1, posts[-1][0]+.1, -.18, .018, z, z+.30, OAK)
        if not mesh.block:
            # Intersect the two ends of the open run with the actual rear wall.
            # On skew plans use the shallower end and keep the rear lining inside.
            nx, ny = S.outward(edge)
            ax, ay = edge[0]
            rear = [(ax-x)*nx + (ay-y)*ny for x, y in p.outline if (ax-x)*nx + (ay-y)*ny > .1]
            depth = max(.35, min(rear) - b.wall)
            slots = {q.slot(p.id, i) for q in bays}
            mesh.omit(lambda slot, what: slot in slots and what == "niche")
            a, end = bays[0].u0, bays[-1].u1
            m.box(a-.01, end+.01, .118, depth+.025, -.055, .018, ("sill", "stone grey"))
            m.box(a-.01, end+.01, .119, depth+.025, z-.012, z+.07, OAK)
            m.box(a-.025, a+.004, .115, depth+.015, 0, z+.02, OAK)
            m.box(end-.004, end+.025, .115, depth+.015, 0, z+.02, OAK)
            m.box(a-.008, end+.008, depth, depth+.065, -.01, z+.03, ("wall", "boards_lying brown"))
            for x, left, right in posts:
                if left and right:
                    m.box(x-.20, x+.20, .09, .16, -.01, z+.01, OAK)
                m.box(x-.06, x+.06, .14, depth+.035, z-.19, z+.03, OAK)
            _posts(m, posts, z, mesh.full)
            gate = next((q for q in row if q.kind == "gate"), None)
            if gate:
                m.box(gate.u0-.18, gate.u1+.12, -.125, -.042, gate.z1+.023, gate.z1+.10, STRAP)
                for x in (gate.u0+.24, gate.u1-.24):
                    m.box(x-.035, x+.035, -.095, .14, gate.z1-.28, gate.z1+.04, STRAP)
            if mesh.full:
                for q in bays:
                    seed = B.place_number(B.number_of(b), q.slot(p.id, i))
                    if seed < .46:
                        _storage(m, q, seed)
                if p.roof.type == "gable" and i not in p.roof.ends:
                    high = B.eaves(p)
                    run = p.roof.overhang
                    count = math.ceil(S.length(edge)/.55)
                    for j in range(count):
                        x = (j+.5)*S.length(edge)/count
                        m.tube([(x, .06, high-.055), (x, -run, high-.055-run*math.tan(math.radians(p.roof.pitch)))],
                               .086, OAK, 4, (True, True))
        mesh.add(m, (*edge[0], 0), S.direction(edge))
    mesh.finish()


PIECES = {"building/field_shed": shed}
