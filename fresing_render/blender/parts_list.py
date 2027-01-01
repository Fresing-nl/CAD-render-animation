"""Make > Parts list (CSV)… (task 0568): every different part with its file, count, group, material and mass.

``read(scene, scope, hidden)`` gives one ``core.parts_list.Part`` per placement, including the parts in each light
instance. Working copies are already in the model tree. Volume is worked out once per mesh and scaled per placement.
Hidden parts (the app's Hide, "left out", the eye closed in Blender) are left out unless ``hidden`` is on.

Mass: an entered mass of a lifting load that is exactly this one part, else volume x the look's density
(``core/lifting_load.density_of`` – the Lifting workspace's "estimate (volume x density)"). A shape that is not a
closed solid gets no mass. Nothing is stored in the project.
"""

from __future__ import annotations

import ntpath
import os
import time

import bpy

from ..core import lifting_load as LD
from ..core import parts_list as core
from ..core import picture_file
from ..core.project_name import labels
from ..core.words import plural
from . import build, logic, pattern

WHOLE, SELECTED = "WHOLE", "SELECTED"


def selected_nodes(context) -> list:
    """The selected parts and sub-assemblies of the model (empty: nothing of the model is selected)."""
    objs = getattr(context, "selected_objects", None) or []
    return [o for o in objs if o.get(build.PROP_KIND) in build.MODEL_KINDS or o.get(pattern.TAG)]


def _scope_parts(scene, nodes) -> list:
    """The parts of the selected nodes, each once (a part selected with its sub-assembly counts once)."""
    tree = logic.cached_tree(scene)
    seen, out = set(), []
    for n in nodes:
        for ob in [n] + tree.descendants(n):
            if ob.name in seen or ob.get(build.PROP_KIND) != "part" or ob.type != "MESH":
                continue
            seen.add(ob.name)
            out.append(ob)
    return out


def is_hidden(ob) -> bool:
    """Hidden by the app (Hide, left out for good) or by Blender's eye."""
    if ob.get(build.PROP_EXCLUDED) or ob.hide_render or ob.hide_viewport:
        return True
    try:
        return bool(ob.hide_get())
    except RuntimeError:                 # not in the view layer
        return True


def _lights(scene):
    """The actual instances and their CAD parts. A pattern collection also holds decals and other extras."""
    members = {}
    for ob in pattern.light_objects(scene):
        coll = ob.instance_collection
        if coll is None or ob.instance_type != "COLLECTION":
            continue
        if coll not in members:
            members[coll] = [o for o in coll.objects if o.type == "MESH" and o.get(build.PROP_KIND) == "part"]
        yield ob, members[coll]


def placement_count(scene):
    """Whole model with hidden parts, without expanding repeated assemblies."""
    return sum(1 for _ in build.iter_parts(scene)) + sum(len(parts) for _, parts in _lights(scene))


def _placements(scene, nodes, hidden, info):
    """Yield (source part, light instance or None). Count outside selection first to avoid double exclusions."""
    selected = None if nodes is None else set(nodes)
    outside = skipped = 0
    if selected is None:
        objs = build.iter_parts(scene)
    else:
        objs = _scope_parts(scene, nodes)
        outside = sum(1 for _ in build.iter_parts(scene)) - len(objs)
    for ob in objs:
        if not hidden and is_hidden(ob):
            skipped += 1
        else:
            yield ob, None
    for instance, parts in _lights(scene):
        if selected is not None and instance not in selected:
            outside += len(parts)
            continue
        if not hidden and is_hidden(instance):
            skipped += len(parts)
            continue
        for ob in parts:
            if not hidden and is_hidden(ob):
                skipped += 1
            else:
                yield ob, instance
    info.update(left_out=outside + skipped, outside=outside, hidden=skipped)


def omissions(info):
    reasons = []
    if info["hidden"]:
        reasons.append(f"{info['hidden']} hidden")
    if info["outside"]:
        reasons.append(f"{info['outside']} outside selection")
    return f"{info['left_out']} left out" + (" (" + ", ".join(reasons) + ")" if reasons else "")


def _source_files(scene, memo):
    """Working copies of subtrees have their own root without a path. Follow the pattern back to its source."""
    roots = build.model_roots(scene)
    parents = {}
    for p in pattern.patterns(scene):
        if p.source is not None:
            original = build.model_root_of(p.source, memo)
            if original is not None:
                for c in p.copies:
                    if c.kind == pattern.WORKING and c.ob is not None:
                        parents[c.ob] = original

    # A copy taken out of its pattern keeps the original model name. Only use an unambiguous match.
    from . import copy
    named = {}
    for root in roots:
        name = root.get(build.PROP_NAME) or root.name
        named[name] = root if name not in named else None
    paths = {}
    names = {}
    for root in roots:
        current, seen = root, set()
        while not current.get(build.PROP_SOURCE) and current not in seen:
            seen.add(current)
            parent = parents.get(current) or named.get(current.get(copy.COPY_OF))
            if parent is None:
                break
            current = parent
        src = current.get(build.PROP_SOURCE)
        path = bpy.path.abspath(src) if src else current.name
        key = ntpath.normcase(ntpath.normpath(path))
        paths[root] = key
        names.setdefault(key, ntpath.basename(path) if src else current.name)
    # Distinguish files in different folders without exporting directory names.
    keys = sorted(names)
    files = dict(zip(keys, labels(names[k] for k in keys)))
    return {root: files[key] for root, key in paths.items()}


def _entered_masses(scene) -> dict:
    """{part object name: (kg, source words)} from lifting loads of exactly one part whose mass was entered."""
    out = {}
    try:
        from . import lifting
        loads = lifting.plan(scene).loads
    except Exception:  # noqa: BLE001 - no Lifting data in this project
        return out
    for ld in loads:
        if ld.kind != "PARTS" or ld.mass_mode != "ENTERED" or len(ld.parts) != 1:
            continue
        ob = ld.parts[0].obj
        if ob is None or ob.get(build.PROP_KIND) != "part":
            continue
        kg, src = lifting.load_mass(scene, ld)
        if kg > 0:
            out[ob.name] = (float(kg), f"entered ({src or 'lifting load'}, load {ld.name})")
    return out


class _Volumes:
    """Volume (m³, None when not closed) of each mesh, worked out once per read."""

    def __init__(self):
        self.by: dict = {}

    def of(self, me):
        key = me.name
        if key in self.by:
            return self.by[key]
        import numpy as np
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        if n == 0:
            self.by[key] = None
            return None
        tris = np.zeros(n * 3, np.int64)
        me.loop_triangles.foreach_get("vertices", tris)
        pts = np.zeros(len(me.vertices) * 3)
        me.vertices.foreach_get("co", pts)
        sol = LD.solid(pts.reshape(-1, 3), tris.reshape(-1, 3))
        v = sol.volume if sol.closed and sol.volume > 0 else None
        self.by[key] = v
        return v


def read(scene, scope: str = WHOLE, hidden: bool = False, nodes=None) -> tuple[list, dict]:
    """The placed parts as ``core.Part`` records, and numbers of the read (``seconds``, ``meshes``, ``left_out``)."""
    t0 = time.perf_counter()
    info = {}
    selection = (nodes or []) if scope == SELECTED else None
    groups = scene.fresing.groups
    looks: dict = {}

    def look(g: str) -> tuple[str, str]:
        got = looks.get(g)
        if got is None:
            grp = groups.get(g) if g else None
            if grp is None:
                got = ("", "")
            else:
                mat = str(grp.material)
                try:
                    title = bpy.types.UILayout.enum_item_name(grp, "material", mat) or mat
                except Exception:  # noqa: BLE001
                    title = mat
                got = (mat, title)
            looks[g] = got
        return got

    memo = {}
    files = _source_files(scene, memo)
    entered = _entered_masses(scene)
    vols = _Volumes()
    out = []
    for ob, instance in _placements(scene, selection, hidden, info):
        g = str(ob.get(build.PROP_GROUP, "") or "")
        mat_id, mat_title = look(g)
        name = str(ob.get(build.PROP_NAME, "") or ob.name)
        if ob.name in entered:
            mass, src = entered[ob.name]
        else:
            v = vols.of(ob.data)
            if v is None:
                mass, src = None, core.NOT_CLOSED
            else:
                det = abs(logic.world(ob).to_3x3().determinant())
                if instance is not None:
                    det *= abs(logic.world(instance).to_3x3().determinant())
                mass = v * det * LD.density_of(mat_id)
                src = core.ESTIMATE if (mat_id or "") in LD.DENSITY else core.ASSUMED_STEEL
        file = files.get(build.model_root_of(ob, memo), "")
        out.append(core.Part(name, file, g, mat_title, mass, src))
    info.update(seconds=time.perf_counter() - t0, meshes=len(vols.by))
    return out, info


def project_name() -> str:
    path = bpy.data.filepath
    return bpy.path.display_name_from_filepath(path) if path else "Untitled"


def default_path(scene) -> str:
    """``<project> parts list.csv`` in the project's folder (a project not saved yet: the outputs' folder)."""
    path = bpy.data.filepath
    if path:
        folder = os.path.dirname(bpy.path.abspath(path))
    else:
        from . import render
        try:
            folder = render.default_output_dir(scene)
        except Exception:  # noqa: BLE001
            folder = bpy.app.tempdir or "."
    return os.path.join(folder, core.file_name(project_name() if path else "project"))


def export(scene, path: str, scope: str = WHOLE, hidden: bool = False, nodes=None, sep: str | None = None) -> dict:
    """Read and write the parts list. Returns the path, the totals and the times."""
    if not path.lower().endswith(".csv"):
        path += ".csv"
    t0 = time.perf_counter()
    parts, info = read(scene, scope, hidden, nodes)
    rs = core.rows(parts)
    words = ""
    if scope == SELECTED and nodes:
        words = "selected: " + ", ".join(str(n.get(build.PROP_NAME, n.name)) for n in nodes[:3]) + \
                (f" and {len(nodes) - 3} more" if len(nodes) > 3 else "")
    if hidden:
        words = (words + "; " if words else "") + "hidden parts too"
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    core.write(path, rs, project_name(), scope=words, sep=sep)
    t = core.totals(rs)
    return {"path": path, "totals": t, "read": info["seconds"], "seconds": time.perf_counter() - t0,
            "meshes": info["meshes"], "left_out": info["left_out"], "omissions": omissions(info)}


# ---------------------------------------------------------------------------
# the operator
# ---------------------------------------------------------------------------

LAST: dict = {}


class FRESING_OT_parts_list(bpy.types.Operator):
    """Saves a list of every different part as a CSV file for Excel: name, file, count, group, material and mass (with
    where the mass comes from). Pick where it goes; the whole model or the selected sub-assembly"""

    bl_idname = "fresing.parts_list"
    bl_label = "Save the parts list"
    bl_options = {"REGISTER"}

    filepath: bpy.props.StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: bpy.props.StringProperty(default="*.csv", options={"HIDDEN"})
    scope: bpy.props.EnumProperty(
        name="Parts", default=WHOLE,
        items=((WHOLE, "Whole model", "Every part of every model in the project"),
               (SELECTED, "Selected sub-assembly", "Only the parts of what is selected (click it in the 3D view or "
                                                   "2 Structure first)")),
        description="Which parts go in the list")
    hidden: bpy.props.BoolProperty(
        name="Hidden parts too", default=False,
        description="Also list the parts that are hidden now (left out of the list when off)")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.scene.fresing.model_count > 0

    def invoke(self, context, event):
        if not self.filepath:
            self.filepath = default_path(context.scene)
        nodes = selected_nodes(context)
        self.preview = {}
        for scope, selection in ((WHOLE, None), (SELECTED, nodes)):
            if scope == SELECTED and not nodes:
                continue
            info = {}
            n = sum(1 for _ in _placements(context.scene, selection, False, info))
            self.preview[scope, False] = (n, info.copy())
            n += info["hidden"]
            info.update(hidden=0, left_out=info["outside"])
            self.preview[scope, True] = (n, info)
        if not nodes:
            self.scope = WHOLE
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        col = self.layout.column()
        col.label(text="Parts:")
        has_sel = bool(selected_nodes(context))
        for key, text in ((WHOLE, "Whole model"), (SELECTED, "Selected sub-assembly")):
            row = col.row()
            row.enabled = key == WHOLE or has_sel
            row.prop_enum(self, "scope", key, text=text)
        if not has_sel:
            col.label(text="Nothing selected", icon="INFO")
        col.prop(self, "hidden")
        preview = getattr(self, "preview", {}).get((self.scope, self.hidden))
        if preview:
            n, info = preview
            col.label(text=plural(n, "part") + " included")
            col.label(text=plural(info["hidden"], "hidden part") + " left out")
            col.label(text=f"{info['outside']} outside selection")

    def execute(self, context):
        nodes = selected_nodes(context)
        if self.scope == SELECTED and not nodes:
            self.report({"ERROR"}, "Nothing selected: click a sub-assembly first, or pick Whole model")
            return {"CANCELLED"}
        path = bpy.path.abspath(self.filepath or default_path(context.scene))
        try:
            r = export(context.scene, path, self.scope, self.hidden, nodes)
        except (OSError, picture_file.Broken) as exc:
            self.report({"ERROR"}, picture_file.refused(exc, "The parts list"))
            return {"CANCELLED"}
        LAST.clear()
        LAST.update(r)
        line = core.saved_line(r["totals"])
        self.report({"INFO"}, f"{line} – {r['omissions']} – {r['path']}")
        if not bpy.app.background:
            p = r["path"]

            def draw(menu, _context):
                menu.layout.label(text=r["omissions"])
                menu.layout.operator("fresing.open_file", text="Open it", icon="FILE").path = p
                menu.layout.operator("fresing.show_in_folder", text="Show in folder", icon="FILE_FOLDER").path = p

            context.window_manager.popup_menu(draw, title=line, icon="CHECKMARK")
        return {"FINISHED"}


CLASSES = (FRESING_OT_parts_list,)
