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


def register() -> None:
    assets.register_kind("effect", code_changes=_group_changes, code_apply=_group_apply)
    assets.register_kind("light", code_changes=_light_changes, code_apply=_light_apply)


def unregister() -> None:
    for kind in ("effect", "light"):
        h = assets.HOOKS.get(kind)
        if h is not None and h.code_changes in (_group_changes, _light_changes):
            assets.unregister_kind(kind)
