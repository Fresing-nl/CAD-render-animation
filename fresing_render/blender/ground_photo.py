"""Photo grounds (task 0632, from prep 0632's prototype – ``tasks/0632_prep/DESIGN.md``): a material of the Assets
window becomes a terrain slot's node group.

``group(scene, look_id)`` finds the project's copy of the material (``scene.fresing.project_materials[look_id]
.blend_mat``, appended "FRM <name>" by 0273's ``material_picker.remember``) and copies its node tree into a group
"FR ground photo <name>" with the outputs every ground's group has (task 0800, ``ground_looks.OUTS``: Color, Roughness,
Height, Normal) – what ``blender/ground_looks.material`` mixes into its one shader:

- **every node before the shader is copied as it is** (its settings, its inputs' values, its links), so any material
  works – a Poly Haven / ambientCG texture made by ``texture_material.build``, a texture folder of Mine, a hand-made one;
- the **Texture Coordinate** node's Object / Generated / UV outputs are replaced by the world position (Geometry >
  Position): every tile is an object of its own standing at its corner, so object coordinates would start the
  picture again at each tile's border (a seam); box projection stays (its sides draw a cliff from the side);
- its **shader** is the Principled BSDF (else the first BSDF) behind the Material Output's Surface: what goes into its
  colour and roughness becomes the group's. Metal, coat, sheen … are dropped (ground is never metal; a linked Metallic
  doubled the render time, prep finding F2), Displacement and Volume too;
- the **height** is what its Bump node reads (the texture's height picture), else it is worked out from the colour (dark
  = low), which then makes the bump too; whatever its Normal reads is kept. Height is stretched to
  0 … 1 round the picture's own mean, so it counts the same at a border whatever the picture's contrast;
- the **repeat breaker** (owner, Q2: always, on the colour picture only – ~1.3 × the app's looks): the colour picture
  gets a twin that reads it turned and shifted, and a large soft noise mixes the two
  (``core/ground_photo.break_numbers``);
- the group carries the material's ``fr_lib`` stamp (0507) – the travel check (0512) lists it as ONE row with the
  material's own name, and its grey stand-in keeps the outputs (``travel_check._grey_outputs``).

A look id whose material is not in the project (the copy was removed by hand) draws its kind's app look and says so
(``problem``). Nothing here runs per frame or per brush dab: the group is made when a slot's look changes.
"""

from __future__ import annotations

import bpy

from ..core import ground_photo as GP
from ..core import libraries as LB

GROUP_PREFIX = "FR ground photo "
LOOK_TAG = "fr_ground_look"       # the same tag as the app's looks' groups (``ground_looks.LOOK_TAG``)
KEY = "fr_ground_photo_key"       # ``GP.group_key`` of what the group was made from
SWATCH = "fr_ground_swatch"       # the colour picture's mean (linear RGB)
SIZE = "fr_ground_size"           # the picture's real size (m), from the material's ``fr_texture``
BREAKER = True                    # the owner's Q2 answer: the repeat breaker always on, on the colour picture only
TEXCOORD_OUTS = ("Object", "Generated", "UV")
_SKIP_PROPS = {"rna_type", "name", "label", "location", "width", "height", "dimensions", "type", "bl_idname",
               "bl_label", "bl_description", "bl_icon", "bl_static_type", "bl_width_default", "bl_width_min",
               "bl_width_max", "bl_height_default", "bl_height_min", "bl_height_max", "inputs", "outputs",
               "internal_links", "parent", "select", "show_options", "show_preview", "hide", "mute",
               "show_texture", "use_custom_color", "color", "warning_propagation", "location_absolute", "color_tag"}


# ---------------------------------------------------------------------------------------------------- finding

def material_of(scene, look_id: str):
    """The project's copy of the picker material ``look_id`` names (None: not in the project)."""
    if scene is None or not GP.is_photo(look_id):
        return None
    pm = scene.fresing.project_materials.get(look_id)
    if pm is None or not pm.blend_mat:
        return None
    return bpy.data.materials.get(pm.blend_mat)


def problem(scene, look_id: str) -> str:
    if not GP.is_photo(look_id):
        return ""
    if material_of(scene, look_id) is None:
        return "Its material is no longer in this project – the slot shows its kind's own look. Pick it again."
    return ""


def _stamp_of(mat) -> str:
    """A fingerprint of the material copy: its name, the pictures it reads and their sizes."""
    imgs = sorted(f"{n.image.name}:{n.image.size[0]}x{n.image.size[1]}" for n in mat.node_tree.nodes
                  if getattr(n, "image", None) is not None)
    return f"{mat.name}|{mat.get('fr_own_stamp', '')}|{'|'.join(imgs)}"


# ---------------------------------------------------------------------------------------------------- copying

def _copy_props(src, dst) -> None:
    for p in src.bl_rna.properties:
        k = p.identifier
        if k in _SKIP_PROPS or p.is_readonly:
            continue
        try:
            setattr(dst, k, getattr(src, k))
        except (AttributeError, TypeError, ValueError, RuntimeError):
            pass
    if src.bl_idname == "ShaderNodeValToRGB":
        _copy_ramp(src.color_ramp, dst.color_ramp)
    for i, s in enumerate(src.inputs):
        if i < len(dst.inputs) and hasattr(s, "default_value") and hasattr(dst.inputs[i], "default_value"):
            try:
                dst.inputs[i].default_value = s.default_value
            except (TypeError, ValueError, AttributeError):
                pass


def _copy_ramp(a, b) -> None:
    b.interpolation = a.interpolation
    b.color_mode = a.color_mode
    while len(b.elements) > 1:
        b.elements.remove(b.elements[-1])
    b.elements[0].position = a.elements[0].position
    b.elements[0].color = a.elements[0].color
    for e in a.elements[1:]:
        n = b.elements.new(e.position)
        n.color = e.color


def _sock_index(sockets, s) -> int:
    for i, x in enumerate(sockets):
        if x == s:
            return i
    return -1


MEAN_SIDE = 256                   # a larger picture is read from a copy scaled to this (a 4k picture: 256 MB of floats)
NO_PICTURE = ((0.3, 0.3, 0.3), 0.15)


def _numbers(img) -> tuple:
    """The picture's mean colour (linear – Blender's float pixels of an sRGB picture are linear) and the spread
    (standard deviation) of its brightness."""
    import numpy as np
    small = None
    try:
        w, h = img.size
        if not w or not h:
            return NO_PICTURE
        if w * h > MEAN_SIDE * MEAN_SIDE:
            small = img.copy()
            small.scale(MEAN_SIDE, MEAN_SIDE)
            img, w, h = small, MEAN_SIDE, MEAN_SIDE
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        rgb = px.reshape(-1, 4)[:, :3]
        return tuple(float(v) for v in rgb.mean(axis=0)), float((rgb @ np.array(LUMA, np.float32)).std())
    except (RuntimeError, ValueError, AttributeError):
        return NO_PICTURE
    finally:
        if small is not None:
            bpy.data.images.remove(small)


LUMA = (0.2126, 0.7152, 0.0722)


def _shader(surface):
    """The shader node a Material Output draws: the Principled BSDF behind its Surface, else the first shader with a
    colour of its own (None: neither)."""
    if surface is None or not surface.inputs["Surface"].is_linked:
        return None
    todo, seen, first = [surface.inputs["Surface"].links[0].from_node], set(), None
    while todo:
        n = todo.pop(0)
        if n.name in seen:
            continue
        seen.add(n.name)
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            return n
        if first is None and "BSDF" in n.outputs and "Color" in n.inputs:
            first = n
        todo += [lk.from_node for s in n.inputs if s.type == "SHADER" for lk in s.links]
    return first


def _behind(sock, kind: str):
    """The node of ``kind`` a linked input reads, reroutes passed over (None: another node, or no link)."""
    while sock is not None and sock.is_linked:
        n = sock.links[0].from_node
        if n.bl_idname != "NodeReroute":
            return n if n.bl_idname == kind else None
        sock = n.inputs[0]
    return None


def build(ng, mat, look_id: str, breaker: bool) -> None:
    """Copy ``mat``'s tree into the group ``ng`` (cleared first) as described in the module's text."""
    from . import ground_looks as GL
    src = mat.node_tree
    surface = next((n for n in src.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.is_active_output), None) \
        or next((n for n in src.nodes if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    shader = _shader(surface)
    n_in = shader.inputs.get("Normal") if shader is not None else None
    bump = _behind(n_in, "ShaderNodeBump")
    out = GL.new_outputs(ng)
    nodes, links = ng.nodes, ng.links
    pos = nodes.new("ShaderNodeNewGeometry")
    pos.label = "World position"
    made = {}
    xs = [n.location.x for n in src.nodes] or [0.0]
    pos.location = (min(xs) - 300, 0)
    for n in src.nodes:
        if n.bl_idname in ("ShaderNodeOutputMaterial", "ShaderNodeTexCoord", "NodeFrame") \
                or any(o.type == "SHADER" for o in n.outputs):
            continue                                      # (the shader itself: the terrain's material has the one)
        m = nodes.new(n.bl_idname)
        m.location = n.location
        m.label = n.label
        _copy_props(n, m)
        made[n.name] = m
    out.location = ((surface.location.x if surface else max(xs)) + 200, 0)
    for lk in src.links:
        a, b = lk.from_node, lk.to_node
        if b.name not in made:
            continue
        dst = made[b.name].inputs[_sock_index(b.inputs, lk.to_socket)]
        if a.bl_idname == "ShaderNodeTexCoord":
            if lk.from_socket.name in TEXCOORD_OUTS:
                links.new(pos.outputs["Position"], dst)
            else:                                     # Normal, Window, Reflection … – a geometry output of its own
                tc = made.get("__tc") or nodes.new("ShaderNodeTexCoord")
                made["__tc"] = tc
                links.new(tc.outputs[lk.from_socket.name], dst)
            continue
        if a.name not in made:
            continue
        links.new(made[a.name].outputs[_sock_index(a.outputs, lk.from_socket)], dst)
    # an image whose Vector is not linked reads UVs: give it the world position (scaled by the picture's size)
    size = size_of(mat)
    for m in list(made.values()):
        if m.bl_idname == "ShaderNodeTexImage" and not m.inputs["Vector"].is_linked:
            sc = nodes.new("ShaderNodeVectorMath")
            sc.operation = "SCALE"
            sc.inputs["Scale"].default_value = 1.0 / size
            sc.location = (m.location.x - 200, m.location.y)
            links.new(pos.outputs["Position"], sc.inputs[0])
            links.new(sc.outputs["Vector"], m.inputs["Vector"])
    colour = next((m for m in made.values() if m.bl_idname == "ShaderNodeTexImage" and m.image is not None
                   and m.image.colorspace_settings.name != "Non-Color"), None)
    mean, spread = _numbers(colour.image) if colour is not None else (tuple(mat.diffuse_color[:3]), 0.15)
    ng[SWATCH] = GP.swatch(mean)
    _outputs(ng, out, made, shader, bump, size, (sum(c * f for c, f in zip(mean, LUMA)), spread))
    if breaker:                                              # (after the outputs: they read the broken picture too)
        imgs = [m for m in made.values() if m.bl_idname == "ShaderNodeTexImage" and m.image is not None
                and m.image.colorspace_settings.name != "Non-Color"]
        _break_repeats(ng, imgs, size)
    ng[SIZE] = size
    ng[LOOK_TAG] = look_id
    ng[KEY] = GP.group_key(look_id, _stamp_of(mat), breaker)
    st = LB.read_stamp(mat) if LB.STAMP in mat else None
    if st is not None:
        LB.stamp(ng, st)


def _outputs(ng, out, made: dict, shader, bump, size: float, bright: tuple) -> None:
    """The group's outputs from what went into the material's ``shader`` (``bump`` = its Bump node, ``bright`` = the
    colour picture's mean and spread of brightness)."""
    from . import ground_looks as GL
    b = GL.Nodes(ng)
    b.x = out.location.x - 400

    def got(name, default):
        """The copied socket behind the shader's input ``name``, else its value."""
        s = shader.inputs.get(name) if shader is not None else None
        if s is None:
            return default
        return _copied(ng, made, s) or s.default_value
    colour = got("Base Color" if shader is not None and "Base Color" in shader.inputs else "Color",
                 (*ng[SWATCH], 1.0))
    b.put(out.inputs["Color"], colour)
    b.put(out.inputs["Roughness"], got("Roughness", 0.85))
    normal = _copied(ng, made, shader.inputs["Normal"]) if shader is not None and "Normal" in shader.inputs else None
    raw = _copied(ng, made, bump.inputs["Height"]) if bump is not None else None
    mid, spread, sign = 0.5, 0.15, 1.0
    if raw is not None:
        sign = -1.0 if bump.invert else 1.0
        pic = _behind(bump.inputs["Height"], "ShaderNodeTexImage")
        if pic is not None and pic.image is not None:
            rgb, spread = _numbers(pic.image)
            mid = sum(c * f for c, f in zip(rgb, LUMA))
    elif isinstance(colour, bpy.types.NodeSocket):              # no height picture: dark is low
        bw = b.new("ShaderNodeRGBToBW")
        b.links.new(colour, bw.inputs[0])
        raw, (mid, spread) = bw.outputs[0], bright
        if normal is None:
            bn = b.new("ShaderNodeBump")
            bn.inputs["Strength"].default_value = 0.5
            bn.inputs["Distance"].default_value = GP.COLOUR_RELIEF * size
            b.links.new(raw, bn.inputs["Height"])
            normal = bn.outputs["Normal"]
    if normal is None:
        normal = next(x for x in ng.nodes if x.bl_idname == "ShaderNodeNewGeometry").outputs["Normal"]
    b.put(out.inputs["Normal"], normal)
    if raw is None:
        b.put(out.inputs["Height"], 0.5)
    else:
        k = sign / (4.0 * max(spread, 0.01))
        b.put(out.inputs["Height"], b.math("MULTIPLY_ADD", raw, k, 0.5 - mid * k, clamp=True))
    GL.far_is_near(ng, out)


def _copied(ng, made: dict, sock):
    """The socket in the group that stands for what ``sock`` (an input of the material's own tree) reads, by the copied
    node; None when it is not linked."""
    if not sock.is_linked:
        return None
    a, s = sock.links[0].from_node, sock.links[0].from_socket
    i = _sock_index(a.outputs, s)
    if a.name in made:
        return made[a.name].outputs[i]
    pos = next(n for n in ng.nodes if n.bl_idname == "ShaderNodeNewGeometry")
    return pos.outputs["Position"]                             # (a Texture Coordinate straight into the shader)


def size_of(mat) -> float:
    try:
        return float(dict(mat.get("fr_texture", {})).get("size_m") or GP.DEFAULT_SIZE)
    except (TypeError, ValueError):
        return GP.DEFAULT_SIZE


def _break_repeats(ng, images, size: float) -> None:
    """Each image gets a twin reading the same picture turned and shifted; ONE noise (world position, a few pictures
    across) mixes every pair the same way – colour, roughness and height change together."""
    if not images:
        return
    nodes, links = ng.nodes, ng.links
    num = GP.break_numbers(size)
    pos = next(n for n in nodes if n.bl_idname == "ShaderNodeNewGeometry")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (pos.location.x + 200, -900)
    noise.inputs["Scale"].default_value = num["noise_scale"] / size
    noise.inputs["Detail"].default_value = 2.0
    links.new(pos.outputs["Position"], noise.inputs["Vector"])
    band = nodes.new("ShaderNodeMapRange")
    band.location = (pos.location.x + 400, -900)
    band.inputs["From Min"].default_value = num["low"]
    band.inputs["From Max"].default_value = num["high"]
    links.new(noise.outputs["Fac"], band.inputs["Value"])
    fac = band.outputs["Result"]
    for img in images:
        vec_from = img.inputs["Vector"].links[0].from_socket if img.inputs["Vector"].is_linked else None
        rot = nodes.new("ShaderNodeVectorRotate")
        rot.rotation_type = "Z_AXIS"
        rot.inputs["Angle"].default_value = num["angle"]
        rot.location = (img.location.x - 220, img.location.y - 160)
        add = nodes.new("ShaderNodeVectorMath")
        add.operation = "ADD"
        add.inputs[1].default_value = (num["shift"][0], num["shift"][1], 0.0)
        add.location = (img.location.x - 120, img.location.y - 160)
        if vec_from is not None:
            links.new(vec_from, rot.inputs["Vector"])
        links.new(rot.outputs["Vector"], add.inputs[0])
        twin = nodes.new("ShaderNodeTexImage")
        twin.location = (img.location.x, img.location.y - 160)
        _copy_props(img, twin)
        twin.label = (img.label or "picture") + " (turned)"
        links.new(add.outputs["Vector"], twin.inputs["Vector"])
        for out_name in ("Color", "Alpha"):
            users = [lk.to_socket for lk in img.outputs[out_name].links]
            if not users:
                continue
            mix = nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA" if out_name == "Color" else "FLOAT"
            mix.location = (img.location.x + 220, img.location.y - (0 if out_name == "Color" else 80))
            a_in, b_in = ((mix.inputs[6], mix.inputs[7]) if out_name == "Color" else (mix.inputs[2], mix.inputs[3]))
            links.new(fac, mix.inputs[0])
            links.new(img.outputs[out_name], a_in)
            links.new(twin.outputs[out_name], b_in)
            res = mix.outputs[2] if out_name == "Color" else mix.outputs[0]
            for to in users:
                links.new(res, to)


# ---------------------------------------------------------------------------------------------------- the slot group

def group(scene, look_id: str):
    """The slot group of a picker material (made once, made again when its material copy or the breaker changed);
    None when the material is not in the project (``problem`` says so; the caller draws the kind's look)."""
    mat = material_of(scene, look_id)
    if mat is None or mat.node_tree is None:
        return None
    breaker = bool(BREAKER)
    want = GP.group_key(look_id, _stamp_of(mat), breaker)
    ng = next((g for g in bpy.data.node_groups if g.get(LOOK_TAG) == look_id and g.bl_idname == "ShaderNodeTree"
               and g.library is None), None)
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP_PREFIX + mat.name.removeprefix("FRM "), "ShaderNodeTree")
    if ng.get(KEY) != want:
        build(ng, mat, look_id, breaker)
    return ng


def swatch(scene, look_id: str):
    ng = group(scene, look_id)
    return tuple(ng[SWATCH]) if ng is not None and SWATCH in ng else None


def key(scene, look_id: str) -> str:
    """What the terrain material's key holds for this slot (its group is made again when it changes)."""
    mat = material_of(scene, look_id)
    return GP.group_key(look_id, _stamp_of(mat), bool(BREAKER)) if mat is not None else "missing"


# ---------------------------------------------------------------------------------------------------- test texture

TEST_NAME = "Gravel path 2 m"            # the made-up texture's name: "gravel" makes the kind offer show on Grass


def make_test_texture(work: str, name: str = TEST_NAME):
    """A made-up ground texture of Mine (colour, roughness, height pictures with grain, 2 m across) written the way
    Assets > Add my own > A texture folder… writes one, into ``work`` – never a download, never the user's folders.
    Returns its Assets window entry (listed in the window at once). Tests, the PC check, the tour, the real-app test."""
    import os

    import numpy as np

    from . import material_picker as MP
    from . import texture_material
    from ..core import material_files as F
    src = os.path.join(work, "ground texture", name)
    os.makedirs(src, exist_ok=True)
    rng = np.random.default_rng(632)
    n = 64
    grain = rng.random((n, n, 1)).astype(np.float32)
    for fn, rgb in (("ground_diff_1k.png", (0.42, 0.36, 0.28)), ("ground_rough_1k.png", (0.85, 0.85, 0.85)),
                    ("ground_disp_1k.png", (0.5, 0.5, 0.5))):
        img = bpy.data.images.new("fr ground test texture", n, n)
        px = np.ones((n, n, 4), np.float32)
        px[..., :3] = np.clip(np.array(rgb, np.float32) * (0.55 + 0.9 * grain), 0.0, 1.0)
        img.pixels.foreach_set(px.reshape(-1))
        img.filepath_raw, img.file_format = os.path.join(src, fn), "PNG"
        img.save()
        bpy.data.images.remove(img)
    root = os.path.join(work, "ground texture", "Mine")
    os.makedirs(root, exist_ok=True)
    folder = os.path.join(root, name)
    if not os.path.isfile(os.path.join(folder, "material.json")):
        folder = texture_material.add_folder(src, 2.0, root, name=name)
    e = F.read_folder(folder, "mine", "Mine")
    MP._added(e)
    return e
