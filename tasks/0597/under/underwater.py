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
