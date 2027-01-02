"""The structure list in 2 Structure: an explorer-like tree of subassemblies and parts.

* every assembly row opens and closes on its own (its open state is kept on the object);
* identical parts side by side are one row ("x 24"); identical subassemblies are told
  apart by their occurrence number (":2");
* a click on a row selects that subassembly/part in the view; a click in the view opens
  the tree down to what was clicked;
* "Show only" hides everything else until "Show all".
"""

from __future__ import annotations

import bpy

from . import build, logic

OPEN = "fr_tree_open"           # object property: this assembly row is open
ISO_HIDDEN = "fr_iso_hidden"    # object property: hidden by "Show only"

_STATE = {"from_view": False}   # the list index is being moved by a click in the view
_INDEX: dict = {}               # scene name -> (row key, {object name: row})
_COLUMNS: dict = {}             # last Structure list only, no references to Blender rows
_REVISION = [0]                 # a rebuild can replace rows without changing their number


# ---------------------------------------------------------------------------
# building the list
# ---------------------------------------------------------------------------


def _labelled(children: list) -> list:
    """(object, label) per child; identical names get their occurrence number."""
    names: dict[str, int] = {}
    for c in children:
        n = c.get(build.PROP_NAME, c.name)
        names[n] = names.get(n, 0) + 1
    seen: dict[str, int] = {}
    out = []
    for c in children:
        n = c.get(build.PROP_NAME, c.name)
        label = n
        if names[n] > 1:
            seen[n] = seen.get(n, 0) + 1
            inst = c.get(build.PROP_INSTANCE, "") or ""
            # Inventor's own occurrence name ("LEAK.TEST.MC.ASM:2") when the file has it
            label = inst if inst.startswith(n + ":") else f"{n} :{seen[n]}"
        out.append((c, label))
    return out


def _row_roots(s) -> list:
    """The objects of the list's top rows (depth 0), in order."""
    import numpy as np
    n = len(s.tree)
    if not n:
        return []
    depth = np.empty(n, dtype=np.int32)
    s.tree.foreach_get("depth", depth)
    return [s.tree[int(i)].obj for i in np.flatnonzero(depth == 0)]


def rebuild(scene, new_roots=None) -> None:
    """The list made again. ``new_roots`` (task 0708, a paste or a bring): only these models are new – when the list
    already holds every other model in order, their rows are added at the end, the rest of the list kept (a full
    rebuild walked every row of the whole project again: 0.5 s at 25,000 parts)."""
    s = scene.fresing
    keep = s.tree[s.tree_index].obj if 0 <= s.tree_index < len(s.tree) else None
    roots = build.model_roots(scene)
    start = 0
    if new_roots:
        new = {r.name for r in new_roots}
        old = [r for r in roots if r.name not in new]
        if (len(old) + len(new) == len(roots) and roots[len(old):] and all(r.name in new for r in roots[len(old):])
                and [o.name if o is not None else None for o in _row_roots(s)] == [r.name for r in old]):
            start = len(old)
    previous = _INDEX.get(scene.name)
    rows = previous[1] if previous and previous[0] == _row_key(scene) else None
    if not start:
        rows = {}
    t = logic.cached_tree(scene)
    offset = len(s.tree) if start else 0
    plan = []

    def count_other(node):
        # Even a child without an assembly row can have counted mesh parts below it.
        return sum((c.type == "MESH") if c.get(build.PROP_KIND) == "part" else count_other(c)
                   for c in t.children(node))

    def walk(node, depth: int, parent: int, label: str) -> int:
        idx = offset + len(plan)
        if rows is not None:
            rows[node.name] = idx
        if node.get(build.PROP_KIND) == "part":
            plan.append((node, depth, parent, label, True, 1, False, False, 0))
            return int(node.type == "MESH")
        plan.append(None)                    # fill the assembly row when its count is known

        # Count on the way back up. Keep the sort keys and names from the one pass over the children.
        subs, parts = [], []
        n = 0
        kids = t.children(node)
        for c in kids:
            kind = c.get(build.PROP_KIND)
            if kind == "assembly":
                subs.append(c)
            elif kind == "part":
                name = c.get(build.PROP_NAME, c.name)
                parts.append((name.lower(), c.get(build.PROP_UID, ""), name, c))
                n += c.type == "MESH"
            else:
                n += count_other(c)
        subs.sort(key=lambda c: (c.get(build.PROP_NAME, c.name).lower(), c.get(build.PROP_UID, "")))
        for c, lab in _labelled(subs):
            n += walk(c, depth + 1, idx, lab)
        by_name: dict[str, list] = {}
        for _, _, name, c in sorted(parts, key=lambda p: p[:2]):
            by_name.setdefault(name, []).append(c)
        shared = {}
        for name, group in by_name.items():
            if rows is not None:
                rows[group[0].name] = offset + len(plan)
                if len(group) > 1:
                    shared[name] = offset + len(plan)
            plan.append((group[0], depth + 1, idx, name, True, len(group), False, False, 0))
        if shared:
            _shared_rows(rows, kids, shared)
        plan[idx - offset] = (node, depth, parent, label, False, 1, bool(subs or parts),
                              bool(node.get(OPEN, depth == 0)), n)
        return n

    for root in roots[start:]:
        walk(root, 0, -1, root.get(build.PROP_NAME, root.name))
    # Blender's rows are expensive to create and to write. A refresh with the same number
    # of rows can keep the list, even if a few labels, parents or counts changed.
    items = s.tree
    reuse = not start and len(items) == len(plan)
    if not start and not reuse:
        items.clear()
    old = iter(items) if reuse else None
    changed = not reuse
    for values in plan:
        if reuse:
            it = next(old)
            if (it.obj, it.depth, it.parent_index, it.label, it.is_part, it.same,
                    it.has_kids, it.expanded, it.parts) == values:
                continue
            changed = True
        else:
            it = items.add()
        it.obj, it.depth, it.parent_index, it.label, it.is_part = values[:5]
        if reuse or values[5] != 1:
            it.same = values[5]
        if reuse or not it.is_part:
            it.has_kids, it.expanded, it.parts = values[6:]
    if changed:
        _REVISION[0] += 1
    s.model_count = len(roots)
    if not start:
        _COLUMNS.update(key=_column_key(s), labels=[r[3].lower() for r in plan], parents=[r[2] for r in plan])
    if rows is not None:
        _INDEX[scene.name] = (_row_key(scene), rows)
    else:
        _INDEX.pop(scene.name, None)
    if keep is not None:
        row = row_of(scene, keep)
        if row is not None:
            _set_index_quietly(s, row)


def _rows_out(scene, roots: list) -> bool:
    """Models went and none came (task 0860b: a workshop's crane): only their rows go, the rest of the list stays as it
    is – made again whole it took 0.3 s beside 11,000 parts. False: the list is not the one expected, make it again."""
    import numpy as np
    s = scene.fresing
    n = len(s.tree)
    depth, parent = np.empty(n, np.int32), np.empty(n, np.int32)
    s.tree.foreach_get("depth", depth)
    s.tree.foreach_get("parent_index", parent)
    tops = [int(i) for i in np.flatnonzero(depth == 0)]
    there = {r.name for r in roots}
    stays = [s.tree[i].obj is not None and s.tree[i].obj.name in there for i in tops]
    if [s.tree[i].obj.name for i, on in zip(tops, stays) if on] != [r.name for r in roots]:
        return False
    keep = s.tree[s.tree_index].obj if 0 <= s.tree_index < n else None
    on = np.zeros(n, bool)
    for i, end, ok in zip(tops, tops[1:] + [n], stays):
        on[i:end] = ok
    new = np.where(on, np.cumsum(on) - 1, -1)
    for i in reversed(np.flatnonzero(~on).tolist()):
        s.tree.remove(i)
    left = parent[on]
    s.tree.foreach_set("parent_index", np.where(left >= 0, new[left], -1).astype(np.int32))
    s.model_count = len(roots)
    _REVISION[0] += 1
    _INDEX.pop(scene.name, None)
    if keep is not None:
        row = row_of(scene, keep)
        _set_index_quietly(s, row if row is not None else 0)
    return True


def count_models(scene) -> bool:
    """Task 0746: ``model_count`` (and the list's rows) made to agree with the model roots there are now – called
    where models are made or removed outside an import (the workshop's doors and cranes). Only when the number
    changed; a new model's rows are added at the end. True when it changed."""
    from . import panel_cache                      # kept per file state: cheap when nothing came or went
    s = scene.fresing
    roots = panel_cache.model_roots(scene)
    if s.model_count == len(roots):
        return False
    rows = {o.name for o in _row_roots(s) if o is not None}
    new = [r for r in roots if r.name not in rows]
    if not new and _rows_out(scene, roots):
        return True
    rebuild(scene, new_roots=new or None)
    return True


def _row_key(scene):
    return scene.session_uid, logic._TREE["gen"], len(scene.fresing.tree)


def forget_rows():
    """Load or undo can replace the rows without rebuilding them or changing their count."""
    _REVISION[0] += 1
    _COLUMNS.clear()
    _INDEX.clear()


def _column_key(s):
    # Labels and parent rows only change on rebuild, removal, undo or load.
    # Expansion can change on each click and must always be read live.
    # A move (including the place settling on first draw) bumps the logic
    # generation but leaves both columns alone.
    return (s.id_data.session_uid, s.as_pointer(), len(s.tree), _REVISION[0])


def _shared_rows(rows, kids, shared):
    for c in kids:
        row = shared.get(c.get(build.PROP_NAME, c.name))
        if row is not None:
            rows[c.name] = row


def warm_rows(scene, every=2000):
    """For an existing list after load/undo. Never keep a Blender collection iterator across timer ticks."""
    key = _row_key(scene)
    hit = _INDEX.get(scene.name)
    if hit and hit[0] == key:
        return
    revision = _REVISION[0]
    items = scene.fresing.tree
    rows, shared = {}, {}
    labels, parents = [], []
    groups = {}
    for start in range(0, len(items), every):
        if revision != _REVISION[0]:
            return
        block = items if every >= len(items) else items[start:start + every]
        for i, it in enumerate(block, start):
            labels.append(it.label.lower())
            parents.append(it.parent_index)
            ob = it.obj
            if ob is None:
                continue
            rows[ob.name] = i
            if not it.is_part:
                groups[i] = ob
            elif it.same > 1 and parents[-1] in groups:
                shared.setdefault(groups[parents[-1]], {})[ob.get(build.PROP_NAME, ob.name)] = i
        yield start
    if revision != _REVISION[0] or key != _row_key(scene):
        return
    _COLUMNS.update(key=_column_key(scene.fresing), labels=labels, parents=parents)
    if shared:
        t = logic.cached_tree(scene)
        for parent, names in shared.items():
            _shared_rows(rows, t.children(parent), names)
    _INDEX[scene.name] = (key, rows)


def row_of(scene, ob) -> int | None:
    """Row of an object in the list (a part in a 'x 24' row gives that row)."""
    hit = _INDEX.get(scene.name)
    if hit is None or hit[0] != _row_key(scene):
        for _ in warm_rows(scene, every=max(1, len(scene.fresing.tree))):
            pass
        hit = _INDEX[scene.name]
    return hit[1].get(ob.name)


def row_objects(scene, item, tree: logic.Tree | None = None) -> list:
    """Everything a row stands for: a subassembly with all below it, or the identical parts."""
    ob = item.obj
    if ob is None:
        return []
    t = tree or logic.cached_tree(scene)       # (task 0498: the walk is kept while the model is unchanged, 0482)
    if item.is_part:
        s = scene.fresing
        if item.same > 1 and 0 <= item.parent_index < len(s.tree):
            parent = s.tree[item.parent_index].obj
            name = ob.get(build.PROP_NAME, ob.name)
            return [c for c in t.children(parent) if c.get(build.PROP_NAME, c.name) == name]
        return [ob]
    return [ob] + t.descendants(ob)


# ---------------------------------------------------------------------------
# open / close
# ---------------------------------------------------------------------------


def set_open(s, row: int, is_open: bool) -> None:
    _open_item(s.tree[row], is_open)


def _open_item(it, is_open):
    it.expanded = is_open
    if it.obj is not None:
        it.obj[OPEN] = is_open


def open_all(s, is_open: bool) -> None:
    for it in s.tree:
        if it.has_kids:
            _open_item(it, is_open or it.depth == 0)


def reveal(s, row: int) -> None:
    """Open every assembly above a row, so it shows in the list."""
    p = s.tree[row].parent_index
    while 0 <= p < len(s.tree):
        if not s.tree[p].expanded:
            set_open(s, p, True)
        p = s.tree[p].parent_index


def visible_rows(s, search: str = "") -> list[bool]:
    """Which rows the list shows: open branches, or the matches of a search with the rows above them."""
    n = len(s.tree)
    items = s.tree
    import numpy as np
    key = _column_key(s) if hasattr(s, "as_pointer") else None
    cached = key is not None and _COLUMNS.get("key") == key
    if cached:
        parents = _COLUMNS["parents"]
    else:
        column = np.empty(n, np.int32)
        items.foreach_get("parent_index", column)
        parents = column.tolist()
    if search:
        needle = search.lower()
        show = [False] * n
        labels = _COLUMNS["labels"] if cached else [it.label.lower() for it in items]
        if not cached and key is not None:
            _COLUMNS.update(key=key, labels=labels, parents=parents)
        for i, label in enumerate(labels):
            if needle in label:
                j = i
                while 0 <= j and not show[j]:
                    show[j] = True
                    j = parents[j]
        return show
    # read the two columns in one go (row by row is ~40 ms on 2,000 rows, at every redraw)
    column = np.empty(n, bool)
    items.foreach_get("expanded", column)
    opened = column.tolist()
    vis = [False] * n
    for i in range(n):
        p = parents[i]
        vis[i] = p < 0 or (vis[p] and opened[p])
    return vis


# ---------------------------------------------------------------------------
# selection: list -> view and view -> list
# ---------------------------------------------------------------------------


def _set_index_quietly(s, row: int) -> None:
    _STATE["from_view"] = True
    try:
        s.tree_index = row
    finally:
        _STATE["from_view"] = False


def follow_view(scene, ob) -> None:
    """A click in the view: open the tree down to it and make it the active row."""
    s = scene.fresing
    row = row_of(scene, ob)
    if row is None:
        return
    reveal(s, row)
    if s.tree_index != row:
        _set_index_quietly(s, row)


def select_objects(context, objs: list, extend: bool = False) -> None:
    """Select (highlight) these objects in the view; the first part becomes active."""
    from . import handlers
    vl = context.view_layer
    if not extend:
        for o in context.selected_objects:
            o.select_set(False)
    active = None
    for o in objs:
        if o.visible_get() and not o.hide_select:
            try:
                o.select_set(True)
            except RuntimeError:
                continue
            if active is None:
                active = o
    if active is not None:
        handlers.ignore_next(active)        # keep exactly this selection
        vl.objects.active = active


def _structure_look(scene) -> str:
    """'' = the Structure tree selects (its standard, Settings > Colours > Show a row's parts); else the look its
    picture is drawn in (task 0476b). In the Client view nothing can be selected: always the picture (Tint + edges
    when Selection is chosen)."""
    from . import part_show, workspaces
    from ..core import part_show as ps
    look = part_show.look_for("structure")
    try:
        locked = workspaces.locked(scene)
    except Exception:  # noqa: BLE001
        locked = False
    if look == ps.SELECTION:
        return ps.TINT_EDGES if locked else ""
    return look


def _show_row(scene, s, item, objs, look) -> None:
    from . import part_show
    if bpy.app.background and not _picture_in_background():
        return
    index = s.tree_index
    label = getattr(item, "label", "") or getattr(item, "name", "")

    def still(_context) -> bool:
        try:
            return s.tree_index == index
        except ReferenceError:
            return False
    part_show.show(scene, objs, kind="structure", label=label, source=("row:structure", label), still=still,
                   look=look)


def _picture_in_background() -> bool:
    from . import part_rows
    return part_rows.ACTIVE[0]


def on_index_changed(context) -> None:
    """A click on a row: highlight that subassembly or part in the view."""
    if _STATE["from_view"]:
        return
    scene = context.scene
    s = scene.fresing
    if not (0 <= s.tree_index < len(s.tree)):
        return
    try:
        item = s.tree[s.tree_index]
        objs = row_objects(scene, item)
        look = _structure_look(scene)
        if look:                                # task 0476b: a look chosen, or the Client view – a picture, no selection
            _show_row(scene, s, item, objs, look)
        else:
            from . import part_show
            src = part_show._S.get("source")
            if src and str(src[0]).startswith("row:"):   # another list's picture ends: the click moved on
                part_show.clear()
            select_objects(context, objs)
    except (AttributeError, RuntimeError):
        pass
    for area in getattr(context.screen, "areas", ()) if getattr(context, "screen", None) else ():
        if area.type == "VIEW_3D":             # (task 0498: the row is a get/set setting, which redraws nothing)
            area.tag_redraw()


def frame_selected(context) -> bool:
    """Zoom the 3D view onto the selection."""
    for area in getattr(context.screen, "areas", []) if context.screen else []:
        if area.type != "VIEW_3D":
            continue
        region = next((r for r in area.regions if r.type == "WINDOW"), None)
        if region is None:
            continue
        with context.temp_override(area=area, region=region):
            bpy.ops.view3d.view_selected(use_all_regions=False)
        return True
    return False


# ---------------------------------------------------------------------------
# show only
# ---------------------------------------------------------------------------


def show_only(scene, keep: list, label: str) -> int:
    """Hide every model object except ``keep`` (and the assemblies above them). Returns how many were hidden."""
    end_show_only(scene)
    keep_names = set()
    for o in keep:
        keep_names.add(o.name)
        p = build.logical_parent(o)
        while p is not None and p.name not in keep_names:
            keep_names.add(p.name)
            p = build.logical_parent(p)
    hide = []
    for o in scene.objects:
        if o.get(build.PROP_KIND) not in build.MODEL_KINDS or o.name in keep_names:
            continue
        if o.hide_get() or o.hide_render:
            continue                         # already hidden by the user: leave it to them
        hide.append(o)
    for o in hide:
        o[ISO_HIDDEN] = True
    logic.set_visible_flags_many(hide, True)
    scene.fresing.isolated = label
    scene.fresing.bounds_valid = False
    return len(hide)


def end_show_only(scene) -> None:
    show = []
    for o in scene.objects:
        if o.get(ISO_HIDDEN):
            del o[ISO_HIDDEN]
            if not o.get("fr_hidden") and not o.get(build.PROP_EXCLUDED):
                show.append(o)
    logic.set_visible_flags_many(show, False)
    scene.fresing.isolated = ""
    scene.fresing.bounds_valid = False
