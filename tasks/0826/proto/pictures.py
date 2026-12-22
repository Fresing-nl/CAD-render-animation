"""The study's pictures: python pictures.py <what> <out> [w h spp]. Opens the saved quay / road scenes of place.py ($V_SCENES)."""
import os, sys, importlib, time, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import kit, looks, scene, far
SC = os.environ.get("V_SCENES", "/tmp")
what, out = sys.argv[1], sys.argv[2]
w, h, spp = (960, 540, 24) if what in ("ways", "without") else ([int(a) for a in sys.argv[3:6]] + [960, 540, 24][len(sys.argv[3:6]):])


def vehicle(mod, level="near", paint="white", opened=0.0, extra=None, **kw):
    m = importlib.import_module(mod)
    if opened: kw["doors_open"] = True
    parts, S = m.build(near=level != "light", **kw)
    if extra: parts = parts + extra(S)
    scene.AXLES[:] = m.AXLES
    c = looks.PAINT[paint]
    if level == "far":
        return scene.single(mod, far.mesh(mod + " far", parts, S, *m.FAR), c)
    return scene.build(mod + " " + level, parts, looks.material, paint=c, doors=m.DOORS if opened else {}, opened=opened)


def open_(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(SC, name + ".blend"))
    return bpy.context.scene


def ground(sc, x, y):
    dg = bpy.context.evaluated_depsgraph_get()
    ok, p, n, *_ = sc.ray_cast(dg, (x, y, 60), (0, 0, -1))
    return p, n


def no_crane(sc):
    for o in list(sc.objects):                                  # the invented test crane stays out of the picture
        if o.type == "MESH" and (o.name.split(".")[0] in ("BASE", "BOOM") or "fr_cad_basis" in o): o.hide_render = True


def dusk(sc, elev=-1.6, strength=.75, exposure=.9):
    """The same place after sunset: the app's sky with the sun just under the horizon."""
    nt = sc.world.node_tree
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeTexSky": n.sun_elevation = math.radians(elev); n.sun_disc = False
        if n.bl_idname == "ShaderNodeBackground": n.inputs["Strength"].default_value = strength
    sc.view_settings.exposure = exposure


def lit(mod, state, paint="white", light_kw=None, **kw):
    """A vehicle with its lamps in one state (lamps.STATES)."""
    import lamps
    m = importlib.import_module(mod)
    parts, S = m.build(**kw)
    parts, L = lamps.light(parts, state)
    scene.AXLES[:] = m.AXLES
    r = scene.build(mod + " " + state, parts, lamps.material, paint=looks.PAINT[paint])
    lamps.put(r, L)
    return r


def on_road(sc, root, road, s, side):
    """Stand ``root`` on a road: its front axle ``s`` m along, ``side`` m left of the middle, both axles on the asphalt."""
    P = np.array(json.loads(sc["lines"])[road])
    at = lambda q: np.array([np.interp(q, np.arange(len(P)), P[:, c]) for c in range(3)])
    a, b = at(s), at(s - 3.68)
    d = a - b; h = math.atan2(d[1], d[0]); left = np.array([-math.sin(h), math.cos(h), 0])
    a, b = a + left * side, b + left * side
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for p in (a, b):
        z = []
        for q in (-.85, .85):
            c = p + left * q
            o = [r for r in (sc.ray_cast(dg, (c[0], c[1], 50 if not k else 4), (0, 0, -1)) for k in (0, 1)) if r[0]]
            z.append(min(r[1].z for r in o))
        zs.append(max(z))
    pitch = -math.degrees(math.atan2(zs[0] - zs[1], 3.68))
    return scene.put(root, a[0], a[1], zs[0], math.degrees(h), pitch)


if __name__ == "__main__":
    t = time.time()
    if what == "levels":                                    # near, light, far beside each other in a plain place
        sc = scene.reset(); scene.studio(sc)
        for i, lv in enumerate(("near", "light", "far")):
            scene.put(vehicle("van", lv), -i * 3.4, 0, 0, 90 - 0); scene.put(vehicle("truck", lv), -i * 3.4 - 12, 0, 0, 90)
        for o in sc.objects:
            if o.type == "MESH" and "far" in o.name: print(o.name, len(o.data.polygons))
        scene.camera(sc, (4, 15, 4.0), (-9.3, -1, 1.2), 32)
    if what == "ways":                                      # ways <out folder> <van|truck> <A|B|C>: one way from 5, 20 and 150 m
        import pickle
        name, way = sys.argv[3], sys.argv[4]
        sc = scene.reset(); scene.studio(sc)
        bpy.data.materials["floor"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .85
        m = importlib.import_module(name); scene.AXLES[:] = m.AXLES
        col = looks.PAINT["white" if name == "van" else "blue"]
        if way == "A": root = vehicle(name, paint="white" if name == "van" else "blue")
        elif way == "B":
            ps = [kit.Part(n, mt, V, T, N, nd) for n, mt, V, T, N, nd in pickle.load(open(os.path.join(SC, name + "_b.pkl"), "rb"))]
            ps = [p for p in ps if p.name != "INNER SHELL"]
            root = scene.build(name, ps, looks.material, paint=col)
        else:
            import others; root = others.load(name)
        scene.put(root, 0, 0, 0, 0)
        mid = Vector((-1.9, 0, 1.15 if name == "van" else 1.65)); out_ = []
        for d, (cw, ch), z in ((5, (2560, 1440), 1.65), (20, (960, 540), 1.7), (150, (192, 108), 4.0)):
            v = Vector((math.cos(math.radians(38)), math.sin(math.radians(38)), 0))
            eye = mid + v * (d + (2.6 if d == 5 else 0)); eye.z = z
            c = scene.camera(sc, eye, mid, 35)
            r = sc.render; r.use_border = r.use_crop_to_border = True
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = .5 - cw / 5120, .5 + cw / 5120, .5 - ch / 2880, .5 + ch / 2880
            f = .5 if d == 5 else 1
            t0 = scene.render(sc, os.path.join(out, f"{name}_{way}_{d}.png"), int(2560 * f), int(1440 * f), 32 if d == 5 else 64)
            out_.append(round(t0, 1))
        dg = bpy.context.evaluated_depsgraph_get(); n = 0
        for o in root.children_recursive:
            if o.type == "MESH": o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
        print("WAY", name, way, n, "triangles; render s", out_, "made", round(time.time() - t - sum(out_), 1)); sys.exit()
    if what == "without":                                   # without <out folder> <van|truck> <item …>: the vehicle with one thing left out, from 5 m
        name = sys.argv[3]; m = importlib.import_module(name); scene.AXLES[:] = m.AXLES
        paint = "white" if name == "van" else "blue"
        for item in sys.argv[4:]:
            t1 = time.time()
            looks.OPT.update(coat=item != "coat", dirt=item != "dirt"); m.FLAT[0] = item == "curve"
            sc = scene.reset(); scene.studio(sc)
            keep = kit.Skin.cut, kit.Skin.rest
            if item == "gaps":
                kit.Skin.cut = lambda self, *a, _c=keep[0], **k: _c(self, *a, **{**k, "gap": 0, "lip": False}); kit.Skin.rest = lambda self, *a, _c=keep[1], **k: _c(self, *a, **{**k, "lip": False})
            ps, S = m.build()
            kit.Skin.cut, kit.Skin.rest = keep
            gone = lambda p, *w: any(p.name.startswith(q) for q in w)
            if item == "lamps":                                 # a plain light grey plate, no inside
                ps = [p for p in ps if not (gone(p, "HEAD LAMP", "FOG LAMP", "DAY", "INDICATOR") and p.name != "HEAD LAMP COVER")]
                for p in ps:
                    if p.name == "HEAD LAMP COVER": p.mat = "white_lamp"
                    if p.name in ("TAIL LAMP", "REAR LAMP") and p.mat.startswith("lens"): p.mat = "reflex_red"
            if item == "edges":                                 # no dark edge: the pane's border in the paint
                for p in ps:
                    if p.mat == "frit": p.mat = "body"
            if item == "tyres":                                 # a plain black cylinder
                q = []
                for p in ps:
                    if p.name == "TYRE":
                        lo, hi = p.V.min(0), p.V.max(0); c = (lo + hi) / 2; r, w2 = (hi[2] - lo[2]) / 2, (hi[1] - lo[1]) / 2
                        ri = r * (.62 if name == "van" else .575)
                        q.append(kit.revolve("TYRE", "rubber", [(ri, -w2), (r, -w2), (r, w2), (ri, w2)], 32, closed=True).moved(t=c, node=p.node))
                    else: q.append(p)
                ps = q
            if item == "inside":                                # black panes
                ps = [p for p in ps if not gone(p, "SEAT", "DASH", "INSTR", "STEERING", "CONSOLE", "BUNK", "ROOF LOCK", "CURTAIN", "BULKHEAD", "FLOOR", "ENGINE TUNNEL")]
                for p in ps:
                    if p.mat == "glass": p.mat = "frit"
            if item == "plate": ps = [p for p in ps if not gone(p, "NUMBER PLATE", "LETTERS", "PLATE LAMP")]
            if item == "mirrors": ps = [p for p in ps if not gone(p, "MIRROR")]
            if item == "under": ps = [p for p in ps if not gone(p, "UNDERSIDE", "WHEEL HOUSE", "REAR AXLE", "FRONT AXLE", "DRIVE SHAFT", "DIFFERENTIAL", "EXHAUST", "SILENCER", "LEAF", "TANK" if name == "van" else "SHOCK", "CAB UNDERSIDE", "CROSS MEMBER", "AIR SPRING")]
            scene.build(name, ps, looks.material, paint=looks.PAINT[paint])
            if item == "mask":
                for o in sc.objects:
                    if o.name == "floor": o.hide_render = True
                sc.render.film_transparent = True
            e, to, l = m.VIEWS["q"]; scene.camera(sc, e, to, l)
            s1 = scene.render(sc, os.path.join(out, f"{name}_{item}.png"), 960, 540, 48)
            print("WITHOUT", name, item, kit.triangles(ps), "triangles", round(s1, 1), "s render", round(time.time() - t1 - s1, 1), "s made", flush=True)
        sys.exit()
    if what.startswith("quay"):
        sc = open_("quay"); no_crane(sc)
        scene.put(vehicle("van", paint="white"), -6.0, -9.4, 0, -78)
        scene.put(vehicle("truck", paint="blue"), -11.4, -6.6, 0, -78)
        e, to, l = {"quay": ((-1.2, -14.6, 1.62), (-7.6, -9.2, 1.42), 24), "quay_van": ((-2.4, -14.0, 1.6), (-6.0, -10.2, 1.12), 28),
                    "quay_truck": ((-7.6, -13.0, 1.6), (-11.4, -7.6, 1.75), 24)}[what]
        scene.camera(sc, e, to, l)
    if what.startswith("road"):
        sc = open_("road"); no_crane(sc)
        near_ = what == "road_truck"
        v, k = on_road(sc, vehicle("van", paint="white"), "Country road", 47.5 if near_ else 60, -1.6), on_road(sc, vehicle("truck", paint="red"), "Country road", 60 if near_ else 48.5, -1.6)
        if near_: v = k
        e, to, l = {"road_truck": ((5.8, -4.6, 1.6), (-.9, 0, 1.6), 24), "road": ((4.6, -3.6, 1.5), (-5.2, .4, 1.25), 24), "road_van": ((4.4, -3.4, 1.4), (-1.0, 0, 1.0), 28)}[what]
        scene.camera(sc, v.matrix_world @ Vector(e), v.matrix_world @ Vector(to), l)
    if what in ("dusk", "dusk_back"):                       # both on the country road after sunset, lamps on
        sc = open_("road"); no_crane(sc); dusk(sc)
        st = "DRIVING" if what == "dusk" else "BRAKING"
        v, _ = on_road(sc, lit("van", st), "Country road", 60, -1.6), on_road(sc, lit("truck", st, "red"), "Country road", 48.5 if what == "dusk" else 72.5, -1.6)
        e, to, l = {"dusk": ((7.8, -2.5, 1.5), (-1.2, .1, 1.05), 26), "dusk_back": ((-10.0, 1.9, 1.7), (0, -.2, 1.3), 28)}[what]
        scene.camera(sc, v.matrix_world @ Vector(e), v.matrix_world @ Vector(to), l)
    print("made", round(time.time() - t, 1)); print("RENDER", what, round(scene.render(sc, out, w, h, spp), 1))
