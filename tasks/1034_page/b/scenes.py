"""Two context shots, one folding sequence and extra inspection angles."""

import sys

import bpy

import fabric
import make as m
import objects
from make import (
    V,
    Y,
    Z,
    block,
    cos,
    grid,
    loop,
    move,
    parts,
    rod,
    sin,
    tube,
    turn,
)
from studio import shoot, studio


def place(builder, p, rot=0):
    k = len(parts)
    builder()
    move(k, p, "Z", rot)


def sun(p, warmth):
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy = 3
    d.angle = 0.08
    d.color = warmth
    o = bpy.data.objects.new("Sun", d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = (-V(p)).to_track_quat("-Z", "Y").to_euler()


def planter(x, y, size):
    t = len(parts)
    turn(
        "Terracotta",
        (0, 0, 0),
        Z,
        [(0, 1), (0, 92), (209, 135), (210, 144), (240, 144), (243, 131), (223, 125), (218, 1)],
        "leather",
    )
    rod((0, 0, 216), (0, 0, 224), 127, "web")
    for i in range(72):
        a = i * 2.39996
        u = V((cos(a), sin(a), 0))
        v = Z.cross(u)
        h = 130 + 90 * sin(17 * a) + 95 * cos(7 * a) ** 2
        rows = []
        for j in range(12):
            t0 = j / 11
            p = u * (42 + (i % 11) * 4 + 120 * t0**2) + Z * (220 + h * t0 - 150 * t0**3)
            w = 12 * sin(0.08 + t0 * 3.04) ** 0.65
            rows.append([p - v * w, p + Z * 6, p + v * w])
        grid("Leaf", rows, "leaf" if i % 3 else "sage", False, False)
    for o in parts[t:]:
        o.scale *= size
    move(t, (x, y, 0))


def terrace():
    m.reset()
    m.finishes.update(
        fence=("7e6a56", 0.69, 0, 6, 0.47, 0.47),
        leaf=("384b1a", 0.6, 0, 3, 0.04, 0.26),
        sage=("78833c", 0.56, 0, 2, 0.07, 0.29),
    )
    place(objects.bike, (-173, 396, 0), -0.06)
    place(objects.chair, (-860, -433, 0), 0.55)
    place(objects.grill, (785, -433, 0), -0.53)
    block("Bed", (0, 0, -38), (8000, 8000, 65), "iron")
    for j in range(-5, 3):
        for i in range(-5, 6):
            block("Paver", (453 * i, 453 * j, -22), (450, 450, 44), "stone", 4)
    block("Render", (0, 1150, 1230), (8200, 120, 2600), "wall", 10)
    for x in range(-2400, 1900, 103):
        block("Fence", (x, 981, 821), (100, 35, 1642), "fence", 4)
    for x in (-1730, -516, 698, 1808):
        block("Fence post", (x, 944, 830), (88, 82, 1660), "iron", 6)
        block("Cap", (x, 944, 1660), (96, 91, 16), "steel", 6)
    planter(-1339, 320, 1.58)
    planter(-1400, -128, 0.97)
    planter(1286, 521, 2.1)
    planter(1069, 136, 1)
    sc = studio(2400)
    sun((-4, -1, 6), (1, 0.81, 0.62))
    shoot(sc, "terrace", ((0, 0, 528), (0.103, -1, 0.346), 3040))


def cab():
    m.reset()
    m.finishes.update(sky=("abcad6", 0.72, 0, 0, 0, 0), hill=("536350", 0.85, 0, 73, 4, 0.34))
    place(objects.radio, (-448, -80, 0), -0.09)
    place(fabric.gloves, (-119, -27, 0), 0.21)
    place(fabric.bag, (327, 55, 0), -0.21)
    block("Raised mount", (-437, -11, 38.75), (78, 45, 77.5), "dash", 5)
    block("Dashboard", (0, 0, -137), (1800, 680, 274), "dash", 51)
    block("Lip", (0, -293, -3), (1670, 31, 45), "ink", 12)
    block("Tray", (0, -32, -1.7), (1470, 461, 4), "rubber", 2)
    block("Centre fascia", (-25, -331, -139), (644, 48, 199), "ink", 18)
    for x in (-255, 212):
        block("Outlet", (x, -357, -120), (146, 15, 93), "coal", 7)
        for i in range(6):
            block("Blade", (x, -368, -155 + i * 14), (132, 15, 4), "key", 2, (-0.29, 0, 0))
        block("Air adjuster", (x - 15, -377, -112), (26, 16, 12), "steel", 3)
    for i in range(3):
        x = -109 + i * 87
        rod((x, -356, -122), (x, -384, -122), 35, "key")
        loop((x, -383, -122), Y, 32, 2, "steel")
        block("Index", (x, -385, -99), (2, 2, 12), "milk")
    for x in (-557, 535):
        block("Demister", (x, 240, 2), (281, 47, 5), "ink", 2)
        for i in range(27):
            block("Slot", (x + i * 10 - 130, 240, 5), (5, 30, 1), "coal")
        block("Pillar", (x * 1.41, 336, 340), (155, 160, 1033), "ink", 36, (0.22, 0, 0))
        tube([(x - 158, 332, 47), (x + 18, 337, 71), (x + 217, 350, 77)], 5, "ink")
        block("Wiper", (x + 12, 345, 82), (521, 13, 16), "rubber", 6, (0, -0.045, 0))
    block("Windscreen base", (0, 321, 14), (1680, 52, 54), "rubber", 14)
    block("Daylight", (0, 2400, 540), (10500, 120, 4100), "sky")
    # Glazed workshop beyond the windscreen
    block("Sill", (0, 1800, -812), (8200, 400, 1120), "stone")
    block("Glazing", (0, 1860, 550), (8600, 20, 1640), "coat")
    for x in range(-3800, 3800, 480):
        block("Mullion", (x, 1808, 452), (28, 64, 1510), "steel")
    for z in (-238, 188, 614):
        block("Lintel", (0, 1802, z), (8500, 78, 32), "steel")
    for z in (-570, -533):
        block("Guard rail", (0, 1285, z), (8000, 95, 28), "steel", 12)
    for x in range(-2600, 2601, 705):
        block("Post", (x, 1293, -789), (55, 68, 610), "iron", 7)
    sc = studio(1100)
    sun((0.7, 1, 1.6), (1, 0.91, 0.74))
    shoot(sc, "dashboard", ((0, -4, 52), (0.11, -1, 0.54), 1460))


def folding():
    m.reset()
    for i, f in enumerate((0, 0.28, 0.5, 0.75, 1)):
        k = len(parts)
        objects.chair(f)
        move(k, (0, 0, 0), "X", -objects.rear_angle(f) / 2, objects.HINGE)
        bpy.context.view_layer.update()
        floor = min((o.matrix_world @ V(corner)).z for o in parts[k:] for corner in o.bound_box)
        move(k, ((i - 2) * 531, 0, -floor), "Z", 1.22)
    block("Bench", (0, 0, -25), (90000, 90000, 50), "floor")
    sc = studio(2450)
    shoot(sc, "fold", ((0, 0, 384), (0, -1, 0.31), 2880))


if __name__ == "__main__":
    for scene in sys.argv[1:] or ("terrace", "cab", "folding"):
        globals()[scene]()
