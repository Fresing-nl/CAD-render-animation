"""1018n · run with bpy in a checkout with 1018c's drawing and 1018n's looks.
python pictures.py OUTPUT both [brick bay shop plaster window stone]
python pictures.py OUTPUT street [nl_thirties it_old_town]
python pictures.py OUTPUT street16 [nl_thirties it_old_town]
python pictures.py OUTPUT direct [nl_thirties it_old_town]
The page uses street16 with the default 6 m cutoff. Add --nearest for only the nearest fronts.
python pictures.py OUTPUT samples
Point PYTHONPATH to the combined checkout when running from its root.
"""
import math
import sys
import time
from pathlib import Path

import bpy
import mathutils

from fresing_render.blender import buildings as B, building_looks as L
from fresing_render.core import building_draw as D, building_gen as G
from tools import building_picture as P

# First the centre of the wider view, then the detail. Distance along the optical axis.
VIEWS = {
    "brick": ("nl_thirties", "row", 24, (3.4, 0, 1.45), (3.25, 0, .79)),
    "bay": ("gb_thirties", "semi", 68, (4.8, -.68, 1.65), (5.75, -.64, 1.23)),
    "shop": ("it_old_town", "shop", 75, (4.45, -.94, 2.67), (3.76, -1.32, 2.64)),
    "plaster": ("it_old_town", "row", 77, (1.42, 0, 1.85), (.86, -.08, 1.35)),
    "window": ("plain", "row", 8, (3.57, 0, 1.58), (3.89, .14, 1.34)),
    "stone": ("it_old_town", "shop", 75, (1.37, 0, 1.48), (.95, 0, 1.28)),
}


def setup(width, samples, indirect=False):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoising_quality = "FAST"
    sc.cycles.denoising_prefilter = "NONE"
    if not indirect:
        sc.cycles.max_bounces = 1
        sc.cycles.diffuse_bounces = 0
    sc.cycles.seed = 83
    sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = True
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.angle = .025
    ob = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(ob)
    ob.rotation_euler = mathutils.Vector((.76, 1, -.64)).to_track_quat("-Z", "Y").to_euler()
    return sc


def shoot(sc, path, sky, eye, aim, lens):
    P.camera(sc, eye, aim, lens)
    bpy.data.lights["Sun"].energy = 3.5 if sky == "sun" else 0
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.44, .61, .87, 1) if sky == "sun" else (.89, .93, .98, 1)
    clear = 1.08 if sc.cycles.diffuse_bounces else .58
    bg.inputs[1].default_value = clear if sky == "sun" else 1.24
    sc.render.filepath = str(path)
    start = time.perf_counter()
    cpu = time.process_time()
    bpy.ops.render.render(write_still=True)
    print(path.name, round(time.perf_counter() - start, 3), "cpu", round(time.process_time() - cpu, 3), flush=True)


def details(folder, mode, names, width=1600, samples=2):
    sc = setup(width, samples)
    P.ground(sc, 6, 2, False)
    for o in sc.objects:
        if o.type == "MESH":
            o.location.y -= 6
        if o.name.startswith("lantern"):
            o.hide_render = True
    # Another real front across the road for the panes to reflect.
    other = G.make("row", 12, style="nl_thirties")
    other.turn, other.at = 180, [6, -11]
    for x in (0, 6, 12):
        other.at[0] = x
        B.add(other, "light", joined=True)
    for name in names:
        style, kind, n, wide, detail = VIEWS[name]
        b = G.make(kind, n, style=style)
        if name == "plaster":
            b.looks.update(wall="render_rough ochre", base="stone_ashlar grey", shutter="paint green")
            b.care = "old"
        obs = B.add(b, "close", joined=True)
        for version in (("before", "after") if mode == "both" else (mode,)):
            if version == "after":
                L.close_mesh(obs[0].data, B.AGE[b.care])
            for distance, aim in [(3, wide), (1, detail)]:
                dx = .23 if name in ("brick", "stone", "bay") else -.26
                dz = .26 if name == "shop" else .05
                eye = mathutils.Vector(aim) + distance * mathutils.Vector((dx, -1, dz)).normalized()
                for sky in ("sun", "cloud"):
                    path = folder / f"{name}-{distance}-{sky}-{version}.jpg"
                    if not path.exists():
                        shoot(sc, path, sky, eye, aim, 36 if distance == 1 else 28)
            if name == "brick" and version == "before" and not (folder / "grey.jpg").exists():
                P.grey(sc)
                shoot(sc, folder / "grey.jpg", "sun", (3, -3, 1.5), wide, 28)
                bpy.context.view_layer.material_override = None
        for ob in obs:
            bpy.data.objects.remove(ob, do_unlink=True)


def street(folder, style, width=1600, samples=4, indirect=True, nearest=False):
    """Time the same 200 at eye level. Swap only the nearest houses' meshes, leave all the rest in place."""
    from fresing_render.core import building as model
    sc = setup(width, samples, indirect)
    if indirect and style == "it_old_town":
        # Sun along the lane reaches the shops, with some light bouncing off the opposite fronts.
        towards = mathutils.Vector((1, .34, -.85))
        sc.collection.objects["Sun"].rotation_euler = towards.to_track_quat("-Z", "Y").to_euler()
        sc.view_settings.exposure = 0.8
    homes, road, pave, soft = P.homes(style, half=550)
    P.ground(sc, road, pave, soft)
    for o in sc.objects:
        if o.name.startswith("lantern"):
            o.hide_render = True
    eye = (-12, 4.2 if soft else 1.0, 1.65)
    aim = (-2, 9.7 if soft else 4.5, 2.45)

    def distance(b):
        return min(math.dist(eye[:2], q) for poly in model.outline(b) for q in poly)

    homes = sorted(homes, key=distance)[:200]
    assert len(homes) == 200
    print(style, "nearest", [round(distance(b), 2) for b in homes[:6]], flush=True)
    # The detail study is at 1 and 3 m. Across a Dutch front garden the whole row
    # is farther away, so keep the nearest frontage in the comparison there too.
    close = max(3.0, distance(homes[0]) + .001) if nearest else 6.0
    near = []
    triangles = 0
    levels = {}
    known = {}
    for b in homes:
        level = B.level_at(distance(b), close)
        triangles += D.draw(b, level).triangles()
        levels[level] = levels.get(level, 0) + 1
        obs = B.add(b, level, joined=level == "close", known=known)
        if level == "close":
            me = obs[0].data
            copy = me.copy()
            L.close_mesh(copy, B.AGE.get(b.care, "lived"))
            near.append((obs[0], me, copy))
    assert near
    print(style, levels, "triangles including placed pieces", triangles, flush=True)
    for sky, order in (("sun", ("before", "after")), ("cloud", ("after", "before"))):
        for version in order:
            for ob, old, new in near:
                ob.data = new if version == "after" else old
            shoot(sc, folder / f"{style}-{sky}-{version}.jpg", sky, eye, aim, 26)


def samples(folder):
    """Three identical material samples. North-facing, with the same seed and UVs at each age."""
    from fresing_render.core.building_pieces.mesh import Mesh, Pack
    sc = setup(1600, 3)
    m = Mesh()
    # Stone ledge, sawn timber and folded sheet fastened to a sample wall, all in metres.
    m.face([(-2, 0, 0), (2, 0, 0), (2, 0, 2), (-2, 0, 2)],
           ("wall", "brick orange"), [(0, 0), (4, 0), (4, 2), (0, 2)], top=2)
    m.box(-.57, .56, -.37, 0, .05, .13, ("sill", "sill_stone grey"))
    m.box(-.37, -.18, -.35, 0, .13, .32, ("beam", "beam natural"))
    m.box(-.155, .04, -.32, 0, .13, .32, ("frame", "frame_timber green"))
    m.box(.065, .25, -.30, 0, .13, .32, ("gutter", "gutter zinc"))
    m.box(.275, .46, -.28, 0, .13, .32, ("frame", "frame_alu silver"))
    sc.collection.objects["Sun"].rotation_euler = mathutils.Vector((-.76, -1, -.64)).to_track_quat("-Z", "Y").to_euler()
    P.slab("paving", -20, 20, -20, 20, .04, P.plain("paving", (.48, .46, .42)))
    for age in ("new", "lived", "old"):
        me = B.mesh("sample", Pack.of(m), .37, age)
        ob = bpy.data.objects.new("sample", me)
        ob.rotation_euler.z = math.pi
        sc.collection.objects.link(ob)
        L.close_mesh(me, age)
        shoot(sc, folder / f"{age}.jpg", "sun", (-.24, 1.24, .52), (0, .3, .26), 32)
        bpy.data.objects.remove(ob, do_unlink=True)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    if sys.argv[2] == "samples":
        samples(folder)
    elif sys.argv[2] in ("street", "street16", "direct"):
        styles = [arg for arg in sys.argv[3:] if arg != "--nearest"]
        for style in styles or ("nl_thirties", "it_old_town"):
            street(folder, style, samples=16 if sys.argv[2] == "street16" else 4,
                   indirect=sys.argv[2] != "direct", nearest="--nearest" in sys.argv[3:])
    else:
        details(folder, sys.argv[2], sys.argv[3:] or VIEWS)
