"""Rebuild the six front gardens with Blender 5.2.3. Run this file with the project's Python."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))

import barrier_pictures as pic
from fresing_render.blender import buildings
from fresing_render.core import building, building_gen, fence_rules
from fresing_render.core import barrier_kinds as BK, extra_pieces as X

# Six specific house numbers picked to show different outcomes of the table.
HOMES = (46, 26, 537, 0, 3, 56)


def block(name, x, y, z, width, depth, height, colour):
    bpy = pic.bpy
    mesh = bpy.data.meshes.get(name)
    if not mesh:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(u, v, w) for w in (-1, 0) for u, v in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))],
                         [], [(0, 3, 2, 1), (4, 5, 6, 7)] + [(i, (i+1)%4, (i+1)%4+4, i+4) for i in range(4)])
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (*colour, 1)
        mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    ob.location, ob.scale = (x, y, z), (width, depth, height)
    bpy.context.scene.collection.objects.link(ob)


def street(month, px, samples, folder, views):
    s = pic.scene(px, int(px * .62), samples, sun=(42 if month == 7 else 22, 210))
    s.render.use_persistent_data = True
    s.cycles.max_bounces = 3
    t = pic.land()
    if views == ["gap"]:
        hedge = X.Barrier(points=((-3., 0.), (3., 0.)), style="mixed", height=1.55,
                          details={"cut": "broken"}, season="scene", age=.82, number=19)
        pic.put(s, t, X.in_month(hedge, month), BK.CLOSE)
        pic.ground(s, t, (-10, -5, 10, 30), 13000)
        pic.camera(s, (-.55, -4.25, 1.24), (0., 0., .94), 41)
        pic._shoot(s, folder / f"gap-{month}.jpg")
        return
    x = 0.
    paths = []
    for i, number in enumerate(HOMES):
        b = building_gen.make("row", 24 + i, style="nl_thirties")
        b.plot = {}
        b.at = [x, 5.]
        buildings.add(b, "full", f"Home {i + 1}", joined=True)
        width = b.parts[0].outline[1][0]
        door = next(o for o in building.openings(b, b.parts[0], 0) if o.kind == "door" and o.storey == 0)
        centre = (door.u0 + door.u1) / 2
        paths.append(x + centre)
        for j in range(10):
            block("path", x + centre, .25 + j * .5, .028, 1.08, .493, .06, (.26, .24, .21))
        rule = fence_rules.choose("NL", "1930s rows" if i < 4 else "farm", "street", 1937, number, "Linden")
        edge = X.Barrier(points=((x + .10, 0), (x + width - .1, 0)), number=number, season="scene",
                         gates=((centre - .10, 1.14, "swing", 0.),), id=f"street {i}", **rule)
        pic.put(s, t, X.in_month(edge, month), BK.CLOSE)
        if i:
            choice = fence_rules.choose("NL", "1930s rows", "side", 1937, number, "Linden")
            line = X.Barrier(points=((x, .55), (x, 4.1)), number=number, id=f"side {i}", season="scene", **choice)
            pic.put(s, t, X.in_month(line, month), BK.NORMAL)
        x += width
    # The road continues beyond the six gardens.
    for j in range(5):
        b = building_gen.make("row", 37 + j, style="nl_thirties")
        b.plot = {}
        b.at = [x, 5.5]
        buildings.add(b, "light", f"Background {j}", joined=True)
        x += b.parts[0].outline[1][0]
    pic.ground(s, t, (-10, -.76, 62, 8), 4500, bare=lambda u, v: sum(abs(u - a) < .54 for a in paths) > 0)
    block("asphalt", 16, -6.8, 0., 105, 8., .08, (.058, .056, .055))
    for j in range(-18, 82):
        block("stone", j * .6, -1.76, .035, .595, 2., .075, (.28, .27, .245))
        block("kerb", j * .6, -2.85, .045, .597, .18, .10, (.42, .41, .40))
    for name, pos, aim, lens in (("west", (1., -4.7, 1.58), (6.2, 0., 1.16), 32),
                                 ("middle", (11., -4.7, 1.38), (17.7, .05, 1.02), 32),
                                 ("east", (23., -4.7, 1.48), (28.5, .2, 1.08), 32),
                                 ("gate", (12.6, -2.8, 1.17), (14.5, 0., .59), 42),
                                 ("thorn", (30., -2.3, 1.11), (31.7, 0., .73), 40),
                                 ("all", (17., -22., 3.4), (17., 0., 2.4), 21)):
        if not views or name in views:
            pic.camera(s, pos, aim, lens)
            pic._shoot(s, folder / f"{name}-{month}.jpg")


if __name__ == "__main__":
    for m in (1, 7):
        street(m, int(sys.argv[1]) if len(sys.argv) > 1 else 960, int(sys.argv[2]) if len(sys.argv) > 2 else 7,
               Path(sys.argv[3]) if len(sys.argv) > 3 else HERE, sys.argv[4:])
