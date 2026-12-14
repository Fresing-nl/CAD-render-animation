"""The Screens window's page (task 0579b2; the owner's note on study 0579): every screen of the project grouped by the
part it is on, the picked screen's picture – what it shows at this frame – and its settings, and **View**, which puts
the 3D view straight in front of it.

Built on ``item_window`` (the shared list-and-picked-item window; the Cameras window, 0580 C1, adds its own page).
The picked screen's rows here are this window's own copy of the side panel's row (0579b1 draws the same settings in
5 Scene & Render > Screens; task 0579b4 lets both call one function). The video's buttons (Add video…, Make a lighter
copy – 0579b3) and Remove (0579b1) are drawn by their operator ids when those are registered.
"""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import decal_geometry as G
from ..core import screens as core
from ..core import view_nav as VN
from ..core.words import plural
from . import build, decals, item_window, screens, ui

FILL = 0.8                      # View: the screen fills this much of the view's width or height
OFF_GLASS = (0.02, 0.02, 0.025, 1.0)     # the picture of a dark screen
STATE_ICONS = {core.OFF: "HIDE_ON", core.STANDBY: "PAUSE", core.VIDEO: "PLAY", core.PICTURE: "IMAGE_DATA"}
_START_STATE = {"OFF": core.OFF, "STANDBY": core.STANDBY, "VIDEO": core.VIDEO, "PICTURE": core.PICTURE}
_PX: dict = {}                  # an Image's name -> (its size, pixels top row first) – the standby and still pictures


# ---------------------------------------------------------------------------------------------------------------------
# finding the screens

def item_of(row):
    """(part copy, screen) of a row – by the owner the row names (a hash lookup), else by a search of the file."""
    if row is None:
        return None, None
    kind, name, part_name = (tuple(row.ref) + ("", "", ""))[:3]
    owner = (bpy.data.meshes if kind == "MESH" else bpy.data.objects).get(name) if name else None
    if owner is not None:
        for it in owner.fresing_screens:
            if it.key == row.key:
                part = bpy.data.objects.get(part_name) if part_name else None
                if part is None and kind == "OBJECT":
                    part = owner
                if part is None:
                    us = screens.users(it)
                    part = us[0] if us else None
                return part, it
    return screens.find(row.key)


def _state(it) -> int:
    """The state the screen starts in, as the list shows it ("Video" without a video shows the standby picture)."""
    st = _START_STATE[it.start]
    if st == core.VIDEO and it.movie is None and not it.video_beside:
        st = core.STANDBY
    return st


def _note(it) -> str:
    if it.lost:
        return "Place again"
    if it.hidden:
        return "Off"
    st = _state(it)
    txt = core.STATE_TITLES[st]
    if st == core.VIDEO and it.start_at > 0:
        txt += " " + core.mmss(it.start_at)
    return txt


def _icon(it) -> str:
    if it.lost:
        return "ERROR"
    if it.hidden:
        return STATE_ICONS[core.OFF]
    return STATE_ICONS[_state(it)]


def screen_rows(scene) -> list:
    """Every screen in the scene as a row, grouped by the part's name ("Control panel · 2 screens")."""
    found = screens.all_screens(scene)
    copies: dict = {}
    meshes = {it.id_data.name for _p, it in found if screens.on_all_copies(it)}
    if meshes:
        for ob in scene.objects:
            if ob.type == "MESH" and ob.data is not None and ob.get(build.PROP_KIND) == "part":
                me = decals.cad_mesh(ob)
                if me is not None and me.name in meshes:
                    copies[me.name] = copies.get(me.name, 0) + 1
    by_group: dict = {}
    for part, it in found:
        gname = str(part.get(build.PROP_NAME, part.name)) if part is not None else "A part that is gone"
        by_group.setdefault(gname, []).append((part, it))
    out = []
    for gname in sorted(by_group, key=str.lower):
        items = sorted(by_group[gname], key=lambda pi: pi[1].name.lower())
        title = f"{gname} · {plural(len(items), 'screen')}"
        for part, it in items:
            label = it.name
            n = copies.get(it.id_data.name, 1) if screens.on_all_copies(it) else 1
            if n > 1:
                label += f" · on {n} copies"
            ref = ("MESH" if screens.on_all_copies(it) else "OBJECT", it.id_data.name,
                   part.name if part is not None else "")
            out.append(item_window.Row(group=title, key=it.key, label=label, note=_note(it), icon=_icon(it), ref=ref))
    return out


def _stamp(scene) -> tuple:
    try:
        return (scene.fresing_screen.count,)
    except AttributeError:
        return ()


# ---------------------------------------------------------------------------------------------------------------------
# the picture: what the screen shows at a frame

def _pixels(img) -> np.ndarray | None:
    """An Image's pixels, top row first (kept per Image name and size)."""
    if img is None:
        return None
    try:
        w, h = img.size
        if not w or not h:
            return None
        key = (w, h, img.get(screens.STANDBY_TAG, False), getattr(img.packed_file, "size", 0))
        got = _PX.get(img.name)
        if got is not None and got[0] == key:
            return got[1]
        a = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(a)
        arr = a.reshape(h, w, 4)[::-1].copy()
        _PX[img.name] = (key, arr)
        return arr
    except Exception:  # noqa: BLE001
        return None


HELPER = "FR screens window frame"     # the one helper texture (never removed while the app runs: see below)


def movie_frame(movie, frame: int, frames: int) -> np.ndarray | None:
    """Frame ``frame`` (0-based) of a screen's own movie Image, (h, w, 4) top row first – as
    ``screens.frame_pixels`` does it (an IMAGE texture evaluated at that frame), but with ONE helper texture kept and
    no Image loaded: removing a datablock makes Blender rebuild its relations (~0.5 s on an 11,000-object file, measured
    in task 0579b2), adding one costs nothing. The texture has no users, so it is never saved with a project."""
    tex = bpy.data.textures.get(HELPER)
    if tex is None or tex.type != "IMAGE":
        tex = bpy.data.textures.new(HELPER, "IMAGE")
    if tex.image is not movie:
        tex.image = movie
    iu = tex.image_user
    iu.frame_start = 1
    iu.frame_duration = max(1, int(frames))
    iu.use_cyclic = False
    iu.frame_current = int(frame) + 1
    tex.evaluate((0.5, 0.5, 0.0))
    w, h = movie.size
    if not w or not h:
        return None
    a = np.empty(w * h * 4, np.float32)
    movie.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1]


def _standby(it) -> np.ndarray:
    img = it.standby
    if img is None:
        img = next((im for im in bpy.data.images if im.get(screens.STANDBY_TAG)), None)
    px = _pixels(img)
    if px is not None:
        return px
    lin = core.standby_art(None)                     # never made here (no datablock in a timer step): drawn
    rgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(np.maximum(lin, 1e-9), 1 / 2.4) - 0.055)
    return np.concatenate([rgb, np.ones(rgb.shape[:2] + (1,), np.float32)], axis=2).astype(np.float32)


def _sample(src: np.ndarray, w: int, h: int, uv: tuple, clip: bool) -> np.ndarray:
    """``src`` (top row first) as the screen's quad shows it: the screen's corners at UVs (u0, v0) – (u1, v1);
    outside 0 – 1 black (CLIP) or repeated."""
    u0, v0, u1, v1 = uv
    sh, sw = src.shape[:2]
    us = u0 + (np.arange(w) + 0.5) / w * (u1 - u0)
    vs = v1 - (np.arange(h) + 0.5) / h * (v1 - v0)          # the top row of the screen is v1
    out = np.zeros((h, w, 4), np.float32)
    out[..., 3] = 1.0
    if not clip:
        us, vs = us % 1.0, vs % 1.0
    okx = (us >= 0) & (us < 1)
    oky = (vs >= 0) & (vs < 1)
    xs = np.clip((us * sw).astype(int), 0, sw - 1)
    ys = np.clip(((1.0 - vs) * sh).astype(int), 0, sh - 1)
    block = src[ys][:, xs]
    mask = oky[:, None] & okx[None, :]
    out[mask] = block[mask]
    out[..., 3] = 1.0
    return out


def screen_picture(scene, it, frame: int, size: int = item_window.SIZE) -> np.ndarray:
    """What the screen shows at ``frame`` as a square picture (top row first): the video's frame, the standby or the
    still picture laid on the screen as its quad lays it (fit / fill / stretch, black bars), or dark glass."""
    x0, y0, x1, y1 = it.rect
    aspect = max(1e-6, x1 - x0) / max(1e-6, y1 - y0)
    if aspect >= 1:
        w, h = size, max(1, round(size / aspect))
    else:
        w, h = max(1, round(size * aspect)), size
    shown = screens.shows(scene, it, int(frame))
    if it.hidden or it.lost or shown.state == core.OFF:
        out = np.empty((h, w, 4), np.float32)
        out[:] = OFF_GLASS
        return item_window.fit_square(out, aspect, size)
    info = screens.movie_info(it)
    v_aspect = (info[2] / info[3]) if info and info[3] else aspect
    uv = core.video_uv(aspect, v_aspect, it.fit)
    src, clip = None, True
    if shown.state == core.VIDEO and info is not None and it.movie is not None:
        src = movie_frame(it.movie, shown.video_frame, info[1])
    elif shown.state == core.PICTURE and it.picture is not None:
        src = _pixels(it.picture)
    if src is None:
        src, clip = _standby(it), False           # the material's standby texture repeats (no Vector input)
    return item_window.fit_square(_sample(src, w, h, uv, clip), aspect, size)


def picture(scene, row, frame: int, size: int) -> np.ndarray | None:
    _part, it = item_of(row)
    return None if it is None else screen_picture(scene, it, frame, size)


def picture_key(scene, row, frame: int):
    """What the picture depends on: when this changes, the picture is made again."""
    _part, it = item_of(row)
    if it is None:
        return (row.key, None)
    sh = screens.shows(scene, it, int(frame))
    return (row.key, sh.state, sh.video_frame if sh.state == core.VIDEO else -1, it.fit, tuple(round(v, 6) for v in it.rect),
            it.hidden, it.lost, it.movie.name if it.movie is not None else "", it.video_beside,
            it.picture.name if it.picture is not None else "", it.start, round(it.start_at, 4), round(it.speed, 4),
            it.loop)


# ---------------------------------------------------------------------------------------------------------------------
# View: the 3D view straight in front of the screen

def screen_frame(it, part) -> tuple:
    """(centre, normal, up, width, height) of the screen in world coordinates (metres); the part's world place as
    Blender would work it out now, also for a hidden part (``logic.world``)."""
    from . import logic
    fr = screens.face_frame(it)
    a, r, u, n = (Vector(tuple(float(v) for v in fr[k])) for k in ("anchor", "right", "up", "normal"))
    x0, y0, x1, y1 = it.rect
    centre = a + r * ((x0 + x1) / 2) + u * ((y0 + y1) / 2) + n * G.OFFSET
    M = logic.world(part) if part is not None else Matrix.Identity(4)
    R = M.to_3x3()
    return (M @ centre, (R @ n).normalized(), (R @ u).normalized(), (R @ (r * (x1 - x0))).length,
            (R @ (u * (y1 - y0))).length)


def view_of(it, part, tan_x: float, tan_y: float, fill: float = FILL) -> tuple:
    """(location, rotation (w, x, y, z), distance) of a 3D view straight in front of the screen."""
    c, n, up, w, h = screen_frame(it, part)
    return VN.in_front(tuple(c), tuple(n), tuple(up), w, h, tan_x, tan_y, fill)


# ---------------------------------------------------------------------------------------------------------------------
# the picked screen's settings

def _has(idname: str) -> bool:
    from . import ui_topbar
    return ui_topbar._has(idname)


def _op(layout, idname: str, key: str, **kw):
    """A screen piece's button by its id (another task's operator: drawn only when it is registered)."""
    if not _has(idname):
        return None
    op = layout.operator(idname, **kw)
    try:
        op.key = key
    except (AttributeError, TypeError):
        pass
    return op


def locked(scene=None) -> bool:
    """The Client view's lock is on for this project: only View works here (the fields are properties, not
    operators – the lock's ``poll`` never sees them)."""
    from . import xviews
    return xviews.locked(scene)


def draw_picked(layout, context, row) -> None:
    part, it = item_of(row)
    if it is None:
        ui.hint(layout, context, "Click a screen above.")
        return
    is_locked = locked(context.scene)
    big = ui.big_row(layout)
    big.operator(screens.OP_VIEW, text="View", icon="HIDE_OFF").key = it.key
    if is_locked:
        layout.label(text="Client view: View only – the settings are read only", icon="LOCKED")
    body = layout.column()
    body.enabled = not is_locked

    # what it plays
    box = body.box()
    info = screens.movie_info(it)
    if info is not None:
        fps, frames, w, h = info
        name = it.video.get(screens.CARRIER_NAME, "") if it.video is not None else ""
        name = name or bpy.path.basename(it.video_beside) or "Video"
        box.label(text=f"{name} · {w} × {h} · {core.mmss(frames / fps if fps else 0)}", icon="FILE_MOVIE")
    else:
        box.label(text="No video yet: it shows the standby picture", icon="FILE_MOVIE")
    r = box.row(align=True)
    _op(r, screens.OP_VIDEO, it.key, text="Use another video…" if info else "Add video…", icon="FILEBROWSER")
    if info is not None and core.needs_lighter_copy(info[2], info[3]):
        _op(r, screens.OP_LIGHTER, it.key, text="Make a lighter copy", icon="SORTSIZE")
    if it.lost:
        a = box.row()
        a.alert = True
        a.label(text="Its face is gone after a model update: place it again", icon="ERROR")

    # the screen
    ui.gap(body)
    col = ui.split_props(body)
    col.prop(it, "name")
    col.prop(it, "shape")
    if it.shape == "OWN":
        sub = col.row(align=True)
        sub.prop(it, "own_w")
        sub.prop(it, "own_h")
    col.prop(it, "turned")
    col.prop(it, "fit")
    col.prop(it, "glass")
    col.prop(it, "brightness", slider=True)

    # at the start
    ui.gap(body)
    col = ui.split_props(body)
    col.prop(it, "start")
    if it.start == "VIDEO":
        col.prop(it, "start_at")
        col.prop(it, "loop")
        col.prop(it, "speed")
    ui.gap(body)
    from . import ops_screen_steps
    ops_screen_steps.draw_when(body, context, it)             # prep 0579d: the Screen steps of this screen

    ui.gap(body)
    r = body.row(align=True)
    r.prop(it, "hidden", text="Off", toggle=True, icon="HIDE_ON" if it.hidden else "HIDE_OFF")
    _op(r, screens.OP_REMOVE, it.key, text="Remove", icon="TRASH")


def _where() -> str:
    from ..core import places
    try:
        return places.where("screens")                 # 0579b1's box
    except KeyError:
        return places.where("scene")


PAGE = item_window.Page(
    id=screens.OP_WINDOW, title="Screens", icon="FILE_MOVIE", pick_op=screens.OP_PICK,
    rows=screen_rows, draw_picked=draw_picked, picture=picture, picture_key=picture_key, stamp=_stamp,
    empty=lambda: f"No screens yet. Add one in {_where()}: Add screen…, then click a flat face of the model.",
    width=460, height=900)
item_window.add_page(PAGE)
