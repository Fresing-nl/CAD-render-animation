"""**Railways** in Real place (task 0906b): the tick on the page, and the map's railway put down as the tracks of the Outdoor tab's
step Railway tracks (0904c) – each can be picked, moved, changed and taken away there. The numbers: ``core/place_rails.py``.

``making`` = what the job works out in its thread, ``steps`` = putting the tracks down in the scene a place is made in, ``look`` /
``said`` = what the map has, in words, before anything is made (worked out beside the check picture)."""

from __future__ import annotations

import threading

import bpy
from bpy.props import BoolProperty

from ..core import place_rails as C
from ..core import place_store
from ..core import rail_types as T

WORDS = "The railway"
_FOUND: dict = {}                      # scene -> {"kept", "country", "words" (None = still looking)}: in memory only


# ------------------------------------------------------------------------------------------------------- what is asked for

def country(scene) -> str | None:
    """The country picked on the page when it has a railway of its own; None: by the place."""
    c = scene.fresing.maker.place_country
    return c if c in T.COUNTRIES else None


def wants(scene, sq, pol) -> tuple:
    """The sources of this square. The Netherlands' own railways (task 0906c: ``place_store.RAIL_NL``) are asked for only with the tick."""
    more = {"rails": True} if scene.fresing.maker.place_rails and hasattr(place_store, "RAIL_NL") else {}
    return place_store.wants(sq, pol, **more)


def making(scene, k, *water):
    """The job's ``make``: the place of ``k`` (``place_store.Kept``) with its tracks when the tick is on. The page is read now, on
    the main thread; what comes back touches no Blender data."""
    from . import rails
    more: dict = {}
    if scene.fresing.maker.place_rails:
        more["rails"] = True
        if country(scene):
            more["country"] = country(scene)
    return lambda: C.ready(k.make(*water, **more), rails.SUNK)


# ----------------------------------------------------------------------------------------------------------- putting it down

def steps(scene, pl):
    """The tracks of ``pl`` drawn in ``scene``, whose terrain has their stamp: yields between the pieces."""
    from . import rails
    cells = getattr(pl, "rail_cells", None)
    if not cells:
        return
    shapes = dict.fromkeys((c.type, c.look.age, *what) for c in cells.values() for what in rails._INPUTS.values())
    for q in shapes:                                       # (a kind's sleepers are up to a tenth of a second each)
        rails._fill_shapes([rails._shape_coll(*q)], False)
        yield WORDS
    rails.lay(scene, cells)
    yield WORDS


def clear(scene) -> None:
    """The user's own tracks on the bare floor go when a place is put there (those in a terrain went with it)."""
    from . import rails
    if rails.collection(scene) is not None:
        rails.remove(scene)


def tidy() -> None:
    """Shapes of tracks that were never put down."""
    from . import rails
    rails._drop_shapes()


def loose(scene) -> bool:
    """There are tracks on the bare floor."""
    from . import maker_terrain, rails
    return maker_terrain.collection(scene) is None and bool(rails.text(scene))


def stamp(scene) -> dict:
    """For ``place_fit.changed``: the tracks and their looks in one number."""
    from . import rails
    c = rails.collection(scene)
    return {"tracks": C.stamp(rails.text(scene), str(c.get(rails.LOOKS, "{}")) if c is not None else "{}")}


# ------------------------------------------------------------------------------------------------------------------ the page

def look(scene, k) -> None:
    """Works out what railway the fetched map has, beside the user; ``said`` has the words then."""
    was, land = _FOUND.get(scene.session_uid), country(scene)
    if k is None or was is not None and was["kept"] is k and was["country"] == land:
        return
    me = _FOUND[scene.session_uid] = {"kept": k, "country": land, "words": None}

    def work():
        try:
            words = C.found(k, land)
        except Exception as ex:  # noqa: BLE001 – the place can be made all the same
            print("Fresing Render: the map's railway could not be read:", ex)
            words = "The map has a railway; what of it can be drawn shows when the place is made."
        me["words"] = words or "The map has no railway here."

    if bpy.app.background:
        work()
        return
    threading.Thread(target=work, name="FR railway of a map", daemon=True).start()
    bpy.app.timers.register(lambda: _there(me), first_interval=0.1)


def _there(me):
    if me["words"] is None:
        return 0.1
    from . import maker_window
    maker_window.redraw()
    return None


def said(scene, got) -> str:
    """One line under the tick."""
    from . import make_place as MP
    if not scene.fresing.maker.place_rails:
        return "Without it a railway is only a strip of gravel."
    if MP.stands(scene) and (words := MP.made(scene).get("rails")):
        return f"Made: {words}"
    f = _FOUND.get(scene.session_uid)
    if got is None or f is None or f["kept"] is not got:
        return "The map's railways as real tracks: every track, turnout and level crossing."
    return "Looking at the map's railway…" if f["words"] is None else f["words"]


def country_changed(self, _context) -> None:
    """Another country has other sleepers: the words again."""
    f = _FOUND.get(self.id_data.session_uid)
    if f is not None:
        look(self.id_data, f["kept"])


# ------------------------------------------------------------------------- the invented railway (tour, PC check, pictures)

def example(scene) -> dict:
    """The western half of an invented station made from its map as the page makes it, the machine beside its tracks."""
    from . import ops_real_place
    return ops_real_place.set_up_test(scene, rails=True)


def example_camera(scene, name: str):
    """Over the first turnouts, along the tracks to the platforms."""
    from mathutils import Vector

    from . import cameras, maker_terrain
    t = maker_terrain.current(scene)
    cam = cameras.add_camera(scene, "HIGH", 28.0, name)
    at, to = (Vector((x, y, t.height(x, y) + up)) for x, y, up in EXAMPLE_VIEW)
    cam.matrix_world = (to - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    cam.matrix_world.translation = at
    return cam


EXAMPLE_VIEW = ((-168.0, 4.0, 6.0), (-70.0, 5.0, -1.0))


def check_example(scene) -> str:
    """The example in words; raises when something of it is missing."""
    from . import make_place as MP, maker_roads, maker_terrain, rails
    w = rails.worked(scene)
    if w is None or not MP.stands(scene):
        raise RuntimeError("no place with a railway stands in this project")
    n, turnouts = len(w.net.tracks), len(w.net.points)
    if n < 8 or turnouts < 6:
        raise RuntimeError(f"{n} tracks and {turnouts} turnouts lie there: the map has more")
    if not maker_roads.R.roads(maker_terrain.current(scene)):
        raise RuntimeError("the streets beside the tracks are missing")
    if bad := MP.changes(scene):
        raise RuntimeError("changed since it was made: " + ", ".join(bad))
    if not any("OpenStreetMap" in x for x in MP.credit(scene)):
        raise RuntimeError("the pictures of this place would not name OpenStreetMap")
    return MP.made(scene)["rails"]


MAKER_PROPS = {
    "place_rails": BoolProperty(
        name="Railways", default=True,
        description="Lays the railways and trams of the map as real tracks, with their turnouts, bends and level crossings, on dams and in "
                    "cuttings. Which sleepers and rails lie there is a guess: the usual ones of the country. Afterwards every track can be "
                    "changed in step Railway tracks"),
}


def unregister() -> None:
    _FOUND.clear()
