"""A texture's maps become one material (task 0509; owner's 0550 pick P2 (a)) – the Blender side of
``core/texture_maps.py``.

**The node set** (``build``) maps the pictures as the Fresing assets pack's own picture materials do: the part's
object coordinates, one picture per ``size_m`` metres, **box (tri-planar) projection** with a soft 0.2 blend – a STEP
part has no UVs to rely on. Colour (times the ambient occlusion), roughness (or gloss turned round), metal and the
height as a bump. A normal map is recognised but not used: it needs UVs, which box projection does not give – the
height map shows the relief (Poly Haven and ambientCG give one with every texture).

**The material is kept as an own material** (``write_folder``): ``material.json`` + ``material.blend`` (the material
with its pictures **packed inside**, ``fr_lib`` on it) + ``picture.png`` – the form 0273's Materials window lists, uses
and keeps in a project (appended, so the project opens on any PC). Two callers:

* Poly Haven's textures (``lib_polyhaven.py``): its maps are downloaded into the cache, the material is made there
  once (``source "polyhaven"``, CC0) and used like a library's material.
* **+ Add my own > A texture folder…** (``ops_texture_folder.py``, ``add_folder``): a folder of the user's own becomes a
  material in Mine (or a Department / Company folder that may be written), its real size asked once with a guess from
  the folder's name (else 1 m), ``fr_lib`` with ``source "own"`` as 0507's own items have.

0510 (ambientCG) calls the same two functions.
"""

from __future__ import annotations

import os

import bpy

from ..core import libraries as LB
from ..core import material_files as F
from ..core import texture_maps as TM

BLEND = 0.2                                  # box projection's blend (the pack's own pictures use the same)
BUMP_STRENGTH = 0.5
BUMP_SHARE = 0.01                            # the bump's height: this share of the picture's real size
NON_COLOUR = ("rough", "gloss", "metal", "ao", "arm", "height", "normal_gl", "normal_dx")
KEY = "fr_texture"                           # on the material: {"size_m": …, "maps": "colour, roughness …"}


def _image(path: str, role: str):
    img = bpy.data.images.load(path, check_existing=False)
    try:
        img.colorspace_settings.name = "Non-Color" if role in NON_COLOUR else "sRGB"
    except TypeError:                                   # a colour management without that name: leave Blender's own
        pass
    return img


def build(name: str, maps: dict, size_m: float, pack: bool = True):
    """A new material "name" from ``maps`` ({map: file}, ``TM.recognise``) at ``size_m`` metres per picture."""
    size = max(TM.SIZE_RANGE[0], min(TM.SIZE_RANGE[1], float(size_m or TM.DEFAULT_SIZE)))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.location = (300, 0)
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-1200, 0)
    mp = nodes.new("ShaderNodeMapping")
    mp.location = (-1000, 0)
    mp.inputs["Scale"].default_value = (1.0 / size,) * 3
    links.new(tc.outputs["Object"], mp.inputs["Vector"])
    tex = {}
    for i, role in enumerate(r for r in TM.ROLES if r in maps):
        if role in ("normal_gl", "normal_dx"):
            continue                                    # needs UVs (see the module's text)
        n = nodes.new("ShaderNodeTexImage")
        n.location = (-700, 300 - 280 * i)
        n.image = _image(maps[role], role)
        n.projection, n.projection_blend = "BOX", BLEND
        n.interpolation = "Linear"
        n.extension = "REPEAT"
        n.label = TM.ROLE_LABELS[role]
        links.new(mp.outputs["Vector"], n.inputs["Vector"])
        tex[role] = n
        if pack and n.image.packed_file is None:
            n.image.pack()
    ao = rough = metal = None
    if "arm" in tex:
        sep = nodes.new("ShaderNodeSeparateColor")
        sep.location = (-350, -300)
        links.new(tex["arm"].outputs["Color"], sep.inputs["Color"])
        ao, rough, metal = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    if "ao" in tex:
        ao = tex["ao"].outputs["Color"]
    if "rough" in tex:
        rough = tex["rough"].outputs["Color"]
    elif "gloss" in tex:
        inv = nodes.new("ShaderNodeInvert")
        inv.location = (-300, -100)
        links.new(tex["gloss"].outputs["Color"], inv.inputs["Color"])
        rough = inv.outputs["Color"]
    if "metal" in tex:
        metal = tex["metal"].outputs["Color"]
    colour = tex["colour"].outputs["Color"] if "colour" in tex else None
    if colour is not None and ao is not None:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.location = (-50, 250)
        mix.inputs["Factor"].default_value = 1.0
        links.new(colour, mix.inputs["A"])
        links.new(ao, mix.inputs["B"])
        colour = mix.outputs["Result"]
    if colour is not None:
        links.new(colour, bsdf.inputs["Base Color"])
    if rough is not None:
        links.new(rough, bsdf.inputs["Roughness"])
    if metal is not None:
        links.new(metal, bsdf.inputs["Metallic"])
    if "height" in tex:
        bump = nodes.new("ShaderNodeBump")
        bump.location = (50, -400)
        bump.inputs["Strength"].default_value = BUMP_STRENGTH
        bump.inputs["Distance"].default_value = BUMP_SHARE * size
        links.new(tex["height"].outputs["Color"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mat[KEY] = {"size_m": size, "maps": TM.summary(maps)}
    return mat


def _drop(mat) -> None:
    """Take a material made only to be written out (and its pictures) out of the open project again."""
    imgs = []
    if mat.node_tree is not None:
        imgs = [n.image for n in mat.node_tree.nodes if getattr(n, "image", None) is not None]
    bpy.data.materials.remove(mat)
    for img in imgs:
        if img.users == 0:
            bpy.data.images.remove(img)


def write_folder(folder: str, name: str, maps: dict, size_m: float, side: dict, description: str = "",
                 ident: str = "") -> str:
    """Write the material of ``maps`` into ``folder`` (made when needed): ``material.blend`` (packed pictures,
    ``fr_lib`` = ``side``), ``material.json``. The open project is left as it was. Returns ``folder``."""
    from . import material_picker as MP
    why = TM.usable(maps)
    if why:
        raise ValueError(why)
    os.makedirs(folder, exist_ok=True)
    mat = build(name, maps, size_m)
    try:
        LB.stamp(mat, side)
        mat_name = mat.name
        blend = os.path.join(folder, F.BLEND_NAME)
        tmp = blend + f".{os.getpid()}.tmp.blend"
        bpy.data.libraries.write(tmp, {mat}, fake_user=True, path_remap="NONE", compress=True)
        os.replace(tmp, blend)
    finally:
        _drop(mat)
    size = max(TM.SIZE_RANGE[0], min(TM.SIZE_RANGE[1], float(size_m or TM.DEFAULT_SIZE)))
    text = description or f"Made from a texture folder: {TM.summary(maps)}; {size:g} m per picture."
    data = F.new_material(name, "paint_satin", {}, text, side.get("author") if side.get("author") not in
                          ("", LB.UNKNOWN) else MP.author(), MP.app_version(), blend={"material": mat_name},
                          ident=ident)
    data["texture"] = {"size_m": size, "maps": {r: os.path.basename(p) for r, p in maps.items()}}
    F.write_json(folder, data)
    return folder


def add_folder(src: str, size_m: float, root: str, name: str = "") -> str:
    """**+ Add my own > A texture folder…**: the maps of ``src`` become a new material folder in ``root`` (a
    Materials folder; never over anything), with ``asset.json`` (``source "own"``). Returns the new folder;
    ValueError with a plain sentence when the folder holds no texture."""
    from . import material_picker as MP
    if not os.path.isdir(src):
        raise ValueError("Pick a folder with the texture's pictures in it.")
    files = TM.folder_files(src)
    maps = TM.recognise(files)
    why = TM.usable(maps)
    if why:
        raise ValueError(why)
    name = name or TM.material_name(src)
    folder = F.free_folder(root, name)
    side = LB.sidecar(name, "material", LB.OWN, licence=LB.OWN, pass_on=True, app=MP.app_version(),
                      size_m=None)
    try:
        write_folder(folder, name, maps, size_m, side)
        LB.write_sidecar(folder, side)
    except BaseException:
        import shutil
        shutil.rmtree(folder, ignore_errors=True)        # our own half-made folder only (free_folder made it new)
        raise
    return folder
