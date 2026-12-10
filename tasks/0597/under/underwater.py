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


def water_body(scene, clarity: float = 12.0, light: float = 1.0, haze=None, absorb_red: float = 0.0):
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
        nt.links.new(nsock, glass.inputs["Normal"])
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
    if absorb_red:
        ab2 = _n(nt, "ShaderNodeVolumeAbsorption", Color=(0, 1, 1, 1), Density=absorb_red)
        add0 = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(vol, add0.inputs[0])
        nt.links.new(ab2.outputs[0], add0.inputs[1])
        vol = add0.outputs[0]
    glow = _n(nt, "ShaderNodeEmission", Color=(*haze, 1), Strength=sigma * light)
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
