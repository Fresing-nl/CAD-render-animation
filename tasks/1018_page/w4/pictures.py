"""1018w4 · Run with PYTHONPATH=. from 1018u or w4. Supply an output folder and shot names."""
import resource
from pathlib import Path
import sys
import time

import bpy
import mathutils
from fresing_render.blender import buildings as BL
from fresing_render.core import building as B, building_gen as G, building_pieces as P
from fresing_render.core.building_pieces import life, looks
from tools import building_picture as BP

FRONTS = (1003, 1005, 1013, 1033, 1035, 1043, 1053, 1065, 1083, 1185)
STYLES = ("nl_thirties", "gb_thirties", "it_old_town", "plain")


def house(n, deep=True):
    b = G.make("shop", n, STYLES[(n-1000)//10 % 4])
    if deep:
        b.plot = {"front": 4.5, "fence": "none"}
    return life.numbered(b, n) if hasattr(life, "numbered") else b


def street(sc, count, step):
    cpu = time.process_time()
    bs = []
    for side in (1, -1):
        x = -14
        for i in range(count//2):
            b = house(FRONTS[i] if i < 10 and side == 1 else 1000+i+side*25)
            w = max(p[0] for p in b.parts[0].outline)
            b.at = (x+(w if side == -1 else 0), side*8.15)
            b.turn, b.level = (180 if side < 0 else 0), .04
            bs.append(b)
            x += w
    BP.ground(sc, 7.4, 4.5, False)
    eye = (-6+step*17, 3.2, 1.61)
    BP.CLOSE = 8.
    start = time.perf_counter()
    BL.street(bs, lambda b: BP.level_of(b, eye, 17, 72))
    print("BUILD", count, time.perf_counter()-start, "CPU", time.process_time()-cpu, flush=True)
    packs = {id(pack): pack for _, piece in P._kept.values() for pack in (piece.shared, piece.body)}
    print("CACHED MiB", sum(getattr(m, k).nbytes for m in packs.values()
                            for k in m.KEYS if getattr(m, k) is not None)/2**20, flush=True)
    return eye, (eye[0]+8, 7.8, 2.45), 26


def shot(sc, name):
    if name.startswith("walk"):
        return street(sc, 40, int(name[-1]))
    if name.startswith("time"):
        return street(sc, 200, 0)
    BP.slab("Paving", -30, 30, -30, 30, -.001, BP.plain("Stone", (.5, .47, .42), .91, .21, 7))
    if name.startswith("front"):
        b = house(FRONTS[int(name[-1])])
        o = next(q for q in B.openings(b, b.parts[0], 0) if q.letter == "S")
        BL.add(b, "close")
        x = (o.u0+o.u1)/2
        return (x+.68, -2.92, 1.61), (x, 0, 1.65), 17
    return detail(sc, name)


def detail(sc, name):
    """Photograph the same piece functions used by the street, without neighbouring occlusion."""
    from fresing_render.core.building_pieces import shops, terrace
    family, i = name[0], int(name[1:])-1
    mesh = P.Mesh()
    wall = ("wall", "brick red")
    w = 2.65
    target = (1.32, 0, 1.34)
    direction = (.19, -1, .12)
    lens = 11
    if family in "syar":
        mesh.box(-8, 0, 0, .26, 0, 6, wall)
        mesh.box(w, 8, 0, .26, 0, 6, wall)
        mesh.box(0, w, 0, .26, 2.6, 6, wall)
        mesh.box(-8, 8, 1.6, 1.75, 0, 6, ("wall", "render_smooth cream"))
        words = dict(opens="fixed", stock="piles", leaves=1, shopfront="riser")
        if family == "r":
            words.update(security=True, closed=True)
            target, lens = (w/2, -.08, .22), 30
        if family == "y":
            words["stock"] = shops.STOCK[i]
            target, lens = (1.06, .146, .995), 23
        if family == "s":
            words.update(shopfront=shops.FRONTS[i], stock=shops.STOCK[(i+3)%7])
            target = (w/2, .08, 1.19)
            if i == 1:
                target = (.89, .12, 1.02)
            if i in (3, 4):
                target = ((1.2, .01, 2.18), (.37, 0, 2.1))[i-3]
                lens = 15
            if i == 5:
                words["stock"] = "produce"
        if family == "a":
            words.update(over="awning", shade=("apron", "wedge", "slot", "cassette", "hood", "spring")[i], extension=.78)
            target, direction, lens = ((.32, -.43, 2.51), (-.49, -1, -.38), 16)
            if i in (0, 3):
                target, direction, lens = ((.24, -.78, 2.37), (-1, -.38, -.37), 18)
            if i == 3:
                target, direction, lens = ((.07, -.12, 2.64), (-1, -.28, -.45), 23)
            if i == 5:
                target, direction, lens = ((.12, -.33, 1.83), (-.39, -1, .16), 16)
            if i == 2:
                target, direction = ((.34, -.13, 2.55), (.39, -1, -.25))

        op = P.Op("shop", w, 2.6, P.CLOSE, words)
        op.draw("kind", "shop")
        mesh.add(op.shared)
        mesh.add(op.body)
    else:
        mesh.box(-8, 8, 0, .29, 0, 7, wall)
        if family in "tv":
            op = P.Op("terrace", 1, 1, P.CLOSE, {})
            terrace.terrace(op, 2.8, 4, False, i+1, i%4, i%3, False)
            mesh.add(op.shared)
            if i == 3:
                shade = P.Op("shop", 2.8, 2.85, P.CLOSE, dict(shade="cassette", over_d=1.8, extension=1))
                shade.draw("over", "awning")
                mesh.add(shade.shared)
            target = (1.4, (-1, -.62, -1.86, -1.05, -1.7, -2.36)[i], .76)
            direction = (.13, -1, .76)
            lens = 10
            if i == 5:
                target, direction = ((1.38, -3.47, .62), (-.35, -1, .49))
            if family == "v":
                target = (1.4, -1.7, 1.05)
                direction = (-.6, -1, .35)
                lens = 22
                if i == 5:
                    target, direction, lens = (1.4, -2.57, 1.15), (-1, -.72, .29), 18
        if family == "u":
            q = P.Mesh()
            terrace.parasol(q, 2.8, 2.58, 2, False, i)
            mesh.add(q, (0, -1.8, 0))
            target, direction, lens = ((0, -1.92, 2.24), (-.3, -1, -.77), 10)
        if family == "z":
            terrace._top(mesh, 0, -1.6, i, True)
            terrace._seat(mesh, .625, -1.59, -1.48, i, False)
            target, direction, lens = ((.265, -1.6, .51), (-.15, -1, .37), 21)
        if family == "e":
            target, lens = ((0, -.15, 1.06), 21)
            if i < 5:
                mesh.add(fitting("address", 7, True, 1, False, ("loop", "pot", "basket", "meter", "mail")[i]))
            elif i < 9:
                kind, args, w, d = (("washing", (1.6, 1.1, 2), 1.6, 1.1), ("aircon", (0,), .95, 0),
                                     ("dish", (1,), 1., 1.), ("flower box", (1.4, 1), 1.4, 0))[i-5]
                if i == 5:
                    from fresing_render.core.building_pieces.balconies import railing
                    mesh.box(0, 1.6, -1.1, 0, .84, 1, ("sill", "stone grey"))
                    railing(mesh, "bars", [(.05, -.05), (.05, -1.05), (1.55, -1.05), (1.55, -.05)], 1., 2.02, P.CLOSE)
                mesh.add(fitting(kind, *args), (0, 0, 1.))
                mesh.add(fitting("service", kind, w, d), (0, 0, 1.))
                target = ((.67, -1.52, 1.74), (.48, -.18, 1.22), (.05, -.33, 1.22), (.65, -.12, .97))[i-5]
                direction = (.54, -1, .21)
            else:
                mesh.add(fitting("sign", 2., 1), (0, 0, 1))
                mesh.add(fitting("trim", 2.), (0, 0, 1))
                target, direction = ((.22, -.29, 1.25), (-.7, -1, -.08))
    pack = mesh.pack()
    pack.looks = [looks.choice(field, word.replace("{frame}", "timber green").replace("{awning}", "striped red")
                  .replace("{wall}", "brick red").replace("{rail}", "steel black")) for field, word in pack.looks]
    sc.collection.objects.link(bpy.data.objects.new("Section", BL.mesh("Piece", pack)))
    return mathutils.Vector(target)+mathutils.Vector(direction).normalized() * (3 if family == "v" else 1), target, lens


def fitting(kind, *args):
    op = P.Op(kind, 1, 1, P.CLOSE, {})
    P.find("life", kind)(op, *args)
    return op.shared


def render(out, name, mode):
    path = out / (name+"-"+mode+".jpg")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 5 if name.startswith(("front", "walk", "time")) else 4
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.transparent_max_bounces = 10
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2 if name.startswith("time") else 4
    sc.render.resolution_x, sc.render.resolution_y = (880, 528) if name.startswith(("walk", "time")) else (704, 484)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 89
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    cloudy = mode == "cloud"
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.93, .95, 1, 1) if cloudy else (.75, .84, 1, 1)
    bg.inputs[1].default_value = 1.2 if cloudy else .78
    light = bpy.data.lights.new("Sun", "SUN")
    light.energy, light.angle, light.color = (1, .95, (1, .94, .87)) if cloudy else (3.55, .07, (1, .86, .72))
    ob = bpy.data.objects.new("Sun", light)
    sc.collection.objects.link(ob)
    ob.rotation_euler = mathutils.Vector((.68, 1, -.83)).to_track_quat("-Z", "Y").to_euler()
    eye, look, lens = shot(sc, name)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.data.lens, cam.data.clip_end = eye, lens, 1600
    cam.rotation_euler = (mathutils.Vector(look)-mathutils.Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    if mode == "grey":
        BP.grey(sc)
    for _ in range(3 if name.startswith("time") else 1):
        timed(sc, path, name, mode)


def timed(sc, path, name, mode):
    start = time.process_time()
    elapsed = BP.render(sc, str(path))
    print("CPU render", time.process_time()-start, "Peak RSS MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, flush=True)
    print("PICTURE", name, mode, round(elapsed, 3), flush=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1]).resolve()
    folder.mkdir(exist_ok=True, parents=True)
    for item in sys.argv[2:]:
        render(folder, *item.split("-"))
