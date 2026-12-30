"""1015g. One invented street, one plan and one scene for all the eye-height views."""
from pathlib import Path
import sys
import time

import bpy
import manifold3d as m3
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "c"), str(HERE.parents[2] / "tools")]
import garden as C
import barrier_pictures as F
from fresing_render.blender import garden_things as GT, yard_things as YT
from fresing_render.core import garden_life as life, garden_things as G, terrain
from fresing_render.core.garden_things.base import Thing

# Two rows, road running east. The picture walls from 1015c have a glazed
# doorway 90 cm left of centre, and windows at 2.2–3.6 and −4.6 to −3.8.
HOUSES = [(x, s) for s in (1, -1) for x in range(-95, 96, 10)]


def plans():
    plots = []
    for front in (False, True):
        for i, (x, s) in enumerate(HOUSES):
            wall, end, side = (10*s, 5.5*s, -s) if front else (19*s, 33*s, s)
            def point(u, v=wall):
                return x+side*u, v
            ring = [point(-5), point(5), point(5, end), point(-5, end)]
            fences = [dict(points=(a, b), place="front", height=.85) for a, b in zip(ring[1:], ring[2:]+ring[:1])]
            plots.append(dict(outline=ring, home="row", door=point(.9), gate=point(.9, end),
                              doors=[(point(-.1), point(1.9))],
                              windows=[(point(-3.6), point(-2.2)), (point(3.8), point(4.6))],
                              fences=fences if front else None, number=i, address=i, amount=.28 if front else 1.,
                              covered=["shed"] if front else ()))
    yard = dict(outline=[(105, -23), (161, -23), (161, 23), (105, 23)], work="containers", number=19)
    return life.street(plots, [yard], country="NL", street="Canal Road", map_origin=(42100, 380100))


def surface(scene, name, rings, z, colour):
    verts = [(x, y, z) for ring in rings for x, y in ring]
    faces = m3.triangulate([np.asarray(r) for r in rings])
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces.tolist())
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tree = mat.node_tree
        bs = tree.nodes["Principled BSDF"]
        bs.inputs["Roughness"].default_value = .88
        n = tree.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 10
        geo = tree.nodes.new("ShaderNodeNewGeometry")
        tree.links.new(geo.outputs["Position"], n.inputs[0])
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        for el, factor in zip(ramp.color_ramp.elements, (.56, 1.24)):
            el.color = (*[v*factor for v in colour], 1)
        tree.links.new(n.outputs[0], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], bs.inputs[0])
    me.materials.append(mat)


def draw(scene, plan):
    def slab(name, x, y, w, d, z, colour):
        surface(scene, name, [[(x-w, y-d), (x+w, y-d), (x+w, y+d), (x-w, y+d)]], z, colour)
    stone = (.29, .265, .22)
    C.S.ground("grass", z=-.009)
    slab("pavement", 0, 0, 105, 5.5, -.004, stone)
    slab("road", 0, 0, 105, 3.5, -.002, (.075, .07, .068))
    slab("workshop yard", 133, 0, 28, 23, -.002, (.19, .19, .18))
    G.things()["picture_wall"] = Thing("picture_wall", "Picture wall", C._house, (10, 1, 6), colours=("brick",))
    walls = []
    for x in range(-90, 100, 20):
        for s in (-1, 1):
            C.plant(scene, "birch", (x, s*3.82), 6.5 + (x % 3)*.65, (x//20) % 3, x)
    for i, (x, s) in enumerate(HOUSES):
        for y, angle in ((10, 0), (19, 180)):
            ask = G.ask("picture_wall", colour=("brick", "#724233", "#925040")[i//4 % 3], wear=.32)
            walls.append((ask, (x, s*y, 0), angle+(180 if s < 0 else 0)))
        slab("roof", x, 14.5*s, 5, 4.65, 5.7, (.05, .045, .045))
    GT.set_level(GT.add_many(scene, walls, "Picture walls"), "NEAR")
    for plot in plan["gardens"]:
        for z in plot["zones"]:
            if z["kind"] in ("door", "gate", "path", "terrace", "apron"):
                surface(scene, "paving", z["rings"], -.001, stone)
            elif z["kind"] in ("bed", "worn", "unfinished"):
                surface(scene, "earth", z["rings"], -.005, (.085, .047, .029))
    def rows(plots):
        return [(t["ask"], (*t["place"], j*t["size"][2]), t["turn"]) for p in plots
                for t in p["things"] for j in range(t.get("tiers", 1))]
    GT.set_level(GT.add_many(scene, rows(plan["gardens"])), plan["level"].upper())
    YT.set_level(YT.add_many(scene, rows(plan["yards"])), plan["level"].upper())
    ground = terrain.Terrain.new(360, 110, 1.)
    ground.refresh_all()
    for record in plan["fences"]:
        fence = life.barrier(record)
        F.put(scene, ground, fence, plan["fence_level"])
    bpy.context.view_layer.update()


if __name__ == "__main__":
    start = time.perf_counter()
    plan = plans()
    print("Planning", time.perf_counter()-start)
    for k in ("gardens", "yards"):
        print(k, len(plan[k]), sum(len(p["things"]) for p in plan[k]))
    print(len(plan["fences"]), "fences")
    assert all(plan["gardens"][i]["household"] == plan["gardens"][40+i]["household"] for i in range(40))
    for i, p in enumerate(plan["gardens"]):
        if i < 20 or p["notes"]:
            print(i, p["household"]["way"], p["notes"], [t["kind"] for t in p["things"]])
    if "--plan" in sys.argv:
        sys.exit()
    start = time.perf_counter()
    scene = F.scene(1600, 900, 12, sun=(39, 222))
    scene.render.use_persistent_data = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    draw(scene, plan)
    print("Scene", time.perf_counter()-start, flush=True)
    views = {
        "street": ((-17, 1.4, 1.65), (-6, 8.6, 2.2), 27),
        "garden": ((-14.1, 20.1, 1.65), (-15.2, 29, 1.1), 23),
        "back": ((35.9, 32, 1.65), (35, 20, 1.6), 25),
        "yard": ((132, -20, 1.65), (124, -7, 2.4), 27),
    }
    for name, view in views.items():
        start = time.perf_counter()
        F.camera(scene, *view)
        scene.render.filepath = str(HERE / (name+".jpg"))
        bpy.ops.render.render(write_still=True)
        print(name, time.perf_counter()-start, flush=True)
