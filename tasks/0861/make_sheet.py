"""The picture sheet of task 0861a: the live ground's numbers drawn with Cycles (plain colours: the real look is 0861c).

    ~/venv/bin/python tasks/0861/make_sheet.py <folder> [name …]      # one PNG per scene, then sheet.jpg
"""

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

from fresing_render.core import soil  # noqa: E402
from tests.test_soil import at, box, drive, share, skid, wheel  # noqa: E402

COLOUR = {"Dry sand": (0.62, 0.47, 0.30), "Wet sand": (0.30, 0.21, 0.13), "Gravel": (0.33, 0.32, 0.30),
          "Clay": (0.36, 0.19, 0.11), "Mud": (0.13, 0.10, 0.075)}


def ground(x, y):
    return 0.03 * np.sin(x * 1.3 + 0.4) * np.cos(y * 1.1) + 0.02 * np.sin(x * 0.5 - y * 0.8)


def trencher(kind):
    f = soil.Field(kind, base=ground)
    shapes = [(*share(), False), (*skid(-1), True), (*skid(1), True)]
    s = soil.Sim(f, [soil.Tool(v, t, press=p) for v, t, p in shapes])
    drive(s, 135, down=15)
    return dict(sim=s, shapes=shapes, box=(-1.6, -2.4, 6.4, 2.4), eye=(6.9, -4.3, 3.1), look=(2.5, 0.1, -0.1))


def big():
    v, t = share(k=4)
    c = soil.cell_for([(v, False)])
    s = soil.Sim(soil.Field("Dry sand", base=ground, cell=c), [soil.Tool(v, t, cell=c)])
    drive(s, 160, step=0.08, down=20)
    return dict(sim=s, shapes=[(v, t, False)], box=(-6, -9, 20, 9), eye=(24, -15, 11), look=(8.5, 0, -0.5), post=(9, -5))


def blade():
    v, t = box(0.2, 5.0, 1.6, (0, 0, -0.35))
    s = soil.Sim(soil.Field("Wet sand", base=ground, cell=0.05), [soil.Tool(v, t, cell=0.05)])
    drive(s, 130, step=0.04, down=10)
    return dict(sim=s, shapes=[(v, t, False)], box=(-3, -5, 9, 5), eye=(12, -8, 5.5), look=(3.6, 0, 0), post=(6.5, -3.4))


def curve():
    shapes = [(*share(), False)]
    s = soil.Sim(soil.Field("Dry sand", base=ground), [soil.Tool(v, t, press=p) for v, t, p in shapes])
    x, y = np.arange(0, 7.5, 0.03), 0
    y = 1.3 * np.sin(x * 0.95)
    for i in range(len(x)):
        s.step([at(x[i], y[i], yaw=math.atan(1.3 * 0.95 * math.cos(x[i] * 0.95)))], 0.04)
    return dict(sim=s, shapes=shapes, box=(-1.6, -3, 9, 3), eye=(9.6, -5.2, 4.6), look=(3.8, 0, -0.2))


def suction():
    v, t = wheel(r=0.2, w=2.6)
    v = v[:, [0, 2, 1]] + np.array((0, 0, 0.4))                         # a pipe that stands
    s = soil.Sim(soil.Field("Dry sand", base=ground), [soil.Tool(v, t, takes=1.0)])
    for i in range(170):
        s.step([at(max(0, i - 60) * 0.02)], 0.04)
    return dict(sim=s, shapes=[(v, t, False)], box=(-2.4, -2.4, 4.6, 2.4), eye=(5.4, -4.0, 3.2), look=(1.0, 0, -0.3))


def falls():
    """Three grounds in one picture: stays open, half, falls in again."""
    out = []
    for k, p in enumerate((0.0, 0.5, 1.0)):
        s = soil.Sim(soil.Field("Wet sand", base=ground, falls=p, falls_time=5.0), [soil.Tool(*share())])
        drive(s, 110, after=160)
        out.append((s, 3.4 * k))
    return dict(sims=out, sim=out[0][0], shapes=[], box=(-1.4, -1.65, 4.4, 1.65), eye=(9.6, -1.0, 6.2), look=(1.4, 3.3, -0.5))


SCENES = {
    "1-dry-sand": ("Dry sand: a trench share with two skids", lambda: trencher("Dry sand")),
    "2-wet-sand": ("Wet sand: the walls stand a little, then break", lambda: trencher("Wet sand")),
    "3-gravel": ("Gravel", lambda: trencher("Gravel")),
    "4-clay": ("Clay: steep heaps, lumps", lambda: trencher("Clay")),
    "5-mud": ("Mud: runs flat behind the tool", lambda: trencher("Mud")),
    "6-big": ("A share 3.6 m long, 3.2 m deep (post: 1.8 m)", big),
    "7-blade": ("A blade 5 m wide (post: 1.8 m)", blade),
    "8-curve": ("Round curves, no end to the trench", curve),
    "9-suction": ("Takes the soil away: a suction pipe", suction),
    "10-falls": ("Falls in again: 0 %, 50 %, 100 %", falls),
}


def render(name, out, size=(760, 460), samples=40):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    d = SCENES[name][1]()

    def material(n, colour, rough, bump=0.0):
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value = rough
        if bump:                                                        # grain, and loose soil a little lighter
            a = nt.nodes.new("ShaderNodeAttribute")
            a.attribute_name = "loose"
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs["A"].default_value = (*(q * 0.8 for q in colour), 1)
            mix.inputs["B"].default_value = (*(min(q * 1.12, 1) for q in colour), 1)
            nt.links.new(a.outputs["Fac"], mix.inputs["Factor"])
            nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
            t = nt.nodes.new("ShaderNodeTexNoise")
            t.inputs["Scale"].default_value = 60
            t.inputs["Detail"].default_value = 6
            u = nt.nodes.new("ShaderNodeBump")
            u.inputs["Strength"].default_value = bump
            u.inputs["Distance"].default_value = 0.02
            nt.links.new(t.outputs["Fac"], u.inputs["Height"])
            nt.links.new(u.outputs["Normal"], b.inputs["Normal"])
        return m

    def add(n, v, faces, mat, smooth=False):
        me = bpy.data.meshes.new(n)
        me.from_pydata(np.asarray(v).tolist(), [], np.asarray(faces).tolist())
        me.materials.append(mat)
        me.shade_smooth() if smooth else me.shade_flat()
        ob = bpy.data.objects.new(n, me)
        sc.collection.objects.link(ob)
        return ob

    f = d["sim"].f
    earth = material("Soil", COLOUR[f.soil.name], 0.45 if f.soil.name == "Mud" else 0.95, 0.35)
    steel = material("Tool", (0.75, 0.28, 0.03), 0.4)
    x0, y0, x1, y1 = d["box"]
    for s, dy in d.get("sims", [(d["sim"], 0.0)]):
        c = s.f.cell
        i0, j0, nx, ny = round(x0 / c), round(y0 / c), round((x1 - x0) / c), round((y1 - y0) / c)
        S, L = s.f.read(i0, j0, nx, ny)
        X, Y = np.meshgrid((np.arange(nx) + i0 + 0.5) * c, (np.arange(ny) + j0 + 0.5) * c)
        walls = s.f.walls(i0, j0, nx, ny)                               # (task 0869a: a slot's walls)
        if walls:
            X, Y = X + walls[0], Y + walls[1]
        k = np.arange(nx * ny).reshape(ny, nx)
        q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        ob = add("Ground", np.stack([X, Y + dy, S], -1).reshape(-1, 3), q, earth, True)
        a = ob.data.attributes.new("loose", "FLOAT", "POINT")
        a.data.foreach_set("value", np.clip(L / 0.05, 0, 1).astype(np.float32).ravel())
    if d["shapes"]:
        for n, ((v, t, _p), tool) in enumerate(zip(d["shapes"], d["sim"].tools)):
            M = tool.last
            add(f"Tool {n}", np.asarray(v) @ M[:3, :3].T + M[:3, 3], t, steel)
        c = d["sim"].crumbs()
        c = c[c[:, 3] > 0.001]
        base = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
        tri = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
        if len(c):
            v = (base[None] * c[:, None, 3:] + c[:, None, :3]).reshape(-1, 3)
            ob = add("Crumbs", v, (tri[None] + 6 * np.arange(len(c))[:, None, None]).reshape(-1, 3), earth)
            ob.data.attributes.new("loose", "FLOAT", "POINT").data.foreach_set("value", np.ones(len(v), np.float32))
    if "post" in d:
        v, t = box(0.12, 0.12, 1.8, (*d["post"], float(f.at([d["post"][0]], [d["post"][1]])[0])))
        add("Post", v, t, material("Post", (0.8, 0.8, 0.8), 0.6))
    import mathutils
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = 42
    sc.collection.objects.link(cam)
    cam.location = d["eye"]
    cam.rotation_euler = (mathutils.Vector(d["look"]) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.6, 0.02
    sun.rotation_euler = (math.radians(52), 0, math.radians(200))
    sc.collection.objects.link(sun)
    w = sc.world = bpy.data.worlds.new("World")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = str(Path(out) / f"{name}.png")
    bpy.ops.render.render(write_still=True)


def sheet(out):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 19)
    names = [n for n in SCENES if (Path(out) / f"{n}.png").exists()]
    w, h, bar = 760, 460, 34
    im = Image.new("RGB", (2 * w + 10, (len(names) + 1) // 2 * (h + bar)), "white")
    dr = ImageDraw.Draw(im)
    for k, n in enumerate(names):
        x, y = k % 2 * (w + 10), k // 2 * (h + bar)
        im.paste(Image.open(Path(out) / f"{n}.png").convert("RGB"), (x, y))
        dr.text((x + 8, y + h + 5), SCENES[n][0], fill=(30, 30, 30), font=font)
    im.save(Path(out) / "sheet.jpg", quality=86)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or SCENES:
        if n != "sheet":
            render(n, out)
    sheet(out)
