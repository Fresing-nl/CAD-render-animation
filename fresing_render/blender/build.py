"""Turn a render cache (tree.json + meshes.npz) into Blender objects.

* every unique part becomes one mesh datablock, shared by all its copies
* every assembly becomes an empty; parts are parented to it
* every object carries a stable ID (``fr_uid``) for re-import and rules: the path of names in the CAD file.
  The same STEP imported twice (task 0056) would give both copies the same IDs, so a copy whose IDs are taken
  gets a scope in front of all of them (``~2/TEST.CRANE#1/COVER#1``), kept on its root (``fr_uid_scope``) and
  through model updates. The first copy, and every project with one copy per model, keep their IDs.
"""

from __future__ import annotations

import json
import os
import re
import time

import bpy
import numpy as np
from mathutils import Matrix

from ..core import axis_radii, part_hash, ral

PROP_UID = "fr_uid"
PROP_NAME = "fr_name"
PROP_KIND = "fr_kind"          # "assembly" | "part"
PROP_COLOR = "fr_color"        # '#RRGGBB' from CAD or ''
PROP_CAD_MATERIAL = "fr_cad_material"  # material/appearance name from the CAD file or ''
PROP_GROUP = "fr_group"        # material group name
PROP_ROOT = "fr_root"          # set on the model root empty
PROP_SOURCE = "fr_source"      # STEP path on the root
PROP_IMPORTED = "fr_imported"  # when the model was imported (seconds; task 0291: the first one names the project)
PROP_LOCKED = "fr_locked"      # subassembly locked (moves with parent only)
PROP_EXCLUDED = "fr_excluded"  # hidden for good (clean-up)
PROP_INSTANCE = "fr_instance"  # occurrence name in the CAD file (e.g. "Frame:1"), may be ''
PROP_MADE_NAME = "fr_made_name"  # a mesh file's part whose name the reader made ("Node 3", "Weldment 2"; task 0139)
PROP_CAD_BASIS = "fr_cad_basis"    # local matrix from the CAD file (16 floats)
PROP_REST_BASIS = "fr_rest_basis"  # local matrix with no free move applied (changes when a joint carries it)
PROP_CAD_PARENT = "fr_cad_parent"  # CAD parent, set while a joint carries the object
PROP_UID_SCOPE = "fr_uid_scope"    # on a model root: the scope in front of its part IDs ('' = none, task 0056)
PROP_SPLIT = "fr_split"            # task 0760: on the sub-assembly a part of several bodies became – how many parts
BODY_FACES = "fr_body_faces"       # task 0760: on a body's mesh – the part's CAD faces it took, in its own order
_SCOPE_RE = re.compile(r"^(~\d+/)+")  # never "@": joints.PartLookup

MODEL_KINDS = ("assembly", "part")
# a cylinder's empties (task 0013): frame on the barrel pin, barrel (aims), rod (slides), rod pin, telescopic stage
CYLINDER_KINDS = ("cyl_frame", "cyl_barrel", "cyl_rod", "cyl_pin", "cyl_stage")
# a mechanism's empties (task 0014): its frame on the input pin, one per link it moves
LINKAGE_KINDS = ("mech_frame", "mech_link")
# empties the app inserts: not part of the CAD structure
JOINT_KINDS = ("joint_frame", "joint") + CYLINDER_KINDS + LINKAGE_KINDS


def mat_to_list(m) -> list[float]:
    return [float(m[r][c]) for r in range(4) for c in range(4)]


def list_to_mat(values) -> Matrix:
    v = list(values)
    return Matrix([v[0:4], v[4:8], v[8:12], v[12:16]])


def get_mat(ob, key: str, default=None) -> Matrix | None:
    v = ob.get(key)
    if v is None or len(v) != 16:
        return default
    return list_to_mat(v)


BASIS_GEN = [0]                    # task 0551b: goes up at every write of a CAD / rest place (kept plans ask it)


def set_mat(ob, key: str, m) -> None:
    ob[key] = mat_to_list(m)
    if key in (PROP_CAD_BASIS, PROP_REST_BASIS):
        BASIS_GEN[0] += 1


def cad_basis(ob) -> Matrix:
    m = get_mat(ob, PROP_CAD_BASIS)
    return m if m is not None else ob.matrix_basis.copy()


def rest_basis(ob) -> Matrix:
    m = get_mat(ob, PROP_REST_BASIS)
    return m if m is not None else cad_basis(ob)


def ensure_bases(scene) -> int:
    """Store the current matrices as the CAD ones for model objects that have none yet (joints, cylinders, copies
    and model updates call it before they need them; task 0350b: no longer run at every open).

    Only for objects that are still in their CAD parent (no joint was ever added)."""
    n = 0
    for ob in scene.objects:
        if ob.get(PROP_KIND) in MODEL_KINDS and PROP_CAD_BASIS not in ob and PROP_CAD_PARENT not in ob:
            set_mat(ob, PROP_CAD_BASIS, ob.matrix_basis)
            set_mat(ob, PROP_REST_BASIS, ob.matrix_basis)
            n += 1
    return n


def logical_parent(ob):
    """Parent in the CAD structure (skips the empties a joint inserts)."""
    p = ob.get(PROP_CAD_PARENT)
    if isinstance(p, bpy.types.Object):
        return p
    p = ob.parent
    while p is not None and p.get(PROP_KIND) in JOINT_KINDS:
        p = p.parent
    return p


def _new_mesh(name: str, pos: np.ndarray, nrm: np.ndarray, tri: np.ndarray) -> bpy.types.Mesh:
    """A triangle mesh. Points and corners go straight into the attributes "position" and ".corner_vert" (task 0366:
    about 6 x faster than ``vertices.foreach_set("co")`` / ``loops.foreach_set("vertex_index")``, same mesh)."""
    me = bpy.data.meshes.new(name)
    n_v = len(pos)
    n_t = len(tri)
    me.vertices.add(n_v)
    if n_v:                                    # (an empty mesh has no "position" yet)
        me.attributes["position"].data.foreach_set("vector",
                                                   np.ascontiguousarray(pos, dtype=np.float32).reshape(-1))
    me.loops.add(n_t * 3)
    if n_t:
        me.attributes[".corner_vert"].data.foreach_set("value",
                                                       np.ascontiguousarray(tri, dtype=np.int32).reshape(-1))
    me.polygons.add(n_t)                       # (its loop starts are not set by add: below)
    me.polygons.foreach_set("loop_start", np.arange(0, n_t * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    if nrm is not None and len(nrm) == n_v:
        try:
            attr = me.attributes.new("custom_normal", "FLOAT_VECTOR", "POINT")
            attr.data.foreach_set("vector", np.ascontiguousarray(nrm, dtype=np.float32).reshape(-1))
        except Exception:
            # older Blender: classic custom split normals
            me.normals_split_custom_set_from_vertices([tuple(v) for v in nrm])
    me.materials.append(None)
    return me


MESH_KEY = "fr_mesh_key"        # task 0324: the mesh's key (core/part_hash.blender_key) …
MESH_OF = "fr_mesh_of"          # … and the name it was made under: a copy of it (milling's own mesh) has another


def mesh_pool(objs) -> dict:
    """{mesh key: [meshes]} of the part meshes of ``objs`` a model update may give the new revision (task 0324):
    meshes the build made, under the name they were made with. A copy of one (the milled workpiece's, a renamed one) is
    left out. Two parts of the same shape (PLATE A, PLATE B) have the same key: each keeps its own mesh by its name."""
    pool: dict = {}
    seen: set = set()
    for ob in objs:
        me = ob.data if ob.type == "MESH" else None
        if me is None or ob.get(PROP_KIND) != "part" or getattr(me, "library", None) is not None:
            continue
        key = me.get(MESH_KEY)
        if isinstance(key, str) and key and me.get(MESH_OF) == me.name and me.as_pointer() not in seen:
            seen.add(me.as_pointer())
            pool.setdefault(key, []).append(me)
    return pool


def _take_from_pool(pool: dict, key: str, name: str):
    """An old mesh of this key – the one of this name (``name`` or ``name.001`` …) first – taken out of the pool."""
    meshes = pool.get(key) if key else None
    if not meshes:
        return None
    pick = next((m for m in meshes if m.name == name or m.name.rsplit(".", 1)[0] == name), meshes[0])
    meshes.remove(pick)
    return pick


def _same_mesh(me, pos: np.ndarray, n_tris: int) -> bool:
    """Does the Blender mesh ``me`` hold exactly these points and as many triangles as the cache (what ``_new_mesh``
    would make)? Its key already says it was made from the same cache mesh; this catches a mesh changed since."""
    try:
        if len(me.vertices) != len(pos) or len(me.polygons) != n_tris or len(me.loops) != 3 * n_tris:
            return False
        co = np.empty(len(pos) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        return bool(np.array_equal(co, np.asarray(pos, dtype=np.float32).reshape(-1)))
    except Exception:
        return False


def _set_uv(me, uv: np.ndarray, tri: np.ndarray) -> None:
    """UVs per corner from UVs per point (a mesh model's, task 0117): the layer "UVMap"."""
    if len(uv) != len(me.vertices) or len(tri) != len(me.polygons):
        return
    layer = me.uv_layers.new(name="UVMap")
    if layer is None:
        return
    layer.data.foreach_set("uv", uv[tri.reshape(-1)].astype(np.float32).reshape(-1))


def _matrix(rows) -> Matrix:
    return Matrix(rows) if rows else Matrix.Identity(4)


def load_cache(cache_dir: str):
    with open(os.path.join(cache_dir, "tree.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    arrays = np.load(os.path.join(cache_dir, "meshes.npz"))
    return info, arrays


def scoped(uid: str, scope: str) -> str:
    """A part ID with a model's scope in front (``scope`` '' leaves it as it is)."""
    return f"{scope}{uid}" if scope else uid


def unscoped(uid: str) -> str:
    """A part ID without its model's scope: the path of names in the CAD file."""
    return _SCOPE_RE.sub("", uid or "", count=1)


def uid_scope(root) -> str:
    """The scope in front of the part IDs of the model under ``root`` ('' for the first copy and old projects)."""
    return str(root.get(PROP_UID_SCOPE, "") or "") if root is not None else ""


def used_uids(objs=None, but=None) -> set:
    """Part IDs in use by models in the project (every scene); ``but``: leave out the model under this root."""
    objs = bpy.data.objects if objs is None else objs
    memo: dict = {}
    return {ob.get(PROP_UID) for ob in objs if ob.get(PROP_KIND) in MODEL_KINDS and ob.get(PROP_UID)
            and (but is None or model_root_of(ob, memo) != but)}


def free_scope(uids, used: set) -> str:
    """'' when none of ``uids`` is in ``used``, else the first scope ``~N/`` (N = 2, 3, ...) that makes them all
    free: the same STEP imported a second time gets its own part IDs (task 0056)."""
    uids = list(uids)
    if not used.isdisjoint(uids):
        n = 2
        while True:
            scope = f"~{n}/"
            if not any(scoped(u, scope) in used for u in uids):
                return scope
            n += 1
    return ""


_NUMBERED = re.compile(r"\.\d+$")      # a name Blender reads as "base.number" ("ISO 4762 M24 x 60 - 12.9")


class _Names:
    """Task 0345 (hunt 10 row 7): Blender reads a name ending in ".<digits>" as a base and a number, so a second
    "ISO 4762 M24 x 60 - 12.9" became "… - 12.001" (the grade gone). Such a name, when taken, is asked for as
    "<name>.001": Blender then counts on from the whole name ("… - 12.9.002"). The taken names are read once."""

    def __init__(self, coll):
        self.coll = coll
        self.taken: set | None = None

    def __call__(self, name: str) -> str:
        if not _NUMBERED.search(name or ""):
            return name
        if self.taken is None:
            self.taken = set(self.coll.keys())
        return f"{name}.001" if name in self.taken else name

    def made(self, name: str) -> None:
        if self.taken is not None:
            self.taken.add(name)


class Prepared:
    """A build up to its objects (task 0345): the cache read, the scope chosen and every mesh made or taken from the
    old revision; ``make_objects`` makes the objects. A model update first pairs the nodes with the old objects
    (``node_obs``) and then makes objects only for the nodes it does not keep."""

    def __init__(self, cache_dir, info, arrays, nodes, scope, plan, merge, mesh_blocks, reused, used, t_start,
                 t_meshes):
        self.cache_dir, self.info, self.arrays, self.nodes = cache_dir, info, arrays, nodes
        self.scope, self.plan, self.merge = scope, plan, merge
        self.mesh_blocks, self.reused, self.used = mesh_blocks, reused, used
        self.t_start, self.t_meshes = t_start, t_meshes
        self.meshes_meta = info["meshes"]
        self.src_name = os.path.splitext(os.path.basename(info.get("source", "Model")))[0]
        self.n_roots = sum(1 for n in nodes if n["parent"] < 0)
        from ..importer.runner import unread_ids
        ids = unread_ids(info)                       # task 0983: the nodes of parts the mesher could not read
        self.unread = {i for i, n in enumerate(nodes) if n["kind"] == "part" and n["mesh"] in ids} if ids else set()


def build(cache_dir: str, collection: bpy.types.Collection | None = None, progress=None,
          scope: str | None = None, taken: set | None = None, reuse: dict | None = None,
          link: bool = True, merge: int = 0, split: dict | None = None) -> bpy.types.Object:
    """Create objects for a cache. Returns the root empty of the model.

    ``merge`` (task 0341): 0 = every part its own object; N = every sub-assembly at level N (1: right under the model)
    becomes ONE object, its parts kept as face sets of kind "member" (one material slot each, see ``merged.py``).

    ``link`` False: the new collection is not put in the scene yet (the caller does). ``reuse`` (a model update, task
    0324): {mesh key: mesh} of the old revision (``mesh_pool``); a part whose key is
    there and whose points and triangle count are exactly the cache's takes that mesh instead of a new one (each old
    mesh once). LAST_TIMES["reused"] says how many.

    Part IDs get a scope in front when they are taken by a model already in the project (task 0056; ``taken``:
    the IDs in use, default every model's). ``scope``: the one to keep when its IDs are free (a model update gives
    the new revision the old one's); ``None`` = a new import: '' unless taken."""
    prep = prepare(cache_dir, progress=progress, scope=scope, taken=taken, reuse=reuse, merge=merge, split=split)
    return make_objects(prep, collection=collection, progress=progress, link=link)


class Outline:
    """What pairing two revisions reads of a mesh, without making one in the project (task 1000g): how many triangles,
    and its box as ``vertices.foreach_get`` would give its points (the two corners)."""

    class _Corners:
        def __init__(self, box):
            self.box = box

        def __len__(self) -> int:
            return 0 if self.box is None else 2

        def foreach_get(self, _what, out) -> None:
            out[:] = np.asarray(self.box, dtype=np.float32).reshape(-1)

    def __init__(self, meta: dict, arrays, mid: int):
        self.axes = [v for a in meta.get("axes", ()) for v in a]
        self.arrays, self.mid = arrays, mid
        box = meta.get("bbox")
        if not box:
            pos = np.asarray(arrays[f"p{mid}"], dtype=np.float32).reshape(-1, 3)
            box = [pos.min(axis=0), pos.max(axis=0)] if len(pos) else None
        self.vertices = self._Corners(box)
        self.polygons = range(int(meta.get("tris") or 0))

    def as_pointer(self) -> int:
        return id(self)


def _finish_steps(steps):
    while True:
        try:
            next(steps)
        except StopIteration as end:
            return end.value


class StagedImport:
    """Build a new STEP model off scene in small batches on Blender's main thread.

    Track only IDs we create. Escape can discard the entire batch even if
    objects were made in name order and have not yet been parented.
    """
    def __init__(self, folder, merge, split):
        self.created = set()
        self.steps = self._build(folder, merge, split)
        self.root = self.collection = None

    def _build(self, folder, merge, split):
        prep = yield from _prepare_steps(folder, merge=merge, split=split, created=self.created)
        self.collection = bpy.data.collections.new(prep.src_name)
        self.created.add(self.collection)
        self.root = yield from _object_steps(prep, self.collection, link=False, created=self.created)

    def advance(self, budget=.045):
        until = time.perf_counter() + budget
        while True:
            if next(self.steps, None) is None:
                if self.root is None:
                    raise RuntimeError("The file has no parts to place")
                return True
            if time.perf_counter() >= until:
                return False

    def discard(self):
        self.steps.close()
        if self.created:
            bpy.data.batch_remove(self.created)
            self.created.clear()

    def link(self, scene, folder):
        self.root["fr_cache"] = folder
        scene.collection.children.link(self.collection)
        self.created.clear()
        return self.root


def prepare(cache_dir: str, progress=None, scope: str | None = None, taken: set | None = None,
            reuse: dict | None = None, merge: int = 0, split: dict | None = None, outlines: bool = False) -> Prepared:
    return _finish_steps(_prepare_steps(cache_dir, progress, scope, taken, reuse, merge, split, outlines))


def _prepare_steps(cache_dir, progress=None, scope=None, taken=None, reuse=None, merge=0, split=None,
                   outlines=False, created=None):
    """The first half of ``build`` (task 0345): read the cache, choose the scope, make or take every mesh.

    ``outlines`` (task 1000g): nothing is made in the project – ``mesh_blocks`` holds an ``Outline`` per part (how many
    triangles, its box), enough to pair the parts with (the look ahead before a model update).

    ``split`` (task 0760): {"all": split every part of several bodies, "names": {part name: True / False}} – those parts
    become sub-assemblies with a part per body (``core/bodies.py``); None / {} = every part as the file has it."""
    t_start = time.perf_counter()
    info, arrays = load_cache(cache_dir)
    nodes = without_hidden(info["nodes"], info)           # task 0341: parts hidden inside others (confirmed)
    if split and (split.get("all") or split.get("names")) and info.get("source_kind") != "mesh":
        from ..core import bodies
        nodes, metas, arrays = bodies.split(nodes, info["meshes"], arrays, bool(split.get("all")),
                                            split.get("names") or {})
        if metas is not info["meshes"]:
            info = dict(info, meshes=metas)
    meshes_meta = info["meshes"]
    src_name = os.path.splitext(os.path.basename(info.get("source", "Model")))[0]
    n_roots = sum(1 for n in nodes if n["parent"] < 0)
    ids = [n["uid"] for n in nodes] + ([src_name] if n_roots > 1 else [])
    taken = used_uids() if taken is None else taken
    if scope is None or any(scoped(u, scope) in taken for u in ids):
        scope = free_scope(ids, taken)

    # ---- meshes (one per unique part) ------------------------------------------
    from . import faces
    mesh_blocks: dict[int, bpy.types.Mesh] = {}
    plan = merge_plan(nodes, merge, n_roots) if merge and info.get("source_kind") != "mesh" else None
    in_merged = {k for mem in plan.members.values() for k in mem} if plan is not None else set()
    used = {n["mesh"] for i, n in enumerate(nodes) if n["kind"] == "part" and n["mesh"] >= 0 and i not in in_merged}
    part_colours: dict[int, dict] = {}          # colours of the copies of each part: faces in it need no set
    for n in nodes:
        if n["kind"] == "part" and n.get("color"):
            c = part_colours.setdefault(n["mesh"], {})
            c[tuple(n["color"])] = c.get(tuple(n["color"]), 0) + 1
    if outlines:
        blocks = {mid: Outline(meshes_meta[mid], arrays, mid) for mid in used if f"p{mid}" in arrays}
        return Prepared(cache_dir, info, arrays, nodes, scope, plan, merge, blocks, 0, used, t_start, time.perf_counter())
    total = max(1, len(used))
    file_mats = []
    if info.get("materials"):                   # a mesh model's own materials (task 0117)
        from . import mesh_import
        file_mats = mesh_import.make_materials(info, cache_dir)
    reused = 0
    reuse = {k: list(v) for k, v in (reuse or {}).items()}
    mesh_name = _Names(bpy.data.meshes)
    for k, mid in enumerate(sorted(used)):
        key = f"p{mid}"
        if key not in arrays:
            continue
        meta = meshes_meta[mid]
        cols = part_colours.get(mid)
        bkey = part_hash.blender_key(meta.get("key") or "", meta.get("palette") or [],
                                     max(cols, key=cols.get) if cols else None) if f"u{mid}" not in arrays else ""
        old = _take_from_pool(reuse, bkey, meta["name"] or f"Part {mid}")
        if old is not None and _same_mesh(old, arrays[key], int(meta.get("tris") or 0)):
            mesh_blocks[mid] = old                  # unchanged: the old revision's mesh, with all that is on it
            reused += 1
            continue
        me = _new_mesh(mesh_name(meta["name"] or f"Part {mid}"), arrays[key], arrays[f"n{mid}"], arrays[f"t{mid}"])
        if created is not None:
            created.add(me)
        mesh_name.made(me.name)
        if bkey:
            me[MESH_KEY] = bkey
            me[MESH_OF] = me.name
        if f"u{mid}" in arrays:                 # a mesh model's UVs (task 0117)
            _set_uv(me, arrays[f"u{mid}"], arrays[f"t{mid}"])
        fm = meta.get("file_material")
        if isinstance(fm, int) and 0 <= fm < len(file_mats) and file_mats[fm] is not None:
            me["fr_file_material"] = file_mats[fm].name
        if meta.get("faces") is not None and meta.get("body_of") is not None:
            from . import idprops                # task 0760: the part's CAD faces this body took, in its order
            idprops.store_array(me, BODY_FACES, meta["faces"], dtype=np.int32)
        if meta.get("axes"):
            # round faces of the part, for picking joint axes with a click
            me["fr_axes"] = [v for ax in meta["axes"] for v in ax]
            me["fr_axis_faces"] = meta.get("axis_faces", [])
            radii = axis_radii.checked(meta.get("axis_faces", []), meta.get("axis_radii"))
            if radii is not None:                # task 0608: each round face's own radius
                me[axis_radii.KEY] = radii
        if f"f{mid}" in arrays:
            # CAD faces (for picking whole faces) and faces painted in the CAD file
            faces.cad_sets(me, arrays[f"f{mid}"], arrays[f"c{mid}"] if f"c{mid}" in arrays else None,
                           meta.get("palette") or [], meta.get("palette_names") or [],
                           max(cols, key=cols.get) if cols else None)
        mesh_blocks[mid] = me
        if created is not None and k % 8 == 0:
            yield True
        if progress and k % 25 == 0:
            progress(k / total * 0.7, f"Creating part {k + 1} of {total}")
    prep = Prepared(cache_dir, info, arrays, nodes, scope, plan, merge, mesh_blocks, reused, used, t_start,
                    time.perf_counter())
    if any(isinstance(m, dict) and m.get("bodies") for m in meshes_meta):
        from . import bodies                    # task 0760: how many bodies a part has (the right-click reads it)
        bodies.mark_meshes(prep)
    return prep


def node_matrix(n: dict) -> Matrix:
    return _matrix(n.get("matrix"))


_IDENTITY = Matrix.Identity(4)
_BLENDER_NUMBER = re.compile(r"\.\d+$")


def _new_object(name: str, data, ob_name: _Names) -> bpy.types.Object:
    ob = bpy.data.objects.new(ob_name(name), data)
    ob_name.made(ob.name)
    return ob


def _new_objects(nodes, mesh_blocks, keep, ob_name, created):
    """{node index: its new object}, made in the order of their names (task 1000g): Blender keeps its objects sorted by
    name and walks that list from the end to a new one's place, so names in the order of the tree cost more and more
    (25,000 parts: 3.0 s instead of 1.0). Names that differ only in a number at the end (".001") keep the tree's order
    among each other, so every object gets the very name it had before."""
    todo = [i for i, n in enumerate(nodes) if i not in keep]
    names = [nodes[i]["name"] for i in todo]
    if len(todo) < 2 or any(not n or len(n.encode("utf-8")) > 200 for n in names):
        return {}                                     # (a name Blender gives or cuts itself: as they come)
    bases = {n: _BLENDER_NUMBER.sub("", n) for n in set(names)}
    todo.sort(key=lambda i: (bases[nodes[i]["name"]].lower(), bases[nodes[i]["name"]]))
    made = {}
    for k, i in enumerate(todo):
        n = nodes[i]
        made[i] = _new_object(n["name"], mesh_blocks.get(n["mesh"]) if n["kind"] == "part" else None, ob_name)
        if created is not None:
            created.add(made[i])
            if k % 250 == 0:
                yield True
    return made


def _stands(ob, basis: Matrix) -> bool:
    """Task 1000g: does ``ob`` stand at ``basis`` already (the place exactly, the turn as Blender gives it back)? Every
    place written again puts a notice in Blender's queue, and each object or mesh deleted later in the same call walks
    that whole queue (25,000 parts, 7,500 of another shape: three quarters of the update)."""
    m = ob.matrix_basis
    if m.translation != basis.translation:
        return False
    return all(abs(a - b) <= 5e-7 for u, v in zip(m.to_3x3(), basis.to_3x3()) for a, b in zip(u, v))


def make_objects(prep: Prepared, collection: bpy.types.Collection | None = None, progress=None, link: bool = True,
                 keep: dict | None = None) -> bpy.types.Object:
    return _finish_steps(_object_steps(prep, collection, progress, link, keep))


def _object_steps(prep, collection=None, progress=None, link=True, keep=None, created=None):
    """The second half of ``build`` (task 0345): the objects. ``keep`` (a model update): {node index: old object} –
    that object is used for the node instead of a new one and given the node's IDs, names, colour, place and parent
    (``adopt``); ``keep["root"]``: the old model root, when the file has several top shapes (the root is made then).
    Its mesh, slots, looks, modifiers, hidden state and the rest of its work stay as they are."""
    info, nodes, plan, scope = prep.info, prep.nodes, prep.plan, prep.scope
    keep = keep or {}
    src_name = prep.src_name
    if collection is None:
        collection = bpy.data.collections.new(src_name)
        if link:                                # a model update links it once the old model is taken apart (0324)
            bpy.context.scene.collection.children.link(collection)

    from . import faces
    merged_meshes: dict = {}
    read = _Arrays(prep.arrays)                        # a merged mesh reads each part's arrays once (npz reads per call)
    ob_name = _Names(bpy.data.objects)
    # ---- objects ----------------------------------------------------------------
    objects: list = []
    root_obj = None
    made = (yield from _new_objects(nodes, prep.mesh_blocks, keep, ob_name, created)) if plan is None else {}
    for i, n in enumerate(nodes):
        if plan is not None and plan.owner[i] >= 0 and plan.owner[i] != i and i not in plan.kept:
            objects.append(None)                       # inside a merged sub-assembly: no object of its own
            continue
        ob = keep.get(i)
        if ob is not None:
            pass                                       # task 0345: the old object stays
        elif plan is not None and i in plan.members:
            ob = _merged_object(n, plan, i, nodes, prep.meshes_meta, read, merged_meshes, scope)
        elif n["kind"] == "part":
            data = prep.mesh_blocks.get(n["mesh"])
            ob = made.get(i) or _new_object(n["name"], data, ob_name)
            if data is not None:
                faces.link_slots(ob)
        else:
            ob = made.get(i) or _new_object(n["name"], None, ob_name)
            ob.empty_display_type = "PLAIN_AXES"
            ob.empty_display_size = 0.02
            ob[PROP_LOCKED] = True
        if created is not None:
            created.add(ob)
            if plan is not None and i in plan.members:
                created.add(ob.data)
        ob[PROP_UID] = scoped(n["uid"], scope)
        ob[PROP_NAME] = n["name"]
        ob[PROP_KIND] = "part" if plan is not None and i in plan.members else n["kind"]
        ob[PROP_COLOR] = ral.rgb_to_hex(n["color"]) if n.get("color") else ""
        ob[PROP_CAD_MATERIAL] = n.get("material") or ""
        ob[PROP_INSTANCE] = n.get("instance", "") or ""
        if n.get("made_name"):
            ob[PROP_MADE_NAME] = True
        elif PROP_MADE_NAME in ob:
            del ob[PROP_MADE_NAME]
        if n.get("split"):                             # task 0760: a part split into its bodies (how many)
            ob[PROP_SPLIT] = int(n["split"])
        elif PROP_SPLIT in ob:
            del ob[PROP_SPLIT]
        parent = None
        if plan is not None and i in plan.kept:        # a weld body inside a merged sub-assembly: on its object
            parent, basis = objects[plan.owner[i]], Matrix(plan.rel[i].tolist())
        else:
            if n["parent"] >= 0:
                parent = objects[n["parent"]]
            basis = _matrix(n.get("matrix"))
        if i in keep:
            if ob.parent is not parent:
                ob.parent = parent
            if ob.matrix_parent_inverse != _IDENTITY:
                ob.matrix_parent_inverse = Matrix.Identity(4)
        elif parent is not None:
            ob.parent = parent
        if i not in keep or not _stands(ob, basis):
            ob.matrix_basis = basis
        set_mat(ob, PROP_CAD_BASIS, ob.matrix_basis)
        set_mat(ob, PROP_REST_BASIS, ob.matrix_basis)
        if i not in keep:
            collection.objects.link(ob)
        objects.append(ob)
        if root_obj is None and n["parent"] < 0:
            root_obj = ob
        if created is not None and i % 150 == 0:
            yield True
        if progress and i % 200 == 0:
            progress(0.7 + 0.3 * i / max(1, len(nodes)), "Placing parts")

    roots = [ob for ob, n in zip(objects, nodes) if n["parent"] < 0 and ob is not None]
    if len(roots) > 1:
        # several top-level shapes: put them under one model empty
        root_obj = keep.get("root")
        if root_obj is None:
            root_obj = bpy.data.objects.new(src_name, None)
            if created is not None:
                created.add(root_obj)
            root_obj.empty_display_size = 0.05
            collection.objects.link(root_obj)
        else:
            root_obj.matrix_basis = Matrix.Identity(4)
        for ob in roots:
            if ob.parent is not root_obj:
                ob.parent = root_obj
        set_mat(root_obj, PROP_CAD_BASIS, root_obj.matrix_basis)
        set_mat(root_obj, PROP_REST_BASIS, root_obj.matrix_basis)
        root_obj[PROP_INSTANCE] = ""
        root_obj[PROP_KIND] = "assembly"
        root_obj[PROP_UID] = scoped(src_name, scope)
        root_obj[PROP_NAME] = src_name
    if root_obj is not None and info.get("source_kind") == "mesh":
        from . import mesh_import
        mesh_import.take_root_info(root_obj, info)
    if root_obj is not None:
        root_obj[PROP_ROOT] = True
        root_obj[PROP_IMPORTED] = time.time()            # task 0291: the first model names a new project
        root_obj[PROP_UID_SCOPE] = scope
        root_obj[PROP_SOURCE] = info.get("source", "")
        root_obj["fr_cache"] = prep.cache_dir
        root_obj["fr_stats"] = json.dumps(info.get("stats", {}))
        if root_obj not in keep.values():
            root_obj[PROP_LOCKED] = True
    if root_obj is not None and plan is not None:
        root_obj[PROP_MERGE] = int(prep.merge)
    elif root_obj is not None and PROP_MERGE in root_obj:
        del root_obj[PROP_MERGE]                         # a kept root of a model that was merged before
    prep.objects = objects
    LAST_TIMES.clear()
    LAST_TIMES.update(meshes=round(prep.t_meshes - prep.t_start, 2),
                      objects=round(time.perf_counter() - prep.t_meshes, 2),
                      reused=prep.reused, unique=len(prep.used), merged=len(plan.members) if plan is not None else 0,
                      kept=len(keep))
    return root_obj


# ---- task 0341: parts hidden inside others ------------------------------------------------------------------------

def without_hidden(nodes: list, info: dict) -> list:
    """``nodes`` without the parts a stored import leaves out as hidden inside others (``hidden_check``) and the
    assemblies left with no part; parents numbered again, mesh numbers as they are."""
    gone_uids = {r.get("uid", "") for r in info.get("left_out") or [] if r.get("reason") == "hidden"}
    if not gone_uids:
        return nodes
    has_part = [False] * len(nodes)
    keeps = [False] * len(nodes)
    for i in range(len(nodes) - 1, -1, -1):
        n = nodes[i]
        if n["kind"] == "part":
            has_part[i] = True
            keeps[i] = n["uid"] not in gone_uids
        p = n["parent"]
        if p >= 0:
            has_part[p] = has_part[p] or has_part[i]
            keeps[p] = keeps[p] or keeps[i]
    out, new_index = [], {}
    for i, n in enumerate(nodes):
        if (n["kind"] == "part" and not keeps[i]) or (n["kind"] != "part" and has_part[i] and not keeps[i]) \
                or (n["parent"] >= 0 and n["parent"] not in new_index):
            continue
        m = dict(n)
        m["parent"] = new_index.get(n["parent"], -1) if n["parent"] >= 0 else -1
        new_index[i] = len(out)
        out.append(m)
    return out


# ---- task 0341: one object per sub-assembly ------------------------------------------------------------------------

PROP_MERGE = "fr_merge"         # on a model root: the level its sub-assemblies were merged at (none: not merged)


class _Arrays:
    """The cache's arrays, each read from the file once (``np.load`` of an .npz reads at every lookup)."""

    def __init__(self, arrays):
        self.arrays = arrays
        self.names = set(arrays.files) if hasattr(arrays, "files") else set(arrays)
        self.got: dict = {}

    def __contains__(self, key) -> bool:
        return key in self.names

    def __getitem__(self, key):
        got = self.got.get(key)
        if got is None:
            got = self.got[key] = self.arrays[key]
        return got


class MergePlan:
    """Which nodes a merged build puts together. ``owner[i]``: the merged sub-assembly node ``i`` is in (-1: none; a
    merged sub-assembly is its own owner); ``members``: {merged node: [its part nodes, in file order]}; ``rel[i]``: the
    matrix of node ``i`` in its merged sub-assembly's coordinates; ``kept``: weld bodies inside a merged sub-assembly
    and the parts of their weldment, kept as parts of their own (Welds lists or leaves them out as without merging)."""

    def __init__(self, n: int):
        self.owner = [-1] * n
        self.members: dict = {}
        self.rel: dict = {}
        self.kept: set = set()


def merge_plan(nodes: list, level: int, n_roots: int) -> MergePlan | None:
    """The merge of every sub-assembly at ``level`` (1 = right under the model: the children of a single top
    assembly, or the top nodes when the file has several). None when no sub-assembly is at that level."""
    from ..core.weld_cad import weld_name
    depth_of = [0] * len(nodes)
    for i, n in enumerate(nodes):
        depth_of[i] = 0 if n["parent"] < 0 else depth_of[n["parent"]] + 1
    target = level if n_roots == 1 else level - 1
    plan = MergePlan(len(nodes))
    for i, n in enumerate(nodes):
        p = n["parent"]
        m = np.array(n.get("matrix") or np.eye(4), dtype=np.float64).reshape(4, 4)
        if p >= 0 and plan.owner[p] >= 0:
            plan.owner[i] = plan.owner[p]
            plan.rel[i] = plan.rel[p] @ m
        elif n["kind"] == "assembly" and depth_of[i] == target and (target > 0 or n_roots > 1):
            plan.owner[i] = i
            plan.rel[i] = np.eye(4)
            plan.members[i] = []
            continue
        else:
            continue
        if n["kind"] == "part":
            if weld_name(n.get("name") or ""):
                plan.kept.add(i)
            elif n.get("mesh", -1) is not None and n.get("mesh", -1) >= 0:
                plan.members[plan.owner[i]].append(i)
    weldments = {nodes[k]["parent"] for k in plan.kept}            # a weldment's parts stay parts too: the welds
    for r, mem in plan.members.items():                            # from the CAD file are found between them
        keep = [k for k in mem if nodes[k]["parent"] in weldments]
        if keep:
            plan.kept.update(keep)
            plan.members[r] = [k for k in mem if k not in set(keep)]
    for r in [r for r, mem in plan.members.items() if not mem]:     # nothing to put together: stays an assembly
        del plan.members[r]
        for i, o in enumerate(plan.owner):
            if o == r:
                plan.owner[i] = -1
        plan.kept = {k for k in plan.kept if plan.owner[k] >= 0}
    return plan if plan.members else None


def _merged_object(n: dict, plan: MergePlan, i: int, nodes: list, meshes_meta: list, arrays, cache: dict,
                   scope: str):
    """The object of a merged sub-assembly: one mesh of every member's triangles in the sub-assembly's coordinates
    (shared by the copies of an identical sub-assembly), a face set and a material slot per member and per member's
    painted faces; ``merged.MEMBERS`` keeps each member's ID, name, colour and material for the sorting."""
    from . import faces, merged
    members = plan.members[i]
    key = tuple((nodes[k]["mesh"], tuple(np.round(plan.rel[k], 7).reshape(-1)), tuple(nodes[k].get("color") or ()))
                for k in members)
    me = cache.get(key)
    if me is None:
        me = _merged_mesh(n.get("name") or "Merged", [(nodes[k], plan.rel[k]) for k in members], meshes_meta,
                          arrays)
        cache[key] = me
    ob = bpy.data.objects.new(n["name"], me)
    faces.link_slots(ob)
    recs = []
    for k in members:
        m = nodes[k]
        p = m["parent"]
        recs.append({"uid": scoped(m["uid"], scope), "name": m["name"],
                     "color": ral.rgb_to_hex(m["color"]) if m.get("color") else "",
                     "mat": m.get("material") or "", "inst": m.get("instance", "") or "",
                     "asm": nodes[p]["name"] if p >= 0 and nodes[p]["kind"] == "assembly" else ""})
    merged.set_members(ob, recs)
    return ob


def _merged_mesh(name: str, members: list, meshes_meta: list, arrays) -> bpy.types.Mesh:
    from . import faces
    pos_all, nrm_all, tri_all, starts_all = [], [], [], [0]
    axes_all, axis_faces_all, sets, cad_sets = [], [], [], []
    radii_all: list | None = []                       # task 0608: None once a member has none
    v_off = t_off = f_off = 0
    for k, (node, rel) in enumerate(members):
        mid = node["mesh"]
        if f"p{mid}" not in arrays:
            continue
        pos = np.asarray(arrays[f"p{mid}"], dtype=np.float64)
        nrm = np.asarray(arrays[f"n{mid}"], dtype=np.float64)
        tri = np.asarray(arrays[f"t{mid}"], dtype=np.int64)
        R, t = rel[:3, :3], rel[:3, 3]
        pos_all.append(pos @ R.T + t)
        nn = nrm @ np.linalg.inv(R)                   # normals: the inverse transpose (any scale)
        nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
        nrm_all.append(nn)
        if np.linalg.det(R) < 0:                      # a mirrored placement: the faces keep pointing out
            tri = tri[:, ::-1]
        tri_all.append(tri + v_off)
        starts = np.asarray(arrays[f"f{mid}"], dtype=np.int64) if f"f{mid}" in arrays else np.array([0, len(tri)])
        if len(starts) < 2 or starts[-1] != len(tri):
            starts = np.array([0, len(tri)])
        n_faces = len(starts) - 1
        starts_all.extend((starts[1:] + t_off).tolist())
        sets.append({"key": f"m:{k}", "kind": "member", "member": k, "group": "",
                     "faces": list(range(f_off, f_off + n_faces))})
        meta = meshes_meta[mid]
        for ax in meta.get("axes") or []:
            o = rel @ np.array([ax[0], ax[1], ax[2], 1.0])
            d = R @ np.array(ax[3:6])
            axes_all.append([float(o[0]), float(o[1]), float(o[2]), float(d[0]), float(d[1]), float(d[2]),
                             float(ax[6])])
        af = meta.get("axis_faces") or []
        a_off = len(axes_all) - len(meta.get("axes") or [])
        for j in range(0, len(af) - 2, 3):
            axis_faces_all.extend((int(af[j]) + t_off, int(af[j + 1]), int(af[j + 2]) + a_off))
        own = axis_radii.checked(af, meta.get("axis_radii"))
        if radii_all is not None and own is not None:
            radii_all.extend(own)
        elif len(af) >= 3:
            radii_all = None
        palette = meta.get("palette") or []
        if f"c{mid}" in arrays and palette and n_faces:
            face_colour = np.asarray(arrays[f"c{mid}"])[starts[:-1]]
            own = node.get("color")
            names = meta.get("palette_names") or []
            for pi, rgb in enumerate(palette):
                if own is not None and all(abs(a - b) <= faces.COLOUR_TOLERANCE for a, b in zip(rgb, own)):
                    continue
                hit = np.flatnonzero(face_colour == pi)
                if not len(hit):
                    continue
                hexcol = ral.rgb_to_hex(rgb)
                cad_sets.append({"key": f"cad:{hexcol}:{k}", "kind": "cad", "member": k, "color": hexcol,
                                 "look": (names[pi] if pi < len(names) else "") or "", "group": "",
                                 "faces": (hit + f_off).tolist()})
        v_off += len(pos)
        t_off += len(tri)
        f_off += n_faces
    if pos_all:
        me = _new_mesh(name, np.concatenate(pos_all), np.concatenate(nrm_all), np.concatenate(tri_all))
    else:
        me = _new_mesh(name, np.zeros((0, 3)), None, np.zeros((0, 3), dtype=np.int64))
    me[faces.PROP_STARTS] = starts_all
    me[faces.MERGED_MESH] = True
    if axes_all:
        me["fr_axes"] = [v for ax in axes_all for v in ax]
        me["fr_axis_faces"] = axis_faces_all
        if radii_all is not None and len(radii_all) == len(axis_faces_all) // 3:
            me[axis_radii.KEY] = radii_all
    faces._write(me, sets + cad_sets)
    return me


LAST_TIMES: dict = {}           # the last build's seconds: meshes (with reading the cache), objects (task 0324)


def model_roots(scene=None) -> list[bpy.types.Object]:
    scene = scene or bpy.context.scene
    return [ob for ob in scene.objects if ob.get(PROP_ROOT)]


def iter_parts(scene=None):
    scene = scene or bpy.context.scene
    for ob in scene.objects:
        if ob.get(PROP_KIND) == "part" and ob.type == "MESH":
            yield ob


def parent_assembly(ob) -> bpy.types.Object | None:
    p = logical_parent(ob)
    while p is not None and p.get(PROP_KIND) != "assembly":
        p = logical_parent(p)
    return p


def path_of(ob) -> str:
    """The part's path of names in the CAD file (rules match on it): the same for every copy of a model."""
    return unscoped(ob.get(PROP_UID, ob.name))


def mesh_id(me) -> tuple:
    """What to keep something worked out from a mesh under. Not its ``session_uid`` alone: a library part's mesh is written
    again in place when its size changes (task 0859a; a new mesh costs 1.6 s in a project of 25,000 parts) and gets a new
    name each time – so the pair is never the same for two shapes, and Ctrl+Z brings the old pair back with the old shape."""
    return me.session_uid, me.name


HOLD = "FR on part"             # task 0859a: the Child Of that fixes a library part (``parts.py``) to a part of a machine


def held_on(ob):
    """The part of a machine this model root is fixed to (a library part, task 0859a), or None."""
    c = ob.constraints.get(HOLD) if ob is not None and len(ob.constraints) else None
    return c.target if c is not None else None


def above(ob):
    """What carries ``ob``: its parent, and for a model fixed to a part of a machine that part (task 0859a)."""
    return ob.parent if ob.parent is not None else held_on(ob)


def model_root_of(ob, memo: dict | None = None):
    """The model root above ``ob`` in the CAD structure (``None`` when it has none)."""
    chain = []
    p = ob
    while p is not None:
        if memo is not None and p.name in memo:
            root = memo[p.name]
            break
        chain.append(p)
        if p.get(PROP_ROOT):
            root = p
            break
        p = logical_parent(p)
    else:
        root = None
    if memo is not None:
        for c in chain:
            memo[c.name] = root
    return root


BOUNDS_CAD = "fr_bounds_cad"           # on a part: the model's size counts its CAD shape, not what is drawn (0081)
PROP_SCENERY = "fr_scenery"             # on a model and its objects: scenery round the machine (task 0166: the demo's
#                                         wind park, km across): not counted in the model's size, so the floor, the
#                                         sea, vessel motion's hull and the cameras still measure the machine


def without_scenery(objs) -> list:
    """``objs`` without scenery objects (``PROP_SCENERY``) – unless there is nothing else (the scenery's own size)."""
    objs = list(objs)
    if not any(ob.get(PROP_SCENERY) for ob in objs):
        return objs
    rest = [ob for ob in objs if not ob.get(PROP_SCENERY)]
    return rest or objs


def world_bounds(objs) -> tuple:
    """(min, max) world-space corners of the given mesh objects (fast, uses bound boxes). Scenery objects count only
    when nothing else is given (``without_scenery``, task 0166).

    Task 0366: in NumPy – each mesh's box is read once (copies share it; an object with modifiers has its own), and
    every box is turned into the world at once: the world box of a box with centre c and half-size e under a matrix
    (R, t) is R c + t ± |R| e, the same as turning its 8 corners."""
    objs = without_scenery(objs)
    boxes: dict = {}
    lo_hi: list = []
    mats: list = []
    for ob in objs:
        if ob.type != "MESH" or ob.data is None:
            continue
        me = ob.data
        cad = bool(ob.get(BOUNDS_CAD)) and len(me.vertices) > 0
        key = (me.as_pointer(), True) if cad else (me.as_pointer(), False) if not ob.modifiers else None
        box = boxes.get(key) if key is not None else None
        if box is None:
            if cad:
                # drawn somewhere else than its CAD shape and changing per frame (a cable into the sea, a CPS set
                # riding on it, task 0081): the model's size is measured by the CAD shape
                co = np.empty(len(me.vertices) * 3, dtype=np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3).astype(np.float64)
            else:
                co = np.array(ob.bound_box, dtype=np.float64).reshape(-1, 3)
            box = (co.min(axis=0), co.max(axis=0))
            if key is not None:
                boxes[key] = box
        lo_hi.append(box)
        mats.append(ob.matrix_world)
    if not mats:
        return np.zeros(3), np.ones(3)
    m = np.array(mats, dtype=np.float64).reshape(-1, 4, 4)
    lo = np.array([b[0] for b in lo_hi])
    hi = np.array([b[1] for b in lo_hi])
    centre = np.einsum("nij,nj->ni", m[:, :3, :3], (lo + hi) / 2) + m[:, :3, 3]
    half = np.einsum("nij,nj->ni", np.abs(m[:, :3, :3]), (hi - lo) / 2)
    mins = (centre - half).min(axis=0)
    maxs = (centre + half).max(axis=0)
    if not (np.isfinite(mins).all() and np.isfinite(maxs).all()):
        return np.zeros(3), np.ones(3)
    return mins, maxs


def put_on_floor_centred(scene, root) -> tuple:
    """Task 0342 (the import settings' "Put the model on the floor, centred"): the middle of the model's box over the
    scene's centre, its lowest point on the floor (``place.put_on_floor``). The place becomes the model's own (its rest
    basis): a pose, Build or "back to the file place" keep it. Returns the move (x, y, z) in metres."""
    from . import place
    bpy.context.view_layer.update()
    memo: dict = {}
    parts = [ob for ob in iter_parts(scene) if model_root_of(ob, memo) == root]
    lo, hi = world_bounds(without_scenery(parts)) if parts else (None, None)
    dx = dy = 0.0
    if lo is not None and hi is not None:
        dx, dy = -(lo[0] + hi[0]) / 2.0, -(lo[1] + hi[1]) / 2.0
        root.matrix_basis = Matrix.Translation((float(dx), float(dy), 0.0)) @ root.matrix_basis
        bpy.context.view_layer.update()
    dz = place.put_on_floor(scene, [root])
    set_mat(root, PROP_REST_BASIS, root.matrix_basis)
    return float(dx), float(dy), dz

