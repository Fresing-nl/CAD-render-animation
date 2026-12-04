"""The small looks ask the Fresing assets pack first (task 0363, study 0344 P10).

Marine looks, tool marks, the weld materials and the chips each have a code look that works without the pack. Each asks
here whether the project has a pack look under the same id (``assets.get`` – the project's own copy, else the pack when
the project's source is "pack", else nobody) and builds today's code look when the answer is "code", when the group does
not fit its contract (``core/assets_small.missing_sockets``) or when anything goes wrong. Never raises. Nothing here
changes a stamp, ``LOOK_VERSION`` or a load handler: a project keeps its looks until "Use the new Fresing looks" (0359).

* ``group(full_id)`` – the pack's node group for ``full_id`` or None.
* ``through(b, grp, color, x, y)`` – put a material-style group into the material that is being built: ``Colour`` in
  (what the code look worked out), ``(Colour, Metallic, Roughness, Normal)`` sockets out.

**"Use the new Fresing looks" in a code project (task 0359).** ``register()`` gives 0355's update engine
(``assets.changes`` / ``assets.apply``) what a project made with the code looks would change, and how:

* kind ``effect`` – **groups** whose look asks the pack for an id the pack has (today the marine looks; 0360 adds its
  ids to ``GROUP_IDS``): one ``Change`` per group, its text the group's name. ``apply`` builds the group's material
  again from the group's own settings (material, colour, wear, finish, rust, Adjust) – nothing of the group changes.
* kind ``light`` – the **world**'s light picture (``light:<kind>``, task 0361) when the pack has it: the world is made
  again from the scene's settings (``world.apply``), so it takes the pack's picture under the same name.

Both make the project's source ``pack`` first (the looks then ask the pack); ``apply`` writes it again at its end.
"""

from __future__ import annotations

import bpy

from ..core import assets_keep as K
from ..core import assets_small as core
from . import assets

_ONCE: set = set()


def _scene(scene=None):
    return scene if scene is not None else getattr(bpy.context, "scene", None) or (
        bpy.data.scenes[0] if len(bpy.data.scenes) else None)


def _names(ng) -> tuple:
    ins, outs = [], []
    for it in ng.interface.items_tree:
        if it.item_type == "SOCKET":
            (ins if it.in_out == "INPUT" else outs).append(it.name)
    return ins, outs


def group(full_id: str, scene=None):
    """The pack's node group for ``full_id`` ("effect:toolmarks", "material:paint_marine_growth" …) – the project's own
    copy or one brought now (use it at once: a copy has no users until a material holds it) – or None: the code look
    builds. Without a pack this is one dictionary look-up."""
    try:
        sc = _scene(scene)
        if sc is None:
            return None
        ans = assets.get(sc, full_id)
        if ans.source == "code" or ans.datablock is None:
            return None
        ng = ans.datablock
        if not isinstance(ng, bpy.types.ShaderNodeTree):
            return None
        bad = core.missing_sockets(full_id, *_names(ng))
        if bad:
            if (full_id, ng.name) not in _ONCE:
                _ONCE.add((full_id, ng.name))
                print(f"Fresing Render (assets): {full_id} is not used – {core.NOTE_NOT_USED} Missing: {', '.join(bad)}")
            return None
        return ng
    except Exception as exc:  # noqa: BLE001 - the code look always works
        print("Fresing Render (assets): small look", full_id, "–", exc)
        return None


def through(b, grp, color, x: float = 0.0, y: float = 0.0, name: str = ""):
    """A group node of the pack's look in the builder's tree: ``color`` (a socket or a colour) goes into ``Colour``.
    Returns the group's ``(Colour, Metallic, Roughness, Normal)`` sockets."""
    g = b.node("ShaderNodeGroup", x, y)
    g.node_tree = grp
    g.label = "Fresing look"
    if name:
        g.name = name                       # the code look's node name: what finds "this material has that look" still does
    g.width = 220
    if "Colour" in g.inputs and color is not None:
        b.put(g.inputs["Colour"], color)
    return g.outputs["Colour"], g.outputs["Metallic"], g.outputs["Roughness"], g.outputs["Normal"]


def forget() -> None:
    _ONCE.clear()
    _PICS.clear()


_PICS: dict = {}            # task 0360: (pack version, picture path) -> the file is there (the picker's draw asks)


# ---------------------------------------------------------------------------
# "Use the new Fresing looks" in a code project (task 0359)
# ---------------------------------------------------------------------------

def _marine_ids(g) -> list:
    from ..core import materials_lib
    try:
        spec = materials_lib.get(g.material)
    except Exception:  # noqa: BLE001 - an unknown material id: nothing of the pack
        return []
    m = spec.get("marine") if isinstance(spec, dict) else None
    if not m:
        return []
    code = core.MARINE.get(str(m.get("kind", "GROWTH")).upper())
    return [f"material:{code}"] if code else []


#: functions group -> [pack ids its look asks for]; 0360 adds its own (``material:<id>``, ``finish:<id>``)
GROUP_IDS: list = [_marine_ids]


def group_ids(g) -> list:
    out = []
    for f in GROUP_IDS:
        try:
            out += [x for x in f(g) if x not in out]
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render (assets): group ids –", exc)
    return out


def _uses_pack(mat, ids) -> bool:
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        return False
    for n in nt.nodes:
        tree = getattr(n, "node_tree", None)
        if tree is not None and assets.stamp_of(tree).get("id") in ids:
            return True
    return False


def _groups(scene, reg) -> list:
    """(group, its pack ids the pack has) of every group whose material does not show the pack's look yet."""
    from . import materials
    s = getattr(scene, "fresing", None)
    out = []
    for g in (s.groups if s is not None else ()):
        if g.material == "blender_material":
            continue
        ids = [x for x in group_ids(g) if reg.has(x)]
        mat = bpy.data.materials.get(materials.material_name(g.name))
        if ids and mat is not None and mat.users and not _uses_pack(mat, ids):     # (a group with no parts: nothing shows it)
            out.append((g, ids))
    return out


def _group_changes(scene, reg) -> list:
    return [K.Change(ids[0], "effect", "code", "", reg.version, g.name) for g, ids in _groups(scene, reg)]


def _to_pack(scene, reg) -> None:
    """The project's source ``pack`` before the looks are made again (they ask the pack then)."""
    assets._set_source(K.PACK, reg.version)


def _group_apply(scene, reg) -> list:
    from . import look_adjust, materials
    todo = _groups(scene, reg)
    if not todo:
        return []
    _to_pack(scene, reg)
    done = []
    for g, ids in todo:
        mat = bpy.data.materials.get(materials.material_name(g.name))
        materials.build_nodes(mat, g.material, g.color, g.wear, finish=materials.group_finish(g), rust=g.rust,
                              adjust=look_adjust.group_key(g))
        if _uses_pack(mat, ids):
            done += ids
    return done


def _light_images(scene) -> list:
    """(image, light kind) of the world's code light pictures (task 0017's names) that the world uses now."""
    from . import world
    names = {v[0]: k for k, v in world.LOOK_IMAGES.items()}
    names[world.STUDIO_IMAGE] = "STUDIO"
    w = getattr(scene, "world", None)
    nt = getattr(w, "node_tree", None)
    out = []
    for n in (nt.nodes if nt is not None else ()):
        img = getattr(n, "image", None)
        if img is not None and img.name in names and not assets.stamp_of(img) and (img, names[img.name]) not in out:
            out.append((img, names[img.name]))
    return out


def _light_changes(scene, reg) -> list:
    return [K.Change("light:" + kind, "light", "code", "", reg.version,
                     img.name[3:] if img.name.startswith("FR ") else img.name)
            for img, kind in _light_images(scene) if reg.has("light:" + kind)]


def _light_apply(scene, reg) -> list:
    from . import world
    todo = _light_changes(scene, reg)
    if not todo:
        return []
    _to_pack(scene, reg)
    world.apply(scene, scene.fresing)
    nt = scene.world.node_tree if scene.world is not None else None
    have = {assets.stamp_of(getattr(n, "image", None)).get("id") for n in (nt.nodes if nt is not None else ())
            if getattr(n, "image", None) is not None}
    return [c.id for c in todo if c.id in have]


# ---------------------------------------------------------------------------
# the library materials and the finishes (task 0360, study 0344 P7)
# ---------------------------------------------------------------------------
#
# ``materials.build_nodes`` asks ``material:<id>`` for its base-look block (variation, marks, bump, orange peel) and
# ``finishes.apply`` asks ``finish:<finish id>``; colour, wear, rust, Adjust and the tool marks stay the app's own
# around them. A marine look asks its own id in ``marine_looks`` (0363). A material whose tree holds a pack group is
# stamped ``fr_look_src = pack:<version>``; a code material carries no stamp (``materials.look_src_of`` reads it as
# ``code``), so a project without the pack keeps exactly today's data.

LOOK_NODE = "FR pack look"            # the group node of a material's base look
FINISH_NODE = "FR pack finish"        # the group node of a finish


def look_ids(material_id: str) -> list:
    """The pack ids the look of library material ``material_id`` asks for (in ``build_nodes`` / ``finishes.apply``):
    a finish material its finish, a marine look nothing here (``_marine_ids``), any other its own material id."""
    from ..core import materials_lib
    if not material_id or material_id == "blender_material":
        return []
    try:
        spec = materials_lib.get(material_id)
    except Exception:  # noqa: BLE001 - an unknown id: nothing of the pack
        return []
    if not isinstance(spec, dict) or spec.get("marine"):
        return []
    if spec.get("finish"):
        return [f"finish:{spec['finish']}"]
    return [f"material:{material_id}"]


def _look_ids(g) -> list:
    return look_ids(getattr(g, "material", ""))


GROUP_IDS.append(_look_ids)


def _wire_optional(b, bsdf, node, coat: bool = False, coat_from_normal: bool = True) -> None:
    """A pack group's optional outputs (0344 2.3) into the app's own BSDF. ``coat``: the material has a clear coat –
    its normal is the group's "Coat Normal", else (``coat_from_normal``) the group's Normal, as the code looks do."""
    outs = node.outputs
    if "Tangent" in outs:
        b.nt.links.new(outs["Tangent"], bsdf.inputs["Tangent"])
    if "Anisotropic" in outs:
        b.nt.links.new(outs["Anisotropic"], bsdf.inputs["Anisotropic"])
    if "Alpha" in outs:
        b.nt.links.new(outs["Alpha"], bsdf.inputs["Alpha"])
        mat = b.nt.id_data if isinstance(b.nt.id_data, bpy.types.Material) else None
        if mat is not None and hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
    if coat and "Coat Normal" in outs:
        b.nt.links.new(outs["Coat Normal"], bsdf.inputs["Coat Normal"])
    if coat and coat_from_normal and "Coat Normal" not in outs and "Normal" in outs:
        # one rule with the code looks (review of 0360): a clear coat lies over the look's own bumps – a paint's orange
        # peel shows in the coat's reflection – unless the group gives the coat a normal of its own
        b.nt.links.new(outs["Normal"], bsdf.inputs["Coat Normal"])


def material_look(b, bsdf, material_id: str, color, coat: bool = False):
    """The base look of a library material from the pack: (Colour, Metallic, Roughness, Normal) sockets, or None
    when the code builds it (no pack, a code project, a group that does not fit – ``group`` decides)."""
    if not look_ids(material_id) or look_ids(material_id)[0] != f"material:{material_id}":
        return None
    grp = group(f"material:{material_id}")
    if grp is None:
        return None
    out = through(b, grp, color, -250, -100, name=LOOK_NODE)
    _wire_optional(b, bsdf, out[0].node, coat)
    return out


def _number_key(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def finish_look(b, bsdf, finish_id: str, numbers: dict, color, metallic, rough, coat: bool = False,
                smooth_coat: bool = False):
    """A finish from the pack: ``Colour`` / ``Roughness`` / ``Metallic`` in (what the material worked out), every other
    input by name from the finish's pattern numbers (``core.finishes.pattern``: "Pitch" ← ``pitch``, "Angle" ←
    ``angle`` in degrees …; an input no number names keeps the group's own default). ``coat``: the material has a
    clear coat (``smooth_coat``: the code look keeps it smooth over the finish). Returns the four sockets, or None
    when the code builds the finish."""
    grp = group(f"finish:{finish_id}")
    if grp is None:
        return None
    col, met, rgh, nrm = through(b, grp, color, -250, -100, name=FINISH_NODE)
    node = col.node
    b.put(node.inputs["Roughness"], rough)
    b.put(node.inputs["Metallic"], metallic)
    for sock in node.inputs:
        if sock.name in ("Colour", "Roughness", "Metallic"):
            continue
        v = numbers.get(_number_key(sock.name))
        if isinstance(v, bool):
            v = float(v)
        if isinstance(v, (int, float)) and hasattr(sock, "default_value"):
            try:
                sock.default_value = float(v)
            except (TypeError, ValueError):
                pass
    # a clear coat: the group's Coat Normal, else its Normal – unless the code look keeps that coat smooth (carbon)
    _wire_optional(b, bsdf, node, coat, coat_from_normal=not smooth_coat)
    return col, met, rgh, nrm


def pack_trees(mat) -> list:
    """(node tree, its ``fr_asset`` stamp) of every pack group a material's own tree holds (its base look, its finish,
    a marine look, the tool marks)."""
    nt = getattr(mat, "node_tree", None)
    out = []
    for n in (nt.nodes if nt is not None else ()):
        tree = getattr(n, "node_tree", None)
        if tree is None or n.bl_idname != "ShaderNodeGroup":
            continue
        st = assets.stamp_of(tree)
        if st.get("id") and st.get("version") and (tree, st) not in out:
            out.append((tree, st))
    return out


def stamp_material(mat) -> None:
    """``fr_look_src`` after a build: ``pack:<version>`` when the material holds a pack group, else no stamp (code –
    the same data as before the pack)."""
    from . import materials
    have = pack_trees(mat)
    if have:
        materials.set_look_src(mat, have[0][1]["version"])
    elif materials.PROP_LOOK_SRC in mat:
        del mat[materials.PROP_LOOK_SRC]


def restamp_materials() -> int:
    """After ``assets._restamp`` (an update whose file of an item did not change: only its version moved on): a pack
    material whose groups now all carry one newer version takes that version in ``fr_look_src`` – else
    ``look_src_current`` would see the old stamp and build the unchanged look again (review of 0360). Returns how many."""
    from . import materials
    from ..core import assets_keep
    n = 0
    for mat in bpy.data.materials:
        if getattr(mat, "library", None) is not None:
            continue
        src, ver = assets_keep.parse_look_src(mat.get(materials.PROP_LOOK_SRC))
        if src == assets_keep.CODE:
            continue
        vers = {st.get("version") for _t, st in pack_trees(mat)}
        if len(vers) == 1 and None not in vers and vers != {ver}:
            materials.set_look_src(mat, vers.pop())
            n += 1
    return n


def look_src_current(mat, scene=None) -> bool:
    """For ``materials.is_current``: a code material is current (the pack never takes its place by itself – only "Use
    the new Fresing looks"); a pack material is current while every pack group in it is still the copy that answers
    for its id in this project, of the stamped version. From memory: nothing is brought or read."""
    from . import materials
    from ..core import assets_keep
    src, ver = assets_keep.parse_look_src(mat.get(materials.PROP_LOOK_SRC) if mat is not None else None)
    if src == assets_keep.CODE:
        return True
    try:
        have = pack_trees(mat)
        if not have:
            return False
        sc = _scene(scene)
        for tree, st in have:
            if st.get("version") != ver or (sc is not None and assets.own_copy(sc, st["id"]) != tree):
                return False
        return True
    except Exception as exc:  # noqa: BLE001 - when in doubt the material is built again (the same answer)
        print("Fresing Render (assets): look stamp –", exc)
        return False


def picker_look(scene, material_id: str) -> tuple:
    """For the Materials window (no datablock is made): (``True`` when this project's look of ``material_id`` is the
    pack's – its own copy, or the pack's item a new build would take –, the pack's 256 px picture of it or "")."""
    ids = look_ids(material_id)
    if not ids or scene is None:
        return False, ""
    full = ids[0]
    try:
        ans = assets.get(scene, full, bring=False)
        reg = assets.registry()
        if ans.source == "project":
            is_pack = True
        else:
            is_pack = reg.resolve(full, assets.source(scene), assets.use_pack()).source == "pack"
        if not is_pack:
            return False, ""
        a = reg.usable.get(full)
        pic = reg.pack.path(a.picture) if a is not None and a.picture and reg.pack is not None else ""
        if pic and (reg.version, pic) not in _PICS:     # the disk is asked once per picture and pack version (review)
            import os
            _PICS[(reg.version, pic)] = os.path.isfile(pic)
        return True, (pic if pic and _PICS.get((reg.version, pic)) else "")
    except Exception as exc:  # noqa: BLE001 - the built-in picture
        print("Fresing Render (assets): picker look –", exc)
        return False, ""


def register() -> None:
    assets.register_kind("effect", code_changes=_group_changes, code_apply=_group_apply)
    assets.register_kind("light", code_changes=_light_changes, code_apply=_light_apply)


def unregister() -> None:
    for kind in ("effect", "light"):
        h = assets.HOOKS.get(kind)
        if h is not None and h.code_changes in (_group_changes, _light_changes):
            assets.unregister_kind(kind)
