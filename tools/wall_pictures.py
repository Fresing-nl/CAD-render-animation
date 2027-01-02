"""1046b. Run with the bpy Python and names from VIEWS, street styles, 'seasons', 'mill' or 'measure'."""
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
    "vine": ((1.85, .3), (2.1, 5), (1.19, 2.45)),
    "gas": ((.57, .19), (.57, 5.81), (.78, 2.30)),
    "hoarding": ((.18, .24), (5.82, 5.94), (2.06, 1.65)),
    "banner": ((1.04, 3.46), (3.4, 4.65), (1.4, 4.39)),
    "notice": ((.48, 1.35), (.91, 1.87), (.71, 1.52)),
    "sill": ((1.67, 1.21), (1.67, .25), (1.47, 1.05)),
    "tarp": ((1.5, .47), (4.5, 2.12), (3., .64)),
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


def picture(kind, month=10, prefix=None):
    sc = stage()
    a, b, focus = VIEWS[kind]
    holes = ((1.5, 3, 1.3, 3.1), (4.1, 5.6, 1.3, 3.1))
    wall = W.Wall(6, 6, holes)
    if kind == "tarp":
        m = Mesh()
        m.box(1.5, 4.5, 0, 1.35, .16, 2.12, ("beam", "timber brown"))
        for x in (1.56, 2.94, 4.3):
            m.box(x, x+.12, 0, 1.35, 0, .16, ("beam", "timber oak"))
        put(m, "Load")
    else:
        front(holes)
    put(W.draw(wall, kind, a, b, density=1, month=month, depth=1.35), kind)
    if kind == "gas":
        put(W.draw(wall, "water", (.85, .19), (.85, 5.81)), "Water")
        put(W.draw(wall, "clips", (1.05, .2), (1.05, 5.8)), "Cable")
    if kind == "sill":
        put(W.draw(wall, "water", (1.23, 1.23), (1.23, 5.81)), "Water")
        put(W.draw(wall, "leak", (1.23, 1.23), (1.23, .42)), "Leak")
    if kind == "notice":
        put(W.draw(wall, "plate", (.52, 1.13), (.87, 1.25)), "Letter plate")
    P.sky(sc)
    for distance in (1, 10):
        x, z = focus if distance == 1 else (3., 3.)
        y = {"scaffold": -1.22, "net": -1.32, "awning": -1.40, "washing": -.28, "hoarding": -.44, "tarp": -.045}.get(kind, 0.)
        target = (x, y, z)
        dx, dz = (.32, -.1) if distance == 1 else (.26, -.13)
        P.camera(sc, (x+dx*distance, y-distance*math.sqrt(1-dx**2-dz**2), z+distance*dz), target, 33)
        P.render(sc, str(OUT / f'{prefix or kind}{distance}.jpg'))


def mill():
    import tempfile
    from fresing_render.blender import ops_import, wall_details as A
    sc = stage()
    with tempfile.TemporaryDirectory() as cache:
        ops_import.use_cache_root(cache)
        path = str(OUT.parents[2] / "tests/data/test_mill.step")
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
        bpy.context.view_layer.update()
        for ob in sc.objects:
            if ob.name == "ground":
                ob.hide_render = True
        cover = A.mill_cover(sc)
        bpy.context.view_layer.update()
        print(cover.matrix_world, cover.dimensions, flush=True)
        P.sky(sc)
        sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = 960, 720, 8
        P.camera(sc, (3.4, -4.7, 2.45), (0., .38, .22), 45.)
        P.render(sc, str(OUT / 'mill.jpg'))
        ops_import.use_cache_root(None)


def compare(style):
    from fresing_render.blender import wall_details as A
    sc = stage()
    houses, wide, pave, soft = P.homes(style, 23., (1,))
    P.ground(sc, wide, pave, soft)
    obs = BL.street(houses, "full")
    bpy.context.view_layer.update()
    eye = (-4., wide/2+pave-10., 2.0)
    P.camera(sc, eye, (0., wide/2+pave, 3.35), 21)
    P.sky(sc)
    P.render(sc, str(OUT / f'{style}0.jpg'))
    added = A.street(sc, obs, 1., 7, eye)
    print(style, [(o.parent.name, o.name) for o in added], flush=True)
    P.render(sc, str(OUT / f'{style}1.jpg'))


def measure():
    import resource
    import statistics
    import tempfile
    from fresing_render.blender import wall_details as A
    from fresing_render.core import building_gen as G
    sc = P.scene(640, 360, 3)
    homes = []
    for i in range(200):
        b = G.make("row", i, list(P.STREETS)[i % 3])
        b.at = [(i % 20-10)*10., (i//20)*15.]
        homes.append(b)
    obs = BL.street(homes, "light")
    bpy.context.view_layer.update()
    eye = (-38, -41, 22)
    P.camera(sc, eye, (0, 40, 0), 26)
    P.sky(sc)
    with tempfile.TemporaryDirectory() as folder:
        def run():
            return P.render(sc, folder+"/picture.png")
        run()
        for enabled in (False, True):
            if enabled:
                print("added", len(A.street(sc, obs, eye=eye)), flush=True)
            times = [run() for _ in range(3)]
            print("measure", enabled, times, statistics.median(times),
                  resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, flush=True)


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        if arg == "mill":
            mill()
        elif arg == "seasons":
            picture("vine", 1, "winter")
            picture("vine", 7, "summer")
        elif arg == "measure":
            measure()
        elif arg in P.STREETS:
            compare(arg)
        else:
            picture(arg)
