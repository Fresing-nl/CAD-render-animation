"""Study 0599 prototype: the pictures and numbers (Blender as a Python module, Cycles on the processor).
  HBM=<working files> python render_ppe.py <out dir> <what> [--quick]
what: test | rows | hivis | offshore | heads | items | colours | walk | crowd <kind> | pack"""
import json, math, os, resource, sys, time
import bpy, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import figures as F
import ppe
from fresing_render.core import person_rig as R, people as PE

OUT = sys.argv[1]; WHAT = sys.argv[2]; QUICK = "--quick" in sys.argv
os.makedirs(OUT, exist_ok=True)


def stage(samples=64, sun=(50, -35), floor=(0.55, 0.55, 0.53), lens=50):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = 12 if QUICK else samples
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w"); w.use_nodes = True
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.62, 0.72, 1); bg.inputs[1].default_value = 0.9
    sc.world = w
    s = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); s.data.energy = 3.2; s.data.angle = math.radians(3)
    s.rotation_euler = (math.radians(sun[0]), 0, math.radians(sun[1])); sc.collection.objects.link(s)
    bpy.ops.mesh.primitive_plane_add(size=400)
    bpy.context.active_object.data.materials.append(F.simple_mat("floor", floor, 0.8))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); cam.data.lens = lens
    sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam


def aim(cam, eye, target):
    from mathutils import Vector
    d = Vector(target) - Vector(eye)
    cam.location = eye; cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = d.to_track_quat("-Z", "Y")


def render(name, w, h):
    sc = bpy.context.scene
    if QUICK:
        w, h = w // 4, h // 4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = os.path.join(OUT, name)
    t = time.perf_counter(); bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t
    print("RENDER", name, w, h, round(dt, 1), "s", flush=True)
    return dt


def put(ob, x, y=0.0, turn=-12.0):
    ob.location = (x, y, 0.0); ob.rotation_euler.z = math.radians(turn)


NUM = {}


def save_numbers(name):
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(NUM, f, indent=1)


LOOKS = (("today", "Today's person"), ("lowpoly", "Low poly"), ("realistic", "Realistic"))


def rows():
    """The three looks in work clothes + PPE side by side, seen from 2, 6 and 20 m; front and back."""
    for outfit in ("SITE", "HEIGHT"):
        sc, cam = stage(96)
        NUM[outfit] = {}
        for i, (kind, _t) in enumerate(LOOKS):
            t = time.perf_counter()
            ob, arm, fg, info = F.person(f"p{i}", kind, outfit, height=(1.75, 1.75, 1.75)[i])
            put(ob, (i - 1) * 1.0, turn=(-14, 0, 14)[i])
            NUM[outfit][kind] = dict(make_s=round(time.perf_counter() - t, 3), kit_triangles=info["kit_triangles"],
                                     skin_triangles=info["skin_triangles"], per_item=info["per_item"])
        for dist, lens, w, h in ((2.0, 21, 2560, 1700), (6.0, 50, 2560, 1440), (20.0, 50, 2560, 1440)):
            aim(cam, (0.0, -dist, 1.55 if dist < 3 else 1.6), (0.0, 0.0, 1.22 if dist < 3 else 0.95))
            cam.data.lens = lens
            NUM[outfit][f"render_{int(dist)}m_s"] = round(render(f"rows_{outfit.lower()}_{int(dist)}m.png", w, h), 1)
        aim(cam, (0.0, 4.2, 1.6), (0.0, 0.0, 0.95)); cam.data.lens = 40
        render(f"rows_{outfit.lower()}_back.png", 2560, 1440)
    save_numbers("rows.json")


def hivis():
    """A close-up of the hi-vis vest, the hard hat with its chin strap and the glasses – the realistic look, then the
    three looks' chests."""
    sc, cam = stage(128, sun=(55, -25))
    ob, arm, fg, info = F.person("p", "realistic", "SITE")
    put(ob, 0.0, turn=-25)
    cam.data.lens = 70
    aim(cam, (0.25, -1.9, 1.52), (0.0, 0.0, 1.33))
    render("hivis_close.png", 2560, 1920)
    aim(cam, (-1.1, 1.6, 1.6), (0.0, 0.0, 1.3))
    render("hivis_close_back.png", 2560, 1920)
    sc, cam = stage(128, sun=(55, -25))
    for i, (kind, _t) in enumerate(LOOKS):
        ob, arm, fg, info = F.person(f"p{i}", kind, "SITE")
        put(ob, (i - 1) * 0.72, turn=-20)
    cam.data.lens = 60
    aim(cam, (0.2, -3.1, 1.5), (0.0, 0.0, 1.32))
    render("hivis_three.png", 2560, 1300)


def offshore():
    """The offshore set: survival suit, life jacket, harness – the three looks; and the deck outfit, the work-at-height
    outfit and the transfer outfit of the realistic look."""
    sc, cam = stage(96, floor=(0.30, 0.33, 0.36))
    for i, (kind, _t) in enumerate(LOOKS):
        ob, arm, fg, info = F.person(f"p{i}", kind, "TRANSFER")
        put(ob, (i - 1) * 1.0, turn=(-14, 0, 14)[i])
        NUM[kind] = dict(kit_triangles=info["kit_triangles"], skin_triangles=info["skin_triangles"], per_item=info["per_item"])
    cam.data.lens = 40
    aim(cam, (0.0, -4.4, 1.5), (0.0, 0.0, 0.98))
    render("offshore_three.png", 2560, 1700)
    aim(cam, (0.0, 4.4, 1.5), (0.0, 0.0, 0.98))
    render("offshore_three_back.png", 2560, 1700)
    sc, cam = stage(96, floor=(0.30, 0.33, 0.36))
    for i, outfit in enumerate(("OFFSHORE", "HEIGHT", "TRANSFER")):
        ob, arm, fg, info = F.person(f"p{i}", "realistic", outfit, pose=("STANDING", "STANDING", "STANDING")[i])
        put(ob, (i - 1) * 1.0, turn=(-14, 0, 14)[i])
        NUM["realistic_" + outfit] = dict(kit_triangles=info["kit_triangles"], per_item=info["per_item"])
    cam.data.lens = 40
    aim(cam, (0.0, -4.4, 1.5), (0.0, 0.0, 0.98))
    render("offshore_outfits.png", 2560, 1700)
    cam.data.lens = 70
    aim(cam, (1.25, -1.9, 1.5), (1.0, 0.0, 1.28))
    render("offshore_close.png", 2560, 1920)
    save_numbers("offshore.json")


def heads():
    """The face: the scan as it is, 0303's smoothing, stronger smoothing, wrapped onto the bundle's own non-scan
    head, wrapped onto the app's own lofted head - bare, and under a hard hat."""
    routes = ("scan", "smooth", "strong", "generic", "own")
    for tag, items in (("bare", ()), ("hat", ("hat", "glasses"))):
        sc, cam = stage(128, sun=(58, -30))
        for i, face in enumerate(routes):
            ob, arm, fg, info = F.person(f"p{i}", "realistic", "SITE", items=("coverall",) + items, face=face)
            put(ob, (i - 2) * 0.5, turn=-18)
        cam.data.lens = 62
        aim(cam, (0.25, -4.4, 1.66), (0.0, 0.0, 1.6))
        render(f"heads_{tag}.png", 2560, 900)
    sc, cam = stage(128, sun=(58, -30))
    for i, body in enumerate(("male", "female")):
        for j, face in enumerate(("scan", "generic")):
            ob, arm, fg, info = F.person(f"p{i}{j}", "realistic", "SITE", items=("coverall",), face=face, body=body,
                                         height=(1.78, 1.66)[i])
            put(ob, (i * 2 + j - 1.5) * 0.5, turn=-18)
    cam.data.lens = 58
    aim(cam, (0.25, -3.6, 1.62), (0.0, 0.0, 1.56))
    render("heads_generic.png", 2560, 1100)


def items():
    """Every PPE item on its own, on the realistic look (a grey figure, the item in its colour)."""
    sc, cam = stage(96)
    one = ("hat", "chinstrap"), ("glasses",), ("ears",), ("vest",), ("coverall",), ("suit",), ("lifejacket",), ("boots",), ("gloves",), ("harness", "lanyard")
    for i, its in enumerate(one):
        base = () if its[0] in ("coverall", "suit") else ("coverall",)
        ob, arm, fg, info = F.person(f"p{i}", "realistic", "HEIGHT" if "harness" in its else "SITE", items=base + its,
                                     scheme="SITE_YELLOW" if base else None,
                                     colour_over=dict(coverall=(0.42, 0.43, 0.45), trim=(0.36, 0.37, 0.39)) if base else None)
        put(ob, (i - 4.5) * 0.85, turn=-14)
        NUM["+".join(its)] = {k: v for k, v in info["per_item"].items() if k in its}
    cam.data.lens = 47
    aim(cam, (0.0, -11.5, 1.5), (0.0, 0.0, 0.95))
    render("items.png", 2560, 760)
    save_numbers("items.json")


def colours():
    """Colours are a setting: the same site outfit in four company schemes, hard-hat colours changed."""
    sc, cam = stage(96)
    sets = (("SITE_YELLOW", {}), ("VISITOR", {}), ("WORKSHOP_GREEN", {}), ("OFFSHORE", dict(hat=(0.85, 0.1, 0.08))),
            ("SITE_YELLOW", dict(vest=(0.98, 0.45, 0.05), hat=(0.93, 0.93, 0.9), coverall=(0.55, 0.12, 0.1), trim=(0.4, 0.08, 0.07))))
    for i, (scheme, over) in enumerate(sets):
        ob, arm, fg, info = F.person(f"p{i}", ("realistic", "today", "realistic", "lowpoly", "realistic")[i], "SITE", scheme=scheme, colour_over=over,
                                     height=(1.75, 1.68, 1.85, 1.75, 1.7)[i])
        put(ob, (i - 2) * 0.9, turn=-12)
    cam.data.lens = 50
    aim(cam, (0.0, -6.2, 1.5), (0.0, 0.0, 0.95))
    render("colours.png", 2560, 1250)


def test():
    sc, cam = stage(32)
    specs = (("today", "SITE"), ("lowpoly", "SITE"), ("realistic", "SITE"), ("today", "TRANSFER"), ("lowpoly", "TRANSFER"),
             ("realistic", "TRANSFER"), ("realistic", "HEIGHT"), ("realistic", "WORKSHOP"))
    for i, (kind, outfit) in enumerate(specs):
        t = time.perf_counter()
        ob, arm, fg, info = F.person(f"p{i}", kind, outfit)
        put(ob, (i - 3.5) * 0.95)
        print("MADE", kind, outfit, round(time.perf_counter() - t, 2), "s kit", info["kit_triangles"], "skin", info["skin_triangles"], info["per_item"], flush=True)
    aim(cam, (0.0, -9.5, 1.5), (0.0, 0.0, 0.9))
    render("test_front.png", 2400, 900)
    aim(cam, (3.0, 9.0, 1.6), (0.0, 0.0, 0.9))
    render("test_back.png", 2400, 900)


if WHAT == "test":
    test()


def close():
    sc, cam = stage(48)
    for i, (kind, outfit) in enumerate((("today", "SITE"), ("lowpoly", "SITE"), ("realistic", "SITE"), ("realistic", "TRANSFER"), ("realistic", "HEIGHT"))):
        ob, arm, fg, info = F.person(f"p{i}", kind, outfit)
        put(ob, (i - 2) * 0.95)
    aim(cam, (0.3, -5.2, 1.45), (0.0, 0.0, 0.98))
    render("close_front.png", 2400, 1100)
    aim(cam, (1.2, 5.0, 1.5), (0.0, 0.0, 0.98))
    render("close_back.png", 2400, 1100)
    aim(cam, (0.5, -2.3, 1.6), (0.47, 0.0, 1.5))
    render("close_head.png", 1400, 1100)


if WHAT == "close":
    close()

for name in ("rows", "hivis", "offshore", "heads", "items", "colours"):
    if WHAT == name:
        globals()[name]()
