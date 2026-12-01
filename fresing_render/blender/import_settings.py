"""Import settings (task 0340): Paint or Material for every colour of a STEP file.

* the model's stored settings (``Object.fresing_import`` on its root, ``props.FRImportSettings``);
* the paint layer of the sorting – ``adjust`` (parts) and ``face_chooser`` (painted faces) are called by
  ``logic.sort_plan``, ``give_look`` by ``logic.apply_rules``; only models with stored settings are touched, so a model
  imported before task 0340 is sorted exactly as before;
* the hooks of the import (``on_import``), the model update (``carry``) and the Welds switch (``after_import``);
* the settings window, opened after a file is picked or dropped, by Import again and by Update to new revision…
  (``FRESING_OT_import_settings``, a function window).

The rule itself is pure: ``core/import_options.py``.
"""

from __future__ import annotations

import json
import os
from dataclasses import replace

import bpy

from ..core import import_options as IO
from ..core import part_types
from ..core import rules as R
from . import build

PROP = "fresing_import"
WELD_OFF = "fr_weld_off"            # a weld body left out because the model's Welds switch is off
CAD_BASE = "fr_cad_base"            # the CAD material under a named appearance (a Fusion paint on steel)

# the window's choices for the import that follows it: {absolute file path: {"finish", "paint_look", "welds",
# "rows": {hex: (choice, look)}}} – taken by ``on_import`` / ``carry``
PENDING: dict[str, dict] = {}


def path_key(path: str) -> str:
    """The key of ``PENDING``: the file's absolute path, its case as Windows compares it."""
    return os.path.normcase(os.path.abspath(path)) if path else ""


def defaults() -> dict:
    return {"finish": IO.FINISH_PAINT, "paint_look": IO.DEFAULT_PAINT_LOOK, "welds": True, "rows": {}}


# ---------------------------------------------------------------------------------------------------------------------
# stored settings
# ---------------------------------------------------------------------------------------------------------------------

def settings(root):
    """The model's settings, or None for a model imported before task 0340 (or not a model root)."""
    st = getattr(root, PROP, None) if root is not None else None
    return st if st is not None and st.stored else None


def stored_dict(root) -> dict | None:
    """The model's settings as plain data, None when it has none."""
    st = settings(root)
    if st is None:
        return None
    return {"finish": st.finish, "paint_look": st.paint_look, "welds": st.welds,
            "rows": {r.name: (r.choice, r.look) for r in st.rows}}


def write(root, data: dict, rows: list) -> None:
    """Store the settings on a model root; every row with its decision made explicit (a later version of the rule
    never changes a project's look by itself)."""
    st = getattr(root, PROP)
    st.finish = data.get("finish") if data.get("finish") in (IO.FINISH_PAINT, IO.FINISH_MATERIAL) else IO.FINISH_PAINT
    st.paint_look = data.get("paint_look") or IO.DEFAULT_PAINT_LOOK
    st.welds = bool(data.get("welds", True))
    st.rows.clear()
    for row in rows:
        r = st.rows.add()
        r.name = row.hex
        r.choice = row.choice if row.choice in IO.CHOICES else row.default
        r.look = row.look or ""
    st.stored = True


def is_step_cache(info: dict) -> bool:
    return info.get("quality") != "mesh"


def tree_of(cache_dir: str) -> dict:
    with open(os.path.join(cache_dir, "tree.json"), encoding="utf-8") as fh:
        return json.load(fh)


def face_counts(cache_dir: str, info: dict) -> dict:
    """{mesh index: {hex: faces}} – the faces with a colour of their own, from the stored import's meshes."""
    import numpy as np
    out: dict = {}
    try:
        arrays = np.load(os.path.join(cache_dir, "meshes.npz"))
    except (OSError, ValueError):
        return out
    with arrays:
        names = set(arrays.files)
        for mid, meta in enumerate(info.get("meshes") or []):
            pal = meta.get("palette") or []
            if not pal or f"c{mid}" not in names or f"f{mid}" not in names:
                continue
            tri = arrays[f"c{mid}"]
            starts = arrays[f"f{mid}"]
            if len(starts) < 2 or int(starts[-1]) != len(tri):
                continue
            per_face = tri[starts[:-1]]
            idx, n = np.unique(per_face[per_face >= 0], return_counts=True)
            out[mid] = {IO.norm_hex(pal[int(i)]): int(k) for i, k in zip(idx, n) if 0 <= int(i) < len(pal)}
    return out


def rows_for_cache(cache_dir: str, info: dict | None = None) -> list:
    info = info if info is not None else tree_of(cache_dir)
    return IO.rows_from_tree(info, face_counts(cache_dir, info))


def store_base_materials(root, info: dict) -> None:
    """``fr_cad_base`` on the parts whose look comes from a named appearance over another material, so Material can
    show the material (task 0340; derived from the stored import)."""
    by_uid = {}
    for n in info.get("nodes") or []:
        base = n.get("material_name") or ""
        if n.get("kind") == "part" and base and base != (n.get("material") or ""):
            by_uid[n.get("uid", "")] = base
    if not by_uid:
        return
    for ob in _parts_of(root):
        base = by_uid.get(build.unscoped(ob.get(build.PROP_UID, "")))
        if base:
            ob[CAD_BASE] = base


def _parts_of(root) -> list:
    memo: dict = {}
    scenes = root.users_scene
    return [ob for ob in build.iter_parts(scenes[0])
            if build.model_root_of(ob, memo) == root] if scenes else []


def on_import(scene, root, cache_dir: str) -> dict | None:
    """A new STEP model: store its settings before its first sorting – the window's choices for this file, else the
    defaults (scripted imports). Returns the window's hand-over (for ``apply_picks``), None without the window."""
    if root is None:
        return None
    try:
        info = tree_of(cache_dir)
    except (OSError, ValueError):
        return None
    if not is_step_cache(info):
        return None
    data = PENDING.pop(path_key(info.get("source") or ""), None)
    rows, _new = IO.merge(rows_for_cache(cache_dir, info), (data or {}).get("rows") or {})
    write(root, data or defaults(), rows)
    store_base_materials(root, info)
    return data


def carry(new_root, old: dict | None, cache_dir: str) -> tuple[list, dict | None]:
    """A model update: the new root gets the old model's settings (the window's choices win), the new file's colours
    as rows – a colour the old model did not have keeps the rule's default. Returns (the new colours' rows, the
    window's hand-over or None). A model imported before task 0340 without the window's choices stays without settings
    (sorted as before)."""
    try:
        info = tree_of(cache_dir)
    except (OSError, ValueError):
        return [], None
    data = PENDING.pop(path_key(info.get("source") or ""), None)
    if data is None and old is None:
        return [], None
    stored = dict((old or {}).get("rows") or {})
    for key, val in ((data or {}).get("rows") or {}).items():      # the window's choice wins – also over a colour
        key = IO.norm_hex(key)                                     # the model stored a level off
        if key and key not in stored:
            key = next((k for k in stored if IO.same(k, key, 1)), key)
        if key:
            stored[key] = val
    rows, new = IO.merge(rows_for_cache(cache_dir, info), stored)
    write(new_root, data or old, rows)
    store_base_materials(new_root, info)
    news = [r for r in rows if r.hex in set(new)] if old is not None else []
    return news, data


def update_welds_on(old: dict | None, cache_dir: str) -> bool:
    """The Welds switch a model update will use (the window's choice, else the model's), looked at before the update
    builds its welds."""
    try:
        info = tree_of(cache_dir)
        data = PENDING.get(path_key(info.get("source") or ""))
    except (OSError, ValueError):
        data = None
    src = data if data is not None else old
    return True if src is None else bool(src.get("welds", True))


def colour_notes(rows: list, finish: str = IO.FINISH_PAINT) -> list:
    """The update report's lines for colours a new revision brings (they got the rule's default; under "CAD material
    only" every colour shows its material)."""
    out = []
    for r in rows:
        what = "Paint" if IO.decide(r.choice, r.default, finish) == IO.PAINT else "Material"
        why = "CAD material only" if finish == IO.FINISH_MATERIAL else "the default"
        out.append(f"New colour {r.words}: {what} ({why}) – Update to new revision… shows it to change")
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the sorting's paint layer
# ---------------------------------------------------------------------------------------------------------------------

class _Models:
    """The settings of each model, read once per sorting."""

    def __init__(self):
        self.roots: dict = {}
        self.of_root: dict = {}

    def of(self, ob):
        root = build.model_root_of(ob, self.roots)
        if root is None:
            return None
        key = root.name
        if key not in self.of_root:
            st = settings(root)
            self.of_root[key] = None if st is None else (
                st.finish, st.paint_look or IO.DEFAULT_PAINT_LOOK, {r.name: (r.choice, r.look) for r in st.rows})
        return self.of_root[key]


def _look(looks: dict, group: str, look: str, colour: str, explicit: bool) -> None:
    """Remember the look a group the layer fills should get: an explicit pick always, a default only when the group
    is new (``apply_rules``)."""
    old = looks.get(group)
    if old is None or (explicit and not old[2]):
        looks[group] = (look, colour, explicit)


def look_group(look: str, colour: str = "") -> str:
    """The group of the parts whose colour's row picked a material in its fold-out: named after that material, and
    after the colour too when the material takes it ("Plastic, matte #DD7100") – two colours picking one coloured
    material stay two groups, each in its colour."""
    from ..core import materials_lib as ML
    colour = IO.norm_hex(colour)
    if look in ML.MATERIALS:
        name = ML.MATERIALS[look].get("label", look)
        return f"{name} {colour}" if colour and ML.needs_color(look) else name
    from . import material_picker
    e = material_picker.find(bpy.context.scene, look)
    if e is None:
        return look
    return f"{e.name} {colour}" if colour and getattr(e, "takes_colour", False) else e.name


def adjust(parts: list, facts: list, groups: list, rules: list):
    """The paint layer of the sorting, between the rules and the group names (``logic.sort_plan``).

    Returns (groups, {object name: the part's material group – its group without the CAD paint}, looks {group:
    (look, colour, explicit)}). Only parts of models with stored settings change:

    * a metal part whose colour's row says Paint, sorted by a generic rule (part type, CAD material, colour, Unsorted),
      goes to the colour's group ("Colour #RRGGBB"); fastener rules and the user's own rules come first; a part with
      every face painted in one colour counts as painted in it (without a material: after the part types, as before);
    * a part without a CAD material keeps its colour whatever its row says (it has no material to show);
    * a part painted by a named appearance (Fusion) whose row says Material is sorted again with its material;
    * a row whose fold-out picked a material: every part of that colour in that material's group."""
    out = list(groups)
    material = {}
    looks: dict = {}
    models = _Models()
    painted_all: dict = {}
    cast: dict = {}                                # paint group -> [cast iron parts, other parts] (Painted cast iron)
    for i, ob in enumerate(parts):
        material[ob.name] = groups[i]
        entry = models.of(ob)
        colour = ob.get(build.PROP_COLOR, "")
        if entry is None:
            continue
        finish, paint_look, rows = entry
        every = _every_face(ob, painted_all)       # every face painted in one colour (Inventor's "painted" part)
        if every and every in rows and IO.decide(rows[every][0], IO.PAINT, finish) == IO.PAINT:
            colour = every
        if not colour:
            continue
        hit = rows.get(colour)
        if hit is None:
            continue
        decision = IO.decide(hit[0], IO.PAINT, finish)
        pick = "" if finish == IO.FINISH_MATERIAL else (hit[1] or "")
        kind = IO.kind_of(ob.get(build.PROP_CAD_MATERIAL, ""))
        f = facts[i]
        if decision == IO.PAINT:
            if kind == "metal" or (kind == "" and every and colour == every):
                g, ri = R.classify_one(f, rules)
                if ri < 0 or IO.is_generic_rule(rules[ri].target, rules[ri].field, part_types=kind == "metal"):
                    if ri >= 0 and "{part_type}" in rules[ri].target and _paints_its_colour(out[i]):
                        material[ob.name] = R.classify_one(replace(f, part_type=""), rules)[0]   # its bare faces
                    out[i] = IO.paint_group(colour)
                    _look(looks, out[i], pick or paint_look, colour, bool(pick))
                    n = cast.setdefault(out[i], [0, 0, paint_look])
                    n[0 if IO.is_cast_iron(ob.get(build.PROP_CAD_MATERIAL, "")) else 1] += 1
            elif kind == "" and out[i].endswith(colour):          # a colour-only part in its colour's group
                if pick:                                          # (a look picked for the colour: every group of it)
                    _look(looks, out[i], pick, colour, True)
                elif out[i] == IO.paint_group(colour):            # the Paint look only for the plain colour group: a
                    _look(looks, out[i], paint_look, colour, False)   # part type's group keeps its own look (plastic …)
                    cast.setdefault(out[i], [0, 0, paint_look])[1] += 1
            elif kind == "paint" and pick and out[i].endswith(colour):   # a named paint ("… #RRGGBB"): a picked look
                _look(looks, out[i], pick, colour, True)
        else:
            if pick:
                out[i] = look_group(pick, colour)
                _look(looks, out[i], pick, colour, True)
            elif kind == "metal":
                g, ri = R.classify_one(f, rules)
                if ri >= 0 and "{part_type}" in rules[ri].target and _paints_its_colour(out[i]):
                    # bare (its material's own colour) in a part type that paints the CAD colour (pipes, railings,
                    # sheaves, enclosures …): sorted again without the part type – its CAD material's look
                    out[i] = R.classify_one(replace(f, part_type=""), rules)[0]
            elif kind == "paint":
                base = ob.get(CAD_BASE, "")
                if base and IO.kind_of(base) not in ("", "paint"):
                    cad = R.facts_for(f.name, f.path, f.color, f.assembly, base).cad_material
                    under = replace(f, cad_material=cad,
                                    part_type=part_types.classify(f.name, f.path, f.assembly, cad, f.color))
                    out[i] = R.classify_one(under, rules)[0]
            material[ob.name] = out[i]
    for g, (n_cast, n_other, paint_look) in cast.items():     # a colour whose parts are all cast iron: painted cast iron
        old = looks.get(g)
        if old is not None and not old[2] and n_cast and not n_other:
            looks[g] = (IO.paint_look_for(True, paint_look), old[1], False)
    return out, material, looks


def _paints_its_colour(group: str) -> bool:
    """A part type's group that shows its parts painted in their CAD colour ("Pipes #DFE0DB", "Sheet metal parts
    #737880" …)."""
    from ..core import materials_lib as ML
    look = part_types.look_for_group(group)
    return bool(look and look[1] and ML.needs_color(look[0]))


def _every_face(ob, memo: dict) -> str:
    """The colour every CAD face of a part's mesh is painted in ('' when they are not all one painted colour): such a
    part counts as painted in it (Inventor writes a painted part this way, its solid keeping the material's colour)."""
    from . import faces
    me = ob.data if ob.type == "MESH" else None
    if me is None:
        return ""
    if me.name in memo:
        return memo[me.name]
    out = ""
    if faces.PROP_SETS in me:
        starts = me.get(faces.PROP_STARTS)
        n = len(starts) - 1 if starts is not None and len(starts) else 0
        sets = [s for s in faces.get_sets(me) if s.get("kind") == "cad"]
        if n > 0 and len(sets) == 1 and len(sets[0].get("faces") or ()) == n:
            out = IO.norm_hex(sets[0].get("color", ""))
    memo[me.name] = out
    return out


def face_chooser(material: dict, looks: dict, aliases: dict):
    """For ``faces.plan``: the group of a CAD face set by its colour's row – Material: the part's material group (a bare
    face on a painted part); Paint: None, the rules route it as before (a picked look is remembered for its group)."""
    models = _Models()

    def choose(ob, st):
        entry = models.of(ob)
        colour = st.get("color", "")
        if entry is None or not colour:
            return None
        finish, paint_look, rows = entry
        hit = rows.get(colour)
        if hit is None:
            return None
        decision = IO.decide(hit[0], IO.PAINT, finish)
        pick = "" if finish == IO.FINISH_MATERIAL else (hit[1] or "")
        if decision == IO.MATERIAL:
            if pick:
                g = look_group(pick, colour)
                g = aliases.get(g, g)
                _look(looks, g, pick, colour, True)
                return g
            if IO.kind_of(st.get("look", "")) not in ("", "paint"):
                return None                       # a face named as a material of its own (Fusion): its own look
            return material.get(ob.name)
        g = aliases.get(IO.paint_group(colour), IO.paint_group(colour))
        _look(looks, g, pick or paint_look, colour, bool(pick))
        return None

    return choose


def give_look(g, look: tuple) -> None:
    """Give group ``g`` a look the paint layer chose: (library id or picker key, colour, explicit)."""
    from ..core import materials_lib as ML
    key, colour, _explicit = look
    if not key:
        return
    if key in ML.MATERIALS:
        if g.material != key:
            g.material = key
        if ML.needs_color(key) and colour and g.color != colour:
            g.color = colour
        return
    from . import material_picker
    e = material_picker.find(g.id_data, key)
    if e is None or not e.ok:
        return
    if colour:
        g["color"] = colour
    try:
        material_picker.apply(bpy.context, g, e)
    except (ValueError, RuntimeError) as exc:      # an own material that cannot be read: the group keeps its look
        print("Fresing Render: import look not applied:", exc)


def apply_picks(scene, root, data: dict | None) -> int:
    """After the sorting of an import or a model update: what the window CHANGED reaches the model's groups once – a
    look picked in a row's fold-out (also for a group that is already there), and a Paint look changed for a model
    that had one (its paint groups). Nothing else: a group made by this import already got its look in the sorting,
    and a group that was there keeps the look it has (a look set in 3 Looks, a rule set's look) – also at a model update
    continued without a change. ``data``: the window's hand-over (``PENDING``); None for a scripted import."""
    st = settings(root)
    if st is None or not data:
        return 0
    picked = set(data.get("picked") or ())
    relook = bool(data.get("paint_look_changed"))
    if not picked and not relook:
        return 0
    s = scene.fresing
    aliases = {a.source: a.target for a in s.group_aliases}
    done = 0
    from .props import held_looks
    with held_looks():
        for r in st.rows:
            decision = IO.decide(r.choice, IO.PAINT, st.finish)
            pick = "" if st.finish == IO.FINISH_MATERIAL else r.look
            if r.name in picked and pick:
                name = IO.paint_group(r.name) if decision == IO.PAINT else look_group(pick, r.name)
                look = pick
            elif relook and decision == IO.PAINT and not pick:
                name = IO.paint_group(r.name)
                look = IO.paint_look_for(_all_cast(root, aliases.get(name, name)), st.paint_look)
            else:
                continue
            g = s.groups.get(aliases.get(name, name))
            if g is not None and look:
                give_look(g, (look, r.name, True))
                done += 1
    return done


def _all_cast(root, group: str) -> bool:
    """Every part of the model in ``group`` is cast iron (its Paint look: painted cast iron)."""
    found = False
    for ob in _parts_of(root):
        if ob.get(build.PROP_GROUP) != group:
            continue
        if not IO.is_cast_iron(ob.get(build.PROP_CAD_MATERIAL, "")):
            return False
        found = True
    return found


# ---------------------------------------------------------------------------------------------------------------------
# welds
# ---------------------------------------------------------------------------------------------------------------------

def drop_cad_welds(scene, objs) -> int:
    """A model update with Welds off: the welds from the CAD file that sat on the old model's parts (``objs``) are
    removed with their bead meshes (the new model's weld bodies are left out after the sort). Returns how many."""
    from . import weld_cad, welds
    names = {o.name for o in objs}
    keys = [it.key for it in welds.items(scene) if it.from_cad and (
        (it.cad_source is not None and it.cad_source.name in names)
        or (it.part_a is not None and it.part_a.name in names))]
    for k in keys:
        it = welds.find_item(scene, k)
        if it is not None:
            weld_cad.remove_mesh(it)
            welds.remove(scene, it)
    return len(keys)


def welds_on(root) -> bool:
    st = settings(root)
    return True if st is None else bool(st.welds)


def after_import(scene, root) -> None:
    """After the first sorting of a new model: weld beads become welds (task 0323) – or, with the Welds switch off,
    every weld body is left out, as weld and as part."""
    from . import weld_cad
    weld_cad.take_notice()          # "6 welds from the CAD file" left by a model update (welds_back) is not this import's
    if welds_on(root):
        weld_cad.after_import(scene, root)
    else:
        leave_out_welds(scene, root)


def welds_back(scene, root, bodies=()) -> str:
    """A model update with the Welds switch on again: the weld bodies left out before (``bodies``: the new revision's
    parts whose old ones were, a model update leaves them out as the old ones were) are parts again, and the weld
    beads become welds as at an import."""
    from . import logic, weld_cad
    obs = [o for o in _parts_of(root) if o.name in set(bodies) or o.get(WELD_OFF)]
    for o in obs:
        if WELD_OFF in o:
            del o[WELD_OFF]
        if weld_cad.SOURCE in o:
            del o[weld_cad.SOURCE]
    if obs:
        logic.exclude(obs, False)
    return weld_cad.after_import(scene, root)


def leave_out_welds(scene, root, include=()) -> int:
    """Leave out the weld bodies of a model (named as welds or found by their shape) and mark them, so Show all keeps
    them out (``include``: a model update's new weld bodies, left out already as the old ones were)."""
    from . import logic, weld_cad
    try:
        bpy.context.view_layer.update()
        found, obs, named, _meshes = weld_cad.detect(scene, root, include=tuple(include))
    except Exception as exc:               # noqa: BLE001 – never stop an import over the welds
        print("Fresing Render: weld bodies not looked for:", exc)
        return 0
    keys = set(named) | {f.body for f in found}
    objs = [obs[k] for k in sorted(keys) if k in obs]
    for ob in objs:
        ob[WELD_OFF] = True
        if weld_cad.SOURCE in ob:                  # (a model update's: the welds it made are gone)
            del ob[weld_cad.SOURCE]
    if objs:
        logic.exclude(objs, True)
    weld_cad.LAST.update(welds=0, by_shape=0, error="")
    return len(objs)


# ---------------------------------------------------------------------------------------------------------------------
# the window (a function window: form_window.open; its values are the operator's properties, the colour rows live in
# ``WindowManager.fresing_import_rows`` – a form cannot hold a collection)
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import BoolProperty, CollectionProperty, EnumProperty, IntProperty, StringProperty  # noqa: E402

FINISH_ITEMS = [
    ("PAINT", "Keep CAD paint", "Parts and faces painted in the CAD file come in painted in their colour, bare parts as "
                                "their material (the list below says which colour is which)", 0),
    ("MATERIAL", "CAD material only", "Every part comes in as its CAD material; the CAD file's paint is not used. Parts "
                                      "without a material keep their CAD colour", 1),
    ("AS_BEFORE", "As before", "This model was imported before the import settings: it keeps the looks it has. Pick "
                               "Keep CAD paint to give it the CAD file's paint", 2),
]


def _paint_items():
    from ..core import materials_lib as ML
    return [(k, ML.MATERIALS[k].get("label", k), f"Colours that come in as Paint get the look "
                                                 f"'{ML.MATERIALS[k].get('label', k)}' in their CAD colour", i)
            for i, k in enumerate(IO.PAINT_LOOKS)]


PAINT_LOOK_ITEMS = _paint_items()
QUALITY_ITEMS = [("draft", "Draft", "Fast, coarse curves", 0), ("normal", "Normal", "Good for most renders", 1),
                 ("fine", "Fine", "Smooth curves for close-ups", 2)]
UP_ITEMS = [("Z", "Z up", "The file's Z axis points up", 0),
            ("Y", "Y up", "The file's Y axis points up (Inventor and Fusion often draw parts Y up)", 1)]

# the window's state besides its values: {"path", "mode" (new / update / again), "root", "job", "parts",
# "welds_named", "system", "message", "reading"}
STATE: dict = {}
_ROW_LOOKS: list = []            # the look list's items stay alive while Blender shows them


class FRImportRowUI(bpy.types.PropertyGroup):
    """One colour row of the import settings window (``name`` = "#RRGGBB")."""
    words: StringProperty()
    parts: IntProperty()
    faces: IntProperty()
    own: StringProperty()
    default: StringProperty(default="PAINT")
    stored: BoolProperty()                     # the model's own choice (a model update): kept as it is
    choice: EnumProperty(name="Paint or Material", items=[(i[0], i[1], i[2], i[3]) for i in
                                                         [("PAINT", "Paint", "Parts and faces in this colour come in "
                                                                             "painted in it", 0),
                                                          ("MATERIAL", "Material", "Parts in this colour come in as "
                                                                                   "their CAD material; faces in it "
                                                                                   "look like their part's material",
                                                           1)]],
                         default="PAINT",
                         description="Paint: the parts and faces in this colour come in painted in it. Material: they "
                                     "come in as their CAD material and the colour is not used")
    look: StringProperty(description="A look picked for every part of this colour ('' = the default)")
    look_label: StringProperty()
    colour_only: BoolProperty()                # only parts without a CAD material: they keep their colour
    all_cast: BoolProperty()                   # every part of this colour is cast iron (its Paint look: painted cast iron)
    first_look: StringProperty()               # the look the row had when the window opened (a change is applied)


def _rows(context=None):
    wm = (context or bpy.context).window_manager
    return getattr(wm, "fresing_import_rows", None)


def _redraw() -> None:
    try:
        from . import panels
        panels.redraw()
    except Exception:  # noqa: BLE001
        pass


def _fill(context, rows: list, stored: dict | None = None) -> None:
    """Put the colour rows in the window (``stored``: the model's own choices, a model update)."""
    coll = _rows(context)
    if coll is None:
        return
    coll.clear()
    stored = IO.matched([r.hex for r in rows], stored or {})
    for r in rows:
        it = coll.add()
        it.name = r.hex
        it.words = r.words
        it.parts, it.faces = r.parts, r.faces
        it.own = r.own
        it.default = r.default
        hit = stored.get(r.hex)
        it.stored = hit is not None
        it.choice = (hit[0] if hit and hit[0] in IO.CHOICES else r.default)
        it.look = (hit[1] if hit else "") or ""
        it.first_look = it.look
        it.look_label = _look_label(it.look)
        it.colour_only = not r.materials and not r.faces
        it.all_cast = bool(r.cast) and not r.not_cast
    context.window_manager.fresing_import_rows_index = 0


def _look_label(look: str) -> str:
    if not look:
        return ""
    from ..core import materials_lib as ML
    if look in ML.MATERIALS:
        return ML.MATERIALS[look].get("label", look)
    try:
        return look_group(look)
    except Exception:  # noqa: BLE001
        return look


def _welds_named(scan: dict) -> int:
    try:
        from ..core import weld_cad as cad
    except Exception:  # noqa: BLE001
        return 0
    return sum(int(p.get("copies") or 1) for p in scan.get("parts") or [] if cad.weld_name(p.get("name") or ""))


def _take_scan(context) -> bool:
    """The scan's rows into the window once it is done. True when there is nothing left to wait for."""
    job = STATE.get("job")
    if job is None:
        return True
    if not job.done:
        return False
    STATE["job"] = None
    STATE["reading"] = False
    if job.error or not job.result:
        STATE["message"] = f"The file could not be read before the import ({job.error or 'no answer'}): Continue " \
                           "imports it with the default for every colour"
        _redraw()
        return True
    scan = job.result
    rows = IO.rows_from_scan(scan)
    if STATE.get("stored_rows"):
        rows, _new = IO.merge(rows, STATE["stored_rows"])
    _fill(context, rows, STATE.get("stored_rows"))
    STATE["parts"] = sum(int(p.get("count") or 0) for p in scan.get("parts") or []) + sum(
        int(n) for n in (scan.get("occurrences") or {}).values())
    STATE["welds_named"] = _welds_named(scan)
    STATE["system"] = scan.get("system") or ""
    STATE["seconds"] = job.seconds
    _redraw()
    return True


def _poll_scan() -> float | None:
    """Timer: wait for the helper process's scan, then fill the rows."""
    try:
        if _take_scan(bpy.context):
            return None
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: import settings scan:", exc)
        return None
    return 0.2


def start(context, op) -> None:
    """Work out what the window shows for ``op``'s file: rows from the stored import (Import again), else from a scan
    of the file (a helper process for a big one – the rows come a moment later); the model's own choices for a model
    update."""
    from ..importer.scan_job import ScanJob
    stop()
    STATE.clear()
    STATE.update(path=op.filepath, mode="new", root="", job=None, parts=0, welds_named=-1, system="", message="",
                 reading=False, stored_rows=None, seconds=0.0, of=_of(op))
    coll = _rows(context)
    if coll is not None:
        coll.clear()
    root = bpy.data.objects.get(op.update_root) if op.update_root else None
    if root is not None:
        STATE.update(mode="update", root=root.name)
        old = stored_dict(root)
        if old is None:
            op.finish = "AS_BEFORE"
            STATE["as_before"] = True
        else:
            op.finish, op.paint_look, op.welds = old["finish"], old["paint_look"], old["welds"]
            STATE["stored_rows"] = old["rows"]
    STATE["first_paint_look"] = op.paint_look if STATE.get("stored_rows") is not None else None
    if op.again:
        STATE["mode"] = "again"
        from .ops_import import cache_root
        from ..core import import_cache
        entry = import_cache.find(cache_root(), op.again)
        if entry is not None:
            STATE["path"] = _again_source(op.again)
            if entry.quality in ("draft", "normal", "fine"):
                op.quality = entry.quality            # Import again keeps the stored detail (it is not read again)
            info = tree_of(entry.folder)
            rows = rows_for_cache(entry.folder, info)
            model = next((r for r in build.model_roots(context.scene)
                          if os.path.normpath(str(r.get("fr_cache", ""))) == os.path.normpath(entry.folder)), None)
            old = stored_dict(model) if model is not None else None
            if old:
                op.finish, op.paint_look, op.welds = old["finish"], old["paint_look"], old["welds"]
                rows, _n = IO.merge(rows, old["rows"])
                STATE["stored_rows"] = old["rows"]
                STATE["first_paint_look"] = op.paint_look
            _fill(context, rows, STATE.get("stored_rows"))
            STATE["parts"] = sum(1 for n in info.get("nodes") or [] if n.get("kind") == "part")
            STATE["welds_named"] = _welds_named({"parts": [{"name": n.get("name", ""), "copies": 1}
                                                           for n in info.get("nodes") or []
                                                           if n.get("kind") == "part"]})
            return
    if not op.filepath or not os.path.isfile(op.filepath):
        STATE["message"] = "Pick a STEP file first"
        return
    STATE["job"] = ScanJob(op.filepath)
    if not _take_scan(context):
        STATE["reading"] = True
        bpy.app.timers.register(_poll_scan, first_interval=0.2)


def _of(op) -> tuple:
    """What a window is for: (file, model to update, stored model to import again)."""
    return (str(op.filepath or ""), str(op.update_root or ""), str(op.again or ""))


def _again_source(again: str) -> str:
    """The STEP file a stored model (Import again) was read from."""
    from .ops_import import cache_root
    from ..core import import_cache
    entry = import_cache.find(cache_root(), again) if again else None
    return (entry.source or entry.name) if entry is not None else ""


def stop() -> None:
    job = STATE.get("job")
    if job is not None:
        job.cancel()
    STATE["job"] = None


def choices(op, context, rows_too: bool = True) -> dict | None:
    """What Continue hands to the import (``PENDING``); None for "As before" (a model imported before keeps its
    looks). ``rows_too``: the window's colour rows are this file's (False: a call without the window – the defaults)."""
    if op.finish == "AS_BEFORE":
        return None
    rows, picked = {}, []
    for it in (_rows(context) or []) if rows_too else ():
        if it.look and it.look != it.first_look:
            picked.append(it.name)               # a look picked in this window: it reaches its group once
        if it.stored or it.choice != it.default or it.look:
            rows[it.name] = (it.choice, it.look)
    first = STATE.get("first_paint_look") if rows_too else None
    return {"finish": op.finish, "paint_look": op.paint_look, "welds": op.welds, "rows": rows, "picked": picked,
            "paint_look_changed": first is not None and op.paint_look != first}


def _start_import(params: dict) -> None:
    """Import STEP itself, a moment after Continue, from the main window – as if its button had been pressed: its own
    progress, Esc to cancel and undo step. Without windows (a background run, tests): right away."""
    if bpy.app.background or not getattr(bpy.context, "window_manager", None) or not bpy.context.window_manager.windows:
        bpy.ops.fresing.import_step("EXEC_DEFAULT", **params)
        return

    def run():
        from . import ops_setup
        try:
            win, area, region = ops_setup.main_view(bpy.context)
            if win is None:
                bpy.ops.fresing.import_step("EXEC_DEFAULT", **params)
            else:
                with bpy.context.temp_override(window=win, area=area, region=region):
                    bpy.ops.fresing.import_step("EXEC_DEFAULT", True, **params)
        except Exception as exc:  # noqa: BLE001
            print("Fresing Render: the import after its settings did not start:", exc)
            try:
                bpy.context.scene.fresing.last_message = f"Import failed: {exc}"
            except Exception:  # noqa: BLE001
                pass
        return None
    bpy.app.timers.register(run, first_interval=0.05)


class FRESING_UL_import_rows(bpy.types.UIList):
    """The colours of the file: swatch, the colour in words, how many parts / faces have it, Paint or Material."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0):
        from . import material_picker
        from ..core import ral
        try:
            swatch = material_picker._swatch_icon(ral.hex_to_rgb(item.name))
        except Exception:  # noqa: BLE001
            swatch = 0
        split = layout.split(factor=0.62)
        left = split.row(align=True)
        left.alignment = "LEFT"                         # (a button centres its text)
        # a flat button, not a label: its tooltip names the CAD colour's code (labels have no tooltip)
        if swatch:
            op = left.operator("fresing.import_row_pick", text=item.words, icon_value=swatch, emboss=False)
        else:
            op = left.operator("fresing.import_row_pick", text=item.words, icon="COLOR", emboss=False)
        op.index = index
        right = split.row(align=True)
        right.enabled = not item.colour_only            # no material to show: they keep their colour
        right.prop(item, "choice", expand=True)


def _uses(it) -> str:
    from ..core.words import plural
    used = []
    if it.parts:
        used.append(plural(it.parts, "part"))
    if it.faces:
        used.append(plural(it.faces, "face"))
    return " and ".join(used) or "no part"


def _row_tip(it) -> str:
    """The row's tooltip: the colour in words, its code in the CAD file and where it is used."""
    return f"{it.words} – colour {it.name} in the CAD file: {_uses(it)}"


def _row_why(it) -> str:
    """Why the colour's default is what it is, in a few words."""
    if it.colour_only:
        return "these parts have no material in the file, so they keep their colour"
    if it.own:
        return "the colour a bare part of this material has in the CAD program: Material"
    if it.default == "MATERIAL":
        return "named in the file as a material (plastic, rubber, metal): Material"
    if it.faces and not it.parts:
        return "faces painted in the CAD file: Paint"
    return "a colour the CAD file gives these parts over their material: Paint"


def draw_window(op, layout, context) -> None:
    """The window's body (Cancel / Continue are the form window's)."""
    from .ui import gap, hint, wrap
    name = os.path.basename(STATE.get("path") or op.filepath or "") or "the STEP file"
    head = layout.row()
    head.label(text=name, icon="FILE_3D")
    n = STATE.get("parts") or 0
    if STATE.get("reading"):
        head.label(text="Reading the file…")
    elif n:
        from ..core.words import plural
        head.label(text=plural(n, "part"))
    if STATE.get("message"):
        wrap(layout, context, STATE["message"], icon="INFO")
    gap(layout)
    layout.label(text="Finish", icon="MATERIAL")
    row = layout.row(align=True)
    if STATE.get("as_before"):                       # a model from before: "As before" stays to go back to
        row.prop_enum(op, "finish", "AS_BEFORE")
    row.prop_enum(op, "finish", "PAINT")
    row.prop_enum(op, "finish", "MATERIAL")
    if STATE.get("as_before"):                       # (the line stays while the window is open: no jumping rows)
        hint(layout, context, "This model came in before the import settings: it keeps its looks. Keep CAD paint gives "
                              "its painted parts the CAD file's paint")
    split = layout.split(factor=0.25)
    split.active = op.finish == "PAINT"
    split.label(text="Paint look")
    split.prop(op, "paint_look", text="")
    gap(layout)
    coll = _rows(context)
    count = len(coll) if coll is not None else 0
    layout.label(text=f"Colours in this file ({count})" if count else "Colours in this file", icon="COLOR")
    if STATE.get("reading"):
        hint(layout, context, "Reading the file… Continue already works: then every colour gets the default")
    elif count:
        box = layout.column()
        box.active = op.finish == "PAINT"
        wm = context.window_manager
        box.template_list("FRESING_UL_import_rows", "", wm, "fresing_import_rows", wm, "fresing_import_rows_index",
                          rows=min(8, max(3, count)))
        idx = wm.fresing_import_rows_index
        if 0 <= idx < count:
            it = coll[idx]
            sub = box.box().column(align=True)
            sub.label(text=f"{it.words}: {_uses(it)}")
            hint(sub, context, "Default: " + _row_why(it))
            split = sub.split(factor=0.38)
            split.label(text="Look of this colour")
            r = split.row(align=True)
            if it.look_label:
                text = it.look_label
            elif it.choice == "PAINT":
                text = f"{_look_label(IO.paint_look_for(it.all_cast, op.paint_look))} (the Paint look)"
            else:
                text = "Each part's own material"
            r.operator("fresing.import_row_look", text=text, icon="DOWNARROW_HLT")
            if it.look:
                r.operator("fresing.import_row_look_clear", text="", icon="X")
    else:
        hint(layout, context, "No colours in this file: every part comes in as its CAD material or by its name")
    gap(layout)
    layout.label(text="Welds", icon="MOD_SIMPLEDEFORM")
    layout.prop(op, "welds", text="Weld beads become welds")
    named = STATE.get("welds_named", -1)
    if named > 0:
        hint(layout, context, f"Named as welds in the file: {named}. Weld beads without such a name are found by their "
                              "shape while importing")
    elif named == 0:
        hint(layout, context, "No part is named as a weld; weld beads are also found by their shape while importing")
    gap(layout)
    split = layout.split(factor=0.25)
    split.active = split.enabled = STATE.get("mode") != "again"
    split.label(text="Detail")
    split.row(align=True).prop(op, "quality", expand=True)
    split = layout.split(factor=0.25)
    split.active = STATE.get("mode") != "update"
    split.label(text="Up axis")
    split.row(align=True).prop(op, "up_axis", expand=True)
    if STATE.get("mode") == "update":
        hint(layout, context, "A new revision keeps the model's place and up axis")
    elif STATE.get("mode") == "again":
        hint(layout, context, "Import again comes from the stored copy at its own detail; to change the detail, "
                              "import the file with Import STEP…")
    # room for task 0342's rows: part size, bolts / nuts / washers, More options, "Use these next time"


class FRESING_OT_import_settings(bpy.types.Operator):
    """Shows how the STEP file you picked will come in, before it is read: Paint or Material for each of its colours, the
    welds, the detail and the up axis. Continue imports it, Cancel imports nothing"""

    bl_idname = "fresing.import_settings"
    bl_label = "Import settings"
    bl_options = {"INTERNAL"}              # Continue starts Import STEP, which makes its own undo step; not in F3

    filepath: StringProperty(subtype="FILE_PATH", options={"HIDDEN", "SKIP_SAVE"})
    update_root: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    again: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    finish: EnumProperty(name="Finish", items=FINISH_ITEMS, default="PAINT",
                         description="Keep CAD paint: painted parts and faces come in painted in their CAD colour, bare "
                                     "parts as their material. CAD material only: every part as its material")
    paint_look: EnumProperty(name="Paint look", items=PAINT_LOOK_ITEMS, default=IO.DEFAULT_PAINT_LOOK,
                             description="The look of the colours that come in as Paint, in their CAD colour. A colour "
                                         "can get another look of its own below the list")
    welds: BoolProperty(name="Weld beads become welds", default=True,
                        description="On: weld beads in the file become welds you can paint and list (3 Looks > Welds). "
                                    "Off: they are left out, as welds and as parts")
    quality: EnumProperty(name="Detail", items=QUALITY_ITEMS, default="normal",
                          description="How finely curved faces are cut into triangles: Draft is fast, Fine is smooth "
                                      "for close-ups")
    up_axis: EnumProperty(name="Up axis", items=UP_ITEMS, default="Z",
                          description="Which axis of the file points up. Turn it later with Z up / Y up on the model's "
                                      "line in 1 Import")

    def invoke(self, context, event):
        s = context.scene.fresing
        root = bpy.data.objects.get(self.update_root) if self.update_root else None
        self.quality = (root.get("fr_quality") if root is not None else "") or s.import_quality
        self.up_axis = s.import_up_axis
        start(context, self)
        from . import form_window
        return form_window.open(self, context, width=620, height=640, title="Import settings", confirm="Continue",
                                icon="IMPORT")

    def draw(self, context):
        draw_window(self, self.layout, context)

    def execute(self, context):
        from . import ops_import
        if ops_import.running():                     # the window stays open and says so (review of 0340)
            self.report({"WARNING"}, "An import is still running: Continue once it is in")
            return {"CANCELLED"}
        here = STATE.get("of") == _of(self)          # Continue in this file's window (else a call without it)
        path = (STATE.get("path") if here else "") or self.filepath or _again_source(self.again)
        data = choices(self, context, rows_too=here)
        if path:
            if data is not None:
                PENDING[path_key(path)] = data
            else:                                    # "As before": no choices – nor any left from an earlier window
                PENDING.pop(path_key(path), None)
        stop()
        s = context.scene.fresing
        if self.update_root:
            params = dict(filepath=self.filepath, quality=self.quality, update_root=self.update_root)
        elif self.again:
            params = dict(again=self.again, quality=self.quality, up_axis=self.up_axis)
        else:
            params = dict(filepath=self.filepath, quality=self.quality, up_axis=self.up_axis)
            s.import_quality, s.import_up_axis = self.quality, self.up_axis     # the stored defaults for next time
        _start_import(params)
        coll = _rows(context)
        if coll is not None:
            coll.clear()
        return {"FINISHED"}

    def cancel(self, context):
        stop()
        coll = _rows(context)
        if coll is not None:
            coll.clear()


def _look_items(self, context):
    """The fold-out's list: the paints (in the colour's CAD colour), then every material of the library and your own."""
    from ..core import materials_lib as ML
    items = [("", "Default", "The rule's choice: Paint in the Paint look, or each part's own material", 0)]
    for i, k in enumerate(IO.PAINT_LOOKS, start=1):
        label = ML.MATERIALS[k].get("label", k)
        items.append((f"P|{k}", f"Paint: {label}", f"Painted, '{label}' in this colour's CAD colour", i))
    try:
        from . import material_picker
        entries = material_picker.all_entries(context.scene)
    except Exception:  # noqa: BLE001
        entries = []
    n = len(items)
    for e in entries:
        if not getattr(e, "ok", True):
            continue
        items.append((f"M|{e.key}", f"Material: {e.name}", f"Every part of this colour as {e.name}", n))
        n += 1
    _ROW_LOOKS[:] = items
    return _ROW_LOOKS


class FRESING_OT_import_row_look(bpy.types.Operator):
    """Pick a look for every part and face of the selected colour: one of the paints (it keeps the CAD colour) or any
    material of the library, your own included. Type to search"""

    bl_idname = "fresing.import_row_look"
    bl_label = "Look of this colour"
    bl_property = "look"
    bl_options = {"INTERNAL"}

    look: EnumProperty(items=_look_items)

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        coll = _rows(context)
        idx = context.window_manager.fresing_import_rows_index
        if coll is None or not 0 <= idx < len(coll):
            return {"CANCELLED"}
        it = coll[idx]
        kind, _sep, key = self.look.partition("|")
        if not kind:
            it.look, it.look_label = "", ""
        elif kind == "P":
            it.choice, it.look = "PAINT", key
            it.look_label = _look_label(key)
        else:
            it.choice, it.look = "MATERIAL", key
            it.look_label = _look_label(key)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_import_row_pick(bpy.types.Operator):
    """Selects this colour: its look and why it has its default show under the list"""

    bl_idname = "fresing.import_row_pick"
    bl_label = "Colour"
    bl_options = {"INTERNAL"}

    index: IntProperty(default=-1, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        coll = _rows(context)
        i = getattr(properties, "index", -1)
        if coll is not None and 0 <= i < len(coll):
            return _row_tip(coll[i]) + ". Click to see its look and why it has its default"
        return cls.__doc__.replace("\n", " ").replace("    ", " ").strip()

    def execute(self, context):
        coll = _rows(context)
        if coll is None or not 0 <= self.index < len(coll):
            return {"CANCELLED"}
        context.window_manager.fresing_import_rows_index = self.index
        _redraw()
        return {"FINISHED"}


class FRESING_OT_import_row_look_clear(bpy.types.Operator):
    """Back to the default look for the selected colour: Paint in the Paint look, or each part's own material"""

    bl_idname = "fresing.import_row_look_clear"
    bl_label = "Default look"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        coll = _rows(context)
        idx = context.window_manager.fresing_import_rows_index
        if coll is not None and 0 <= idx < len(coll):
            coll[idx].look, coll[idx].look_label = "", ""
        _redraw()
        return {"FINISHED"}


PROP_CLASSES = (FRImportRowUI,)
CLASSES = (FRESING_UL_import_rows, FRESING_OT_import_settings, FRESING_OT_import_row_look,
           FRESING_OT_import_row_pick, FRESING_OT_import_row_look_clear)


def register():
    """The window's rows (the operators are in the package's class list)."""
    for c in PROP_CLASSES:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.fresing_import_rows = CollectionProperty(type=FRImportRowUI)
    bpy.types.WindowManager.fresing_import_rows_index = IntProperty(default=0)


def unregister():
    stop()
    for attr in ("fresing_import_rows_index", "fresing_import_rows"):
        if hasattr(bpy.types.WindowManager, attr):
            delattr(bpy.types.WindowManager, attr)
    for c in reversed(PROP_CLASSES):
        bpy.utils.unregister_class(c)
