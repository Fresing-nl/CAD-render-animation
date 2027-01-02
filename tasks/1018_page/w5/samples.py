"""One-metre material boards. Run as for pictures.py, e.g. python samples.py after."""
import math
import sys

import bpy
import mathutils

from fresing_render.blender import buildings as B, building_looks as L
from fresing_render.core.building_pieces import Mesh, WHAT
from fresing_render.core.building_pieces.terrace import skin
from pictures import pair, setup


def panel(m, x0, x1, look, z0=0., z1=1., y=0., part="wall"):
    m.tag = WHAT[part]
    uv = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    m.face([(x, y, z) for x, z in uv], look, uv, top=1.2)


def boards():
    m = Mesh()
    panel(m, -1, -.19, ("wall", "brick red"))
    panel(m, -.19, .19, ("wall", "render_smooth ochre"))
    panel(m, .19, 1, ("wall", "limewash cream"))
    yield "coats", m, (0, 0, .54), (.16, -1, .14)

    m = Mesh()
    panel(m, -1, 0, ("wall", "brick red"))
    panel(m, 0, 1, ("wall", "render_smooth ochre"))
    yield "float", m, (0, 0, .47), (.23, -1, .21)

    m = Mesh()
    panel(m, -1, 0, ("wall", "concrete grey"))
    panel(m, 0, 1, ("wall", "render_rough white"))
    yield "aggregate", m, (0, 0, .43), (-.18, -1, .18)

    m = Mesh()
    panel(m, -1, 1, ("sill", "sill_stone #797268"))
    for j in range(4):
        for i in range(-2, 2):
            x = i*.60 + (j%2)*.3
            m.box(x+.003, x+.597, -.032, 0, .30*j+.003, .30*j+.297, ("sill", "sill_stone sand"))
    m.tag = WHAT['timber']
    for i in range(4):
        m.one = (i+1)/7
        m.box(-.62, .62, -.16, -.032, i*.078+.06, i*.078+.136, ("beam", "beam natural"))
    yield "beam", m, (0, -.10, .39), (.27, -1, .21)

    m = Mesh()
    panel(m, -1, 1, ("wall", "render_smooth white"), z1=2)
    m.tag = WHAT['door']
    m.box(-.76, .13, -.15, 0, 0, 2, ("frame", "frame_timber green"))
    m.tag = WHAT['handle']
    metal = ("frame", "frame_steel #a1834a")
    m.box(.045, .085, -.157, -.15, .91, 1.112, metal)
    m.tube([(.065, -.157, 1.048), (.065, -.19, 1.048), (.055, -.21, 1.048),
            (-.051, -.21, 1.048)], .010, metal, n=14, caps=(False, True))
    m.tag = WHAT['frame']
    for i, look in enumerate(("frame_timber white", "frame_plastic cream", "frame_alu silver")):
        x = .136+.083*i
        m.box(x, x+.08, -.147, 0., 0, 2, ("frame", look))
    m.tag = WHAT['bell']
    m.box(.424, .477, -.024, 0, .91, 1.01, metal)
    m.tube([(.45, -.024, .975), (.45, -.04, .975)], .016, metal, n=24, caps=(False, True))
    yield "latch", m, (.088, -.15, 1.033), (.20, -1, .07)

    m = Mesh()
    panel(m, -1, 1, ("wall", "sheet_seam zinc"), z1=2, y=.28)
    zinc = ("gutter", "gutter zinc")
    m.tag = WHAT['downpipe']
    m.tube([(0, 0, .91), (0, 0, .77), (0, .20, .58), (0, .20, 0)], [.061, .044, .044, .044], zinc, n=24)
    m.tag = WHAT['gutter']
    # As in the close trough, only the bottom four facets are open above the pipe.
    for r in (.062, .059):
        arc = [(r*math.cos(j*math.pi/12), .96-r*math.sin(j*math.pi/12)) for j in range(13)]
        for j, ((y, z), (v, h)) in enumerate(zip(arc, arc[1:])):
            for a, b in ((-.9, -.033), (.033, .9)) if 4 <= j < 8 else ((-.9, .9),):
                points = [(a, y, z), (b, y, z), (b, v, h), (a, v, h)]
                uv = [(a, y), (b, y), (b, v), (a, v)]
                order = 1 if r == .062 else -1
                m.face(points[::order], zinc, uv[::order], smooth=True)
    for y in (-.062, .062):
        m.tube([(-.9, y, .96), (.9, y, .96)], .006, zinc, n=12)
    m.tag = WHAT['tiles']
    for i in range(-6, 6):
        for j in range(3):
            x, y, z = .17*i+.085, .06+j*.12, 1.013+j*.092
            m.face([(x, y, z), (x+.168, y, z), (x+.168, y+.13, z+.095), (x, y+.13, z+.095)],
                   ("ridge", "ridge_tiles #98553c"))
    yield "outlet", m, (0, .013, .94), (.29, -1, .52)

    m = Mesh()
    m.tag = WHAT["awning"]
    m.one = .12
    rows = [[(i/8, j/16, .60+j/16-.04*math.sin(math.pi*i/8)**2*math.sin(math.pi*j/8))
             for i in range(9)] for j in range(9)]
    skin(m, rows, ("cloth", "striped blue"), uv=[[(i/8, j*.09) for i in range(9)] for j in range(9)])
    yield "sewing", m, (.50, .235, .82), (.06, -1, .82)

    m = Mesh()
    for i in range(3):
        panel(m, i*.3, i*.3+.3, ("frame", "frame_timber "+("blue", "cream", "green")[i]), y=.2)
    panel(m, 0, .90, ("panel", "glass"), 0., .77, 0., "glass")
    m.tag = WHAT["frame"]
    for x in (-.05, .90):
        m.box(x, x+.05, -.018, .06, 0, .77, ("frame", "frame_timber white"))
    yield "clear", m, (.45, 0, .4), (.18, -1, .06)


def main():
    sc = setup(752, 4)
    sc.render.use_persistent_data = True
    for name, m, at, direction in boards():
        if sys.argv[2:] and name not in sys.argv[2:]:
            continue
        sc.cycles.samples = 32 if name == "clear" else 4
        me = B.mesh(name, m.pack(), .58 if name == "float" else .37, "old")
        ob = bpy.data.objects.new(name, me)
        sc.collection.objects.link(ob)
        L.close_mesh(me, "old")
        pair(sc, name, mathutils.Vector(at)+mathutils.Vector(direction).normalized(), at, 33)
        bpy.data.objects.remove(ob, do_unlink=True)


if __name__ == "__main__":
    main()
