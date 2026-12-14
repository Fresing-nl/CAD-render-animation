"""Task 0645: prototypes of the photo ground's improvements, applied to the scene the app built (run time only).

Each function takes the scene and an optional argument string (``--proto name:arg`` in ``render_photo.py``). Nothing
in ``fresing_render/`` is changed. Built from the geometry and Blender's own manual only – no add-on was looked at.
"""
from __future__ import annotations

import math
import os

import bpy
import numpy as np
from mathutils import Vector

PHOTOS = os.environ.get("FR0645_PHOTOS", "/tmp/claude-0/s/716724851852/scratchpad/photos")
GROUND = "FR Photo ground"
DOME = "FR Photo dome"
MAT_G = "FR_env photo ground"
MAT_D = "FR_env photo dome"


def _args(arg: str) -> dict:
    out = {}
    for part in (arg or "").split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _root():
    return bpy.data.objects[GROUND].parent


def _h(scene) -> float:
    return max(0.05, scene.fresing.photo_height)


def _origin(scene) -> Vector:
    """The photo's camera point as it should be: over the floor's centre, at "Photo taken at"."""
    r = _root()
    bpy.context.view_layer.update()
    return r.matrix_world.translation + Vector((0.0, 0.0, _h(scene)))


# -----------------------------------------------------------------------------------------------------------------
# F1 – the photo's point over the machine's floor (today: the world's origin, whatever the model's place)
# -----------------------------------------------------------------------------------------------------------------

def fix_origin(scene, arg: str = "") -> None:
    o = tuple(_origin(scene))
    for name in (MAT_G, MAT_D):
        mat = bpy.data.materials.get(name)
        if mat is not None:
            mat.node_tree.nodes["fr_origin"].inputs[1].default_value = o


# -----------------------------------------------------------------------------------------------------------------
# helpers on the ground material
# -----------------------------------------------------------------------------------------------------------------

def _nodes(mat):
    return mat.node_tree.nodes, mat.node_tree.links


def _albedo_socket(mat):
    nodes, _ = _nodes(mat)
    return nodes["fr_albedo"].outputs["Vector"]


def _replace_bsdf(mat, make):
    """Swap the ground's Diffuse BSDF for what ``make(nodes, links, albedo_socket)`` returns (a shader socket)."""
    nodes, links = _nodes(mat)
    diff = next(n for n in nodes if n.bl_idname == "ShaderNodeBsdfDiffuse")
    out = next(n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    sock = make(nodes, links, _albedo_socket(mat))
    links.new(sock, out.inputs["Surface"])
    nodes.remove(diff)


def _lum(nodes, links, colour):
    bw = nodes.new("ShaderNodeRGBToBW")
    links.new(colour, bw.inputs[0])
    return bw.outputs[0]


def _math(nodes, links, op, a, b=None, clamp=False):
    n = nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            links.new(v, n.inputs[i])
    return n.outputs[0]


# -----------------------------------------------------------------------------------------------------------------
# 1 – relief and gloss read from the photo itself
# -----------------------------------------------------------------------------------------------------------------

def relief(scene, arg: str = "") -> None:
    """Bump from the photo's brightness (dark joints and cracks lie lower) and a roughness guess (smooth where the
    photo is even, rougher where it is busy); a Principled BSDF in place of the plain Diffuse."""
    a = _args(arg)
    strength = float(a.get("bump", 0.35))
    dist = float(a.get("dist", 0.01))
    mat = bpy.data.materials[MAT_G]

    def make(nodes, links, alb):
        env = nodes["fr_photo"]
        lum = _lum(nodes, links, env.outputs["Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = dist
        links.new(lum, bump.inputs["Height"])
        p = nodes.new("ShaderNodeBsdfPrincipled")
        links.new(alb, p.inputs["Base Color"])
        # roughness: 0.55 on bright, even ground (concrete, asphalt), 0.85 where the photo is dark (dirt, grass)
        rough = _math(nodes, links, "MULTIPLY_ADD", _math(nodes, links, "MINIMUM", lum, 1.0), -0.3)
        nodes[rough.node.name].inputs[2].default_value = 0.85
        links.new(rough, p.inputs["Roughness"])
        p.inputs["Specular IOR Level"].default_value = 0.35
        links.new(bump.outputs["Normal"], p.inputs["Normal"])
        return p.outputs["BSDF"]

    _replace_bsdf(mat, make)


# -----------------------------------------------------------------------------------------------------------------
# 2 – wet ground and puddles: the machine reflects in it
# -----------------------------------------------------------------------------------------------------------------

def wet(scene, arg: str = "") -> None:
    """``wet:cover=0.35`` – puddles over that share of the ground (noise in world space, bigger in the photo's dark,
    low spots); ``wet:all=1`` – the whole ground wet (a thin water film: dark, glossy)."""
    a = _args(arg)
    cover = float(a.get("cover", 0.35))
    whole = a.get("all") == "1"
    mat = bpy.data.materials[MAT_G]

    def make(nodes, links, alb):
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 0.18
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.6
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        lum = _lum(nodes, links, nodes["fr_photo"].outputs["Color"])
        low = _math(nodes, links, "SUBTRACT", noise.outputs["Fac"], _math(nodes, links, "MULTIPLY", lum, 0.08))
        ramp = nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.5 - cover * 0.25 + 0.06
        ramp.inputs["From Max"].default_value = 0.5 - cover * 0.25 + 0.10
        ramp.inputs["To Min"].default_value = 1.0
        ramp.inputs["To Max"].default_value = 0.0
        links.new(low, ramp.inputs["Value"])
        mask = ramp.outputs["Result"] if not whole else None
        dry = nodes.new("ShaderNodeBsdfPrincipled")
        links.new(alb, dry.inputs["Base Color"])
        dry.inputs["Roughness"].default_value = 0.7 if not whole else 0.18
        dry.inputs["Specular IOR Level"].default_value = 0.35 if not whole else 0.5
        if whole:                                   # wet film: darker, glossy
            dark = nodes.new("ShaderNodeVectorMath")
            dark.operation = "SCALE"
            dark.inputs["Scale"].default_value = 0.7
            links.new(alb, dark.inputs[0])
            links.new(dark.outputs["Vector"], dry.inputs["Base Color"])
            return dry.outputs["BSDF"]
        pud = nodes.new("ShaderNodeBsdfPrincipled")
        dark = nodes.new("ShaderNodeVectorMath")
        dark.operation = "SCALE"
        dark.inputs["Scale"].default_value = 0.45
        links.new(alb, dark.inputs[0])
        links.new(dark.outputs["Vector"], pud.inputs["Base Color"])
        pud.inputs["Roughness"].default_value = 0.02
        pud.inputs["IOR"].default_value = 1.33
        pud.inputs["Specular IOR Level"].default_value = 0.5
        mix = nodes.new("ShaderNodeMixShader")
        links.new(mask, mix.inputs["Fac"])
        links.new(dry.outputs["BSDF"], mix.inputs[1])
        links.new(pud.outputs["BSDF"], mix.inputs[2])
        return mix.outputs["Shader"]

    _replace_bsdf(mat, make)


# -----------------------------------------------------------------------------------------------------------------
# 3 – the shape: a flat ground to a chosen radius, then a soft rise into the dome
# -----------------------------------------------------------------------------------------------------------------

def _revolve(profile, n=96):
    """Surface of revolution round the local z axis from a (rho, z) profile (inwards-facing quads)."""
    pts, faces = [], []
    for rho, z in profile:
        for i in range(n):
            a = 2 * math.pi * i / n
            pts.append((rho * math.cos(a), rho * math.sin(a), z))
    for j in range(len(profile) - 1):
        a0, b0 = j * n, (j + 1) * n
        faces += [(a0 + i, b0 + i, b0 + (i + 1) % n, a0 + (i + 1) % n) for i in range(n)]
    return pts, faces


def _set_mesh(ob, pts, faces, smooth=True):
    me = bpy.data.meshes.new(ob.data.name + " 0645")
    me.from_pydata(pts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = smooth
    for m in ob.data.materials:
        me.materials.append(m)
    ob.data = me


def shape(scene, arg: str = "") -> None:
    """``shape:flat=12,soft=4`` – the ground flat out to ``flat`` m round the photo's point, then a round rise of
    radius ``soft`` m that runs into the dome (radius worked out so the two meet smoothly). The rise is shown like
    the dome (the photo as it is); the flat part stays the lit ground that takes the shadow."""
    a = _args(arg)
    h = _h(scene)
    rf = float(a.get("flat", 12.0))
    c = float(a.get("soft", 4.0))
    big = float(a.get("radius", 0.0))
    fix_origin(scene)
    # the fillet circle: centre (rf, c), tangent to the floor; the sphere round O = (0, h) touches it inside
    R = big or (c + math.hypot(rf, c - h))
    if big:                                  # a given dome radius: the flat radius follows from it
        rf = math.sqrt(max((R - c) ** 2 - (c - h) ** 2, 1.0))
    O = np.array([0.0, h])
    C = np.array([rf, c])
    u = (C - O) / np.linalg.norm(C - O)
    T = O + u * R                            # where fillet and sphere touch
    a0 = -math.pi / 2
    a1 = math.atan2(T[1] - C[1], T[0] - C[0])
    prof_fillet = [(C[0] + c * math.cos(t), C[1] + c * math.sin(t)) for t in np.linspace(a0, a1, 16)]
    el0 = math.atan2(T[1] - h, T[0])
    prof_sphere = [(R * math.cos(t), h + R * math.sin(t)) for t in np.linspace(el0, math.pi / 2 - 1e-4, 28)][1:]
    dome_prof = prof_fillet + prof_sphere
    pts, faces = _revolve(dome_prof)
    _set_mesh(bpy.data.objects[DOME], pts, faces)
    rings = [0.0] + list(np.geomspace(0.3, rf, 40))
    gpts = [(0.0, 0.0, 0.0)]
    n = 96
    for r in rings[1:]:
        for i in range(n):
            t = 2 * math.pi * i / n
            gpts.append((r * math.cos(t), r * math.sin(t), 0.0))
    gf = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    for j in range(len(rings) - 2):
        a0_, b0 = 1 + j * n, 1 + (j + 1) * n
        gf += [(a0_ + i, b0 + i, b0 + (i + 1) % n, a0_ + (i + 1) % n) for i in range(n)]
    _set_mesh(bpy.data.objects[GROUND], gpts, gf, smooth=False)
    scene["fr0645_shape"] = [rf, c, R]


# -----------------------------------------------------------------------------------------------------------------
# 4 – the shadow: Cycles' shadow catcher on the ground instead of the lit matte ground
# -----------------------------------------------------------------------------------------------------------------

def catcher(scene, arg: str = "") -> None:
    g = bpy.data.objects[GROUND]
    g.is_shadow_catcher = True


def shadow_tint(scene, arg: str = "") -> None:
    """``shadow_tint:k=0.6`` – the matte ground's light from the sky only partly blocked: mixes the plain photo
    (emission) back in by k × (1 - the photo's own sun share) – a softer, bluer shadow."""
    k = float(_args(arg).get("k", 0.35))
    mat = bpy.data.materials[MAT_G]
    nodes, links = _nodes(mat)
    out = next(n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    src = out.inputs["Surface"].links[0].from_socket
    em = nodes.new("ShaderNodeEmission")
    links.new(nodes["fr_photo"].outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = scene.fresing.light_strength
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = k
    links.new(src, mix.inputs[1])
    links.new(em.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs["Surface"])


# -----------------------------------------------------------------------------------------------------------------
# 5 – sharpness: the ground and the dome from a bigger photo than the light
# -----------------------------------------------------------------------------------------------------------------

def bigphoto(scene, arg: str = "8k") -> None:
    res = arg or "8k"
    base = os.path.basename(bpy.path.abspath(scene.fresing.hdri_path))
    pid = base.rsplit("_", 1)[0]
    path = os.path.join(PHOTOS, "big", f"{pid}_{res}.exr")
    if not os.path.isfile(path):
        path = os.path.join(PHOTOS, f"{pid}_{res}.exr")
    img = bpy.data.images.load(path, check_existing=True)
    for name in (MAT_G, MAT_D):
        bpy.data.materials[name].node_tree.nodes["fr_photo"].image = img
    scene["fr0645_big"] = path


# -----------------------------------------------------------------------------------------------------------------
# 6 – the tripod patch: the photo's ground within r m of its point is filled from the ring just outside
# -----------------------------------------------------------------------------------------------------------------

def tripod(scene, arg: str = "") -> None:
    """``tripod:r=1.0`` – points closer than r to the photo's point take the photo's ground mirrored out of the ring
    r … 2r (no nadir, no tripod, no photographer's feet)."""
    r = float(_args(arg).get("r", 1.0))
    fix_origin(scene)
    o = _origin(scene)
    mat = bpy.data.materials[MAT_G]
    nodes, links = _nodes(mat)
    sub = nodes["fr_origin"]                       # Position - origin
    geo = sub.inputs[0].links[0].from_node
    # q = P - (o.x, o.y, floor); rho = |q.xy|; scale = rho < r ? (2r - rho) / rho : 1
    off = nodes.new("ShaderNodeVectorMath")
    off.operation = "SUBTRACT"
    off.inputs[1].default_value = (o.x, o.y, o.z - _h(scene))
    links.new(geo.outputs["Position"], off.inputs[0])
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(off.outputs["Vector"], sep.inputs[0])
    rho = _math(nodes, links, "SQRT", _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", sep.outputs[0],
                sep.outputs[0]), _math(nodes, links, "MULTIPLY", sep.outputs[1], sep.outputs[1])))
    rho_s = _math(nodes, links, "MAXIMUM", rho, 1e-4)
    mirrored = _math(nodes, links, "DIVIDE", _math(nodes, links, "SUBTRACT", 2 * r, rho_s), rho_s)
    inside = _math(nodes, links, "LESS_THAN", rho, r)
    f = _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", inside,
                                       _math(nodes, links, "SUBTRACT", mirrored, 1.0)), 1.0)
    comb = nodes.new("ShaderNodeCombineXYZ")
    links.new(_math(nodes, links, "MULTIPLY", sep.outputs[0], f), comb.inputs[0])
    links.new(_math(nodes, links, "MULTIPLY", sep.outputs[1], f), comb.inputs[1])
    links.new(sep.outputs[2], comb.inputs[2])
    back = nodes.new("ShaderNodeVectorMath")
    back.operation = "ADD"
    back.inputs[1].default_value = (o.x, o.y, o.z - _h(scene))
    links.new(comb.outputs[0], back.inputs[0])
    links.new(back.outputs["Vector"], sub.inputs[0])


# -----------------------------------------------------------------------------------------------------------------
# 7 – level: the photo turned about x / y (a photo not taken level), dome, ground and light together
# -----------------------------------------------------------------------------------------------------------------

def tilt(scene, arg: str = "") -> None:
    a = _args(arg)
    rx, ry = math.radians(float(a.get("x", 0))), math.radians(float(a.get("y", 0)))
    for name in (MAT_G, MAT_D):
        m = bpy.data.materials[name].node_tree.nodes["fr_turn"]
        rz = m.inputs["Rotation"].default_value[2]
        m.inputs["Rotation"].default_value = (rx, ry, rz)
    for n in scene.world.node_tree.nodes:
        if n.bl_idname == "ShaderNodeMapping":
            rz = n.inputs["Rotation"].default_value[2]
            n.inputs["Rotation"].default_value = (rx, ry, rz)


# -----------------------------------------------------------------------------------------------------------------
# 8 – "Photo taken at" set by eye: a person at real size beside the machine
# -----------------------------------------------------------------------------------------------------------------

def person(scene, arg: str = "") -> None:
    from fresing_render.blender import surroundings
    ob = surroundings.add_prop(scene, "PERSON")
    a = _args(arg)
    if "x" in a:
        ob.location.x = float(a["x"])
    if "y" in a:
        ob.location.y = float(a["y"])
    if "rot" in a:
        ob.rotation_euler.z = math.radians(float(a["rot"]))


# -----------------------------------------------------------------------------------------------------------------
# 9 – the other way: the projection inside the world shader (no dome, no ground mesh)
# -----------------------------------------------------------------------------------------------------------------

def worldproj(scene, arg: str = "") -> None:
    """Camera rays that point down meet a flat ground at the floor: the world shows the photo seen from its own
    point towards that spot (the same geometry as the dome, worked out per ray). The camera's place reaches the
    world by drivers (simple expressions, no scripts). ``worldproj:catcher=1`` adds a shadow-catcher plane for the
    machine's shadow; without it there is no shadow and no ground for the machine to stand on."""
    a = _args(arg)
    o = _origin(scene)
    h = _h(scene)
    floor = o.z - h
    flat = float(a.get("flat", 40.0))
    for name in (GROUND, DOME):
        ob = bpy.data.objects[name]
        ob.hide_render = True
    world = scene.world
    nt = world.node_tree
    env = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeTexEnvironment")
    mapping = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeMapping")
    nodes, links = nt.nodes, nt.links
    tc = next(n for n in nodes if n.bl_idname == "ShaderNodeTexCoord")
    d = tc.outputs["Generated"]
    cam = scene.camera
    cpos = nodes.new("ShaderNodeCombineXYZ")
    cpos.name = "fr0645_cam"
    for i, ax in enumerate("xyz"):
        fc = cpos.inputs[i].driver_add("default_value")
        drv = fc.driver
        drv.type = "SCRIPTED"
        v = drv.variables.new()
        v.name = "c"
        v.type = "TRANSFORMS"
        v.targets[0].id = cam
        v.targets[0].transform_type = f"LOC_{ax.upper()}"
        v.targets[0].transform_space = "WORLD_SPACE"
        drv.expression = "c"
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(d, sep.inputs[0])
    csep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(cpos.outputs[0], csep.inputs[0])
    # t = (c.z - floor) / -d.z ; p = c + t d
    dz = _math(nodes, links, "MINIMUM", sep.outputs[2], -1e-4)
    t = _math(nodes, links, "DIVIDE", _math(nodes, links, "SUBTRACT", csep.outputs[2], floor),
              _math(nodes, links, "MULTIPLY", dz, -1.0))
    sc = nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    links.new(d, sc.inputs[0])
    links.new(t, sc.inputs["Scale"])
    p = nodes.new("ShaderNodeVectorMath")
    p.operation = "ADD"
    links.new(cpos.outputs[0], p.inputs[0])
    links.new(sc.outputs["Vector"], p.inputs[1])
    q = nodes.new("ShaderNodeVectorMath")
    q.operation = "SUBTRACT"
    links.new(p.outputs["Vector"], q.inputs[0])
    q.inputs[1].default_value = tuple(o)
    qn = nodes.new("ShaderNodeVectorMath")
    qn.operation = "NORMALIZE"
    links.new(q.outputs["Vector"], qn.inputs[0])
    qs = nodes.new("ShaderNodeSeparateXYZ")
    links.new(q.outputs["Vector"], qs.inputs[0])
    rho = _math(nodes, links, "SQRT", _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", qs.outputs[0],
                qs.outputs[0]), _math(nodes, links, "MULTIPLY", qs.outputs[1], qs.outputs[1])))
    down = _math(nodes, links, "LESS_THAN", sep.outputs[2], -1e-3)
    near = _math(nodes, links, "LESS_THAN", rho, flat)
    use = _math(nodes, links, "MULTIPLY", down, near)
    lp = nodes.new("ShaderNodeLightPath")
    use = _math(nodes, links, "MULTIPLY", use, lp.outputs["Is Camera Ray"])
    # direction = d + use · (qn - d)   (vector maths: the Mix node's sockets share names across types)
    diff = nodes.new("ShaderNodeVectorMath")
    diff.operation = "SUBTRACT"
    links.new(qn.outputs["Vector"], diff.inputs[0])
    links.new(d, diff.inputs[1])
    sc2 = nodes.new("ShaderNodeVectorMath")
    sc2.operation = "SCALE"
    links.new(diff.outputs["Vector"], sc2.inputs[0])
    links.new(use, sc2.inputs["Scale"])
    res = nodes.new("ShaderNodeVectorMath")
    res.operation = "ADD"
    links.new(d, res.inputs[0])
    links.new(sc2.outputs["Vector"], res.inputs[1])
    links.new(res.outputs["Vector"], mapping.inputs["Vector"])
    if a.get("catcher") == "1":
        me = bpy.data.meshes.new("0645 catcher")
        s = 60.0
        me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new("0645 catcher", me)
        scene.collection.objects.link(ob)
        ob.location = (o.x, o.y, floor)
        ob.is_shadow_catcher = True
    if a.get("debug"):
        bg = next(n for n in nodes if n.bl_idname == "ShaderNodeBackground")
        val = {"use": use, "down": down, "near": near, "t": t, "cz": csep.outputs[2]}[a["debug"]]
        links.new(val, bg.inputs["Color"])
    scene["fr0645_world"] = 1


# -----------------------------------------------------------------------------------------------------------------
# 10 – a camera-matched backplate: an ordinary photo behind, the 360° photo only lights; a shadow catcher floor
# -----------------------------------------------------------------------------------------------------------------

def backplate(scene, arg: str = "") -> None:
    """Hide dome and ground, make the film transparent and put a shadow-catcher floor under the machine. The
    backplate photo goes behind it after the render (``composite.py``); the camera is set by ``render_photo``."""
    o = _origin(scene)
    for name in (GROUND, DOME):
        bpy.data.objects[name].hide_render = True
    scene.render.film_transparent = True
    me = bpy.data.meshes.new("0645 catcher")
    s = 80.0
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("0645 catcher", me)
    scene.collection.objects.link(ob)
    ob.location = (o.x, o.y, o.z - _h(scene))
    ob.is_shadow_catcher = True


# -----------------------------------------------------------------------------------------------------------------
# camera helpers for the sweep (a camera moved after the app built the ground)
# -----------------------------------------------------------------------------------------------------------------

def hide_model(scene, arg: str = "") -> None:
    from fresing_render.blender import build
    for ob in build.iter_parts(scene):
        ob.hide_render = True
