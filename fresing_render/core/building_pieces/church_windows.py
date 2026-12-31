"""Recessed masonry bays. Local y points into the wall. Metre UVs come from Mesh."""

import itertools
import math

from . import FULL, STEP, WHAT
from .looks import choice
from .mesh import Mesh, outline, rise, top_at

IRON = choice("frame", "iron black")
GOLD = choice("frame", "steel #c29342")
STONE = choice("sill", "stone cream")
WOOD = choice("beam", "timber brown")
DARK = choice("dark", "black")
GLASS = choice("glass", "dark")
LEAF = choice("door", "boards timber #593428")
PALETTE = ((0.025, 0.078, 0.16), (0.22, 0.025, 0.016), (0.36, 0.14, 0.023), (0.023, 0.11, 0.093))


def disc(x, z, r, count=20):
    return [(x + r * math.cos(math.tau * i / count), z + r * math.sin(math.tau * i / count)) for i in range(count)]


def pane(m, pts, y, colour):
    old, tag = m.one, m.tag
    m.one = (colour % len(PALETTE) + 0.5) / len(PALETTE)
    m.tag = tag // STEP * STEP + WHAT["glass"]
    m.face([(x, y, z) for x, z in pts], GLASS)
    m.one, m.tag = old, tag


def glaze(mesh, pack, material, night=False):
    """Apply the app's own coloured glass to a buildings.mesh result. material(name) creates or finds a material."""
    slots = {}
    for i, t in enumerate(pack.tag):
        if t % STEP != WHAT["glass"]:
            continue
        k = int(pack.own[i] * len(PALETTE)) % len(PALETTE)
        if k not in slots:
            mat = material(f"FR leaded glass {k} {'night' if night else 'day'}")
            mat.use_nodes = True
            shader = mat.node_tree.nodes.get("Principled BSDF")
            rgb = (*PALETTE[k], 1)
            shader.inputs["Base Color"].default_value = mat.diffuse_color = rgb
            shader.inputs["Roughness"].default_value = 0.18
            shader.inputs["Emission Color"].default_value = rgb
            shader.inputs["Emission Strength"].default_value = 3.5 if night else 0.045
            slots[k] = len(mesh.materials)
            mesh.materials.append(mat)
        mesh.polygons[i].material_index = slots[k]


def rose(m, x, z, r, full):
    n = 24 if full else 12
    m.ring(disc(x, z, r, n), disc(x, z, 0.84 * r, n), -0.23, 0, STONE, out=True)
    circle = disc(x, z, 0.84 * r, n)
    for i, a in enumerate(circle):
        b = circle[(i + 1) % n]
        pane(m, [(x, z), a, b], -0.015, i)
        if i % 2 == 0:
            m.tube([(x, -0.08, z), (a[0], -0.08, a[1])], r * 0.024, STONE, 5)
            if full:
                angle = math.tau * (i + 1) / n
                cx, cz = x + 0.62 * r * math.cos(angle), z + 0.62 * r * math.sin(angle)
                m.ring(disc(cx, cz, 0.165 * r, 10), disc(cx, cz, 0.13 * r, 10), -0.13, -0.03, STONE)
    m.ring(disc(x, z, r * 0.28), disc(x, z, r * 0.21), -0.15, -0.03, STONE)


def _portal(m, w, h, head, depth, full, grille):
    m.slab(outline(w, h, head), depth, depth + 0.08, DARK if grille else LEAF, sides=False)
    if not full:
        return
    straight = h - rise(w, h, head)
    for j in range(1, 12):
        x = w * j / 12
        m.box(
            x - 0.011,
            x + 0.011,
            depth - 0.045,
            depth,
            0,
            top_at(outline(w, h, head), x),
            IRON if grille or j == 6 else WOOD,
        )
    for sign in (-1, 1):
        for z in (0.18 * straight, 0.8 * straight):
            a = 0.5 * w + sign * 0.48 * w
            b = 0.5 * w + sign * 0.14 * w
            m.box(min(a, b), max(a, b), depth - 0.075, depth - 0.047, z - 0.04, z + 0.04, IRON)
            for x in (a, b):
                m.box(x - 0.018, x + 0.018, depth - 0.09, depth - 0.07, z - 0.018, z + 0.018, GOLD)
        x = 0.5 * w + sign * 0.08 * w
        m.ring(disc(x, 1, 0.075, 12), disc(x, 1, 0.053, 12), depth - 0.12, depth - 0.035, GOLD, out=True)


def _tracery(m, w, h, head, depth, full):
    pts = outline(w, h, head, n=12 if full else 6)
    s = h - rise(w, h, head)
    if not full:
        pane(m, pts, depth, 0)
        m.box(w * 0.48, w * 0.52, depth - 0.06, depth, 0, s, STONE)
        return
    # Cut coloured vertical strips at the arch. Lead and stone lie in front of the glass.
    cuts = sorted({round(x, 6) for x, z in pts} | {round(i * w / 6, 6) for i in range(7)})
    cuts[0], cuts[-1] = 0, w
    for i, (a, b) in enumerate(itertools.pairwise(cuts)):
        if b - a < 0.0001:
            continue
        pane(m, [(a, 0), (b, 0), (b, top_at(pts, b)), (a, top_at(pts, a))], depth, i)
    for j in range(1, 6):
        x = w * j / 6
        t = min(0.052, w * 0.04) if j == 3 else 0.012
        m.box(x - t, x + t, depth - 2 * t, depth, 0, top_at(pts, x), STONE if j == 3 else IRON)
    count = min(9, max(2, round(s / 0.44)))
    for j in range(1, count):
        z = s * j / count
        m.box(0, w, depth - 0.03, depth, z - 0.014, z + 0.014, IRON)
    if head == "pointed" and w > 1.8:
        for x in (0, w / 2):
            arc = outline(w / 2, s + 0.19 * w, "pointed", n=8)[2:]
            m.tube([(x + a, depth - 0.075, b) for a, b in arc], w * 0.025, STONE, 4)
        m.ring(
            disc(w / 2, s + 0.38 * w, 0.16 * w, 10),
            disc(w / 2, s + 0.38 * w, 0.12 * w, 10),
            depth - 0.105,
            depth,
            STONE,
        )


def bay(m, span, low, high, width, sill, height, head, wall, level, mode="window", overlay=False):
    """One complete wall bay. On a supplied solid leave the shell intact and project the trim."""
    full = level >= FULL
    n = 12 if full else 6
    w, h = width, height
    x = (span - w) / 2
    pts = outline(w, h, head, n=n)
    door = mode in ("door", "grille")
    if not overlay:

        def panel(a, b, c, d):
            if b > a and d > c:
                m.face([(a, 0, c), (b, 0, c), (b, 0, d), (a, 0, d)], wall)

        panel(0, x, low, high)
        panel(span - x, span, low, high)
        panel(x, span - x, low, sill)
        for (a, c), (b, d) in itertools.pairwise(pts[2:]):
            m.face([(x + b, 0, sill + d), (x + a, 0, sill + c), (x + a, 0, high), (x + b, 0, high)], wall)
    if not full:
        if door or mode == "louvre":
            m.slab([(x + u, sill + v) for u, v in pts], -0.017, 0, LEAF if door else DARK, sides=False)
        else:
            pane(m, [(x + u, sill + v) for u, v in pts], -0.017, 0)
        return
    frame = Mesh(m.tag)
    depth = min(0.34 if mode in ("door", "grille") else 0.18, w * 0.2) if full else 0.07
    t = min(x * 0.8, (high - sill - h) * 0.68, w * 0.24, 0.52 if door else 0.17)
    orders = 3 if full and door else 2 if full else 1
    inner = pts
    for j in range(orders):
        outer = outline(w, h, head, -t * (j + 1) / orders, foot=0 if door else None, n=n)
        front = -(0.095 if door else 0.045) * (orders - j)
        frame.ring(
            outer,
            inner,
            front,
            0,
            STONE if j != 1 else wall,
            y_in=depth if j == 0 else front,
            out=True,
            open_=(0,) if door else (),
        )
        if full and j == orders - 1 and head != "flat":
            for a, b in zip(inner[2:], outer[2:]):
                frame.tube([(a[0], front - 0.003, a[1]), (b[0], front - 0.003, b[1])], 0.008, IRON, 4)
        inner = outer
    if door:
        _portal(frame, w, h, head, depth, full, mode == "grille")
        frame.box(-t, w + t, -0.33, depth, 0, 0.085, STONE)
    elif mode == "louvre":
        frame.slab(pts, depth, depth + 0.02, DARK, sides=False)
        if full:
            for i in range(1, 8):
                z = i * (h - rise(w, h, head)) / 8
                frame.box(0, w, 0, depth, z, z + 0.045, WOOD)
    else:
        _tracery(frame, w, h, head, depth, full)
        frame.box(-t, w + t, -0.19, depth, -min(0.14, sill - low), 0, STONE)
    m.add(frame, (x, -depth - 0.012 if overlay else 0, sill))
