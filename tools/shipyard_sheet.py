"""The pictures and the page of the yard's kinds (task 0900a): what takes a boat or ship out of the water, with a hull on it, empty, in the water and in grey.

    ~/venv/bin/python tools/shipyard_sheet.py --out tasks/0900_page/a                              (everything)
    ~/venv/bin/python tools/shipyard_sheet.py --out /tmp/s --only pile_lift,ship_lift --width 480 --samples 8

``--boats a.blend,b.blend`` + ``--hulls <folder>``: real boats to stand on it – collections "LIB <name>" with their hulls as "lib_<name>.npz" (V, T, w);
without them the made-up ones of ``core/shipyard/samples.py``. The list of pictures: ``SHOTS``."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import shipyard_shots as LIST                                                       # noqa: E402


def boat_of(name, hulls, kept):
    """The hull of a boat: from ``--hulls``, else one of the invented ones."""
    import numpy as np
    from fresing_render.core import shipyard as Y
    from fresing_render.core.shipyard import samples
    if name not in kept:
        f = os.path.join(hulls or "", f"lib_{name}.npz")
        if hulls and os.path.isfile(f):
            d = np.load(f)
            kept[name] = Y.Boat(d["V"], d["T"], None, float(d["own"])) if "own" in d else Y.Boat(d["V"], d["T"], 0.0, wide=LIST.WIDE.get(name))      # own = a ship without cargo: she floats high
        else:
            kept[name] = Y.Boat(*samples.hull(name))
    return kept[name]


class Stage:
    def __init__(self, width, samples, libs, hulls):
        import bpy
        self.bpy, self.sc, self.hulls = bpy, bpy.context.scene, hulls
        self.kept = {}
        for lib in libs:
            with bpy.data.libraries.load(lib) as (a, b):
                b.collections = [c for c in a.collections if c.startswith("LIB ")]
        for c in bpy.data.collections:                                                # the clean-up between pictures leaves them
            c.use_fake_user = True
        sc = self.sc
        w = bpy.data.worlds.new("yard")
        sc.world = w
        nt = w.node_tree
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sun_elevation, sky.sun_rotation, sky.sun_disc = math.radians(34), math.radians(200), False
        bg = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBackground")
        nt.links.new(sky.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = .13
        self.sun = self._ob("sun", bpy.data.lights.new("sun", "SUN"))
        self.sun.data.energy, self.sun.data.angle = 3.0, math.radians(1.2)
        self.cam = self._ob("cam", bpy.data.cameras.new("cam"))
        self.cam.data.lens, self.cam.data.sensor_width, self.cam.data.clip_end = 40, 36, 40000
        sc.camera = self.cam
        r, c = sc.render, sc.cycles
        r.engine, c.samples, c.use_denoising, c.transparent_max_bounces = "CYCLES", samples, True, 24
        r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * .625), 100
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
        sc.view_settings.view_transform, sc.view_settings.exposure = "AgX", .35
        sc.view_settings.look = "AgX - Medium High Contrast"

    def _ob(self, name, data):
        ob = self.bpy.data.objects.new(name, data)
        self.sc.collection.objects.link(ob)
        return ob

    def dress(self, name, col):
        """The boat's objects, new ones each time: [top objects]."""
        lib = self.bpy.data.collections.get("LIB " + name)
        if lib is None:
            from fresing_render.blender import shipyard as B
            from fresing_render.core.shipyard import samples
            me = self.bpy.data.meshes.get("boat " + name) or B.mesh("boat " + name, samples.dressed(name))
            ob = self.bpy.data.objects.new(name, me)
            col.objects.link(ob)
            return [ob]
        new = {o: o.copy() for o in lib.objects}
        for o, q in new.items():
            col.objects.link(q)
            if o.parent in new:
                q.parent, q.matrix_parent_inverse = new[o.parent], o.matrix_parent_inverse
            for m in q.modifiers:
                if m.type == "ARMATURE" and m.object in new:
                    m.object = new[m.object]
        return [q for o, q in new.items() if o.parent not in new]

    def murky(self):
        """The boats' own materials go murky under water too."""
        from fresing_render.blender import shipyard as B
        from fresing_render.blender.lamps import _N
        for m in self.bpy.data.materials:
            if not m.node_tree or m.name.startswith("FR yard") or m.get("murky"):
                continue
            out = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output and n.inputs[0].is_linked), None)
            if out is None:
                continue
            m["murky"] = 1
            was, b = out.inputs[0].links[0].from_socket, _N(m.node_tree)
            z = b.split(b.new("ShaderNodeNewGeometry").outputs["Position"])[2]
            f = b.m("SUBTRACT", 1.0, b.m("POWER", 2.718, b.m("MULTIPLY", b.m("MAXIMUM", b.m("SUBTRACT", b.attr("OBJECT", B.WATER), z), 0.0), -.85)))
            d, mx = b.new("ShaderNodeBsdfDiffuse"), b.new("ShaderNodeMixShader")
            b.put(d.inputs[0], B.MURK)
            for s, v in zip(mx.inputs, (f, was, d.outputs[0])):
                b.put(s, v)
            b.put(out.inputs[0], mx.outputs[0])

    def field(self):
        """Rough grass with worn gravel in it."""
        m = self.bpy.data.materials.get("field")
        if m:
            return m
        m = self.bpy.data.materials.new("field")
        m.use_nodes = True
        t = m.node_tree
        p = next(n for n in t.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = 1.0, .1
        geo, last = t.nodes.new("ShaderNodeNewGeometry"), None
        for scale, lo, hi, a, b in ((.018, .30, .70, (.085, .090, .040, 1), (.150, .135, .085, 1)), (.30, .30, .75, None, (.055, .070, .024, 1)), (6.0, .45, .75, None, (.20, .18, .135, 1))):
            n, r, x = t.nodes.new("ShaderNodeTexNoise"), t.nodes.new("ShaderNodeMapRange"), t.nodes.new("ShaderNodeMix")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, x.data_type = scale, 7, "RGBA"
            r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[4].default_value = lo, hi, 1.0 if a else .5
            t.links.new(geo.outputs["Position"], n.inputs["Vector"])
            t.links.new(n.outputs[0], r.inputs[0])
            t.links.new(r.outputs[0], x.inputs[0])
            if last:
                t.links.new(last, x.inputs[6])
            else:
                x.inputs[6].default_value = a
            x.inputs[7].default_value = b
            last = x.outputs[2]
        t.links.new(last, p.inputs["Base Color"])
        return m

    def land(self, yard, side):
        """Asphalt and grass round the yard's own ground, up to the line of the quay; sheds far off."""
        import numpy as np
        from fresing_render.blender import shipyard as B
        bpy = self.bpy
        own = [ob for ob in yard.objects if ob.get(B.TAG) == "ground" and ob.type == "MESH"]
        P = np.array([ob.matrix_world @ v.co for ob in own for v in ob.data.vertices if abs((ob.matrix_world @ v.co).z) < .03])
        lo, hi = P.min(0), P.max(0)
        far, line = 1600.0, {"x": 0, "y": 1}[side[0]]
        way, at = side[1], side[2]                                                    # the land lies to + or - of this line
        o = 1 - line
        ends = (at, way * far)
        strip = lambda a, c: tuple(sorted(((a, c))))                                   # noqa: E731
        parts = [(strip(*ends), (-far, lo[o] - .001)), (strip(*ends), (hi[o] + .001, far)), (strip((hi if way > 0 else lo)[line], way * far), (lo[o], hi[o]))]
        V, F, mat = [], [], []
        def box(a, c, z0, z1, m):                                                     # noqa: E306
            q = [None, None]
            q[line], q[o] = a, c
            n = len(V)
            V.extend((x, y, z) for z in (z0, z1) for x, y in ((q[0][0], q[1][0]), (q[0][1], q[1][0]), (q[0][1], q[1][1]), (q[0][0], q[1][1])))
            F.extend(tuple(n + i for i in f) for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
            mat.extend([m] * 6)
        for a, c in parts:
            box(a, c, -12, -.03, 0)
        rng = np.random.default_rng(7)
        size = float((hi - lo)[:2].max())
        for i in range(16 if size > 80 else 0):                                                           # sheds, well away from the yard
            u = -2.2 * size + i * size * .30 + rng.uniform(0, size * .1)
            d = (hi if way > 0 else lo)[line] + way * (size * rng.uniform(.5, 1.3) + 30)
            w, l_, h = rng.uniform(24, 50), rng.uniform(30, 80), rng.uniform(8, 19)
            a, c, k = strip(d, d + way * w), (u, u + min(l_, size * .28)), 1 + i % 3
            box(a, c, -.03, h, k)
            n, m_ = len(V), (a[0] + a[1]) / 2                                          # a roof with a ridge along it
            for v in c:
                for s, z in ((a[0] - .5, h), (a[1] + .5, h), (m_, h + w * .16)):
                    q = [0, 0]
                    q[line], q[o] = s, v
                    V.append((*q, z))
            F.extend(((n, n + 1, n + 2), (n + 5, n + 4, n + 3), (n, n + 2, n + 5, n + 3), (n + 1, n + 4, n + 5, n + 2)))
            mat.extend((k, k, 4, 4))
            for j in range(1, 4):                                                       # and doors
                y = c[0] + (c[1] - c[0]) * j / 4
                box(tuple(sorted((d - way * .06, d + way * .1))), (y - 2.6, y + 2.6), 0, h * .55, 5)
        me = bpy.data.meshes.new("land")
        me.from_pydata(V, [], F)
        me.materials.append(self.field())
        for k in ("cladding", "precast", "primer", "roof", "gel_navy"):
            me.materials.append(B.material(k))
        me.polygons.foreach_set("material_index", mat)
        me.update()
        ob = bpy.data.objects.new("land", me)
        ob[B.WATER], ob[B.GROWN] = -1e4, -1e4
        yard.col.objects.link(ob)

    def shoot(self, shot, file):
        from mathutils import Matrix, Vector
        import numpy as np
        from fresing_render.blender import shipyard as B
        from fresing_render.core import shipyard as Y
        t = time.time()
        bpy, sc = self.bpy, self.sc
        boat = boat_of(shot["boat"], self.hulls, self.kept)
        m = Y.make(shot["kind"], boat, "near", **shot.get("with", {}))
        yard = B.Yard(sc, m)
        own = []
        if shot.get("on", True):
            own = self.dress(shot["boat"], yard.col)
            yard.carry(*own)
        for i in shot.get("berths", ()):                                              # other boats of her kind
            for ob in self.dress(shot["boat"], yard.col):
                ob.matrix_basis = Matrix(m.berths[i].tolist()) @ ob.matrix_basis
                for q in (ob, *ob.children_recursive):
                    q[B.WATER] = -1e4
        people = []
        for p in shot.get("people", ()):
            people.append((p, self.dress(p[0], yard.col)))
            for ob in people[-1][1]:
                ob.location, ob.rotation_euler.z = p[1:4], math.radians(p[4] if len(p) > 4 else 0)
                for q in (ob, *ob.children_recursive):
                    q[B.WATER] = -1e4
        self.murky()
        afloat = lambda k: next(q for q in np.linspace(m.controls[k].lo, m.controls[k].hi, 121) if m.boat_at({k: float(q)})[1])      # noqa: E731
        v = {k: float(afloat(k)) if w == "float" else (c := m.controls[k]).lo + (c.hi - c.lo) * {"lo": 0, "mid": .5, "far": .8, "hi": 1}[w] if isinstance(w, str) else w for k, w in shot.get("pose", {}).items()}
        yard.pose(v)
        lay = bpy.context.view_layer
        lay.material_override = None
        if shot.get("grey"):
            g = bpy.data.materials.get("grey") or bpy.data.materials.new("grey")
            n = next(n for n in g.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
            n.inputs["Base Color"].default_value, n.inputs["Roughness"].default_value = (.35, .35, .35, 1), .75
            lay.material_override = g
            for w in (yard.water, yard.basin):
                if w:
                    w.hide_render = True
        # the camera: from a side (degrees round the boat, 0 = ahead of her), so high, as far as the subject needs
        turn, high, zoom = shot.get("cam", (145, 14, 1.0))
        lay.update()
        for p, obs in people:                                                       # their feet on whatever is under them
            for ob in obs:
                ob.hide_viewport = True
        lay.update()
        for p, obs in people:
            hit, where, *_ = sc.ray_cast(lay.depsgraph, Vector((p[1], p[2], p[3] + 1.4)), Vector((0, 0, -1)))
            for ob in obs:
                ob.hide_viewport = False
                ob.location.z = where.z if hit else p[3]
        lay.update()
        if m.water is None or yard.water is None:                                   # a yard far from the water: its floor goes on
            me = bpy.data.meshes.new("floor")
            me.from_pydata([(-900, -900, -.06), (900, -900, -.06), (900, 900, -.06), (-900, 900, -.06)], [], [(0, 1, 2, 3)])
            me.materials.append(B.material("concrete"))
            floor = bpy.data.objects.new("floor", me)
            floor[B.WATER] = -1e4
            yard.col.objects.link(floor)
        if shot["kind"] in LIST.LAND:                                                # the country behind the yard: the yard itself is only its own piece
            self.land(yard, LIST.LAND[shot["kind"]])
        P = []
        skip = {yard.water, yard.basin}
        for ob in yard.objects:
            if ob.type == "MESH" and ob not in skip and ob.get(B.TAG) != "ground" and not ob.name.startswith("FR yard rope"):
                P += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        Q = boat.V @ np.array(yard.boat.matrix_world.to_3x3()).T + np.array(yard.boat.matrix_world.translation)
        P += [Vector(q) for q in (Q.min(0), Q.max(0))] if shot.get("on", True) else []
        P = np.array(P)
        lo, hi = P.min(0), P.max(0)
        lo[2] = max(lo[2], m.water - .5) if shot.get("wet", True) else lo[2]
        if "box" in shot:
            lo, hi = (np.array(q, float) for q in shot["box"])
        mid, a, e = (lo + hi) / 2 + np.array(shot.get("aim", (0, 0, 0))), math.radians(turn), math.radians(high)
        d = Vector((math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), math.sin(e)))
        look = d.to_track_quat("Z", "Y").to_matrix()
        half, best = 18 / self.cam.data.lens, 0.0
        for c in [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]:
            q = look.transposed() @ (Vector(c) - Vector(mid))
            best = max(best, q.z + abs(q.x) / half, q.z + abs(q.y) / half / .625)
        at = Vector(mid) + d * best * 1.04 * zoom
        self.cam.matrix_world = Matrix.Translation(at) @ look.to_4x4()
        self.cam.data.clip_start = max(.05, best * .01)
        side = Vector((d.x, d.y, 0)).normalized()
        self.sun.matrix_world = (Matrix.Rotation(math.radians(shot.get("sun", 48)), 3, "Z") @ side + Vector((0, 0, .85))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        sc.render.filepath = file
        bpy.ops.render.render(write_still=True)
        for ob in list(yard.col.objects):
            bpy.data.objects.remove(ob)
        bpy.data.collections.remove(yard.col)
        bpy.data.orphans_purge() if len(bpy.data.meshes) > 900 else None
        print(f"{os.path.basename(file)}: {time.time() - t:.0f} s, {m.triangles():,} triangles, {m.facts}", flush=True)


def facts(hulls):
    """{picture: (the boat, what the yard worked out for it, its triangles)}"""
    from fresing_render.core import shipyard as Y
    kept, out = {}, {}
    for s in LIST.shots():
        if s["name"].endswith("_1") or s["name"].startswith("size_"):
            b = boat_of(s["boat"], hulls, kept)
            m = Y.make(s["kind"], b, "near", **s.get("with", {}))
            out[s["name"]] = b, m.facts, m.triangles()
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="", help="kinds or picture names, by commas")
    p.add_argument("--width", type=int, default=800)
    p.add_argument("--samples", type=int, default=14)
    p.add_argument("--boats", default="")
    p.add_argument("--hulls", default="")
    p.add_argument("--page-only", action="store_true")
    p.add_argument("--missing", action="store_true", help="only pictures that are not there yet")
    p.add_argument("--part", default="", help="1/2: every second picture, the first ones")
    a = p.parse_args(argv)
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    img = os.path.join(a.out, "img")
    os.makedirs(img, exist_ok=True)
    if not a.page_only:
        fresing_render.register()
        try:
            st = Stage(a.width, a.samples, [q for q in a.boats.split(",") if q], a.hulls)
            want = {q for q in a.only.split(",") if q}
            shots = [s for s in LIST.shots() if not want or s["kind"] in want or s["name"] in want]
            if a.missing:
                shots = [s for s in shots if not os.path.exists(os.path.join(img, s["name"] + ".jpg"))]
            if a.part:
                i, n = (int(q) for q in a.part.split("/"))
                shots = shots[i - 1::n]
            for s in shots:
                st.shoot(s, os.path.join(os.path.abspath(img), s["name"] + ".jpg"))
        finally:
            fresing_render.unregister()
    if not a.only and not a.part or a.page_only:
        with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(LIST.page(a.width, facts(a.hulls)))
        print(os.path.join(a.out, "index.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
