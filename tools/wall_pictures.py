"""1046b. Run with the bpy Python and names from VIEWS or 'street' or 'measure'."""
import math
from pathlib import Path
import sys
import building_picture as P

import bpy
from fresing_render.blender import buildings as BL
from fresing_render.core import wall_details as W
from fresing_render.core.building_pieces import looks, Mesh

OUT = Path(__file__).resolve().parents[1] / "tasks/1046_page/b"
VIEWS = {
    "span": ((.23, 4.65), (5.78, 4.5), (.43, 4.58)),
    "washing": ((.23, 4.65), (5.78, 4.5), (2.13, 3.91)),
    "net": ((.18, .24), (5.82, 5.94), (2.06, 2.21)),
    "scaffold": ((.18, .24), (5.82, 5.94), (2.06, 2.21)),
    "rust": ((.83, 2.1), (.83, 1.23), (.83, 1.89)),
    "poster": ((.48, 1.35), (1.03, 2.03), (.75, 1.68)),
    "awning": ((1.38, 3.63), (3.16, 3.63), (1.77, 3.04)),
    "ivy": ((1.85, .3), (2.1, 5), (1.19, 2.45)),
    "rain": ((2.5, .19), (2.5, 5.81), (3.156, 2.30)),
}


def put(m, name):
    pack = m.pack()
    pack.looks = [looks.choice(*l) for l in pack.looks]
    ob = bpy.data.objects.new(name, BL.mesh(name, pack))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def stage():
    sc = P.scene(768, 576, 4)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 88
    P.slab('ground', -200, 200, -200, 200, -.002, P.plain('sand', (.47, .46, .42), .92, .23, 3.))
    return sc


def front(holes):
    m = Mesh()
    brick = "wall", "brick brown"
    steel = "frame", "aluminium cream"
    stone = "sill", "stone grey"
    m.box(0, 6, 0, .35, 0, 1.3, brick)
    m.box(0, 6, 0, .35, 3.1, 6, brick)
    m.box(0, 6, -.08, .35, 6, 6.14, stone)
    left = 0
    for x, u, z, v in holes:
        m.box(left, x, 0, .35, z, v, brick)
        left = u
        m.box(x-.08, u+.08, -.12, .15, z-.085, z, stone)
        m.box(x, u, .135, .15, z, v, ("glass","home"))
        for j in (x, (x+u)/2-.03, u-.06):
            m.box(j, j+.06, .05, .135, z, v, steel)
        for j in (z, v-.06, v-.54):
            m.box(x, u, .048, .135, j, j+.06, steel)
    m.box(left, 6, 0, .35, 1.3, 3.1, brick)
    start = 0
    for i, count in enumerate(m.N):
        if m.looks[m.look[i]] == brick:
            m.UV[start:start+count] = [(x+y, z) for x, y, z in m.V[start:start+count]]
        start += count
    put(m, "Workshop")


def picture(kind):
    sc = stage()
    a, b, focus = VIEWS[kind]
    holes = ((1.5, 3, 1.3, 3.1), (4.1, 5.6, 1.3, 3.1))
    front(holes)
    detail = W.draw(W.Wall(6, 6, holes), kind, a, b, density=1)
    put(detail, kind)
    P.sky(sc)
    for distance in (1, 10):
        x, z = focus if distance == 1 else (3., 3.)
        y = {"scaffold": -1.22, "net": -1.32, "awning": -1.40, "washing": -.28}.get(kind, 0.)
        target = (x, y, z)
        dx, dz = (.32, -.1) if distance == 1 else (.26, -.13)
        P.camera(sc, (x+dx*distance, y-distance*math.sqrt(1-dx**2-dz**2), z+distance*dz), target, 33)
        P.render(sc, str(OUT / f'{kind}{distance}.jpg'))


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        picture(arg)
