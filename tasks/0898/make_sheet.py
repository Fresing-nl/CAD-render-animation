"""The picture sheet of task 0898a: the numbers of ``core/carried.py`` drawn with Cycles, on plain invented shapes and in plain
colours (the real look is 0898b's).

    ~/venv/bin/python tasks/0898/make_sheet.py <folder> [name ...]      # one PNG per scene; "sheet" = put them together
"""

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]

from fresing_render.core import carried, soil  # noqa: E402

COLOUR = {"Dry sand": (0.62, 0.47, 0.30), "Wet sand": (0.30, 0.21, 0.13), "Gravel": (0.33, 0.32, 0.30), "Clay": (0.36, 0.19, 0.11),
          "Rubble": (0.42, 0.36, 0.32), "Grain": (0.72, 0.50, 0.16), "Snow": (0.85, 0.88, 0.92), "Fresh concrete": (0.36, 0.37, 0.37),
          "Water": (0.10, 0.30, 0.42), "Mud": (0.13, 0.10, 0.075), "Rubbish": (0.25, 0.30, 0.22), "Wood chips": (0.55, 0.36, 0.18),
          "Asphalt": (0.03, 0.03, 0.03)}
BUCKET = [(0.60, 1.05), (0.0, 1.05), (-0.55, 0.80), (-0.65, 0.35), (-0.38, 0.05), (0.65, 0.0)]


def at(x=0.0, y=0.0, z=0.0, pitch=0.0, yaw=0.0, roll=0.0):
    """pitch: its front goes down (deg)."""
    a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
    Y = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    P = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    R = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = Y @ P @ R, (x, y, z)
    return M


def way(keys, k):
    """Between key pictures: (picture, (x, y, z, pitch))."""
    t = [q[0] for q in keys]
    return at(*(float(np.interp(k, t, [q[1][n] for q in keys])) for n in range(4)))


def ground(x, y):
    return 0.03 * np.sin(x * 1.3 + 0.4) * np.cos(y * 1.1) + 0.02 * np.sin(x * 0.5 - y * 0.8)


BED = dict(length=5.4, width=2.3, height=1.15, front=1.45, name="The bed")
STAND = (7.0, 0.0, 1.35)
DIG = [(0, (0.0, 0, 1.6, 20)), (12, (0.0, 0, -0.38, 12)), (48, (3.0, 0, -0.52, -20)), (62, (3.4, 0, 0.5, -70)), (80, (4.0, 0, 3.9, -82)),
       (98, (8.7, 0, 4.3, -82)), (130, (9.0, 0, 4.4, 65)), (146, (9.0, 0, 4.4, 65)), (170, (0.0, 0, 1.6, 20))]
PASS = 170


def job(kind="Wet sand"):
    """An excavator's bucket fills a truck five times; it drives off and tips. Returns (Film, bucket mesh, the pictures' places)."""
    scoop = carried.trough(BUCKET, 1.5, up=None, name="The bucket")
    v, t = scoop.own
    c = 0.05
    live = carried.Ground(soil.Field(kind, base=ground, cell=c), [soil.Tool(v, t, cell=c, name="The bucket")])
    truck = carried.Container(carried.bed(**BED), kind)
    world = carried.World([carried.Container(scoop, kind, digs=(0,)), truck], ground=live)
    path = []
    for n in range(5):
        y = (0.0, 1.2, -1.2, 0.5, -0.6)[n]
        for k in range(PASS):
            f = min(max((k - 62) / 30, 0), 1) * (1 - min(max((k - 148) / 20, 0), 1))    # over the truck: to its middle
            M = way(DIG, k)
            M[1, 3] = y * (1 - f)
            M[0, 3] += (0.9, -1.0, 0.2, -0.4, 0.5)[n] * f
            path.append(carried.Frame([M, at(*STAND)], None, [M]))
    x = 0.0
    for k in range(110):                                                # away, a bend in it, and still again
        x += 0.13 * min(k / 25, 1, (110 - k) / 25)
        path.append(carried.Frame([None, at(STAND[0] + x, 0.0, STAND[2])], None, [None]))
    for k in range(260):
        a = 50 * min(k / 130, 1)
        go = 0.03 * max(0, min(k - 95, 120))
        path.append(carried.Frame([None, at(STAND[0] + x + go, 0, STAND[2], pitch=-a)], [None, [min(k / 45, 1)]], [None]))
    return carried.Film(world, path), scoop


def truck_parts(M, tilt_gate=0.0):
    """A plain truck round a bed that stands at M (its bed's floor at the rear = the hinge)."""
    parts = []
    x, y, z = M[:3, 3]
    base = at(x, y, 0, yaw=0)
    for a, b, c, p in ((7.6, 0.9, 0.25, (3.3, 0, 0.95)), (2.0, 2.3, 2.1, (6.7, 0, 1.1))):
        parts.append((*box(a, b, c, p), base, "frame" if b < 1 else "cab"))
    for wx in (0.6, 1.9, 6.4):
        for s in (-1, 1):
            parts.append((*wheel(0.5, 0.34, (wx, s * 1.0, 0.5)), base, "tyre"))
    v, t = carried.bed(gate=True, **BED).own
    parts.append((v, t, M, "bed"))
    h = BED["height"]                                                   # the tailgate hangs from its top
    g = at(0, 0, h, pitch=tilt_gate) @ at(0, 0, -h)
    parts.append((*box(0.06, 2.3, h, (-0.03, 0, 0)), M @ g, "bed"))
    return parts


def box(a, b, c, p=(0, 0, 0)):
    v = np.array([(x * a / 2, y * b / 2, z * c) for z in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) + p
    f = [(0, 3, 2), (0, 2, 1), (4, 5, 6), (4, 6, 7)]
    for i in range(4):
        j = (i + 1) % 4
        f += [(i, j, 4 + j), (i, 4 + j, 4 + i)]
    return v, np.array(f)


def wheel(r, w, p, n=32):
    a = np.arange(n) * 2 * math.pi / n
    v = np.concatenate([np.stack([r * np.cos(a), np.full(n, s * w / 2), r * np.sin(a)], 1) for s in (-1, 1)]) + p
    f = [q for i in range(n) for q in ((i, (i + 1) % n, n + (i + 1) % n), (i, n + (i + 1) % n, n + i))]
    f += [(0, i + 1, i) for i in range(1, n - 1)] + [(n, n + i, n + i + 1) for i in range(1, n - 1)]
    return v, np.array(f)


FILM = {}


def film(k, eye, look, box_, lens=36):
    if not FILM:
        FILM["f"], FILM["s"] = job()
    f, scoop = FILM["f"], FILM["s"]
    f.work(k)
    p = f.path[k]
    b, truck = f.world.containers
    parts = truck_parts(p.bodies[1], 45 * min(truck.gate[0], 1))
    if p.bodies[0] is not None:
        parts.append((*scoop.own, p.bodies[0], "steel"))
    return dict(world=f.world, parts=parts, eye=eye, look=look, box=box_, lens=lens)


def beds():
    """Eight kinds poured into the same skip."""
    kinds = ["Dry sand", "Clay", "Gravel", "Rubble", "Grain", "Snow", "Fresh concrete", "Water"]
    shape = carried.bed(2.6, 1.7, 0.8, gate=False, name="The skip")
    c = [carried.Container(shape, k) for k in kinds]
    w = carried.World(c, [carried.Source(k, 0.3) for k in kinds])
    M = [at(3.1 * (n % 4), -2.4 * (n // 4), 0.05) for n in range(8)]
    for k in range(230):
        w.step(carried.Frame(M, None, [], [((m[0, 3] + 1.3, m[1, 3], 2.5), 0.4 if k < 180 else 0) for m in M]), 0.04 if k else 0)
    v, t = shape.own
    return dict(world=w, parts=[(v, t, m, "steel") for m in M], eye=(6.2, -9.6, 6.6), look=(5.9, -0.9, 0.4), box=(-2, -6, 14, 5), lens=33)


def half(v, t, M):
    """The far half of a drum or tank: cut open towards the camera."""
    y = np.asarray(v) @ M[1, :3]
    return v, t[y[t].mean(1) > 0.02]


def mixer():
    line = [(0, 0.55), (0.3, 0.85), (1.3, 1.15), (2.5, 1.15), (4.2, 0.55)]
    shape = carried.turned(line, close=(True, False))
    hop = carried.hopper((1.5, 1.5), (0.4, 0.4), 0.6, box=0.35, name="The pump's hopper")
    w = carried.World([carried.Container(shape, "Fresh concrete", m3=6, drum=carried.Drum(per_turn=0.05)),
                       carried.Container(hop, "Fresh concrete")])
    for k in range(130):
        D = at(0, 0, 1.75, pitch=-13) @ at(roll=k * 0.04 * 360 * 0.3)
        w.step(carried.Frame([D, at(4.6, 0, 0.55)]), 0.04 if k else 0)
    v, t = carried.turned(line, close=(True, True)).own
    return dict(world=w, cut=True, parts=[(*half(v, t, D), D, "glass"), (*hop.own, at(4.6, 0, 0.55), "steel")], eye=(7.6, -5.6, 4.0), look=(2.9, 0, 1.6),
                box=(-3, -4, 10, 6), lens=36)


def tank():
    """A tank half full of water in a sharp bend, cut open."""
    line = [(0, 0.7), (0.2, 0.95), (5.2, 0.95), (5.4, 0.7)]
    shape = carried.turned(line)
    w = carried.World([carried.Container(shape, "Water", 0.5)])
    x = v = 0.0
    for k in range(75):
        v += 0.04 * (4.0 if k > 52 else 0)
        x += v * 0.04
        w.step(carried.Frame([at(0, x, 1.6)]), 0.04 if k else 0)
    v, t = shape.own
    return dict(world=w, cut=True, parts=[(*half(v, t, at(0, x, 1.6)), at(0, x, 1.6), "glass")], eye=(9.2, x - 5.2, 4.2), look=(2.7, x, 1.5), box=(-3, -4, 10, 6), lens=40)


SCENES = {
    "1-dig": ("A bucket takes wet sand out of the ground, just what its way cuts", lambda: film(PASS * 4 + 52, (2.0, -8.4, 4.3), (4.6, 0, 0.7), (-3, -5, 15, 5))),
    "2-load": ("It empties into the truck", lambda: film(PASS + 124, (13.8, -8.6, 5.6), (8.6, 0, 1.9), (-3, -5, 17, 5))),
    "3-full": ("Five buckets later", lambda: film(PASS * 5 - 2, (6.4, -5.6, 6.0), (9.4, 0, 1.7), (-3, -5, 17, 5))),
    "4-tip": ("Driven off and tipped: it slides, runs out as a stream", lambda: film(PASS * 5 + 215, (10.5, -8.6, 4.2), (16.6, 0, 1.4), (8, -5, 27, 6))),
    "5-away": ("Nearly empty, creeping forward; what sticks stays in the bed", lambda: film(PASS * 5 + 350, (11.0, -8.0, 5.4), (17.2, 0, 1.0), (8, -5, 27, 6))),
    "6-kinds": ("Dry sand, clay, gravel, rubble - grain, snow, fresh concrete, water: 2.9 m3 each", beds),
    "7-mixer": ("A drum turns back: concrete into a hopper", mixer),
    "8-tank": ("Water in a tank, in a bend", tank),
}


def render(name, out, size=(760, 460), samples=48):
    import bpy
    import mathutils
    d = SCENES[name][1]()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    made = {}

    def material(n, colour, rough=0.9, grain=0.0):
        if n in made:
            return made[n]
        m = made[n] = bpy.data.materials.new(n)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value = rough
        if grain:
            t = nt.nodes.new("ShaderNodeTexNoise")
            t.inputs["Scale"].default_value = 45
            t.inputs["Detail"].default_value = 6
            u = nt.nodes.new("ShaderNodeBump")
            u.inputs["Strength"].default_value = grain
            u.inputs["Distance"].default_value = 0.02
            nt.links.new(t.outputs["Fac"], u.inputs["Height"])
            nt.links.new(u.outputs["Normal"], b.inputs["Normal"])
        return m

    def of(kind):
        wet = {"Water": 0.05, "Fresh concrete": 0.25, "Mud": 0.35}.get(kind)
        return material(kind, COLOUR[kind], wet or 0.95, 0 if wet else 0.4)

    paint = {"steel": ((0.75, 0.28, 0.03), 0.4), "bed": ((0.10, 0.22, 0.42), 0.4), "cab": ((0.75, 0.75, 0.72), 0.4),
             "frame": ((0.05, 0.05, 0.05), 0.6), "tyre": ((0.02, 0.02, 0.02), 0.8), "glass": ((0.75, 0.28, 0.03), 0.4)}

    def add(n, v, faces, mat, smooth=False):
        if not len(faces):
            return
        me = bpy.data.meshes.new(n)
        me.from_pydata(np.asarray(v).tolist(), [], np.asarray(faces).tolist())
        me.materials.append(mat)
        me.shade_smooth() if smooth else me.shade_flat()
        sc.collection.objects.link(bpy.data.objects.new(n, me))

    w = d["world"]
    for v, t, M, look in d["parts"]:
        add(look, np.asarray(v) @ M[:3, :3].T + M[:3, 3], t, material(look, *paint[look]))
    x0, y0, x1, y1 = d["box"]
    fields = [(w.ground.f, w.ground.f.soil.name)] if w.ground else [(h.f, k) for k, h in w.heaps.items()]
    if not w.ground:
        add("Floor", [(-60, -60, -0.002), (60, -60, -0.002), (60, 60, -0.002), (-60, 60, -0.002)], [(0, 1, 2, 3)],
            material("Floor", (0.32, 0.32, 0.31), 0.9))
    for f, kind in fields:
        c = f.cell
        i0, j0, nx, ny = round(x0 / c), round(y0 / c), round((x1 - x0) / c), round((y1 - y0) / c)
        S, _L = f.read(i0, j0, nx, ny)
        X, Y = np.meshgrid((np.arange(nx) + i0 + 0.5) * c, (np.arange(ny) + j0 + 0.5) * c)
        k = np.arange(nx * ny).reshape(ny, nx)
        q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        if not w.ground:
            q = q[(S.reshape(-1)[q] > 0.002).any(1)]
        add("Ground", np.stack([X, Y, S + f.z0], -1).reshape(-1, 3), q, of(kind), True)
    for c in w.containers:
        s = c.surface(closed=d.get("cut", False))
        if s is not None and c.place is not None:
            add(c.name + " holds", s[0] @ c.place[:3, :3].T + c.place[:3, 3], s[1], of(c.kind.name), True)
    base = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
    tri = np.array([(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])
    for s in w.streams():                                               # a ribbon, and grains round it
        n = len(s.at)
        go = np.gradient(s.at, axis=0) if n > 1 else np.zeros((n, 3))
        side = np.cross(go, s.across)
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None]
        run = np.flatnonzero(np.abs(np.diff(s.born)) < 0.06)
        half, thick = s.wide[:, None] / 2 * s.across, np.maximum(s.thick, 0.02)[:, None] / 2 * side
        ring = np.stack([s.at + half + thick, s.at - half + thick, s.at - half - thick, s.at + half - thick], 1)
        f = [[4 * i + a, 4 * i + (a + 1) % 4, 4 * i + 4 + (a + 1) % 4, 4 * i + 4 + a] for i in run for a in range(4)]
        if s.kind.runs:
            add("Stream", ring.reshape(-1, 3), f, of(s.kind.name), True)
            continue
        rng = np.random.default_rng(1)
        m = 9000
        i = rng.integers(0, max(n - 1, 1), m)
        p = s.at[i] + (s.at[np.minimum(i + 1, n - 1)] - s.at[i]) * rng.random((m, 1))
        p = p + s.across[i] * (rng.random((m, 1)) - 0.5) * s.wide[i, None] + rng.normal(0, 1, (m, 3)) * np.maximum(s.thick[i, None], 0.03) * 0.35
        r = 0.008 + 0.03 * rng.random(m) ** 4 + s.kind.lumps * 0.5 * rng.random(m) ** 8
        add("Stream", (base[None] * r[:, None, None] + p[:, None]).reshape(-1, 3), (tri[None] + 6 * np.arange(m)[:, None, None]).reshape(-1, 3),
            of(s.kind.name))
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.data.lens = d["lens"]
    sc.collection.objects.link(cam)
    cam.location = d["eye"]
    cam.rotation_euler = (mathutils.Vector(d["look"]) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.angle = 3.4, 0.02
    sun.rotation_euler = (math.radians(48), 0, math.radians(35))
    sc.collection.objects.link(sun)
    sky = sc.world = bpy.data.worlds.new("World")
    sky.use_nodes = True
    sky.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    sky.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.render.engine = "CYCLES"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = str(Path(out) / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(name, "left over in the books:", w.error(), {k: round(v, 3) for k, v in w.parts().items()},
          [round(c.volume, 2) for c in w.containers])


def sheet(out):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    names = [n for n in SCENES if (Path(out) / f"{n}.png").exists()]
    w, h, bar = 760, 460, 34
    im = Image.new("RGB", (2 * w + 10, (len(names) + 1) // 2 * (h + bar)), "white")
    dr = ImageDraw.Draw(im)
    for k, n in enumerate(names):
        x, y = k % 2 * (w + 10), k // 2 * (h + bar)
        im.paste(Image.open(Path(out) / f"{n}.png").convert("RGB"), (x, y))
        dr.text((x + 8, y + h + 6), SCENES[n][0], fill=(30, 30, 30), font=font)
    im.save(Path(out) / "sheet.jpg", quality=86)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or [*SCENES, "sheet"]:
        sheet(out) if n == "sheet" else render(n, out)
