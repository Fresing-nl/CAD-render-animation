"""Ready-made screens in the scene (task 0579e; the shapes: ``core/screen_models.py``).

**One object per ready-made screen.** A ready-made screen is an app-made part, as a drawn hose is (``drawn.py``):
a mesh part (``fr_kind`` "part"), with no parent, in its own collection ``COLLECTION`` (a model update sets aside only
the collections of the model it replaces, so it never touches these), tagged ``TAG``. Its lit pictures are ordinary
screen items on the object (``Object.fresing_screens``, "this copy only") whose faces are the made mesh's picture
faces – so video, glass, brightness, the start state, the Screens window, the travel check and the keys work exactly
as for a screen on a CAD face (``screens.py``).

**What the project stores** – the choices (``FRScreenModel`` on the object: what, style, diagonal, shape, how it
stands, its turn, the desk's monitors, the wall's columns and rows, one picture or one per screen) and the object's
place (its matrix, kept as its CAD and rest basis so poses and Build put it back there). The mesh is derived: made
again from the choices (``rebuild``) when they change and when a project opens whose mesh was made for other choices or
an older maker (``core.MAKER_VERSION``).

**Why no parent:** a child of a CAD part would be inside that model's tree, which a model update rebuilds; a free part
in its own collection survives Save → Open and any model update as it is. The price: on a part that moves (a door
that opens, the vessel at sea) it stays where it was put (an arm with a joint comes later).

Looks: the body is in the material group ``GROUP`` ("Screens", matt black-grey plastic – the user can change it in
3 Looks); the stand, the dark glass under the picture, the emergency stop, the keys and the desk take the app's own
library looks (no pack needed).
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from mathutils import Matrix, Vector

from ..core import screen_models as core
from ..core import screens as S
from . import build, screens

TAG = "fr_screen_model"                # on the object: True – a ready-made screen
MESH_KEY = "fr_screen_model_key"       # on its mesh: the choices (and maker version) it was made for
AUTO_NAME = "fr_screen_model_name"     # on the object: the name the app gave it (a rename by the user is kept)
COLLECTION = "Ready-made screens"
GROUP = "Screens"
GROUP_LOOK = ("plastic_matte", "RAL 7021")       # black-grey moulded plastic
# the other slots: (material group name for ``materials.ensure_material``, library look, colour)
SLOT_LOOKS = {
    core.STAND_METAL: ("Screen stand", "aluminium_anodized_black", ""),
    core.WINDOW: ("Screen glass", "plastic_gloss", "RAL 9005"),
    core.RED: ("Emergency stop", "plastic_gloss", "RAL 3020"),
    core.YELLOW: ("Emergency stop collar", "plastic_gloss", "RAL 1023"),
    core.KEYS: ("Screen keys", "rubber_black", ""),
    core.DESK_TOP: ("Control desk", "paint_satin", "RAL 7035"),
}

# Explicit numbers: Blender stores an enum by its number (tests/data/compat/fields.json freezes them).
WHAT_ITEMS = [
    ("MONITOR", "Monitor", "One screen you size, in one of five styles", 0),
    ("DESK", "Control desk", "A desk with a sloped console face (a 15.6″ HMI in it) and 2 or 3 monitors on stands", 1),
    ("WALL", "Video wall", "Columns × rows of wall TVs with thin seams", 2),
]
STYLE_ITEMS = [
    (S.HMI, S.KIND_TITLES[S.HMI], "An industrial touch panel with a sturdy frame (7–21″): in a cabinet door or on "
                                  "a stand", 0),
    (S.DESKTOP, S.KIND_TITLES[S.DESKTOP], "An office monitor on its foot (22–27″)", 1),
    (S.TV, S.KIND_TITLES[S.TV], "A thin TV with a narrow frame (43–75″): on a wall or on its foot", 2),
    (S.PENDANT, S.KIND_TITLES[S.PENDANT], "A handheld pendant / tablet with a grip frame and an emergency stop", 3),
    (S.STATUS, S.KIND_TITLES[S.STATUS], "A small status display (4–5″) on a cabinet door", 4),
]
ASPECT_ITEMS = [
    ("W16_9", "16:9", "Wide screen: most monitors, TVs and HMI panels", 0),
    ("W16_10", "16:10", "A little taller than 16:9: many tablets and office monitors", 1),
    ("W4_3", "4:3", "The older square-ish shape: older HMI panels", 2),
    ("W21_9", "21:9", "Ultra-wide: control-room monitors", 3),
]
ASPECT_OF = {"W16_9": "16:9", "W16_10": "16:10", "W4_3": "4:3", "W21_9": "21:9"}
ASPECT_KEY = {v: k for k, v in ASPECT_OF.items()}
MOUNT_ITEMS = [
    ("STAND", "On its stand", "It stands on its own foot (a wall: two feet) on the surface it was put on", 0),
    ("FLAT", "Flat on the face", "Its back lies on the face or wall it was put on (an HMI in a cabinet door, a TV on "
                                 "a wall)", 1),
]

_BUSY: set = set()


def _remake(self, context):
    ob = self.id_data
    if ob.name in _BUSY:
        return
    try:
        rebuild(ob)
    except Exception as exc:  # noqa: BLE001 - a setting must never break the panel
        print("Fresing ready-made screen:", exc)


def _get_size(self) -> str:
    return S.size_text(self.diagonal)


def _set_size(self, text: str) -> None:
    """A bare number is inches ("24"); with a unit it is read as that unit ("610 mm", "24 in", "2 ft")."""
    try:
        v = core.read_size(text)
    except ValueError as exc:
        print("Fresing ready-made screen:", exc)
        return
    self.diagonal = v


class FRScreenModel(bpy.types.PropertyGroup):
    """A ready-made screen's choices (on its object): everything it is made from."""
    what: EnumProperty(name="What", items=WHAT_ITEMS, default="MONITOR", update=_remake,
                       description="One monitor, a control desk or a video wall")
    style: EnumProperty(name="Style", items=STYLE_ITEMS, default=S.DESKTOP, update=_remake,
                        description="The kind of monitor: its frame, depth and stand follow real ones of that kind")
    diagonal: FloatProperty(name="Diagonal", default=24.0, min=core.DIAG_MIN, max=core.DIAG_MAX, precision=1,
                            update=_remake,
                            description="The screen's size across its picture, in inches (as screens are named). "
                                        "Changing it makes the screen again at that size: its frame keeps its "
                                        "millimetres")
    size: StringProperty(name="Size", get=_get_size, set=_set_size,
                         description="The screen's size across its picture: type inches (24) or a length with its "
                                     "unit (610 mm). It is made again at that size")
    aspect: EnumProperty(name="Shape", items=ASPECT_ITEMS, default="W16_9", update=_remake,
                         description="The picture's shape (width : height)")
    mount: EnumProperty(name="Stands", items=MOUNT_ITEMS, default="STAND", update=_remake,
                        description="On its own stand, or flat with its back on the face or wall")
    turns: IntProperty(name="Turned", default=0, min=0, max=3, update=_remake,
                       description="Quarter turns of a screen lying flat on a face (1 or 3: a portrait screen; the "
                                   "video stays upright)")
    monitors: IntProperty(name="Monitors", default=2, min=2, max=3, update=_remake,
                          description="How many monitors stand on the control desk's shelf (2 or 3)")
    cols: IntProperty(name="Columns", default=3, min=1, max=core.WALL_MAX, update=_remake,
                      description="Screens side by side in the video wall")
    rows: IntProperty(name="Rows", default=3, min=1, max=core.WALL_MAX, update=_remake,
                      description="Screens above each other in the video wall")
    one_picture: BoolProperty(name="One video over the whole wall", default=True, update=_remake,
                              description="On: one video plays across all of the wall's screens (the seams drawn "
                                          "over it). Off: every screen of the wall plays its own video")


class FRScreenModelAdd(bpy.types.PropertyGroup):
    """5 Scene & Render > Screens > Add ready-made screen: what the next one is (window state of the scene)."""
    placing: StringProperty(default="")         # "MONITOR" / "DESK" / "WALL" while a click is awaited


REGISTERS_ITSELF = True
CLASSES = (FRScreenModel, FRScreenModelAdd)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Object.fresing_screen_model = PointerProperty(type=FRScreenModel)
    bpy.types.Scene.fresing_screen_model_add = PointerProperty(type=FRScreenModelAdd)
    if on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(on_load)


def unregister():
    while on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(on_load)
    del bpy.types.Scene.fresing_screen_model_add
    del bpy.types.Object.fresing_screen_model
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)


# =============================================================================
# finding them
# =============================================================================


def is_model(ob) -> bool:
    try:
        return ob is not None and bool(ob.get(TAG))
    except ReferenceError:
        return False


def models(scene=None) -> list:
    obs = scene.objects if scene is not None else bpy.data.objects
    return [ob for ob in obs if is_model(ob)]


def model_of_item(item):
    """The ready-made screen a screen item belongs to, or None (a screen on a CAD face)."""
    owner = item.id_data
    return owner if isinstance(owner, bpy.types.Object) and is_model(owner) else None


def choices_of(ob) -> core.Choices:
    m = ob.fresing_screen_model
    return core.Choices(what=m.what, style=m.style, diagonal_in=float(m.diagonal), aspect=ASPECT_OF[m.aspect],
                        mount=m.mount, turns=int(m.turns), monitors=int(m.monitors), cols=int(m.cols),
                        rows=int(m.rows), one_picture=bool(m.one_picture))


def title(ob) -> str:
    return core.title(choices_of(ob))


# =============================================================================
# making it
# =============================================================================


def _collection(scene):
    col = bpy.data.collections.get(COLLECTION)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _uid(scene) -> str:
    taken = {ob.get(build.PROP_UID) for ob in bpy.data.objects if is_model(ob)}
    n = 1
    while f"fr-screen/{n}" in taken:
        n += 1
    return f"fr-screen/{n}"


def write_mesh(me, model: core.Model) -> None:
    """The made triangles into ``me`` (what was in it goes), grouped by face, with the face table every part has."""
    from . import faces
    me.clear_geometry()
    v = np.ascontiguousarray(model.v, dtype=np.float32)
    t = np.ascontiguousarray(model.t, dtype=np.int32)
    me.vertices.add(len(v))
    me.loops.add(len(t) * 3)
    me.polygons.add(len(t))
    me.attributes["position"].data.foreach_set("vector", v.reshape(-1))
    me.attributes[".corner_vert"].data.foreach_set("value", t.reshape(-1))
    me.polygons.foreach_set("loop_start", np.arange(0, len(t) * 3, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ascontiguousarray(model.smooth, dtype=bool))
    me.polygons.foreach_set("material_index", np.ascontiguousarray(model.slot, dtype=np.int32))
    me[faces.PROP_STARTS] = [int(x) for x in model.starts]
    me.update()


def _group_material(scene):
    from . import logic, materials
    s = scene.fresing
    new = s.groups.get(GROUP) is None
    g = logic.ensure_group(s, GROUP)
    if new:
        g.material, g.color = GROUP_LOOK
    return materials.group_material(g)


def _materials(scene, ob) -> None:
    """Slot 0: the "Screens" group's look on the object (as every part has it); the others: the app's library looks on
    the mesh."""
    from . import materials
    me = ob.data
    want = [None] + [materials.ensure_material(*SLOT_LOOKS[k]) for k in range(1, len(core.SLOTS))]
    while len(me.materials) > len(want):
        me.materials.pop(index=len(me.materials) - 1)
    for i, mat in enumerate(want):
        if i >= len(me.materials):
            me.materials.append(mat)
        elif i > 0 and me.materials[i] is not mat:
            me.materials[i] = mat
    for i in range(1, len(ob.material_slots)):
        if ob.material_slots[i].link != "DATA":
            ob.material_slots[i].link = "DATA"
    group = ob.get("fr_group_manual") or GROUP
    g = scene.fresing.groups.get(group)
    mat = materials.group_material(g) if g is not None else _group_material(scene)
    if g is None:
        ob["fr_group_manual"] = GROUP
        ob[build.PROP_GROUP] = GROUP
    materials.assign(ob, mat)


def _item_values(item, sf: core.ScreenFace, aspect: str) -> None:
    screens._set_quiet(item, "face", int(sf.face))
    screens._set_quiet(item, "anchor", tuple(float(x) for x in sf.centre))
    screens._set_quiet(item, "normal", tuple(float(x) for x in sf.normal))
    screens._set_quiet(item, "up", tuple(float(x) for x in sf.up))
    screens._set_quiet(item, "rect", (-sf.w / 2, -sf.h / 2, sf.w / 2, sf.h / 2))
    screens._set_quiet(item, "shape", ASPECT_KEY.get(aspect, "W16_9") if sf.w >= sf.h else "OWN")
    if sf.w < sf.h:
        screens._set_quiet(item, "own_w", round(sf.w * 1000, 2))
        screens._set_quiet(item, "own_h", round(sf.h * 1000, 2))
    screens._set_quiet(item, "turned", False)
    screens._set_quiet(item, "lost", False)


def _items(scene, ob, model: core.Model, c: core.Choices) -> None:
    """One screen item per lit picture: kept ones get their new place; new ones take the first one's settings (its
    video, glass, start); spare ones go."""
    import uuid
    coll = ob.fresing_screens
    while len(coll) > len(model.screens):
        screens.remove(coll[len(coll) - 1])
    had_first = len(coll) > 0
    base = core.short_name(c)
    for k, sf in enumerate(model.screens):
        if k < len(coll):
            it = coll[k]
        else:
            coll.add()
            it = coll[len(coll) - 1]
            it.key = "s-" + uuid.uuid4().hex[:10]
            if had_first:                  # (looked up after the add: the collection grew – CLAUDE.md §8; task 0579d's
                screens.copy_settings(coll[0], it)    # full run segfaulted in copy_settings on a held first item)
            else:
                screens._set_quiet(it, "glass", core.glass_of(sf.style))
            screens._set_quiet(it, "name", base if len(model.screens) == 1 else f"{base} {k + 1}")
        if c.what == core.DESK and not had_first:       # the desk's HMI has matt glass like its monitors
            screens._set_quiet(it, "glass", core.glass_of(sf.style))
        _item_values(it, sf, c.aspect)
        screens.rebuild(it)


def rebuild(ob, force: bool = True) -> bool:
    """The ready-made screen made again from its choices (only its own mesh and screens). ``force=False``: only when
    its mesh was made for other choices or an older maker. Returns whether it was made."""
    c = choices_of(ob)
    me = ob.data
    if not force and me is not None and me.get(MESH_KEY) == c.key() and len(ob.fresing_screens):
        return False
    _BUSY.add(ob.name)
    try:
        if me is None:
            me = bpy.data.meshes.new(ob.name)
            ob.data = me
        model = core.make(c)
        write_mesh(me, model)
        me[MESH_KEY] = c.key()
        scene = bpy.context.scene
        _materials(scene, ob)
        _items(scene, ob, model, c)
        screens.sync([ob])
        name = core.title(c)                       # "Desktop monitor 24″ · 610 mm": the lists show it
        if ob.get(build.PROP_NAME) != name:
            ob[build.PROP_NAME] = name
        short = core.short_name(c)                 # the object's own name follows, unless the user renamed it
        if ob.get(AUTO_NAME) in (None, ob.name) and ob.name != short:
            ob.name = short
            ob[AUTO_NAME] = ob.name
    finally:
        _BUSY.discard(ob.name)
    return True


def set_place(ob, M) -> None:
    """Put it at the world matrix ``M`` (kept as its CAD and rest basis: poses and Build put it back there)."""
    M = Matrix(M)
    ob.matrix_world = M
    build.set_mat(ob, build.PROP_CAD_BASIS, M)
    build.set_mat(ob, build.PROP_REST_BASIS, M)


def add(scene, c: core.Choices, M=None):
    """A new ready-made screen of these choices at the world matrix ``M`` (default: at the origin)."""
    name = core.short_name(c)
    me = bpy.data.meshes.new(f"FR {name}")
    ob = bpy.data.objects.new(name, me)
    _collection(scene).objects.link(ob)
    ob[TAG] = True
    ob[AUTO_NAME] = ob.name
    ob[build.PROP_KIND] = "part"
    ob[build.PROP_NAME] = core.title(c)
    ob[build.PROP_UID] = _uid(scene)
    ob[build.PROP_COLOR] = ""
    ob[build.PROP_CAD_MATERIAL] = ""
    ob[build.PROP_INSTANCE] = ""
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3
    m = ob.fresing_screen_model
    _BUSY.add(ob.name)
    try:
        m.what = c.what
        m.style = c.style
        m.diagonal = c.diagonal_in
        m.aspect = ASPECT_KEY.get(c.aspect, "W16_9")
        m.mount = c.mount
        m.turns = c.turns % 4
        m.monitors = c.monitors
        m.cols, m.rows = c.cols, c.rows
        m.one_picture = c.one_picture
    finally:
        _BUSY.discard(ob.name)
    set_place(ob, M if M is not None else Matrix.Identity(4))
    rebuild(ob)
    from . import logic
    logic.SORT_GEN[0] += 1
    return ob


def remove(ob) -> None:
    """The ready-made screen goes, with its screens and its mesh."""
    if not is_model(ob):
        return
    _BUSY.add(ob.name)
    try:
        while len(ob.fresing_screens):
            screens.remove(ob.fresing_screens[len(ob.fresing_screens) - 1])
    finally:
        _BUSY.discard(ob.name)
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
    screens.count()


def item_changed(item) -> None:
    """A ready-made screen's picture got a new shape or a turn in the screen's own settings: the model follows (a
    shape of its list becomes the model's shape; a turn turns the model)."""
    ob = model_of_item(item)
    if ob is None or ob.name in _BUSY:
        return
    m = ob.fresing_screen_model
    if item.turned:
        screens._set_quiet(item, "turned", False)
        turn(ob)
        return
    if item.shape in ASPECT_OF and item.shape != m.aspect:
        m.aspect = item.shape                          # its update makes it again
        return
    rebuild(ob)


def turn(ob) -> None:
    """A quarter turn: on its stand about the up axis (it faces another way); flat on a face about the face's
    normal (landscape ↔ portrait; the video stays upright)."""
    m = ob.fresing_screen_model
    if m.mount == "FLAT" and m.what == "MONITOR":
        m.turns = (m.turns + 1) % 4                    # its update makes it again
        return
    M = ob.matrix_world.copy()
    R = Matrix.Rotation(math.pi / 2, 4, "Z")
    set_place(ob, M @ R)


# =============================================================================
# where a click puts it
# =============================================================================

UPWARD = 0.7               # a surface whose normal is this close to up is a surface to stand on


def placement(location, normal, view_dir=None, mount: str | None = None) -> tuple[Matrix, str]:
    """(world matrix, how it stands) for a click at ``location`` on a surface with the world ``normal``: on an
    upward surface it stands on its stand, facing the viewer (``view_dir`` = the view's direction); on any other face
    its back lies on the face, upright (``mount`` forces one)."""
    n = Vector(normal).normalized() if Vector(normal).length > 1e-9 else Vector((0.0, 0.0, 1.0))
    p = Vector(location)
    up_world = Vector((0.0, 0.0, 1.0))
    on_top = n.dot(up_world) >= UPWARD
    how = mount or (core.STAND if on_top else core.FLAT)
    if how == core.STAND:
        z = up_world if on_top or mount else up_world
        d = Vector(view_dir) if view_dir is not None else Vector((0.0, 1.0, 0.0))
        front = Vector((-d.x, -d.y, 0.0))               # towards the viewer, level
        if front.length < 1e-6:
            front = Vector((0.0, -1.0, 0.0))
        front.normalize()
        y = -front                                      # the model looks along -y
        x = y.cross(z).normalized()
        y = z.cross(x).normalized()
    else:
        y = -n                                          # the back on the face: the picture looks along the normal
        z = up_world - n * up_world.dot(n)
        if z.length < 1e-3:                             # a face looking up or down: the view's up
            d = Vector(view_dir) if view_dir is not None else Vector((0.0, 1.0, 0.0))
            z = d - n * d.dot(n)
            if z.length < 1e-6:
                z = Vector((0.0, 1.0, 0.0))
        z.normalize()
        x = y.cross(z).normalized()
        z = x.cross(y).normalized()
    M = Matrix.Identity(4)
    for i in range(3):
        M[i][0], M[i][1], M[i][2], M[i][3] = x[i], y[i], z[i], p[i]
    return M, how


def put(scene, what: str, location, normal, view_dir=None, style: str | None = None,
        diagonal_in: float | None = None, mount: str | None = None):
    """A new ready-made screen of kind ``what`` at a clicked spot (see ``placement``). The style's usual size; a desk
    stands on the floor, a wall goes flat on a wall (or on its feet on a floor)."""
    style = style or S.DESKTOP
    if what == core.DESK:
        M, how = placement(location, (0.0, 0.0, 1.0), view_dir, core.STAND)
        c = core.Choices(what=core.DESK, style=S.DESKTOP, diagonal_in=diagonal_in or 24.0, mount=how)
    elif what == core.WALL:
        M, how = placement(location, normal, view_dir, mount)
        c = core.Choices(what=core.WALL, style=S.TV, diagonal_in=diagonal_in or 55.0, mount=how, cols=3, rows=3)
    else:
        M, how = placement(location, normal, view_dir, mount)
        c = core.Choices(what=core.MONITOR, style=style, diagonal_in=diagonal_in or S.default_size(style),
                         aspect=S.DEFAULT_ASPECT[style], mount=how)
    return add(scene, c, M)


# =============================================================================
# opening a project
# =============================================================================


@persistent
def on_load(_dummy=None):
    """Ready-made screens whose mesh was made for other choices or by an older maker are made again."""
    try:
        for ob in [o for o in bpy.data.objects if is_model(o)]:
            rebuild(ob, force=False)
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: ready-made screens not made again: {exc}")


# =============================================================================
# the PC check and the tour (an HMI on the panel, a 2 x 2 wall)
# =============================================================================


def set_up_test(scene) -> tuple:
    """Behind the test model (out of the way of anything that walks or moves in front of it): a 15.6″ HMI flat on a
    wall spot and a 2 × 2 video wall of 32″ TVs, both looking away from the model and playing the test video from the
    start. Returns (hmi, wall)."""
    from . import logic
    mn, mx = (np.asarray(v, float) for v in logic.cached_bounds(scene))
    z0, cx, back = float(mn[2]), float(mn[0] + mx[0]) / 2, float(mx[1]) + 0.8
    hmi = add(scene, core.Choices(what=core.MONITOR, style=S.HMI, diagonal_in=15.6, mount=core.FLAT),
              placement((cx + 0.9, back, z0 + 1.3), (0.0, 1.0, 0.0))[0])
    wall = add(scene, core.Choices(what=core.WALL, style=S.TV, diagonal_in=32.0, mount=core.FLAT, cols=2, rows=2),
               placement((cx - 0.4, back, z0 + 1.4), (0.0, 1.0, 0.0))[0])
    for ob in (hmi, wall):
        for it in ob.fresing_screens:
            screens.set_video(it, screens.test_video())
    return hmi, wall


def test_camera_points(scene) -> np.ndarray:
    """Points the tour's and the PC check's camera frames: the two ready-made screens' corners."""
    pts = []
    for ob in models(scene):
        lo, hi = core.make(choices_of(ob)).box()
        W = np.asarray(ob.matrix_world, float)
        for c in ((x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])):
            pts.append((W @ np.array((*c, 1.0)))[:3])
    return np.asarray(pts)


def check_test(scene) -> str:
    """Plain words for the tour / PC check: the HMI and the 2 × 2 wall each play, and 25 frames into the animation
    they show the video frame one second in, which the frame code in the video's own picture confirms. Raises
    RuntimeError with the reason."""
    obs = models(scene)
    hmi = next((o for o in obs if o.fresing_screen_model.what == "MONITOR" and o.fresing_screen_model.style == S.HMI),
               None)
    wall = next((o for o in obs if o.fresing_screen_model.what == "WALL"), None)
    if hmi is None or wall is None:
        raise RuntimeError("the ready-made HMI or video wall is missing")
    frame = scene.frame_start + 25
    out = []
    for ob in (hmi, wall):
        items = list(ob.fresing_screens)
        if len(items) != 1:
            raise RuntimeError(f"{ob.name}: {len(items)} screens, expected 1")
        it = items[0]
        if not screens.objects_of(it):
            raise RuntimeError(f"{ob.name}: its picture is not shown")
        path = screens.video_path(it)
        if not path:
            raise RuntimeError(f"{ob.name}: its video is missing")
        want = screens.shows(scene, it, frame).video_frame
        code = S.frame_code(screens.frame_pixels(path, want)[:, :, :3])
        vfps = screens.video_info(path)[0]
        real = 25.0 / (scene.render.fps / scene.render.fps_base) * vfps
        if code != want or abs(want - real) > 1.01:
            raise RuntimeError(f"{ob.name}: frame {frame} shows video frame {want} (its code reads {code}); "
                               f"expected {real:.0f}")
        out.append(f"{ob.name}: video frame {code}")
    return f"frame {frame} – " + "; ".join(out)
