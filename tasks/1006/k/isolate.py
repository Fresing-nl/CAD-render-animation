"""One-factor tests in the live ground and weather jobs."""
import sys
from pathlib import Path
import bpy
import fresing_render
from fresing_render.blender import queue, tour
from one_piece import combine
from report import delta
from trial import grid, start


def check(folder, mode, stop="soil", count=2000, frames=range(14, 20)):
    bpy.ops.wm.open_mainfile(filepath=tour.set_path(str(folder), "1006k", tour.find(stop).set), load_ui=False)
    sc = bpy.context.scene
    setup = queue._setup_animation(sc, dict(animation=tour.find(stop).animation, quality="draft"), lambda *a: None)
    sc.render.resolution_x, sc.render.resolution_y = 96, 54
    sc.render.threads_mode, sc.render.threads = "FIXED", 4
    sc.cycles.device, sc.cycles.samples = "CPU", 1
    sc.cycles.use_denoising = sc.cycles.use_animated_seed = False
    sc.cycles.seed = 0
    col, parts = grid(sc, count)
    if mode.startswith("blocks"):
        swapped = count >= 25000
        removed = combine(col, parts, swap=swapped)
        assert removed == count
        if swapped:
            col = sc.collection.children["1006k blocks"]
    if mode == "reverse":
        for ob in reversed(parts):
            col.objects.unlink(ob)
            col.objects.link(ob)
    if mode in ("single", "baked"):
        for ob in parts:
            ob.data = ob.data.copy()
            if mode == "baked":
                ob.data.transform(ob.matrix_world)
                ob.location = (0, 0, 0)
    if mode.endswith("_marker"):
        mat = bpy.data.materials.new("Primary ray marker")
        mat.use_nodes = True
        tree = mat.node_tree
        light = tree.nodes.new("ShaderNodeEmission")
        light.inputs[0].default_value = (1, 0, 1, 1)
        tree.links.new(light.outputs[0], tree.nodes.get("Material Output").inputs[0])
        for mesh in {o.data for o in col.objects}:
            mesh.materials.append(mat)
    if mode.endswith("_no_shadow"):
        for ob in col.objects:
            ob.visible_shadow = False
    if mode.endswith("_direct"):
        sc.cycles.max_bounces = 0
    bpy.context.view_layer.update()
    for f in frames:
        queue._render_frame(sc, setup, f, str(folder / f"{stop}-{count}-{mode}-{f}.png"))


def compare(folder, a, b):
    results = [delta(*(folder / f"soil-2000-{mode}-{f}.png" for mode in (a, b))) for f in range(14, 20)]
    print("compare", a, b, results, flush=True)


if __name__ == "__main__":
    start()
    folder = Path(sys.argv[1]).resolve()
    if sys.argv[2:]:
        from PIL import Image
        mode = sys.argv[2]
        check(folder, mode, "weather_step", 25000, [19])
        fn = folder / f"weather_step-25000-{mode}-19.png"
        with Image.open(fn) as img:
            print("point", mode, img.getpixel((61, 33)), flush=True)
        fresing_render.unregister()
        sys.exit(0)
    for mode in ("reverse", "single", "baked", "plain_no_shadow", "blocks_no_shadow", "plain_direct", "blocks_direct"):
        check(folder, mode)
    for a, b in (("plain", "reverse"), ("plain", "single"), ("single", "baked"), ("baked", "blocks"),
                 ("plain_no_shadow", "blocks_no_shadow"), ("plain_direct", "blocks_direct")):
        compare(folder, a, b)
    fresing_render.unregister()
