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
from ..core import units_text as ut
from ..importer import packed

PROP = "fresing_import"
WELD_OFF = "fr_weld_off"            # a weld body left out because the model's Welds switch is off
CAD_BASE = "fr_cad_base"            # the CAD material under a named appearance (a Fusion paint on steel)

# the window's choices for the import that follows it: {absolute file path: {"finish", "paint_look", "welds",
# "rows": {hex: (choice, look)}, "min_mm", "fasteners", "skip", "floor"}} – taken by ``on_import`` / ``carry``
PENDING: dict[str, dict] = {}
LAST: dict = {"welds_left": 0}      # task 0342: weld bodies the last import left out (Welds off), for its report


def path_key(path: str) -> str:
    """The key of ``PENDING``: the file's absolute path, its case as Windows compares it."""
    return os.path.normcase(os.path.abspath(path)) if path else ""


def defaults() -> dict:
    return {"finish": IO.FINISH_PAINT, "paint_look": IO.DEFAULT_PAINT_LOOK, "welds": True, "rows": {},
            "min_mm": 0.0, "fasteners": IO.FASTENERS_INCLUDE, "skip": [], "floor": False,
            "hidden": False, "merge": False, "merge_level": 1, "split": False, "split_names": {}}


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
            "rows": {r.name: (r.choice, r.look) for r in st.rows},
            "min_mm": float(st.min_mm), "fasteners": st.fasteners, "skip": _skip_list(st.skip), "floor": st.floor,
            "hidden": bool(st.hidden), "merge": bool(st.merge), "merge_level": IO.merge_level(st.merge_level),
            "split": bool(st.split), "split_names": IO.split_names(st.split_names)}


def _skip_list(text: str) -> list:
    """The unticked sub-assemblies stored on a model (a JSON list of uids)."""
    try:
        got = json.loads(text) if text else []
    except ValueError:
        return []
    return [str(u) for u in got if u] if isinstance(got, list) else []


def leave_of(data: dict | None) -> dict:
    """The reader's leave-out options (task 0342) from a window's hand-over or a model's stored settings."""
    if not data:
        return {}
    return IO.leave_options(data.get("min_mm") or 0.0, data.get("fasteners") or IO.FASTENERS_INCLUDE,
                            data.get("skip") or (), bool(data.get("hidden", False)))


def stored_leave(root) -> dict:
    """What a model's import left out (its stored settings; {} for every part, or a model without settings)."""
    return leave_of(stored_dict(root)) if root is not None else {}


# ---------------------------------------------------------------------------------------------------------------------
# task 0342: "Use these next time without asking" – the saved choices (Settings), never per file
# ---------------------------------------------------------------------------------------------------------------------

def _prefs():
    try:
        from . import prefs
        return prefs.get()
    except Exception:  # noqa: BLE001 – while Blender starts, or the extension is off
        return None


def ask() -> bool:
    """The import settings window opens at each import (Settings > General: Ask for import settings at each import)."""
    p = _prefs()
    return True if p is None else bool(p.import_ask)


def saved() -> dict | None:
    """The saved choices (``IO.clean_saved``), None when nothing was saved."""
    p = _prefs()
    text = getattr(p, "import_saved", "") if p is not None else ""
    if not text:
        return None
    try:
        return IO.clean_saved(json.loads(text))
    except ValueError:
        return None


def save_choices(data: dict) -> None:
    """Keep a window's choices as the user's defaults and stop asking (the settings file keeps them, task 0283)."""
    p = _prefs()
    if p is None:
        return
    p.import_saved = json.dumps(IO.clean_saved(data), sort_keys=True)
    p.import_ask = False


def saved_line() -> str:
    """The saved choices in one line for Settings ('' when none)."""
    got = saved()
    if got is None:
        return ""
    from ..core import materials_lib as ML
    parts = ["Keep CAD paint" if got["finish"] == IO.FINISH_PAINT else "CAD material only"]
    if got["finish"] == IO.FINISH_PAINT:
        parts.append(ML.MATERIALS.get(got["paint_look"], {}).get("label", got["paint_look"]))
    parts.append("welds on" if got["welds"] else "welds off")
    parts.append(got["quality"].capitalize())
    parts.append(f"{got['up_axis']} up")
    parts.append(f"parts under {ut.mm(got['min_mm'] / 1000.0, 1, trim=True)} left out" if got["min_mm"] else "all parts")
    parts.append({"INCLUDE": "bolts included", "SIMPLE": "bolts simple", "LEAVE": "bolts left out"}[got["fasteners"]])
    parts.append("first model on the floor" if got["floor"] else "CAD place")
    if got["merge"]:                                              # task 0341
        parts.append(f"one object per sub-assembly (level {got['merge_level']})")
    if got["hidden"]:
        parts.append("hidden parts left out")
    if got.get("split"):                                          # task 0760
        parts.append("parts of several bodies split")
    return "Saved: " + ", ".join(parts)


def from_saved(scene) -> dict:
    """A hand-over built from the saved choices, for an import without the window (the colours keep the rule's
    defaults; the floor only for the first model of an empty project)."""
    got = saved() or IO.clean_saved({})
    data = dict(defaults())
    data.update({k: got[k] for k in ("finish", "paint_look", "welds", "min_mm", "fasteners", "hidden", "merge",
                                     "merge_level", "split")})
    data["floor"] = bool(got["floor"]) and not build.model_roots(scene)
    data["saved"] = True
    data["quality"], data["up_axis"] = got["quality"], got["up_axis"]
    return data


def write(root, data: dict, rows: list) -> None:
    """Store the settings on a model root; every row with its decision made explicit (a later version of the rule
    never changes a project's look by itself)."""
    st = getattr(root, PROP)
    st.finish = data.get("finish") if data.get("finish") in (IO.FINISH_PAINT, IO.FINISH_MATERIAL) else IO.FINISH_PAINT
    st.paint_look = data.get("paint_look") or IO.DEFAULT_PAINT_LOOK
    st.welds = bool(data.get("welds", True))
    st.min_mm = max(0.0, float(data.get("min_mm") or 0.0))          # task 0342
    st.fasteners = data.get("fasteners") if data.get("fasteners") in IO.FASTENER_CHOICES else IO.FASTENERS_INCLUDE
    st.skip = json.dumps(sorted(set(data.get("skip") or ()))) if data.get("skip") else ""
    st.floor = bool(data.get("floor", False))
    st.hidden = bool(data.get("hidden", False))                     # task 0341
    st.merge = bool(data.get("merge", False))
    st.merge_level = IO.merge_level(data.get("merge_level", 1))
    st.split = bool(data.get("split", False))                       # task 0760
    names = IO.split_names(data.get("split_names"))
    st.split_names = json.dumps(names, sort_keys=True) if names else ""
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
    from . import merged
    for ob in _parts_of(root):
        if merged.is_merged(ob):                     # task 0341: a merged object's parts keep theirs in its records
            recs = merged.members_of(ob)
            hit = False
            for r in recs:
                base = by_uid.get(build.unscoped(r.get("uid", "")))
                if base:
                    r["base"] = base
                    hit = True
            if hit:
                merged.set_members(ob, recs)
            continue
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
    src = data or old
    if data is not None and old:                 # task 0760: the parts split by hand stay split (the window has no say)
        src = dict(data, split_names=old.get("split_names") or {})
    write(new_root, src, rows)
    store_base_materials(new_root, info)
    news = [r for r in rows if r.hex in set(new)] if old is not None else []
    return news, data


def merge_for(cache_dir: str, old: dict | None = None) -> int:
    """Task 0341: the level a build of this import merges at (0: every part its own object) – the window's choice for
    the file (``PENDING``, still there: ``on_import`` / ``carry`` take it after the build), else the model's own
    (``old``, a model update)."""
    try:
        info = tree_of(cache_dir)
    except (OSError, ValueError):
        return IO.merge_of(old)
    if not is_step_cache(info):
        return 0
    data = PENDING.get(path_key(info.get("source") or ""))
    return IO.merge_of(data if data is not None else old)


def split_for(cache_dir: str, old: dict | None = None, old_cache: str = "") -> dict:
    """Task 0760: what a build of this import splits into bodies – the window's tick for the file (``PENDING``), else
    the model's own (``old``, a model update); the parts split or made one again by hand always the model's – also
    under a new name the supplier gave the part (``old_cache``: the revision it replaces, ``core.bodies``)."""
    names = (old or {}).get("split_names") or {}
    try:
        info = tree_of(cache_dir)
    except (OSError, ValueError):
        return IO.split_of(old, names)
    if names and old_cache and os.path.normpath(old_cache) != os.path.normpath(cache_dir):
        from ..core import bodies as B
        try:
            names = B.follow_renames(names, tree_of(old_cache), info)
        except (OSError, ValueError):
            pass
    if not is_step_cache(info):
        return {"all": False, "names": {}}
    data = PENDING.get(path_key(info.get("source") or ""))
    return IO.split_of(data if data is not None else old, names)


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


LAST_NO_FACES = [0]        # task 0759: parts the last report_left_out counted as having no faces


def report_left_out(scene, cache_dir: str, title: str = "", welds: int = 0) -> int:
    """Task 0342: the report's "Left out" lines from a stored import's ``left_out`` (and ``welds`` weld bodies left
    out after the sorting): one line per reason with the count and the most common names. ``title``: a new import's
    report title ("Imported X") – the report box opens with it when anything was left out; '' keeps the title (a model
    update writes its own). Returns how many parts were left out."""
    s = scene.fresing
    s.report_left.clear()
    try:
        info = tree_of(cache_dir)
    except (OSError, ValueError):
        info = {}
    leave = info.get("leave") or {}
    lines = IO.summary(info.get("left_out") or [], float(leave.get("min_mm") or 0.0), welds)
    total = sum(n for _r, n, _w, _names in lines)
    LAST_NO_FACES[0] = sum(n for r, n, _w, _names in lines if r == "no_faces")       # task 0759: for a model update
    from ..core.words import plural
    for reason, n, _words, names in lines:
        line = s.report_left.add()
        line.uid = reason
        line.text = IO.reason_text(reason, n, float(leave.get("min_mm") or 0.0)) + (f": {names}" if names else "")
    if info.get("hidden_note"):                       # task 0341: the hidden-inside test could not run
        line = s.report_left.add()
        line.uid = "hidden_note"
        line.text = f"Parts hidden inside others: {info['hidden_note']}"
    missing = info.get("skip_not_found") or []
    if missing:
        line = s.report_left.add()
        line.uid = "not_found"
        line.text = (f"{plural(len(missing), 'unticked sub-assembly', 'unticked sub-assemblies')} not found in this "
                     "file: imported as they are")
    if title and (total or missing):
        s.report_new.clear()
        s.report_missing.clear()
        s.report_notes.clear()
        by_settings = total - LAST_NO_FACES[0]
        s.report_title = (f"{title}: {plural(by_settings, 'part')} left out by the import settings" if by_settings
                          else f"{title}: {plural(total, 'part')} without faces left out")   # task 0759
    return total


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
    if ob.type == "member":                    # task 0341: a part inside a merged object
        return IO.norm_hex(getattr(ob, "every", ""))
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
    LAST["welds_left"] = 0
    if welds_on(root):
        weld_cad.after_import(scene, root)
    else:
        LAST["welds_left"] = leave_out_welds(scene, root)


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

from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty,  # noqa: E402
                       StringProperty)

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
# task 0342
SIZE_ITEMS = [("ALL", "All parts", "Every part comes in, however small", 0),
              ("5", "< 5 mm", "Parts whose largest side is shorter than 5 mm are left out (not read, not meshed)", 1),
              ("10", "< 10 mm", "Parts whose largest side is shorter than 10 mm are left out (not read, not meshed)", 2),
              ("25", "< 25 mm", "Parts whose largest side is shorter than 25 mm are left out (not read, not meshed)", 3),
              ("OWN", "Own", "Parts smaller than the number you type are left out", 4)]
FASTENER_ITEMS = [("INCLUDE", "Include", "Bolts, nuts and washers come in as they are in the CAD file", 0),
                  ("SIMPLE", "Simple", "Bolts, nuts and washers come in as a light plain shape: a hex or round head and "
                                       "a shank, a hex nut, a flat washer – far fewer triangles", 1),
                  ("LEAVE", "Leave out", "Bolts, nuts and washers are left out: not read, not meshed, not in the "
                                         "project. A model update with Include brings them back", 2)]

# the window's state besides its values: {"path", "mode" (new / update / again), "root", "job", "parts",
# "welds_named", "system", "message", "reading"}
STATE: dict = {}
_ROW_LOOKS: list = []            # the look list's items stay alive while Blender shows them


def _tree(context=None):
    wm = (context or bpy.context).window_manager
    return getattr(wm, "fresing_import_tree", None)


def tree_refresh(context=None) -> None:
    """The tick tree's derived flags after a tick or a fold (task 0342): ``off`` = under an unticked row, ``shown`` =
    every row above it unfolded; the count of the parts the unticked rows leave out (``STATE["tree_left"]``)."""
    import numpy as np
    coll = _tree(context)
    if coll is None:
        return
    n = len(coll)
    if not n:
        STATE["tree_left"] = 0
        return
    ticked = np.zeros(n, bool)
    folded = np.zeros(n, bool)
    parent = np.zeros(n, np.int32)
    parts = np.zeros(n, np.int32)
    coll.foreach_get("ticked", ticked)
    coll.foreach_get("folded", folded)
    coll.foreach_get("parent", parent)
    coll.foreach_get("parts", parts)
    off = np.zeros(n, bool)
    shown = np.zeros(n, bool)
    left = 0
    for i in range(n):                         # rows come depth first: a parent before its children
        p = int(parent[i])
        if 0 <= p < i:
            off[i] = off[p] or not ticked[p]
            shown[i] = shown[p] and not folded[p]
        else:
            shown[i] = True
        if not ticked[i] and not off[i]:
            left += int(parts[i])
    coll.foreach_set("off", off)
    coll.foreach_set("shown", shown)
    STATE["tree_left"] = left
    _redraw()


def _tree_changed(self, context) -> None:
    tree_refresh(context)


class FRImportTreeRow(bpy.types.PropertyGroup):
    """One sub-assembly of the file in the import settings window (task 0342; ``name`` = its uid)."""
    label: StringProperty()
    depth: IntProperty()
    parts: IntProperty()
    parent: IntProperty(default=-1)
    kids: BoolProperty()
    ticked: BoolProperty(name="Include", default=True, update=_tree_changed,
                         description="Ticked: this sub-assembly comes in. Unticked: it is left out with everything in "
                                     "it (not read, not meshed); a model update with it ticked brings it back")
    folded: BoolProperty(name="Show what is inside", default=True, update=_tree_changed,
                         description="Show or hide the sub-assemblies inside this one")
    shown: BoolProperty()
    off: BoolProperty()                        # under an unticked row: left out with it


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


def _fill_tree(context, rows: list, skip=()) -> None:
    """The scan's sub-assembly rows into the window's tick tree (``skip``: uids to show unticked – the model's own)."""
    coll = _tree(context)
    if coll is None:
        return
    coll.clear()
    skip = set(skip or ())
    kids = {int(r[4]) for r in rows if int(r[4]) >= 0}
    for i, (uid, name, depth, parts, parent) in enumerate(rows):
        it = coll.add()
        it.name = uid
        it.label = name
        it.depth, it.parts, it.parent = int(depth), int(parts), int(parent)
        it.kids = i in kids
        if uid in skip:
            it["ticked"] = False               # (no update per row: one refresh below)
    context.window_manager.fresing_import_tree_index = 0
    STATE["tree_rows"] = len(rows)
    STATE["tree"] = [list(r) for r in rows]           # task 0341: the merge's estimate
    tree_refresh(context)


def unticked(context=None) -> list:
    """The uids the tick tree leaves out: each unticked row that is not inside another unticked one."""
    coll = _tree(context)
    if coll is None:
        return []
    return [it.name for it in coll if not it.ticked and not it.off]


def _sizes_for(path: str, extra_cache: str = "") -> list | None:
    """Every part's size from a stored import of this file (task 0342: "Leaves out about N parts" at once): an
    unchanged stored copy of the same file, else ``extra_cache`` (the old revision a model update replaces)."""
    from .ops_import import cache_root
    from ..core import import_cache
    folders = []
    try:
        for e in import_cache.entries(cache_root()):
            if e.state in (import_cache.OK, import_cache.MOVED) and e.source and path and \
                    os.path.normcase(os.path.abspath(e.source)) == os.path.normcase(os.path.abspath(path)):
                folders.append(e.folder)
    except Exception:  # noqa: BLE001 – no estimate then
        pass
    if extra_cache:
        folders.append(extra_cache)
    for folder in folders:
        try:
            got = IO.sizes_from_tree(tree_of(folder))
        except (OSError, ValueError):
            continue
        if got is not None:
            return got
    return None


def min_mm_of(op) -> float:
    """The part size the window leaves out below (0 = all parts)."""
    choice = getattr(op, "size_choice", "ALL")
    if choice == "ALL":
        return 0.0
    if choice == "OWN":
        return max(0.0, float(getattr(op, "size_own", 0.0)))
    return float(choice)


def _set_size(op, mm: float) -> None:
    mm = float(mm or 0.0)
    if mm <= 0:
        op.size_choice = "ALL"
    elif any(abs(mm - v) < 1e-6 for v in IO.SIZE_PRESETS):
        op.size_choice = f"{mm:g}"
    else:
        op.size_choice, op.size_own = "OWN", mm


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
    STATE["fasteners_n"] = IO.fastener_copies(scan)          # task 0342
    from ..core import bodies as B
    STATE["bodies"] = B.count_scan(scan)                     # task 0760
    _fill_tree(context, scan.get("tree") or [], STATE.get("stored_skip") or ())
    if STATE.get("tree_only"):                                # Import again: the colours come from the stored copy
        STATE["seconds"] = job.seconds
        _redraw()
        return True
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
                 bodies=None,
                 reading=False, stored_rows=None, seconds=0.0, of=_of(op), fasteners_n=-1, tree_rows=0, tree_left=0,
                 stored_skip=[], sizes=None, tree_only=False, has_model=bool(build.model_roots(context.scene)))
    coll = _rows(context)
    if coll is not None:
        coll.clear()
    tree = _tree(context)
    if tree is not None:
        tree.clear()
    if hasattr(context.window_manager, "fresing_import_words"):
        context.window_manager.fresing_import_words = ""          # task 0785: each file starts with an empty line
    op.floor = not STATE["has_model"]                 # task 0342: the first model of an empty project
    got = saved() if not op.update_root and not op.again else None
    if got is not None:                               # a new file starts from the saved choices
        op.finish, op.paint_look, op.welds = got["finish"], got["paint_look"], got["welds"]
        op.fasteners = got["fasteners"]
        _set_size(op, got["min_mm"])
        op.floor = got["floor"] and not STATE["has_model"]
        op.hidden, op.merge, op.merge_level = got["hidden"], got["merge"], got["merge_level"]     # task 0341
        op.split = bool(got.get("split", False))                                                # task 0760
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
            op.fasteners = old["fasteners"]                       # task 0342: the model's own leave-out choices
            _set_size(op, old["min_mm"])
            op.floor = old["floor"]
            STATE["stored_skip"] = old["skip"]
            op.hidden, op.merge, op.merge_level = old["hidden"], old["merge"], old["merge_level"]   # task 0341
            op.split = bool(old.get("split", False))                                            # task 0760
        STATE["sizes"] = _sizes_for(op.filepath, str(root.get("fr_cache", "") or ""))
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
                op.merge, op.merge_level = old["merge"], old["merge_level"]                       # task 0341
                op.split = bool(old.get("split", False))                                        # task 0760
                rows, _n = IO.merge(rows, old["rows"])
                STATE["stored_rows"] = old["rows"]
                STATE["first_paint_look"] = op.paint_look
            leave = info.get("leave") or {}                       # task 0342: as the stored copy was made
            op.fasteners = {"simple": "SIMPLE", "leave": "LEAVE"}.get(leave.get("fasteners"), "INCLUDE")
            _set_size(op, float(leave.get("min_mm") or 0.0))
            STATE["stored_skip"] = list(leave.get("skip") or ())
            op.hidden = bool(leave.get("hidden"))                                             # task 0341
            STATE["sizes"] = IO.sizes_from_tree(info)
            from ..core import bodies as B
            STATE["bodies"] = B.count(info)                                                   # task 0760
            _fill(context, rows, STATE.get("stored_rows"))
            STATE["parts"] = sum(1 for n in info.get("nodes") or [] if n.get("kind") == "part")
            STATE["welds_named"] = _welds_named({"parts": [{"name": n.get("name", ""), "copies": 1}
                                                           for n in info.get("nodes") or []
                                                           if n.get("kind") == "part"]})
            src = STATE["path"]
            if packed.isfile(src):                                # the sub-assemblies and bolts: from the file
                STATE["tree_only"] = True
                STATE["job"] = ScanJob(src)
                if not _take_scan(context):
                    bpy.app.timers.register(_poll_scan, first_interval=0.2)
            else:
                STATE["message"] = ("The file is not where it was: Import again takes the stored copy as it is – "
                                    "part size, bolts and sub-assemblies cannot change")
            return
    if not op.filepath or not os.path.isfile(op.filepath):
        STATE["message"] = "Pick a STEP file first"
        return
    if STATE["sizes"] is None:
        STATE["sizes"] = _sizes_for(op.filepath)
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
    data = {"finish": op.finish, "paint_look": op.paint_look, "welds": op.welds, "rows": rows, "picked": picked,
            "paint_look_changed": first is not None and op.paint_look != first}
    data.update(leave_choices(op, context, rows_too))
    return data


def leave_choices(op, context, rows_too: bool = True) -> dict:
    """Task 0342: part size, bolts, sub-assemblies and floor of a window (``rows_too`` False: a call without the
    window – no tree; a model's own unticked sub-assemblies stay)."""
    if rows_too and STATE.get("tree_rows"):
        skip = unticked(context)
    else:
        skip = list(STATE.get("stored_skip") or ()) if rows_too else []
    floor = bool(getattr(op, "floor", False)) and STATE.get("mode") != "update"
    if STATE.get("mode") == "update" and rows_too:
        root = bpy.data.objects.get(STATE.get("root") or "")
        old = stored_dict(root) if root is not None else None
        floor = bool(old and old.get("floor"))            # how the model came in first; an update never moves it
    out = {"min_mm": min_mm_of(op), "fasteners": getattr(op, "fasteners", IO.FASTENERS_INCLUDE), "skip": skip,
           "floor": floor, "hidden": bool(getattr(op, "hidden", False)),                        # task 0341
           "merge": bool(getattr(op, "merge", False)), "merge_level": IO.merge_level(getattr(op, "merge_level", 1)),
           "split": bool(getattr(op, "split", False))}                                          # task 0760
    out["leave"] = leave_of(out)
    return out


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
    if STATE.get("mode") != "again" and STATE.get("path"):
        from ..importer import step_estimate
        from .ops_import import cache_root
        key = (n, op.quality)
        if STATE.get("estimate_key") != key:
            STATE["estimate_key"] = key
            STATE["estimate"] = step_estimate.line(STATE["path"], n, op.quality, STATE.get("mode") == "update",
                                                   cache_root())
        if STATE.get("estimate"):
            layout.label(text=STATE["estimate"], icon="TIME")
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
    if STATE.get("mode") != "update":                # task 0785: looks from words
        layout.label(text="Describe the looks", icon="FONT_DATA")
        row = layout.row(align=True)
        row.prop(context.window_manager, "fresing_import_words", text="", placeholder="frame RAL 5010, cylinders chrome")
        row.operator("fresing.looks_words_last", text="Use last words", icon="RECOVER_LAST").at_import = True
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
    draw_leave(op, layout, context)                  # task 0342


def size_line(op) -> str:
    """The line under Part size: how many parts it leaves out, when a stored import of the file tells at once."""
    mm = min_mm_of(op)
    if mm <= 0:
        return "Every part comes in"
    sizes = STATE.get("sizes")
    if sizes is None:
        return f"Parts smaller than {ut.mm(mm / 1000.0, 1, trim=True)} are left out: counted during the import"
    from ..core.words import plural
    return f"Leaves out about {plural(IO.count_smaller(sizes, mm), 'part')} of {len(sizes)}"


def fastener_line(op) -> str:
    n = STATE.get("fasteners_n", -1)
    from ..core.words import plural
    found = ("Reading the file…" if STATE.get("reading") else "") if n < 0 else (
        f"{plural(n, 'bolt, nut or washer', 'bolts, nuts and washers')} in this file (by their names)" if n else
        "No bolts, nuts or washers found by their names")
    what = {"INCLUDE": "", "SIMPLE": "a plain head and shank, a hex nut, a flat washer – about half the triangles",
            "LEAVE": "left out: not read, not meshed"}[op.fasteners]
    return "; ".join(x for x in (found, what) if x)


def split_line(op) -> str:
    """Task 0760: the line under "Split parts of several bodies …" – how many the quick scan found."""
    got = STATE.get("bodies")
    if got is None:
        return "Reading the file…" if STATE.get("reading") else (
            "On: a part made of several bodies becomes a sub-assembly with a part per body")
    from ..core import bodies as B
    return B.line(*got, on=bool(op.split))


def tree_line() -> str:
    from ..core.words import plural
    n = STATE.get("tree_rows", 0)
    if STATE.get("reading") and not n:
        return "Reading the file…"
    if not n:
        return "This file has no sub-assemblies to choose from"
    coll = _tree()
    off = len(unticked()) if coll is not None else 0
    if not off:
        return f"All {plural(n, 'sub-assembly', 'sub-assemblies')} come in"
    return (f"{plural(off, 'sub-assembly', 'sub-assemblies')} unticked: leaves out "
            f"{plural(STATE.get('tree_left', 0), 'part')}")


def draw_leave(op, layout, context) -> None:
    """Task 0342: Part size, Bolts / nuts / washers, More options (sub-assemblies, floor), Use these next time."""
    from .ui import gap, hint
    again_stuck = STATE.get("mode") == "again" and STATE.get("message", "").startswith("The file is not where")
    gap(layout)
    col = layout.column()
    col.enabled = not again_stuck
    col.label(text="Part size", icon="FULLSCREEN_EXIT")
    col.row(align=True).prop(op, "size_choice", expand=True)
    split = col.split(factor=0.25)                    # always drawn: the window's rows never jump
    split.active = op.size_choice == "OWN"
    split.label(text="Smaller than")
    r = split.row(align=True)
    r.prop(op, "size_own", text="")
    r.label(text="mm")
    hint(col, context, size_line(op))
    gap(layout)
    col = layout.column()
    col.enabled = not again_stuck
    col.label(text="Bolts, nuts, washers", icon="TOOL_SETTINGS")
    col.row(align=True).prop(op, "fasteners", expand=True)
    hint(col, context, fastener_line(op))
    gap(layout)
    col = layout.column()                             # task 0760: a supplier's machine as one part of many bodies
    col.enabled = not again_stuck
    col.prop(op, "split")
    hint(col, context, split_line(op))
    gap(layout)
    row = layout.row()
    row.alignment = "LEFT"                            # (a button centres its text)
    row.prop(op, "more", text="More options", icon="DOWNARROW_HLT" if op.more else "RIGHTARROW", emboss=False)
    if op.more:
        box = layout.box()
        sub = box.column()
        sub.enabled = not again_stuck
        r = sub.row()
        r.label(text="Sub-assemblies to include", icon="OUTLINER_COLLECTION")
        if STATE.get("tree_rows"):
            r.prop(op, "choose", text="Hide list" if op.choose else "Choose…", toggle=True)
        hint(sub, context, tree_line())
        if op.choose and STATE.get("tree_rows"):
            wm = context.window_manager
            sub.template_list("FRESING_UL_import_tree", "", wm, "fresing_import_tree", wm,
                              "fresing_import_tree_index", rows=min(8, max(3, STATE.get("tree_rows", 0))))
            r = sub.row(align=True)
            r.operator("fresing.import_tree_all", text="Tick all").tick = True
            r.operator("fresing.import_tree_all", text="Untick all").tick = False
        draw_speed(op, box, context, again_stuck)     # task 0341
        box.separator()
        sub = box.column()
        sub.enabled = STATE.get("mode") != "update"
        sub.prop(op, "floor")
        if STATE.get("mode") == "update":
            hint(sub, context, "A model update never moves the model")
        elif STATE.get("has_model"):
            hint(sub, context, "Off for a second model: separate files keep their CAD places to each other")
        else:
            hint(sub, context, "On for the first model of a project")
    gap(layout)
    row = layout.row()
    row.alignment = "LEFT"
    row.prop(op, "remember")


def merge_line(op) -> str:
    """The line under "One object per sub-assembly": how many objects that makes (about), and what it gives up. On and
    off it is about as long, so the rows under it never jump."""
    from ..core.words import plural
    rows = STATE.get("tree") or []
    if not op.merge:
        return "Off: every part is an object of its own – it can move, get a joint or be taken apart on its own"
    if STATE.get("reading") and not rows:
        return "Reading the file… Its parts will keep their looks, but cannot move on their own"
    if not rows:
        return "This file has no sub-assemblies: every part stays an object of its own, as with this off"
    coll = _tree()
    ticked = [it.ticked and not it.off for it in coll] if coll is not None and len(coll) == len(rows) else None
    n, inside, objects = IO.merge_estimate(rows, STATE.get("parts", 0), op.merge_level, ticked)
    if not n:
        return (f"No sub-assembly at level {op.merge_level}: the file has {plural(IO.levels_of(rows), 'level')} of "
                "them. Pick a lower level")
    return (f"{plural(n, 'sub-assembly', 'sub-assemblies')} with {plural(inside, 'part')} become "
            f"{plural(n, 'object')} (about {objects} in all); their parts cannot move on their own")


def hidden_line(op) -> str:
    if not op.hidden:
        return "Off: every part comes in, also those closed in by others (inside a housing, a bearing's rollers)"
    return ("Parts no view from outside reaches are left out after the file is read (a few seconds more); a room "
            "behind a closed door counts as closed")


def draw_speed(op, layout, context, stuck: bool = False) -> None:
    """Task 0341: the two speed options in More options, each with what it gives up (one line under each, as long on
    as off: the window never jumps)."""
    from .ui import hint
    layout.separator()
    col = layout.column()
    col.enabled = not stuck
    col.label(text="For very large models", icon="MOD_DECIM")
    row = col.row(align=True)
    row.prop(op, "merge")
    sub = row.row(align=True)
    sub.active = op.merge
    sub.prop(op, "merge_level", text="Level")
    hint(col, context, merge_line(op))
    col.prop(op, "hidden")
    hint(col, context, hidden_line(op))


class FRESING_OT_import_settings(bpy.types.Operator):
    """Shows how the STEP file you picked will come in, before it is read: Paint or Material for each of its colours, the
    welds, the detail and the up axis. Continue imports it, Cancel imports nothing"""

    bl_idname = "fresing.import_settings"
    fr_client_view = "the import settings of a file before it is read (task 0340)"
    fr_form = "window"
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
    # task 0342
    size_choice: EnumProperty(name="Part size", items=SIZE_ITEMS, default="ALL",
                              description="Leave out small parts: they are not read or meshed, so a big model comes in "
                                          "faster and lighter. Size = the part's largest side. A model update with All "
                                          "parts brings them back")
    size_own: FloatProperty(name="Smaller than", default=10.0, min=0.1, max=100000.0, precision=1,
                            description="Parts whose largest side is shorter than this many mm are left out")
    fasteners: EnumProperty(name="Bolts, nuts, washers", items=FASTENER_ITEMS, default="INCLUDE",
                            description="Bolts, nuts and washers, found by their names: as they are, as a light plain "
                                        "shape, or left out")
    more: BoolProperty(name="More options", default=False,
                       description="Show the sub-assemblies to include, the speed options for very large models and "
                                   "where the model is put")
    choose: BoolProperty(name="Choose…", default=False,
                         description="Show every sub-assembly of the file with a tick box: untick one to leave it out "
                                     "with everything in it")
    floor: BoolProperty(name="Put the model on the floor, centred", default=False,
                        description="On: the model's lowest point goes on the floor and its middle over the centre of "
                                    "the scene. Off: it keeps its place from the CAD file (separate files of one machine "
                                    "keep their places to each other). On by itself for the first model of a project")
    # task 0341: the speed options (off unless the model or your saved settings have them)
    split: BoolProperty(name="Split parts of several bodies into parts of their own", default=False,
                        options={"SKIP_SAVE"},
                        description="On: a part made of several bodies (a supplier's machine sent as one part) becomes "
                                    "a sub-assembly of the same name with a part per body, so each body can get its own "
                                    "look, joint or label. Off: it stays one part – right-click it later to split it")
    merge: BoolProperty(name="One object per sub-assembly", default=False, options={"SKIP_SAVE"},
                        description="Faster with very large models: each sub-assembly at the level you pick comes in as "
                                    "ONE object, its parts keeping their looks (groups and 3 Looks work as before). Its "
                                    "parts cannot move on their own: no joints, poses, Take apart or moving one part "
                                    "inside it – the whole object can still get a joint. A model update matches it as one "
                                    "part; one with this off brings the parts back")
    merge_level: IntProperty(name="Level", default=1, min=1, max=IO.MAX_LEVEL, options={"SKIP_SAVE"},
                             description="Which sub-assemblies become one object: 1 = those right under the model, 2 = "
                                         "the ones inside those, and so on. Parts above that level stay as they are")
    hidden: BoolProperty(name="Leave out parts hidden inside others", default=False, options={"SKIP_SAVE"},
                         description="Lighter and faster: parts that no view from outside the model reaches are not "
                                     "imported – parts inside a closed housing, bearing rollers inside a bearing. "
                                     "Careful: a gap of a centimetre or so counts as a view, so only parts closed in "
                                     "on every side go; a room behind a closed door counts as closed. They are listed "
                                     "in the import report and come back with a model update with this off")
    remember: BoolProperty(name="Use these next time without asking", default=False,
                           description="Keep these settings as yours and skip this window from now on: files come in "
                                       "with them (the colours as the rules say). Settings > General brings the window "
                                       "back")

    def invoke(self, context, event):
        s = context.scene.fresing
        root = bpy.data.objects.get(self.update_root) if self.update_root else None
        self.quality = (root.get("fr_quality") if root is not None else "") or s.import_quality
        self.up_axis = s.import_up_axis
        start(context, self)
        from . import form_window
        return form_window.open(self, context, width=620, height=1040, title="Import settings", confirm="Continue",
                                icon="IMPORT", min_width=560)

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
        if self.remember:                            # task 0342: the user's defaults from now on, no window
            keep = dict(data or defaults())
            if data is None:                         # "As before" is no choice to keep
                keep.update(leave_choices(self, context, here))
            keep.update(quality=self.quality, up_axis=self.up_axis, floor=self.floor)
            save_choices(keep)
        words = context.window_manager.fresing_import_words if not self.update_root else ""
        if words.strip():                            # task 0785: the words go with the choices
            data = dict(data if data is not None else defaults(), words=words)
        if path:
            if data is not None:
                PENDING[path_key(path)] = data
            else:                                    # "As before": no choices – nor any left from an earlier window
                PENDING.pop(path_key(path), None)
        stop()
        s = context.scene.fresing
        if self.update_root:
            params = dict(filepath=self.filepath, quality=self.quality, update_root=self.update_root, look=True)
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
    fr_client_view = "the import settings of a file before it is read (task 0340)"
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
    fr_client_view = "the import settings of a file before it is read (task 0340)"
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
    fr_client_view = "the import settings of a file before it is read (task 0340)"
    bl_label = "Default look"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        coll = _rows(context)
        idx = context.window_manager.fresing_import_rows_index
        if coll is not None and 0 <= idx < len(coll):
            coll[idx].look, coll[idx].look_label = "", ""
        _redraw()
        return {"FINISHED"}


class FRESING_UL_import_tree(bpy.types.UIList):
    """The sub-assemblies of the file (task 0342): fold arrow, tick box, name, how many parts are inside."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index=0):
        row = layout.row(align=True)
        row.active = not item.off
        if item.depth and not self.filter_name:
            row.separator(factor=1.4 * item.depth)
        if item.kids and not self.filter_name:
            row.prop(item, "folded", text="", icon="RIGHTARROW" if item.folded else "DOWNARROW_HLT", emboss=False)
        else:
            row.label(text="", icon="BLANK1")
        row.prop(item, "ticked", text="")
        row.label(text=item.label)
        right = row.row()
        right.alignment = "RIGHT"
        from ..core.words import plural
        right.label(text=plural(item.parts, "part"))

    def filter_items(self, context, data, propname):
        import numpy as np
        coll = getattr(data, propname)
        if self.filter_name:                        # a search shows every match, folded or not
            flags = bpy.types.UI_UL_list.filter_items_by_name(self.filter_name, self.bitflag_filter_item, coll,
                                                              "label")
            return flags, []
        shown = np.zeros(len(coll), bool)
        coll.foreach_get("shown", shown)
        return np.where(shown, self.bitflag_filter_item, 0).tolist(), []


class FRESING_OT_import_tree_all(bpy.types.Operator):
    """Tick or untick every sub-assembly in the list"""

    bl_idname = "fresing.import_tree_all"
    bl_label = "Tick all"
    bl_options = {"INTERNAL"}

    tick: BoolProperty(default=True, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return ("Tick every sub-assembly: the whole file comes in" if getattr(properties, "tick", True) else
                "Untick every sub-assembly: then tick the ones you want")

    def execute(self, context):
        coll = _tree(context)
        if coll is None or not len(coll):
            return {"CANCELLED"}
        coll.foreach_set("ticked", [bool(self.tick)] * len(coll))
        tree_refresh(context)
        return {"FINISHED"}


class FRESING_OT_import_saved_clear(bpy.types.Operator):
    """Forget the saved import settings and ask again at each import: the import settings window opens after you pick
    or drop a file"""

    bl_idname = "fresing.import_saved_clear"
    bl_label = "Forget them and ask again"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        p = _prefs()
        if p is None:
            return {"CANCELLED"}
        p.import_saved = ""
        p.import_ask = True
        self.report({"INFO"}, "The import settings window opens again at each import")
        return {"FINISHED"}


PROP_CLASSES = (FRImportRowUI, FRImportTreeRow)
CLASSES = (FRESING_UL_import_rows, FRESING_OT_import_settings, FRESING_OT_import_row_look,
           FRESING_OT_import_row_pick, FRESING_OT_import_row_look_clear, FRESING_UL_import_tree,
           FRESING_OT_import_tree_all, FRESING_OT_import_saved_clear)


def register():
    """The window's rows (the operators are in the package's class list)."""
    for c in PROP_CLASSES:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.fresing_import_rows = CollectionProperty(type=FRImportRowUI)
    bpy.types.WindowManager.fresing_import_rows_index = IntProperty(default=0)
    bpy.types.WindowManager.fresing_import_tree = CollectionProperty(type=FRImportTreeRow)       # task 0342
    bpy.types.WindowManager.fresing_import_tree_index = IntProperty(default=0)


def unregister():
    stop()
    for attr in ("fresing_import_tree_index", "fresing_import_tree", "fresing_import_rows_index",
                 "fresing_import_rows"):
        if hasattr(bpy.types.WindowManager, attr):
            delattr(bpy.types.WindowManager, attr)
    for c in reversed(PROP_CLASSES):
        bpy.utils.unregister_class(c)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: the import's two preferences (task 0342) and Settings > General > Import (order 40).
# ---------------------------------------------------------------------------------------------------------------------

from ..core.settings_pages import Section  # noqa: E402

PREFS = {
    "import_ask": BoolProperty(                                   # task 0342
        name="Ask for import settings at each import", default=True,
        description="On: the import settings window opens after you pick or drop a STEP file (paint, part size, bolts, "
                    "sub-assemblies, floor). Off: the file comes in with the settings you saved with \"Use these next "
                    "time without asking\" – a model update or Import again with the model's own settings"),
    "import_saved": StringProperty(                               # task 0342: the saved choices (JSON), never per file
        name="Saved import settings", default="", options={"HIDDEN"},
        description="The import settings saved with \"Use these next time without asking\": finish, paint look, welds, "
                    "detail, up axis, part size, bolts, floor"),
}


def draw_settings(layout, context, p) -> None:
    """Task 0342: "Ask for import settings at each import" and, when they are saved, what they are."""
    from . import ui
    col = layout.column()
    col.label(text="Import", icon="IMPORT")
    col.prop(p, "import_ask")
    line = saved_line()
    if line:
        ui.hint(col, context, line)
        col.operator("fresing.import_saved_clear", icon="X")
    elif not p.import_ask:
        ui.hint(col, context, "Nothing saved yet: files come in with the default settings")


SETTINGS_SECTIONS = (Section("general", "import", 40, draw_settings),)
