"""File > Export mesh… (task 0395): STL, OBJ or glTF (.glb) of the selection or the whole model, as the view shows it.

What goes in (``objects``): the shown parts – of what is selected (Place's choice, ``place.movers``, and everything
under it) or of every model – and the shown weld beads (of the selected parts, or all). Hidden and left-out parts stay
out; fasteners go along as they show; stickers (decals) stay out, they are pictures. Hoses, cables and tracks go as the
view draws them (their modifiers applied), every part at its place of the frame shown.

How (``Job``): a temporary scene "FR export" gets one object per part – the part's own mesh when nothing changes it,
else a copy of its evaluated mesh – placed at the part's world place times the scale (mm: x 1000), with plain materials
made from the looks' solid-view colour, metal and roughness (``plain_material``): nothing of a look's nodes, pictures
or the assets pack is written (task 0364's rule). Then Blender's own exporter (``wm.stl_export``, ``wm.obj_export``,
``export_scene.gltf`` without pictures) writes the file(s) from that scene; the scene and everything made for it are
removed again, also after an error or Cancel. In the app it runs as a modal job (``TICK`` of work between redraws) with
its progress in the status bar; Esc cancels. The Client view refuses it (not in ``lock.ALLOWED``).
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, StringProperty
from mathutils import Matrix

from ..core import export_mesh as core
from ..core.words import plural
from . import build, longjob

TICK = 0.1                     # s of work between two redraws
PER_PART_MAX = 1000            # up to this many parts: one object per part (names kept); more: one per subassembly
STL_BATCH = 32_000             # vertices + triangles per temporary mesh, plus at most one part
SCENE = "FR export"
STATE: dict = {"running": False, "text": "", "last": "", "progress": 0.0, "ms": {}}   # the job now; tests, timings


# ---------------------------------------------------------------------------
# what goes in
# ---------------------------------------------------------------------------

def _shown(ob) -> bool:
    try:
        return bool(ob.visible_get())
    except RuntimeError:                       # not in the view layer
        return False


def _has_faces(ob) -> bool:
    return ob.type == "MESH" and ob.data is not None and len(ob.data.polygons) > 0


def objects(context, what: str) -> list:
    """The shown parts (and weld beads) to write: of the selection (``what`` = "SELECTION") or of every model."""
    from . import logic, place, welds
    scene = context.scene
    if what == "SELECTION":
        movers = place.movers(context)
        tree = logic.cached_tree(scene)
        under = []
        for ob in movers:
            under += [ob] + tree.descendants(ob)
        parts = [o for o in dict.fromkeys(under) if o.get(build.PROP_KIND) == "part"]
        names = set(o.name for o in under)
    else:
        parts = list(build.iter_parts(scene))
        names = None
    parts = [o for o in parts if _has_faces(o) and _shown(o)]
    beads = []
    for ob in welds.web_objects(scene):        # the shown beads (task 0319); with a selection: on its parts
        if names is None:
            beads.append(ob)
            continue
        p = ob.parent
        while p is not None and p.name not in names:
            p = p.parent
        if p is not None or ob.select_get():
            beads.append(ob)
    from . import chain_make                   # task 0868b: the tracks and digging chains the app made, as they stand now
    for ob in chain_make.shown(scene):
        if names is None or ob.get("fr_hide_with") in under or ob.select_get():
            beads.append(ob)
    return parts + beads


def why_not(context, what: str) -> str:
    """Why nothing can be exported now ('' when it can)."""
    return _checked_objects(context, what)[0]


def _checked_objects(context, what: str) -> tuple[str, list]:
    scene = context.scene
    if scene is None or getattr(scene, "fresing", None) is None:
        return "No Fresing project open", []
    from . import review_try
    if review_try.blocked(scene):                # task 0777: an export never holds a tried value
        return f"The export waits. {review_try.blocked(scene)}", []
    if not build.model_roots(scene) and not any(True for _ in build.iter_parts(scene)):
        return "No model in the project yet: import a STEP file first", []
    if what == "SELECTION" and not context.selected_objects:
        return "Nothing selected: click a part, subassembly or model in the view – or export the whole model", []
    shown = objects(context, what)
    if not shown:
        return "Nothing of it is shown: show the parts first (hidden and left-out parts stay out)", []
    return "", shown


# ---------------------------------------------------------------------------
# the looks as plain materials
# ---------------------------------------------------------------------------

def look_numbers(mat) -> tuple:
    """(r, g, b, a), metallic, roughness of a look as the solid view shows it (never its nodes or pictures)."""
    if mat is None:
        return (0.8, 0.8, 0.8, 1.0), 0.0, 0.5
    return tuple(mat.diffuse_color), float(mat.metallic), float(mat.roughness)


MARK = "\u2063"          # invisible separator: a temporary name MARK-ends so it never meets a project name (".001")


def clean_names(path: str) -> None:
    """Take MARK out of a written OBJ / MTL (text) or GLB (JSON chunk) file: the CAD names, as they were."""
    ext = os.path.splitext(path)[1].lower()
    files = [path]
    if ext == ".obj":
        mtl = os.path.splitext(path)[0] + ".mtl"
        if os.path.isfile(mtl):
            files.append(mtl)
    for f in files:
        with open(f, "rb") as fh:
            data = fh.read()
        if ext == ".glb" and data[:4] == b"glTF":
            n = int.from_bytes(data[12:16], "little")
            js = data[20:20 + n].decode("utf-8")
            js = js.replace(MARK, "").replace("\\u2063", "")
            raw = js.encode("utf-8")
            raw += b" " * (-len(raw) % 4)
            rest = data[20 + n:]
            total = 12 + 8 + len(raw) + len(rest)
            data = (data[:8] + total.to_bytes(4, "little") + len(raw).to_bytes(4, "little") + data[16:20] + raw + rest)
        else:
            data = data.replace(MARK.encode("utf-8"), b"")
        with open(f, "wb") as fh:
            fh.write(data)


def plain_material(mat, made: dict):
    """A plain Principled material with the look's colour, metal and roughness, made once per look (``made``)."""
    colour, metal, rough = look_numbers(mat)
    name = (mat.get("fr_material") or mat.name) if mat is not None else "Default"
    key = (name, tuple(round(c, 5) for c in colour), round(metal, 5), round(rough, 5))   # the same look = one material
    if key in made:
        return made[key]
    m = bpy.data.materials.new(f"{name}{MARK}")
    m.use_nodes = True
    m.diffuse_color = colour
    m.metallic, m.roughness = metal, rough
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = colour
        bsdf.inputs["Metallic"].default_value = metal
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Alpha"].default_value = colour[3]
    m["fr_export"] = True
    made[key] = m
    return m


def _changed_by_modifiers(ob) -> bool:
    return any(md.show_viewport for md in ob.modifiers) or (ob.data.shape_keys is not None)


# ---------------------------------------------------------------------------
# the job
# ---------------------------------------------------------------------------

class Cancelled(Exception):
    pass


class Job:
    """One export: ``steps()`` yields the share done (0 … 1) while it prepares and writes; ``finish()`` says what was
    written; ``cleanup()`` (also after an error) removes the temporary scene and everything made for it."""

    def __init__(self, context, objs: list, fmt: str, units: str, path: str, per_part: bool = False):
        self.scene = context.scene
        self.objs = list(objs)
        self.fmt = fmt
        self.units = units
        self.path = core.with_ext(bpy.path.abspath(path), fmt)
        self.per_part = bool(per_part) and fmt == "STL"
        self.text = "Starting"
        self.folder = ""
        self.files: list = []
        self._tmp = None
        self._col = None
        self._meshes: list = []
        self._mats: dict = {}
        self._made: list = []
        self._cache: dict = {}
        self.ms: dict = {}

    # -- preparing ---------------------------------------------------------

    def _copy(self, ob, dg, S: Matrix, name: str):
        obe = ob.evaluated_get(dg)
        if _changed_by_modifiers(ob):
            me = bpy.data.meshes.new_from_object(obe, preserve_all_data_layers=False, depsgraph=dg)
            self._meshes.append(me)
            own = True
        else:
            me = ob.data
            own = False
        new = bpy.data.objects.new(name + MARK, me)
        self._made.append(new)
        self._col.objects.link(new)
        new.matrix_world = S @ obe.matrix_world
        if self.fmt != "STL":
            src = [s.material for s in ob.material_slots]
            if own:
                for i in range(len(me.materials)):
                    me.materials[i] = plain_material(src[i] if i < len(src) else me.materials[i], self._mats)
            else:
                for i, slot in enumerate(new.material_slots):
                    slot.link = "OBJECT"
                    slot.material = plain_material(src[i] if i < len(src) else None, self._mats)
        return new

    # -- parts joined into one mesh (big exports, one file per part) ----------

    def _triangles(self, ob, dg):
        """(points (n, 3) in the part's own coordinates, triangles (m, 3), material slot per triangle (m,), the
        part's materials) – a mesh nothing changes is read once (``_cache``), one with modifiers as the view draws it."""
        mods = _changed_by_modifiers(ob)
        key = None if mods else ob.data.name
        mats = [sl.material for sl in ob.material_slots]
        if key is not None and key in self._cache:
            co, tri, mi = self._cache[key]
            return co, tri, mi, mats
        obe = ob.evaluated_get(dg)
        me = obe.to_mesh() if mods else ob.data
        try:
            me.calc_loop_triangles()
            n, m = len(me.vertices), len(me.loop_triangles)
            co = np.empty(n * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            tri = np.empty(m * 3, dtype=np.int32)
            me.loop_triangles.foreach_get("vertices", tri)
            mi = np.empty(m, dtype=np.int32)
            me.loop_triangles.foreach_get("material_index", mi)
        finally:
            if mods:
                obe.to_mesh_clear()
        out = (co.reshape(-1, 3).astype(np.float64), tri.reshape(-1, 3), mi)
        if key is not None:
            self._cache[key] = out
        return (*out, mats)

    def _fill(self, me, items, dg, S) -> int:
        """Put the parts ``items`` into the mesh ``me`` (emptied first) at their world places times ``S``, with the
        plain materials of their looks. Returns the triangles written."""
        acc = self._acc(S)
        for ob in items:
            self._add(acc, ob, dg)
        return self._build(me, acc)

    def _acc(self, S) -> dict:
        return {"S": np.array(S, dtype=np.float64), "co": [], "tri": [], "mid": [], "order": {}, "off": 0, "faces": 0}

    def _add(self, acc, ob, dg) -> None:
        co, tri, mi, mats = self._triangles(ob, dg)
        if not len(tri):
            return
        M = acc["S"] @ np.array(ob.evaluated_get(dg).matrix_world, dtype=np.float64)
        acc["co"].append(co @ M[:3, :3].T + M[:3, 3])
        t = tri + acc["off"]
        if np.linalg.det(M[:3, :3]) < 0:                  # a mirrored part: keep its faces pointing out
            t = t[:, ::-1]
        acc["tri"].append(t)
        acc["off"] += len(co)
        acc["faces"] += len(t)
        if self.fmt != "STL":
            order = acc["order"]
            lut = []
            for m in (mats or [None]):
                k = m.name if m is not None else ""
                if k not in order:
                    order[k] = (len(order), m)
                lut.append(order[k][0])
            lut = np.array(lut, dtype=np.int32)
            acc["mid"].append(lut[np.clip(mi, 0, len(lut) - 1)])

    def _build(self, me, acc) -> int:
        me.clear_geometry()
        me.materials.clear()
        if not acc["tri"]:
            return 0
        co = np.concatenate(acc["co"]).astype(np.float32)
        tri = np.concatenate(acc["tri"]).astype(np.int32)
        nt = len(tri)
        me.vertices.add(len(co))
        me.vertices.foreach_set("co", co.ravel())
        me.loops.add(nt * 3)
        me.loops.foreach_set("vertex_index", tri.ravel())
        me.polygons.add(nt)
        me.polygons.foreach_set("loop_start", np.arange(0, nt * 3, 3, dtype=np.int32))
        if acc["mid"]:
            for _, (_, m) in sorted(acc["order"].items(), key=lambda kv: kv[1][0]):
                me.materials.append(plain_material(m, self._mats))
            me.polygons.foreach_set("material_index", np.concatenate(acc["mid"]).astype(np.int32))
        me.update(calc_edges=True)
        return nt

    def _groups(self) -> list:
        """(name, parts) per subassembly right under a model's root (the welds as one more): a big export writes one
        object per group instead of one per part."""
        groups: dict = {}
        for ob in self.objs:
            if ob.get(build.PROP_KIND) != "part":
                key = "Welds"
            else:
                top, p = ob, build.logical_parent(ob)
                while p is not None and not p.get(build.PROP_ROOT):
                    top, p = p, build.logical_parent(p)
                key = top.get(build.PROP_NAME, top.name)
            groups.setdefault(key, []).append(ob)
        return list(groups.items())

    def _new_object(self, name: str):
        me = bpy.data.meshes.new(name + MARK)
        self._meshes.append(me)
        ob = bpy.data.objects.new(name + MARK, me)
        self._made.append(ob)
        self._col.objects.link(ob)
        return ob

    def _large_stl(self, dg, S, vl):
        """Keep assembly order, but reuse one mesh. Blender still computes every normal and writes
        every triangle. Binary STL has just one 80-byte header and a little-endian triangle count
        before the 50-byte records. Stage beside the destination so Cancel leaves the old file alone."""
        one = self._new_object("FR export")
        one.select_set(True, view_layer=vl)
        folder = os.path.dirname(self.path) or "."
        os.makedirs(folder, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            path = os.path.join(temp, "batch.stl")
            whole = os.path.join(temp, "whole.stl")
            total = done = 0
            n = len(self.objs)
            acc = self._acc(S)
            with open(whole, "wb") as out:
                for _, items in self._groups():
                    for it in items:
                        self._add(acc, it, dg)
                        done += 1
                        if done % 200 == 0 and done < n:
                            self.text = f"Preparing {done:,} of {plural(n, 'part')}".replace(",", " ")
                            yield done / n
                        if done < n and acc["off"] + acc["faces"] < STL_BATCH:
                            continue
                        expected = self._build(one.data, acc)
                        acc = self._acc(S)
                        self._write(path, vl)
                        with open(path, "rb") as batch:
                            header = batch.read(84)
                            count = int.from_bytes(header[80:], "little")
                            if count != expected or os.fstat(batch.fileno()).st_size != 84 + 50 * count:
                                raise RuntimeError("Blender wrote an incomplete STL")
                            if not out.tell():
                                out.write(header)
                            shutil.copyfileobj(batch, out)
                            total += count
                        os.unlink(path)
                out.seek(80)
                out.write(total.to_bytes(4, "little"))
            os.replace(whole, self.path)

    # -- the steps -----------------------------------------------------------

    def steps(self):
        t0 = time.perf_counter()
        self._tmp = bpy.data.scenes.new(SCENE)
        self._tmp.render.fps = self.scene.render.fps
        self._col = bpy.data.collections.new(SCENE)
        self._tmp.collection.children.link(self._col)
        vl = self._tmp.view_layers[0]
        dg = bpy.context.evaluated_depsgraph_get()
        S = Matrix.Scale(core.scale(self.units), 4)
        n = len(self.objs)
        if self.per_part:                              # one object, its mesh filled again for every part
            names = core.unique_names(o.get(build.PROP_NAME, o.name) for o in self.objs)
            self.folder = core.new_part_folder(self.path)
            one = self._new_object("FR export part")
            one.select_set(True, view_layer=vl)
            for i, (ob, name) in enumerate(zip(self.objs, names)):
                self._fill(one.data, [ob], dg, S)
                path = os.path.join(self.folder, name + ".stl")
                self._write(path, vl)
                self.files.append(path)
                if i % 20 == 0:
                    self.text = f"Writing {i + 1:,} of {n:,} files".replace(",", " ")
                    yield (i + 1) / n
            self.ms["write"] = (time.perf_counter() - t0) * 1000.0
            yield 1.0
            return
        if self.fmt == "STL" and n > PER_PART_MAX:
            yield from self._large_stl(dg, S, vl)
            self.files.append(self.path)
            self.ms["write"] = (time.perf_counter() - t0) * 1000.0
            yield 1.0
            return
        if n <= PER_PART_MAX:                          # one object per part: the part names are kept
            names = core.unique_names(o.get(build.PROP_NAME, o.name) for o in self.objs)
            for i, (ob, name) in enumerate(zip(self.objs, names)):
                self._copy(ob, dg, S, name).select_set(True, view_layer=vl)
                if i % 50 == 0:
                    self.text = f"Preparing {i + 1:,} of {plural(n, 'part')}".replace(",", " ")
                    yield 0.5 * (i + 1) / n
        else:                                          # one object per subassembly (Blender's clean-up of 11,000
            groups = self._groups()                    # temporary objects took 48 s on the stress model)
            names = core.unique_names(g for g, _ in groups)
            done = 0
            for (g, items), name in zip(groups, names):
                ob = self._new_object(name)
                acc = self._acc(S)
                for it in items:
                    self._add(acc, it, dg)
                    done += 1
                    if done % 200 == 0:
                        self.text = f"Preparing {done:,} of {plural(n, 'part')}".replace(",", " ")
                        yield 0.5 * done / n
                self._build(ob.data, acc)
                ob.select_set(True, view_layer=vl)
        self.ms["prepare"] = (time.perf_counter() - t0) * 1000.0
        t1 = time.perf_counter()
        self.text = "Writing the file"
        yield 0.5
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        self._write(self.path, vl)
        self.files.append(self.path)
        self.ms["write"] = (time.perf_counter() - t1) * 1000.0
        yield 1.0

    def _write(self, path: str, vl) -> None:
        if self.fmt == "GLB":
            self._write_glb(path)
        else:
            with bpy.context.temp_override(scene=self._tmp, view_layer=vl):
                if self.fmt == "STL":
                    res = bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0,
                                                apply_modifiers=False, ascii_format=False)
                else:
                    res = bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, global_scale=1.0,
                                                apply_modifiers=False, export_materials=True, export_uv=False,
                                                path_mode="STRIP", export_animation=False)
            if "FINISHED" not in res:
                raise RuntimeError(f"Blender's {core.TITLES[self.fmt]} exporter stopped")
        if not os.path.isfile(path):
            raise RuntimeError(f"Blender's {core.TITLES[self.fmt]} exporter wrote nothing")
        if self.fmt != "STL":
            clean_names(path)

    def _write_glb(self, path: str) -> None:
        """Blender's glTF exporter sets the window's scene to the one it exports (and back): a temporary scene there
        crashed it. So the export's collection hangs in the project's scene for this one call (no redraw happens in
        between) and the exporter writes only that collection."""
        _gltf_on()
        self.scene.collection.children.link(self._col)
        try:
            res = bpy.ops.export_scene.gltf(filepath=path, collection=self._col.name, export_format="GLB",
                                            export_image_format="NONE", export_apply=False,
                                            export_animations=False, export_cameras=False,
                                            export_lights=False, export_extras=False, export_texcoords=False)
        finally:
            self.scene.collection.children.unlink(self._col)
        if "FINISHED" not in res:
            raise RuntimeError("Blender's glTF exporter stopped")

    def run(self) -> str:
        try:
            for _ in self.steps():
                pass
            return self.finish()
        finally:
            self.cleanup()

    def finish(self) -> str:
        return core.summary(self.fmt, len(self.objs), len(self.files), self.units, self.path, self.folder)

    def cleanup(self) -> None:
        """Remove everything made for the export in one go (``batch_remove``: one by one took minutes for 11,000
        objects on the stress model)."""
        ids = []
        for group in (self._made, self._meshes, list(self._mats.values())):
            for idb in group:
                try:
                    idb.name                           # still there?
                    ids.append(idb)
                except ReferenceError:
                    pass
        self._made, self._meshes, self._mats = [], [], {}
        if self._col is not None:
            try:
                for sc in bpy.data.scenes:
                    if sc.collection.children.get(self._col.name) is not None:
                        sc.collection.children.unlink(self._col)
                ids.append(self._col)
            except ReferenceError:
                pass
            self._col = None
        if self._tmp is not None:
            try:
                self._tmp.name
                ids.append(self._tmp)
            except ReferenceError:
                pass
            self._tmp = None
        if ids:
            bpy.data.batch_remove(ids)


def _gltf_on() -> None:
    """Blender's glTF add-on (a core add-on, on by default; a factory start in a test may lack it)."""
    try:
        bpy.ops.export_scene.gltf.get_rna_type()
    except (AttributeError, KeyError, RuntimeError):
        import addon_utils
        addon_utils.enable("io_scene_gltf2", default_set=True)


# ---------------------------------------------------------------------------
# the operator
# ---------------------------------------------------------------------------

def _redraw(context) -> None:
    wm = getattr(context, "window_manager", None)
    for win in getattr(wm, "windows", []) or []:
        for area in win.screen.areas:
            area.tag_redraw()


def _status(context, text) -> None:
    try:
        context.workspace.status_text_set(text)
    except (AttributeError, RuntimeError):
        pass


def _fmt_changed(self, context):
    self.units = core.DEFAULT_UNITS[self.fmt]
    self.filter_glob = "*" + core.EXT[self.fmt]
    if self.fmt != "STL":
        self.per_part = False


def default_path(scene) -> str:
    name = "model"
    try:
        from . import render
        folder = render.default_output_dir(scene)
    except Exception:  # noqa: BLE001
        folder = ""
    if bpy.data.filepath:
        name = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
        folder = folder or os.path.dirname(bpy.data.filepath)
    return os.path.join(folder or os.path.expanduser("~"), name + ".stl")


class FRESING_OT_export_mesh(bpy.types.Operator):
    """Saves the model – or what is selected – as a mesh file for another program: STL (3D printing, CAD), OBJ or
    glTF (.glb), with the looks' colours for OBJ and glTF. Only what the view shows goes in. Pick the file, then the
    format, what and the units on the right of the file window"""

    bl_idname = "fresing.export_mesh"
    fr_try_gate = "writes the model out to a file"  # task 0777
    bl_label = "Export mesh"
    bl_options = {"REGISTER"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.stl", options={"HIDDEN"})
    check_existing: BoolProperty(default=True, options={"HIDDEN"})
    fmt: EnumProperty(name="Format", items=[(f, core.TITLES[f], core.HELP[f]) for f in core.FORMATS],
                      default="STL", update=_fmt_changed,
                      description="The kind of file: STL (no colours), OBJ or glTF (.glb, with the looks' colours)")
    what: EnumProperty(name="What", items=[
        ("SELECTION", "Selection", "What is selected in the view (a part, a subassembly, a model or several): its "
                                   "shown parts"),
        ("MODEL", "Whole model", "Every shown part of every model in the project")],
        default="SELECTION", description="The selection or the whole model; hidden and left-out parts stay out")
    units: EnumProperty(name="Units", items=[
        ("MM", "mm", "The file counts in millimetres (what CAD and 3D-printing programs expect)"),
        ("M", "m", "The file counts in metres (what 3D programs and web viewers expect)")],
        default="MM", description="What one unit in the file is: STL is in mm by default, glTF in m")
    per_part: BoolProperty(name="One file per part", default=False,
                           description="STL only: one file per part in a folder named after the file, instead of one "
                                       "file with every part")
    modal_run: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"})

    _timer = None
    _gen = None
    _job = None

    @classmethod
    def poll(cls, context):
        return context.scene is not None and not STATE["running"]

    def check(self, context):
        new = core.with_ext(self.filepath, self.fmt) if self.filepath else self.filepath
        if new != self.filepath:
            self.filepath = new
            return True
        return False

    def invoke(self, context, event):
        if not context.selected_objects:
            self.what = "MODEL"
        why = why_not(context, self.what)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        self.modal_run = True
        self.filter_glob = "*" + core.EXT[self.fmt]
        self.filepath = core.with_ext(STATE.get("last") or default_path(context.scene), self.fmt)
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = False
        col = layout.column()
        col.label(text="Format")
        col.prop(self, "fmt", expand=True)
        col.separator()
        col.label(text="What")
        col.row().prop(self, "what", expand=True)
        n = len(objects(context, self.what))
        sub = col.row()
        sub.enabled = False
        sub.label(text=plural(n, "shown part"))
        col.separator()
        col.label(text="Units")
        col.row().prop(self, "units", expand=True)
        row = col.row()
        row.enabled = self.fmt == "STL"
        row.prop(self, "per_part")
        col.separator()
        hint = col.column()
        hint.enabled = False
        hint.label(text="Only shown parts go in.")
        hint.label(text="No pictures: OBJ / glTF get colours only.")

    def execute(self, context):
        why, objs = _checked_objects(context, self.what)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        path = self.filepath or default_path(context.scene)
        self._job = Job(context, objs, self.fmt, self.units, path, self.per_part)
        STATE["last"] = self._job.path
        if not self.modal_run or context.window is None:
            try:
                msg = self._job.run()
            except Exception as exc:  # noqa: BLE001 - say what went wrong
                self.report({"ERROR"}, f"The mesh could not be exported: {exc}")
                return {"CANCELLED"}
            STATE["ms"] = dict(self._job.ms)
            return self._done(context, msg)
        self._gen = self._job.steps()
        STATE.update(running=True, progress=0.0, text="Export mesh: starting")
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.01, window=context.window)
        wm.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _done(self, context, msg: str):
        from . import pattern                   # task 0798
        note = pattern.left_out_line(context.scene, "the file")
        msg += f". {note}" if note else ""
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}

    def _stop(self, context) -> None:
        STATE["running"] = False
        STATE["progress"] = 0.0
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        if self._job is not None:
            STATE["ms"] = dict(self._job.ms)
            self._job.cleanup()
        _status(context, None)
        _redraw(context)

    def modal(self, context, event):
        if longjob.swallow_undo(self, context, event, "mesh export"):
            return {"RUNNING_MODAL"}
        if event.type == "ESC":
            self._gen.close()
            self._stop(context)
            context.scene.fresing.last_message = "The mesh export was cancelled (a file already written stays)"
            self.report({"INFO"}, "Mesh export cancelled")
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        try:
            while time.perf_counter() - t0 < TICK:
                STATE["progress"] = next(self._gen)
            STATE["text"] = f"Export mesh: {self._job.text} ({int(STATE['progress'] * 100)} %) – Esc cancels"
            _status(context, STATE["text"])
        except StopIteration:
            msg = self._job.finish()
            self._stop(context)
            return self._done(context, msg)
        except Exception as exc:  # noqa: BLE001 - never leave it "running"
            self._gen.close()
            self._stop(context)
            self.report({"ERROR"}, f"The mesh export failed: {exc}")
            return {"CANCELLED"}
        _redraw(context)
        return {"RUNNING_MODAL"}


def menu_line(layout) -> None:
    """The File menu's line (``ui_topbar`` in Full access's File > Export, ``quiet`` in the quiet File menu)."""
    layout.operator_context = "INVOKE_DEFAULT"
    layout.operator(FRESING_OT_export_mesh.bl_idname, text="Export mesh…", icon="EXPORT")


CLASSES = (FRESING_OT_export_mesh,)
