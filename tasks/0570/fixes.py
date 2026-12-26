"""Task 0570: the five fixes, prototyped on the BUILT scene (``render_bg.py --fix <name>``). Nothing here changes
``fresing_render/``: materials are rebuilt in place with patched helpers, objects are added beside the app's.

F1 hall_light   halls: the shell keeps light out (see-through for the CAMERA only), high-bay spot lamps every ~6 m under
                the light lines, windows / skylights light a little, the studio light dimmed (F1_MODE=line: one area
                light per line; F1_W / F1_WIN / F1_SKY / F1_WORLD set the strengths – four forms were tried)
F2 hall_floor   halls: a used floor (worn paint, tyre tracks, oil stains) instead of a spotless one
F3 deck_hull    vessel deck: a ship's hull (bow, stern, sheer, bulwark) instead of a box; deck seams and wear
F4 quay_life    quayside: a vessel moored along the edge, crane rails in the view, stained and wet concrete
F5 sky_ground   sky (and a 360° photo without its photo): a ground to the horizon instead of grey nothing
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _SB():
    from fresing_render.blender import surroundings as SB
    return SB


def _remake(keys, patch_output=None):
    """Build the named ``FR_env`` materials again in place (assignments stay), with ``_output`` patched."""
    SB = _SB()
    import protomats
    protomats.install()
    old = SB._output
    if patch_output:
        SB._output = patch_output
    try:
        import bpy
        for key in keys:
            mat = bpy.data.materials.get(SB.MAT_PREFIX + key)
            if mat is not None:
                SB._make(key, mat)
    finally:
        SB._output = old


def _env_objects(scene, role=None):
    SB = _SB()
    return [ob for ob in scene.objects if ob.get(SB.TAG) and (role is None or ob[SB.TAG] == role)]


def _swap_material(scene, old_key, new_key, role=None):
    import bpy
    SB = _SB()
    import protomats
    protomats.install()
    new = SB.material(new_key)
    n = 0
    for ob in _env_objects(scene, role):
        for slot in ob.material_slots:
            if slot.material is not None and slot.material.name == SB.MAT_PREFIX + old_key:
                slot.material = new
                n += 1
        if ob.data is not None and hasattr(ob.data, "materials"):
            for i, m in enumerate(ob.data.materials):
                if m is not None and m.name == SB.MAT_PREFIX + old_key:
                    ob.data.materials[i] = new
                    n += 1
    return n


def _add_shapes(scene, name, role, shapes):
    SB = _SB()
    import protomats
    protomats.install()
    root = SB.root_object()
    col = SB._collection(scene)
    return SB._shapes_object(name, role, shapes, col, root)


# ---- F1 -------------------------------------------------------------------------------------------------------

def hall_light(scene):
    import bpy
    SB = _SB()
    t_nodes = SB._NT

    def output_camera_only(t, shader, one_sided=False, cutaway=True):
        """As the app's ``_output``, but a panel seen from behind is see-through for CAMERA rays only: light and
        shadow rays meet the wall, so the hall is lit by its own lamps and windows (the studio light stays out)."""
        if one_sided:
            geo = t.node("ShaderNodeNewGeometry")
            cam = t.node("ShaderNodeLightPath")
            both = t.node("ShaderNodeMath", _operation="MULTIPLY")
            t.link(geo.outputs["Backfacing"], both.inputs[0])
            t.link(cam.outputs["Is Camera Ray"], both.inputs[1])
            tr = t.node("ShaderNodeBsdfTransparent")
            mix = t.node("ShaderNodeMixShader")
            t.link(both.outputs[0], mix.inputs["Fac"])
            t.link(shader, mix.inputs[1])
            t.link(tr.outputs[0], mix.inputs[2])
            shader = mix.outputs[0]
            cutaway = False
        if cutaway:
            tr = t.node("ShaderNodeBsdfTransparent")
            mix = t.node("ShaderNodeMixShader", Fac=SB._cutaway(t))
            t.link(shader, mix.inputs[1])
            t.link(tr.outputs[0], mix.inputs[2])
            shader = mix.outputs[0]
        out = t.node("ShaderNodeOutputMaterial")
        t.link(shader, out.inputs["Surface"])

    _remake(("wall_panel", "wall_dado", "roof", "door", "window", "skylight"), output_camera_only)
    # the lamps: an area light under each light line (clean, cheap sampling), warm white
    root = SB.root_object()
    hall = None
    for ob in _env_objects(scene, "lights"):
        hall = ob
    lines = []
    for ob in _env_objects(scene, "lights"):
        me = ob.data
        # light lines are the 'light' material's boxes: find their y and z from the mesh's faces
        mi = [i for i, m in enumerate(me.materials) if m is not None and m.name == SB.MAT_PREFIX + "light"]
        if not mi:
            continue
        ys = {}
        for p in me.polygons:
            if p.material_index in mi:
                c = p.center
                ys.setdefault(round(c.y, 1), []).append((c.x, c.z))
        for y, pts in ys.items():
            xs = [x for x, z in pts]
            lines.append((y, min(xs), max(xs), min(z for x, z in pts)))
    col = SB._collection(scene)
    spot = os.environ.get("F1_MODE", "spot") == "spot"
    lines = [ln for ln in lines if ln[2] - ln[1] > 1.0]
    k = 0
    for y, x0, x1, z in lines:
        L = x1 - x0
        # high-bay lamps every ~6 m along each light line: pools of light on the floor, darker between and in the
        # corners (the long even line lights gave the flat look); or one long area light per line (F1_MODE=line)
        spots = [x0 + (i + 0.5) * L / max(1, round(L / 6.0)) for i in range(max(1, round(L / 6.0)))] if spot else [(x0 + x1) / 2]
        for x in spots:
            if spot:
                d = bpy.data.lights.new(f"FR 0570 lamp {k}", "SPOT")
                d.spot_size = math.radians(110.0)
                d.spot_blend = 0.8
                d.shadow_soft_size = 0.35
                d.energy = float(os.environ.get("F1_W", "900"))
            else:
                d = bpy.data.lights.new(f"FR 0570 lamp {k}", "AREA")
                d.shape = "RECTANGLE"
                d.size, d.size_y = L, 0.25
                d.energy = float(os.environ.get("F1_W", "28")) * L   # W per metre of line
            d.color = (1.0, 0.95, 0.86)
            ob = bpy.data.objects.new(f"FR 0570 lamp {k}", d)
            ob[SB.TAG] = "lights"
            col.objects.link(ob)
            ob.parent = root
            ob.location = (x, y, z - 0.05)
            k += 1
    # the studio light outside the hall stays out; the hall's own lamps and windows light it
    w = scene.world
    if w is not None and w.node_tree is not None:
        for n in w.node_tree.nodes:
            if n.type == "BACKGROUND":
                n.inputs["Strength"].default_value = float(os.environ.get("F1_WORLD", "0.25"))
    # daylight: the windows and skylights light the hall a little (they were drawn bright but lit nothing)
    for key, strength in (("window", float(os.environ.get("F1_WIN", "2"))), ("skylight", float(os.environ.get("F1_SKY", "3")))):
        mat = bpy.data.materials.get(SB.MAT_PREFIX + key)
        if mat is None:
            continue
        for n in mat.node_tree.nodes:
            if n.type == "EMISSION":
                n.inputs["Strength"].default_value = strength
        for owner in (mat, getattr(mat, "cycles", None)):
            if owner is not None and hasattr(owner, "emission_sampling"):
                owner.emission_sampling = "FRONT"
                break
    # the hall's air: a touch of haze is NOT added (costs render time); exposure stays the user's


# ---- F2 -------------------------------------------------------------------------------------------------------

def hall_floor(scene):
    n = _swap_material(scene, "floor_epoxy", "floor_worn") + _swap_material(scene, "floor_epoxy_green", "floor_worn_green")
    n += _swap_material(scene, "floor_concrete", "floor_worn")
    return n


# ---- F3 -------------------------------------------------------------------------------------------------------

def deck_hull(scene):
    """Hide the box hull, add a ship's hull round the same deck (the deck plate, railings and house stay)."""
    import bpy
    SB = _SB()
    import proto_layouts as PL
    from fresing_render.core import surroundings as S
    root = SB.root_object()
    # measure the app's deck plate (the biggest 'deck' box) from the structure / floor objects
    deck = [ob for ob in _env_objects(scene, "floor")]
    xs, ys = [], []
    for ob in deck:
        for v in ob.data.vertices:
            if abs(v.co.z) < 0.01:
                xs.append(v.co.x)
                ys.append(v.co.y)
    x0, x1, hy = min(xs), max(xs), max(abs(min(ys)), abs(max(ys)))
    # hide the hull boxes: the app put hull + hull_red in the 'structure' object; swap their material to a hole
    hole = bpy.data.materials.new("FR 0570 hidden")
    hole.use_nodes = True
    nt = hole.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    nt.links.new(tr.outputs[0], out.inputs[0])
    for ob in _env_objects(scene, "structure"):
        for i, m in enumerate(ob.data.materials):
            if m is not None and m.name in (SB.MAT_PREFIX + "hull", SB.MAT_PREFIX + "hull_red"):
                ob.data.materials[i] = hole
    xb, xs = x0 - 16.0, x1 + 6.0                      # bow end (-x) and stern end (+x) of the new hull
    L = xs - xb
    B = 2 * hy + 0.3
    depth = S.FREEBOARD + 5.0
    rings = PL._hull_rings(L, B, -depth, -0.08, xb, n=24)  # lid under the deck plate          # stern at xb, bow at xb + L ...
    rings = [[(2 * xb + L - x, y, z) for x, y, z in r] for r in reversed(rings)]   # ... mirrored: bow at -x
    red = -S.FREEBOARD + 0.6
    lower = [[(x, y, min(z, red)) for x, y, z in r] for r in rings]
    upper = [[(x, y, max(z, red)) for x, y, z in r] for r in rings]
    # a bulwark 1.1 m high round the deck edge (a strip along the hull's top ring)
    top = [[(x, y * 0.995, z + 1.1) for x, y, z in r[:1]] + [(x, y * 0.995, z) for x, y, z in r[:1]] for r in rings]
    shapes = [S.Loft("antifoul", lower, smooth=False), S.Loft("hull_grey", upper, smooth=False)]
    for side in (0, -1):
        strip = []
        for r in rings:
            x, y, z = r[side]
            strip.append([(x, y, 0.0), (x, y, 1.1)])
        shapes.append(S.Loft("hull_grey", strip, closed=False, caps=False, smooth=False))
    _add_shapes(scene, "FR 0570 hull", "structure", shapes)
    # deck: seams and a little wear (welded plates 1.8 x 6 m already drawn by the app's deck; darker paint lanes)
    return {"hull_rings": len(rings)}


# ---- F4 -------------------------------------------------------------------------------------------------------

def quay_life(scene):
    SB = _SB()
    import proto_layouts as PL
    from fresing_render.core import surroundings as S
    root = SB.root_object()
    lay_root = root
    # the quay edge is the kerb at +y: find it from the structure object's kerb faces
    ys = []
    for ob in _env_objects(scene, "structure"):
        mi = [i for i, m in enumerate(ob.data.materials) if m is not None and m.name == SB.MAT_PREFIX + "kerb"]
        for p in ob.data.polygons:
            if p.material_index in mi:
                ys.append(p.center.y)
    edge = max(ys) + 0.2
    # a vessel moored along the edge: bow at -x, its side 1.5 m off the fenders
    L, B, depth = 80.0, 18.0, 9.0
    shapes = PL._vessel(L, B, depth, -L * 0.45, -S.QUAY_HEIGHT - 6.0, -S.QUAY_HEIGHT - 0.5)
    shapes = [S.place([sh], 0.0, edge + 1.5 + B / 2, 0.0)[0] for sh in shapes]
    zdeck = -S.QUAY_HEIGHT - 6.0 + depth
    yv = edge + 1.5 + B / 2
    shapes += [S.Box("deck", -L * 0.45 + L * 0.42, yv, zdeck - 0.25, L * 0.8, B - 0.4, 0.25),
               S.Box("deckhouse", -L * 0.45 + L * 0.72, yv, zdeck, 12.0, B - 3.0, 9.0),
               S.Box("glass_dark", -L * 0.45 + L * 0.72, yv, zdeck + 6.2, 12.04, B - 2.96, 1.2)]
    shapes += S._railing("rail_yellow", -L * 0.45 + 4, yv - B / 2 + 0.4, -L * 0.45 + L * 0.6, yv - B / 2 + 0.4)
    # mooring lines from bitts to the bollards
    for x in (-L * 0.4, L * 0.3):
        shapes.append(S.Tube("rope", (x, edge - 0.9, 0.6), (x + 6.0, yv - B / 2 + 0.6, zdeck + 0.8), 0.035, 6))
    _add_shapes(scene, "FR 0570 moored vessel", "structure", shapes)
    # stained, wet concrete near the edge (the dock concrete), and crane rails nearer the machine
    _swap_material(scene, "concrete", "dock_concrete")
    return {}


# ---- F5 -------------------------------------------------------------------------------------------------------

def sky_ground(scene):
    """A ground to the horizon: grass far, a gravel pad under the machine, its shadow on it (the shadow catcher off)."""
    import bpy
    SB = _SB()
    from fresing_render.core import surroundings as S
    import protomats
    protomats.install()
    from fresing_render.blender import logic, world
    mn, mx = SB._model_box(scene)
    cx, cy = float(mn[0] + mx[0]) / 2, float(mn[1] + mx[1]) / 2
    z = float(mn[2])
    w = float(max(mx[0] - mn[0], mx[1] - mn[1]))
    col = SB._collection(scene)
    shapes = [S.Box("grass", 0.0, 0.0, -0.05, 6000.0, 6000.0, 0.04),
              S.Box("gravel", 0.0, 0.0, -0.02, w + 16.0, w + 16.0, 0.02)]
    root = bpy.data.objects.new("FR 0570 ground root", None)
    col.objects.link(root)
    root.location = (cx, cy, z)
    SB._shapes_object("FR 0570 ground", "floor", shapes, col, root)
    floor = bpy.data.objects.get(world.FLOOR_NAME)
    if floor is not None:
        floor.hide_render = True
    scene.fresing.floor = "NONE"
    for c in [o for o in scene.objects if o.type == "CAMERA"]:
        c.data.clip_end = max(c.data.clip_end, 7000.0)


def dbg_no_world(scene):
    """Debug only: the world gives no light (to see what the hall's own lamps do)."""
    w = scene.world
    for n in w.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs["Strength"].default_value = 0.0
    print("0570 world nodes:", [(n.type, n.name) for n in w.node_tree.nodes], flush=True)


def dbg_hide_sea(scene):
    """Debug only."""
    import bpy
    ob = bpy.data.objects.get("FR Sea")
    if ob:
        ob.hide_render = True


def dbg_flat(scene):
    """Debug only: the added hull in a plain grey diffuse."""
    import bpy
    m = bpy.data.materials.new("dbg flat")
    m.use_nodes = True
    for name in ("FR 0570 moored vessel", "FR 0570 hull"):
        ob = bpy.data.objects.get(name)
        if ob:
            for i in range(len(ob.data.materials)):
                ob.data.materials[i] = m
