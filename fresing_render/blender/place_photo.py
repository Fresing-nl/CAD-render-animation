"""The photo from above on the ground of a real place in the Netherlands (task 0863f): a tick on the page, off from the start.

Seen from high up the ground wears the photo; near the ground the app's own grounds stay, because a photo from above has
houses, cars and their shadows lying flat on it. How high the camera is decides, for the whole picture alike: under ``LOW``
metres above the ground nothing of the photo, from ``HIGH`` on only the photo, in between a mix. Streets, houses, water and
plants are the app's own at every height.

**One picture** ("FR place photo") in square pieces (a UDIM tiled image), packed in the project: a render job, a copy and
another PC have it without the folder beside the project. **One node group** round it, put before the output of every
material of the terrain (``apply``); ``ground_looks.material`` puts it in again when it makes a material anew (``again``).
Which materials have it stands on the materials (``TAG`` = the picture's name). A photo that is taken off stays in the project
(``KEPT`` on the materials): the tick brings it back, also where the folder beside the project is gone.
"""

from __future__ import annotations

import os
import shutil
import tempfile

import bpy

from ..core import place_nl

GROUP = "FR place photo"
IMAGE = "FR place photo"
TAG = "fr_place_photo"          # on the material, the picture and the node group: the picture's name
KEPT = "fr_place_photo_off"     # on the material: the picture that lay on it, off now
LOW, HIGH = 60.0, 120.0         # m of the camera above the ground: from here on a little, from here on all of it
BRIGHT = 0.8                    # the photo holds its own sunlight: its colours x this, or the sun shines twice


def whole(data: bytes) -> bool:
    """The picture can be read to its last line (any thread; about 0.03 s a piece). Blender's own picture library looks; where
    it is not there (Blender as a Python module) ``place_nl.jpeg_size`` has to do."""
    try:
        import OpenImageIO as oiio
    except ImportError:
        return True
    fd, path = tempfile.mkstemp(prefix="fresing_photo_", suffix=".jpg")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        im = oiio.ImageInput.open(path)
        if not im:
            oiio.geterror()                                # (taken, or it is printed at the end)
            return False
        ok = im.read_image("uint8") is not None and not im.geterror()
        im.close()
        return ok
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _load(photo) -> bpy.types.Image:
    """The pieces as one tiled picture, packed."""
    pl = photo.plan
    if len(photo.pieces) != pl.columns * pl.rows or pl.columns > 10:
        raise ValueError("the photo's pieces do not fit together")
    if any(place_nl.jpeg_size(data) != (pl.size, pl.size) for data in photo.pieces):
        raise ValueError("a piece of the photo is damaged")
    folder = tempfile.mkdtemp(prefix="fresing_photo_")
    im = None
    try:
        for k, data in enumerate(photo.pieces):
            with open(os.path.join(folder, f"photo.{_tile(pl, k)}.jpg"), "wb") as fh:
                fh.write(data)
        im = bpy.data.images.load(os.path.join(folder, "photo.1001.jpg"))
        im.name = IMAGE
        im.source = "TILED"
        im.filepath_raw = os.path.join(folder, "photo.<UDIM>.jpg")
        for k in range(1, len(photo.pieces)):
            im.tiles.new(tile_number=_tile(pl, k))
        im.colorspace_settings.name = "sRGB"
        im.pack()
        if not im.packed_files or len(im.packed_files) != len(photo.pieces):
            raise ValueError("the photo could not be put in the project")
        im[TAG] = im.name
        return im
    except Exception:
        if im is not None:
            bpy.data.images.remove(im)
        raise
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _tile(pl, k: int) -> int:
    return 1001 + k % pl.columns + 10 * (k // pl.columns)


def _group(im, turn) -> bpy.types.ShaderNodeTree:
    ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    ng[TAG] = im.name
    ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    new, link = ng.nodes.new, ng.links.new
    gin, out = new("NodeGroupInput"), new("NodeGroupOutput")
    pos = new("ShaderNodeNewGeometry")
    at = new("ShaderNodeMapping")
    at.vector_type = "POINT"
    s, angle, dx, dy = turn
    at.inputs["Scale"].default_value = (s, s, 0.0)
    at.inputs["Rotation"].default_value = (0.0, 0.0, angle)
    at.inputs["Location"].default_value = (dx, dy, 0.0)
    link(pos.outputs["Position"], at.inputs["Vector"])
    tex = new("ShaderNodeTexImage")
    tex.image, tex.interpolation = im, "Linear"
    link(at.outputs[0], tex.inputs["Vector"])
    # how high the camera is above this spot
    cam = new("ShaderNodeVectorTransform")
    cam.vector_type, cam.convert_from, cam.convert_to = "POINT", "CAMERA", "WORLD"
    cam.inputs[0].default_value = (0.0, 0.0, 0.0)
    up, here = new("ShaderNodeSeparateXYZ"), new("ShaderNodeSeparateXYZ")
    link(cam.outputs[0], up.inputs[0])
    link(pos.outputs["Position"], here.inputs[0])
    high = new("ShaderNodeMath")
    high.operation = "SUBTRACT"
    link(up.outputs["Z"], high.inputs[0])
    link(here.outputs["Z"], high.inputs[1])
    share = new("ShaderNodeMapRange")
    share.interpolation_type = "SMOOTHSTEP"
    share.inputs["From Min"].default_value, share.inputs["From Max"].default_value = LOW, HIGH
    link(high.outputs[0], share.inputs["Value"])
    dim = new("ShaderNodeMix")
    dim.data_type, dim.blend_type = "RGBA", "MULTIPLY"
    dim.inputs[0].default_value = 1.0
    dim.inputs[7].default_value = (BRIGHT, BRIGHT, BRIGHT, 1.0)
    link(tex.outputs["Color"], dim.inputs[6])
    flat = new("ShaderNodeBsdfDiffuse")
    link(dim.outputs[2], flat.inputs["Color"])
    mix = new("ShaderNodeMixShader")
    link(share.outputs[0], mix.inputs[0])
    link(gin.outputs[0], mix.inputs[1])
    link(flat.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs[0])
    for i, n in enumerate(ng.nodes):
        n.location = (200 * (i % 6), -260 * (i // 6))
    return ng


def _mine(node) -> bool:
    return node.bl_idname == "ShaderNodeGroup" and node.node_tree is not None and node.node_tree.get(TAG) is not None


def _wrap(mat, ng) -> None:
    """The photo's group behind the ground's own shader, under whatever lies over it (snow, a cutaway)."""
    from . import weather_look as WL
    nt = mat.node_tree
    if nt is None:
        return
    over = (*WL._outer_groups(), WL.GROUP, "FR seasonal ground")
    for out in [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"]:
        sock = out.inputs["Surface"]
        while sock.is_linked and any(WL._is(sock.links[0].from_node, g) for g in over):
            sock = sock.links[0].from_node.inputs[0]
        if not sock.is_linked or _mine(sock.links[0].from_node):
            continue
        came = sock.links[0].from_socket
        node = nt.nodes.new("ShaderNodeGroup")
        node.node_tree, node.name = ng, GROUP
        node.location = (out.location.x - 200, out.location.y - 300)
        nt.links.remove(sock.links[0])
        nt.links.new(came, node.inputs[0])
        nt.links.new(node.outputs[0], sock)
    mat[TAG] = ng[TAG]


def _unwrap(mat) -> None:
    nt = mat.node_tree
    for node in [n for n in nt.nodes if _mine(n)] if nt is not None else ():
        came = node.inputs[0].links[0].from_socket if node.inputs[0].is_linked else None
        for lk in list(node.outputs[0].links):
            to = lk.to_socket
            nt.links.remove(lk)
            if came is not None:
                nt.links.new(came, to)
        nt.nodes.remove(node)
    for key in (TAG, KEPT):
        if key in mat:
            del mat[key]


def again(mat, like=None) -> None:
    """A material of the terrain that was made anew gets the photo back (or, a new one, the photo ``like`` has)."""
    name = mat.get(TAG) or (like.get(TAG) if like is not None else None)
    if name:
        ng = next((g for g in bpy.data.node_groups if g.get(TAG) == name and g.library is None), None)
        if ng is not None:
            _wrap(mat, ng)


def _materials(scene) -> list:
    from . import maker_terrain as MT
    coll = MT.collection(scene)
    return list(dict.fromkeys(m for o in coll.objects if o.type == "MESH" for m in o.data.materials if m is not None)) \
        if coll is not None else []


def on(scene) -> bool:
    """The photo lies on this scene's ground."""
    return any(m.get(TAG) for m in _materials(scene)[:12])


def _tree(name) -> bpy.types.ShaderNodeTree | None:
    return next((g for g in bpy.data.node_groups if name and g.get(TAG) == name and g.library is None), None)


def kept(scene) -> str:
    """The name of the photo that was taken off this scene's ground and is still in the project, "" = none."""
    return next((m[KEPT] for m in _materials(scene) if m.get(KEPT) and _tree(m[KEPT]) is not None), "")


def off(scene) -> None:
    """The photo off the ground; it stays in the project for ``back``."""
    mats = _materials(scene)
    name = next((m[TAG] for m in mats if m.get(TAG)), "")
    if not name:
        return
    for m in mats:
        _unwrap(m)
        m[KEPT] = name
    if (ng := _tree(name)) is not None:
        ng.use_fake_user = True                    # (nothing uses it now: or it would not be saved)


def back(scene) -> bool:
    """The photo that was taken off lies on the ground again."""
    if (ng := _tree(kept(scene))) is None:
        return False
    for m in _materials(scene):
        _unwrap(m)
        _wrap(m, ng)
    ng.use_fake_user = False
    return True


def apply(scene, photo) -> bool:
    """The photo on the scene's ground, in place of one that lies there; None takes it out of the project. True when it lies
    there now."""
    mats = _materials(scene)
    im = _load(photo) if photo is not None and mats else None        # (first: one that cannot be read leaves the last one)
    for m in mats:
        _unwrap(m)
    if im is not None:
        ng = _group(im, photo.plan.turn)
        for m in mats:
            _wrap(m, ng)
    clear()
    return photo is not None and bool(mats)


def clear() -> None:
    """Photos no material shows any more."""
    used = {m.get(key) for m in bpy.data.materials if m.users for key in (TAG, KEPT) if m.get(key)}
    for ng in [g for g in bpy.data.node_groups if g.get(TAG) is not None and g.library is None and g[TAG] not in used]:
        bpy.data.node_groups.remove(ng)
    for im in [i for i in bpy.data.images if i.get(TAG) is not None and i.library is None and not i.users]:
        bpy.data.images.remove(im)
