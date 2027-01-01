"""Rebuild the g1 views from the repository root with Blender's Python and 1018b looks."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))

import building_picture as P
import bpy
from fresing_render.blender import buildings as BL, maker_scatter
from fresing_render.core import plant_shapes
from fresing_render.core import building_check as C, building_gen as G, building_rows as R

HOUSES = {"nl_seventies": 9, "nl_today": 4, "gb_byelaw": 1}


def street(style):
    # Runs ordered from the near end to the junction. Distances are to the main wall.
    old, gb = style == "nl_seventies", style == "gb_byelaw"
    runs = ([(9, 5), (4, 5), (10, 5), (7, 3)] if old else
            [(1, 8), (3, 8), (2, 3)] if gb else [(8, 8), (8, 8), (5, 3)])
    houses = []
    x = 0
    for j, (number, count) in enumerate(runs):
        bay = gb and j == 2
        y = ([4.5, 6, 4.5, 6][j] if old else (1.6 if bay else .25) if gb else 2)
        for k, b in enumerate(R.row(number, "row", style, count=count)):
            p = b.parts[0]
            if old and len(b.parts) > 1:
                b = G.change(b, "plot/fence", "hedge")
            if gb:
                stacks = [[3.9, 4, .9, .65, .95]] if k % 2 == 0 else []
                b = G.change(b, "main/roof/chimneys", stacks)
                if bay:
                    b = G.change(b, f"main/0/0/{p.walls[0].rows[0].index('W')}", "e")
                    b = G.change(b, "plot/fence", "low wall")
                elif k == 5:
                    b = G.change(b, "looks/wall", "render_smooth cream")
            b = G.change(b, "plot/front", y)
            if style == "nl_today" and j == 2:
                # The last group fronts the side street. Leave its return clear of the main run.
                b.at, b.turn = [x - k * 5.4 + 6, 14 - k * 5.4], -90
            else:
                b.at = [x, y - p.outline[0][1]]
            x += p.outline[1][0]
            houses.append(b)
        x += 3 if old else 1.5
    if old:
        for i in range(2):
            b = G.make("flats", 40 + i, "nl_thirties", fixed={"w": 18, "storeys": 4})
            b.at, b.turn = [x + 5, 16 - i * 21], -90
            houses.append(b)
    else:
        b = G.make("shop" if gb else "row", 1, style, fixed={"storeys": 2 if gb else 3, "roof": "flat"})
        b.at, b.turn = [x + 3, 1], -90
        if not gb:
            b.at = [houses[-1].at[0], houses[-1].at[1] - 5.4]
        houses.append(b)
    assert len(houses) == 20
    for b in houses:
        assert not C.check(b), C.check(b)
    return houses


def pictures(style, views, out, width=880, samples=8):
    sc = P.scene(width, int(width*.75), samples)
    old, gb = style == "nl_seventies", style == "gb_byelaw"
    row = views[0] in ("day", "dusk", "plan")
    # Continuous sidewalk to the terrace, a separate path and verge on the estate.
    pavement = P.plain("Paving", (.48, .46, .42), .9, .15, 3)
    lawn = P.plain("Grass", (.29, .36, .18), .95, .4, 1)
    road = P.plain("Road", (.27, .27, .28), .9, .12, 4)
    edge = 0 if row else -4.5 if old else -.2 if gb else -3
    P.slab("Ground", -500, 500, -500, 500, -.025, pavement if gb else lawn)
    # Stop at the cross street before the block facing the camera.
    end = (112 if old else 89 if gb else 90) if row else 180
    P.slab("Footway", -180, end, edge - 2, edge + .02, -.005, pavement)
    P.slab("Road", -180, end, edge - 10, edge - (4 if old else 2), -.015, road)
    P.slab("Kerb", -180, end, edge - 2.15, edge - 2, -.004, P.plain("Stone", (.66, .64, .62)))
    if row:
        far = 117 if old else 92 if gb else 94
        P.slab("Side street", end, far, -85, 85, -.011, road)
        P.slab("Opposite pavement", far, far + (2.6 if old else 1 if gb else 1.4), -25, 25, -.005, pavement)
        if old:
            for i, x in enumerate((16, 29, 49, 65, 77, 95, 108)):
                tree = plant_shapes.tree(i + 1, 6 + i % 3, "LIGHT")
                ob = bpy.data.objects.new("Verge", maker_scatter.mesh_from("Tree", tree))
                sc.collection.objects.link(ob)
                ob.location = (x, -3, -.03)
        for i in range(6):
            light = bpy.data.lights.new("lantern", "POINT")
            light.energy, light.color, light.shadow_soft_size = 180, (1, .72, .4), .45
            lamp = bpy.data.objects.new("lantern", light)
            sc.collection.objects.link(lamp)
            lamp.location = (3 + 20 * i, -1.7, 5)
        houses = street(style)
        eye = (-6, -8, 1.65)
        street_cam = (eye, (13, 3 if old else 1, 3.7), 24)
        middle = 66 if old else 52
        cameras = dict(day=street_cam, dusk=street_cam,
                       plan=((middle - 17, -91, 67), (middle, 3, 1), 24 if old else 29))
        BL.street(houses, lambda b: P.level_of(b, eye, near=35, far=150))
    else:
        b = G.make("row", HOUSES[style], style)
        if old:
            b = G.change(b, "plot/fence", "hedge")
        if style == "nl_today":
            b = G.change(b, "looks/door", "paint #847969")
        b.at = [0, -b.parts[0].outline[0][1]]
        BL.add(b, "full")
        cameras = {"house": ((-1.6, -12, 1.65), (2.5, 0, 4.2), 30),
               "grey": ((-1.6, -12, 1.65), (2.5, 0, 4.2), 30),
               "near": ((.25, -3, 1.65), (2.25, 0, 1.6), 21),
               "above": ((13, -12, 15), (2.5, 3, 3.8), 34)}
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 87
    previous = None
    for view in views:
        if view == "grey":
            P.grey(sc)
        sky = "dusk" if view == "dusk" else "day"
        if sky != previous:
            P.sky(sc, sky)
            if row:
                # The default sky brings a gravel pad that covers the road.
                sc.fresing.floor = "NONE"
                sc.fresing.env_look = "PLAIN"
            previous = sky
        P.camera(sc, *cameras[view])
        sc.fresing.exposure = 1.6 if view == "dusk" else .6
        P.render(sc, str(out / f"{style}_{view}.jpg"))


if __name__ == "__main__":
    for style in sys.argv[1:] or HOUSES:
        pictures(style, ("house", "near", "above", "grey"), HERE,
                 **({} if style == "gb_byelaw" else {"width": 800, "samples": 5}))
        pictures(style, ("day", "plan", "dusk"), HERE, width=800, samples=5)
