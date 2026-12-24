"""The travel check (task 0512, study 0286 pick travel-check): before a project copy or a web 3D page leaves the PC.

* ``items(scene, target)`` – the walk. It looks only at datablocks that carry 0507's stamp ``fr_lib`` (a cheap "is the
  key there" test per datablock – ~12 ms for 100,000 objects, nothing else is read of an unstamped one) and at the
  project's linked library files (their ``asset.json``, a library cache's listing, a Blendkit download folder). The
  rules are ``core/travel_check.py``. Nothing is uploaded, reported or asked on the network.
* ``ask(context, target, op)`` – one call at the top of an export's ``invoke``: when something is listed it opens the
  question (``fresing.travel_ask``: Leave them out · Replace by a grey box · Export anyway (your responsibility)) and
  the export is started again with the answer (its ``travel`` property); nothing listed → no window, no delay.
* ``apply(scene, target, choice)`` – right before the file is written: Leave out hides a model (a page) or keeps it
  out of the copy (a project: unlinked for the moment), a look or picture becomes a plain grey, a 360° photo leaves
  the page (the page draws its own sky); Grey box puts a grey box where a model stood. ``Applied.restore()`` puts
  everything back as it was – the open project never changes.
* ``fresing.save_copy`` – File > Save Copy… with the check (the project copy you send).

Hooked in: ``ops_web3d.py`` (the web 3D page), ``quiet.py`` (File > Save Copy…). The Viewer file (tasks V1–V6) calls
``ask`` / ``apply`` with target ``viewer`` when it exists.
"""

from __future__ import annotations

import os
import time

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import libraries as libcore
from ..core import travel_check as core

KINDS = (("objects", "object"), ("collections", "collection"), ("materials", "material"), ("images", "image"),
         ("worlds", "world"), ("node_groups", "node_group"))
GREY = (0.5, 0.5, 0.5, 1.0)
STAND_IN = "Grey stand-in"
SHOWN_ROWS = 8
LAST: dict = {}                     # target -> the Result the question shows (and the walk's time, for the PC check)
GREY_HOOKS: list = []               # task 0628b: fn(applied, scene, target, item, grey material or None, datablock)
#                                     -> True when it took care of the item (the plants' scattered picker props)


# ---------------------------------------------------------------------------------------------- the walk


def _used(idb) -> bool:
    return (idb.users - (1 if getattr(idb, "use_fake_user", False) else 0)) > 0


def _ref(attr: str, idb) -> tuple:
    lb = getattr(idb, "library", None)
    return (attr, idb.name, lb.filepath if lb is not None else "")


def _page_photo_choice(scene):
    """The surroundings the page takes (None: the page draws only the machine, no photo goes in)."""
    from . import web3d_env
    try:
        return web3d_env.choice(scene)
    except Exception:  # noqa: BLE001
        return None


def _shown_on_page(scene, attr: str, idb, users_of) -> bool:
    if attr == "objects":
        return scene.objects.get(idb.name) == idb and idb.visible_get()
    if attr == "collections":
        return any(ob.visible_get() for ob in idb.all_objects)
    if attr == "worlds":
        return scene.world == idb and _page_photo_choice(scene) is not None
    if attr == "images":
        users = users_of.get(idb, set())
        if any(not isinstance(u, bpy.types.World) for u in users):
            return True                                          # baked into the page's looks
        return bool(users) and _page_photo_choice(scene) is not None
    return _used(idb)


def stamped(scene=None) -> list:
    """(attr, kind, datablock, stamp) of every datablock that carries ``fr_lib`` and is in use."""
    out = []
    for attr, kind in KINDS:
        for idb in getattr(bpy.data, attr):
            if libcore.STAMP not in idb:
                continue
            st = libcore.read_stamp(idb)
            if st is not None and _used(idb):
                out.append((attr, kind, idb, st))
    return out


def items(scene, target: str) -> list:
    """The items the rules look at for ``target``: stamped datablocks the copy or the page holds, and linked files."""
    found = stamped(scene)
    from . import ops_screen_video                   # task 0579b3: the screens' videos kept beside the project (first:
    out = ops_screen_video.travel_items(scene, target)   # an export's message shows the first info lines)
    users_of = {}
    if target != "project":
        imgs = {idb for attr, _k, idb, _s in found if attr == "images"}
        if imgs:
            users_of = bpy.data.user_map(subset=imgs)
    for attr, kind, idb, st in found:
        if target != "project" and not _shown_on_page(scene, attr, idb, users_of):
            continue
        out.append(core.item_of_stamp(idb.name, kind, st, _ref(attr, idb)))
    for lb in bpy.data.libraries:
        if not _used(lb):
            continue
        it = core.item_of_linked_file(lb.name, bpy.path.abspath(lb.filepath), bpy.app.cachedir,
                                      ("libraries", lb.name, ""))
        if it is not None:
            out.append(it)
    from . import maker_plan                         # task 0619: the floor plan under the floor (the company's own)
    plan = maker_plan.travel_item(scene)
    if plan is not None:
        out.append(plan)
    from . import maker_workshop                     # task 0620e: the workshop built in the maker (kept, an info line)
    ws = maker_workshop.travel_item(scene)
    if ws is not None:
        out.append(ws)
    if target == "project":                          # task 0776: the review folder stays beside the project
        from . import review_things
        rv = review_things.travel_item(scene)
        if rv is not None:
            out.append(rv)
    from . import place_fetch                       # task 0863b: a real place's folder and credit
    pl = place_fetch.travel_item(scene)
    if pl is not None:
        out.append(pl)
    return out


def check(scene, target: str) -> core.Result:
    t0 = time.perf_counter()
    res = core.check(items(scene, target), target)
    LAST[target] = res
    LAST["seconds"] = time.perf_counter() - t0
    return res


def summary(res: core.Result, choice: str = "") -> str:
    """One line for the export's message: what was left out / greyed, and the info lines."""
    parts = []
    if res.listed and choice in ("leave", "grey"):
        what = "left out" if choice == "leave" else "replaced by grey"
        parts.append(f"{core.plural(len(res.listed), 'item')} {what} (licence)")
    elif res.listed and choice == "anyway":
        parts.append(f"{core.plural(len(res.listed), 'item')} exported anyway (your responsibility)")
    parts += [f"{r.item.name}: {r.why}" for r in res.info[:2]]
    return "; ".join(parts)


# ---------------------------------------------------------------------------------------------- the question


def ask(context, target: str, op) -> bool:
    """At the top of an export's ``invoke``: True = the question is open (the export stops; the answer starts it
    again with ``travel`` set). False = go on – already answered, nothing listed, or nobody to ask (background)."""
    if getattr(op, "travel", ""):
        return False
    res = check(context.scene, target)
    if not res.asks:
        return False
    if _nobody_to_ask(context):
        print("Fresing Render (travel check):", core.question(res), "– exported as it is (no one to ask)")
        return False
    _open_question(target)
    return True


def _nobody_to_ask(context) -> bool:
    return bpy.app.background or context.window is None


def _open_question(target: str) -> None:
    bpy.ops.fresing.travel_ask("INVOKE_DEFAULT", target=target)


def _go_on(target: str, choice: str) -> None:
    if target == "page":
        bpy.ops.fresing.web3d_export("INVOKE_DEFAULT", travel=choice)
    else:
        bpy.ops.fresing.save_copy("INVOKE_DEFAULT", travel=choice)


class FRESING_OT_travel_ask(bpy.types.Operator):
    """Before a web 3D page or a project copy leaves your PC: shows the assets whose licence does not allow passing
    them on, and asks what to do – leave them out, put a grey box in their place, or export anyway. Your project
    itself does not change"""

    bl_idname = "fresing.travel_ask"
    fr_form = "popup"                 # one question before a page or a project copy leaves the PC: leave out / grey box / export anyway (task 0512)
    bl_label = "Before it leaves your PC"
    bl_options = {"INTERNAL"}

    target: EnumProperty(items=[("page", "Web 3D page", "The web 3D page export"),
                                ("project", "Project copy", "File > Save Copy…"),
                                ("viewer", "Viewer file", "A Viewer file")],
                         options={"HIDDEN", "SKIP_SAVE"})
    choice: EnumProperty(
        name="What to do",
        items=[("leave", core.CHOICE_WORDS["leave"], "They are not in the file you send; your project keeps them"),
               ("grey", core.CHOICE_WORDS["grey"], "A plain grey box stands where a model stood; a look or a picture "
                                                   "becomes plain grey; your project keeps them"),
               ("anyway", core.CHOICE_WORDS["anyway"], "Everything goes in the file as it is – you are responsible "
                                                       "for the licences")],
        default="leave", options={"SKIP_SAVE"})

    def invoke(self, context, event):
        if self.target not in LAST:
            check(context.scene, self.target)
        return context.window_manager.invoke_props_dialog(self, width=560, title="Before it leaves your PC",
                                                          confirm_text="Go on")

    def draw(self, context):
        res = LAST.get(self.target) or core.Result(self.target)
        col = self.layout.column(align=True)
        col.label(text=core.question(res) + ":", icon="ERROR")
        for row in res.listed[:SHOWN_ROWS]:
            col.label(text="  " + core.row_text(row))
        if len(res.listed) > SHOWN_ROWS:
            col.label(text=f"  … and {len(res.listed) - SHOWN_ROWS} more")
        for row in res.info[:2]:
            col.label(text="  " + core.row_text(row), icon="INFO")
        self.layout.separator()
        self.layout.prop(self, "choice", expand=True)
        self.layout.label(text="Your project itself does not change. Nothing is sent or reported anywhere.")

    def execute(self, context):
        _go_on(self.target, self.choice)
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------- leaving out


class Applied:
    """What ``apply`` changed for the moment the file is written; ``restore`` puts it back (newest first)."""

    def __init__(self, res: core.Result | None = None, choice: str = ""):
        self.res = res
        self.choice = choice
        self.no_photo = False
        self._undo: list = []
        self._temp: list = []           # (collection, datablock) made for the moment

    def surroundings(self, ch):
        """The page's surroundings choice – None when a listed 360° photo must stay out (the page draws its sky)."""
        return None if self.no_photo else ch

    def text(self) -> str:
        return summary(self.res, self.choice) if self.res is not None else ""

    def restore(self) -> None:
        while self._undo:
            fn = self._undo.pop()
            try:
                fn()
            except Exception as exc:  # noqa: BLE001 - put back all the rest
                print("Fresing Render (travel check): could not put back", exc)
        while self._temp:
            coll, idb = self._temp.pop()
            try:
                if coll.get(idb.name) == idb:
                    coll.remove(idb)
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render (travel check): could not remove", exc)


def _grey_material(a: Applied):
    mat = bpy.data.materials.new(STAND_IN)
    mat.diffuse_color = GREY
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree is not None else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = GREY
        bsdf.inputs["Roughness"].default_value = 0.6
    a._temp.append((bpy.data.materials, mat))
    return mat


def _stand_in(a: Applied, kind: str, idb):
    """A plain grey datablock of the same kind for the moment (None when the kind has none)."""
    if kind == "material":
        return _grey_material(a)
    if kind == "image":
        img = bpy.data.images.new(STAND_IN, 4, 4)
        img.generated_color = GREY          # a generated grey, which a Save Copy keeps (pixels set by hand are not saved)
        a._temp.append((bpy.data.images, img))
        return img
    if kind == "world":
        w = bpy.data.worlds.new(STAND_IN)
        w.color = GREY[:3]
        a._temp.append((bpy.data.worlds, w))
        return w
    if kind == "node_group":
        ng = bpy.data.node_groups.new(STAND_IN, idb.bl_idname)
        _grey_outputs(ng, idb)                   # task 0632: a terrain slot's group keeps its shader output
        a._temp.append((bpy.data.node_groups, ng))
        return ng
    return None


def _grey_outputs(ng, idb) -> None:
    """A shader group's stand-in gets the same outputs, grey and flat: an empty group would draw black wherever it was
    mixed in (a terrain slot's photo ground, tasks 0632 / 0800)."""
    if idb.bl_idname != "ShaderNodeTree":
        return
    outs = [s for s in idb.interface.items_tree if getattr(s, "in_out", "") == "OUTPUT"]
    if not outs:
        return
    go = ng.nodes.new("NodeGroupOutput")
    bsdf = None
    for s in outs:
        ng.interface.new_socket(s.name, in_out="OUTPUT", socket_type=s.socket_type)
        kind = s.socket_type
        if kind == "NodeSocketShader":
            if bsdf is None:
                bsdf = ng.nodes.new("ShaderNodeBsdfDiffuse")
                bsdf.inputs["Color"].default_value = GREY
            ng.links.new(bsdf.outputs[0], go.inputs[s.name])
        elif kind == "NodeSocketColor":                  # task 0800: a ground gives its colour, not a shader
            go.inputs[s.name].default_value = GREY
        elif s.name == "Normal":                         # (no normal of its own: the surface's)
            geo = ng.nodes.new("ShaderNodeNewGeometry")
            ng.links.new(geo.outputs["Normal"], go.inputs[s.name])
        elif kind == "NodeSocketFloat":
            go.inputs[s.name].default_value = {"Roughness": 0.85, "Height": 0.5}.get(s.name, 0.0)


def _remap(a: Applied, kind: str, idb) -> None:
    tmp = _stand_in(a, kind, idb)
    if tmp is None:
        return
    idb.user_remap(tmp)
    a._undo.append(lambda: tmp.user_remap(idb))


def _corners(objs) -> list:
    from mathutils import Vector
    pts = []
    for ob in objs:
        if ob.type in ("MESH", "CURVE", "SURFACE", "META", "FONT", "VOLUME", "POINTCLOUD", "CURVES"):
            pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        elif ob.type == "EMPTY" and ob.instance_collection is not None:
            pts.append(ob.matrix_world.translation.copy())
    return pts


def _box(a: Applied, name: str, objs, coll, mat) -> None:
    pts = _corners(objs)
    if not pts:
        return
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    if all(hi[i] - lo[i] < 1e-6 for i in range(3)):
        hi = [v + 0.05 for v in hi]
        lo = [v - 0.05 for v in lo]
    v = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(f"{STAND_IN} {name}")
    me.from_pydata(v, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(f"{STAND_IN} {name}", me)
    coll.objects.link(ob)
    a._temp.append((bpy.data.meshes, me))
    a._temp.append((bpy.data.objects, ob))                      # removed first (the list is undone from its end)


def _hide(a: Applied, ob) -> None:
    if not ob.visible_get():
        return
    was = ob.hide_get()
    ob.hide_set(True)
    a._undo.append(lambda: ob.hide_set(was))


def _unlink(a: Applied, ob) -> None:
    """Keeps an object out of the copy: unlinked from its collections (no user = not written), and its own mesh too."""
    for coll in list(ob.users_collection):
        coll.objects.unlink(ob)
        a._undo.append(lambda c=coll: c.objects.link(ob))
    if ob.type == "MESH" and ob.data is not None and ob.data.users == 1:
        orig = ob.data
        tmp = bpy.data.meshes.new(STAND_IN)
        a._temp.append((bpy.data.meshes, tmp))
        ob.data = tmp
        a._undo.append(lambda: setattr(ob, "data", orig))


def _parents_of(coll) -> list:
    out = [c for c in bpy.data.collections if coll.name in c.children and c.children[coll.name] == coll]
    for sc in bpy.data.scenes:
        if coll.name in sc.collection.children and sc.collection.children[coll.name] == coll:
            out.append(sc.collection)
    return out


def _lookup(ref: tuple):
    attr, name, libpath = ref
    for idb in getattr(bpy.data, attr):
        if idb.name == name and (getattr(idb, "library", None).filepath if getattr(idb, "library", None) else
                                 "") == libpath:
            return idb
    return None


def apply(scene, target: str, choice: str) -> Applied:
    """Right before the file is written: Leave out / Grey box for every listed item (the walk is made again – the
    project may have changed since the question). "anyway" or no answer: nothing changes. Call ``restore()`` after."""
    if choice not in ("leave", "grey"):
        res = check(scene, target) if choice == "anyway" else None
        return Applied(res, choice)
    res = check(scene, target)
    a = Applied(res, choice)
    mat = _grey_material(a) if choice == "grey" else None
    try:
        for row in res.listed:
            _apply_one(a, scene, target, row.item, mat)
    except Exception:
        a.restore()
        raise
    return a


def _apply_one(a: Applied, scene, target: str, it: core.Item, mat) -> None:
    if it.kind == "floor_plan":                      # task 0619: no grey box – the plan is simply not in it
        from . import maker_plan
        maker_plan.leave_out(a, scene, target)
        return
    if it.kind == "library":
        lb = bpy.data.libraries.get(it.ref[1])
        objs = [ob for ob in scene.objects if ob.library == lb or (
            ob.instance_collection is not None and ob.instance_collection.library == lb)] if lb else []
        if mat is not None and objs:
            _box(a, it.name, objs, scene.collection, mat)
        for ob in objs:
            _hide(a, ob)
        return
    idb = _lookup(it.ref)
    if idb is None:
        return
    for hook in GREY_HOOKS:
        if hook(a, scene, target, it, mat, idb):
            return
    if it.kind == "object":
        if mat is not None:
            _box(a, idb.name, [idb], (idb.users_collection or [scene.collection])[0], mat)
        _hide(a, idb) if target != "project" else _unlink(a, idb)
    elif it.kind == "collection":
        if mat is not None:
            _box(a, idb.name, list(idb.all_objects), scene.collection, mat)
        if target != "project":
            for ob in idb.all_objects:
                _hide(a, ob)
        else:
            for parent in _parents_of(idb):
                parent.children.unlink(idb)
                a._undo.append(lambda p=parent, c=idb: p.children.link(c))
    elif it.kind in ("image", "world"):
        if target != "project" and (it.kind == "world" or _is_world_photo(idb)):
            a.no_photo = True                   # the page draws its own sky instead of the 360° photo
        _remap(a, it.kind, idb)
    else:
        _remap(a, it.kind, idb)


def _is_world_photo(img) -> bool:
    try:
        users = bpy.data.user_map(subset={img}).get(img, set())
    except Exception:  # noqa: BLE001
        return False
    return any(isinstance(u, bpy.types.World) for u in users)


# ---------------------------------------------------------------------------------------------- File > Save Copy…


class FRESING_OT_save_copy(bpy.types.Operator):
    """Saves a copy of the project to send, e.g. to a client: your open project stays as it is. First it checks
    the assets from outside libraries – one whose licence does not allow passing it on is listed, and you choose to
    leave it out, put a grey box in its place, or save it anyway"""

    bl_idname = "fresing.save_copy"
    fr_try_gate = "writes the project to a file"  # task 0777
    bl_label = "Save Copy"
    bl_options = {"REGISTER"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.blend", options={"HIDDEN", "SKIP_SAVE"})
    check_existing: bpy.props.BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})
    travel: StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        from . import compat
        why = compat.blocked(context.scene)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        if ask(context, "project", self):
            return {"CANCELLED"}
        if not self.filepath:
            here = bpy.data.filepath
            base = os.path.splitext(os.path.basename(here))[0] if here else "Project"
            self.filepath = os.path.join(os.path.dirname(here) if here else os.path.expanduser("~"),
                                         f"{base} copy.blend")
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        from . import compat
        why = compat.blocked(context.scene)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        path = bpy.path.ensure_ext(self.filepath, ".blend")
        if bpy.data.filepath and os.path.normcase(os.path.abspath(path)) == os.path.normcase(
                os.path.abspath(bpy.data.filepath)):
            self.report({"WARNING"}, "Pick another name: a copy cannot be saved over the open project")
            return {"CANCELLED"}
        a = apply(context.scene, "project", self.travel)
        try:
            from . import ground_looks               # task 0800: the ground's pictures are the app's: only a copy
            with ground_looks.taken_along():         # that leaves this PC holds them itself
                bpy.ops.wm.save_as_mainfile(filepath=path, copy=True, check_existing=False)
        except RuntimeError as exc:
            self.report({"ERROR"}, f"The copy could not be saved: {exc}")
            return {"CANCELLED"}
        finally:
            a.restore()
        note = a.text() or summary(LAST.get("project") or core.Result("project"))
        self.report({"INFO"}, f"Saved a copy to {path}" + (f" – {note}" if note else ""))
        return {"FINISHED"}


CLASSES = (FRESING_OT_travel_ask, FRESING_OT_save_copy)
