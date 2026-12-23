"""The app's own work vessel in a project (task 0837b): how she is painted and set up – ``scene.fresing.ship``
(``props.FRShipLook``) – and the panel's row and fold in Background & surroundings (Vessel deck, Harbour quay, Look Real).

    current(s)              the settings as a ``core/ship_setup.Setup``
    apply(scene, st, …)     a whole set-up at once: one change, not one per setting (a scheme, Random, a saved scene)
    paint / built           the colours on her objects: a new colour builds nothing again; a new shape does

A project from before stores nothing of this and keeps today's ship.
"""

from __future__ import annotations

import dataclasses
import json
import math
import os
import random

import bpy

from ..core import ship_setup as SS
from ..core import surroundings as S

BUSY = [False]                   # several settings are written at once: no update for each of them
WORDS, LONG = "fr_ship_words", "fr_ship_long"          # on the surroundings' root: what was left out, her length (m)
ROLES = ("floor", "structure", "contents", "ship_logo")


def shown(s) -> bool:
    """The background has the real ship."""
    return s.background in ("DECK", "QUAY") and s.env_look == "REAL"


def current(s) -> SS.Setup:
    """The ship as she is set now."""
    p = s.ship
    ratio = logo_ratio() if p.logo else 0.0
    return SS.Setup(**{k: tuple(round(float(c), 6) for c in getattr(p, k)) for k in SS.PAINT_KEYS}, scheme=p.scheme,
                    length=round(float(p.length), 2) if p.own_length else 0.0, house_at=p.house_at, helideck=p.helideck,
                    crane_n=p.crane_n, edge=p.edge, cargo_rail=p.cargo_rail, boats=p.boats, funnels=p.funnels,
                    name=SS.clean_name(p.ship_name), port=SS.clean_name(p.port), logo=ratio)


def default_paint(st: SS.Setup) -> bool:
    return all(abs(a - b) < 2e-4 for k in SS.PAINT_KEYS for a, b in zip(getattr(st, k), getattr(SS.SHIP_TODAY, k)))


def shape_key(s) -> list:
    """What she must be built again for; empty: today's ship (a project from before keeps its key)."""
    st = current(s)
    return [] if st.shape == SS.SHIP_TODAY.shape else list(st.shape)


def apply(scene, st: SS.Setup, build: bool = True) -> None:
    """The settings take the values of ``st``, then the background follows once."""
    s, p = scene.fresing, scene.fresing.ship
    was, BUSY[0] = BUSY[0], True
    try:
        for k in SS.PAINT_KEYS:
            setattr(p, k, getattr(st, k))
        for k in ("scheme", "house_at", "helideck", "crane_n", "edge", "cargo_rail", "boats", "funnels", "port"):
            setattr(p, k, getattr(st, k))
        p.ship_name = st.name
        p.own_length = st.length > 0
        if st.length > 0:
            p.length = st.length
        p.logo = st.logo > 0
    finally:
        BUSY[0] = was
    if build:
        changed(scene, s)


def changed(scene, s) -> None:
    """A setting of the ship changed: the background follows (her colours in place, her shape built again)."""
    if BUSY[0] or not s.live_update or not shown(s):
        return
    from . import world
    try:
        world.apply(scene, s)
    except Exception as exc:  # noqa: BLE001 - never break the UI over a preview update
        print("Fresing Render: background update failed:", exc)


def scheme_changed(scene, s) -> None:
    """A scheme was picked: its colours go into the colour fields. "Own colours" leaves them as they are."""
    p = s.ship
    if BUSY[0]:
        return
    st = current(s)
    if p.scheme == SS.COMPANY:
        st = SS.company(st, tuple(s.brand_color1), tuple(s.brand_color2))
        st = dataclasses.replace(st, logo=load_logo(s))
    elif p.scheme in SS.SCHEME:
        st = dataclasses.replace(SS.with_scheme(st, p.scheme), logo=0.0)
    apply(scene, st)


def colour_changed(scene, s) -> None:
    """One colour picked by hand: the scheme is the user's own from now on."""
    if BUSY[0]:
        return
    if s.ship.scheme != SS.OWN:
        s.ship["scheme"] = SCHEME_NUMBER[SS.OWN]
    root = _sur().root_object()
    if root is not None and s.live_update and shown(s) and not paint_needs_build(scene, s, root):
        paint(scene, s)                            # (no build, no look at the rest of the background)
    else:
        changed(scene, s)


def logo_changed(scene, s) -> None:
    if BUSY[0]:
        return
    if s.ship.logo and not load_logo(s):
        s.ship["logo"] = logo_ratio() > 0          # (no logo in the brand kit: one the project has already, else off)
    changed(scene, s)


# ------------------------------------------------------------------------------------------- the company's logo

def _looks():
    from . import outdoor_looks
    return outdoor_looks


def logo_ratio() -> float:
    """Width / height of the logo packed in the project; 0: none."""
    img = bpy.data.images.get(_looks().LOGO_IMAGE)
    if img is None or not img.size[1]:
        return 0.0
    u0, v0, u1, v1 = _logo_box(img)
    return round(float(img.size[0]) * (u1 - u0) / max(float(img.size[1]) * (v1 - v0), 1.0), 4)


def _logo_box(img) -> tuple:
    """Where the logo lies in its picture (u0, v0, u1, v1): many logo files have a wide see-through border, and the logo on
    her side would come out small. Worked out once per picture and kept on it."""
    box = img.get("fr_box")
    if box is None:
        import numpy as np
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        seen = px.reshape(h, w, 4)[:, :, 3] > 0.05
        rows, cols = np.flatnonzero(seen.any(axis=1)), np.flatnonzero(seen.any(axis=0))
        box = (0.0, 0.0, 1.0, 1.0) if not len(rows) else (cols[0] / w, rows[0] / h, (cols[-1] + 1) / w, (rows[-1] + 1) / h)
        img["fr_box"] = [float(v) for v in box]
    return tuple(float(v) for v in box)


def load_logo(s) -> float:
    """Take the brand kit's logo into the project (packed, so it shows on every PC). Its width / height, 0: there is none."""
    from . import video
    path = video._logo_path(s)
    if not path:
        return 0.0
    name = _looks().LOGO_IMAGE
    old = bpy.data.images.get(name)
    if old is not None and old.get("fr_from") == _stamp(path):
        return logo_ratio()
    try:
        img = bpy.data.images.load(path, check_existing=False)
        if not img.size[0] or not img.size[1]:
            raise RuntimeError("empty picture")
        img.pack()
    except RuntimeError as exc:
        print("Fresing Render: the logo cannot be read:", exc)
        return 0.0
    if old is not None:
        old.user_remap(img)
        bpy.data.images.remove(old)
    img.name = name
    img.use_fake_user = True
    img["fr_from"] = _stamp(path)
    return logo_ratio()


def _stamp(path: str) -> str:
    try:
        st = os.stat(path)
        return f"{os.path.basename(path)} {st.st_size} {int(st.st_mtime)}"
    except OSError:
        return os.path.basename(path)


# ------------------------------------------------------------------------------------------- her objects

def _sur():
    from . import surroundings
    return surroundings


def _objects(scene) -> list:
    sur = _sur()
    return [ob for ob in sur._objects(scene) if ob.get(sur.TAG) in ROLES]


def _old_looks(obs) -> bool:
    """Her materials are from before they read a colour from the object."""
    looks = _looks()
    for ob in obs:
        for sl in ob.material_slots:
            m = sl.material
            if m is not None and m.get("fr_env") in ("hull_sea", "ship_white", "deck_sea") \
                    and m.get("fr_out_v", 0) < 3 <= looks.VERSION:
                return True
    return False


def paint_needs_build(scene, s, root) -> bool:
    if default_paint(current(s)):
        return False
    return _old_looks(_objects(scene))


def paint(scene, s) -> None:
    """Her colours on her objects (an older project's materials do not read them: nothing is written)."""
    obs = _objects(scene)
    if not obs or _old_looks(obs):
        return
    colours = current(s).paint
    for ob in obs:
        _looks().set_paint(ob, colours)


def built(scene, s, lay, col, root) -> None:
    """Right after the background was built: what was left out, her length, the logo, her colours."""
    hull = lay.ship or lay.moored
    root[WORDS] = "\n".join(lay.ship_words)
    root[LONG] = float(hull.length)
    places = hull.logo_places() if logo_ratio() else []
    if places:
        me = bpy.data.meshes.new("FR ship logo")
        verts, faces, uvs = [], [], []
        u0, v0, u1, v1 = _logo_box(bpy.data.images[_looks().LOGO_IMAGE])
        for grid in places:
            rows, cols, at = len(grid), len(grid[0]), len(verts)
            verts += [p for row in grid for p in row]
            for j in range(rows - 1):
                for i in range(cols - 1):
                    corners = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
                    faces.append(tuple(at + r * cols + c for r, c in corners))
                    uvs += [v for r, c in corners for v in (u0 + (u1 - u0) * c / (cols - 1), v0 + (v1 - v0) * r / (rows - 1))]
        me.from_pydata(verts, [], faces)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uvs)
        me.materials.append(_sur().material("ship_logo"))
        me.update()
        _sur()._new_object("FR ship logo", me, "ship_logo", col, root)
    paint(scene, s)


def hull_of(scene):
    """The ship as she lies in the scene (``core/ship_hull.Hull``, the surroundings' coordinates); None: there is none."""
    sur, s = _sur(), scene.fresing
    root = sur.root_object()
    if root is None or not shown(s) or root.get("fr_min") is None:
        return None
    size = tuple(max(float(b) - float(a), 0.05) for a, b in zip(root["fr_min"], root["fr_max"]))
    lay = S.build(s.background, size, s.env_detail, s.water_level, floor=s.env_floor, **sur._layout_args(scene, s, s.background, root))
    return lay.ship or lay.moored


def aim(scene, cam, bearing: float, up: float, far: float, along: float = 0.5, lens: float = 32.0) -> None:
    """Point a camera at the ship: ``bearing`` degrees from her bow (to starboard), ``up`` m over the water, ``far`` and
    ``along`` as shares of her length (the test tour, the PC check and the guide's pictures)."""
    from mathutils import Vector
    hull, root = hull_of(scene), _sur().root_object()
    look = Vector(hull.world(along * hull.length, 0.0, 0.0))
    look.z = hull.z - hull.freeboard + min(0.09 * hull.length, 7.0)
    a, d = math.radians(bearing), far * hull.length
    eye = look + Vector((hull.bow * math.cos(a) * d, -hull.bow * math.sin(a) * d, 0.0))
    eye.z = hull.z - hull.freeboard + up
    cam.data.lens, cam.data.clip_end = lens, max(cam.data.clip_end, 3000.0)
    cam.matrix_world = (eye - look).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = eye + root.location


def left_out(scene) -> list:
    root = _sur().root_object()
    return [w for w in str(root.get(WORDS, "") if root is not None else "").split("\n") if w]


def length_now(scene) -> float:
    root = _sur().root_object()
    return float(root.get(LONG, 0.0)) if root is not None else 0.0


# ------------------------------------------------------------------------------------------- saved with a scene

def data_of(s) -> dict:
    return SS.to_data(current(s))


def text_of(s) -> str:
    """The settings as one text, to compare (a saved scene's against today's)."""
    return json.dumps(data_of(s), sort_keys=True)


def from_saved(scene, data, build: bool = False) -> None:
    """A saved scene's or template's ship; nothing stored = today's."""
    st = SS.from_data(data or {})
    if st.logo and not logo_ratio():
        load_logo(scene.fresing)
    apply(scene, st, build=build)


def words(st: SS.Setup) -> str:
    """'Red, white, house aft, 90 m'"""
    label = SCHEME_LABEL.get(st.scheme, "Own colours")
    out = [label]
    if st.house_at == "AFT":
        out.append("house aft")
    if st.helideck:
        out.append("helideck")
    if st.length:
        out.append(f"{st.length:.0f} m")
    return ", ".join(out)


SCHEME_ITEMS = [(i, label, tip, "NONE", n) for i, n, label, _c, tip in SS.SCHEMES] + [
    (SS.COMPANY, "Company colours", "The brand kit's card colour on the hull and funnels, its text colour as the funnel's band, its logo on "
     "her side. Pick it again after you changed the brand kit", "NONE", 8),
    (SS.OWN, "Own colours", "The colours as you set them below", "NONE", 9)]
SCHEME_NUMBER = {i[0]: i[4] for i in SCHEME_ITEMS}
SCHEME_LABEL = {i[0]: i[1] for i in SCHEME_ITEMS}


# ------------------------------------------------------------------------------------------- the button and the panel

class FRESING_OT_ship_random(bpy.types.Operator):
    """Another ship: a paint scheme, a name and a set-up picked at random. What you lock below stays as it is. Press it
    again for the next one; Ctrl+Z brings the last one back"""

    bl_idname = "fresing.ship_random"
    bl_label = "Random"
    bl_options = {"REGISTER", "UNDO"}

    seed: bpy.props.IntProperty(name="Number", default=0, min=0, options={"SKIP_SAVE"},
                                description="The same number gives the same ship. 0: a new one at every press")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and shown(context.scene.fresing)

    def execute(self, context):
        s = context.scene.fresing
        p = s.ship
        if p.keep_paint and p.keep_setup:
            self.report({"WARNING"}, "Both the paint and the set-up are locked: nothing changed")
            return {"CANCELLED"}
        if not self.seed:
            self.seed = random.randrange(1, 1_000_000)
        st = SS.random_setup(self.seed, current(s), keep_paint=p.keep_paint, keep_setup=p.keep_setup)
        apply(context.scene, st)
        self.report({"INFO"}, f"Ship: {words(st)}")
        return {"FINISHED"}


def draw(layout, col, context, s) -> None:
    """The row Ship in Background & surroundings and its fold (only where the real ship is)."""
    from . import units_fields as UF
    from .ops_scene import draw_start_scene
    from .ui import _client_locked, fold, hint
    if _client_locked(context):                           # a customer looks at the ship, he does not repaint her
        return
    p = s.ship
    row = col.row(align=True)
    row.prop(p, "scheme", text="Ship")
    row.operator("fresing.ship_random", text="", icon="FILE_REFRESH")
    draw_start_scene(col, context, ["ship"])
    body = fold(layout, "fr_ship", "Ship: paint and set-up", "MOD_FLUID")
    if not body:
        return
    c = split_props_(body)
    for k, label, _tip in SS.PAINTS:
        c.prop(p, k, text=label)
    c.prop(p, "logo", text="Logo on her side")
    c.prop(p, "ship_name", text="Name")
    c.prop(p, "port", text="Home port")
    c = split_props_(body)
    c.row(align=True).prop(p, "house_at", text="House", expand=True)
    c = split_props_(body)
    row = c.row(align=True, heading="Own length")
    row.prop(p, "own_length", text="")
    sub = row.row(align=True)
    sub.active = p.own_length
    UF.prop(sub, p, "length", text="")
    c.prop(p, "crane_n", text="Deck cranes")
    c.prop(p, "edge", text="Deck's edge")
    c.prop(p, "boats", text="Lifeboats")
    c.prop(p, "funnels", text="Funnels")
    c.prop(p, "helideck", text="Helideck")
    c.prop(p, "cargo_rail", text="Cargo rail")
    split = body.split(factor=0.4)                        # (a toggle in a property split puts its label left of the button)
    left = split.row()
    left.alignment = "RIGHT"
    left.label(text="Lock")
    row = split.row(align=True)
    row.prop(p, "keep_paint", text="Paint", toggle=True, icon="LOCKED" if p.keep_paint else "UNLOCKED")
    row.prop(p, "keep_setup", text="Set-up", toggle=True, icon="LOCKED" if p.keep_setup else "UNLOCKED")
    long = length_now(context.scene)
    out = left_out(context.scene)
    hint(body, context, "; ".join(out) + "." if out else
         (f"She is {long:.0f} m long and carries all you picked." if long else "No ship lies here: a machine over 76 m keeps the berth free." if context.scene.fresing.background == "QUAY" else ""))


def split_props_(layout):
    from .ui import split_props
    return split_props(layout)


CLASSES = (FRESING_OT_ship_random,)
