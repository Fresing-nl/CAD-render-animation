"""Task 1035e: the pictures of the great bridges, on invented rivers (``tests/bridge_cases.py``).

    ~/venv/bin/python tools/make_bridge_pictures.py <out> <case/view …> [--size 1280x720] [--samples 48] [--grey]

Views: bank, deck, boat, thirty (30 m up), above, near:<x>,<y>,<z>,<x>,<y>,<z>[,<lens>] (eye and aim from the bridge's middle, the road's height 0); "@60" behind it: 60 % open."""

import math
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [REPO, os.path.join(REPO, "tests")]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
import bridge_cases as BC  # noqa: E402


def option(argv, name, usual):
    if name in argv:
        i = argv.index(name)
        v = argv[i + 1]
        del argv[i:i + 2]
        return v
    return usual


def grid(name, f, X, Y, mat):
    n, k = X.shape
    me = bpy.data.meshes.new(name)
    V = np.stack([X, Y, f(X, Y)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k - 1), indexing="ij")
    a = (i * k + j).ravel()
    me.from_pydata(V.tolist(), [], np.stack([a, a + k, a + k + 1, a + 1], 1).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if me.polygons and me.polygons[0].normal.z < 0:
        me.flip_normals()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def looks():
    from fresing_render.blender.rail_looks import _B
    out = []
    for name in ("land", "water"):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes.clear()
        b = _B(m.node_tree, False)
        g = b.new("ShaderNodeNewGeometry")
        p = g.outputs["Position"]
        if name == "land":
            n1, n2, n3, n4 = b.noise(p, 0.05, 6.0, 0.6), b.noise(p, 1.1, 8.0, 0.7), b.noise(p, 14.0, 6.0, 0.75), b.noise(p, 90.0, 3.0, 0.7)
            c = b.col(b.ramp(n1, 0.35, 0.65), (0.060, 0.095, 0.022), (0.120, 0.125, 0.040))
            c = b.col(b.ramp(n2, 0.5, 0.72), c, (0.170, 0.140, 0.070))
            c = b.vec("SCALE", c, scale=b.ramp(n3, 0.25, 0.75, 0.55, 1.35))
            c = b.vec("SCALE", c, scale=b.ramp(n4, 0.25, 0.75, 0.6, 1.3))
            shore = b.ramp(b.math("ADD", b.xyz(p)[2], b.math("MULTIPLY", n2, -1.4)), 0.5, -0.2)
            steep = b.ramp(b.xyz(g.outputs["Normal"])[2], 0.80, 0.68)
            stone = b.col(b.ramp(n3, 0.3, 0.7), (0.07, 0.063, 0.052), (0.21, 0.19, 0.16))
            c = b.col(b.math("MAXIMUM", shore, steep), c, stone)
            b.done(c, 0.95, b.bump(b.math("ADD", b.math("MULTIPLY", n3, 1.0), b.math("MULTIPLY", n4, 0.3)), 0.14, 0.9))
        else:
            s = b.new("ShaderNodeBsdfPrincipled")
            s.inputs["Base Color"].default_value = (0.018, 0.034, 0.034, 1)
            s.inputs["Roughness"].default_value = 0.06
            h = b.math("ADD", b.math("MULTIPLY", b.noise(p, 0.55, 5.0, 0.55), 1.0), b.math("MULTIPLY", b.noise(p, 3.2, 4.0, 0.6), 0.22))
            b.links.new(b.bump(h, 0.55, 0.45), s.inputs["Normal"])
            b.links.new(s.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
        out.append(m)
    return out


def stage(p):
    """Ground and water round the bridge."""
    land, water = looks()
    reach = max(2.2 * p.L, 700.0)
    x = np.unique(np.concatenate([np.linspace(-reach, reach, 120), np.linspace(-0.62 * p.L, 0.62 * p.L, 420)]))
    y = np.sign(np.linspace(-1, 1, 181)) * np.abs(np.linspace(-1, 1, 181)) ** 2.4 * reach
    X, Y = np.meshgrid(x, y, indexing="ij")
    g = p.ground
    half = p.deck.half

    def f(X, Y):
        z = g(X + 0.0002 * Y * np.abs(Y) ** 0.5, Y)
        away = np.clip((np.abs(Y) - 1.6 * half - 6) / 40.0, 0, 1) * np.clip((z - 3.0) / 14.0, 0, 1)
        r = np.sin(X / 31.0 + 0.4) * np.cos(Y / 27.0) + 0.5 * np.sin(X / 11.0 + Y / 17.0) + 2.5 * np.sin(X / 170.0 + 1) * np.sin(Y / 140.0)
        z = z + away * r * min(0.02 * p.L, 2.0)
        end = np.abs(X) - 0.5 * p.L                         # the bank that carries the road on
        zr = p.line[0, 2]
        dam = np.where(end > 0.6, zr - 0.35 - np.maximum(np.abs(Y) - half - 1.0, 0) / 1.7, -1e9)
        return np.maximum(z, dam)
    grid("land", f, X, Y, land)
    q = np.linspace(-reach * 1.6, reach * 1.6, 3)
    U, W = np.meshgrid(q, q, indexing="ij")
    grid("water", lambda a, b: 0 * a + max([o.level for o in p.over] or [0.0]), U, W, water)
    # the road goes on behind the bridge
    from fresing_render.blender import bridge_looks as LK
    from fresing_render.core import bridge_deck as D
    from fresing_render.core import bridge_members as B
    m = B.Mesh(1, 2)

    class W_:
        pass
    w = W_()
    w.p, w.fine, w.lamps = p, 1, []
    w.z = lambda v: np.full(np.shape(v), p.line[0, 2])
    if not p.deck.water:
        for a, b in ((-reach, -0.05), (p.L + 0.05, p.L + reach)):
            D.roadway(w, m, a, b, rails=False)
        d = m.data()
        d["co"] = p.world(d["co"])
        me = bpy.data.meshes.new("road")
        for t in LK.materials():
            me.materials.append(t)
        from fresing_render.blender.bridge_pieces import _fill
        _fill(me, d, np.zeros(3))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("road", me))
    return f


def light(sc, az=222.0, el=38.0):
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    n = w.node_tree
    sky = n.nodes.new("ShaderNodeTexSky")
    sky.sun_elevation, sky.sun_rotation, sky.sun_disc = math.radians(el), math.radians(az), False
    n.links.new(sky.outputs[0], n.nodes["Background"].inputs[0])
    n.nodes["Background"].inputs[1].default_value = 0.11
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = 4.0, 0.01
    a, e = math.radians(az), math.radians(el)
    sun.rotation_euler = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()
    sc.collection.objects.link(sun)


def fits(e, pts, lens, wide=16 / 9):
    """(does it fit in the picture, the aim that centres it) from ``e``."""
    e = np.asarray(e, float)
    aim = pts.mean(0)
    for _ in range(6):
        d = aim - e
        d /= np.linalg.norm(d)
        r = np.cross(d, (0, 0, 1.0))
        r /= np.linalg.norm(r)
        u = np.cross(r, d)
        q = pts - e
        w = np.maximum(q @ d, 0.05)
        x, y = q @ r / w, q @ u / w
        cx, cy = 0.5 * (x.min() + x.max()), 0.5 * (y.min() + y.max())
        aim = e + (d + cx * r + cy * u) * np.linalg.norm(aim - e)
    t = 18.0 / lens
    return bool(np.ptp(x) < 1.72 * t and np.ptp(y) < 1.55 * t / wide and (q @ d).min() > 1.0), aim


def eye(p, view, f):
    """(eye, aim, lens) of a view."""
    L, s = p.L, p.span
    mid = p.mid - 0.5 * L
    zr = float(p.road(p.mid))
    wl = max([o.level for o in p.over] or [0.0])
    first = min([o.a for o in p.over] or [0.0]) - 0.5 * L
    top = zr + {"stayed": float(p.v.get("high", 0)), "truss": float(p.v.get("high", 0)), "suspension": float(p.v.get("sag", 0)) + 6, "lift": 1.6 * float(p.v.get("up", 14)) + 6, "draw": 9.0}.get(p.kind, 4.0)
    if p.kind == "steel_arch" and float(p.v.get("over", p.edits.get("over", 0)) or 0):
        top = zr + float(p.v["rise"]) + 2
    if view.startswith("near:"):
        v = [float(t) for t in view[5:].split(",")]
        return (mid + v[0], v[1], zr + v[2]), (mid + v[3], v[4], zr + v[5]), v[6] if len(v) > 6 else 28
    side = {"bascule": 0.9, "draw": 1.0, "lift": 0.8, "swing": 1.25, "viaduct": 2.6, "causeway": 4.0, "stayed": 0.62, "box": 0.75}.get(p.kind, 0.62)
    x0, x1 = max(mid - side * s, -0.5 * L), min(mid + side * s, 0.5 * L)
    if view == "bank" and p.kind in ("stayed", "suspension"):   # the bank itself would hide what lies behind it
        x0 = max(x0, first)
    pts = np.array([(x, y, z) for x in (x0, mid, x1) for y in (-p.deck.half, p.deck.half) for z in (wl, zr if x != mid or p.kind != "steel_arch" else top)] +
                   [(mid + k * 0.5 * s, 0, top) for k in (-1, 1) if p.kind in ("stayed", "suspension", "lift", "draw", "truss")])
    at = lambda x, y: float(f(np.array([float(x)]), np.array([float(y)]))[0])                       # noqa: E731
    if view == "deck":
        r = -(p.deck.half - 0.7) if p.deck.water else p.deck.half - 0.9 if p.deck.foot > 1 else 0.25 * p.deck.road
        x = max(mid - (0.75 if p.kind in ("bascule", "lift", "draw", "swing") else 0.62) * s - 8, -0.5 * L - 8)
        return (x, -r, float(p.road(min(max(x + 0.5 * L, 0), L))) + 1.65), (mid + 0.1 * s, 0.0, zr + 1.2 + 0.10 * (top - zr)), 24
    d, lens = 8.0 + p.deck.half, 24
    while True:
        if view == "bank":
            x = first
            while at(x, -d) < wl + 0.7 and x > first - 400:
                x -= 1.0
            e = (x, -d, max(at(x, -d), wl) + 1.7)
        elif view == "boat":
            x = max([mid + k * s for k in np.linspace(0.0, 0.22, 23) if all(at(mid + k * s + o, -d) < wl - 0.8 for o in (-4, 0, 4))] or [mid])       # it floats
            e = (x, -d, wl + 2.4)
        elif view == "thirty":
            x, y = mid - 0.55 * d, -0.85 * d
            e = (x, y, max(wl + 30.0, at(x, y) + 12.0, wl + 0.8 * (zr - wl)))
        else:
            x, y = mid - 0.40 * d, -0.72 * d
            e = (x, y, zr + 0.62 * d)
        ok, aim = fits(e, pts, lens)
        if ok or d > 6000:
            return e, aim, lens
        d *= 1.06


def main(argv):
    size = [int(v) for v in option(argv, "--size", "1280x720").split("x")]
    samples = int(option(argv, "--samples", "48"))
    detail = option(argv, "--detail", "near")
    az, el = float(option(argv, "--az", "0")), float(option(argv, "--el", "0"))
    grey = "--grey" in argv
    argv = [a for a in argv if a != "--grey"]
    out = argv[0]
    os.makedirs(out, exist_ok=True)
    jobs = {}
    for a in argv[1:]:
        c, v = a.split("/", 1)
        jobs.setdefault(c, []).append(v)
    fresing_render.register()
    from fresing_render.blender import bridge_pieces as BR
    for name, views in jobs.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if not hasattr(bpy.types.Scene, "fresing"):
            fresing_render.register()
        sc = bpy.context.scene
        p = BC.plan(name)
        if p.reason:
            print("REFUSED", name, p.reason)
            continue
        root = BR.make(sc, p, detail)
        f = stage(p)
        light(sc, *((az, el or 38.0) if az else (40.0, 34.0) if p.kind in ("stayed", "suspension") and p.year > 1960 else (222.0, 38.0)))      # ropes show against the light
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
        r, c = sc.render, sc.cycles
        r.engine = "CYCLES"
        c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces = samples, True, 6, 16
        sc.view_settings.view_transform = "AgX"
        r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
        for v in views:
            view, _, pc = v.partition("@")
            if pc:
                BR.set_open(sc, root, float(pc))
            e, a, lens = eye(p, view, f)
            cam.location, cam.data.lens, cam.data.clip_start, cam.data.clip_end = e, lens, 0.1, 30000.0
            cam.rotation_euler = (Vector(a) - Vector(e)).to_track_quat("-Z", "Y").to_euler()
            if grey:
                m = bpy.data.materials.new("grey")
                m.use_nodes = True
                m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
                sc.view_layers[0].material_override = m
            n = view.split(":")[0] if view.startswith("near") else view
            n = f"{name}_{n}{'_open' + pc if pc and float(pc) else ''}{'_grey' if grey else ''}"
            i = 2
            while view.startswith("near") and os.path.exists(os.path.join(out, n + ".jpg")):
                n = n.rstrip("0123456789") + str(i)
                i += 1
            r.filepath = os.path.join(out, n + ".jpg")
            bpy.ops.render.render(write_still=True)
            print("SHOT", n, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
