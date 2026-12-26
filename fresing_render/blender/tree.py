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
_INDEX: dict = {}               # scene name -> (tree length, {object name: row})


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
    if not start:
        s.tree.clear()
    t = logic.cached_tree(scene)        # task 0708: the kept walk (a paste dropped it once; the rows, Place and the
                                        # click handler then share one)
    counts: dict[str, int] = {}

    def count(node) -> int:
        if node.name in counts:
            return counts[node.name]
        n = 0
        for c in t.children(node):
            # task 0292: a part without a shape (an empty in the CAD file) is not counted – as 2 Structure's header
            # counts (the owner's model: header 562, the model's box 564)
            if c.get(build.PROP_KIND) == "part":
                n += 1 if c.type == "MESH" else 0
            else:
                n += count(c)
        counts[node.name] = n
        return n

    def walk(node, depth: int, parent: int, label: str, same: int = 1) -> None:
        idx = len(s.tree)
        item = s.tree.add()
        item.obj = node
        item.depth = depth
        item.parent_index = parent
        item.label = label
        item.is_part = node.get(build.PROP_KIND) == "part"
        item.same = same
        if item.is_part:
            return
        item.parts = count(node)
        kids = t.children(node)
        subs = sorted((c for c in kids if c.get(build.PROP_KIND) == "assembly"),
                      key=lambda c: (c.get(build.PROP_NAME, c.name).lower(), c.get(build.PROP_UID, "")))
        parts = sorted((c for c in kids if c.get(build.PROP_KIND) == "part"),
                       key=lambda c: (c.get(build.PROP_NAME, c.name).lower(), c.get(build.PROP_UID, "")))
        item.has_kids = bool(subs or parts)
        item.expanded = bool(node.get(OPEN, depth == 0))
        for c, lab in _labelled(subs):
            walk(c, depth + 1, idx, lab)
        # identical parts next to each other: one row
        by_name: dict[str, list] = {}
        for c in parts:
            by_name.setdefault(c.get(build.PROP_NAME, c.name), []).append(c)
        for name, same_parts in by_name.items():
            walk(same_parts[0], depth + 1, idx, name, len(same_parts))

    for root in roots[start:]:
        walk(root, 0, -1, root.get(build.PROP_NAME, root.name))
    s.model_count = len(roots)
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


def row_of(scene, ob) -> int | None:
    """Row of an object in the list (a part in a 'x 24' row gives that row)."""
    s = scene.fresing
    hit = _INDEX.get(scene.name)
    if hit is None or hit[0] != len(s.tree):
        rows: dict[str, int] = {}
        t = None
        for i, it in enumerate(s.tree):
            o = it.obj
            if o is None:
                continue
            rows[o.name] = i
            if it.is_part and it.same > 1 and 0 <= it.parent_index < len(s.tree):
                parent = s.tree[it.parent_index].obj
                name = o.get(build.PROP_NAME, o.name)
                if parent is not None:
                    t = t or logic.cached_tree(scene)   # one walk over the scene, kept while it is unchanged (0498)
                    for c in t.children(parent):
                        if c.get(build.PROP_NAME, c.name) == name:
                            rows[c.name] = i
        hit = (len(s.tree), rows)
        _INDEX[scene.name] = hit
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
    it = s.tree[row]
    it.expanded = is_open
    if it.obj is not None:
        it.obj[OPEN] = is_open


def open_all(s, is_open: bool) -> None:
    for i, it in enumerate(s.tree):
        if it.has_kids:
            set_open(s, i, is_open or it.depth == 0)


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
    if search:
        needle = search.lower()
        show = [False] * n
        for i, it in enumerate(items):
            if needle in it.label.lower():
                j = i
                while 0 <= j and not show[j]:
                    show[j] = True
                    j = items[j].parent_index
        return show
    # read the two columns in one go (row by row is ~40 ms on 2,000 rows, at every redraw)
    parents = [0] * n
    opened = [False] * n
    items.foreach_get("parent_index", parents)
    items.foreach_get("expanded", opened)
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
