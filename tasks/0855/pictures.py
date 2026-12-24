"""Task 0855a: before / after pictures. "before" = exactly what an older project has (AgX, Soft studio, Exposure 0).

    ~/venv/bin/python tasks/0855/pictures.py <crane|mill|ship|hall|paints> <before|after> <out.png> [WxH] [samples]
        [--ship <demo_vessel.step>] [--night]
"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, REPO)
import bpy                                                     # noqa: E402
import addon_utils                                             # noqa: E402
import fresing_render                                          # noqa: E402

DATA = os.path.join(REPO, "fresing_render", "data")
PAINTS = (("CAD yellow", "#F9A800"), ("RAL 3020 traffic red", "#C1121C"), ("RAL 3001 signal red", "#8F1E24"),
          ("RAL 5015 sky blue", "#007CB0"), ("RAL 6018 yellow green", "#48A43F"), ("RAL 9016 white", "#F1F0EA"),
          ("RAL 7035 light grey", "#C5C7C4"), ("RAL 9005 black", "#0E0E10"))


def paints(scene):
    """Eight painted blocks and four lamps on a row in front of them, in the studio."""
    from fresing_render.blender import cameras
    from mathutils import Matrix, Vector
    for i, (name, hexa) in enumerate(PAINTS):
        bpy.ops.mesh.primitive_cube_add(size=0.2, location=((i % 4) * 0.3 - 0.45, (i // 4) * 0.45, 0.1))
        ob = bpy.context.object
        rgb = [int(hexa[k:k + 2], 16) / 255 for k in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        m = bpy.data.materials.new(name)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*lin, 1.0)
        b.inputs["Roughness"].default_value = 0.35
        ob.data.materials.append(m)
        ob.data.materials[0].use_fake_user = True
    for i, (col, st) in enumerate((((1.0, 0.02, 0.01), 8.0), ((0.02, 1.0, 0.05), 8.0), ((1.0, 0.45, 0.0), 8.0), ((1.0, 0.95, 0.85), 20.0))):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, segments=48, ring_count=24, location=(i * 0.3 - 0.45, -0.28, 0.04))
        ob = bpy.context.object
        bpy.ops.object.shade_smooth()
        m = bpy.data.materials.new(f"lamp {i}")
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1.0)
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = st
        ob.data.materials.append(m)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    cam.data.lens = 60
    eye = Vector((0.9, -2.2, 1.5))
    cam.matrix_world = Matrix.Translation(eye) @ (Vector((0, 0.05, 0.05)) - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    scene.camera = cam


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what"); ap.add_argument("when"); ap.add_argument("out")
    ap.add_argument("size", nargs="?", default="640x360"); ap.add_argument("samples", nargs="?", type=int, default=32)
    ap.add_argument("--ship"); ap.add_argument("--night", action="store_true"); ap.add_argument("--kind")
    ap.add_argument("--exposures", default="", help="0,-0.5,-1: the same render again at these exposures")
    a = ap.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import render, view_colours, world
    scene = bpy.context.scene
    s = scene.fresing
    assert s.true_colours and s.lighting == "PRODUCT"
    if a.when == "before":
        for k in ("true_colours", "exposure_auto", "lighting", "exposure"):
            s.property_unset(k)
        assert s.lighting == "STUDIO" and not view_colours.manages(s)
    model = {"crane": "test_crane_a.step", "mill": "test_mill.step", "hall": "test_mill_cabinet.step", "ship": a.ship}.get(a.what)
    if model:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, model), quality="normal") == {"FINISHED"}
    else:
        paints(scene)
    kind = a.kind or {"ship": "SEA", "hall": "FACTORY"}.get(a.what, "")
    if kind:
        s.background = kind
    if a.night:
        s.weather.enabled = True
        s.weather.hour = 22.5
    world.apply(scene, s)
    w, h = (int(v) for v in a.size.split("x"))
    s.out_format, s.out_custom_w, s.out_custom_h = "custom", w, h
    s.use_gpu = False
    q = render.QUALITY["final"]
    render.QUALITY["final"] = (min(q[0], a.samples), q[1], q[2])
    res = render.render_still(scene, s, "final", filepath=os.path.abspath(a.out), watermark=False)
    v = scene.view_settings
    if a.exposures:
        im = bpy.data.images["Render Result"]
        scene.render.image_settings.file_format = "PNG"
        for e in a.exposures.split(","):
            v.exposure = float(e)
            im.save_render(os.path.abspath(a.out)[:-4] + f"_{e}.png", scene=scene)
    print("RESULT", a.what, a.when, res["seconds"], s.background, s.lighting, v.view_transform, round(v.exposure, 2), scene.camera.name, flush=True)


main()
