"""Pictures of the vehicle lifts (task 0899a): a workshop floor with its openings, lifts at any height, the app's vans and trucks on them, a person for scale.

    ~/venv/bin/python tools/lift_sheet.py two_post --size 5 --h 1.2 --level close --out /tmp/a.jpg [--view 3 -4 1.6 --aim 0 0 1] [--grey]

``Stage`` puts it together in the open Blender scene; the page of 0899a is made with it (``tasks/0899_page/make.py``). The materials here are the recipe the app
gets with 0899b: numbers of ``core/lifts/looks.py``, dirt in corners, bare edges where paint wears, all from the mesh itself.
"""
from __future__ import annotations

import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
WEAR = {"new": .12, "used": .55, "worn": 1.0}


def material(key: str, colour: str = "", wear: str = "used", grey: bool = False):
    """One look: its numbers, grime in the corners and low down, bare metal at the edges of paint."""
    import bpy
    from fresing_render.core.lifts import looks
    from fresing_render.core.vehicles import paint
    name = f"lift {'grey' if grey else key} {colour if key == 'paint' and not grey else ''} {'' if grey else wear}"
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    if grey:
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (.22, .22, .22, 1), .55
        return m
    if key in looks.LIT:
        c, e = looks.LIT[key]
        p.inputs["Emission Color"].default_value, p.inputs["Emission Strength"].default_value = (*c, 1), e
        return m
    c, rough, metal, coat, takes = (paint.linear(colour), .32, 0, .35, 1.0) if key == "paint" else looks.PLAIN[key]
    p.inputs["Metallic"].default_value, p.inputs["Coat Weight"].default_value = metal, coat
    if key == "glass":
        p.inputs["Transmission Weight"].default_value = 1.0
        return m
    w = WEAR[wear]

    def node(kind, **kw):
        n = nt.nodes.new(kind)
        for a, v in kw.items():
            setattr(n, a, v)
        return n

    def math_(op, a, b=None, clamp=False):
        n = node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    def step(v, a, b):
        n = node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        nt.links.new(v, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value = a, b
        return n.outputs[0]

    def noise(scale, detail=4.0):
        n = node("ShaderNodeTexNoise")
        nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        return n.outputs[0]

    def mix(f, a, b):
        n = node("ShaderNodeMix", data_type="RGBA")
        nt.links.new(f, n.inputs[0])
        for i, v in ((6, a), (7, b)):
            if hasattr(v, "node"):
                nt.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = (*v, 1)
        return n.outputs[2]
    geo = node("ShaderNodeNewGeometry")
    z = node("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], z.inputs[0])
    ao = node("ShaderNodeAmbientOcclusion", samples=4)
    ao.inputs["Distance"].default_value = .07
    corner = math_("SUBTRACT", 1.0, ao.outputs["AO"], True)
    big, small = noise(3.1, 5), noise(38, 3)
    low = step(z.outputs[2], .55, -.05)
    grime = math_("ADD", math_("MULTIPLY", corner, 1.1), math_("MULTIPLY", low, .22))
    down = node("ShaderNodeVectorMath", operation="MULTIPLY")              # grease that ran down, and hands that wiped it
    nt.links.new(geo.outputs["Position"], down.inputs[0])
    down.inputs[1].default_value = (9.0, 9.0, .9)
    run = node("ShaderNodeTexNoise")
    nt.links.new(down.outputs[0], run.inputs["Vector"])
    run.inputs["Scale"].default_value, run.inputs["Detail"].default_value = 1.6, 5
    grime = math_("ADD", grime, math_("MULTIPLY", step(run.outputs[0], .50, .74), .55 * w))
    grime = math_("MULTIPLY", step(math_("ADD", grime, math_("MULTIPLY", math_("SUBTRACT", big, .5), .9 + .7 * w)), .20 - .16 * w, .95 - .25 * w), min(1, w * takes), True)
    col = mix(math_("MULTIPLY", small, .5 * w, True), c, tuple(v * .72 for v in c))
    if metal < .5:                                                        # years of light and wiping: paler in patches
        col = mix(math_("MULTIPLY", step(noise(2.3, 3), .42, .66), .22 * w, True), col, tuple(v * .8 + .11 for v in c))
    if key in ("paint", "yellow", "red", "dark", "grey", "light_grey"):
        edge = node("ShaderNodeAmbientOcclusion", samples=4, inside=True)
        edge.inputs["Distance"].default_value = .009
        bare = math_("MULTIPLY", step(math_("ADD", math_("SUBTRACT", 1.0, edge.outputs["AO"]), math_("MULTIPLY", math_("SUBTRACT", noise(17, 4), .5), 1.3 + .5 * w)), .70 - .20 * w, .78 - .16 * w), min(1, w * 1.4), True)
        chip = math_("MULTIPLY", step(noise(26, 6), .72 - .055 * w, .73 - .05 * w), min(1, w * 1.6), True)
        bare = math_("MAXIMUM", bare, chip)
        col = mix(bare, col, (.20, .19, .18))
        nt.links.new(math_("MULTIPLY", bare, .7), p.inputs["Metallic"])
    if key == "concrete":                                                 # oil that stood on the floor for years, most of it under the lift
        far = node("ShaderNodeVectorMath", operation="LENGTH")
        nt.links.new(geo.outputs["Position"], far.inputs[0])
        spot = math_("MULTIPLY", step(math_("SUBTRACT", noise(1.7, 6), math_("MULTIPLY", far.outputs["Value"], .022)), .50, .62), .62 * w / .55, True)
        col = mix(spot, col, (.045, .040, .034))
    dirt = (.022, .018, .014) if key != "concrete" else (.10, .095, .088)
    col = mix(math_("MULTIPLY", grime, .88), col, dirt)
    nt.links.new(col, p.inputs["Base Color"])
    r = node("ShaderNodeMapRange")
    nt.links.new(math_("ADD", math_("MULTIPLY", grime, .8), math_("MULTIPLY", big, .25 * w)), r.inputs[0])
    r.inputs[3].default_value, r.inputs[4].default_value = rough, min(.95, rough + .35)
    nt.links.new(r.outputs[0], p.inputs["Roughness"])
    return m


class Stage:
    def __init__(self, width=1200, height=800, samples=48, grey=False, sun=False, room=True):
        import bpy                                                        # first: it brings the other one
        import addon_utils
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        self.bpy, self.scene, self.grey, self.holes, self.sun, self.room = bpy, bpy.context.scene, grey, [], sun, room
        r, c = self.scene.render, self.scene.cycles
        r.engine, c.samples, c.use_denoising, c.max_bounces = "CYCLES", samples, True, 6
        r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
        r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
        self.scene.view_settings.view_transform = "AgX"
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.data.sensor_width, cam.data.clip_start, cam.data.clip_end = 36, .02, 500
        self.scene.collection.objects.link(cam)
        self.scene.camera = self.cam = cam
        self._registered = False

    def mesh(self, name, parts, mats, M=None):
        """Parts (with ``V T N mat``) as one object."""
        import numpy as np
        bpy = self.bpy
        me = bpy.data.meshes.new(name)
        V, N, T, own, n = [], [], [], [], 0
        keys = sorted({p.mat for p in parts})
        for p in parts:
            V.append(p.V), N.append(p.N), T.append(p.T + n), own.append(np.full(len(p.T), keys.index(p.mat)))
            n += len(p.V)
        V, N, T, own = map(np.concatenate, (V, N, T, own))
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype("f4").ravel())
        me.loops.add(len(T) * 3)
        me.loops.foreach_set("vertex_index", T.astype("i4").ravel())
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.arange(len(T), dtype="i4") * 3)
        me.polygons.foreach_set("material_index", own.astype("i4"))
        me.update()
        for k in keys:
            me.materials.append(mats(k))
        me.normals_split_custom_set_from_vertices(N.tolist())
        ob = bpy.data.objects.new(name, me)
        self.scene.collection.objects.link(ob)
        if M is not None:
            from mathutils import Matrix
            ob.matrix_world = Matrix(M.tolist())
        return ob

    def lift(self, sp, h=None, level="close", at=(0, 0, 0), heading=0.0):
        """A lift at height ``h`` (None = its lowest); its openings are cut into the floor."""
        from fresing_render.core import lifts as L
        from fresing_render.core.lifts import _kit as K
        b = L.build(sp, level)
        h = b.lift.low if h is None else h
        M = K.at(*at, K.rz(heading))
        for x0, y0, x1, y1, d in b.lift.holes():
            self.holes.append([K.on(M, (x, y, 0))[:2] for x, y in ((x0 - .01, y0 - .01), (x1 + .01, y0 - .01), (x1 + .01, y1 + .01), (x0 - .01, y1 + .01))])
        self.mesh("lift", b.posed(h), lambda k: material(k, sp.get("colour", ""), sp.get("wear", "used"), self.grey), M)
        return b.lift

    def vehicle(self, kind, at=(0, 0, 0), heading=0.0, colour="RAL 9010", hang=0.0, **choices):
        """A van or truck of the app standing at ``at`` (the ground under its front axle); ``hang`` = how far its wheels drop on their springs."""
        import fresing_render
        from fresing_render.blender import vehicles as B
        from fresing_render.core import vehicles as V
        if not self._registered:
            fresing_render.register()
            self._registered = True
        sp = V.new(kind, **{"design": f"{kind}_draft", "paint": {"scheme": "one", "c1": "#5b5b5b" if self.grey else colour}, "dirt": 0.0 if self.grey else .2, **choices})
        ob = B.add(self.scene, sp, at, heading, parts=True, lights=False)
        for c in list(ob.children_recursive):
            if "lamp glow" in c.name:                                       # the lamps are off in a workshop
                self.bpy.data.objects.remove(c)
        for c in ob.children_recursive:
            if "wheel" in c.name.lower() and hang:
                c.location.z -= hang
        if self.grey:
            g = material("grey", grey=True)
            for c in [ob, *ob.children_recursive]:
                if c.type == "MESH" and "glass" not in c.name.lower():
                    for s in c.material_slots:
                        if s.material and "glass" not in s.material.name and "clear" not in s.material.name:
                            s.link = "OBJECT"
                            s.material = g
        return ob

    def person(self, at=(0, 0, 0), heading=0.0, pose="STANDING", height=1.75):
        from fresing_render.blender import props_scale as P
        from fresing_render.core import props_detail as D
        from mathutils import Matrix
        import fresing_render
        if not self._registered:
            fresing_render.register()
            self._registered = True
        me = P.make_mesh("PERSON", "person", {**{"height": height, "pose": pose}}, self.scene)
        ob = self.bpy.data.objects.new("person", me)
        ob.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
        self.scene.collection.objects.link(ob)
        P.ensure_modifier(ob, self.scene)
        del D
        if self.grey:
            for i in range(len(me.materials)):
                me.materials[i] = material("grey", grey=True)
        return ob

    def _plain(self, name, col, rough):
        m = self.bpy.data.materials.new(name)
        m.use_nodes = True
        p = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (*col, 1), rough
        return m

    def finish(self):
        """Floor, walls and light, once everything stands."""
        import numpy as np
        from fresing_render.core.lifts import _kit as K
        bpy = self.bpy
        S = 60.0
        floor = K.slab("FLOOR", "concrete", [(-S, -S), (S, -S), (S, S), (-S, S)], K.TOP, -.02, 0, 0, self.holes)
        self.mesh("floor", [floor], lambda k: material(k, "", "used", self.grey))
        w = bpy.data.worlds.new("w")
        w.use_nodes = True
        bg = next(n for n in w.node_tree.nodes if n.bl_idname == "ShaderNodeBackground")
        bg.inputs[0].default_value, bg.inputs[1].default_value = (.80, .87, 1, 1), .35
        self.scene.world = w

        def light(kind, energy, at, aim, size=1.0, col=(1, 1, 1)):
            from mathutils import Vector
            d = bpy.data.lights.new("l", kind)
            d.energy, d.color = energy, col
            if kind == "AREA":
                d.shape, d.size, d.size_y = "RECTANGLE", size, size * .25
            else:
                d.angle = math.radians(2)
            o = bpy.data.objects.new("l", d)
            o.location = at
            o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
            self.scene.collection.objects.link(o)
        if self.sun or self.grey:
            light("SUN", 3.2, (6, -9, 6.5), (0, 0, 0))
        else:
            for x in (-9, -3, 3, 9):
                for y in (-6, 0, 6):
                    light("AREA", 260, (x, y, 6.8), (x, y, 0), 3.2, (1, .97, .92))
            light("AREA", 900, (10, -12, 4.5), (0, 0, 1), 7, (.86, .93, 1))
        if self.room and not self.grey:
            wall = self._plain("wall", (.50, .51, .50), .8)
            for a, c in (((-16, 9), (16, 9)), ((-16, -14), (-16, 9)), ((16, 9), (16, -14)), ((16, -14), (-16, -14))):
                me = bpy.data.meshes.new("wall")
                me.from_pydata([(*a, 0), (*c, 0), (*c, 9), (*a, 9)], [], [(0, 1, 2, 3)])
                me.materials.append(wall)
                self.scene.collection.objects.link(bpy.data.objects.new("wall", me))
        del np

    def shot(self, path, at, aim, lens=35):
        from mathutils import Matrix, Vector
        self.cam.data.lens = lens
        at, aim = Vector(at), Vector(aim)
        self.cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        self.scene.render.filepath = os.path.abspath(path)
        self.bpy.ops.render.render(write_still=True)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind")
    p.add_argument("--with", dest="wish", nargs="*", default=[], metavar="CHOICE=VALUE")
    p.add_argument("--size", default=None)
    p.add_argument("--h", type=float, default=None)
    p.add_argument("--level", default="close")
    p.add_argument("--view", type=float, nargs=3, default=(4.5, -5.0, 1.9))
    p.add_argument("--aim", type=float, nargs=3, default=(0, 0, 1.1))
    p.add_argument("--lens", type=float, default=35)
    p.add_argument("--width", type=int, default=1000)
    p.add_argument("--height", type=int, default=700)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--grey", action="store_true")
    p.add_argument("--person", type=float, nargs=3, default=None)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    st = Stage(a.width, a.height, a.samples, a.grey)
    from fresing_render.core import lifts as L
    more = {}
    for w in a.wish:
        n, v = w.split("=", 1)
        try:
            more[n] = float(v)
        except ValueError:
            more[n] = v
    if a.size:
        more["size"] = a.size
    st.lift(L.new(a.kind, **more), a.h, a.level)
    if a.person:
        st.person((a.person[0], a.person[1], 0), a.person[2])
    st.finish()
    st.shot(a.out, a.view, a.aim, a.lens)
    return 0


if __name__ == "__main__":
    sys.exit(main())
