"""The buttons of **Real place…** (task 0863c), a page of its own in the Surroundings maker's Outdoor tab (``ui_real_place``):
paste a map link, fetch what is there (``place_fetch``, the only file that reaches the network), look at the check picture and
move its square, make the place (``make_place``) and put the machine on it with a click.

Plain functions do the work (``read_text``, ``fetch``, ``make``, ``put_at`` …): the buttons, the tour, the PC check and the
tests call the same ones. What is open, the check picture and its square live in memory only (``S``); the project keeps the
typed text, the size and the choices (``MAKER_PROPS``), nothing is remembered outside it.

**The square on the check picture** is moved with no button first: press inside it and drag, press a corner or a side to make
it larger or smaller (``frmaker.place_drag`` in the "3D View" keymap; it lets every other press pass).
"""

from __future__ import annotations

import os
import threading

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, StringProperty

from ..core import geo, place_nl, place_picture, place_store, units
from . import longjob
from . import make_place as MP
from . import maker_window
from . import place_far as PL
from . import place_fetch as F
from . import units_fields

S: dict = {}                       # scene uid -> what the page shows (see ``state``)
_H: list = []
_KEYS: list = []
HANDLE_PX = 9.0
REACH_PX = 16.0


def state(scene) -> dict:
    """This session's state of the page: ``open``; ``choices`` / ``message`` of the typed place; ``error`` (a sentence);
    ``pic`` (the check picture), ``kept`` (what was fetched), ``frame`` (its square as dragged), ``view`` (the picture is
    shown), ``sure`` (what a new Make would replace: asked), ``put`` (the click tool runs)."""
    return S.setdefault(scene.session_uid, {
        "open": False, "choices": (), "message": "", "error": "", "pic": None, "tex": None, "kept": None, "frame": None,
        "view": False, "sure": [], "drawing": False, "saved_view": None, "looked": False, "far_error": ""})


def forget(scene=None) -> None:
    for st in list(S.values()) if scene is None else [S.get(scene.session_uid, {})]:
        if view := st.get("map_view"):
            view.close()
    if scene is None:
        S.clear()
    else:
        S.pop(scene.session_uid, None)


# ----------------------------------------------------------------------------------------------- where: the typed place

def at(scene):
    """The picked spot (lat, lon) or None."""
    try:
        lat, lon = (float(v) for v in scene.fresing.maker.place_at.split(","))
        return lat, lon
    except ValueError:
        return None


def set_at(scene, lat, lon) -> None:
    text = f"{float(lat):.6f},{float(lon):.6f}"
    if scene.fresing.maker.place_at != text:
        scene.fresing.maker.place_at = text


def read_text(scene, text: str | None = None) -> str:
    """The typed or pasted text read: "ok", "ask" (two ways to read it: ``state["choices"]``) or "no"."""
    mk, st = scene.fresing.maker, state(scene)
    if view := st.pop("map_view", None):
        view.close()
    mk.place_shape = ""
    if text is not None and mk.place_text != text:
        mk["place_text"] = text
    st.update(choices=(), message="", error="", sure=[])
    if not mk.place_text.strip():
        mk.place_at = ""
        return "no"
    r = geo.read_place(mk.place_text)
    if r.status == "ok":
        set_at(scene, r.lat, r.lon)
        st["message"] = ""
    else:
        mk.place_at = ""
        st["message"] = r.message
        st["choices"] = tuple(getattr(r, "choices", ()) or ()) if r.status == "ask" else ()
    return r.status


def text_changed(self, context) -> None:
    scene = self.id_data
    try:
        read_text(scene)
    except Exception as ex:  # noqa: BLE001 – a typed text never breaks the page
        print("Fresing Render: the place was not read:", ex)
    maker_window.redraw()


def square(scene) -> place_store.Square:
    """The square typed on the page (``PlaceStoreError`` = one sentence)."""
    ll = at(scene)
    if ll is None:
        raise place_store.PlaceStoreError("Paste a map link or type the coordinates of the place first")
    mk = scene.fresing.maker
    return place_store.Square.of(ll[0], ll[1], mk.place_width, mk.place_depth)


def set_square(scene, sq) -> None:
    mk = scene.fresing.maker
    set_at(scene, sq.lat, sq.lon)
    for key, v in (("place_width", sq.width), ("place_depth", sq.depth)):
        if abs(getattr(mk, key) - v) > 0.01:
            setattr(mk, key, v)


# ------------------------------------------------------------------------------------------------------ get: the fetch

def kept(scene):
    """What was fetched for this scene, None = nothing (read from its folder once a session)."""
    st = state(scene)
    if st["kept"] is None and not st["looked"]:
        st["looked"] = True
        try:
            st["kept"] = F.kept(scene)
        except F.Refused as ex:
            st["error"] = str(ex)
    return st["kept"]


def fits(scene) -> bool:
    """What was fetched is the square on the page."""
    k = state(scene)["kept"]
    try:
        return k is not None and k.square == square(scene)
    except place_store.PlaceStoreError:
        return False


def wants(scene, sq) -> tuple:
    """The sources of this square, with the photo from above and those of the far land when they are ticked."""
    mk = scene.fresing.maker
    return place_store.wants(sq, F.policy(), far=mk.place_far, photo=mk.place_far and mk.place_photo, air=mk.place_air)


def _photo(scene, k):
    """The fetched photo when it is ticked, None = none."""
    return k.photo if k is not None and scene.fresing.maker.place_air else None


def lay_photo(scene) -> None:
    """The photo on the ground of the place that stands, or off it, as the tick says – without making the place again."""
    from . import place_photo
    if not MP.stands(scene):
        return
    if not scene.fresing.maker.place_air:
        if place_photo.on(scene):
            MP.show_photo(scene, False)
        return
    k = kept(scene)
    # (what was fetched since may be another square, or have none: what lies there stays)
    photo = _photo(scene, k) if k is not None and MP.made(scene).get("square") == k.square.to_data() else None
    try:
        if photo is not None:
            MP.set_photo(scene, photo)
            return
    except (ValueError, OSError, RuntimeError):        # (its file is damaged: the project's own one)
        if not place_photo.on(scene) and not place_photo.kept(scene):
            raise
    if not place_photo.on(scene) and place_photo.kept(scene):
        MP.show_photo(scene, True)


def photo_changed(self, context) -> None:
    scene = self.id_data
    try:
        if not MP.busy():
            lay_photo(scene)
    except Exception as ex:  # noqa: BLE001 – a tick never breaks the page
        state(scene)["error"] = f"The photo could not be laid on the ground ({ex})"
    maker_window.redraw()


def fetch(scene, agree: bool = False, again: bool = False, on_done=None):
    """Get what is missing of the square. ``agree`` = the user pressed "Yes, fetch it" under the table."""
    st = state(scene)
    st.update(error="", sure=[])
    try:
        sq = square(scene)
        want = wants(scene, sq)
        if agree:
            F.agree(want)
        return F.start(scene, sq, want, again=again, on_done=lambda j: _fetched(j, on_done))
    except (F.Refused, place_store.PlaceStoreError) as ex:
        st["error"] = str(ex)
        return None


def _is_cover(path: str) -> bool:
    """A land-cover file (whole numbers of 8 bits) or heights (everything finer; a broken file too: its reader says so)."""
    import struct
    try:
        return _bits_are_8(path, struct)
    except (struct.error, OverflowError):
        return False


def _bits_are_8(path: str, struct) -> bool:
    with open(path, "rb") as f:
        head = f.read(16)
        if len(head) < 8 or head[:2] not in (b"II", b"MM"):
            return False
        e = "<" if head[:2] == b"II" else ">"
        big = struct.unpack(e + "H", head[2:4])[0] == 43
        f.seek(struct.unpack(e + ("Q" if big else "I"), head[8:16] if big else head[4:8])[0])
        n = struct.unpack(e + ("Q" if big else "H"), f.read(8 if big else 2))[0]
        for _ in range(min(n, 200)):
            row = f.read(20 if big else 12)
            if len(row) < 12:
                return False
            if struct.unpack(e + "H", row[:2])[0] == 258:
                return struct.unpack(e + "H", row[12:14] if big else row[8:10])[0] == 8
    return False


def from_files(scene, paths, metres: bool = False, on_done=None):
    """"From files…": a map (.osm, a saved answer) and GeoTIFFs of heights and land cover, told apart by what is in them."""
    st = state(scene)
    st.update(error="", sure=[])
    maps = [p for p in paths if not p.lower().endswith((".tif", ".tiff"))]
    tifs = [p for p in paths if p.lower().endswith((".tif", ".tiff"))]
    try:
        if len(maps) != 1:
            raise F.Refused("Pick one map file (.osm or .json), and with it the height and land cover files (.tif) if you have them"
                            if not maps else "Pick one map file only: two maps cannot be put together")
        cover = [p for p in tifs if _is_cover(p)]
        st["files"] = list(paths)
        return F.from_files(scene, square(scene), maps[0], [p for p in tifs if p not in cover], cover, metres=metres,
                            on_done=lambda j: _fetched(j, on_done))
    except (F.Refused, place_store.PlaceStoreError, OSError) as ex:
        st["error"] = str(ex)
        return None


def _fetched(j, then=None) -> None:
    scene = next((s for s in bpy.data.scenes if s.session_uid == j.scene_uid), None)
    if scene is None:
        return
    st = state(scene)
    was = st.get("kept")
    st.update(kept=j.kept, looked=True)
    if MP.stands(scene) and j.kept is not None and j.kept.roofs is not None and (was is None or was.roofs is None) \
            and MP.made(scene).get("square") == j.kept.square.to_data() and not MP.made(scene).get("roofs"):
        j.note = (j.note + " " if j.note else "") + "The true roofs are here: Make it again puts them on the houses."
    show_picture(scene)
    photo_changed(scene.fresing.maker, None)           # (only the photo was missing: the place stands already; never raises)
    if not bpy.app.background:
        from . import ops_panels
        ops_panels.undo_step("Real place fetched")
    if then:
        then(j)


# ------------------------------------------------------------------------------------------------- the check picture

def show_picture(scene, wait: bool | None = None) -> None:
    """Draw the check picture of what was fetched and show it in the maker's view (from above)."""
    st, k = state(scene), kept(scene)
    if k is None:
        return
    st["frame"] = place_picture.Frame(0.0, 0.0, k.square.width, k.square.depth)
    if st["pic"] is not None and st["pic"].square == k.square:
        _look(scene)
        return
    st.update(drawing=True, pic=None, tex=None)
    out: list = []

    def work():
        try:
            out.append(place_picture.draw(k.map, k.square))
        except Exception as ex:  # noqa: BLE001 – said on the page
            out.append(ex)

    uid = scene.session_uid

    def done():
        s = next((x for x in bpy.data.scenes if x.session_uid == uid), None)
        if s is None or state(s)["kept"] is not k:
            return None
        if not out:
            return 0.05
        st["drawing"] = False
        if isinstance(out[0], Exception):
            st["error"] = f"The check picture could not be drawn ({out[0]})"
        else:
            st["pic"] = out[0]
            _look(s)
        maker_window.redraw()
        return None

    if bpy.app.background if wait is None else wait:
        work()
        done()
        return
    threading.Thread(target=work, name="FR check picture", daemon=True).start()
    bpy.app.timers.register(done, first_interval=0.05)


def _region_3d():
    area = maker_window.area_of(maker_window.window())
    return (None, None) if area is None else (area, area.spaces.active.region_3d)


def _look(scene) -> None:
    from mathutils import Quaternion, Vector
    st = state(scene)
    st["view"] = True
    area, rv = _region_3d()
    if rv is None or st["pic"] is None:
        return
    if st["saved_view"] is None:
        st["saved_view"] = dict(p=rv.view_perspective, d=rv.view_distance, l=rv.view_location.copy(), r=rv.view_rotation.copy())
    x0, y0, x1, y1 = st["pic"].rect
    reg = maker_window.view_region(area)
    rw, rh = max(1.0, reg.width), max(1.0, reg.height)
    need = max((x1 - x0) * max(1.0, rh / rw), (y1 - y0) * max(1.0, rw / rh))
    rv.view_perspective = "ORTHO"
    rv.view_rotation = Quaternion((1.0, 0.0, 0.0, 0.0))
    rv.view_location = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0.0))
    rv.view_distance = max(2.0, need * 1.15 / 1.44)
    maker_window.redraw()


def hide_picture(scene) -> None:
    st = state(scene)
    st["view"] = False
    was, st["saved_view"] = st["saved_view"], None
    _area, rv = _region_3d()
    if was is not None and rv is not None:
        rv.view_perspective, rv.view_distance, rv.view_location, rv.view_rotation = was["p"], was["d"], was["l"], was["r"]
    maker_window.redraw()


def shown(scene) -> bool:
    st = S.get(scene.session_uid)
    return bool(st and st["view"] and st["pic"] is not None and st["open"])


def drag(scene, what: str, start, dx: float, dy: float) -> None:
    """One mouse step of a drag of the square (``start`` = its frame when the drag began)."""
    st = state(scene)
    st["frame"] = place_picture.moved(start, what, dx, dy)


def drop(scene) -> str:
    """The dragged square becomes the page's; returns why not ("" = done)."""
    st = state(scene)
    f, pic = st["frame"], st["pic"]
    try:
        sq = f.square(pic.square) if (f.x, f.y) != (0.0, 0.0) else place_store.Square.of(
            pic.square.lat, pic.square.lon, f.width, f.depth)
    except place_store.PlaceStoreError as ex:
        st["frame"] = place_picture.Frame(0.0, 0.0, pic.square.width, pic.square.depth)
        return str(ex)
    if scene.fresing.maker.place_shape and (sq.width, sq.depth) != (pic.square.width, pic.square.depth):
        st["frame"] = place_picture.Frame(0.0, 0.0, pic.square.width, pic.square.depth)
        return "Open the map to resize the drawn area."
    set_square(scene, sq)
    if (f.x, f.y) != (0.0, 0.0):                              # (the pasted link is another spot now)
        scene.fresing.maker["place_text"] = geo.in_words(round(sq.lat, 6), round(sq.lon, 6))
    st["sure"] = []
    return ""


# ------------------------------------------------------------------------------------------------------------- make

def country(scene):
    c = scene.fresing.maker.place_country
    return None if c == "AUTO" else "" if c == "PLAIN" else c


def water(scene):
    """Where the sea stands on a Dutch shore: "mean", "low", "high" or metres above NAP."""
    mk = scene.fresing.maker
    return float(mk.place_level) if mk.place_water == "OWN" else mk.place_water.lower()


def tide_words(sq) -> str:
    """The nearest gauge and its averages, in one line."""
    t = place_nl.tide_at(sq.lat, sq.lon)

    def m(v):
        return units.show(v, "distance", decimals=1)
    return f"{t.place}, {t.away / 1000:.0f} km away: low {m(t.low)}, mean {m(t.mean)}, high {m(t.high)} above NAP. Averages, not today's water."


def replaces(scene) -> list:
    """What a new Make would take away that the user made or changed, in words."""
    if MP.stands(scene):
        return MP.changes(scene)
    return MP.own_things(scene)


def make(scene, sure: bool = False, on_done=None):
    """Make the fetched place. When the user has work that would go, nothing starts and ``state["sure"]`` names it: the page
    asks; ``sure=True`` = replace it."""
    st = state(scene)
    j = MP.job()
    if sure and j and j.waiting and j.scene_uid == scene.session_uid:
        st.pop("marks", None)
        j.waiting = []
        j.state = "running"
        return j
    asked = st.pop("asked", None)
    st.update(error="", sure=[])
    k = kept(scene)
    if k is None:
        st["error"] = "Get the map first"
        return None
    now = MP._stamp(scene)
    if (not sure or asked != now) and (rows := MP.changes(scene, now) if MP.stands(scene) else MP.own_things(scene)):
        st.update(sure=rows, asked=now)
        return None
    st.pop("marks", None)
    try:
        level = water(scene)
        return MP.start(scene, (lambda: k.make(level)) if k.coast is not None else k.make, k.square, country(scene), None, lambda j: _made(j, on_done),
                        k.credits(), far=_far(scene, k), photo=_photo(scene, k), approved=now)
    except MP.PlaceRefused as ex:
        st["error"] = str(ex)
        return None


def _far(scene, k):
    """What the far land is made from, None = not ticked or not fetched."""
    mk = scene.fresing.maker
    return (k, mk.place_photo) if mk.place_far and "far_heights" in k.far else None


# ----------------------------------------------------------------------------------------- the far land (task 0863d)

def far_wants(scene, sq) -> tuple:
    """What the far land needs, and no more: the place's own files stay as they are – unless its folder cannot be read any more."""
    if far_broken(scene):
        return wants(scene, sq)
    return ("map", *(k for k in wants(scene, sq) if k in place_store.FAR))


def far_broken(scene) -> bool:
    """A kept file could not be read when the far land was last made: it is asked for again."""
    j = PL.job()
    return j is not None and j.damaged and j.scene_uid == scene.session_uid


def far_size(scene, sq) -> str:
    """How much the button brings in."""
    want = far_wants(scene, sq)
    if not far_broken(scene):
        want = [k for k in want if k in PL.L.MB and not place_store.look(F.folder(scene), sq, (k,))]
    return f"To fetch: about {max(1, round(place_store.expect(sq, want).mb))} MB."


def far_there(scene, sq) -> bool:
    """All of that is kept already."""
    return not far_broken(scene) and bool(F.folder(scene)) and place_store.look(F.folder(scene), sq, far_wants(scene, sq))


def far_land(scene, agree: bool = False, on_done=None):
    """The one button: what is missing is fetched, then the far land is made round the place that stands."""
    st = state(scene)
    st.update(error="", far_error="")
    try:
        sq = square(scene)
        if far_there(scene, sq):
            return PL.start(scene, scene.fresing.maker.place_photo, on_done)
        want = far_wants(scene, sq)
        if agree:
            F.agree(want)
        return F.start(scene, sq, want, again=place_store.FAR if far_broken(scene) else False, on_done=lambda j: _fetched(j, lambda _j: _far_fetched(j, on_done)))
    except (F.Refused, place_store.PlaceStoreError, PL.L.FarError) as ex:
        st["far_error"] = str(ex)
        return None


def _far_fetched(j, on_done) -> None:
    scene = next((s for s in bpy.data.scenes if s.session_uid == j.scene_uid), None)
    if scene is None:
        return
    st = state(scene)
    if not bpy.app.background:
        hide_picture(scene)
    if j.kept is None or "far_heights" not in j.kept.far:
        st["far_error"] = j.note or "The heights of the far land did not come: try again later"
        return
    try:
        PL.start(scene, scene.fresing.maker.place_photo, on_done)
    except PL.L.FarError as ex:
        st["far_error"] = str(ex)


def far_changed(self, context) -> None:
    """The tick taken off takes the far land away."""
    scene = self.id_data
    if not self.place_far:
        if PL.busy() and PL.job().scene_uid == scene.session_uid:
            PL.cancel()
        PL.remove(scene)
    maker_window.redraw()


def _made(j, then=None) -> None:
    scene = next((s for s in bpy.data.scenes if s.session_uid == j.scene_uid), None)
    if scene is None:
        return
    state(scene)["piece"] = ""                                # (what was picked went with the old place)
    from . import place_photo
    if place_photo.on(scene) != bool(scene.fresing.maker.place_air):         # ticked, or not any more, while it was made
        photo_changed(scene.fresing.maker, None)
    if not bpy.app.background:
        from . import ops_maker_terrain, ops_panels
        hide_picture(scene)
        if maker_window.window() is not None:
            ops_maker_terrain.frame_on_terrain(scene)
        ops_panels.undo_step("Make the real place")
        maker_window.say("The place is made: " + j.result["words"]
                         + (" · " + MP.BUILD_OFF if MP.BUILD_OFF in j.result["notes"] else ""))
    if then:
        then(j)


# --------------------------------------------------------------------------------------------- put the machine there

def machines(scene) -> list:
    from . import maker_terrain
    return maker_terrain._roots(scene)


def put_at(scene, x: float, y: float) -> str:
    """The machine's middle at (x, y) on the ground, level or with the slope as picked on the page; what it stands on."""
    return MP.put_machine(scene, machines(scene), (x, y), scene.fresing.maker.place_stand == "SLOPE")


def credit_lines(scene) -> list:
    try:
        from . import place_photo
        photo, k = place_photo.on(scene) or scene.fresing.maker.place_air, state(scene)["kept"]
        return k.credits(photo) if k is not None and fits(scene) else F.credits(scene, photo)
    except Exception:  # noqa: BLE001 – a folder that is gone is said on its own line
        return []


# ------------------------------------------------------------------------- the invented village (tour, PC check, pictures)

TEST_MAP = "test_place.json.gz"           # tests/data/place/village.json, packed: nothing in it exists
TEST_AT = (44.0, -30.0)                   # … in the open Atlantic
TEST_MACHINE = (-40.0, -64.0)             # a meadow in it


def test_kept(side: float = 300.0) -> place_store.Kept:
    """The invented village as if it had been fetched, on gentle hills; no network."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", TEST_MAP)
    k = place_store.from_files(place_store.Square.of(*TEST_AT, side), path)[1]
    a = k.square.area()
    n, m = a.shape
    y, x = np.mgrid[0:n, 0:m] * a.step - (np.array([n, m]) - 1)[:, None, None] * a.step / 2
    k.heights = 24.0 + 3.0 * np.sin(x / 90.0 + 0.6) * np.cos(y / 110.0) + 0.012 * y
    k.surface = False
    return k


def set_up_test(scene, side: float = 300.0, far: bool = False, *, approved=None) -> dict:
    """Make the test village and put the machine on its meadow, optionally with invented far land.
    A check that replaces its own edits passes the exact stamp it approved, just like the page."""
    k = test_kept(side)
    set_at(scene, *TEST_AT)
    set_square(scene, k.square)
    st = state(scene)
    st.update(kept=k, looked=True)
    got = MP.make_now(scene, k.make, k.square, country(scene), None, k.credits(), far=(PL.L.Invented(), False) if far else None,
                      photo=_photo(scene, k), approved=approved)
    if machines(scene):
        put_at(scene, *TEST_MACHINE)
    from . import world
    from ..core import studio
    s = scene.fresing
    live, s.live_update = s.live_update, False
    try:
        for key, v in studio.look_settings("SUN", s.background).items():
            setattr(s, key, v)
    finally:
        s.live_update = live
    world.apply(scene, s)
    return got


def test_camera(scene, name: str):
    """From the end of the meadow: the machine, the houses and the street behind it."""
    from mathutils import Vector
    from . import cameras, maker_terrain
    t = maker_terrain.current(scene)
    x, y = TEST_MACHINE
    cam = cameras.add_camera(scene, "HIGH", 28.0, name)
    a, b = (x - 24.0, y - 28.0), (x + 2.0, y + 9.0)
    at, to = Vector((*a, t.height(*a) + 8.0)), Vector((*b, t.height(*b) + 2.5))
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    return cam


def far_camera(scene, name: str):
    """From above the village, over its last houses to the lake, the town and the mountains."""
    from mathutils import Matrix, Vector
    from . import cameras, maker_terrain, surroundings
    x0, y0, x1, y1 = maker_terrain.current(scene).rect
    cam = cameras.add_camera(scene, "HIGH", 26.0, name)
    at, to = Vector((0.62 * x1, 1.1 * y0, 95.0)), Vector((-0.35 * x1, 1.5 * y1, 22.0))
    cam.matrix_world = Matrix.Translation(at) @ (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    scene.camera = cam
    surroundings.fix_clip(scene)
    return cam


def check_far(scene) -> str:
    """The far land in numbers; raises when it does not stand, does not meet the square's edge or could be picked."""
    d, obs = PL.about(scene), PL.objects(scene)
    if not PL.stands(scene):
        raise RuntimeError("there is no far land behind this place")
    if any(not o.hide_select or o.visible_shadow for o in obs.values()):
        raise RuntimeError("the far land can be picked or throws shadows")
    gap = PL.gap(scene)
    if gap > 0.01:
        raise RuntimeError(f"the far land stands {gap:.2f} m off the square's edge")
    return f"{d['triangles']:,} triangles in {len(obs)} pieces, no gap at the square's edge"


def check_test(scene) -> str:
    """The village in numbers; raises when something of it is missing."""
    from . import ground_drag, maker_roads, maker_scatter, maker_site, maker_terrain
    t = maker_terrain.current(scene)
    if t is None or not MP.stands(scene):
        raise RuntimeError("no place stands in this project")
    nb, nr = len(maker_site.buildings(scene)), len(maker_roads.R.roads(t))
    if nb < 60 or nr < 5 or not maker_scatter.layers(scene):
        raise RuntimeError(f"{nb} buildings and {nr} streets stand there: the village has more")
    if not any("OpenStreetMap" in x for x in MP.credit(scene)):
        raise RuntimeError("the pictures of this place would not name OpenStreetMap")
    if any(not ground_drag.stands_there(r) for r in machines(scene)):
        raise RuntimeError("the machine does not stand on the ground")
    if said := MP.changes(scene):
        raise RuntimeError("changed since it was made: " + ", ".join(said))
    return f"{nb} buildings, {nr} streets, {len(MP.credit(scene))} source named in pictures"


# -------------------------------------------------------------------------------------------------------- the operators

class _Op:
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None


class FRESING_OT_place_page(_Op, bpy.types.Operator):
    """A real place in the world as the ground round the machine: search and draw on a map or paste a link. Its ground, streets, water, trees and buildings are made. Opens its own page here; Back brings you to the Outdoor steps"""
    bl_idname = "fresing.place_page"
    bl_label = "Real place…"
    on: BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"}, description="Open the page, or go back")

    @classmethod
    def description(cls, context, properties):
        return " ".join(cls.__doc__.split()) if properties.on else "Back to the Outdoor tab's steps: everything a place made can be changed there"

    def execute(self, context):
        st = state(context.scene)
        st["open"] = self.on
        if not self.on:
            if view := st.pop("map_view", None):
                view.close()
            hide_picture(context.scene)
        elif not at(context.scene) and bpy.ops.fresing.place_map.poll() and not F.map_access()[2]:
            bpy.ops.fresing.place_map("EXEC_DEFAULT")
        elif kept(context.scene) is not None and not MP.stands(context.scene):
            show_picture(context.scene)
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_place_paste(_Op, bpy.types.Operator):
    """Takes the link or the coordinates you copied. In your browser: open a map, click the spot, copy the address of the page, then press this"""
    bl_idname = "fresing.place_paste"
    bl_label = "Paste"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        text = " ".join((context.window_manager.clipboard or "").split())[:600]
        if not text:
            self.report({"WARNING"}, "Nothing was copied: copy a map link first")
            return {"CANCELLED"}
        if read_text(context.scene, text) == "no":
            self.report({"WARNING"}, state(context.scene)["message"])
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_place_choose(_Op, bpy.types.Operator):
    """The two numbers can be read both ways round: this is the place you mean"""
    bl_idname = "fresing.place_choose"
    bl_label = "This place"
    bl_options = {"UNDO", "INTERNAL"}
    index: IntProperty(options={"HIDDEN"}, description="Which of the two")

    def execute(self, context):
        st = state(context.scene)
        if not 0 <= self.index < len(st["choices"]):
            return {"CANCELLED"}
        set_at(context.scene, *st["choices"][self.index][:2])
        st.update(choices=(), message="")
        return {"FINISHED"}


class FRESING_OT_place_get(_Op, bpy.types.Operator):
    """Gets the map, the heights and the land cover of this square, in the Netherlands also its roofs and the photo from above when it is ticked, from the servers in the list. Only what is missing is asked for; the files are kept beside your project"""
    bl_idname = "fresing.place_get"
    bl_label = "Get the map"
    agree: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The list was agreed to")
    again: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Ask the servers again although it is there")

    @classmethod
    def description(cls, context, properties):
        if properties.agree:
            return ("Sends the square's corners to the servers in the list above and nothing else. The app remembers this yes "
                    "on this PC; it asks again when a server is added")
        return " ".join(cls.__doc__.split())

    def execute(self, context):
        if fetch(context.scene, self.agree, self.again) is None:
            self.report({"WARNING"}, state(context.scene)["error"])
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_place_files(_Op, bpy.types.Operator):
    """Makes the place from files you have: one map (.osm, or an answer you saved) and, when you have them, GeoTIFFs with heights and land cover. Works without a network. Select them all at once"""
    bl_idname = "fresing.place_files"
    bl_label = "From files…"
    filepath: StringProperty(subtype="FILE_PATH", options={"HIDDEN", "SKIP_SAVE"}, description="The map file")
    directory: StringProperty(subtype="DIR_PATH", options={"HIDDEN", "SKIP_SAVE"}, description="Its folder")
    files: CollectionProperty(type=bpy.types.OperatorFileListElement, options={"HIDDEN", "SKIP_SAVE"},
                              description="The files picked")
    filter_glob: StringProperty(default="*.osm;*.json;*.gz;*.xml;*.tif;*.tiff", options={"HIDDEN"}, description="What is shown")
    metres: BoolProperty(name="The heights are metres", options={"SKIP_SAVE"},
                         description="Tick it when the app asked whether the height file is in metres and it is")

    def invoke(self, context, event):
        try:
            square(context.scene)
        except place_store.PlaceStoreError as ex:
            self.report({"WARNING"}, str(ex))
            return {"CANCELLED"}
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        paths = [os.path.join(self.directory, f.name) for f in self.files if f.name] or ([self.filepath] if self.filepath else [])
        if from_files(context.scene, paths, self.metres) is None:
            self.report({"WARNING"}, state(context.scene)["error"])
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_place_metres(_Op, bpy.types.Operator):
    """The height file does not say its unit: yes, its numbers are metres. Reads the same files again"""
    bl_idname = "fresing.place_metres"
    bl_label = "Yes, metres"

    def execute(self, context):
        if from_files(context.scene, state(context.scene).get("files") or [], True) is None:
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_place_cancel(_Op, bpy.types.Operator):
    """Stops at once. What was fetched before stays, and nothing in the project changes"""
    bl_idname = "fresing.place_cancel"
    bl_label = "Cancel"
    fr_client_view = "only stops what runs: nothing in the project changes"

    def execute(self, context):
        if not (F.cancel() if F.busy() else PL.cancel() if PL.busy() else MP.cancel()):
            return {"CANCELLED"}
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_place_picture(_Op, bpy.types.Operator):
    """Shows the map that was fetched, from above, with your square – or puts the 3D view back. Drag the square to move it, a corner or a side to make it larger or smaller"""
    bl_idname = "fresing.place_picture"
    bl_label = "Check picture"

    def execute(self, context):
        if shown(context.scene):
            hide_picture(context.scene)
        else:
            show_picture(context.scene)
        return {"FINISHED"}


class FRESING_OT_place_make(_Op, bpy.types.Operator):
    """Makes the place: ground, paint, plants, water, streets with their crossings, buildings and the sea. A bar shows how far it is; Cancel leaves everything as it was. Ctrl+Z takes the whole place away again"""
    bl_idname = "fresing.place_make"
    bl_label = "Make this place"
    sure: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="Replace what was changed")

    @classmethod
    def description(cls, context, properties):
        if properties.sure:
            return "Replaces the listed edits with the new place. Ctrl+Z brings your edits back"
        return " ".join(cls.__doc__.split())

    def execute(self, context):
        st = state(context.scene)
        if make(context.scene, self.sure) is None:
            if st["error"]:
                self.report({"WARNING"}, st["error"])
            maker_window.redraw()
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_place_far(_Op, bpy.types.Operator):
    """The real hills, woods, fields, towns and water behind the place, out to the horizon. Gets only what is missing, then makes it round the place that stands; the place itself stays as it is. Ctrl+Z takes it away again"""
    bl_idname = "fresing.place_far"
    bl_label = "Get the far land"
    agree: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, description="The list was agreed to")

    @classmethod
    def description(cls, context, properties):
        if properties.agree:
            return "Sends what the list above says to its server and nothing else. The app remembers this yes on this PC"
        return " ".join(cls.__doc__.split())

    def execute(self, context):
        if far_land(context.scene, self.agree) is None:
            self.report({"WARNING"}, state(context.scene)["far_error"])
            maker_window.redraw()
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_place_hold(_Op, bpy.types.Operator):
    """While the pieces of a place are put down: the view can be turned and Cancel pressed; everything else waits a moment"""
    bl_idname = "fresing.place_hold"
    bl_label = "The place is being put down"

    LOOK = {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE", "MOUSEMOVE", "INBETWEEN_MOUSEMOVE",
            "TRACKPADPAN", "TRACKPADZOOM", "MOUSEROTATE", "WINDOW_DEACTIVATE", "NONE"}

    def invoke(self, context, event):
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        j = MP.job()
        if j is None or not MP.busy():
            return {"FINISHED", "PASS_THROUGH"}
        if event.type == "ESC" and event.value == "PRESS":
            MP.cancel()
            return {"RUNNING_MODAL"}
        if longjob.swallow_undo(self, context, event, "making of the place"):
            return {"RUNNING_MODAL"}
        if event.type in self.LOOK or event.type.startswith("TIMER") or self._on_page(context, event):
            return {"PASS_THROUGH"}
        return {"RUNNING_MODAL"}

    @staticmethod
    def _on_page(context, event) -> bool:
        """The mouse is over the maker's page (its Cancel button; the rest of it is grey meanwhile)."""
        if maker_window.window() != context.window or event.type not in ("LEFTMOUSE", "RIGHTMOUSE"):
            return False
        area = maker_window.area_of(context.window)
        r = next((r for r in area.regions if r.type == "TOOLS"), None) if area is not None else None
        return r is not None and event.type == "LEFTMOUSE" and r.x <= event.mouse_x < r.x + r.width \
            and r.y <= event.mouse_y < r.y + r.height


def hold() -> None:
    """Every window keeps its clicks and Ctrl+Z while the place is put down: an undo step made in between would hold a half
    place."""
    for win in bpy.context.window_manager.windows:
        if win.screen is not None:
            with bpy.context.temp_override(window=win):
                bpy.ops.fresing.place_hold("INVOKE_DEFAULT")


class FRESING_OT_place_show_changes(_Op, bpy.types.Operator):
    """Frames the changed pieces in the 3D view and outlines them until you answer"""
    bl_idname = "fresing.place_show_changes"
    bl_label = "Show changes in the view"

    def execute(self, context):
        from . import place_changes
        scene = context.scene
        hide_picture(scene)
        j = MP.job()
        now = j.approved if j and j.waiting and j.scene_uid == scene.session_uid else state(scene).get("asked")
        if not now:
            return {"CANCELLED"}
        boxes = list(place_changes.boxes(scene, MP.made(scene), now))
        if not boxes:
            return {"CANCELLED"}
        state(scene)["marks"] = boxes
        area, rv = _region_3d()
        if rv is not None:
            lo, hi = np.min(boxes, axis=(0, 1)), np.max(boxes, axis=(0, 1))
            rv.view_perspective = "ORTHO"
            rv.view_location = (lo + hi) / 2
            rv.view_distance = max(3.0, 1.3 * float(np.linalg.norm(hi - lo)))
            area.tag_redraw()
        return {"FINISHED"}


def _draw_marks(boxes):
    import gpu
    from gpu_extras.batch import batch_for_shader
    vertices = []
    for lo, hi in boxes:
        corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        for mask in (1, 2, 4):
            for i in range(8):
                if not i & mask:
                    vertices.extend((corners[i], corners[i | mask]))
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    shader.uniform_float("color", (1.0, 0.42, 0.03, 1.0))
    batch_for_shader(shader, "LINES", {"pos": vertices}).draw(shader)


class FRESING_OT_place_keep(_Op, bpy.types.Operator):
    """Leaves everything as it is: nothing is made"""
    bl_idname = "fresing.place_keep"
    bl_label = "Keep mine"

    def execute(self, context):
        j = MP.job()
        if j and j.waiting and j.scene_uid == context.scene.session_uid:
            j.cancel()
        state(context.scene).pop("marks", None)
        state(context.scene).pop("asked", None)
        state(context.scene)["sure"] = []
        maker_window.redraw()
        return {"FINISHED"}


class FRESING_OT_place_put(_Op, bpy.types.Operator):
    """Puts the machine on the ground where you click in the view: its middle comes there and its lowest parts stand on the ground. Click again to move it; Esc ends"""
    bl_idname = "fresing.place_put"
    bl_label = "Click where the machine goes"
    RUNNING = {"op": None}

    @classmethod
    def poll(cls, context):
        return context.scene is not None

    def invoke(self, context, event):
        scene = context.scene
        area = maker_window.area_of(maker_window.window())
        if not machines(scene):
            self.report({"WARNING"}, "There is no machine in this project yet: import one first")
            return {"CANCELLED"}
        if area is None or not MP.stands(scene):
            self.report({"WARNING"}, "Make the place first")
            return {"CANCELLED"}
        if self.RUNNING["op"] is not None:
            return {"CANCELLED"}
        self._area, self._scene = area, scene
        self.RUNNING["op"] = True
        hide_picture(scene)
        maker_window.say("Click on the ground where the machine goes · Esc ends")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _over(self) -> set:
        self.RUNNING["op"] = None
        maker_window.done()
        return {"FINISHED"}

    def cancel(self, context):
        self.RUNNING["op"] = None

    def modal(self, context, event):
        from . import ops_maker_terrain, ops_panels
        try:
            if maker_window.window() is None or not self._area.spaces or context.scene != self._scene:
                return self._over()
        except ReferenceError:
            return self._over()
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            return self._over()
        if event.type != "LEFTMOUSE" or event.value != "PRESS":
            return {"PASS_THROUGH"}
        ray = ray_at(self._area, event)
        if ray is None:
            return {"PASS_THROUGH"}
        t = ops_maker_terrain.terrain(self._scene)
        hit = t.ray(*ray) if t is not None else None
        if hit is None:
            maker_window.say("Click on the ground of the place · Esc ends", bad=True)
            return {"RUNNING_MODAL"}
        try:
            words = put_at(self._scene, hit[0], hit[1])
        except Exception as ex:  # noqa: BLE001 – said, the tool goes on
            maker_window.say(str(ex), bad=True)
            return {"RUNNING_MODAL"}
        ops_panels.undo_step("Put the machine there")
        maker_window.say(f"{words} · click again to move it · Esc ends")
        return {"RUNNING_MODAL"}


def ray_at(area, event):
    """(start, direction) of the view's ray under the mouse; None over the page and outside the view."""
    from bpy_extras.view3d_utils import region_2d_to_origin_3d, region_2d_to_vector_3d
    region = maker_window.view_region(area)
    if region is None:
        return None
    x, y = event.mouse_x - region.x, event.mouse_y - region.y
    if not (0 <= x < region.width and 0 <= y < region.height):
        return None
    tools = next((r for r in area.regions if r.type == "TOOLS"), None)
    if tools is not None and tools.width > 1 and tools.x <= event.mouse_x < tools.x + tools.width \
            and tools.y <= event.mouse_y < tools.y + tools.height:
        return None
    rv = area.spaces.active.region_3d
    return (tuple(region_2d_to_origin_3d(region, rv, (x, y))), tuple(region_2d_to_vector_3d(region, rv, (x, y))))


def _floor(area, event):
    """(x, y, metres per pixel) on the picture under the mouse."""
    ray = ray_at(area, event)
    if ray is None or abs(ray[1][2]) < 1e-6:
        return None
    (ox, oy, oz), (dx, dy, dz) = ray
    k = -oz / dz
    region, rv = maker_window.view_region(area), area.spaces.active.region_3d
    from bpy_extras.view3d_utils import region_2d_to_origin_3d
    a, b = (region_2d_to_origin_3d(region, rv, (p, 10)) for p in (10, 110))
    return ox + k * dx, oy + k * dy, max((b - a).length / 100.0, 1e-6)


class FRMAKER_OT_place_drag(bpy.types.Operator):
    """The check picture: drag the square to move it, a corner or a side to make it larger or smaller"""
    bl_idname = "frmaker.place_drag"
    bl_label = "Check picture: move the square"
    bl_options = set()

    @classmethod
    def poll(cls, context):
        return context.scene is not None and maker_window.is_view(context) and shown(context.scene) \
            and not F.busy() and not MP.busy() and not PL.busy()

    def invoke(self, context, event):
        st = state(context.scene)
        f = _floor(context.area, event)
        what = place_picture.grab(st["frame"], f[0], f[1], REACH_PX * f[2]) if f is not None else ""
        if what and context.scene.fresing.maker.place_shape:
            what = "move"
        if not what:
            return {"PASS_THROUGH"}
        self._area, self._scene, self._what, self._from, self._start = context.area, context.scene, what, f[:2], st["frame"]
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        st = S.get(self._scene.session_uid) if context.scene == self._scene else None
        if st is None or st["pic"] is None or st["frame"] is None:
            return {"CANCELLED"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            st["frame"] = self._start
            maker_window.redraw()
            return {"CANCELLED"}
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            f = _floor(self._area, event)
            if f is not None:
                drag(self._scene, self._what, self._start, f[0] - self._from[0], f[1] - self._from[1])
                maker_window.redraw()
        elif event.type == "LEFTMOUSE" and event.value == "RELEASE":
            if st["frame"] != self._start:
                why = drop(self._scene)
                if why:
                    maker_window.say(why, bad=True)
                else:
                    from . import ops_panels
                    ops_panels.undo_step("Move the square")
            maker_window.redraw()
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


# -------------------------------------------------------------------------------------------------------- the drawing

def _texture(pic):
    import gpu
    data = np.ascontiguousarray(pic.pixels, np.float32).ravel() / 255.0
    return gpu.types.GPUTexture((pic.pixels.shape[1], pic.pixels.shape[0]), format="RGBA8",
                                data=gpu.types.Buffer("FLOAT", data.size, data))


def check_outline(text, frame):
    """Keep the chosen boundary distinct from the rectangle the servers returned."""
    from ..core.place_shape import from_json
    if not text:
        return []
    try:
        shape = from_json(text)
    except ValueError:
        return []
    if shape.kind == "CIRCLE":
        angle = np.arange(128) * np.pi / 64
        return list(zip(frame.x + shape.radius*np.cos(angle), frame.y + shape.radius*np.sin(angle)))
    return [(frame.x+x, frame.y+y) for x, y in shape.points]


def draw_view() -> None:
    ctx = bpy.context
    scene = ctx.scene
    if scene is None or not maker_window.is_view(ctx):
        return
    st = S.get(scene.session_uid)
    if st and st.get("marks") and (st["sure"] or MP.busy() and MP.job().waiting):
        _draw_marks(st["marks"])
    if not shown(scene):
        return
    import gpu
    from gpu_extras.batch import batch_for_shader

    from . import ui_colours
    st = state(scene)
    pic, f = st["pic"], st["frame"]
    if st["tex"] is None:
        st["tex"] = _texture(pic)
    x0, y0, x1, y1 = pic.rect
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("ALPHA")
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")

    def area(a, b, c, d, colour):
        flat.uniform_float("color", colour)
        batch_for_shader(flat, "TRI_FAN", {"pos": [(a, b, 0.0), (c, b, 0.0), (c, d, 0.0), (a, d, 0.0)]}).draw(flat)

    far = 60.0 * max(x1 - x0, y1 - y0)
    paper = tuple(v / 255.0 for v in place_picture.PAPER)
    area(-far, -far, far, far, (*paper, 1.0))
    sh = gpu.shader.from_builtin("IMAGE")
    sh.uniform_sampler("image", st["tex"])
    batch_for_shader(sh, "TRI_FAN", {"pos": [(x0, y0, 0.0), (x1, y0, 0.0), (x1, y1, 0.0), (x0, y1, 0.0)],
                                     "texCoord": [(0, 0), (1, 0), (1, 1), (0, 1)]}).draw(sh)
    a, b, c, d = f.rect
    dim = (0.10, 0.10, 0.12, 0.34)                       # what lies outside the square, darker (the map is light in any theme)
    area(-far, -far, far, b, dim)
    area(-far, d, far, far, dim)
    area(-far, b, a, d, dim)
    area(c, b, far, d, dim)
    accent = (*tuple(ui_colours.palette().app.floats("fill"))[:3], 1.0)
    rv = ctx.region_data
    px = rv.view_distance * 1.44 / max(ctx.region.width, ctx.region.height, 1)
    w = 1.5 * px
    outline = check_outline(scene.fresing.maker.place_shape, f)
    frame_colour = (0.25, 0.26, 0.28, 0.55) if outline else accent
    for r in ((a - w, b - w, c + w, b + w), (a - w, d - w, c + w, d + w), (a - w, b - w, a + w, d + w), (c - w, b - w, c + w, d + w)):
        area(*r, frame_colour)
    if outline:
        for thickness, colour in ((3.0, (1., 1., 1., 1.)), (1.8, accent)):
            strip = []
            for p, q in zip(outline, outline[1:] + outline[:1]):
                length = max(float(np.hypot(q[0]-p[0], q[1]-p[1])), 1e-8)
                dx, dy = (q[1]-p[1])/length, (p[0]-q[0])/length
                strip.extend((x+dx*t*px, y+dy*t*px, 0.) for (x, y), t in
                             ((p, thickness), (p, -thickness), (q, -thickness),
                              (q, -thickness), (q, thickness), (p, thickness)))
            flat.uniform_float("color", colour)
            batch_for_shader(flat, "TRIS", {"pos": strip}).draw(flat)
        gpu.state.blend_set("NONE")
        return
    k = HANDLE_PX * 0.5 * px * 1.6
    for hx, hy in f.handles().values():
        area(hx - k, hy - k, hx + k, hy + k, accent)
        area(hx - 0.55 * k, hy - 0.55 * k, hx + 0.55 * k, hy + 0.55 * k, (1.0, 1.0, 1.0, 1.0))
    gpu.state.blend_set("NONE")


def draw_words() -> None:
    ctx = bpy.context
    scene = ctx.scene
    if scene is not None and maker_window.is_view(ctx) and (view := S.get(scene.session_uid, {}).get("map_view")):
        from . import place_map_view
        place_map_view.draw(view, ctx)
        return
    if scene is None or not shown(scene) or not maker_window.is_view(ctx):
        return
    import blf
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    f = state(scene)["frame"]
    a, b, c, d = f.rect
    text = (0.08, 0.08, 0.10, 1.0)                       # dark words on the light map, in any theme
    blf.size(0, 13)
    blf.color(0, *text)
    blf.enable(0, blf.SHADOW)
    blf.shadow(0, 5, 1.0, 1.0, 1.0, 0.9)
    for word, at_, mid in ((units.show(f.width, "distance", trim=True), (f.x, b, 0.0), (0.5, -1.7)),
                           (units.show(f.depth, "distance", trim=True), (c, f.y, 0.0), (-0.15, -0.4)), ("N ↑", (f.x, d, 0.0), (0.5, 0.8))):
        p = location_3d_to_region_2d(ctx.region, ctx.region_data, at_)
        if p is not None:
            w, h = blf.dimensions(0, word)
            blf.position(0, p.x - mid[0] * w + (12 if mid[0] < 0 else 0), p.y + mid[1] * h + (8 if mid[1] > 0 else -4), 0)
            blf.draw(0, word)
    blf.disable(0, blf.SHADOW)


@persistent
def _on_load(*_args) -> None:
    forget()
    FRESING_OT_place_put.RUNNING["op"] = None


_BEFORE_UNDO = {}


def _place_id(scene):
    from . import maker_terrain
    coll = maker_terrain.collection(scene)
    return coll.session_uid if coll and MP.PART in coll else None


@persistent
def _before_undo(*_args):
    _BEFORE_UNDO.clear()
    _BEFORE_UNDO.update((s.session_uid, _place_id(s)) for s in bpy.data.scenes)


@persistent
def _on_undo(*_args) -> None:
    """After an undo the fetched place may be another: read again when the page asks."""
    for scene in bpy.data.scenes:
        if _BEFORE_UNDO.get(scene.session_uid) != _place_id(scene):
            MP.release_picks(scene)
            if scene.session_uid in S:
                state(scene).update(sure=[], asked=None)
    for uid, st in list(S.items()):
        s = next((x for x in bpy.data.scenes if x.session_uid == uid), None)
        if s is None:
            S.pop(uid, None)
            continue
        st["piece"] = ""                                      # another place may stand there now: pick again
        said = F.said(s)
        if st["kept"] is not None and (not said or said["square"] != st["kept"].square):
            st.update(kept=None, looked=False, pic=None, tex=None, view=False)
        elif st["kept"] is None and said:                     # (a redo brought it back)
            st["looked"] = False


# the page's own settings (task 0880b: they stand on ``scene.fresing.maker``)
MAKER_PROPS = {
    "place_shape": StringProperty(
        name="Drawn area", default="", options={"HIDDEN"},
        description="The area drawn on the map in metres from the picked spot. Empty uses the width and depth"),
    "place_text": StringProperty(
        name="Place", default="", update=text_changed,
        description="Where the place is: a link copied from OpenStreetMap, Google Maps, Bing or Apple Maps, or coordinates "
                    "such as 53.5373 N 9.918 E. It is read here; nothing is sent"),
    "place_at": StringProperty(
        name="Picked spot", default="", options={"HIDDEN"}, description="The spot that was read: latitude, longitude"),
    "place_width": units_fields.shown_in(FloatProperty(
        name="Width", default=500.0, min=50.0, max=12000.0, subtype="DISTANCE", unit="LENGTH",
        description="How far the place reaches from west to east. From 2 km on the ground is coarser and it takes minutes to "
                    "make. Easier: drag the sides on the check picture"), "distance"),
    "place_depth": units_fields.shown_in(FloatProperty(
        name="Depth", default=500.0, min=50.0, max=12000.0, subtype="DISTANCE", unit="LENGTH",
        description="How far the place reaches from south to north. Easier: drag the sides on the check picture"), "distance"),
    "place_country": EnumProperty(
        name="Crossings", default="AUTO",
        description="How crossings and roundabouts look where streets meet. Each can be changed afterwards in step Roads",
        items=[("AUTO", "By the place", "Dutch crossings in the Netherlands, plain ones elsewhere", 0),
               ("PLAIN", "Plain", "Corners and stop lines, no country's own markings", 1),
               ("NL", "Netherlands", "Red cycle paths and shark's teeth", 2),
               ("DE", "Germany", "Block give-way lines", 3),
               ("GB", "United Kingdom", "Traffic on the left", 4),
               ("FR", "France", "Block give-way lines, red lorry strip", 5),
               ("US", "United States", "Stop lines all round, wide corners", 6)]),
    "place_stand": EnumProperty(
        name="The machine stands", default="LEVEL",
        description="How the machine stands on ground that is not flat",
        items=[("LEVEL", "Level", "Upright, on its lowest parts", 0),
               ("SLOPE", "With the slope", "Leaning with the ground, resting on at least three places", 1)]),
    "place_water": EnumProperty(
        name="Water", default="MEAN",
        description="Where the sea stands on a Dutch shore: averages of the nearest tide gauge. Press Make it again after a change",
        items=[("LOW", "Low", "Average low tide: the most beach", 0), ("MEAN", "Mean", "The average sea level", 1),
               ("HIGH", "High", "Average high tide", 2), ("OWN", "Own", "A level you type", 3)]),
    "place_level": units_fields.shown_in(FloatProperty(
        name="Level above NAP", default=0.0, min=-5.0, max=6.0, subtype="DISTANCE", unit="LENGTH",
        description="Where the sea stands, above the Dutch zero level (NAP). Below it is minus"), "distance"),
    "place_air": BoolProperty(
        name="Photo from above on the ground", default=False, update=photo_changed,
        description="The ground wears a photo taken from a plane when the camera looks from high up: a little from 60 m above the "
                    "ground, all of it from 120 m. Lower down the app's own grounds stay, because the photo has houses, cars and "
                    "shadows lying flat on it. The view shows it when it is set to Rendered. Only in the Netherlands"),
    "place_far": BoolProperty(
        name="Land to the horizon", default=True, update=far_changed,
        description="Behind the square the real hills, woods, fields, towns and water go on for 30 km. It is fetched and made "
                    "with the place. Taking the tick off takes the far land away"),
    "place_photo": BoolProperty(
        name="Satellite photo on it", default=False,
        description="The far land takes its colours from a satellite photo of 2021; off: from what grows there. The app asks "
                    "before it gets the photo (10 to 30 MB). The ground close by never shows it"),
}


CLASSES = (FRESING_OT_place_page, FRESING_OT_place_paste, FRESING_OT_place_choose, FRESING_OT_place_get, FRESING_OT_place_files,
           FRESING_OT_place_metres, FRESING_OT_place_cancel, FRESING_OT_place_picture, FRESING_OT_place_make, FRESING_OT_place_far,
           FRESING_OT_place_hold, FRESING_OT_place_show_changes, FRESING_OT_place_keep, FRESING_OT_place_put, FRMAKER_OT_place_drag)
HANDLERS = (("undo_pre", _before_undo), ("redo_pre", _before_undo),
            ("load_post", _on_load), ("undo_post", _on_undo), ("redo_post", _on_undo))


def register():
    MP.register()
    MP.HOLD[:] = [hold]
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    if bpy.app.background:
        return
    space = bpy.types.SpaceView3D
    _H.append(space.draw_handler_add(draw_view, (), "WINDOW", "POST_VIEW"))
    _H.append(space.draw_handler_add(draw_words, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
        _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_place_drag.bl_idname, "LEFTMOUSE", "PRESS", head=True)))


def unregister():
    MP.unregister()
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    forget()
