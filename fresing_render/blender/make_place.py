"""A real place put into the project (task 0863c): the ``Place`` of ``core/real_place.py`` as the Outdoor tab's own ground,
streets, water, plants and buildings – in steps, so the window stays alive, with a bar and Cancel at any moment.

1. **Working out** (``core/place_fit.work_out``) in a thread: no Blender data is touched, the project can be used.
2. **Putting it down** (``_put``, a generator: each step a few hundredths of a second): everything is made in a scene of
   its own that no window shows (``BUILDER``), so Blender works nothing out in between and Cancel only has to throw that scene
   away. Then **one switch**: the old ground, plants and buildings go, the new ones are linked into the user's scene. That switch
   is the one step Blender itself needs time for (it looks at every new object once).

``start`` runs it as a job (``tick`` on a timer; the button's modal operator keeps clicks away meanwhile), ``make_now`` in one go
(tests, tour, PC check). A failed or stopped job leaves the project as it was. The undo step is the button's.

What was made is remembered in a few numbers (``MADE`` on the scene): ``changes`` names what the user changed since.
"""

from __future__ import annotations

import ctypes
import json
import math
import re
import textwrap
import threading
import time
import traceback
from functools import lru_cache

import bpy
from bpy.app.handlers import persistent

from ..core import place_fit as PF
from ..core import terrain as T
from ..core.words import plural
from . import place_changes, place_outline

BUILDER = "FR place being made"
BUILDER_TAG = "fr_place_making"
PART = "fr_real_part"                 # on the ground's, plants' and buildings' collections of a place: whose data they are
MADE = "fr_real_made"                 # on the scene: {"square", "country", "region", "stamp", "notes", "credit", "world"}
STEP_S = 0.05                         # a step of the putting down stops after this long
BEFORE_SWITCH = 0.96                  # last chance to cancel before replacing the place
TICK = 0.02
WORK, PUT = 0.55, 0.45                # their shares of the bar

_JOB: list = [None]
LOOSE = ("materials", "node_groups", "images", "meshes")
_HAD: list = [None]                   # what the file had of these when the putting down began
_OPENED: list = [None]                # the job that another project's opening stopped
HOLD: list = []                       # fn(): the windows keep their clicks while pieces are put down (ops_real_place)
TIMES: dict = {}                      # the last job's times (s): per step, "longest" = the longest single step


class PlaceRefused(RuntimeError):
    """One sentence: why the place cannot be made."""


class Job:
    """One place being made. ``state``: running, waiting, done, failed, stopped."""

    def __init__(self, scene, make, square=None, country=None, region=None, on_done=None, credit=(), approved=None):
        from . import maker_world_parts
        try:
            self.outline = _selection(scene)
        except ValueError as ex:
            raise PlaceRefused(str(ex)) from ex
        self.details = maker_world_parts.options(scene.fresing.maker)
        self.gardens = bool(scene.fresing.maker.place_gardens)             # task 1015a
        self.street, self.land_too = str(scene.fresing.maker.place_street), bool(scene.fresing.maker.place_land)       # task 1031b
        self.scene_uid = scene.session_uid
        self.make, self.square, self.country, self.region = make, square, country, region
        self.on_done, self.credit = on_done, credit
        self.photo = None                       # the photo from above for its ground (task 0863f)
        self.state, self.words, self.share, self.error = "running", "Starting", 0.0, ""
        self.ready: PF.Ready | None = None
        self.result: dict = {}
        self.far = self.land = None             # task 0863d: what the far land is made from; it
        self.t0 = time.perf_counter()
        self.ticked = 0.0                                # when the last step ended (``tick``)
        self.approved = _stamp(scene) if approved is None else approved
        from . import world_ai
        self.world = world_ai.Make(scene, self.approved, approved is not None)
        self.waiting = []
        self._stop = False
        self._end = ""                          # what the thread ended with
        self._steps = None
        self.switched = False                   # the project has the new place: from here to the undo step in one go
        self._thread = threading.Thread(target=self._work, name="FR real place", daemon=True)

    @property
    def running(self) -> bool:
        return self.state == "running"

    @property
    def seconds(self) -> float:
        """How long it has been at it."""
        return time.perf_counter() - self.t0

    @property
    def putting(self) -> bool:
        """Blender data is being made (the first part only works in a thread)."""
        return (self.running or self.state == "waiting") and self._steps is not None

    def cancel(self, why: str = "") -> bool:
        if (not self.running and not self.waiting) or self.switched:
            return False
        self._stop, self.error = True, why
        th = self._thread
        if self._steps is None and th.is_alive() and th.ident:
            ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(th.ident), ctypes.py_object(PF.Stopped))
        self._finish("stopped")
        return True

    def _say(self, key, share) -> None:
        self.words, self.share = PF.WORDS.get(key, ""), WORK * share

    def _work(self) -> None:
        end, error = "failed", ""
        try:
            self.ready = PF.work_out(self.make, self.country, self.region, self._say, lambda: self._stop, self.gardens,
                                     self.street, self.land_too, edits=self.world.write, details=self.details, outline=self.outline)
            self.world.finish(self.ready)
            self._far_land()
            end = "ready"
        except PF.Stopped:
            end = "stopped"
        except MemoryError:
            error = "There is not enough memory for this place: take a smaller square"
        except Exception as ex:  # noqa: BLE001 – said in words, the console has the rest
            error = _sentence(ex)
        self.error = self.error or error
        self._end = end
        if self._stop:
            self._release()

    def _release(self):
        # The last job stays on the page. Only its result and timing belong there.
        self.ready = self.photo = self.land = self.far = None
        self.make = self.world = None

    def _far_land(self) -> None:
        """What lies behind the square (task 0863d); without it the place is made all the same."""
        if not self.far:
            return
        from . import place_far
        self.words = "The far land"
        try:
            self.land = place_far.with_place(*self.far, self.ready.place, self.ready.water, lambda: self._stop)
        except place_far.L.Stopped:
            raise PF.Stopped from None
        except Exception as ex:  # noqa: BLE001
            self.ready.notes.append("the far land is not there: " + place_far.sentence(ex))

    def _finish(self, state: str) -> None:
        if self.state not in ("running", "waiting"):
            return
        self.state = state
        self.approved = None
        self.waiting = []
        if self._steps is not None:
            self._steps.close()
            self._steps = None
        if state != "done":
            clear_builder()
        # Cancellation may still be unwinding in the worker.
        if self._end or not self._thread.is_alive():
            self._release()
        if state != "done":
            self.on_done = None
        if state == "done":
            self.words, self.share = "Done", 1.0
            _HAD[0] = None
        TIMES["all"] = time.perf_counter() - self.t0


def _sentence(ex) -> str:
    from ..core import geotiff, mapdata, place_nl, place_store, real_place
    known = (mapdata.MapError, geotiff.HeightFileError, place_store.PlaceStoreError, place_nl.CoastError, T.TerrainError,
             PlaceRefused, getattr(real_place, "PlaceError", ValueError))
    if isinstance(ex, known) or type(ex).__name__ in ("WaterError", "ScatterError", "WorkshopError", "Refused"):
        return str(ex)
    traceback.print_exception(ex)
    return f"The place could not be made ({type(ex).__name__}: {ex}). Nothing in the project changed"


# ----------------------------------------------------------------------------------------------------- the job

def job() -> Job | None:
    return _JOB[0]


def busy() -> bool:
    return _JOB[0] is not None and _JOB[0].state in ("running", "waiting")


def _check(scene) -> None:
    from . import compat, longjob, maker_workshop  # noqa: F401
    if busy():
        raise PlaceRefused("A place is being made already: wait for it or press Cancel")
    if why := compat.blocked(scene):
        raise PlaceRefused(why)
    if maker_workshop.locked(scene):
        raise PlaceRefused("This is the Client view: nothing in the project can be changed")


def start(scene, make, square=None, country=None, region=None, on_done=None, credit=(), *, far=None, photo=None, approved=None) -> Job:
    """Make a place in the background; ``make()`` gives the ``Place`` (``place_store.Kept.make``). ``PlaceRefused`` when it
    may not start. ``on_done(job)`` in the main thread when it stands. ``far`` = (``place_store.Kept``, with the satellite photo?):
    the far land too. ``photo`` = the photo from above for its ground (``place_nl.Photo``)."""
    _check(scene)
    TIMES.clear()
    j = _JOB[0] = Job(scene, make, square, country, region, on_done, credit, approved)
    j.far, j.photo = far, photo
    j._thread.start()
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=TICK)
    return j


def make_now(scene, make, square=None, country=None, region=None, credit=(), *, far=None, photo=None, approved=None) -> dict:
    """The same in one go; returns the job's result. ``PlaceRefused`` in words when it could not."""
    j = start(scene, make, square, country, region, None, credit, far=far, photo=photo, approved=approved)
    j._thread.join()
    while j.running:
        step(j)
    if j.waiting:
        j.cancel("The place changed while it was being made. Press Make again")
    if j.state != "done":
        raise PlaceRefused(j.error or "Stopped: nothing was changed")
    return j.result


def _scene(j: Job):
    return next((s for s in bpy.data.scenes if s.session_uid == j.scene_uid), None)


def step(j: Job, budget: float = 0.0) -> None:
    """The main thread's next few hundredths of a second (``budget`` s when that is more)."""
    if not j.running and not j.waiting:
        return
    if not j.switched:
        scene = _scene(j)
        if scene is None:
            j.cancel()
            return
        from . import maker_workshop
        if maker_workshop.locked(scene):
            j.cancel("Stopped: the Client view was switched on. Nothing in the project changed")
            return
    if j.waiting:
        return
    if j._steps is None:
        if not j._end:
            return
        if j._end != "ready":
            j._finish(j._end)
            return
        scene = _scene(j)
        if scene is None:
            j._finish("stopped")
            return
        j._steps = _put(scene, j)
        if not bpy.app.background and HOLD:
            HOLD[0]()
        TIMES.update(work={k: v for k, v in j.ready.seconds.items()}, longest=0.0, put={})
    t0 = time.perf_counter()
    try:
        # (after the switch nothing may come in between: an undo there would find objects no undo step knows of)
        while j.switched or time.perf_counter() - t0 < max(STEP_S, budget):
            t1 = time.perf_counter()
            words, share = next(j._steps)
            if j.waiting:
                return
            dt = time.perf_counter() - t1
            TIMES["put"][words] = TIMES["put"].get(words, 0.0) + dt
            if dt > 0.1:
                TIMES["slow"] = sorted([*TIMES.get("slow", ()), (round(dt, 2), words, round(share, 3))], reverse=True)[:9]
            TIMES["longest"] = max(TIMES["longest"], dt)
            j.words, j.share = words, WORK + PUT * share
            # A row of detailed houses can replace every shell counted by the
            # progress bar. Give Stop a turn even if the last steps were quick.
            if share == BEFORE_SWITCH:
                return
    except StopIteration:
        j._finish("done")
        if j.on_done:
            try:
                done, j.on_done = j.on_done, None
                done(j)
            except Exception:  # noqa: BLE001 – the place stands whatever the page does with it
                traceback.print_exc()
    except Exception as ex:  # noqa: BLE001
        j.error = _sentence(ex)
        if j.switched:                                   # (half in the project: with an undo step of its own it can go)
            traceback.print_exception(ex)
            j.error = f"The place is only half made ({type(ex).__name__}). Press Ctrl+Z: the project is then as it was"
        half = j.switched
        j._finish("failed")
        if half and not bpy.app.background:
            bpy.ops.ed.undo_push(message="Half a real place")


def tick():
    j = _JOB[0]
    if j is None:
        return None
    # (where the window's own drawing takes long – a big model, no graphics card –, as much work as drawing each time, or
    # the drawing would make up nearly all of the wait)
    step(j, min(0.15, time.perf_counter() - j.ticked - TICK) if j.ticked else 0.0)
    redraw()
    j.ticked = time.perf_counter()
    if j.waiting:
        return 0.2
    return (TICK if j.putting else 0.1) if j.running else None


def redraw() -> None:
    if bpy.app.background:
        return
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                for r in area.regions:
                    if r.type in ("TOOLS", "HEADER"):
                        r.tag_redraw()


def cancel(why: str = "") -> bool:
    return _JOB[0] is not None and _JOB[0].cancel(why)


# --------------------------------------------------------------------------------------------------- putting it down

def _builders() -> list:
    return [s for s in bpy.data.scenes if s.get(BUILDER_TAG)]


def _drop_collections(colls) -> None:
    """Collections with everything in them (objects and meshes nothing else uses)."""
    obs, todo, all_ = [], list(colls), []
    while todo:
        c = todo.pop()
        all_.append(c)
        obs += list(c.objects)
        todo += list(c.children)
    meshes = {o.data for o in obs if o.type == "MESH" and o.data is not None}
    if obs:
        bpy.data.batch_remove(list(dict.fromkeys(obs)))
    gone = [m for m in meshes if m.users == 0]
    if gone:
        bpy.data.batch_remove(gone)
    for c in reversed(all_):
        bpy.data.collections.remove(c)


def clear_builder() -> None:
    """The half-made place thrown away (Cancel, a fault)."""
    from . import maker_scatter as MS
    from . import maker_terrain as MT, maker_water
    for s in _builders():
        # Drop just the discarded collection keys before Blender can reuse them.
        if (ground := MT.collection(s)) is not None:
            key = MT._key(s, ground)
            MT._CACHE.pop(key, None)
            for cache in (maker_water._SYNC, maker_water._DRAWN, maker_water._WETS, maker_water._SHORE):
                cache.pop(key, None)
            maker_water._PENDING.discard(key)
        if (plants := MS.collection(s)) is not None:
            MS._LIVE.pop(MS._key(plants), None)
            MS._SEEN.pop(MS._key(plants), None)
        colls = [c for c in s.collection.children if c.get(MS.SHAPES_TAG) is None]
        for c in s.collection.children:
            if c.get(MS.SHAPES_TAG) is not None:
                s.collection.children.unlink(c)
        _drop_collections(colls)
        bpy.data.scenes.remove(s)
    MS._drop_unused()
    from . import maker_world_parts
    maker_world_parts.remove_unused(_drop_collections)
    for c in [c for c in bpy.data.collections if c.get(MS.SHAPES_TAG) is not None and c.library is None and not c.users
              and not c.objects and not c.children]:
        bpy.data.collections.remove(c)
    place_outline.clean()
    had, _HAD[0] = _HAD[0], None
    if had is not None:                                        # looks and pictures made for it that nothing shows
        for _ in range(6):
            gone = [x for k in LOOSE for x in getattr(bpy.data, k) if not x.users and x.session_uid not in had[k]]
            if not gone:
                break
            bpy.data.batch_remove(gone)


def _put(scene, j: Job):
    """The steps: yields (words, share 0 … 1) after each."""
    from . import ground_looks, ground_view
    from . import maker_extras as MX
    from . import maker_looks as ML
    from . import maker_roads as MR
    from . import maker_scatter as MS
    from . import maker_terrain as MT
    from . import maker_water as MA
    from . import maker_workshop as MW
    rd = j.ready
    t, sc, ws = rd.place.terrain, rd.scatter, rd.place.workshop
    clear_builder()
    _HAD[0] = {k: {x.session_uid for x in getattr(bpy.data, k)} for k in LOOSE}
    tmp = bpy.data.scenes.new(BUILDER)
    tmp[BUILDER_TAG] = True
    clock = _Clock(t, rd)
    W1, W2, W3, W4 = "The ground", "The streets", "The plants", "The houses"
    W5 = "Bridges, quays, fences and gardens"
    # ---- the ground
    coll = bpy.data.collections.new(MT.COLL)
    coll[MT.COLL_TAG] = scene.name
    coll[MT.BOXES] = "{}"
    MT._put_meta(coll, t)
    tmp.collection.children.link(coll)
    MT._CACHE[MT._key(tmp, coll)] = t
    yield W1, clock.now
    mats = MT._show_mats(t, ground_looks.material(t), [])
    view = ground_view.group(t)
    yield W1, clock.now
    blank = MT._Blank(mats)
    try:
        for tid, arrays in MT.tile_batch(t):
            MT._new_tile(coll, t, *tid, mats, blank, view, arr=arrays)
            yield W1, clock.up("tiles")
    finally:
        blank.done()
    t.take_dirty()
    MT._pieces(coll, t)
    yield W1, clock.now
    # ---- streets
    rds = MR.R.roads(t)
    show = MR.drawn(t)
    if show:
        mats = MR.materials()
        yield W2, clock.now
        MR.white_material()
        MR.look_materials()
        rc = MR._make_coll(tmp)
        yield W2, clock.now
        with t.still():                                      # (nothing moves it: each crossing's streets are asked once)
            for r in show:
                if rd.details and r.id in rd.details.skip_roads:
                    continue
                ob = MR._new_ribbon(rc, r, mats)
                if MR._write_one(ob, t, r, rds, rd.ribbons.get(r.id)):
                    ob[MR.KEY] = MR._key(t, r)
                yield W2, clock.up("roads")
            batch = MR.hole_inputs(t, coll, show)
            for tid in t.tile_ids():
                MR.holes(tmp, [tid], t, batch=batch)
                yield W2, clock.up("holes")
    # ---- bridges, quays, fences, gardens (task 1015a)
    if rd.pieces:
        xc = MX._make_coll(tmp)
        for kind in dict.fromkeys(k for s in rd.pieces.values() for k in s.looks):
            MX._look(kind)
            yield W5, clock.now
        with MT.SlotCopies() as copies:
            for st in MX.X.pieces(t):
                if st.id in rd.pieces:
                    MX.new_object(xc, t, st, rd.pieces.pop(st.id), copies=copies)
                    yield W5, clock.up("pieces")
    # ---- water
    MA._SYNC[MT._key(tmp, coll)] = rd.water
    for _ in MA.refresh_steps(tmp, sea=(rd.place.sea, sea_spec(_scene(j), rd.place))
                              if rd.place.sea is not None else None):
        yield "The water", clock.now
    yield "The water", clock.now
    # ---- plants
    if sc.layers:
        pc = bpy.data.collections.new(MS.COLL)
        pc[MS.COLL_TAG] = json.dumps(sc.to_data())
        tmp.collection.children.link(pc)
        MS._LIVE[MS._key(pc)] = (sc, t)
        MS._SEEN[MS._key(pc)] = t.version
        yield W3, clock.now
        for ly in sc.layers:
            yield from _shapes(tmp, MS, ly, sc, W3, clock)
            MS._new_object(tmp, pc, ly, None, sc)
            yield W3, clock.now
            MS.write(tmp, ly.id)
            yield W3, clock.now
    # Blender keeps all IDs in name order. Adding FR place / FR thing after
    # tens of thousands of FR ws IDs makes every insertion walk past them.
    if rd.details:
        from . import maker_world_parts
        with MT.SlotCopies() as copies:
            for _ in maker_world_parts.draw(tmp, coll, rd.details, copies):
                yield "The details of the place", clock.up("details")
    # ---- lamps, signs, cars, single trees (task 1031b)
    from . import maker_things
    for placed in maker_things.put_steps(tmp, rd.things):
        yield "Lamps, signs, cars and trees", clock.up("things") if placed else clock.now
    # ---- houses
    if rd.parts:
        st = MW.state(tmp)
        st["detail"] = list(MW.DETAIL).index("SHELL")
        MW.put(tmp, ws)
        hc = MW.collection(tmp)
        ctx = ML.WL.Context(ws)
        age = ws.weather if ws.weather in ML.AGE else "used"
        with bpy.context.temp_override(scene=tmp), MW.looks_kept(tmp), MT.SlotCopies() as copies:
            hidden = rd.details.hidden_parts() if rd.details else set()
            shells = [name for name in rd.parts if name.split()[-1] not in hidden]
            if shells:                                      # a place with only detailed homes needs no shell materials
                for kind in MW.W.KIND_IDS:
                    MW._kept_look(kind, "")
                    yield W4, clock.now
            repeats = {}
            for name in shells:
                ML.put_shell(hc, copies, repeats, name, rd.parts[name], ctx, age)
                rd.parts[name] = None  # the switch needs only the presence of the workshop
                yield W4, clock.up("parts")
            repeats.clear()
    if t.outline is not None:
        place_outline.install(tmp, t, rd.details)
    # ---- the switch
    yield "Putting it in the project", BEFORE_SWITCH
    # No yield between the last comparison and unlinking. An answer approves exactly
    # what the question described, even if another edit gives the same count.
    while (now := _stamp(scene)) != j.approved:
        if now.get("selection") != j.approved.get("selection"):
            raise PlaceRefused("The outline changed during Make. Make the place again.")
        rows = changes(scene, now) if stands(scene) else own_things(scene)
        j.waiting = rows or place_changes.changed(j.approved, now) or ["changes to the place"]
        j.approved = now
        j.state = "waiting"
        yield "Waiting for your choice", BEFORE_SWITCH
    j.switched = True
    _switch(scene, tmp, j)
    yield "Putting it in the project", 0.98
    yield from _after(scene, j)


def _shapes(scene, MS, ly, sc, words, clock):
    """A layer's plants grown one shape at a time (the first time a file has them they are a second or two)."""
    if MS.S.KINDS[ly.kind].dense:
        return
    mix = sc.mix_of(ly)
    if mix is None:
        root = MS._sources_root(scene)
        groups = {}
        for lod in MS.LODS:
            name = MS._source_name(ly.kind, lod)
            col = next((c for c in root.children if c.name.rsplit(".", 1)[0] == name), None)
            if col is None:
                col = bpy.data.collections.new(name)
                root.children.link(col)
            have = {str(ob.data.get(MS.SHAPE_KEY, "")) for ob in col.objects if ob.data is not None}
            groups[lod] = col, have
        # plant_shapes keeps the last crown. Finish all its versions before
        # growing the next variant, preserving variant order in each group.
        for v in range(MS.S.KINDS[ly.kind].variants):
            for lod, (col, have) in groups.items():
                key = f"{ly.kind}:{lod}:{v}"
                if key not in have:
                    col.objects.link(MS._new_shape(f"FR {ly.kind} {lod.lower()} {v:02d}", ly.kind, v, lod, key))
                    yield words, clock.now
        return
    for lod in MS.LODS:                                  # (one version of the region's plants after the other)
        MS.mix_sources(scene, mix, (lod,))
        yield words, clock.now


class _Clock:
    """The bar: how many pieces are written of all."""

    def __init__(self, t, rd):
        n = len(t.tile_ids())
        d = rd.details
        hidden = d.hidden_parts() if d else set()
        counts = {"tiles": n, "roads": len(rd.ribbons), "holes": n, "pieces": len(rd.pieces),
                  "parts": sum(name.split()[-1] not in hidden for name in rd.parts),
                  "details": len(d.meshes) + len(d.houses) + len(d.bridges) if d else 0,
                  "things": len(rd.things)}
        self.each = {"tiles": 4.0, "roads": 8.0, "holes": 1.0, "parts": 0.6, "pieces": 0.8,
                     "details": 0.6, "things": 0.2}
        self.whole = max(1.0, 1.15 * sum(self.each[k] * count for k, count in counts.items()))
        self.done = 0.0

    @property
    def now(self) -> float:
        return min(0.95, self.done / self.whole)

    def up(self, key: str) -> float:
        self.done += self.each[key]
        return self.now


def _switch(scene, tmp, j: Job) -> None:
    """What the project had goes, the new place is linked in; the scene it was made in is taken away."""
    from . import maker_roads as MR
    from . import maker_scatter as MS
    from . import maker_terrain as MT
    from . import maker_workshop as MW
    from . import maker_world_parts
    old = made(scene)
    if j.world.reshaping and j.square:
        # The map centre still matches. Stable detail names can follow a
        # resized fetch as well as a change from a rectangle to a circle.
        old["square"] = j.square.to_data()
    j.saved_details = maker_world_parts.replay(scene, tmp, old, j.square)
    place_changes.keep_own(scene)
    took = MT._took(MT.collection(scene))
    if MT.collection(scene) is not None:
        MT.remove(scene, put_back=False)
    old = MS.collection(scene)
    if old is not None:
        MS._LIVE.pop(MS._key(old), None)
        _drop_collections([old])
    if MW.has_workshop(scene):
        MW.remove(scene)
    release_picks(scene)
    st, new = MW.state(scene), MW.state(tmp)
    was = MW.collection(scene, make=False)
    if was is not None and not len(was.objects):
        st.collection = None
        bpy.data.collections.remove(was)
    for c in list(tmp.collection.children):
        shapes = c.get(MS.SHAPES_TAG) is not None
        tmp.collection.children.unlink(c)
        if c.name not in scene.collection.children:
            scene.collection.children.link(c)
        if shapes:
            MS._exclude(scene, c)
    if j.ready.parts:
        st["detail"] = list(MW.DETAIL).index("SHELL")
        st.collection = new.collection
        new.collection = None
        # The temporary scene already has the exact text that MW.put wrote.
        st.workshop = new.workshop
    if took:
        MT.collection(scene)[MT.TOOK] = json.dumps(took)
    for c in _parts(scene):
        c[PART] = 1
    if j.ready.country and scene.get(MR.CHOSEN) != j.ready.country:
        scene[MR.CHOSEN] = j.ready.country
    bpy.data.scenes.remove(tmp)
    MS._drop_unused()


def release_picks(scene) -> None:
    mk = scene.fresing.maker
    mk.pick = mk.site_pick = mk.road_pick = mk.water_pick = ""


def _parts(scene) -> list:
    """The collections of the ground, the buildings and the plants that are there."""
    from . import maker_scatter as MS
    from . import maker_terrain as MT
    from . import maker_workshop as MW
    return [c for c in (MT.collection(scene), MW.collection(scene, make=False), MS.collection(scene)) if c is not None]


def _after(scene, j: Job):
    """The light, the sea, the cameras and the machine – each on its own: the place is in the project now, so a fault in one
    of them is said and the others go on."""
    from . import maker_scatter, panel_cache
    from . import maker_terrain as MT
    from . import place_photo, surroundings
    rd = j.ready
    pl, t = rd.place, rd.place.terrain
    words, faults = "Sky, sea and cameras", []

    def do(what, fn, *a):
        try:
            return fn(*a)
        except Exception as ex:  # noqa: BLE001
            traceback.print_exception(ex)
            faults.append(f"{what} could not be set up ({type(ex).__name__})")

    start = time.perf_counter()
    bpy.context.view_layer.update()
    TIMES["scene_update"] = time.perf_counter() - start
    yield words, 0.98
    do("The floor", MT.take_the_floor, scene)
    yield words, 0.985
    if pl.sea is not None:
        from . import water_look
        pick = water_look.sea_pick(scene)
        if rd.details and (pick is None or pick.guess):
            do("Sea colour", water_look.set_sea, scene, rd.details.sea)
        do("The sea", set_sea, scene, pl)
        yield words, 0.99
        from . import maker_water                             # (only what the real waves wet otherwise than thought)
        do("The wet edge of the water", maker_water.refresh, scene)
    elif scene.fresing.background == "SEA":                 # (the user's own sea, or the last place's, would stand on it)
        _remember(scene)
        do("The sky", MT._set_world, scene, {"background": "SKY"})
    yield words, 0.992
    do("The cameras", MT._see_all, scene)
    panel_cache.drop()
    do("The plants in the picture", maker_scatter.update_picture, scene)
    do("The machine on the ground", _put_down, scene, pl)
    yield words, 0.995
    if j.land is not None:
        from . import place_far
        do("The far land", place_far.put, scene, j.land, j.far[0].far_credits(j.land.photo))
    # As in Make terrain, settle existing tracks before recording the new ground.
    from . import maker_rails
    do("The railway tracks", maker_rails.into_ground, scene)
    j.result = {"notes": list(rd.notes) + list(pl.notes), "warnings": faults + list(pl.warnings), "counts": dict(pl.counts),
                "words": result_words(pl, rd)}
    j.world.data.update(water=j.world.water, gardens=j.gardens, street=j.street, land=j.land_too, month=j.details.month)
    scene[MADE] = json.dumps({
        "square": j.square.to_data() if j.square is not None else None, "country": rd.country, "region": rd.region,
        "world": j.world.data, "credit": list(j.credit), "detail_objects": j.saved_details,
        "ground_details": sorted(j.details.enabled),
        "words": j.result["words"], "notes": (j.result["warnings"] + j.result["notes"])[:40],
        "roofs": int(pl.counts.get("roofs") or 0), "stamp": _stamp(scene, fresh=True), "bounds": place_changes.bounds(scene)})
    j.world.installed(scene, j)
    if j.photo is not None:
        do("The photo from above", set_photo, scene, j.photo)
        if faults and faults[-1].startswith("The photo"):
            j.result["warnings"].append(faults[-1])
    else:
        do("The last photo", place_photo.apply, scene, None)
    do("The ground round the place", surroundings.refresh_ground, scene, t.tile_ids())
    if t.outline is not None and pl.sea is not None:
        do("The sea at the edge", place_outline.sea, scene)
    yield words, 1.0


def _photo_line() -> list:
    from ..core import place_store
    s = place_store.BY_KEY[place_store.PHOTO]
    return place_store.credit_lines([{"credit": s.credit, "link": s.link}])


def _photo_goes(scene, _put_back) -> None:
    """``maker_terrain.BEFORE_REMOVE``: the photo goes with the ground it lies on, and its line in the credits."""
    from . import place_photo
    if place_photo.on(scene) or place_photo.kept(scene):
        set_photo(scene, None)


def _things_go(scene, _put_back) -> None:
    """``maker_terrain.BEFORE_REMOVE``: the lamps, cars and single trees go with the ground they stand on (task 1031b)."""
    from . import maker_things
    from . import maker_world_parts
    place_outline.detach_sea(scene)
    detail = maker_world_parts.collection(scene)
    if detail:
        _drop_collections([detail])
        maker_world_parts.remove_unused(_drop_collections)
    c = maker_things.collection(scene)
    if c is not None:
        _drop_collections([c])


def show_photo(scene, show: bool) -> bool:
    """The photo that is in the project already off the ground or back on it, and its line in the credits."""
    from . import place_photo
    if show:
        return _photo_credit(scene, place_photo.back(scene))
    place_photo.off(scene)
    return _photo_credit(scene, False)


def set_photo(scene, photo) -> bool:
    """The photo from above on the ground of the place that stands (None = out of the project), and its line in the credits."""
    from . import place_photo
    return _photo_credit(scene, place_photo.apply(scene, photo))


def _photo_credit(scene, there: bool) -> bool:
    d, line = made(scene), _photo_line()
    if d:
        d["credit"] = [c for c in d.get("credit") or () if c not in line] + (line if there else [])
        scene[MADE] = json.dumps(d)
    return there


def _remember(scene) -> None:
    """The background the user had comes back when the terrain is taken away."""
    from . import maker_terrain as MT
    coll = MT.collection(scene)
    took = MT._took(coll)
    if "background" not in took:
        took.update(background=scene.fresing.background, place=1)
        coll[MT.TOOK] = json.dumps(took)


def _selection(scene):
    from ..core.place_outline import read
    mk = scene.fresing.maker
    return read(getattr(mk, "place_shape", "") or mk.get("place_shape", ""))


def _stamp(scene, fresh=False) -> dict:
    from . import maker_scatter as MS
    from . import maker_terrain as MT
    from . import maker_workshop as MW
    stamp = place_changes.stamp(scene, PF.stamp(MT.current(scene), MS.layers(scene), MW.get(scene), MS.region(scene)), fresh)
    mk = scene.fresing.maker
    if text := getattr(mk, "place_shape", "") or mk.get("place_shape", ""):
        stamp["selection"] = text
    return stamp


def _put_down(scene, pl) -> None:
    """The machine on the ground; over water: on the nearest dry ground. One that is hidden stays where it is."""
    from . import ground_drag, maker_water
    from . import maker_terrain as MT
    all_ = [r for r in MT._roots(scene) if not ground_drag.stands_there(r)]
    roots = [r for r in all_ if ground_drag._shapes(scene, ground_drag.members(scene, [r]).values())]
    if len(roots) < len(all_):
        pl.notes.append("A machine whose parts are all hidden was left where it was")
    if not roots:
        return
    x, y, r = _middle(scene, roots, True)
    w = maker_water.water(scene)
    dry = PF.dry_spot(pl, w, x, y, min(r, 40.0)) if w is not None and (
        pl.terrain.outline is not None or pl.terrain.window(x, y, x, y) is not None) else None
    if dry is False:
        pl.notes.append("There is no dry ground here: the machine was left where it was")
        return
    if BUILD_OFF in put_machine(scene, roots, dry):
        pl.notes.append(BUILD_OFF)
    if dry is not None:
        pl.notes.append("The machine stands on the nearest dry ground inside the outline" if pl.terrain.outline else
                        "The machine stands on the nearest dry ground: the middle of the square is water")


def result_words(pl, rd) -> str:
    c = pl.counts
    bits = [plural(c.get("buildings", 0), "building"), plural(c.get("roads", 0), "street")]
    if rd.crossings.made:
        bits.append(plural(len(rd.crossings.made), "crossing"))
    n = c.get("waters", 0) + c.get("rivers", 0)
    if n:
        bits.append(plural(n, "water"))
    e = rd.extras                                          # task 1015a
    bits += [plural(len(v), w) for v, w in ((e.bridges, "bridge"), (e.quays, "quay"), (e.gardens, "garden")) if v]
    if c.get("trees"):
        bits.append(f"{c['trees']:,} {'tree' if c['trees'] == 1 else 'trees'}")
    return " · ".join(bits)


# ------------------------------------------------------------------------------------------------ the sea, the machine

def sea_depth(pl) -> float:
    return float(max(2.0, min(200.0, pl.sea - float(pl.terrain.h.min()) + 0.5)))


def sea_spec(scene, pl):
    """The waves ``set_sea`` will give the place, before it is in the project (how far the shore is wet)."""
    from ..core import sea as S
    from . import maker_water
    if scene is not None and scene.fresing.background == "SEA":
        return maker_water._sea_spec(scene)
    state = scene.fresing.sea_state if scene is not None and scene.fresing.is_property_set("sea_state") else "CALM"
    hs, tp, gamma = S.wind_sea(float(S.STATES.get(state, 3.0)))
    return S.Spec(hs=hs, tp=tp, gamma=gamma, wind_bft=float(S.STATES.get(state, 3.0)))


def set_sea(scene, pl) -> None:
    """The background is the open sea at the place's own level (a calm one, unless a sea was picked before)."""
    from . import maker_terrain as MT
    from . import surroundings as SU
    s = scene.fresing
    coll = MT.collection(scene)
    took = MT._took(coll)
    if s.background != "SEA":
        if "background" not in took:
            took.update(background=s.background, place=1)
        took["sea"] = 1                                    # (the sea is the place's: it goes with it)
        coll[MT.TOOK] = json.dumps(took)
    values = {"sea_depth": sea_depth(pl)}
    if s.background != "SEA":
        values["background"] = "SEA"
        if not s.is_property_set("sea_state"):
            values["sea_state"] = "CALM"
    MT._set_world(scene, values)
    for _ in range(2):                                     # it is measured from the machine: look where it lies, put it right
        bpy.context.view_layer.update()
        now = SU.waterline(scene)
        if now is None or abs(now - pl.sea) < 1e-3:
            break
        MT._set_world(scene, {"water_level": float(s.water_level) + float(pl.sea) - now})


BUILD_OFF = "The built animation was taken off: Build again"


def put_machine(scene, objs, at, lean: bool = False) -> str:
    """The machine (``objs``) with its middle at ``at`` = (x, y) on the ground, upright or leaning with the slope (task
    0797's drag); ``at`` None: where it stands, put down on the ground. Returns what it stands on, in words."""
    from ..core import ground_place as G
    from . import ground_drag, maker_terrain
    if at is not None and (t := maker_terrain.current(scene)) and t.outline and not t.inside(*at):
        return "Pick a point inside the place"
    bpy.context.view_layer.update()
    dr = ground_drag.Drag(scene, list(objs))
    dr.mode = G.FOLLOW if lean else G.UPRIGHT
    x, y = at if at is not None else (float(dr.thing.under.middle[0]), float(dr.thing.under.middle[1])) \
        if hasattr(getattr(dr.thing, "under", None), "middle") else _middle(scene, objs)
    dr.put(float(x), float(y), 0.0)
    note = dr.release()
    return dr.words() + (" · " + note if note else "")


def _middle(scene, objs, size: bool = False) -> tuple:
    """(x, y) of the machine's middle; ``size``: and half its longest side."""
    from . import build
    parts = [p for o in objs for p in build.iter_parts(scene) if build.model_root_of(p, {}) == o]
    mn, mx = build.world_bounds(parts or list(objs))
    at = (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2
    return (*at, max(mx[0] - mn[0], mx[1] - mn[1]) / 2) if size else at


# ------------------------------------------------------------------------------------------------------ what stands

def made(scene) -> dict:
    """What ``MADE`` says, {} without a place."""
    try:
        d = json.loads(scene.get(MADE, "") or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


@lru_cache(maxsize=2)
def _summary(raw):
    """Only keep the page fields. Key by the actual saved text, also on Undo and scene switches."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return {}
    if not isinstance(data, dict) or not data:
        return {}
    notes = data.get("notes")
    return {"words": data.get("words", ""), "notes": tuple(n for n in notes if isinstance(n, str) and n) if isinstance(notes, list) else (),
            "world": bool(data.get("world"))}


def summary(scene):
    raw = scene.get(MADE, "")
    return _summary(raw) if isinstance(raw, str) else {}


def standing(scene):
    """Read the scene property just once per page. Blender copies the entire text on every get."""
    from . import maker_terrain as MT
    coll = MT.collection(scene)
    return summary(scene) if coll is not None and coll.get(PART) is not None else {}


def stands(scene) -> bool:
    """The project has a place that was made and its ground is still there (not a terrain of the user's own since)."""
    return bool(standing(scene))


def changes(scene, now=None) -> list:
    """What the user changed since the place was made, in words (reads the whole ground: for a button, not for a draw)."""
    was = made(scene).get("stamp")
    from . import world_ai
    now = now if now is not None else _stamp(scene)
    rows = place_changes.changed(was, now) if was else []
    if was and was.get("selection") != now.get("selection"):
        rows.append("the area outside the new outline")
    return world_ai.question(scene, rows)


def own_things(scene) -> list:
    """What is in the project already that a place would replace and that no place made, in words."""
    from . import maker_scatter as MS
    from . import maker_terrain as MT
    from . import maker_workshop as MW
    if stands(scene):
        return []
    out = []
    if MT.collection(scene) is not None:
        out.append("the terrain")
    if MW.has_workshop(scene):
        out.append("the workshop")
    if MS.collection(scene) is not None and MS.layers(scene):
        out.append("the plants")
    return out


# ------------------------------------------------------------------------------------------------ whose data it is

def credit(scene, photo: bool = True) -> list:
    """The lines a picture, a film or a 3D page of this scene carries: whose data its place was made from; [] when nothing
    of a place stands (or shows). ``photo`` False: of an output the photo from above is not in (the 3D page)."""
    lines = [str(x) for x in made(scene).get("credit") or () if x and (photo or x not in _photo_line())]
    if not lines:
        return []
    for coll in _parts(scene):
        if coll.get(PART) is not None and _draws(coll):
            from . import place_far
            lines = list(dict.fromkeys(lines + place_far.credit(scene)))
            return [v for v in lines if not any(v in w and v != w for w in lines)]        # (the photo's line holds the land cover's)
    return []


def _draws(coll) -> bool:
    """Something of this collection, or of one inside it, shows in a picture (plants that were all taken away do not)."""
    if coll.hide_render:
        return False
    return any(not o.hide_render and not (o.type == "EMPTY" and o.instance_collection is None)
               and not (o.type == "MESH" and not len(o.data.vertices)) for o in coll.objects) or any(map(_draws, coll.children))


NOTE_MOST = 511                        # bytes Blender writes into a picture, whatever the field holds (seen in 5.2.3: the rest is cut)
_LINK = re.compile(r" \((?!openstreetmap|docs\.3dbag)[^()\s]+\.[a-z]{2,}[^()\s]*\)$")  # (those two ask for their address beside the name)


def note(lines, width: int, height: int, above: float = 0.0, own=()) -> tuple:
    """(text, letter size in px) of the credit in a picture of that size: small, whole, on as many lines as it takes;
    ``above`` = this much of the picture's top is taken (a logo in that corner). ``own`` = the user's own words before it. When
    that is more than Blender writes (``NOTE_MOST``), the longest web addresses go first, then the longest lines give the
    makers' names only (the place's ``CREDITS.txt`` has it all; the one whose makers wrote its words out themselves last), then the end of the user's own words: never whose data it is."""
    from ..core import place_store
    px = max(8, min(64, round(min(width, height) / 95)))
    room = max(20, int(width * 0.96 / (0.62 * px)))           # (Blender's own letters, all equally wide)
    top = "\n" * int(math.ceil(above * height / (1.25 * px)))
    lines, own = list(lines), [w for line in own for w in textwrap.wrap(line, room)]

    def text() -> str:
        return top + "\n".join(own + [w for line in lines for w in textwrap.wrap(line, room)])
    while len(text().encode()) > NOTE_MOST:
        links = [(len(m.group()), k) for k, line in enumerate(lines) if (m := _LINK.search(line))]
        if links:
            k = max(links)[1]
            lines[k] = _LINK.sub("", lines[k])
        elif short := [("rights reserved" not in v, len(v) - len(w), k, w) for k, v in enumerate(lines)
                       if len(w := place_store.short_line(v)) < len(v)]:
            _last, _less, k, lines[k] = max(short)
        elif own:
            own.pop()
        elif top:
            top = top[1:]
        else:
            break
    return text(), px


_KEEP = ("use_stamp", "use_stamp_note", "stamp_note_text", "stamp_font_size", "use_stamp_labels", "stamp_foreground",
         "stamp_background")           # the user's own settings of that text, kept while the app writes in it
_STAMPS = ("date", "time", "render_time", "frame", "frame_range", "memory", "hostname", "camera", "lens", "scene", "marker",
           "filename", "sequencer_strip")
SIGNED = "fr_place_signed"             # on the scene while the line in its pictures is the app's: the user's own settings


def _logo_above(scene) -> float:
    """How much of the picture's width a logo in the top left corner reaches down (0 = none there)."""
    from . import animation
    s, a = scene.fresing, animation.active(scene)
    sizes = [s.still_logo_size] if s.still_logo == "TL" else []
    if a is not None and a.fin_logo == "TL":
        sizes.append(a.fin_logo_size)
    return max(sizes) + 0.03 if sizes else 0.0


def _text_settings(r) -> dict:
    """Every setting of Blender's line of text, as plain data."""
    return {k: list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v
            for k in (*_KEEP, *("use_stamp_" + x for x in _STAMPS)) for v in [getattr(r, k)]}


def _own_words(text: str, wrote: str, words: str) -> str:
    """The user's own part of the text the app wrote (``words`` = their part then, as it stood in it): what they typed
    since, without the lines that say whose data it is."""
    lines = wrote.strip("\n").split("\n")
    ours = {ln.strip() for ln in (lines[words.count("\n") + 1:] if words else lines)}
    return "\n".join(ln for ln in text.split("\n") if ln.strip() and ln.strip() not in ours)


def _their_changes(scene, was: dict) -> dict:
    """``was`` with what the user changed in Blender's own fields since the app last wrote there: their newest word counts,
    in the picture and when the place is gone."""
    wrote = was.get("wrote")
    if not isinstance(wrote, dict):
        return was
    now, new = _text_settings(scene.render), dict(was)
    for k, v in now.items():
        if k != "stamp_note_text" and k in wrote and v != wrote[k]:
            new[k] = v
    if now["stamp_note_text"] != wrote.get("stamp_note_text"):
        own = _own_words(now["stamp_note_text"], str(wrote.get("stamp_note_text", "")), str(was.get("words", "")))
        if own != was.get("words", ""):
            new["stamp_note_text"] = own
            if own:                                  # (typed while it showed: they want it, with what stands beside it now)
                new.update({k: v for k, v in now.items() if k not in ("stamp_note_text", "stamp_font_size")})
    return new


def _users(scene) -> dict:
    try:
        got = json.loads(scene.get(SIGNED, "") or "{}")
    except (TypeError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


@persistent
def sign(scene, *_args) -> None:
    """Before every render: the credit goes into the picture itself, as Blender's own line of text – so it is in every
    still, every frame of a film and every page of a PDF, whoever saves it. Plain settings only: nothing is made here."""
    from . import render
    r = scene.render
    lines = credit(scene)
    if not lines:
        if SIGNED in scene:
            for k, v in _their_changes(scene, _users(scene)).items():
                if k not in ("wrote", "words"):
                    setattr(r, k, v)
            del scene[SIGNED]
        return
    if SIGNED not in scene:
        was = _text_settings(r)
        if not r.use_stamp:
            for k in _STAMPS:
                render._set(r, "use_stamp_" + k, False)
            r.use_stamp_labels = False
            r.stamp_foreground, r.stamp_background = (1.0, 1.0, 1.0, 1.0), (0.0, 0.0, 0.0, 0.5)
    else:
        was = _their_changes(scene, _users(scene))
    own = []
    if was.get("use_stamp") and was.get("use_stamp_note") and was.get("stamp_note_text"):
        own = [ln for ln in str(was["stamp_note_text"]).split("\n") if ln.strip()]    # (theirs stays, above ours)
    share = r.resolution_percentage / 100.0
    w, h = int(r.resolution_x * share), int(r.resolution_y * share)
    above = _logo_above(scene) * w / max(h, 1)
    text, px = note(lines, w, h, above, own)
    render._set(r, "stamp_note_text", text)
    render._set(r, "stamp_font_size", px)
    render._set(r, "use_stamp_note", True)
    render._set(r, "use_stamp", True)
    theirs = note(own, w, h)[0].split("\n") if own else []
    fitted = [a for a, b in zip(theirs, text.strip("\n").split("\n")) if a == b]     # (as much of them as found room)
    was.update(wrote=_text_settings(r), words="\n".join(fitted))
    kept = json.dumps(was)
    if scene.get(SIGNED) != kept:
        scene[SIGNED] = kept


# ------------------------------------------------------------------------------------------------------ handlers

@persistent
def _undo_pre(*_args) -> None:
    """(Ctrl+Z itself waits – ``ops_real_place``'s keys –; this is the Edit menu's.)"""
    j = _JOB[0]
    if j is not None and j.putting:
        j.cancel("Undo was used while the place was put down: press Make again")


def _left_over():
    """A half-made place that an undo step made meanwhile brought back."""
    if not busy() and _builders() and len(bpy.data.scenes) > len(_builders()):
        clear_builder()


@persistent
def _undo_post(*_args) -> None:
    if _builders() and not bpy.app.background:
        bpy.app.timers.register(_left_over, first_interval=0.05)   # (never inside the undo itself)


@persistent
def _save_pre(*_args) -> None:
    j = _JOB[0]
    if j is not None and j.putting:
        j.cancel("The project was saved while the place was put down: press Make again")
    if not busy() and _builders() and len(bpy.data.scenes) > len(_builders()):
        clear_builder()                                   # (never in a file)


@persistent
def _load_pre(*_args) -> None:
    from . import world_ai
    world_ai._SOURCE.clear()
    _summary.cache_clear()
    j, _JOB[0] = _JOB[0], None
    if j is not None and (j.running or j.waiting):
        j.waiting = []
        _OPENED[0] = j
        j._stop = True
        j._steps = None
        j.state = "stopped"


@persistent
def _load_failed(*_args) -> None:
    """The file could not be opened: this project is still here, and so are the pieces that were being made."""
    j, _OPENED[0] = _OPENED[0], None
    if j is not None:
        clear_builder()
        _JOB[0] = j
        j.error = "Stopped: another project was to be opened. Nothing in this one changed; press Make again"


@persistent
def _load_post(*_args) -> None:
    _OPENED[0] = _HAD[0] = None
    for s in _builders():                                 # (never saved by the app; a file written by a crash's rescue)
        if len(bpy.data.scenes) > 1:
            clear_builder()
            break


HANDLERS = (("save_pre", place_changes.before_save), ("save_post", place_changes.after_refill),
            ("load_post", place_changes.after_refill), ("save_post_fail", place_changes.failed_save),
            ("undo_pre", _undo_pre), ("redo_pre", _undo_pre), ("save_pre", _save_pre), ("load_pre", _load_pre),
            ("load_post", _load_post), ("load_post_fail", _load_failed), ("undo_post", _undo_post), ("redo_post", _undo_post), ("render_init", sign))


def _road_openings(scene, t, tx, ty):
    if "fr_road_openings" in t.channels:
        return t.channels["fr_road_openings"][t.tile_window(tx, ty)][:-1, :-1] > .5


def register():
    from . import maker_roads, maker_terrain
    if _road_openings not in maker_roads.HIDERS:
        maker_roads.HIDERS.append(_road_openings)
    if _photo_goes not in maker_terrain.BEFORE_REMOVE:
        maker_terrain.BEFORE_REMOVE.append(_photo_goes)
    if _things_go not in maker_terrain.BEFORE_REMOVE:
        maker_terrain.BEFORE_REMOVE.append(_things_go)
    from . import place_far
    place_far.register()
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            if fn == place_changes.before_save:
                lst.insert(0, fn)
            else:
                lst.append(fn)


def unregister():
    from . import maker_roads, place_far
    if _road_openings in maker_roads.HIDERS:
        maker_roads.HIDERS.remove(_road_openings)
    place_far.unregister()
    cancel()
    from . import maker_terrain
    if _photo_goes in maker_terrain.BEFORE_REMOVE:
        maker_terrain.BEFORE_REMOVE.remove(_photo_goes)
    if _things_go in maker_terrain.BEFORE_REMOVE:
        maker_terrain.BEFORE_REMOVE.remove(_things_go)
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
