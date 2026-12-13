"""Task 0597 piece U – the camera under water on today's sea: the prototype, added at run time to a scene the app built.

Nothing of the app is changed on disk. ``water_body(scene, clarity)`` patches the sea's own water material (the
"FR Sea" object: 0405's rings round the camera, 0404's tiles as a bump):

* **the water body = the sea's own sheet.** A Volume output on the sea's material: homogeneous absorption
  sigma = core.sea.absorption(clarity) plus an emission of the water's colour x sigma (the in-scattered light faked:
  seen = behind T + colour (1 - T), core.sea.seen_through – the cut-away of task 0081 does the same). Cycles finds
  the camera inside it by itself (its start-up ray up meets the sheet's back face), rays that go down out of the
  surface enter it, rays that go up through it leave it. No closed body, no box, nothing per frame.
* **the surface seen from below**: the sheet's back face is glass (IOR 1.333 from inside = Snell's window of 48.6°,
  total internal reflection outside it); its front face stays the app's Principled water (unchanged above water).
* **sunlight under water**: the sheet stays out of shadow rays as today, but a shadow ray must still leave the
  volume: the sheet is made visible to shadow rays with a Transparent BSDF for them (Is Shadow Ray), so the sun
  reaching a thing under water is dimmed by exp(-sigma d) along its way up.

``caustics(scene)`` / ``shafts(scene)`` / ``specks(scene)`` add the moving light and the specks (see their docstrings).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

from fresing_render.core import sea as sea_core  # noqa: E402

NS_SCATTER = (0.016, 0.085, 0.075)


def sea_object():
    for ob in bpy.data.objects:
        if ob.get("fr_env_role") == "sea" or ob.name == "FR Sea":
            return ob
    raise RuntimeError("no sea")


def haze_colour(mat) -> tuple:
    """The water's colour under water for this ocean type: the type's own scatter colour (``fr_scatter``) scaled so a
    North Sea gives core.sea.UNDERWATER (task 0081's tuned colour) – tuned by eye, not physics."""
    sc = tuple(mat.get("fr_scatter", NS_SCATTER))
    k = np.array(sea_core.UNDERWATER) / np.array(NS_SCATTER)
    return tuple(float(c) for c in np.array(sc) * k)


def _n(nt, kind, **kw):
    node = nt.nodes.new(kind)
    for k, v in kw.items():
        node.inputs[k].default_value = v
    return node


LIGHT_TINT = (0.0, 0.25, 0.3)   # absorption colour for light rays: red lost ~1.4x faster than green / blue
GRAD = (0.25, 0.8, 2.2)     # the haze looking down / level / up, x the colour (tuned by eye)


def water_body(scene, clarity: float = 12.0, light: float = 1.0, haze=None, absorb_red: float = 0.0,
               gradient: bool = True, light_k: float | None = 0.3):
    """Patch the sea's material for a camera under water (see the module docstring). ``light``: the under-water light
    (core.sea.sky_light's number; 1 = a clear day). ``absorb_red``: extra per-metre absorption of red (physics: pure
    water ~0.35 /m at 650 nm) – 0 keeps the app's one-number clarity."""
    sea = sea_object()
    sea.visible_shadow = True
    mat = sea.data.materials[0]
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output)
    surf_link = out.inputs["Surface"].links[0]
    above = surf_link.from_socket
    # the normal the app's water uses (its Principled BSDF's Normal input)
    princ = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    nsock = princ.inputs["Normal"].links[0].from_socket if princ.inputs["Normal"].links else None
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    glass = _n(nt, "ShaderNodeBsdfGlass", IOR=1.333, Roughness=0.02, Color=(1, 1, 1, 1))
    if nsock is not None:
        # Cycles turns its own normal round on a back face but not one fed into a node: turn the waves' normal down,
        # or the glass bends as if the ray came from the air (the sky never showed through – trial 4)
        flip = nt.nodes.new("ShaderNodeVectorMath")
        flip.operation = "SCALE"
        nt.links.new(nsock, flip.inputs[0])
        nt.links.new(flip.outputs[0], glass.inputs["Normal"])
        flip.inputs["Scale"].default_value = -1.0
    face = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], face.inputs["Fac"])
    nt.links.new(above, face.inputs[1])
    nt.links.new(glass.outputs[0], face.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    clear.name = "uw_shadow"
    shadow = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], shadow.inputs["Fac"])
    nt.links.new(face.outputs[0], shadow.inputs[1])
    nt.links.new(clear.outputs[0], shadow.inputs[2])
    nt.links.new(shadow.outputs[0], out.inputs["Surface"])
    sigma = sea_core.absorption(clarity)
    haze = haze or haze_colour(mat)
    ab = _n(nt, "ShaderNodeVolumeAbsorption", Color=(0, 0, 0, 1), Density=sigma)
    vol = ab.outputs[0]
    if light_k is not None:
        # light on its way down (shadow and bounce rays) loses less than a camera ray's beam: most of what the water
        # scatters goes on forward (diffuse attenuation Kd ~ a + b_b, against the beam's c = a + b). Camera rays
        # keep c = 3 / clarity (the app's clarity); every other ray gets light_k x c, greener (red goes first).
        lp0 = nt.nodes.new("ShaderNodeLightPath")
        dens = nt.nodes.new("ShaderNodeMapRange")
        dens.inputs["To Min"].default_value, dens.inputs["To Max"].default_value = sigma * light_k, sigma
        nt.links.new(lp0.outputs["Is Camera Ray"], dens.inputs["Value"])
        nt.links.new(dens.outputs[0], ab.inputs["Density"])
        mixc = nt.nodes.new("ShaderNodeMix")
        mixc.data_type = "RGBA"
        nt.links.new(lp0.outputs["Is Camera Ray"], mixc.inputs["Factor"])
        mixc.inputs["A"].default_value = (*LIGHT_TINT, 1)
        mixc.inputs["B"].default_value = (0, 0, 0, 1)
        nt.links.new(mixc.outputs["Result"], ab.inputs["Color"])
    if absorb_red:
        ab2 = _n(nt, "ShaderNodeVolumeAbsorption", Color=(0, 1, 1, 1), Density=absorb_red)
        add0 = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(vol, add0.inputs[0])
        nt.links.new(ab2.outputs[0], add0.inputs[1])
        vol = add0.outputs[0]
    glow = _n(nt, "ShaderNodeEmission", Color=(*haze, 1), Strength=sigma * light)
    if gradient:
        # brighter looking up, darker looking down (the light under water comes from above). The ray's direction is
        # the same all along a ray, so the volume stays homogeneous (``homogeneous_volume``: one look-up per segment,
        # no ray marching). Tuned by eye: x UP looking straight up, x 1 level, x DOWN straight down.
        g = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(g.outputs["Incoming"], sep.inputs[0])
        up = nt.nodes.new("ShaderNodeMapRange")          # Incoming points back to the eye: -z = looking up
        up.inputs["From Min"].default_value, up.inputs["From Max"].default_value = 1.0, -1.0
        up.inputs["To Min"].default_value, up.inputs["To Max"].default_value = 0.0, 1.0
        nt.links.new(sep.outputs["Z"], up.inputs["Value"])
        curve = nt.nodes.new("ShaderNodeFloatCurve")
        cm = curve.mapping
        pts = cm.curves[0].points
        pts[0].location = (0.0, GRAD[0] / GRAD[2])
        pts[1].location = (1.0, 1.0)
        pts.new(0.5, GRAD[1] / GRAD[2])
        cm.clip_max_y = 10
        cm.update()
        nt.links.new(up.outputs[0], curve.inputs["Value"])
        st = nt.nodes.new("ShaderNodeMath")
        st.operation = "MULTIPLY"
        st.inputs[1].default_value = sigma * light * GRAD[2]
        nt.links.new(curve.outputs[0], st.inputs[0])
        nt.links.new(st.outputs[0], glow.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(vol, add.inputs[0])
    nt.links.new(glow.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Volume"])
    mat.cycles.emission_sampling = "NONE"
    mat["fr_uw"] = {"clarity": clarity, "sigma": sigma, "haze": haze}
    return mat


def camera(scene, eye, at, lens=18.0):
    from mathutils import Vector
    cam = scene.camera
    cam.data.lens = lens
    eye, at = Vector(eye), Vector(at)
    m = (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    cam.matrix_world = m
    cam.data.clip_start = 0.05
    return cam


def far_wall(scene, radius: float = 3000.0, top: float = -0.3, bottom: float = -400.0):
    """A ring wall far out under the water that ends horizontal rays in the water's colour. Without it a ray that runs
    level under the surface meets the sea's curved far rings from below (0405 bends them down by the earth's curve,
    ~7 km out at 3.6 m deep) and comes out as a white line at the eye's height (seen in trial 1). Only camera rays see
    it; above water it lies under the opaque surface."""
    n = 64
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = [(radius * math.cos(t), radius * math.sin(t), z) for z in (bottom, top) for t in a]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new("UW far wall")
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new("UW far wall", me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("UW far wall")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = _n(nt, "ShaderNodeEmission", Strength=1.0)
    em.inputs["Color"].default_value = (*haze_colour(sea_object().data.materials[0]), 1)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    me.materials.append(mat)
    for k in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter"):
        setattr(ob, k, False)
    return ob


def lens_dome(scene, radius: float = 0.35):
    """The split picture (half above, half under) without a Boolean: a dome port is a sphere of air round the lens, so
    a camera ray that would cross the water's surface closer than ``radius`` to the lens has really left the dome
    below (or above) the water – it goes on in the water (or the air) as if the surface were not there. On the sea's
    material: Transparent where Is Camera Ray and Camera Data's View Distance < radius. Exact for any wave shape (the
    same test a Boolean of the sphere makes), nothing made per frame; Cycles keeps the volume's stack right through a
    transparent pass (rays down enter the water, rays up leave it)."""
    mat = sea_object().data.materials[0]
    nt = mat.node_tree
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output)
    shader = out.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    cd = nt.nodes.new("ShaderNodeCameraData")
    near = nt.nodes.new("ShaderNodeMath")
    near.operation = "LESS_THAN"
    near.inputs[1].default_value = radius
    nt.links.new(cd.outputs["View Distance"], near.inputs[0])
    both = nt.nodes.new("ShaderNodeMath")
    both.operation = "MULTIPLY"
    nt.links.new(near.outputs[0], both.inputs[0])
    nt.links.new(lp.outputs["Is Camera Ray"], both.inputs[1])
    clear = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(both.outputs[0], mix.inputs["Fac"])
    nt.links.new(shader, mix.inputs[1])
    nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return mat


def surface_z(scene, x: float, y: float) -> float:
    """The drawn sea's height at (x, y) now (a ray down onto the evaluated sea: rings, waves, crest push)."""
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get()
    sea = sea_object()
    for ob in scene.objects:
        if ob.type == "MESH" and ob is not sea:
            pass
    hit, loc, *_ = sea.evaluated_get(dg).ray_cast(sea.matrix_world.inverted() @ Vector((x, y, 200.0)),
                                                   sea.matrix_world.inverted().to_3x3() @ Vector((0, 0, -1)))
    if not hit:
        raise RuntimeError("no sea under the lens")
    return float((sea.matrix_world @ loc).z)


def sun_direction(scene):
    """The sky's sun as a unit vector (from the world's Sky Texture node), or None."""
    from mathutils import Vector
    for n in scene.world.node_tree.nodes:
        if n.bl_idname == "ShaderNodeTexSky":
            e, r = n.sun_elevation, n.sun_rotation
            return Vector((math.sin(r) * math.cos(e), math.cos(r) * math.cos(e), math.sin(e))), n
    return None, None


CAUSTIC = {"cell": 1.1, "cell2": 0.7, "line": 0.065, "base": 0.6, "gain": 2.5, "drift": 0.8, "evolve": 0.35, "warp": 1.2}


def caustics(scene, **kw):
    """The dancing light under water, faked where it costs nothing: on the sea's surface, for the SHADOW rays only.
    Every sunlit point under water (seabed, hull sides, thrusters, specks) sends its shadow ray up through the surface;
    there the ray's Transparent colour becomes a caustic net (two Voronoi edge patterns, 4D, sliding along the sea's
    main wave direction and changing with the sea's own clock ``fr_time``) – so the net lies on everything under water,
    in the sun's direction, moving with the waves. Its strength follows the shadow ray's length to the surface (Light
    Path: Ray Length): none right under the surface, full at 2–8 m, washed out by 25 m (real caustics blur with depth).
    No new object, no handler; scripts-off safe (the clock is the app's own driver). Tuned by eye."""
    c = dict(CAUSTIC, **kw)
    mat = sea_object().data.materials[0]
    nt = mat.node_tree
    clear = nt.nodes["uw_shadow"]
    rows = json_rows(mat)
    a, dx, dy = rows[0][0], rows[0][1], rows[0][2]
    tv = nt.nodes.get("fr_time")
    co = nt.nodes.new("ShaderNodeTexCoord")
    lp = nt.nodes.new("ShaderNodeLightPath")

    def math_(op, *xs):
        m = nt.nodes.new("ShaderNodeMath")
        m.operation = op
        for i, v in enumerate(xs):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                nt.links.new(v, m.inputs[i])
        return m.outputs[0]

    def ramp(v, a0, a1, b0, b1):
        r = nt.nodes.new("ShaderNodeMapRange")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = a0, a1
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = b0, b1
        nt.links.new(v, r.inputs["Value"])
        return r.outputs[0]

    # the net slides with the waves: P - dir x drift x t
    shift = nt.nodes.new("ShaderNodeVectorMath")
    shift.operation = "SCALE"
    shift.inputs[0].default_value = (-dx * c["drift"], -dy * c["drift"], 0.0)
    nt.links.new(tv.outputs[0], shift.inputs["Scale"])
    pos = nt.nodes.new("ShaderNodeVectorMath")
    pos.operation = "ADD"
    nt.links.new(co.outputs["Object"], pos.inputs[0])
    nt.links.new(shift.outputs[0], pos.inputs[1])
    # a slow warp so the net's cells are not all alike
    warp = nt.nodes.new("ShaderNodeTexNoise")
    warp.noise_dimensions = "4D"
    warp.inputs["Scale"].default_value = 0.35
    nt.links.new(pos.outputs[0], warp.inputs["Vector"])
    nt.links.new(math_("MULTIPLY", tv.outputs[0], 0.1), warp.inputs["W"])
    wv = nt.nodes.new("ShaderNodeVectorMath")
    wv.operation = "MULTIPLY_ADD"
    wv.inputs[1].default_value = (c["warp"], c["warp"], 0.0)
    wv.inputs[2].default_value = (-0.5 * c["warp"], -0.5 * c["warp"], 0.0)
    nt.links.new(warp.outputs["Color"], wv.inputs[0])
    pos2 = nt.nodes.new("ShaderNodeVectorMath")
    pos2.operation = "ADD"
    nt.links.new(pos.outputs[0], pos2.inputs[0])
    nt.links.new(wv.outputs[0], pos2.inputs[1])
    pos = pos2
    lines = None
    for cell, w_off in ((c["cell"], 0.0), (c["cell2"], 7.3)):
        v = nt.nodes.new("ShaderNodeTexVoronoi")
        v.voronoi_dimensions = "4D"
        v.feature = "DISTANCE_TO_EDGE"
        v.inputs["Scale"].default_value = 1.0 / cell
        nt.links.new(pos.outputs[0], v.inputs["Vector"])
        nt.links.new(math_("MULTIPLY_ADD", tv.outputs[0], c["evolve"], w_off), v.inputs["W"])
        line = ramp(v.outputs["Distance"], 0.0, c["line"] / cell, 1.0, 0.0)
        lines = line if lines is None else math_("MAXIMUM", lines, math_("MULTIPLY", line, 0.7))
    depth = lp.outputs["Ray Length"]
    amount = math_("MULTIPLY", ramp(depth, 0.3, 2.0, 0.0, 1.0), ramp(depth, 8.0, 25.0, 1.0, 0.15))
    k = math_("MULTIPLY_ADD", lines, c["gain"], c["base"])          # base + gain x lines
    k = math_("MULTIPLY_ADD", math_("SUBTRACT", k, 1.0), amount, 1.0)  # 1 + (k - 1) x amount
    tint = nt.nodes.new("ShaderNodeCombineXYZ")
    for i in range(3):
        nt.links.new(k, tint.inputs[i])
    nt.links.new(tint.outputs[0], clear.inputs["Color"])
    return mat


def json_rows(mat):
    import json
    return [tuple(r) for r in json.loads(mat.get("fr_waves", "[]"))]


SHAFTS = {"size": (60.0, 60.0, 16.0), "cell": 1.6, "strength": 0.9, "step": 0.5, "fade_depth": 12.0}


def shafts(scene, centre, top: float = -0.15, **kw):
    """Light shafts ("god rays") faked: a box of water round the camera (``size`` m, from just under the surface down)
    with an emission-only volume whose pattern is a noise of the point projected across the sun's direction under
    water (refracted: cos(e_w) = cos(e) / 1.333) – so the bright and dark streaks run along the light, change with the
    sea's clock and fade with depth and towards the box's sides. No light is scattered (that would be the true but
    slow way): the shafts are glow added on the camera's rays, ray-marched in ``step`` m steps (the box is the only
    non-homogeneous volume). Tuned by eye."""
    from mathutils import Vector
    c = dict(SHAFTS, **kw)
    sx, sy, sz = c["size"]
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(centre[0], centre[1], top - sz / 2))
    box = bpy.context.active_object
    box.name = "UW shafts"
    box.scale = (sx, sy, sz)
    for k in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter"):
        setattr(box, k, False)
    sun, _sky = sun_direction(scene)
    e = math.asin(max(min(sun.z, 1.0), 0.05))
    ew = math.acos(min(math.cos(e) / 1.333, 1.0))                   # the sun's elevation under water
    hor = Vector((sun.x, sun.y, 0.0)).normalized() if Vector((sun.x, sun.y)).length > 1e-6 else Vector((1, 0, 0))
    d = (hor * math.cos(ew) + Vector((0, 0, math.sin(ew)))).normalized()   # towards the sun, under water
    sea_mat = sea_object().data.materials[0]
    haze = haze_colour(sea_mat)
    mat = bpy.data.materials.new("UW shafts")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    co = nt.nodes.new("ShaderNodeTexCoord")
    # q = P - (P.d) d : the point projected across the light (world coordinates)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = tuple(d)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], dot.inputs[0])
    along = nt.nodes.new("ShaderNodeVectorMath")
    along.operation = "SCALE"
    along.inputs[0].default_value = tuple(d)
    nt.links.new(dot.outputs["Value"], along.inputs["Scale"])
    q = nt.nodes.new("ShaderNodeVectorMath")
    q.operation = "SUBTRACT"
    nt.links.new(geo.outputs["Position"], q.inputs[0])
    nt.links.new(along.outputs[0], q.inputs[1])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 1.0 / c["cell"]
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.5
    nt.links.new(q.outputs[0], noise.inputs["Vector"])
    tnode = nt.nodes.new("ShaderNodeValue")
    tnode.name = "uw_time"
    fc = tnode.outputs[0].driver_add("default_value")
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = "frame / 24 * 0.3"                    # a simple expression: scripts-off safe
    nt.links.new(tnode.outputs[0], noise.inputs["W"])
    streak = nt.nodes.new("ShaderNodeMapRange")
    streak.inputs["From Min"].default_value, streak.inputs["From Max"].default_value = 0.55, 0.75
    nt.links.new(noise.outputs["Fac"], streak.inputs["Value"])
    # fade with depth under the surface and towards the box's sides (Generated: 0 … 1 over the box)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(co.outputs["Generated"], sep.inputs[0])
    fade = streak.outputs[0]
    for axis, lo, hi in (("X", 0.0, 0.15), ("Y", 0.0, 0.15)):
        for a0, a1 in ((lo, hi), (1.0 - lo, 1.0 - hi)):
            r = nt.nodes.new("ShaderNodeMapRange")
            r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = a0, a1
            nt.links.new(sep.outputs[axis], r.inputs["Value"])
            m = nt.nodes.new("ShaderNodeMath")
            m.operation = "MULTIPLY"
            nt.links.new(fade, m.inputs[0])
            nt.links.new(r.outputs[0], m.inputs[1])
            fade = m.outputs[0]
    zf = nt.nodes.new("ShaderNodeMapRange")                       # Generated z: 0 bottom … 1 top
    zf.inputs["From Min"].default_value = 1.0 - c["fade_depth"] / sz
    zf.inputs["From Max"].default_value = 0.97
    zf.inputs["To Min"].default_value, zf.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(sep.outputs["Z"], zf.inputs["Value"])
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    nt.links.new(fade, m.inputs[0])
    nt.links.new(zf.outputs[0], m.inputs[1])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MULTIPLY"
    st.inputs[1].default_value = c["strength"] * sea_core.absorption(12.0)
    nt.links.new(m.outputs[0], st.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*[min(1.0, 3.0 * h) for h in haze], 1)
    nt.links.new(st.outputs[0], em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Volume"])
    mat.cycles.volume_step_rate = 1.0
    mat.cycles.emission_sampling = "NONE"
    box.data.materials.append(mat)
    scene.cycles.volume_step_rate = 1.0
    try:
        scene.cycles.volume_max_steps = 256
    except AttributeError:
        pass
    return box


def specks(scene, count: int = 600, half: float = 6.0, current=(0.25, 0.08, 0.02), size=(0.004, 0.014), seed=3):
    """Specks in the water ("marine snow"): ``count`` small grey-white bits in a box of +-``half`` m round the scene
    camera, drifting with the current (m/s) and a slow wobble, wrapped round the camera so there are always some near
    it – all in Geometry Nodes on one object (Active Camera, Scene Time: no driver, no handler, scripts-off safe; the
    same idea as 0405's rings). Lit by the sun through the surface, so the caustic net plays on them too."""
    me = bpy.data.meshes.new("UW specks")
    ob = bpy.data.objects.new("UW specks", me)
    scene.collection.objects.link(ob)
    ng = bpy.data.node_groups.new("UW specks", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    L = ng.links
    pts = N.new("GeometryNodePoints")
    pts.inputs["Count"].default_value = count
    rnd = N.new("FunctionNodeRandomValue")
    rnd.data_type = "FLOAT_VECTOR"
    rnd.inputs["Min"].default_value = (-half, -half, -half)
    rnd.inputs["Max"].default_value = (half, half, half)
    rnd.inputs["Seed"].default_value = seed
    tm = N.new("GeometryNodeInputSceneTime")
    drift = N.new("ShaderNodeVectorMath")
    drift.operation = "SCALE"
    drift.inputs[0].default_value = current
    L.new(tm.outputs["Seconds"], drift.inputs["Scale"])
    add = N.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    L.new(rnd.outputs["Value"], add.inputs[0])
    L.new(drift.outputs[0], add.inputs[1])
    # a slow wobble per speck (sine of time + its own phase)
    rnd2 = N.new("FunctionNodeRandomValue")
    rnd2.data_type = "FLOAT_VECTOR"
    rnd2.inputs["Min"].default_value = (0.0, 0.0, 0.0)
    rnd2.inputs["Max"].default_value = (6.28, 6.28, 6.28)
    rnd2.inputs["Seed"].default_value = seed + 1
    ph = N.new("ShaderNodeVectorMath")
    ph.operation = "ADD"
    L.new(rnd2.outputs["Value"], ph.inputs[0])
    tv = N.new("ShaderNodeCombineXYZ")
    for i in range(3):
        L.new(tm.outputs["Seconds"], tv.inputs[i])
    tvs = N.new("ShaderNodeVectorMath")
    tvs.operation = "MULTIPLY"
    tvs.inputs[1].default_value = (0.7, 0.9, 1.1)
    L.new(tv.outputs[0], tvs.inputs[0])
    L.new(tvs.outputs[0], ph.inputs[1])
    sn = N.new("ShaderNodeVectorMath")
    sn.operation = "SINE"
    L.new(ph.outputs[0], sn.inputs[0])
    wob = N.new("ShaderNodeVectorMath")
    wob.operation = "MULTIPLY_ADD"
    wob.inputs[1].default_value = (0.05, 0.05, 0.08)
    L.new(sn.outputs[0], wob.inputs[0])
    L.new(add.outputs[0], wob.inputs[2])
    # wrapped round the camera: cam + ((p - cam + half) mod 2 half) - half
    cam = N.new("GeometryNodeInputActiveCamera")
    info = N.new("GeometryNodeObjectInfo")
    info.transform_space = "ORIGINAL"
    L.new(cam.outputs[0], info.inputs["Object"])
    rel = N.new("ShaderNodeVectorMath")
    rel.operation = "SUBTRACT"
    L.new(wob.outputs[0], rel.inputs[0])
    L.new(info.outputs["Location"], rel.inputs[1])
    sh = N.new("ShaderNodeVectorMath")
    sh.operation = "ADD"
    sh.inputs[1].default_value = (half, half, half)
    L.new(rel.outputs[0], sh.inputs[0])
    md = N.new("ShaderNodeVectorMath")
    md.operation = "WRAP"
    md.inputs[1].default_value = (2 * half, 2 * half, 2 * half)
    md.inputs[2].default_value = (0.0, 0.0, 0.0)
    L.new(sh.outputs[0], md.inputs[0])
    back = N.new("ShaderNodeVectorMath")
    back.operation = "ADD"
    L.new(md.outputs[0], back.inputs[0])
    L.new(info.outputs["Location"], back.inputs[1])
    back2 = N.new("ShaderNodeVectorMath")
    back2.operation = "SUBTRACT"
    back2.inputs[1].default_value = (half, half, half)
    L.new(back.outputs[0], back2.inputs[0])
    setp = N.new("GeometryNodeSetPosition")
    L.new(pts.outputs[0], setp.inputs["Geometry"])
    L.new(back2.outputs[0], setp.inputs["Position"])
    # only under the water: drop the ones above z = -0.3 (the waves' troughs aside: a prototype)
    sepz = N.new("ShaderNodeSeparateXYZ")
    pos = N.new("GeometryNodeInputPosition")
    L.new(pos.outputs[0], sepz.inputs[0])
    gt = N.new("FunctionNodeCompare")
    gt.data_type = "FLOAT"
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = -0.4
    L.new(sepz.outputs["Z"], gt.inputs[0])
    dele = N.new("GeometryNodeDeleteGeometry")
    L.new(setp.outputs[0], dele.inputs["Geometry"])
    L.new(gt.outputs[0], dele.inputs["Selection"])
    ico = N.new("GeometryNodeMeshIcoSphere")
    ico.inputs["Radius"].default_value = 1.0
    ico.inputs["Subdivisions"].default_value = 1
    rs = N.new("FunctionNodeRandomValue")
    rs.data_type = "FLOAT"
    rs.inputs["Min"].default_value, rs.inputs["Max"].default_value = size
    rs.inputs["Seed"].default_value = seed + 2
    inst = N.new("GeometryNodeInstanceOnPoints")
    L.new(dele.outputs[0], inst.inputs["Points"])
    L.new(ico.outputs["Mesh"], inst.inputs["Instance"])
    L.new(rs.outputs["Value"], inst.inputs["Scale"])
    mat = bpy.data.materials.new("UW speck")
    mat.use_nodes = True
    p = mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.75, 0.8, 0.72, 1)
    p.inputs["Roughness"].default_value = 0.8
    p.inputs["Subsurface Weight"].default_value = 0.0
    me.materials.append(mat)
    smat = N.new("GeometryNodeSetMaterial")
    smat.inputs["Material"].default_value = mat
    L.new(inst.outputs[0], smat.inputs["Geometry"])
    out = N.new("NodeGroupOutput")
    L.new(smat.outputs[0], out.inputs[0])
    mod = ob.modifiers.new("UW specks", "NODES")
    mod.node_group = ng
    ob.visible_shadow = False
    return ob
