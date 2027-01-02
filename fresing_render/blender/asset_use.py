"""Use an item of the asset picker (task 0508): per kind, touching only what it adds.

* **360° photo** – the background becomes "360° photo" with it: a Fresing photo by its setting ``fresing:<id>``
  (0361), a file by its path – its picture is **packed into the project once** (every saved scene that names the same
  file uses that one picture) and stamped ``fr_lib``. A library by address hands Blender a ``.blend`` with a World:
  its packed photo is written once beside the download and used as a file.
* **Environment** – a built-in is the Background choice; a ``.blend`` (its one collection) is appended once and shown
  by ONE instance empty "FR environment" at (0, 0, floor height) in the collection "FR Environment" – a second replaces
  the first; a built hall / sea goes to Sky, so the two never overlap.
* **Prop** – a built-in is Add prop's work; a ``.blend``'s objects go into a collection of their own, shown by ONE
  instance empty in "FR Props" (``fr_prop`` = "LIBRARY", its box in ``fr_box``), put beside the model on the camera's
  side by 0362's ``props_place``. **The scale check** names a size that cannot be right for what it is ("This looks
  100 × too big for a pallet – make it 1:1?") – it never scales by itself; ``make_true_size`` does, on the user's click.
* **Material** – 0273's ``material_picker.apply`` (a library's material as a Blender material entry ``lib:…``).

Every placed datablock carries ``fr_lib`` (0507's stamp: source, licence, may travel) – the travel check (0512) reads
it. Nothing here walks the model's objects: the floor height and the model's cached box only.
"""

from __future__ import annotations

import os

import bpy

from ..core import asset_picker as AP
from ..core import libraries as core
from . import libraries

KEY = "fr_asset_key"                  # on an appended collection / instance: the picker item it came from
ENV_COLLECTION = "FR Environment"
ENV_EMPTY = "FR environment"
LIB_PROP = "LIBRARY"                  # ``fr_prop`` of a library prop's instance empty
LAST: dict = {"scale": None}          # the last placed prop's scale check: {"object", "factor", "text"}


def _side(item) -> dict:
    """The facts ``fr_lib`` gets: the item's own (address, kept, own), else a plain file of the user's."""
    if item.sidecar:
        return item.sidecar
    return core.sidecar(item.name, item.kind, item.source if item.source in core.BY_KEY else core.OWN)


def _stamp(idbs, item) -> None:
    if item.builtin:
        return
    side = _side(item)
    for idb in idbs:
        try:
            core.stamp(idb, side)
            idb[KEY] = item.key
        except (TypeError, AttributeError, KeyError):
            pass


def note_used(item) -> None:
    """The item first in the user's last used of its kind (the panels' strips) – never in the project."""
    if not libraries.usable():
        return
    try:
        libraries.save(core.note_used(libraries.state(), item.kind, item.key))
    except OSError as exc:
        print("Fresing Render: the last used list was not written:", exc)


_AI_SAID: list = []                          # what the last append changed of this project's AI level (task 0781)


def use(context, item, at=None) -> str:
    """Use ``item`` in the scene of ``context``. Returns a one-line report; ValueError / OSError with a plain
    sentence when it cannot be used. ``at`` (props, task 0927): the place it was clicked to, a matrix."""
    if not item.on_pc:
        raise ValueError(f"\"{item.name}\" is not on this PC yet – it downloads first.")
    fn = {"hdri": use_photo, "environment": use_environment, "prop": use_prop, "material": use_material}[item.kind]
    _AI_SAID.clear()
    text = fn(context, item) if at is None else use_prop(context, item, at)
    if _AI_SAID:
        text = f"{text}. {_AI_SAID.pop()}"
    note_used(item)
    return text


# ---------------------------------------------------------------------------------------------- 360° photos


def photo_from_blend(item) -> str:
    """A library's 360° photo comes as a ``.blend`` with a World (Blender's remote libraries hold only .blend files):
    its environment picture, packed inside, written once beside the download. Returns the photo's path."""
    blend = item.file
    stem = os.path.splitext(blend)[0]
    for ext in (".exr", ".hdr"):
        if os.path.isfile(stem + "_photo" + ext):
            return stem + "_photo" + ext
    before = set(bpy.data.worlds), set(bpy.data.images), set(bpy.data.node_groups)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.worlds = list(src.worlds)
    try:
        img = None
        for w in [w for w in bpy.data.worlds if w not in before[0]]:
            for n in (w.node_tree.nodes if w.node_tree else ()):
                if n.type == "TEX_ENVIRONMENT" and n.image is not None:
                    img = n.image
                    break
            if img is not None:
                break
        if img is None or img.packed_file is None:
            raise ValueError(f"\"{item.name}\" holds no 360° photo packed inside its file.")
        ext = ".hdr" if img.file_format == "HDR" else ".exr"
        out = stem + "_photo" + ext
        tmp = out + f".{os.getpid()}.tmp"
        with open(tmp, "wb") as fh:
            fh.write(img.packed_file.data)
        os.replace(tmp, out)
        return out
    finally:
        new = ([w for w in bpy.data.worlds if w not in before[0]], [i for i in bpy.data.images if i not in before[1]],
               [g for g in bpy.data.node_groups if g not in before[2]])
        for coll in new:
            if coll:
                bpy.data.batch_remove(coll)


def use_photo(context, item) -> str:
    from . import world
    scene = context.scene
    s = scene.fresing
    if item.builtin:
        code_id = world.photo_id(item.code)
        if not world.photo_brought(code_id, scene):
            from . import assets
            raise ValueError("This Fresing photo could not be brought into the project: "
                             + (assets.note() or "the Fresing assets pack was not found"))
        value = item.code
    else:
        path = item.file
        if path.lower().endswith(".blend"):
            path = photo_from_blend(item)
        if not os.path.isfile(path):
            raise ValueError(f"The photo file is not there any more: {path}")
        value = path
    if s.background != "HDRI":
        s.background = "HDRI"
    if s.hdri_path != value:
        s.hdri_path = value
    if not item.builtin:
        img = world._load_hdri(value, scene)
        if img is not None:
            if img.packed_file is None:
                img.pack()                       # one picture per project, kept inside it (opens on any PC)
            if item.source == "address":
                _stamp([img], item)
            elif core.read_stamp(img) is None:
                _stamp([img], item)
    return f"Background: the 360° photo \"{item.name}\""


# ---------------------------------------------------------------------------------------------- appending


def _append(blend: str, coll: str, names=None) -> list:
    """Append datablocks of ``coll`` ("collections" / "objects") from ``blend`` – all, or those named. Returns them."""
    if not os.path.isfile(blend):
        raise ValueError(f"The file is not there any more: {blend}")
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        have = list(getattr(src, coll))
        want = [n for n in have if names is None or n in names]
        if not want and names is not None:
            want = have[:1] if coll == "collections" else have
        setattr(dst, coll, want)
    got = [x for x in getattr(dst, coll) if x is not None]
    if not got:
        raise ValueError(f"{os.path.basename(blend)} holds no {coll[:-1]} to use.")
    from . import ai_level
    _AI_SAID[:] = [s for s in (ai_level.bring_along(blend),) if s]          # a customer's project used as a prop
    return got


def pack_images(objs) -> int:
    """Task 0509: the pictures the appended objects' materials read from files (a Poly Haven model's ``textures/``
    folder beside its .blend) packed into the project, so it opens on a PC without that folder. Returns how many."""
    seen, n = set(), 0
    stack = []
    for ob in objs:
        for slot in getattr(ob, "material_slots", ()):
            if slot.material is not None and slot.material.node_tree is not None:
                stack.append(slot.material.node_tree)
    while stack:
        nt = stack.pop()
        if nt.name_full in seen:
            continue
        seen.add(nt.name_full)
        for node in nt.nodes:
            img = getattr(node, "image", None)
            if img is not None and img.packed_file is None and img.source == "FILE" and img.filepath:
                try:
                    img.pack()
                    n += 1
                except RuntimeError as exc:          # a picture that is not there: the prop shows without it
                    print("Fresing Render: a picture was not packed:", img.name, exc)
            sub = getattr(node, "node_tree", None)
            if sub is not None:
                stack.append(sub)
    return n


def _found(coll_name: str, item):
    for c in getattr(bpy.data, coll_name):
        if c.get(KEY) == item.key and c.get("fr_asset_sha", "") == (item.sha256 or ""):
            return c
    return None


def _floor(scene) -> float:
    from . import surroundings
    try:
        return float(surroundings.floor_height(scene))
    except Exception:  # noqa: BLE001
        return 0.0


def _bounds(objs) -> tuple:
    """(lo, hi) of the objects' meshes in their (collection) space – read once, as appended."""
    import numpy as np
    from mathutils import Vector
    pts = []
    for ob in objs:
        if ob.type == "MESH" and ob.data is not None and len(ob.data.vertices):
            co = np.zeros(len(ob.data.vertices) * 3, np.float32)
            ob.data.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)
            M = np.array(_world_of(ob))
            co = (M[:3, :3] @ co.T).T + M[:3, 3]
            pts.append(co.min(axis=0))
            pts.append(co.max(axis=0))
        else:
            pts.append(np.array(_world_of(ob).translation))
    if not pts:
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    a = np.array(pts)
    return Vector(a.min(axis=0)), Vector(a.max(axis=0))


def _world_of(ob):
    """An appended object's place as stored (its parents' matrices multiplied; nothing is evaluated yet)."""
    M = ob.matrix_basis.copy()
    p = ob
    while p.parent is not None:
        M = p.parent.matrix_basis @ p.matrix_parent_inverse @ M
        p = p.parent
    return M


def _scene_collection(scene, name: str):
    from . import surroundings
    return surroundings._collection(scene, name)


# ---------------------------------------------------------------------------------------------- environments


def remove_environments(scene) -> int:
    """Take the library environment(s) out of the scene (their collections go when nothing else uses them)."""
    col = bpy.data.collections.get(ENV_COLLECTION)
    if col is None:
        return 0
    olds = [ob for ob in col.objects if ob.get(KEY)]
    insts = [ob.instance_collection for ob in olds if ob.instance_collection is not None]
    if olds:
        bpy.data.batch_remove(olds)
    gone = [c for c in insts if c.users == 0 or (c.users == 1 and c.use_fake_user)]
    for c in gone:
        c.use_fake_user = False
    gone = [c for c in gone if c.users == 0]
    if gone:
        bpy.data.batch_remove(gone)
    return len(olds)


def use_environment(context, item) -> str:
    from ..core import surroundings as env
    scene = context.scene
    s = scene.fresing
    if item.builtin:
        if s.background != item.code:
            s.background = item.code
        remove_environments(scene)
        return f"Surroundings: {item.name}"
    coll = _found("collections", item)
    if coll is None:
        names = [item.name] if item.source == "address" else None
        coll = _append(item.file, "collections", names)[0]
        pack_images(list(coll.all_objects))
        coll[KEY] = item.key
        coll["fr_asset_sha"] = item.sha256 or ""
        _stamp([coll] + list(coll.all_objects), item)
    remove_environments(scene)
    if s.background in env.BUILT:
        from . import props
        with props.keep_look():                  # task 0834f: not the user's click on a background
            s.background = "SKY"                 # the built hall / sea goes: the two never overlap
    holder = _scene_collection(scene, ENV_COLLECTION)
    ob = bpy.data.objects.new(f"{ENV_EMPTY} {item.name}"[:63], None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = coll
    ob.location = (0.0, 0.0, _floor(scene))
    ob.hide_select = True                        # the room is not clicked by mistake while picking parts
    holder.objects.link(ob)
    _stamp([ob], item)
    from . import surroundings
    surroundings.ensure(scene, s)                # task 0638: the open ground makes way for the place's own floor
    return f"Surroundings: {item.name} (its floor under the machine)"


# ---------------------------------------------------------------------------------------------- props


def prop_collection(item):
    """A library prop's collection "FR lib <name>" – appended once (its objects, pictures packed), its foot in the
    middle of its bottom (``instance_offset``), stamped ``fr_lib`` with its key and size. Task 0628b: the plants scatter
    it as it is (``maker_scatter.add_prop_layer``), so the stamp stays on what renders."""
    coll = _found("collections", item)
    if coll is None:
        objs = _append(item.file, "objects")     # a library's asset file holds that one asset: all its objects
        pack_images(objs)                        # task 0509: pictures beside the file (Poly Haven's) go inside
        coll = bpy.data.collections.new(f"FR lib {item.name}"[:63])
        for ob in objs:
            coll.objects.link(ob)
        lo, hi = _bounds(objs)
        coll.instance_offset = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
        coll[KEY] = item.key
        coll["fr_asset_sha"] = item.sha256 or ""
        coll["fr_size"] = list(hi - lo)
        _stamp([coll] + objs, item)
    return coll


def use_prop(context, item, at=None):
    """``at`` = where it stands (task 0927); None: beside the machine, the camera makes room."""
    scene = context.scene
    from . import props_place, surroundings
    if not scene.fresing.props_visible:
        scene.fresing.props_visible = True
    if item.builtin:
        ob = surroundings.add_prop(scene, item.code, at)
        moved = _put(scene, ob, at)
        LAST["scale"] = None
        _select(context, ob)
        return f"Added {item.name}" + (": the camera moved back so it is in the picture" if moved else "")
    coll = prop_collection(item)
    size = list(coll.get("fr_size", (1.0, 1.0, 1.0)))
    ob = bpy.data.objects.new(item.name[:63], None)
    ob.instance_type = "COLLECTION"
    ob.instance_collection = coll
    ob.empty_display_size = 0.2
    surroundings._collection(scene, surroundings.PROPS_COLLECTION).objects.link(ob)
    ob[surroundings.PROP_TAG] = LIB_PROP
    ob[props_place.BOX] = [-size[0] / 2, -size[1] / 2, 0.0, size[0] / 2, size[1] / 2, size[2]]
    _stamp([ob], item)
    ob.location = (0.0, 0.0, _floor(scene) if at is None else 0.0)
    moved = _put(scene, ob, at)
    show = scene.fresing.props_visible
    ob.hide_render = ob.hide_viewport = not show
    _select(context, ob)
    real = item.size_m or tuple(size)
    factor, text = core.scale_check(item.name, item.tags, real)
    LAST["scale"] = {"object": ob.name, "factor": factor, "text": text} if text else None
    out = f"Added {item.name} at its own size ({AP.size_text(real)})"
    if text:
        out += f". {text}"
    elif moved:
        out += ": the camera moved back so it is in the picture"
    return out


def _put(scene, ob, at) -> bool:
    """Its place. True = the camera moved for it (never for a place the user clicked)."""
    from . import props_place
    if at is None:
        return props_place.place(scene, ob)
    ob.matrix_world = at
    return False


def _select(context, ob) -> None:
    try:
        for other in context.selected_objects:
            other.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
    except (RuntimeError, AttributeError, ReferenceError):
        pass


def make_true_size(scene, name: str, factor: float) -> bool:
    """The user's click on "make it 1:1": the prop scaled by 1 / ``factor`` (about its foot on the floor)."""
    ob = scene.objects.get(name)
    if ob is None or not factor or factor == 1.0:
        return False
    k = 1.0 / factor
    ob.scale = (ob.scale[0] * k, ob.scale[1] * k, ob.scale[2] * k)
    box = ob.get("fr_box")
    if box is not None:
        ob["fr_box"] = list(box)                 # the box is in the prop's own space: the scale carries it
    LAST["scale"] = None
    return True


# ---------------------------------------------------------------------------------------------- materials


def use_material(context, item) -> str:
    from . import material_picker as MP
    g = MP.current_group(context)
    if g is None:
        raise ValueError("Pick a group in 3 Looks first")
    MP.library_entries()
    e = MP.find(context.scene, MP.library_key(item.key))
    if e is None:
        raise ValueError(f"\"{item.name}\" is not there any more")
    MP.apply(context, g, e)
    return f"{g.name}: {item.name}"
