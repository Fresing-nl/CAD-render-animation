"""Prep 0631: water on the terrain in Blender – a sketch (the later ``blender/maker_water.py``) and its costs. Blender
5.2.3 as a Python module (the venv's bpy), Cycles on the processor, web machine (4 cores, no graphics card). Run from
the repository's root on the prep branch ``prep/0631-water``:

    ~/venv/bin/python tasks/0631_prep/proto_blender.py time          # render times, 960 x 540, 16 samples
    ~/venv/bin/python tasks/0631_prep/proto_blender.py picture       # tasks/0631_prep/img/*.jpg, 1280 x 720

The water is drawn by the SEA's own water material (``surroundings._water_material``) with the body's own rows
(``core/water.spec_of``: the wind sea over its fetch – one sea); a pond / lake / river is one mesh object each at the
water's surface (``core/water.surface_mesh``), its point attribute ``fr_depth``. The wet band: the tiles get a point
attribute ``fr_wb`` (``core/water.bank_height``) and the terrain's material one mix to a dark, glossy wet ground.
Variants: ``opaque`` = the sea shader as it is, tinted lighter where shallow (the sea's opaque look); ``clear`` = the
sea shader mixed into clear water by depth (0646's W3 "see-through by depth", here only on the fresh water).
"""
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy                                    # noqa: E402
import numpy as np                            # noqa: E402

from fresing_render.blender import maker_terrain as MT   # noqa: E402
from fresing_render.blender import surroundings as SU    # noqa: E402
from fresing_render.core import sea as S                 # noqa: E402
from fresing_render.core import terrain as T             # noqa: E402
from fresing_render.core import water as W               # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TAG = "fr_terrain_water"


def scene_base():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    t = MT.make(sc, 160.0, 160.0, 0.5)
    t.hills(amp=2.5, scale=45.0, seed=7, keep_flat=0.0)
    t.dab("lower", 30.0, 55.0, 26.0, 2.2)                           # a hollow for the lake (far)
    lk = W.Lake(seed=(30.0, 55.0), level=float(t.height(30.0, 55.0)) + 1.3)
    t.add_stamp(lk)
    zp = float(t.height(-12.0, 12.0))
    t.add_stamp(W.Pond(outline=((-22, 4), (-6, 2), (-3, 14), (-12, 22), (-24, 16)), level=zp - 0.25, depth=1.4))
    r = W.fit_river(t, ((-75.0, -12.0), (-35.0, -6.0), (5.0, -14.0), (40.0, -4.0), (75.0, -10.0)), width=7.0,
                    depth=1.2, rid="river 1")
    t.add_stamp(r)
    MT.update(sc)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 28.0
    cam.location = (-14.0, -32.0, float(t.height(-14.0, -32.0)) + 7.0)
    cam.rotation_euler = (1.25, 0.0, -0.12)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 2.2
    sun.data.angle = 0.02
    sun.rotation_euler = (0.85, 0.15, 2.4)
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    nt = w.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    bg = nt.nodes["Background"]
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.10
    sc.world = w
    rr = sc.render
    rr.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = False
    rr.resolution_x, rr.resolution_y, rr.resolution_percentage = 960, 540, 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.6
    return sc, t


def _mesh(name, V, F, attrs):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.update()
    for k, v in attrs.items():
        a = me.attributes.new(k, "FLOAT", "POINT")
        a.data.foreach_set("value", v)
    return me


def _shallow(mat, variant):
    """The sea's material with a depth look on top: ``opaque`` lighter / browner where shallow, ``clear`` see-through
    by depth (0646 W3 on fresh water)."""
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    sea = out.inputs["Surface"].links[0].from_socket
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "fr_depth"
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.0
    rng.inputs["From Max"].default_value = 1.2 if variant == "clear" else 0.6
    rng.inputs["To Min"].default_value = 1.0
    rng.inputs["To Max"].default_value = 0.0
    nt.links.new(attr.outputs["Fac"], rng.inputs["Value"])
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Roughness"].default_value = 0.04
    bs.inputs["IOR"].default_value = 1.333
    if variant == "clear":
        bs.inputs["Base Color"].default_value = (0.70, 0.85, 0.75, 1)
        bs.inputs["Transmission Weight"].default_value = 1.0
    else:
        bs.inputs["Base Color"].default_value = (0.11, 0.10, 0.06, 1)
    princ = sea.node
    if "Normal" in princ.inputs and princ.inputs["Normal"].links:
        nt.links.new(princ.inputs["Normal"].links[0].from_socket, bs.inputs["Normal"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rng.outputs["Result"], mix.inputs[0])
    nt.links.new(sea, mix.inputs[1])
    nt.links.new(bs.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def add_water(sc, t, variant="opaque", n_rows=16, bft=3.0):
    t0 = time.perf_counter()
    coll = MT.collection(sc)
    w = W.sync(t)
    made = []
    for b in w.bodies:
        st = t.stamp(b.id)
        spec = W.spec_of(b, st, bft, 30.0, t.step)
        rows = S.sines(spec, n_rows)
        mat = SU._water_material(sc, "WIND", False, False, (bft, 30.0), (), own=rows, spec_key=f"{b.id}-{variant}",
                                 spec=spec)
        mat = mat.copy()
        mat.name = f"FR water {b.id} {variant}"
        _shallow(mat, variant)
        V, F, A = W.surface_mesh(t, b)
        me = _mesh(f"FR water {b.id}", V, F, A)
        me.materials.append(mat)
        ob = bpy.data.objects.new(f"FR water {b.id}", me)
        ob[TAG] = b.id
        ob.hide_select = True
        coll.objects.link(ob)
        made.append(ob)
    sc.cycles.transparent_max_bounces = 16
    return made, time.perf_counter() - t0


def add_wet_band(sc, t, band=W.STILL_BAND, sea_level=None):
    """The tiles' ``fr_wb`` + one mix in the terrain's material: wet (dark, glossy) from under the water up to
    ``band`` above it."""
    t0 = time.perf_counter()
    wb = W.bank_height(t, W.sync(t), sea_level=sea_level)
    for ob in MT.tiles(sc):
        tx, ty = (int(v) for v in ob[MT.TAG])
        win = t.tile_window(tx, ty)
        me = ob.data
        a = me.attributes.get("fr_wb") or me.attributes.new("fr_wb", "FLOAT", "POINT")
        a.data.foreach_set("value", np.ascontiguousarray(wb[win]).ravel())
    mat = bpy.data.materials.get(MT.MAT)
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    dry = out.inputs["Surface"].links[0].from_socket
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "GEOMETRY"
    attr.attribute_name = "fr_wb"
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value = 0.0
    rng.inputs["From Max"].default_value = band
    rng.inputs["To Min"].default_value = 0.6
    rng.inputs["To Max"].default_value = 0.0
    nt.links.new(attr.outputs["Fac"], rng.inputs["Value"])
    wet = nt.nodes.new("ShaderNodeBsdfPrincipled")
    wet.inputs["Base Color"].default_value = (0.045, 0.035, 0.022, 1)
    wet.inputs["Roughness"].default_value = 0.35
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(rng.outputs["Result"], mix.inputs[0])
    nt.links.new(dry, mix.inputs[1])
    nt.links.new(wet.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return time.perf_counter() - t0


def render(sc, path=None):
    a = time.perf_counter()
    if path:
        sc.render.filepath = path
        sc.render.image_settings.file_format = "JPEG"
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render()
    return time.perf_counter() - a


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "time"
    res = {}
    if mode == "time":
        for variant in ("none", "opaque", "opaque+band", "clear+band", "opaque64"):
            sc, t = scene_base()
            if variant != "none":
                made, res[f"{variant}_build_s"] = add_water(sc, t, "clear" if "clear" in variant else "opaque",
                                                            n_rows=64 if "64" in variant else 16)
                if "band" in variant:
                    res[f"{variant}_band_s"] = round(add_wet_band(sc, t), 3)
            render(sc)                                   # warm up (kernels, BVH)
            res[f"{variant}_render_s"] = round(min(render(sc), render(sc)), 2)
            print(variant, res[f"{variant}_render_s"], flush=True)
        base = res["none_render_s"]
        res["ratios"] = {k[:-9]: round(v / base, 3) for k, v in res.items() if k.endswith("_render_s")}
        os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
        with open(os.path.join(HERE, "data", "render_times.json"), "w") as f:
            json.dump(res, f, indent=1)
        print(json.dumps(res, indent=1))
    else:
        os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
        for variant in ("none", "opaque", "clear"):
            sc, t = scene_base()
            sc.render.resolution_x, sc.render.resolution_y = 1280, 720
            sc.cycles.samples = 48
            sc.cycles.use_denoising = True
            if variant != "none":
                add_water(sc, t, variant)
                add_wet_band(sc, t)
            s = render(sc, os.path.join(HERE, "img", f"water_{variant}.jpg"))
            print(variant, round(s, 1), flush=True)


main()
