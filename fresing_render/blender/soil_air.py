"""Dust and the cloud under water, drawn (task 0861c): what ``core/soil_air.py`` works out, as one volume.

One object, "FR live ground dust": its modifier turns a float picture (n wide, n x layers high, one number a cell: how thick, 1/m) into a
volume ("Volume Cube"), the object's own scale is the size of a cell and its place the block's corner. Nothing is made per frame, as in
``soil_draw``. It comes by itself where a ticked part of the live ground (``blender/soil.py``) moves soil in a built animation: dust in
the air (``soil.dust`` in %, 0 = none), the cloud below the sea's surface (``soil.sight`` in metres, 0 = none).

For others (``tasks/0861/LOOK-API.md``): ``STAND_IN_WAY`` = functions ``fn(scene, first, n) -> [(lo, hi, [4 x 4 world place per
picture or None])]``: more things the cloud flows round."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import soil_air as A
from . import live_made, ocean_floor, soil_look

ROLE = "dust"
NAME = "FR live ground dust"
MATERIAL = "FR soil dust"
VERSION = 1
DUST_CELL, CLOUD_CELL = 0.26, 0.14      # m: a cell of the block in a render; twice that in the 3D view
VIEW_MOST = 48
STAND_IN_WAY: list = []
COLOURS = {"Dry sand": (0.96, 0.89, 0.77), "Wet sand": (0.84, 0.75, 0.60), "Clay": (0.90, 0.79, 0.65), "Gravel": (0.93, 0.91, 0.87),
           "Mud": (0.70, 0.61, 0.50)}


def _tree(b) -> None:
    from . import soil_draw as D
    gi = b.new("NodeGroupInput", -900)
    info = b.new("GeometryNodeImageInfo")
    b.links.new(gi.outputs["Picture"], info.inputs["Image"])
    n, high = info.outputs["Width"], info.outputs["Height"]
    nz = b.math("DIVIDE", high, n)
    cube = b.new("GeometryNodeVolumeCube")
    top = b.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((n, n, nz)):
        b.links.new(b.math("SUBTRACT", v, 1.0), top.inputs[i])
        b.links.new(v, cube.inputs[("Resolution X", "Resolution Y", "Resolution Z")[i]])
    cube.inputs["Min"].default_value = (0.0, 0.0, 0.0)
    b.links.new(top.outputs[0], cube.inputs["Max"])
    sep = b.new("ShaderNodeSeparateXYZ")
    b.links.new(b.new("GeometryNodeInputPosition").outputs[0], sep.inputs[0])
    row = b.math("MULTIPLY_ADD", b.math("ROUND", sep.outputs[2]), n, b.math("ADD", b.math("ROUND", sep.outputs[1]), 0.5))
    uv = D._xyz(b, b.math("DIVIDE", b.math("ADD", b.math("ROUND", sep.outputs[0]), 0.5), n), b.math("DIVIDE", row, high), 0.0)
    t = D._picture(b, gi.outputs["Picture"], uv)
    rgb = b.new("FunctionNodeSeparateColor")
    b.links.new(t.outputs["Color"], rgb.inputs[0])
    b.links.new(rgb.outputs[0], cube.inputs["Density"])
    m = b.new("GeometryNodeSetMaterial")
    b.links.new(cube.outputs[0], m.inputs["Geometry"])
    b.links.new(gi.outputs["Material"], m.inputs["Material"])
    b.links.new(m.outputs[0], b.new("NodeGroupOutput").inputs[0])


def group():
    from . import soil_draw as D
    return D._group(NAME, (("Picture", "Image"), ("Material", "Material")), _tree)


def material(kind: str):
    """The dust's look: scattering in the soil's colour, streaky at the size of a hand to a metre (Cycles and EEVEE)."""
    m = next((q for q in bpy.data.materials if q.get("fr_soil_dust") == kind and q.library is None), None)
    if m is not None and m.get("fr_soil_dust_v") == VERSION:
        return m
    if m is None:
        m = live_made.made("materials", bpy.data.materials.new(f"{MATERIAL} – {kind.lower()}"))
    m["fr_soil_dust"], m["fr_soil_dust_v"] = kind, VERSION
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    out, vol = new("ShaderNodeOutputMaterial"), new("ShaderNodeVolumePrincipled")
    # in the water its colour is what the light down there leaves of it
    tint, sea, geo = new("ShaderNodeAttribute"), new("ShaderNodeAttribute"), new("ShaderNodeNewGeometry")
    tint.attribute_type, tint.attribute_name = "OBJECT", "fr_tint"
    sea.attribute_type, sea.attribute_name = "VIEW_LAYER", soil_look.SEA
    sep, under, mix = new("ShaderNodeSeparateXYZ"), new("ShaderNodeMath"), new("ShaderNodeMix")
    link(geo.outputs["Position"], sep.inputs[0])
    under.operation = "LESS_THAN"
    link(sep.outputs[2], under.inputs[0])
    link(sea.outputs["Fac"], under.inputs[1])
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    link(under.outputs[0], mix.inputs[0])
    mix.inputs[6].default_value = (*COLOURS[kind], 1.0)
    link(tint.outputs["Color"], mix.inputs[7])
    link(mix.outputs[2], vol.inputs["Color"])
    vol.inputs["Anisotropy"].default_value = 0.1
    vol.inputs["Density Attribute"].default_value = ""
    at = new("ShaderNodeAttribute")
    at.attribute_name = "density"
    drift = new("ShaderNodeAttribute")
    drift.attribute_type, drift.attribute_name = "OBJECT", "fr_drift"
    go = new("ShaderNodeVectorMath")
    go.operation = "SUBTRACT"
    link(geo.outputs["Position"], go.inputs[0])
    link(drift.outputs["Vector"], go.inputs[1])
    no = new("ShaderNodeTexNoise")
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value, no.inputs["Roughness"].default_value = 1.9, 2.0, 0.62
    link(go.outputs[0], no.inputs["Vector"])
    ra = new("ShaderNodeMapRange")
    ra.inputs["From Min"].default_value, ra.inputs["From Max"].default_value = 0.34, 0.66
    ra.inputs["To Min"].default_value, ra.inputs["To Max"].default_value = 0.25, 1.75
    link(no.outputs[0], ra.inputs["Value"])
    mul = new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    link(at.outputs["Fac"], mul.inputs[0])
    link(ra.outputs[0], mul.inputs[1])
    link(mul.outputs[0], vol.inputs["Density"])
    link(vol.outputs[0], out.inputs["Volume"])
    return m


class Dust:
    """A scene's dust: ``air`` = the puffs of the film (``core/soil_air.Air``)."""

    def __init__(self, scene, kind: str):
        from . import soil_draw as D
        self.kind, self.air, self.shown = kind, None, None
        self.sea = None                  # (``wading.key``, the drawn sea, the ground under it)
        self.last = None
        c = D.home(scene)
        self.ob = next((o for o in c.objects if o.get(D.TAG) == ROLE), None)
        if self.ob is None:
            self.ob = live_made.made("objects", bpy.data.objects.new(NAME, live_made.made("meshes", bpy.data.meshes.new(NAME))))
            self.ob[D.TAG] = ROLE
            self.ob.hide_select = True
            self.ob["fr_drift"], self.ob["fr_tint"] = (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)
            c.objects.link(self.ob)
        m = self.ob.modifiers.get(D.MOD) or self.ob.modifiers.new(D.MOD, "NODES")
        m.show_expanded = False
        g = group()
        im = D.own(getattr(m.properties.inputs, D._ids(g)["Picture"]).value) if m.node_group == g else None
        self.im = im if im is not None else D.picture(".FR live ground dust", 2, 4)
        D.give(m, g, {"Picture": self.im, "Material": material(kind)})
        self.clear()

    def alive(self) -> bool:
        try:
            return bool(self.ob.name) and bool(self.im.name)
        except ReferenceError:
            return False

    def _show(self, on: bool) -> None:
        """(Only when dust is switched on or off: hiding costs a pass over the whole scene.)"""
        if self.ob.hide_render == on:
            self.ob.hide_render = not on
        if self.ob.hide_viewport == on:
            self.ob.hide_viewport = not on

    def clear(self) -> None:
        from . import soil_draw as D
        self.last = None
        D.fit(self.im, 2, 4)
        D.wipe(self.im)
        self.ob.scale = (1.0, 1.0, 1.0)
        self._show(False)

    def surface(self, scene, run, air, k):
        """f(x, y) -> the water's height there in picture ``k`` as the sea is drawn, waves too (the core's coordinates)."""
        from . import maker_water, wading
        if maker_water.sea_level(scene) is None:
            return None
        key = (wading.key(scene), air.water)
        if self.sea is None or self.sea[0] != key:
            self.sea = (key, wading.waves(scene))
        waves, h, t = self.sea[1], run.shift(), wading.seconds(scene, scene.frame_start + k)

        def at(x, y):
            bed = run.undug(x.ravel(), y.ravel())
            return air.water + waves.at(x.ravel() - h, y.ravel() - h, t, bed)[0].reshape(x.shape)
        return at

    def draw(self, scene, run, k, whole: bool) -> None:
        """The dust of picture ``k`` into the volume."""
        from . import soil_draw as D
        air, s = self.air, scene.fresing.soil
        if air is None or k is None or not air.on():
            if not self.ob.hide_render:
                self.clear()
            return
        surface = self.surface(scene, run, air, k) if air.down > 0 else None
        cam = scene.camera.matrix_world.translation if scene.camera is not None else None
        look = None if cam is None else (cam.x, cam.y)
        now = (k, whole, look, self.sea[0] if surface is not None else None)
        if now == self.last:
            return
        self.last = now
        cell = (CLOUD_CELL if air.water is not None and air.down > 0 else DUST_CELL) * (1.0 if whole else 2.0)
        P = air.at(k)
        most = A.MOST if whole else VIEW_MOST
        cell = A.cell_of(P, cell, look, most)
        got = A.box(P, cell, A.sees(s.dust), 3.0 / s.sight if s.sight > 0 else 0.0, look, most, surface)
        self._show(True)
        if got is None:
            got = np.zeros((2, 2, 2), np.float32), np.zeros(3)
        B, o = got
        nz, n = B.shape[:2]
        D.fit(self.im, n, n * nz)
        out = np.zeros((n * nz * n, 4), np.float32)
        out[:, 0] = B.ravel()
        self.im.pixels.foreach_set(out.ravel())
        h = run.shift()
        z = 1.0 if self.ob.scale.z != cell else 0.0
        self.ob.location = (o[0] - h, o[1] - h, o[2])
        self.ob.scale = (cell, cell, cell * (1.0 + D.NUDGE * z))
        way = (air.current if air.water is not None and air.down > 0 else air.wind) * (0.7 * k * air.dt)
        self.ob["fr_drift"] = (float(way[0]), float(way[1]), 0.0)
        self.ob["fr_tint"] = tuple(float(v) for v in ocean_floor.light_of(scene.fresing))


def _winds(scene) -> tuple:
    """(wind, current, the sea's height or None): what carries dust and cloud."""
    from . import floaters
    _ground, sea = soil_look.water_of(scene)
    current = tuple(floaters._drawn(scene).current) if sea is not None else (0.0, 0.0)
    return tuple(floaters._wind(scene)), current, sea


def key(scene) -> tuple:
    """Changes when dust and cloud must be worked out again (the ground need not)."""
    s = scene.fresing.soil
    return (float(s.dust), float(s.sight), *_winds(scene), len(STAND_IN_WAY))


def of_film(scene, run, path) -> A.Air:
    s = scene.fresing.soil
    wind, current, sea = _winds(scene)
    things = [A.Thing(sh.verts.min(0), sh.verts.max(0), [p[n] for p in path]) for n, sh in enumerate(run.shapes) if not sh.press]
    h = run.shift()
    for fn in list(STAND_IN_WAY):
        for lo, hi, worlds in fn(scene, int(scene.frame_start), len(path)):
            out = [None if M is None else np.array(M, float) for M in worlds]
            for M in out:
                if M is not None:
                    M[:2, 3] += h
            things.append(A.Thing(lo, hi, out))
    return A.Air(run.sim.f.soil.name, scene.render.fps / scene.render.fps_base, run.heard, wind, current, sea, float(s.dust),
                 float(s.sight), run.undug, things)
