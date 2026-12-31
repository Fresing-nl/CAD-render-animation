"""Task 0904h: the pictures of the owner's page, with Blender as a Python module, no graphics card. The same turnout, the same crossing and
the same cameras in every part of the world.

    ~/venv/bin/python pictures.py <out folder> <name> [<name> …] [--quick]          (names: ``list(SHOTS)``; "NL" = all of a region's)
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
from fresing_render.blender import rails  # noqa: E402
from fresing_render.core import rail_make as M  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_regions as RG  # noqa: E402
from fresing_render.core import rail_types as RT  # noqa: E402

T = N.Track
HERE = list(RG.REGIONS)


def off(c, use="side", row="1:9", at=70.0, x=80.0, y=12.0, kind=""):
    return N.Net(c, (T("a", ((-40, 0), (100, 0)), use=use, type=kind), T("b", ((x, y),), start="w1", use=use, type=kind)), (N.Points("w1", row, "a", at),))


def crossed(c, use="side", row="diamond 1:9"):
    """Two tracks that cross at 1 : 9."""
    from dataclasses import replace
    n = R.crossed(row)
    return replace(n, country=c, tracks=tuple(replace(t, use=use, type="") for t in n.tracks))


# camera, looks at, lens: 2 m from the blades and what moves them; 15 m off, the whole turnout
NEAR, WIDE = ((29.35, -0.95, 1.75), (31.95, 0.95, -0.25), 26), ((21.5, -9.5, 6.6), (36.5, 0.9, -1.6), 32)
XNEAR, XWIDE = ((-2.35, -1.55, 1.30), (0.35, 0.05, -0.25), 28), ((-12.5, -8.8, 6.4), (0.3, 0.1, -1.3), 32)
MACH = dict(w1=dict(drive="machine", side=1))
HAND = dict(w1=dict(drive="hand", side=1))
OLD = {"NL": "nl_yard_timber", "DE": "", "FR": "", "GB": "", "SE": "", "US": "", "JP": "", "XD": "", "XH": ""}
SHOTS = {}
for q in HERE:
    SHOTS[f"near_{q}"] = (lambda q=q: off(q), MACH, *NEAR)
    SHOTS[f"wide_{q}"] = (lambda q=q: off(q), MACH, *WIDE)
    SHOTS[f"xnear_{q}"] = (lambda q=q: crossed(q), {}, *XNEAR)
    SHOTS[f"xwide_{q}"] = (lambda q=q: crossed(q), {}, *XWIDE)
    SHOTS[f"hand_{q}"] = (lambda q=q: off(q, "yard", kind=OLD[q]), HAND, (28.7, -0.7, 1.95), (31.4, 1.95, 0.38), 27)
    SHOTS[f"heat_{q}"] = (lambda q=q: off(q), MACH, (32.5, 6.5, 2.1), (27.9, 1.6, -0.2), 26)
for q in ("NL", "US"):
    SHOTS[f"grey_{q}"] = (lambda q=q: off(q), MACH, *NEAR)
# what the second AI asked for on 0904d's page: four from straight above at one scale, a square crossing and a tram's from close by, stops from behind


def pair(how):
    n = N.Net("NL", (T("a", ((-40, 0), (140, 0)), use="side"), T("b", beside=("a", 4.0))))
    return (M.scissors if how == "scissors" else M.crossover)(n, "a", "b", 70.0)[0]


UP = ((0, 0, 30), (0, 0, 0), 30, 50.0)
UPX = ((49, 2, 30), (49, 2, 0), 30, 50.0)
SHOTS.update({
    "up_crossover": (lambda: pair("crossover"), {}, *UPX), "up_scissors": (lambda: pair("scissors"), {}, *UPX),
    "up_single": (lambda: R.crossed("single slip 1:9"), {}, *UP), "up_double": (lambda: R.crossed("double slip 1:9"), {}, *UP),
    "square": (lambda: R.crossed("diamond", ratio=1.2), {}, (-1.9, -1.9, 1.25), (0.1, 0.1, -0.15), 30),
    "lever": (lambda: off("NL", "yard", kind="nl_yard_timber"), HAND, (33.9, -0.75, 1.55), (31.1, 1.55, -0.1), 26),
    "blade": (lambda: off("NL"), MACH, (30.75, -0.05, 0.62), (31.75, 0.72, -0.07), 28)})
for q, k in (("NL", "tram_street"), ("US", "us_street"), ("JP", "jp_street")):
    SHOTS[f"tram_{q}"] = (lambda q=q, k=k: off(q, "tram", "tram 25", 70.0, 50, 14, k), {}, (31.6, -1.5, 1.45), (35.4, 0.75, -0.1), 28)
for q in ("rails", "timber", "frame", "block"):
    SHOTS[f"behind_{q}"] = (lambda: N.Net("NL", (T("a", ((-40, 0), (40, 0)), use="yard"),), (N.Points("e", "buffer", "a"),)), dict(e=dict(stop=q)),
                            (44.6, -3.4, 2.0), (39.4, 0.1, 0.1), 32)


def scene(net, stands, sun=210.0):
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
    # the sun behind the camera: light on the side of the blades one looks at (second AI, 0992m)
    sky.sun_elevation, sky.sun_rotation, sky.sun_intensity = math.radians(38), math.radians(sun), 0.45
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
    net, stands, at, to, lens, *more = SHOTS[name]
    s = scene(net(), stands, 330.0 if name == "lever" else 210.0)
    aim(s, at, to, lens)
    if more:                                               # from straight above: a map's view, so many metres wide
        s.camera.data.type, s.camera.data.ortho_scale = "ORTHO", more[0]
        s.camera.rotation_euler = (0, 0, 0)
    if name.startswith("grey"):
        m = bpy.data.materials.new("grey")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.16, .16, .16, 1)
        s.view_layers[0].material_override = m
    render(s, f"{out}/{name}.jpg", (560, 350) if quick else (960, 600), 8 if quick else 14)


if __name__ == "__main__":
    out, *names = [a for a in sys.argv[1:] if not a.startswith("--")]
    os.makedirs(out, exist_ok=True)
    names = [k for n in names for k in ([n] if n in SHOTS else [s for s in SHOTS if s.endswith("_" + n) or s.startswith(n + "_")])]
    for name in names:
        t = time.time()
        try:
            still(out, name, "--quick" in sys.argv)
            print("PICTURE", name, round(time.time() - t, 1), "s", flush=True)
        except Exception as err:  # noqa: BLE001 - the others are still made
            import traceback
            traceback.print_exc()
            print("FAILED", name, err, flush=True)
