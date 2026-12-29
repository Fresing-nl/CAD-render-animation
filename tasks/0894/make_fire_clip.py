"""Task 0894d: the clip for the owner's OK – the fire engine opens up, the ladder rises to a roof, the tank engine aims its water cannons, the command vehicle gets ready.

    ~/venv/bin/python tasks/0894/make_fire_clip.py frames <out folder> [part] [of]     (frames as PNG; part 0 … of - 1; CLIP_ONLY=1.0,4.5 = only these seconds)
    ~/venv/bin/python tasks/0894/make_fire_clip.py film <out folder> <clip.mp4>        (the clip goes to the private Fresing-nl/fresing-render-clips, 0894d/)

Every part moves about its own hinge, from the body's own numbers.
"""
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402

what, out = sys.argv[1], sys.argv[2]
FPS = 20
SHOTS = (("engine", 3.8), ("ladder", 6.4), ("tank", 2.6), ("command", 3.8))
LONG = sum(s for _n, s in SHOTS)
ease = lambda t, a, b: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, (t - a) / (b - a))))              # noqa: E731
RAISED, TURNED, OUT = 66.0, 90.0, .80


class Mover:
    """The parts of one vehicle, moved about their hinges from where they were drawn."""

    def __init__(self, B, root, meta):
        self.root, self.doors = root, meta["doors"]
        self.obs = {o[B.PART]: o for o in root.children_recursive if B.PART in o}
        self.at = {n: o.location.copy() for n, o in self.obs.items()}

    def turn(self, node, deg, axis=None):
        ob, how = self.obs[node], self.doors[node]["how"]
        a = axis or ({"z": (0, 0, 1), "x": (1, 0, 0), "y": (0, 1, 0)}[how] if isinstance(how, str) else how)
        ob.rotation_mode, ob.rotation_quaternion = "QUATERNION", Quaternion(Vector(a), math.radians(deg))

    def slide(self, node, share):
        self.obs[node].location = self.at[node] + Vector(self.far(node)) * share

    def far(self, node):
        return self.doors[node]["far"]

    def show(self, on):
        for o in (self.root, *self.root.children_recursive):
            o.hide_render = not on


def look(name, colour, rough=.85, grain=0.0, scale=6.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    p = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*colour, 1), rough
    if grain:
        co, no, mix = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMixRGB")
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 8
        mix.inputs[1].default_value, mix.inputs[2].default_value = (*[c * (1 - grain) for c in colour], 1), (*[min(1, c * (1 + grain)) for c in colour], 1)
        t.links.new(co.outputs["Object"], no.inputs["Vector"])
        t.links.new(no.outputs["Fac"], mix.inputs[0])
        t.links.new(mix.outputs[0], p.inputs["Base Color"])
    return m


def box(name, lo, hi, mat):
    me = bpy.data.meshes.new(name)
    c = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    me.from_pydata(c, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def house(y, z, x0):
    """A block of flats beside the ladder truck: its front at ``y``, its roof's edge at ``z``."""
    wall, glass, white, roof = look("House", (.50, .42, .34), .9, .10, 2.0), look("Window", (.03, .05, .07), .12), look("Frame", (.75, .75, .73), .6), look("Roof", (.16, .16, .17), .9)
    got = [box("House", (x0 - 14, y + .12, 0), (x0 + 14, y + 12, z - .6), wall), box("Roof edge", (x0 - 14.2, y - .05, z - .6), (x0 + 14.2, y + 12.2, z), roof)]
    n = max(2, int((z - 1.2) / 3.0))
    for k in range(n):
        for j in range(9):
            x, h = x0 - 12 + 3.0 * j, .95 + 3.0 * k
            if h + 1.5 > z - .8:
                continue
            got += [box("Window frame", (x - .72, y + .05, h - .08), (x + .72, y + .2, h + 1.48), white), box("Window", (x - .62, y + .03, h), (x - .03, y + .2, h + 1.4), glass),
                    box("Window", (x + .03, y + .03, h), (x + .62, y + .2, h + 1.4), glass)]
    return got


def frames():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    fresing_render.register()
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import page, truck_frame as TF
    from fresing_render.core.vehicles.bodies import fire_ladder as FL
    from fresing_render.core.vehicles.modular import Values
    part, of = (int(q) for q in (sys.argv[3:5] + ["0", "1"][len(sys.argv[3:5]):]))
    os.makedirs(out, exist_ok=True)
    B.FOLDER[0] = os.environ.get("CLIP_SHAPES") or os.path.join(out, "shapes")
    scene = bpy.context.scene
    todo = [int(float(q) * FPS) for q in os.environ["CLIP_ONLY"].split(",")] if os.environ.get("CLIP_ONLY") else list(range(int(LONG * FPS)))
    todo = [f for i, f in enumerate(todo) if i % of == part and not os.path.exists(os.path.join(out, f"{f:04d}.png"))]
    if not todo:
        return
    lay = {}

    def truck(key, body, ready, design="truck_site", axles="4x4", **own):
        sp = V.change(V.new("truck", design=design), body=body)
        r = next(r for r in page.Page(sp).ready() if r.id == ready)
        sp = V.change(sp, axles=axles, cab="day", **{"body_" + k: x for k, x in {**r.choose, **own}.items()})
        sp = V.change(sp, paint=r.paint)
        root = B.add(scene, sp, parts=True)
        B.set_level(root, "NEAR")
        B.set_state(root, "WORKING")
        lay[key] = TF.FRAME.layout(sp)
        return Mover(B, root, B.meta_of(B._library(sp, True)))
    wanted = {name_at(f / FPS)[0] for f in todo}
    cars = {}
    if "engine" in wanted:
        cars["engine"] = [truck("engine", "fire_engine", "german", shutters="open" if k else "shut", lift=float(max(10, k)), back="open" if k else "shut", flaps="down" if k else "up", mast="up", monitor="yes") for k in (0, *range(10, 101, 5))]
    if "ladder" in wanted:
        cars["ladder"] = [truck("ladder", "fire_ladder", "german", "truck_town", "4x2")]
    if "tank" in wanted:
        cars["tank"] = [truck("tank", "fire_tank", "german_day", bumper="yes")]
    if "command" in wanted:
        cars["command"] = [truck("command", "fire_command", "dutch", "truck_town", "4x2", door="open", mast="up", awning=round(.1 * k, 1)) for k in (0, *range(5, 25))]
    for ms in cars.values():
        for m in ms:
            m.show(False)

    flat = None
    if "ladder" in wanted:                                                          # where the cage comes to: the roof's edge stands before it
        la = lay["ladder"]
        v = Values(la.body, {**la.body_values()._got, "pose": "work", "raised": RAISED, "turned": TURNED, "out": 100 * OUT, "bend": 0.0}, "light")
        from fresing_render.core.vehicles import kit
        with kit.at_level("light"):
            mo = la.body.make(v)
        P = np.concatenate([p.V for p in mo.parts if p.node.startswith("cage")])
        flat = house(float(P[:, 1].max()) + .45, float(P[:, 2].min()) + la.frame_z - .15, float(P[:, 0].mean()) + la.body_front)
        g = FL.shape(Values(la.body, dict(la.body_values()._got), "near"))

    def cylinder(raised):
        """Its angle and its length when the ladder is raised so far (as ``fire_ladder.turret`` has it)."""
        a = math.radians(raised)
        foot = (g.p - .72, FL.P + .10 + .20)
        eye = (g.hd - 2.05 * math.cos(a) - .02 * math.sin(a), g.hz + 2.05 * math.sin(a) - .02 * math.cos(a))
        return math.degrees(math.atan2(eye[1] - foot[1], -(eye[0] - foot[0]))), math.dist(foot, eye)

    def pose(name, t):
        for k, ms in cars.items():
            for m in ms:
                m.show(False)
        for o in flat or ():
            o.hide_render = name != "ladder"
        if name == "engine":
            u = ease(t, .4, 2.0)
            k = 0 if u <= .001 else 1 + round(18 * u)
            m = cars["engine"][min(k, 19)]
            down = ease(t, .3, 1.2)
            for n in [n for n in m.obs if n.startswith("flap_")]:
                m.turn(n, (-m.far(n) * (1 - down)) if k else m.far(n) * down)
            up, tip = ease(t, 1.5, 3.3), ease(t, 1.2, 1.7)
            for j in range(1, 5):
                m.slide(f"mast_{j}", up - 1)
            m.turn("mast_head", -90.0 * (1 - tip))
            m.turn("monitor_turn", 65 * ease(t, 2.0, 3.2)), m.turn("monitor_raise", -32 * ease(t, 1.9, 2.8))
        elif name == "ladder":
            m = cars["ladder"][0]
            legs, r, turn_, o_ = ease(t, .2, 1.4), g.lies + (RAISED - g.lies) * ease(t, 1.3, 3.0), TURNED * ease(t, 1.9, 3.9), OUT * ease(t, 3.0, 5.6)
            for n in [n for n in m.obs if n.startswith("leg_")]:
                y = Vector(m.far(n))
                s, d = ease(legs, 0, .7), ease(legs, .55, 1.0)
                m.obs[n].location = m.at[n] + Vector((y.x * s, y.y * s, y.z * d))
            m.turn("turret", turn_)
            m.turn("raise", -(r - g.lies))
            a0, l0 = cylinder(g.lies)
            a1, l1 = cylinder(r)
            for s in (".L", ".R"):
                m.turn("cylinder" + s, -(a1 - a0))
                m.slide("rod" + s, l1 - l0)
            for j in (1, 2, 3):
                m.slide(f"reach_{j}", o_)
            m.turn("cage", r - g.lies, (0, 1, 0))
        elif name == "tank":
            m = cars["tank"][0]
            m.turn("monitor_turn", -20 + 75 * ease(t, .3, 2.2)), m.turn("monitor_raise", -42 * ease(t, .1, 1.5))
            m.turn("bumper_monitor_turn", 38 * ease(t, .5, 1.3) - 70 * ease(t, 1.4, 2.5)), m.turn("bumper_monitor_raise", -28 * ease(t, .4, 1.4))
        else:
            q = ease(t, 1.1, 2.8)
            k = 0 if q < .19 else 1 + round((2.4 * q - .5) / .1)
            m = cars["command"][max(0, min(20, k))]
            m.turn("room_door.R", -m.far("room_door.R") * (1 - ease(t, .1, .9)))
            m.slide("entry_steps.R", ease(t, .6, 1.3) - 1)
            for j in (1, 2, 3, 4):
                m.slide(f"tread_{j}.R", ease(t, 1.2, 1.7) - 1)
            for j in range(1, 5):
                m.slide(f"mast_{j}", ease(t, 1.4, 3.3) - 1)
            m.turn("mast_head", -90.0 * (1 - ease(t, 1.0, 1.6)))
        m.show(True)

    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.use_persistent_data, r.fps = "CYCLES", 1280, 720, int(os.environ.get("CLIP_PERCENT", "75")), False, FPS
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device, scene.cycles.max_bounces = int(os.environ.get("CLIP_SAMPLES", "8")), True, "CPU", 4
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    r.image_settings.file_format = "PNG"
    cam = bpy.data.objects.new("Clip", bpy.data.cameras.new("Clip"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.clip_end = cam, 1000.0
    sun = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 4.6, .02, (1.0, .93, .84)
    scene.collection.objects.link(sun)
    w = bpy.data.worlds.new("Clip sky")
    scene.world, w.use_nodes = w, True
    t = w.node_tree
    co, sep, ramp = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeSeparateXYZ"), t.nodes.new("ShaderNodeValToRGB")
    t.links.new(co.outputs["Generated"], sep.inputs[0]), t.links.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color, ramp.color_ramp.elements[1].position = (.80, .84, .88, 1), (.16, .34, .72, 1), .22
    t.links.new(ramp.outputs[0], next(n for n in t.nodes if n.type == "BACKGROUND").inputs[0])
    box("Ground", (-150, -150, -.4), (150, 150, 0.0), look("Yard", (.17, .17, .175), .85, .16, 1.6))
    V3 = Vector
    for f in todo:
        name, t = name_at(f / FPS)
        long = dict(SHOTS)[name]
        pose(name, t)
        u = t / long
        if name == "engine":
            eye, to, lens = V3((-13.5, 9.5, 3.4)).lerp(V3((-10.5, 14.5, 4.4)), u), V3((-2.9, 0, 1.9)).lerp(V3((-2.9, 0, 3.8)), u), 36 - 6 * u
        elif name == "ladder":
            k = ease(t, 1.6, 5.2)
            eye, to, lens = V3((-12.5, -9.5, 2.6)).lerp(V3((-29.0, -25.0, 5.0)), k), V3((-4.0, 0, 1.6)).lerp(V3((-4.4, 3.0, 11.2)), k), 34 - 8 * k
        elif name == "tank":
            eye, to, lens = V3((8.6, 5.4, 2.3)).lerp(V3((8.0, 7.2, 2.6)), u), V3((-.6, 0, 1.9)), 34
        else:
            eye, to, lens = V3((8.5, -11.0, 2.8)).lerp(V3((6.0, -15.5, 3.8)), u), V3((-2.7, -.6, 1.8)).lerp(V3((-2.9, -.6, 3.9)), u), 34 - 4 * u
        side = -1 if name in ("command",) else 1
        sun.rotation_euler = (V3((.55 if name in ("tank", "command") else -.5, .75 * side * (-1 if name == "ladder" else 1), .72))).to_track_quat("Z", "Y").to_euler()
        cam.location, cam.data.lens = eye, lens
        cam.rotation_euler = (to - eye).to_track_quat("-Z", "Y").to_euler()
        scene.frame_set(f + 1)
        r.filepath = os.path.join(out, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)


def name_at(t):
    for n, s in SHOTS:
        if t < s - 1e-9:
            return n, t
        t -= s
    return SHOTS[-1][0], SHOTS[-1][1]


def film():
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(out, "%04d.png"), "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    sys.argv[3]], check=True)


{"frames": frames, "film": film}[what]()
