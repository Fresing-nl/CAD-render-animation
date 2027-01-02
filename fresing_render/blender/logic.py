"""Scene logic used by operators and tests (no UI code here)."""

from __future__ import annotations

import math

import numpy as np

import bpy
from mathutils import Matrix, Vector

from ..core import rules as R
from . import build, faces, materials

# ---------------------------------------------------------------------------
# rules <-> scene
# ---------------------------------------------------------------------------


def rules_from_scene(s) -> list[R.Rule]:
    return [R.Rule(r.target, r.field, r.op, r.value, r.enabled, r.note) for r in s.rules]


def load_rules_into_scene(s, rules: list[R.Rule]) -> None:
    s.rules.clear()
    for r in rules:
        item = s.rules.add()
        item.target, item.field, item.op, item.value, item.enabled, item.note = (
            r.target, r.field, r.op, r.value, r.enabled, r.note)
    s.rules_index = 0


def ensure_default_rules(s) -> bool:
    """For a project without a rule set: default rules when there are none. True if changed. A project with a rule
    set keeps its rules, also none at all (a rule set started empty). (Task 0350b: the upgrade of the untouched rules
    of before 0.2.8 is gone.)"""
    if getattr(s, "rule_set", ""):
        return False
    if len(s.rules) == 0:
        load_rules_into_scene(s, R.default_rules())
        return True
    return False


def shape_of_mesh(me) -> str:
    """What a part's mesh is by its shape alone (task 0302, ``core/shape_hints``): "washer", "hex_nut",
    "o_ring" or "". Big meshes are not looked at (no small standard part)."""
    from ..core import shape_hints
    if me is None or not hasattr(me, "loop_triangles") or len(me.polygons) > shape_hints.MAX_TRIS:
        return ""
    n_v = len(me.vertices)
    tris = me.loop_triangles
    if n_v < 6 or len(tris) < 8 or len(tris) > shape_hints.MAX_TRIS:
        return ""
    pts = np.empty(n_v * 3, dtype=np.float64)
    me.vertices.foreach_get("co", pts)
    idx = np.empty(len(tris) * 3, dtype=np.int64)
    tris.foreach_get("vertices", idx)
    return shape_hints.hint(pts.reshape(-1, 3), idx.reshape(-1, 3))


def facts_for_object(ob, shapes: dict | None = None) -> R.PartFacts:
    """``shapes``: a dict kept for one sorting pass, so every copy of a part's mesh is looked at once."""
    asm = build.parent_assembly(ob)
    name = ob.get(build.PROP_NAME, ob.name)
    path = build.path_of(ob)
    assembly = asm.get(build.PROP_NAME, asm.name) if asm else ""
    shape = ""
    if ob.type == "MESH" and R.shape_wanted(name, path, assembly):
        key = ob.data.name
        if shapes is not None and key in shapes:
            shape = shapes[key]
        else:
            shape = shape_of_mesh(ob.data)
            if shapes is not None:
                shapes[key] = shape
    return R.facts_for(
        name,
        path=path,
        color=ob.get(build.PROP_COLOR, ""),
        assembly=assembly,
        cad_material=ob.get(build.PROP_CAD_MATERIAL, ""),
        shape=shape,
    )


def start_look(s, name: str) -> tuple[str, str]:
    """The look a new group starts with: the one the project's rule set lists for it, else the
    built-in look for its name."""
    from . import rule_sets
    look = rule_sets.saved_looks(s).get(name)
    return look if look else R.default_material_for_group(name)


def ensure_group(s, name: str):
    g = s.groups.get(name)
    if g is None:
        g = s.groups.add()
        g.name = name
        g["_old_name"] = name
        mat_id, color = start_look(s, name)
        g.material = mat_id
        g.color = color
    return g


# task 0622a: the objects of the workshop's own app-made models carry one of these – the doors that open
# (``maker_doors.KEY_TAG``) and the cranes on a runway (``workshop_crane.PART``); their looks are the workshop's
APP_MADE_TAGS = ("fr_ws_door_key", "fr_wcrane_part", "fr_screen_model")     # task 0579e: ready-made screens


def sortable_parts(scene):
    """The parts the sorting gives a look: every part but a House Planner house's (task 0459 – its surfaces keep the
    materials House Planner gave them through any later import, model update or sorting) and but the workshop's own
    doors and cranes (task 0622a – their looks are the workshop maker's, as its walls' are)."""
    from .house_import import TAG
    return [ob for ob in build.iter_parts(scene)
            if ob.get(TAG) != "part" and not any(t in ob for t in APP_MADE_TAGS)]


def sort_plan(scene, rules: list[R.Rule], aliases: dict, parts=None) -> dict:
    """Where the rules would put every part and face set, without changing anything.

    Returns {'parts': [...], 'groups': [group per part, hand choices included], 'counts': hits per
    rule, 'unmatched': n, 'per_group': {group: parts}, 'face_groups': {object name: [group per face
    set]}, 'per_face_group': {group: face sets}, 'by_rules': groups the rules fill (not by hand)}."""
    parts = sortable_parts(scene) if parts is None else parts
    from . import merged                     # task 0341: a merged object's parts are sorted one by one
    parts, owners = merged.expand(parts)
    shapes: dict = {}
    facts = [merged.facts(ob) if ob.type == merged.KIND else facts_for_object(ob, shapes) for ob in parts]
    groups, counts, unmatched = R.classify(facts, rules)
    from . import import_settings            # task 0340: the CAD paint of models imported with import settings
    groups, material_of, looks = import_settings.adjust(parts, facts, groups, rules)
    out: list[str] = []
    per_group: dict[str, int] = {}
    by_rules: set[str] = set()
    for ob, g in zip(parts, groups):
        g = aliases.get(g, g)                # groups the user renamed keep their new name
        manual = ob.get("fr_group_manual")
        if manual:
            g = manual
            material_of[ob.name] = manual
        else:
            by_rules.add(g)
            material_of[ob.name] = aliases.get(material_of[ob.name], material_of[ob.name])
        out.append(g)
        per_group[g] = per_group.get(g, 0) + 1
    new_group = {ob.name: g for ob, g in zip(parts, out)}
    looks = {aliases.get(k, k): v for k, v in looks.items()}
    members = {(m.ob.name, m.k): (m, new_group[m.name]) for m in parts if m.type == merged.KIND}
    owner_groups = {ob.name: new_group.get(f"{ob.name}\x1f0", R.FALLBACK_GROUP) for ob in owners}
    objects = [ob for ob in parts if ob.type != merged.KIND] + owners
    face_groups, per_face_group = faces.plan(objects, rules, aliases,
                                             part_group=lambda ob: new_group.get(ob.name) or owner_groups[ob.name],
                                             rule_counts=counts, by_rules=by_rules,
                                             choose=import_settings.face_chooser(material_of, looks, aliases),
                                             members=members)
    unsorted = sum(1 for i in unmatched if groups[i] == R.FALLBACK_GROUP)
    return {"parts": parts, "groups": out, "counts": counts, "unmatched": unsorted, "per_group": per_group,
            "face_groups": face_groups, "per_face_group": per_face_group, "by_rules": by_rules, "looks": looks,
            "objects": objects, "owner_groups": owner_groups, "owners": owners}


def apply_rules(scene, objs=None) -> dict:
    """Sort every part into a material group and assign the group materials.

    ``objs`` (task 0686): sort only the parts among these objects (a library crane's, a cable's) – their groups, face
    sets and materials; the groups' counts, face counts and "unsorted" change by what those parts add or take away, and
    the rules' hit counts by the hits of parts never sorted before (a part sorted again keeps its facts, so its hits stay
    counted once). No other part is read or written. A part sorted before that has face sets of its own, or a merged
    object, sends the whole sorting the old way (its old face counts are not kept per part)."""
    if objs is not None:
        got = _apply_rules_to(scene, objs)
        if got is not None:
            return got
    from . import rule_sets
    s = scene.fresing
    rule_sets.ensure(scene)
    plan = sort_plan(scene, rules_from_scene(s), {a.source: a.target for a in s.group_aliases})
    return _write_plan(scene, plan)


SCOPED_SORTS: list = []     # task 0686: the last scoped sortings {"parts": n sorted, "new": n, "again": n} (tests)


def _apply_rules_to(scene, objs):
    """``apply_rules(objs=…)``; None when the whole sorting is needed."""
    from . import merged, rule_sets
    from .house_import import TAG
    parts = []
    seen = set()
    for ob in objs:
        if ob is None or ob.name in seen:
            continue
        seen.add(ob.name)
        if ob.get(build.PROP_KIND) != "part" or ob.type != "MESH":
            continue
        if ob.get(TAG) == "part" or any(t in ob for t in APP_MADE_TAGS):
            continue
        if merged.is_merged(ob):
            return None
        parts.append(ob)
    again = [ob for ob in parts if build.PROP_GROUP in ob]
    if any(faces.PROP_GROUPS in ob for ob in again):
        return None
    new = [ob for ob in parts if build.PROP_GROUP not in ob]
    s = scene.fresing
    rule_sets.ensure(scene)
    rules = rules_from_scene(s)
    aliases = {a.source: a.target for a in s.group_aliases}
    out = {"parts": 0, "groups": 0, "unmatched": 0, "face_sets": 0, "kept_own": 0}
    groups: set = set()
    for batch, first in ((new, True), (again, False)):
        if not batch:
            continue
        old = {ob.name: (str(ob.get(build.PROP_GROUP, "")), bool(ob.get("fr_group_manual"))) for ob in batch}
        plan = sort_plan(scene, rules, aliases, parts=batch)
        got = _write_plan(scene, plan, scoped=True, count_rules=first, old=None if first else old)
        groups |= got.pop("_groups")
        for k in ("parts", "unmatched", "face_sets", "kept_own"):
            out[k] += got[k]
    out["groups"] = len(groups)
    SCOPED_SORTS.append({"parts": len(parts), "new": len(new), "again": len(again)})
    del SCOPED_SORTS[:-20]
    return out


def _write_plan(scene, plan, scoped: bool = False, count_rules: bool = True, old: dict | None = None) -> dict:
    """Write a sorting plan (``sort_plan``) into the project. ``scoped`` (task 0686): the plan holds some parts only –
    counts change by what they add (``old`` {name: (group before, by hand)}: what they take away), nothing else is
    walked."""
    s = scene.fresing
    parts, counts, by_rules = plan["parts"], plan["counts"], plan["by_rules"]
    per_group, per_face_group = plan["per_group"], plan["per_face_group"]
    if scoped:
        gone = 0
        if old:
            gone = sum(1 for g, manual in old.values() if g == R.FALLBACK_GROUP and not manual)
        s.unmatched = max(0, s.unmatched + plan["unmatched"] - gone)
    else:
        s.unmatched = plan["unmatched"]
    for ob, g in zip(parts, plan["groups"]):
        ob[build.PROP_GROUP] = g
    for name, g in plan["owner_groups"].items():             # task 0341: a merged object: its first part's group
        ob = bpy.data.objects.get(name)
        if ob is not None:
            ob[build.PROP_GROUP] = g
    objects = plan["objects"]
    faces.write_groups(objects, plan["face_groups"])         # faces with a look of their own
    for i, c in enumerate(counts):
        if not scoped:
            s.rules[i].count = c
        elif count_rules and c:
            s.rules[i].count += c
    from .props import held_looks
    from . import import_settings
    looks = plan["looks"]
    from . import rule_sets
    kept = rule_sets.saved_looks(s) if looks else {}
    with held_looks():                       # task 0366: new groups' looks reach the parts in one walk, not one each
        for name in list(per_group) + list(per_face_group):
            new = s.groups.get(name) is None
            g = ensure_group(s, name)
            # task 0340: a new group of the CAD paint takes its import's look – a look picked in the window always,
            # the Paint look only where the project's rule set has no look of its own for that group
            if new and name in looks and (looks[name][2] or name not in kept):
                import_settings.give_look(g, looks[name])
        if scoped:                           # task 0686: only new groups got a look – no part outside the plan is in
            from . import props              # one; the plan's own parts get their materials below (no walk of all)
            if props._HELD:
                props._HELD[-1].pop(scene.name, None)
    if scoped:
        for name, (g_old, _manual) in (old or {}).items():
            g = s.groups.get(g_old)
            if g is not None and g.count > 0:
                g.count -= 1
        for g in s.groups:
            n, f = per_group.get(g.name, 0), per_face_group.get(g.name, 0)
            if n:
                g.count += n
            if f:
                g.faces += f
            if g.name in by_rules and not g.by_rules:
                g.by_rules = True
    else:
        for g in s.groups:
            g.count = per_group.get(g.name, 0)
            g.faces = per_face_group.get(g.name, 0)
            if g.by_rules != (g.name in by_rules):
                g.by_rules = g.name in by_rules
    wanted = None
    if scoped:                                               # (only the groups the plan's parts use)
        wanted = {ob[build.PROP_GROUP] for ob in objects}
        for ob in objects:
            wanted.update(faces.groups_on(ob))
    mats = {g.name: materials.group_material(g) for g in s.groups if wanted is None or g.name in wanted}
    kept_own = 0
    for ob in objects:
        if materials.own_material_of(ob) is not None:        # task 0526: the user's own Blender material stays
            kept_own += 1
            continue
        materials.assign(ob, mats[ob[build.PROP_GROUP]])
        faces.assign(ob, mats)
    from . import merged
    merged.assign_all(plan["owners"], mats)                  # task 0341: one slot per group on a merged object
    SORT_GEN[0] += 1                                         # task 0476b: the group index is made again
    from . import condition                                  # task 0921a: new parts in a scene that is worn
    condition.newcomers(scene, parts if scoped else None)
    out = {"parts": len(parts), "groups": len(set(per_group) | set(per_face_group)),
           "unmatched": plan["unmatched"], "face_sets": sum(per_face_group.values()), "kept_own": kept_own}
    if scoped:
        out["_groups"] = set(per_group) | set(per_face_group)
    return out


def refresh_group_materials(scene, objs=None) -> None:
    """Every part takes its group's material again. ``objs`` (task 0686): only the parts among these objects."""
    s = scene.fresing
    mats = {g.name: materials.group_material(g) for g in s.groups}
    from . import merged
    owners = []
    if objs is None:
        pool = sortable_parts(scene)
    else:
        from .house_import import TAG
        pool = [ob for ob in objs if ob is not None and ob.get(build.PROP_KIND) == "part" and ob.type == "MESH"
                and ob.get(TAG) != "part" and not any(t in ob for t in APP_MADE_TAGS)]
    for ob in pool:
        g = ob.get(build.PROP_GROUP)
        if materials.own_material_of(ob) is not None:        # task 0526
            continue
        if g in mats:
            materials.assign(ob, mats[g])
        faces.assign(ob, mats)
        if merged.is_merged(ob):
            owners.append(ob)
    merged.assign_all(owners, mats)                          # task 0341


def parts_in_group(scene, group: str):
    """The objects of a group's parts – a merged object (task 0341) when any of its parts is in it."""
    from . import merged
    return [ob for ob in sortable_parts(scene) if ob.get(build.PROP_GROUP) == group
            or (merged.is_merged(ob) and group in faces.groups_on(ob))]


# ---------------------------------------------------------------------------
# paint schemes
# ---------------------------------------------------------------------------


def save_scheme(s, name: str):
    sch = s.schemes.get(name) or s.schemes.add()
    sch.name = name
    sch.looks.clear()
    for g in s.groups:
        look = sch.looks.add()
        look.group, look.material, look.color = g.name, g.material, g.color
        look.key = g.mat_key                            # task 0273: the material-picker entry it was
    return sch


def apply_scheme(scene, name: str) -> int:
    s = scene.fresing
    sch = s.schemes.get(name)
    if sch is None:
        return 0
    from . import machining, props
    with props.held_looks():
        n = _scheme_looks(scene, s, sch)
        # The complete pass below includes face groups and merged parts. Consume just this
        # scheme's pending assignments, leaving any outer held_looks batch untouched.
        changed = props._HELD[-1].pop(scene.name, None)
    refresh_group_materials(scene)
    if changed:
        try:
            machining.cut_look_changed(scene)
        except Exception as exc:
            print("Fresing Render: cut faces' look not updated:", exc)
    return n


def _scheme_looks(scene, s, sch) -> int:
    n = 0
    for look in sch.looks:
        g = s.groups.get(look.group)
        if g is None:
            continue
        g.material = look.material
        g.color = look.color
        if look.key != g.mat_key:                       # task 0273: back to the entry
            g.mat_key = look.key
        if look.key.startswith("own:"):                 # … with its wear, rust and finish (a scheme keeps only
            from . import material_picker               # material and colour itself)
            e = material_picker.find(scene, look.key)
            if e is not None and e.ok and not e.is_blend:
                material_picker.apply(bpy.context, g, e)
                g.color = look.color
            elif e is None:
                g.mat_key = ""
        n += 1
    return n


# ---------------------------------------------------------------------------
# structure
# ---------------------------------------------------------------------------


class Tree:
    """Parent -> children map built in one pass.

    ``Object.children`` scans every object in the file on each call, so walking a
    5,000-part assembly with it is quadratic. Build one Tree per operation instead.
    """

    def __init__(self, scene=None):
        for _piece in self.grow(scene or bpy.context.scene):
            pass

    def grow(self, scene, every: int = 2000):
        """The one pass; yields after every ``every`` objects so an idle timer can do it in pieces (``hover.warm``, task
        0875b). Whoever drives it checks that nothing changed in between."""
        self.kids: dict[str, list] = {}
        for i, ob in enumerate(scene.objects):
            if i and not i % every:
                yield i
            kind = ob.get(build.PROP_KIND)
            if kind in build.JOINT_KINDS or kind in ("decal", "cnc", "spool", "weld", "weld_heat", "screen"):
                continue                       # joints, decals (0024), screens (0579b1), the CNC set-up's objects (0026), spools' (0080), welds (0319)
            p = build.logical_parent(ob)
            if p is not None:
                self.kids.setdefault(p.name, []).append(ob)

    def children(self, ob):
        return self.kids.get(ob.name, [])

    def descendants(self, ob):
        out = []
        stack = list(self.children(ob))
        while stack:
            c = stack.pop()
            out.append(c)
            stack.extend(self.children(c))
        return out

    def members(self, ob) -> list:
        """``ob`` and everything under it, kept per node while this Tree is kept (task 0553d: a click on a big level
        walked the node's whole sub-tree every time – 0.27 s for the 100k ship's top). Built the first time a node is
        asked: a big child's own list is kept too (a click on it later costs nothing), a small one is walked. The list
        is shared: never change it."""
        memo = self.__dict__.setdefault("_members", {})
        got = memo.get(ob.name)
        if got is not None:
            return got
        out = [ob]
        for c in self.children(ob):
            out.extend(self.members(c) if len(self.children(c)) > 64 else [c] + self.descendants(c))
        memo[ob.name] = out
        return out


_TREE = {"key": None, "tree": None, "gen": 0}
SORT_GEN = [0]      # task 0476b: + 1 at every sorting (apply_rules) – part_rows' group index follows it


def drop_tree_cache() -> None:
    """The structure may have changed (undo, load, a re-parent, a model update): the kept Tree is built again."""
    _TREE["gen"] += 1
    _TREE["key"] = None
    _TREE["tree"] = None


def tree_kept() -> bool:
    """A Tree is kept now (``drop_tree_cache`` would drop something)."""
    return _TREE["tree"] is not None


def cached_tree(scene=None, trust: bool = False) -> Tree:
    """A Tree reused while the model is unchanged (a click's selection handler, task 0210). It is dropped
    (``drop_tree_cache``) at every re-parent, new or removed object, rename, undo / redo / load (handlers.py), and kept
    through moves (task 0488a: a joint dragged) and selection changes (task 0556: a click on a row or a part). The key
    is the scene and its object count – a script that adds or removes objects and asks before any scene update; when
    unsure the Tree is built again. (0482's open point: the count costs ~13 ms at 100,000 objects;
    ``len(bpy.data.objects)`` ~8 ms and ``len(view_layer.objects)`` ~3 ms are cheaper but miss an object linked into or
    unlinked from the scene, or one in an excluded collection: kept.) ``trust=True`` (task 0711: the 3D view's
    header, drawn at every selection and undo): the kept Tree without the count – the handlers have dropped it at
    every change that matters; else it is built as always."""
    scene = scene or bpy.context.scene
    if trust and _TREE["tree"] is not None and _TREE["key"] is not None and _TREE["key"][0] == scene.name:
        return _TREE["tree"]       # task 0711 (0668 D 4): the header's redraw – the handlers drop it at every change
    key = (scene.name, len(scene.objects))
    if _TREE["key"] == key and _TREE["tree"] is not None:
        return _TREE["tree"]
    tree = Tree(scene)
    _TREE["key"], _TREE["tree"] = key, tree
    return tree


def keep_tree(scene, tree: Tree) -> None:
    """A Tree made in idle time for the model as it is now (``hover.warm``): the next ``cached_tree`` takes it."""
    _TREE["key"], _TREE["tree"] = (scene.name, len(scene.objects)), tree


def descendants(ob, tree: Tree | None = None):
    return (tree or Tree()).descendants(ob)


def part_count(ob, tree: Tree | None = None) -> int:
    return sum(1 for d in descendants(ob, tree) if d.get(build.PROP_KIND) == "part")


def top_level(root, tree: Tree | None = None):
    """Skip single-child chains (e.g. a wrapper assembly around the whole machine)."""
    tree = tree or Tree()
    top = root
    while True:
        assembly = None
        for child in tree.children(top):
            kind = child.get(build.PROP_KIND)
            if kind == "part":
                return top
            if kind == "assembly":
                if assembly is not None:
                    return top
                assembly = child
        if assembly is None:
            return top
        top = assembly


def root_of(ob):
    while True:
        p = build.logical_parent(ob)
        if p is None:
            return ob
        ob = p


def chain_of(ob, tree: Tree | None = None) -> list:
    """The CAD chain of ``ob`` as a click sees it (task 0553a): ``[top, level 1, level 2, …, ob]`` – ``top`` is the
    model's top level (``top_level``: the single-child wrappers above it left out). A part right under the top gives
    ``[top, ob]``; an object with no CAD parent (or one of the wrappers above the top) ``[ob]``. One walk up the CAD
    parents; ``tree`` (``cached_tree``, kept over clicks – task 0556) only for the top level's check."""
    up = []
    node = ob
    while node is not None:
        up.append(node)
        node = build.logical_parent(node)
    top = top_level(up[-1], tree or cached_tree())
    out = []
    for node in up:
        out.append(node)
        if node == top:
            break
    else:
        return [ob]                      # ob is above the top (a wrapper): no level under it
    out.reverse()
    return out


def node_at(ob, level=1, tree: Tree | None = None):
    """What a click on ``ob`` picks at ``level`` (``core/pick.py``: "part", "sub", 1, 2, 3 …, "top"): an object of its
    chain. Deeper than the chain = ``ob``; a model with one level = its top."""
    from ..core import pick as core_pick
    chain = chain_of(ob, tree)
    return chain[core_pick.depth_of(level, len(chain))]


def pick_level(scene=None):
    """The level the user picks with (task 0553b): the row in the 3D view's header, ``prefs.pick_level`` – kept per
    user over a restart. Level 1 without preferences (a background Blender, a module test)."""
    from ..core import pick as core_pick
    from . import prefs
    p = prefs.get()
    return core_pick.level_of_id(p.pick_level) if p is not None else 1


PICKED = {"part": "", "node": ""}   # the app's last click (blender/pick.py): the part and what it picked (task 0553a)


def picked_node(ob):
    """What the app's last click picked on part ``ob`` (a click again goes deeper than the user's level), while that
    selection still stands – the part active and selected and the node selected; else None."""
    if ob is None or PICKED["part"] != ob.name:
        return None
    node = bpy.data.objects.get(PICKED["node"])
    try:
        vl = bpy.context.view_layer
        if node is None or vl is None or vl.objects.active != ob or not ob.select_get() or not node.select_get():
            return None
    except (AttributeError, ReferenceError, RuntimeError):
        return None
    return node


def pick_target(scene, ob, tree: Tree | None = None, level=None):
    """What a left click on ``ob`` selects (the one rule every caller asks, task 0553a): for a part the object at the
    user's level of its chain (``pick_level``) – or, while it stands, what the app's last click on it picked (a click
    again went deeper) –, anything else (a sub-assembly picked in the list) itself."""
    if ob is None or ob.get(build.PROP_KIND) != "part":
        return ob
    if level is None:
        got = picked_node(ob)
        if got is not None:
            return got
    return node_at(ob, pick_level(scene) if level is None else level, tree or cached_tree(scene))


def subassembly_for_pick(ob, tree: Tree | None = None, level=1):
    """The subassembly a click on part ``ob`` selects at ``level`` (default level 1, the child of the top level –
    'Inventor-like component priority', what a click picked before task 0553a)."""
    return node_at(ob, level, tree)


def rebuild_tree(scene, new_roots=None) -> None:
    """Rebuild the structure list (2 Structure): see tree.py (``new_roots``: only these models are new)."""
    from . import tree as tree_mod
    tree_mod.rebuild(scene, new_roots)


_BOXES: dict = {}   # task 0686: scene name -> {"roots": {root name: box entry}, "loose": entry, "wrote": (min, max)}
BOUNDS_STATS: list = []   # the last bounds passes: {"whole": bool, "measured": n parts, "roots": n measured} (tests)


def subtree(root, maps=None) -> list:
    """Task 0686: ``root`` and every object below it in Blender's parent tree (parts, sub-assemblies, joint and
    cylinder empties, cable objects parented there) – one model's objects, from one walk of the file (``maps``: a
    ``tree_maps.Maps`` you already have; make a new one after objects were made, removed or parented)."""
    from . import tree_maps
    maps = maps or tree_maps.Maps()
    return [root] + maps.children_recursive(root)


def _box_entry(parts, root=None) -> dict:
    """The kept box of some parts: (non-scenery, scenery) boxes of the shown ones and of all, the root's place."""
    shown = [ob for ob in parts if ob.visible_get()]

    def two(objs):
        rest = [o for o in objs if not o.get(build.PROP_SCENERY)]
        scen = [o for o in objs if o.get(build.PROP_SCENERY)]
        return (build.world_bounds(rest) if rest else None, build.world_bounds(scen) if scen else None)
    M = tuple(v for row in root.matrix_world for v in row) if root is not None else None
    return {"shown": two(shown), "all": two(parts), "M": M, "n": len(parts)}


def _union(entries) -> tuple:
    """(min, max) as ``world_bounds(shown parts or all parts)`` gives it, from kept entries; None when no part."""
    for which in ("shown", "all"):
        for k in (0, 1):                            # scenery only when nothing else
            boxes = [e[which][k] for e in entries if e is not None and e[which][k] is not None]
            if boxes:
                return np.min([b[0] for b in boxes], axis=0), np.max([b[1] for b in boxes], axis=0)
    return None


def _moved(root, entry) -> bool:
    M = entry.get("M")
    if M is None:
        return True
    now = [v for row in root.matrix_world for v in row]
    return any(abs(a - b) > 1e-6 * (1.0 + abs(b)) for a, b in zip(now, M))


def update_bounds(scene, roots=None):
    """Recompute and cache the size of the visible model (used by the floor).

    ``roots`` (task 0686): the model roots whose parts changed (added, moved, changed; a removed model is simply no
    longer there). Every pass keeps each measured model's box (in memory); with ``roots`` only those models' parts are
    measured again – and any model whose root moved since or that is new –, the others' kept boxes are used. Right
    after a load nothing is kept: the cached size then stands for every model not given (a model added to it is
    exact; a removed or changed one that was only in it sends the whole pass); so too when the cached size was written
    by someone else (an undo, a render's put-back: the kept boxes are dropped). A whole pass when it is not valid."""
    s = scene.fresing
    try:
        bpy.context.view_layer.update()      # world matrices of freshly placed parts
    except Exception:
        pass
    from . import tree_maps
    maps = tree_maps.Maps()
    current = build.model_roots(scene)
    names = {r.name for r in current}
    want = set()
    for r in roots or ():
        try:
            want.add(r.name)
        except ReferenceError:                # (removed meanwhile)
            pass
    kept = _BOXES.get(scene.name)
    if kept is not None and kept["wrote"] != (tuple(s.bounds_min), tuple(s.bounds_max)):
        kept = None
    if roots is not None and kept is None and s.bounds_valid:
        # nothing kept (a project just opened): the cached size stands for the models not given
        lo, hi = np.array(s.bounds_min, dtype=float), np.array(s.bounds_max, dtype=float)
        kept = {"roots": {}, "loose": None, "rest": {"shown": ((lo, hi), None), "all": ((lo, hi), None)},
                "rest_roots": names - want, "wrote": None}
    rest_roots = set(kept.get("rest_roots", ())) if kept is not None else set()
    valid = (roots is not None and kept is not None and s.bounds_valid
             and not (rest_roots & want) and rest_roots <= names)
    measured = 0
    entries = {}
    if valid:
        for r in current:
            if r.name in rest_roots:
                continue
            e = kept["roots"].get(r.name)
            if r.name in want or e is None or _moved(r, e):
                parts = [o for o in maps.children_recursive(r) if o.get(build.PROP_KIND) == "part" and o.type == "MESH"]
                e = _box_entry(parts, r)
                measured += len(parts)
            entries[r.name] = e
        loose = kept["loose"]
        rest = kept.get("rest")
        BOUNDS_STATS.append({"whole": False, "measured": measured, "roots": len(want)})
    else:
        rest, rest_roots = None, set()
        inside = set()
        for r in current:
            objs = maps.children_recursive(r)
            parts = [o for o in objs if o.get(build.PROP_KIND) == "part" and o.type == "MESH"]
            inside.update(o.name for o in parts)
            entries[r.name] = _box_entry(parts, r)
            measured += len(parts)
        others = [ob for ob in build.iter_parts(scene) if ob.name not in inside]
        loose = _box_entry(others) if others else None
        measured += len(others)
        BOUNDS_STATS.append({"whole": True, "measured": measured, "roots": len(current)})
    del BOUNDS_STATS[:-20]
    from . import maker_far
    far = maker_far.door_box(scene)          # task 0820c: the workshop's doors count, also where they are only drawn
    got = _union(list(entries.values()) + [loose, rest] + ([{"shown": (far, None), "all": (far, None)}] if far else []))
    if got is None:
        mn, mx = np.zeros(3), np.ones(3)
    else:
        mn, mx = got
        from . import pattern                 # task 0798: a pattern's light copies are part of what is shown
        for lo, hi in pattern.light_boxes(scene) if pattern.has_light(scene) else ():
            mn, mx = np.minimum(mn, lo), np.maximum(mx, hi)
    s.bounds_min, s.bounds_max = mn.tolist(), mx.tolist()
    s.bounds_valid = got is not None
    _BOXES[scene.name] = {"roots": entries, "loose": loose, "rest": rest, "rest_roots": rest_roots,
                          "wrote": (tuple(s.bounds_min), tuple(s.bounds_max))}
    return mn, mx


def forget_bounds() -> None:
    """Task 0686: drop the kept boxes of every model (a load, an undo: they may not match the file any more)."""
    _BOXES.clear()
    from . import camera_moves
    camera_moves.forget()                     # task 0854b: what a ready-made camera move was measured with


def cached_bounds(scene):
    import numpy as np
    s = scene.fresing
    if not s.bounds_valid:
        return update_bounds(scene)
    return np.array(s.bounds_min), np.array(s.bounds_max)


def set_locked(ob, locked: bool, tree: Tree | None = None) -> None:
    ob[build.PROP_LOCKED] = locked
    for target in [ob] + descendants(ob, tree):
        if target is not ob and target.get(build.PROP_KIND) == "assembly":
            continue  # children keep their own lock state
        target.lock_location = (locked,) * 3
        target.lock_rotation = (locked,) * 3
        target.lock_scale = (True,) * 3


def lock_all(scene, objs=None) -> None:
    """Lock every model part and sub-assembly in place. ``objs`` (task 0686): only these objects."""
    for ob in (scene.objects if objs is None else [o for o in objs if o is not None]):
        if ob.get(build.PROP_KIND) in ("assembly", "part"):
            ob.lock_location = (True,) * 3
            ob.lock_rotation = (True,) * 3
            ob.lock_scale = (True,) * 3
            if ob.get(build.PROP_KIND) == "assembly":
                ob[build.PROP_LOCKED] = True


def set_visible_flags(ob, hidden: bool) -> None:
    """Hide/show in the view and the render. ``hide_set`` is slow on big scenes: only call it on a change.

    Task 0381a: a part the app hides is also "disabled in viewports" (``hide_viewport``) – Blender then leaves it out of
    every scene update (11,500 objects with half hidden: 19.4 ms per update with the eye, 8.4 ms disabled). The eye is
    kept in step for the Outliner. A disabled object's ``matrix_world`` is NOT updated when what carries it moves: read
    hidden parts' places with ``world(ob)`` or inside ``awake(scene)``.

    For ONE object: more than one goes through ``set_visible_flags_many`` (task 0811)."""
    try:
        if ob.hide_get() != hidden:
            ob.hide_set(hidden)
    except RuntimeError:
        pass
    if ob.hide_render != hidden:
        ob.hide_render = hidden
    if ob.hide_viewport != hidden and not _anim_keyed(ob):
        ob.hide_viewport = hidden
        for c in _driven_children(ob):     # decals hide with their part by drivers that read it: a part that leaves
            c.update_tag()                 # the scene update no longer runs them by itself


_driven = None                             # {parent name: [names of its children with drivers]}


# ---------------------------------------------------------------------------
# many parts in one go (task 0811)
# ---------------------------------------------------------------------------
#
# Every ``hide_set``, ``hide_render =`` and ``hide_viewport =`` makes Blender go over ALL objects of the scene again (2-9
# ms each at 25,000 objects): hiding a block of 11,058 parts took two minutes. In one go: the switches are written with
# ``foreach_set`` (Blender looks at the scene once, after the last one) and the eye by Blender's own Hide on a selection.

EYES_FEW = 100          # up to this many eyes one by one (1-8 ms each at 25,000 objects; in one go ~0.4 s however many)
FLAGS_FEW = 8           # the same for the other switches


def _nudge(ob) -> None:
    """What a normal write of a switch tells Blender (go over the scene, its relations and the view), once."""
    ob.hide_viewport = ob.hide_viewport


def _write_switches(rows: dict, view_layer=None) -> int:
    """Write ``hide_viewport`` / ``hide_render`` / ``hide_select`` of many objects in one go. ``rows``: switch -> [(object,
    value)]; only what differs is written. Returns how many objects changed. ``view_layer`` (task 0875b): silently –
    everything is written, and that layer works out from it what is seen and clickable, but Blender does not put its order
    of work together again (``hide_later`` does, when the mouse rests)."""
    import numpy as np
    rows = {k: [(o, bool(v)) for o, v in r if getattr(o, k) != bool(v)] for k, r in rows.items()}
    changed = {o.as_pointer(): o for r in rows.values() for o, _v in r}
    if not changed:
        return 0
    if len(changed) <= FLAGS_FEW and view_layer is None:
        for k, r in rows.items():
            for o, v in r:
                setattr(o, k, v)
        return len(changed)
    objs = bpy.data.objects
    at = {o.as_pointer(): i for i, o in enumerate(objs)}
    for k, r in rows.items():
        if r:
            vals = np.empty(len(objs), dtype=bool)
            objs.foreach_get(k, vals)
            for o, v in r:
                vals[at[o.as_pointer()]] = v
            objs.foreach_set(k, vals)
    for o in changed.values():
        o.pass_index = o.pass_index         # its evaluated copy is made again (drivers read it), nothing else
    if view_layer is None:
        _nudge(o)
        return len(changed)
    for o in changed.values():
        try:
            o.hide_set(o.hide_get(view_layer=view_layer), view_layer=view_layer)
            break
        except RuntimeError:                # not in this view layer
            pass
    return len(changed)


def _view3d_context(vl) -> dict | None:
    """A 3D view for Blender's Hide (its operators want one), whichever window has it. None: no window shows ``vl``. (One
    that shows another scene will not do: while a crane is put down the app works in a scene of its own, and Blender's
    operator crashed in such a mix of a window and another scene.)"""
    wm = bpy.context.window_manager
    wins = list(wm.windows) if wm is not None else []
    here = bpy.context.window
    for win in ([here] if here is not None else []) + wins:
        if win.scene != vl.id_data or win.view_layer != vl:
            continue
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                region = next((r for r in area.regions if r.type == "WINDOW"), None)
                if region is not None:
                    return {"window": win, "screen": win.screen, "area": area, "region": region,
                            "scene": vl.id_data, "view_layer": vl}
    return None


def _in_view(vl):
    """The objects a selection can reach in ``vl``: in a collection that is shown and can be clicked (pointers), or None
    for all of them."""
    out, bad = set(), False
    todo = [(vl.layer_collection, True)]
    while todo:
        lc, ok = todo.pop()
        if lc.exclude:
            continue
        ok = ok and not (lc.hide_viewport or lc.collection.hide_viewport or lc.collection.hide_select)
        bad = bad or not ok
        todo += [(c, ok) for c in lc.children]
    if not bad:
        return None
    todo = [vl.layer_collection]
    while todo:
        lc = todo.pop()
        if not (lc.exclude or lc.hide_viewport or lc.collection.hide_viewport or lc.collection.hide_select):
            out.update(o.as_pointer() for o in lc.collection.objects)
            todo += lc.children
    return out


def _one_eye(ob, hidden: bool, vl) -> None:
    try:
        if ob.hide_get(view_layer=vl) != hidden:
            ob.hide_set(hidden, view_layer=vl)
    except RuntimeError:                               # not in this view layer
        pass


def _eyes_in_one_go(vl, show: list, hide: list) -> None:
    """Blender's own Show hidden / Hide selected. Show hidden opens EVERY eye, so those that stay shut are shut again
    with ``hide``. What Hide selected cannot reach (disabled, not clickable) is made reachable for the moment."""
    from .handlers import pause_live
    ctx = _view3d_context(vl)
    if ctx is None or bpy.context.mode != "OBJECT":
        return
    if show:
        opened = {o.as_pointer() for o in show}
        shut = hide + [o for o in vl.objects if o.as_pointer() not in opened and o.hide_get(view_layer=vl)]
        reach = _in_view(vl)
        if (len(show) <= 4 * EYES_FEW and any(o.hide_viewport for o in shut)      # enabling those for the moment: ~2 s
                or reach is not None and sum(o.as_pointer() not in reach for o in shut) >= len(show)):   # to shut by hand
            show = []                                  # opening one by one is quicker: set_eyes does it
        else:
            hide = shut
    if not show and len(hide) <= EYES_FEW:
        return
    vl.update()                                        # what is waiting reaches the live handlers before they pause
    selected, active = list(vl.objects.selected), vl.objects.active
    was = {k: [(o, True) for o in hide if getattr(o, k)] for k in ("hide_viewport", "hide_select")}
    with pause_live():                                 # these updates are half-way states: no live handler acts on them
        try:
            _write_switches({k: [(o, False) for o, _v in r] for k, r in was.items()}, vl)      # (silently, task 0875b:
            with bpy.context.temp_override(**ctx):
                if show:
                    bpy.ops.object.hide_view_clear(select=False)
                if hide:
                    want = {o.as_pointer() for o in hide}      # only what differs: Hide selected needs none, and a
                    for o in selected:                         # changed selection costs an update of the scene (0875b)
                        if o.as_pointer() not in want:
                            o.select_set(False, view_layer=vl)
                    for o in hide:
                        if not o.select_get(view_layer=vl):
                            o.select_set(True, view_layer=vl)
                    bpy.ops.object.hide_view_set(unselected=False)
        except RuntimeError as exc:                    # Blender would not (a render, a drawing): one by one below
            print("Fresing Render: hiding in one go was refused, part by part instead:", exc)
        finally:
            for o in hide:
                if o.select_get(view_layer=vl):
                    o.select_set(False, view_layer=vl)
            _write_switches(was, vl)                   # back as it was: Blender's order of work is still the right one)
            for o in selected:
                if not o.select_get(view_layer=vl):
                    o.select_set(True, view_layer=vl)  # (a hidden one stays unselected, as Blender does it)
            if vl.objects.active != active:
                vl.objects.active = active
    if show:
        for o in hide:                                 # usually none: a hidden or unclickable collection's
            _one_eye(o, True, vl)


def set_eyes(objs, hidden, view_layer=None) -> int:
    """The eye in the Outliner (``hide_set``) of many objects in one go; ``hidden`` for all of them, or one each. The
    selection and the active object stay. Returns how many eyes changed. (Task 0811)"""
    vl = view_layer if view_layer is not None else bpy.context.view_layer
    objs = list(objs)
    todo = {}
    for ob, h in zip(objs, [hidden] * len(objs) if isinstance(hidden, bool) else hidden):
        try:
            if ob.hide_get(view_layer=vl) != bool(h):
                todo[ob.as_pointer()] = (ob, bool(h))
        except RuntimeError:                           # not in this view layer
            pass
    if len(todo) > EYES_FEW:
        _eyes_in_one_go(vl, [o for o, h in todo.values() if not h], [o for o, h in todo.values() if h])
        ob = next(iter(todo.values()))[0]
        ob.hide_set(ob.hide_get(view_layer=vl), view_layer=vl)     # the next update says "an eye changed", as always
    for ob, h in todo.values():
        _one_eye(ob, h, vl)
    return len(todo)


def set_visible_flags_many(objs, hidden, select=None) -> None:
    """``set_visible_flags`` for many objects in one go, with the same result for each (tests/test_hide_in_one_go.py
    compares them): the eye, the render and "disabled in viewports", parts keyed by a Build left to their keys, decals told.
    ``hidden``: for all of them, or one value each. ``select`` (exclude): also makes them unclickable (True) / clickable."""
    objs = list(objs)
    each = [bool(hidden)] * len(objs) if isinstance(hidden, (bool, int)) else [bool(h) for h in hidden]
    from . import hide_later                            # task 0875b: in a window the slow half waits for a quiet moment
    vl = bpy.context.view_layer
    set_eyes(objs, each)
    view = [(o, h) for o, h in zip(objs, each) if o.hide_viewport != h and not _anim_keyed(o)]
    rows = {"hide_render": list(zip(objs, each)), "hide_viewport": view}
    if select is not None:
        rows["hide_select"] = [(o, select) for o in objs]
    off, on = [o for o, h in view if h], [o for o, h in view if not h]
    stickers = [c for o, h in zip(objs, each) if o.hide_render != h or o.hide_viewport != h for c in _driven_children(o)]
    quick = hide_later.silent(vl, off, on)
    if quick:
        _write_switches(rows, vl)
        hide_later.written(vl, off, on, stickers)
    else:
        _write_switches(rows)
    for c in stickers:
        c.update_tag()
    if quick and on:                                    # Blender takes them in now: with a joint moved in the same update it
        vl.update()                                     # would leave out what carries them, and they stood at the old place
    if len(view) > EYES_FEW and not bpy.app.background:
        from . import hover
        hover.warm()                                    # the boxes and the part tree of the next click, in idle time


def _driven_children(ob) -> list:
    """The children of ``ob`` that have drivers (decals), from one map of the file kept until the next scene update,
    undo or load (``drop_driven``). ``ob.children`` searches every object of
    the file (~2.5 ms a call on 11,000 objects): asked for every hidden part, hiding the stress model's 4,876 bolts
    took ~16 s (task 0415 V2). The map is ~10 ms once per Hide; names are checked against the parent again. Code that
    gives a child a driver calls ``drop_driven`` (``decals._add_hide_driver``): counting the objects to notice a new
    one costs 0.4 ms a call by itself."""
    global _driven
    objs = bpy.data.objects
    if _driven is None:
        m = {}
        for o in objs:
            p = o.parent
            if p is not None:
                ad = o.animation_data
                if ad is not None and len(ad.drivers):
                    m.setdefault(p.name, []).append(o.name)
                    w = o.get("fr_hide_with")          # task 0868b: a made chain hides with its first wheel
                    if w is not None and w != p:
                        m.setdefault(w.name, []).append(o.name)
        _driven = m
    out = []
    for name in _driven.get(ob.name, ()):
        c = objs.get(name)
        if c is not None and (c.parent == ob or c.get("fr_hide_with") == ob):
            out.append(c)
    return out


def drop_driven() -> None:
    """Forget the map of ``_driven_children`` (a scene update, undo or load may have changed parents or drivers)."""
    global _driven
    _driven = None


def _anim_keyed(ob) -> bool:
    """True while a built animation keys this object's visibility (its keys own ``hide_viewport`` then)."""
    return bool(ob.get("fr_anim_hide"))


def app_disabled(ob) -> bool:
    """True for an object the app disabled in viewports (its Hide, "left out", excluded): disabled, not rendered
    either. A part the user hid by hand in Blender has only its eye closed."""
    return bool(ob.hide_viewport and ob.hide_render and ob.get(build.PROP_KIND) in build.MODEL_KINDS
                and not _anim_keyed(ob))


def world(ob) -> Matrix:
    """``ob``'s world matrix as Blender would work it out now, also for a part disabled in viewports (whose
    ``matrix_world`` is stale once what carries it moved): from the nearest evaluated parent down. Of the constraints on a
    disabled object only the ones on a model's top count: what it is fixed to (a library part, task 0859a), or the
    vessel and lift it rides on."""
    chain = []
    x = ob
    while x is not None and x.hide_viewport and not _anim_keyed(x):
        chain.append(x)
        x = x.parent
    if not chain:
        return ob.matrix_world.copy()
    if x is not None:
        M = x.matrix_world.copy()
    elif len(chain[-1].constraints):
        from . import vessel_motion
        on = build.held_on(chain[-1])
        M = vessel_motion.moved(chain[-1]) if on is None else world(on) @ chain[-1].constraints[build.HOLD].inverse_matrix
    else:
        M = Matrix.Identity(4)
    for y in reversed(chain):
        M = M @ y.matrix_parent_inverse @ y.matrix_basis
    return M


class awake:
    """``with logic.awake(scene):`` – every object the app disabled in viewports takes part in scene updates for a
    moment (its eye stays shut, nothing is drawn differently), so reads of ``matrix_world`` / evaluated meshes over
    many objects or frames are right (clash check, model update, web 3D, welds, lifting …). Put back on the way out;
    nested uses wake them once."""
    _depth: dict = {}

    def __init__(self, scene=None, objs=None):
        self.scene = scene if scene is not None else bpy.context.scene
        self.objs = objs
        self.woken = []

    def __enter__(self):
        key = self.scene.name
        depth = awake._depth.get(key, 0)
        awake._depth[key] = depth + 1
        if depth:
            return self
        pool = self.objs if self.objs is not None else self.scene.objects
        self.woken = [ob for ob in pool if app_disabled(ob)]
        _write_switches({"hide_viewport": [(ob, False) for ob in self.woken]})      # in one go (task 0811)
        if self.woken:
            bpy.context.view_layer.update()
        return self

    def __exit__(self, *exc):
        key = self.scene.name
        awake._depth[key] = max(0, awake._depth.get(key, 1) - 1)
        if awake._depth[key]:
            return False
        back = []
        for ob in self.woken:
            try:
                if ob.hide_render and not ob.hide_viewport:      # still hidden by the app (not shown meanwhile)
                    back.append((ob, True))
            except ReferenceError:                               # deleted inside the block
                pass
        _write_switches({"hide_viewport": back})
        self.woken = []
        return False


def reads_hidden(fn):
    """A function that reads places of parts that may be hidden (welds, the sea's model box …) runs inside
    ``awake`` (task 0381a)."""
    import functools

    @functools.wraps(fn)
    def run(*args, **kw):
        scene = args[0] if args and isinstance(args[0], bpy.types.Scene) else None
        with awake(scene):
            return fn(*args, **kw)
    return run


def sync_disabled(scene) -> int:
    """Projects saved before task 0381a hid parts with the eye only: every part the app hid (eye shut and not
    rendered) is disabled in viewports too. Returns how many changed."""
    todo = []
    for ob in scene.objects:
        if ob.get(build.PROP_KIND) not in build.MODEL_KINDS or ob.hide_viewport or not ob.hide_render \
                or _anim_keyed(ob):
            continue
        try:
            if not ob.hide_get():
                continue
        except RuntimeError:
            continue
        todo.append((ob, True))
    _write_switches({"hide_viewport": todo})
    return len(todo)


def set_hidden(ob, hidden: bool, tree: Tree | None = None) -> None:
    set_hidden_many([ob], hidden, tree)


def set_hidden_many(objs, hidden: bool, tree: Tree | None = None) -> None:
    """Hide or show parts and sub-assemblies with everything in them, in one go (task 0811)."""
    objs = list(objs)
    targets = {}
    for ob in objs:
        for t in [ob] + descendants(ob, tree):
            if hidden or not t.get(build.PROP_EXCLUDED):
                targets[t.as_pointer()] = t
    set_visible_flags_many(targets.values(), hidden)
    for ob in objs:
        ob["fr_hidden"] = hidden


def show_every(scene) -> None:
    """Show all: every hidden model part shows again; what Clean-up removed stays out."""
    obs = [o for o in scene.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS and not o.get(build.PROP_EXCLUDED)]
    set_visible_flags_many(obs, False)
    for o in obs:
        if o.get("fr_hidden"):
            o["fr_hidden"] = False


def is_hidden(ob) -> bool:
    return bool(ob.get("fr_hidden", False))


EXCLUDE_GEN = [0]   # task 0786: + 1 at every Remove / Restore – Clean-up's header count follows it


def exclude(objs, excluded: bool = True) -> int:
    EXCLUDE_GEN[0] += 1
    tree = Tree()
    seen = {}
    for ob in objs:
        for t in [ob] + tree.descendants(ob):
            if t.get(build.PROP_KIND) in ("part", "assembly") and t.name not in seen:
                seen[t.name] = t
                t[build.PROP_EXCLUDED] = excluded
    set_visible_flags_many(seen.values(), excluded, select=excluded)
    return len(seen)


def restore_excluded(scene) -> int:
    # (a CAD part whose beads became welds stays out: 3 Looks > Welds > Back to the CAD part shows it, task 0323)
    objs = [ob for ob in scene.objects if ob.get(build.PROP_EXCLUDED) and not ob.get("fr_weld_source")
            and not ob.get("fr_weld_off")]   # task 0340: weld bodies of a model imported with Welds off stay out
    for ob in objs:
        ob[build.PROP_EXCLUDED] = False
    set_visible_flags_many(objs, False, select=False)
    EXCLUDE_GEN[0] += 1
    return len(objs)


def small_parts(scene, max_mm: float):
    limit = max_mm / 1000.0
    out = []
    for ob in build.iter_parts(scene):
        dims = ob.dimensions
        if max(dims) <= limit:
            out.append(ob)
    return out


def set_up_axis(root, axis: str) -> None:
    """Rotate the model root so the CAD 'up' axis points up in Blender."""
    if axis == "Y":
        root.matrix_basis = Matrix.Rotation(math.radians(90), 4, "X") @ root.matrix_basis
    build.set_mat(root, build.PROP_REST_BASIS, root.matrix_basis)   # turning the model is not a "free move"


def up_axis_of(root) -> str:
    """'Y' when the model lies as an import with Y up put it (its CAD Y axis points up), else 'Z' (task 0289)."""
    M = build.rest_basis(root).to_3x3()
    y = M @ Vector((0.0, 1.0, 0.0))
    return "Y" if y.z > 0.9 * max(y.length, 1e-12) else "Z"


def _free_cameras(scene, roots) -> list:
    """The project's cameras that do not ride on a model (no parent under a model root), not the animation camera."""
    out = []
    for ob in scene.objects:
        if ob.type != "CAMERA" or ob.get("fr_anim_camera"):
            continue
        p, riding = ob.parent, False
        while p is not None:
            if p in roots:
                riding = True
                break
            p = p.parent
        if not riding:
            out.append(ob)
    return out


def change_up_axis(scene, root, axis: str) -> bool:
    """Turn a model after its import as the import's Up axis would have (task 0289): the root turns 90° about X round
    its own origin – everything under it (joints, cylinders, cuts, cameras and labels riding on parts) turns with it;
    poses and saved scenes keep working, they store joint values and moves relative to the parts. When the project
    holds only this model, its free cameras turn with it too, so saved views keep looking at it. A built animation is
    taken off (the caller says "Build again"). Returns False when the model already has that axis."""
    axis = "Y" if str(axis).upper() == "Y" else "Z"
    if up_axis_of(root) == axis:
        return False
    from . import animation
    animation.clear_keys(scene)
    turn = Matrix.Rotation(math.radians(90 if axis == "Y" else -90), 4, "X")
    loc = root.matrix_basis.translation.copy()
    about = Matrix.Translation(loc) @ turn @ Matrix.Translation(-loc)
    rest = build.rest_basis(root)
    root.matrix_basis = about @ root.matrix_basis
    build.set_mat(root, build.PROP_REST_BASIS, about @ rest)
    root["fr_up_axis"] = axis
    roots = build.model_roots(scene)
    if len(roots) == 1:
        world_about = (root.parent.matrix_world @ root.matrix_parent_inverse if root.parent else Matrix.Identity(4))
        world_about = world_about @ about @ world_about.inverted()
        for cam in _free_cameras(scene, set(roots)):
            cam.matrix_world = world_about @ cam.matrix_world
    bpy.context.view_layer.update()
    update_bounds(scene)
    return True
