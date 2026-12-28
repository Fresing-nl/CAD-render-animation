"""Task 0904d: the pictures and the clip of the owner's page, with Blender as a Python module, no graphics card.

    ~/venv/bin/python pictures.py <out folder> <name> [<name> …] [--quick]          (names: ``SHOTS``; ``clip_a:0:25``, ``clip_b:0:31`` = the clips' pictures, then ``film``)
"""

import math
import os
import sys
import time
import warnings
from pathlib import Path

warnings.simplefilter("ignore")
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import bpy  # noqa: E402
import rail_nets as R  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import rail_points as RP  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402

T = N.Track
YARD = "nl_yard_timber"


def off(row, x=80.0, y=12.0, use="side", kind="nl_main", at=30.0):
    return N.Net("NL", (T("a", ((-40, 0), (100, 0)), use=use, type=kind), T("b", ((x, y),), start="w1", use=use, type=kind)),
                 (N.Points("w1", row, "a", at + 40.0),))


def one(kind=YARD, use="yard", points=(), long=40.0):
    return N.Net("NL", (T("a", ((0, 0), (long, 0)), use=use, type=kind),), points)


def scissors():
    return M.scissors(N.Net("NL", (T("a", ((-40, 0), (140, 0)), use="side"), T("b", beside=("a", 4.0)))), "a", "b", 70.0)[0]


def crossover():
    got = M.crossover(N.Net("NL", (T("a", ((-40, 0), (140, 0)), use="side"), T("b", beside=("a", 4.0)))), "a", "b", 70.0)
    return got[0] if isinstance(got, tuple) else got


def three(kind=YARD, use="yard"):
    k = dict(use=use, type=kind)
    return N.Net("NL", (T("a", ((-40, 0), (60, 0)), **k), T("b", ((50, 9),), start="w1:left", **k), T("c", ((50, -9),), start="w1:right", **k)),
                 (N.Points("w1", "three-way", "a", 40.0),))


def wye():
    return N.Net("NL", (T("a", ((-40, 0), (0, 0)), use="side"), T("b", ((60, 10),), start="w1:left"), T("c", ((60, -10),), start="w1:right")),
                 (N.Points("w1", "wye 1:9", "a"),))


def gauntlet(d=0.35):
    a = T("a", ((-70, 0), (70, 0)), use="side", type="nl_main", cants=())
    b = T("b", ((-70, -3.6), (-48, -3.6), (-12, -d), (12, -d), (48, -3.6), (70, -3.6)), use="side", type="nl_main", speed=40.0)
    return N.Net("NL", (a, b), (N.Points("g", "gauntlet", "a", 0.0, other="b"),))


def fast():
    return N.Net("NL", (T("a", ((-75, 0), (75, 0)), use="side"), T("b", ((75, 3.4),), start="w1", use="side")), (N.Points("w1", "NL 1:34.7", "a", 5.0),))


def stop(which):
    back = 1.7 if which == "frame" else 0.0                # (the long one)
    return lambda: one(points=(N.Points("e", "buffer", "a"),)), dict(e=dict(stop=which)), (35.2 - back, -4.6, 2.2), (40.0 - back, .1, .1), 32


EXP = lambda: N.Net("NL", (T("a", ((-60, 0), (60, 0)), use="side", type="nl_main"),), (N.Points("e", "expansion", "a", 57.0),))  # noqa: E731
MACH = dict(w1=dict(drive="machine"))
# name: (net, what stands there, camera, looks at, lens[, set])
SHOTS = {
    "scissors_eye": (scissors, {}, (24, -1.2, 2.3), (41, 1.7, -0.6), 28),
    "scissors_frogs": (scissors, {}, (38, -4.5, 3.0), (46, 1.8, -.2), 28),
    "scissors_blades": (scissors, {}, (27.9, -0.45, 1.75), (32.4, 0.1, -0.25), 30),
    "scissors_grey": (scissors, {}, (38, -4.5, 3.0), (46, 1.8, -.2), 28),
    "slip_eye": (lambda: R.crossed("double slip 1:9"), {}, (-19, -1.6, 2.6), (0, -0.1, -0.6), 30),
    "slip_middle": (lambda: R.crossed("double slip 1:9"), {}, (-4, -2.7, 1.7), (2., -.1, -.2), 28),
    "slip_blades": (lambda: R.crossed("double slip 1:9"), {}, (-12.9, -1.6, 1.75), (-8.3, -0.35, -0.25), 30),
    "slip_grey": (lambda: R.crossed("double slip 1:9"), {}, (-4, -2.7, 1.7), (2., -.1, -.2), 28),
    "turnout": (lambda: off("NL 1:9"), {}, (20, -6.5, 9.5), (43, 1.5, -3.0), 30),
    "turnout_hand": (lambda: off("NL 1:9", kind=YARD, use="yard"), dict(w1=dict(drive="hand", lantern=True)), (27.2, 3.9, 1.7), (31.2, .5, .1), 28),
    "turnout_concrete": (lambda: off("NL 1:15", 100, 5.0), MACH, (20, -6.5, 9.5), (46, 1.2, -3.0), 30),
    "fast": (fast, {}, None, None, 34),
    "wye": (wye, dict(w1=dict(heater=True)), (-10, -6.5, 9.5), (13, 0.6, -3.0), 30),
    "three_way": (three, {}, (-8, -6.5, 8.5), (11, 0.2, -3.0), 30),
    "crossover": (crossover, {}, (18, -8, 13), (48, 2.4, -5.0), 30),
    "scissors": (scissors, {}, (20, -8, 13), (47, 2.0, -5.0), 30),
    "crossing": (lambda: R.crossed("diamond 1:9"), {}, (-20, -6, 9.5), (1.5, 0.3, -3.0), 30),
    "crossing_square": (lambda: R.crossed("diamond", ratio=1.2), {}, (-9, -6.5, 6.5), (0, 0.3, -0.8), 30),
    "single_slip": (lambda: R.crossed("single slip 1:9"), {}, (-20, -6, 9.5), (1.5, 0.3, -3.0), 30),
    "double_slip": (lambda: R.crossed("double slip 1:9"), {}, (-20, -6, 9.5), (1.5, 0.3, -3.0), 30),
    "tram": (lambda: off("tram 25", 50, 14, kind="tram_street"), {}, (25, -5.5, 7.5), (37.5, 1.8, -2.0), 28),
    "gauntlet": (gauntlet, {}, (-54, -8.5, 9.5), (-26, -0.8, -3.0), 32),
    "turntable": (lambda: R.table("turntable", 5), {}, (-19, -16, 8), (0, 0, -.5), 28),
    "traverser": (lambda: R.table("traverser", 6), {}, (-20, -9, 8), (0, 4, -.5), 28),
    "derailer": (lambda: one(points=(N.Points("w1", "derailer", "a", 20.0),)), {}, (17.8, -2.6, 1.4), (20, -.2, -.1), 32),
    "expansion": (EXP, {}, (-3.6, -2.6, 1.6), (.2, .1, -.1), 30),
    "buffer": stop("rails"), "stop_timber": stop("timber"), "stop_frame": stop("frame"), "stop_block": stop("block"), "stop_sand": stop("sand"),
    "stop_shoes": stop("shoes"),
}
CLIPS = {"clip_a": ("scissors_blades", (31.4, .12, -.2), 46), "clip_b": ("slip_blades", (-9.4, -.45, -.2), 44)}          # closer: looks at, lens


def scene(net, stands):
    bpy.ops.wm.read_homefile(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    s = bpy.context.scene
    MT.make(s, 260.0, 90.0, 0.5)
    rails.put(s, net)
    for k, v in stands.items():
        rails.set_points(s, k, **v)
    w = s.world = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation, sky.sun_rotation, sky.sun_intensity = math.radians(33), math.radians(215), 0.45
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.12
    c = s.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(c)
    s.render.engine = "CYCLES"
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 88
    return s


def aim(s, at, to, lens):
    c = s.camera
    c.location = at
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens, c.data.clip_end = lens, 2000.0


def render(s, path, res, samples):
    s.render.resolution_x, s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.filepath = os.path.abspath(path)
    rails.ready(s)
    bpy.ops.render.render(write_still=True)


def still(out, name, quick):
    net, stands, at, to, lens = SHOTS[name]
    n = net()
    s = scene(n, stands)
    if at is None:                                         # the point that moves
        f = N.work(n).gear("w1").frogs[0]
        at, to = (f.x - 6, -1.9, 1.7), (f.x - .6, f.y, -.1)
    aim(s, at, to, lens)
    if name.endswith("grey"):
        m = bpy.data.materials.new("grey")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.16, .16, .16, 1)
        s.view_layers[0].material_override = m
    big = "_" in name and name.split("_")[1] in ("eye", "frogs", "blades", "grey", "middle")
    render(s, f"{out}/{name}.jpg", (640, 400) if quick else (1200, 750) if big else (960, 600), 10 if quick else 40 if big else 28)


def clip(out, name, first, last, quick):
    """The way over, frame by frame (the camera stands still; the way back is the same, backwards: ``film``)."""
    shot, to, lens = CLIPS[name]
    net, stands, at, *_ = SHOTS[shot]
    s = scene(net(), stands)
    for k in sorted(RP.objects(s)):                        # over in 1 s; the second machine of a double slip a little later
        d = 6 * k[1] if name == "clip_b" else 0
        RP.key(s, *k, [(d, 0.0), (d + 24, 1.0)])
    s.render.use_persistent_data = True
    aim(s, at, to, lens)
    for f in range(first, last):
        s.frame_set(f)
        render(s, f"{out}/{name}_{f:03d}.jpg", (480, 270) if quick else (960, 540), 8 if quick else 28)


def film(out):
    """Both clips one after the other, 25 pictures a second: ``blades.mp4`` and its first picture."""
    import shutil
    import subprocess
    rows = []
    for name, n in (("clip_a", 25), ("clip_b", 31)):
        rows += [f"{name}_{k:03d}" for k in [0] * 15 + list(range(n)) + [n - 1] * 22 + list(range(n - 1, -1, -1)) + [0] * 8]
    os.makedirs(f"{out}/film", exist_ok=True)
    for k, r in enumerate(rows):
        shutil.copyfile(f"{out}/{r}.jpg", f"{out}/film/{k:04d}.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "25", "-i", f"{out}/film/%04d.jpg", "-c:v", "libx264", "-crf", "20", "-pix_fmt",
                    "yuv420p", "-movflags", "+faststart", f"{out}/blades.mp4"], check=True)
    shutil.copyfile(f"{out}/clip_a_012.jpg", f"{out}/blades.jpg")
    print(len(rows) / 25, "s")


if __name__ == "__main__":
    out, *names = [a for a in sys.argv[1:] if not a.startswith("--")]
    os.makedirs(out, exist_ok=True)
    for name in names:
        t = time.time()
        try:
            if name == "film":
                film(out)
            elif name.startswith("clip"):
                n, a, b = name.split(":")
                clip(out, n, int(a), int(b), "--quick" in sys.argv)
            else:
                still(out, name, "--quick" in sys.argv)
            print("PICTURE", name, round(time.time() - t, 1), "s", flush=True)
        except Exception as err:  # noqa: BLE001 - the others are still made
            import traceback
            traceback.print_exc()
            print("FAILED", name, err, flush=True)
