"""The workshop in the scene (task 0620a, Surroundings W1c P0; designed in prep P0620, ``tasks/0620_prep/DESIGN.md``).

**Saved:** the workshop's settings are ONE plain dict (``core/workshop.to_data``) kept as JSON text in the project
(``scene.fresing.maker.workshop``) – the only saved workshop data, with the level of detail (``maker.detail``).
Everything else is made again from them: one object per part of ``core/workshop.parts`` in the collection
"FR workshop", the lamps as one point cloud that instances a light. The meshes are saved with the project, so nothing
is rebuilt when a project opens. A text property is part of the undo memory: Ctrl+Z brings the settings and the meshes
back together; the cache here is keyed by the text, so it follows an undo.

**Rebuild in place:** a change makes a changed copy of the settings, stores it and remakes only the parts
``core/workshop.changes`` names (plus the parts that are new by the change; parts that are gone are taken away).
A rebuild in place gives the same meshes as a fresh build (``tests/test_maker_workshop.py`` checks every change kind).

**Big-model rules** (0468 / 0498, CLAUDE.md 8): nothing here walks ``scene.objects`` – the workshop's objects are
found through its own collection, the machine's roots through ``panel_cache.model_roots``; material slots are never
rewritten on a change of geometry (every mesh holds a slot for every surface kind's default material from the start:
rewriting slots costs ~1.5 s at 25,000 objects, a geometry change ~0.25 s); new objects only when parts appear or go.

**Hooks** for the tasks that follow (DESIGN §7):

- ``LOOKS`` (0621): functions ``(kind, choice) -> Material | None``, the first that answers gives the look; until then
  ``_look_for`` makes one plain material per surface kind. ``LOOK_CHOICES[kind] = [(id, words), …]`` = the material
  choices the page offers for a kind (none until 0621: the page hides the choice fields).
- ``LEAF_HOOKS`` (0622, doors that open): objects with ``claims(ws, opening) -> bool``, ``make(scene, ws, oid, coll)``,
  ``update(scene, ws, oid)`` and ``remove(scene, oid)``. A claimed opening's still leaf part is never built here; the
  hook's model is made when the opening is first claimed (``make`` – also at Rebuild all, where its model may already
  stand: keep it), updated when a change touched the opening or its wall, removed when the opening or the claim goes.
  A rebuild never remakes such a model (its joint, keys and lead-motion rows would go).
- ``AFTER`` (0623, cranes on a runway): functions ``(scene, ws, names)`` called after every build / rebuild with the
  part names that were made.
- ``PROBLEMS`` (0622a): functions ``ws -> [Problem]`` whose problems ``checked`` adds to ``core/workshop.check``'s (the
  doors' headroom, a sliding gate's room); one that raises is left out.
"""

from __future__ import annotations

import contextlib
import json
import math
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import workshop as W
from ..core import workshop_far as F
from . import maker_cleanup

COLLECTION = "FR workshop"
LAMP_LIGHT = "FR ws lamp light"     # the collection holding the lights the lamps instance (not in the scene)
LAMP_TREE = "FR ws lamps"
TAG = "fr_ws_part"                  # on each workshop object: its part name ("wall w1", "roof r1" …)
LAMP_TAG = "fr_ws_lamp"             # on the lamps' object
KIND_TAG = "fr_ws_kind"             # on a stand-in material: its surface kind
PREFIX = "FR ws "                   # object names: "FR ws wall w1"
DETAIL = {"SHELL": "simple", "FULL": "full"}

LOOKS: list = []                    # 0621: [fn(kind, choice) -> Material | None]
PART_LOOKS: list = []              # task 0630b: fn(part name, kind, choice) -> material or None, asked before LOOKS
LOOK_CHOICES: dict = {}             # 0621: {kind: [(choice id, words), …]} – the page's material choices
LEAF_HOOKS: list = []               # 0622: [obj with claims / make / update / remove]
AFTER: list = []                    # 0623: [fn(scene, ws, names)] – ws None: the workshop was removed
PROBLEMS: list = []                 # 0622a: [fn(ws) -> [core.workshop.Problem]] – added to ``checked``

_CACHE: dict = {"text": None, "ws": None, "error": "", "checked": None, "site": None, "lamps": None}
CHANGE: list = [None]               # task 0820c: the ``core/workshop_far.Change`` under way (None: all is looked at) …
BUILT: list = [None]                # … and the parts just made ({part name: Part}), for the hooks in ``AFTER``
TIMES: dict = {}                    # the last build's / rebuild's times (s) and counts – tests and the PC check read them
SLOTS_CHANGED = [0]                 # meshes whose material slots had to change (each costs a relations rebuild)


class WorkshopError(W.WorkshopError):
    """A change that cannot be made, in a plain sentence."""


# ---------------------------------------------------------------------------------------------- the saved settings

def state(scene):
    return scene.fresing.maker


def has_workshop(scene) -> bool:
    return bool(state(scene).workshop)


def detail(scene) -> str:
    """The core's level of detail: "simple" (Shell) or "full"."""
    return DETAIL.get(state(scene).detail, "full")


def _read(text: str):
    """(workshop, "") or (None, the sentence why it cannot be read)."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return None, "The workshop's settings in this project cannot be read: they are not a workshop."
    try:
        return W.from_data(data), ""
    except W.WorkshopError as e:
        return None, str(e)
    except Exception:  # noqa: BLE001 – whatever the text holds, a plain sentence
        return None, "The workshop's settings in this project cannot be read: they are not a workshop."


def get(scene) -> W.Workshop | None:
    """The workshop of the project (read once per change of its text), or None (none, or its text cannot be read –
    ``error(scene)`` says why). Do not change it: ``copy`` gives one to change."""
    if _HELD and _HELD[-1][0] is not None and _HELD[-1][0] == scene:
        return _HELD[-1][1]
    text = state(scene).workshop
    if not text:
        return None
    if _CACHE["text"] != text:
        ws, why = _read(text)
        _CACHE.update(text=text, ws=ws, error=why, checked=None, site=None, lamps=None)
    return _CACHE["ws"]


def error(scene) -> str:
    """Why the stored settings cannot be read ("" when they can, or when there are none)."""
    get(scene)
    return _CACHE["error"] if has_workshop(scene) else ""


def site(scene) -> F.Site:
    """The stored workshop's pieces (``core/workshop_far``), worked out once per change."""
    ws = get(scene)
    if _CACHE["site"] is None or _CACHE["site"].ws is not ws:
        _CACHE["site"] = F.Site(ws)
    return _CACHE["site"]


def put(scene, ws: W.Workshop) -> None:
    """Store the settings (one JSON text: the project's only saved workshop data)."""
    text = json.dumps(W.to_data(ws), separators=(",", ":"), sort_keys=True)
    st = state(scene)
    if st.workshop != text:
        st.workshop = text
    _CACHE.update(text=text, ws=ws, error="", checked=None, site=None, lamps=None)


def copy(scene) -> W.Workshop:
    """A copy to change (the stored one stays as it is until ``put``). Raises ``WorkshopError`` in words when there
    is no workshop or its settings cannot be read."""
    ws = get(scene)
    if ws is None:
        raise WorkshopError(error(scene) or "There is no workshop in this project yet: draw its walls or make one "
                                            "on the Simple page first.")
    out = W.from_data(W.to_data(ws)) if len(ws.rooms) < F.MANY else W.duplicate(ws)
    from . import maker_workshop_things
    maker_workshop_things.fill(scene, out)                     # task 0860d: the loose things as they stand now
    return out


def forget() -> None:
    """Drop what is kept between calls (a project was opened)."""
    _CACHE.update(text=None, ws=None, error="", checked=None, site=None, lamps=None)


@persistent
def _on_load(_dummy=None) -> None:
    forget()                         # nothing is rebuilt: the meshes are saved with the project


def register():
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    from . import maker_plan, maker_workshop_draw
    if follow_plan not in maker_plan.MOVED:                      # task 0620b: the walls follow the plan (R4)
        maker_plan.MOVED.append(follow_plan)
    if maker_workshop_draw.plan_preview not in maker_plan.PREVIEW:
        maker_plan.PREVIEW.append(maker_workshop_draw.plan_preview)


def unregister():
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    from . import maker_plan, maker_workshop_draw
    if follow_plan in maker_plan.MOVED:
        maker_plan.MOVED.remove(follow_plan)
    if maker_workshop_draw.plan_preview in maker_plan.PREVIEW:
        maker_plan.PREVIEW.remove(maker_workshop_draw.plan_preview)
    maker_workshop_draw.release(everything=True)


# ------------------------------------------------------------------------------------------------------ problems

def _show(value: float, kind: str) -> str:
    """A Problem's number in the user's units. Its angles are degrees (``core/workshop.Problem``), the unit table's
    radians (task 0624b: a saw-tooth's 6° read "343.8°")."""
    from ..core import units
    try:
        return units.show(math.radians(value) if kind == "angle" else value, kind)
    except Exception:  # noqa: BLE001 – an odd unit choice never hides a problem
        return W._plain(value, kind)


def checked(scene) -> list:
    """``core/workshop.check`` of the stored settings, kept per text (the page asks at every redraw)."""
    ws = get(scene)
    if ws is None:
        return []
    if _CACHE["checked"] is None:
        _CACHE["checked"] = _check(ws)
    return _CACHE["checked"]


def _check(ws) -> list:
    found = list(W.check(ws))
    for fn in PROBLEMS:
        try:
            found += list(fn(ws))
        except Exception as e:  # noqa: BLE001 – a hook's fault never hides the workshop's own problems
            print(f"Fresing: workshop problems of {getattr(fn, '__module__', fn)} left out: {e}")
    return found


def problems(scene) -> list:
    """The workshop's problems as plain sentences, numbers in the user's units: the ones that stop it first, then the
    remarks. The settings that cannot be read are one sentence."""
    why = error(scene)
    if why:
        return [why]
    found = checked(scene)
    return [p.sentence(_show) for p in sorted(found, key=lambda p: not p.stops)]


def problem_line(scene) -> str:
    """One line that is always there (the panel stays still): "No problems." / the first + "(and 2 more)"."""
    if not has_workshop(scene):
        return ""
    said = problems(scene)
    if not said:
        return "No problems."
    more = len(said) - 1
    return said[0] + (f" (and {more} more)" if more else "")


# ---------------------------------------------------------------------------------------------- objects and meshes

def collection(scene, make: bool = True):
    """The workshop's own collection (linked to the scene), made when asked."""
    st = state(scene)
    coll = st.collection
    if coll is not None:
        try:
            coll.name  # noqa: B018 – a removed collection raises
            return coll
        except ReferenceError:
            coll = None
    if not make:
        return None
    coll = bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(coll)
    st.collection = coll
    return coll


def objects(scene) -> dict:
    """{part name: object} of the workshop – from its own collection, never the scene. Two objects with one part's tag
    (a Shift+D copy of a workshop part): the one named for the part is the part (task 0700, review 0666 A 9); the copy
    leaves the workshop at the next change (``_copies_out``)."""
    coll = collection(scene, make=False)
    if coll is None:
        return {}
    out = {}
    for ob in coll.objects:
        name = ob.get(TAG)
        if name is None:
            continue
        had = out.get(name)
        if had is None or (had.name != PREFIX + name and ob.name == PREFIX + name):
            out[name] = ob
    return out


def copies(scene) -> list:
    """The workshop's objects that carry a part's tag but are not that part (Shift+D / Alt+D copies)."""
    coll = collection(scene, make=False)
    if coll is None:
        return []
    real = set(objects(scene).values())
    return [ob for ob in coll.objects if TAG in ob and ob not in real]


def _copies_out(scene) -> int:
    """Task 0700 (review 0666 A 9): a copy of a workshop part the user made is the user's own object – it leaves the
    workshop's collection (into the scene's), loses the tag and gets a mesh of its own, so it stays as it is and no
    change of the workshop or Remove the workshop touches it."""
    gone = copies(scene)
    if not gone:
        return 0
    coll = collection(scene, make=False)
    for ob in gone:
        del ob[TAG]
        if ob.data is not None and ob.data.users > 1:
            ob.data = ob.data.copy()
        if ob.name not in scene.collection.objects:
            scene.collection.objects.link(ob)
        coll.objects.unlink(ob)
    return len(gone)


def lamp_object(scene):
    coll = collection(scene, make=False)
    if coll is None:
        return None
    return next((o for o in coll.objects if LAMP_TAG in o), None)


def _look_for(kind: str, choice: str):
    """The material for a surface kind and the user's choice: a look of 0621 (``LOOKS``) when one answers, else a
    plain stand-in per kind ("FR ws <kind>" – its plain colour from ``core/workshop.KIND_COLOUR``)."""
    if choice.startswith(("own#", "own_detail#")):
        from . import buildings
        m = buildings.material("own", choice[choice.index("#"):])
        m[KIND_TAG] = kind
        return m
    for fn in LOOKS:
        m = fn(kind, choice)
        if m is not None:
            return m
    name = f"FR ws {kind}" + (f" · {choice}" if choice else "")
    m = bpy.data.materials.get(name)
    if m is not None and not m.library:
        return m
    m = bpy.data.materials.new(name)
    r, g, b = W.KIND_COLOUR[kind]
    m.diffuse_color = (r, g, b, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.6
        if kind in ("glass", "roof_light"):
            bsdf.inputs["Alpha"].default_value = 0.3
            m.diffuse_color = (r, g, b, 0.3)
        if kind == "lamp_glow":
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.97, 0.9, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 30.0
    m[KIND_TAG] = kind
    return maker_cleanup.made(m, "workshop")


material = _look_for                 # the prototype's name

_HELD: list = []                     # … and the settings read once meanwhile: (scene, workshop)
_SLOTS: list = [None]                # … and the mesh new ones are copied from
_KEPT: list = []                     # task 0863c: the looks asked for so far while many parts are written (``looks_kept``)


@contextlib.contextmanager
def looks_kept(scene=None):
    """While many parts are written in one go each surface's look is asked once (a town's 1,800 parts asked the same 33
    looks 61,000 times, 7 of 11 s), ``scene``'s settings are read once, and a new mesh starts as a copy of one that has the
    slots. Nothing that takes a material away or changes the settings may run inside."""
    _KEPT.append({})
    _HELD.append((scene, get(scene)) if scene is not None else (None, None))
    try:
        yield
    finally:
        _KEPT.pop()
        _HELD.pop()
        if not _KEPT and _SLOTS[0] is not None:
            bpy.data.meshes.remove(_SLOTS[0])
            _SLOTS[0] = None


def _new_mesh(name: str):
    """An empty mesh; while many are made (``looks_kept``) with every kind's slot from the start (copied: 31 slots added one
    by one took 1.3 ms a part in a town)."""
    if not _KEPT or name.startswith(PREFIX + "yard "):        # (a yard has no use for them, see ``write_mesh``)
        return bpy.data.meshes.new(name)
    if _SLOTS[0] is None:
        _SLOTS[0] = bpy.data.meshes.new("FR workshop slots")
        for k in W.KIND_IDS:
            _SLOTS[0].materials.append(_kept_look(k, ""))
    me = _SLOTS[0].copy()
    me.name = name
    return me


def _kept_look(kind: str, choice: str):
    if not _KEPT:
        return _look_for(kind, choice)
    got = _KEPT[-1]
    if (kind, choice) not in got:
        got[kind, choice] = _look_for(kind, choice)
    return got[kind, choice]


def _look_of_part(name: str, kind: str, choice: str):
    """Task 0630b: the material of a surface whose look depends on its part (an apron, a yard), or None. Asked when the
    mesh is written: a slot added after the object stands costs Blender a second whole update (~1.6 s at 25k objects)."""
    for fn in PART_LOOKS:
        m = fn(name, kind, choice)
        if m is not None:
            return m
    return None


HAND = "fr_ws_hand"                 # on a part's mesh: {"kind\tchoice": material name} – the user's own materials
FACE_KEYS = "fr_ws_keys"            # on a part's mesh: the (kind, choice) keys its faces were written with (JSON)
FACE_KEY = "fr_ws_k"                # FACE attribute: each face's index into FACE_KEYS


def ours(m) -> bool:
    """A material the workshop put there (a stand-in, or a look of 0621) – not one the user put on by hand."""
    return m is None or KIND_TAG in m or "fr_ws_key" in m


def hand_materials(me) -> dict:
    """Task 0700 (owner's pick 0666-2 ★: a material you put on a workshop wall by hand is kept through every later
    change). ``{(kind, choice): Material}`` read from the mesh as it stands, before it is written again: a surface
    whose faces mostly carry one material that is not the workshop's own (put in a slot, or on faces in Edit Mode) is
    the user's. A surface with no faces this time keeps what was stored for it."""
    out = {}
    try:
        stored = json.loads(me.get(HAND, "") or "{}")
    except (TypeError, ValueError):
        stored = {}
    for key, name in stored.items():
        m = bpy.data.materials.get(name)
        if m is not None and "\t" in key:
            out[tuple(key.split("\t", 1))] = m
    try:
        keys = [tuple(k) for k in json.loads(me.get(FACE_KEYS, "") or "[]")]
    except (TypeError, ValueError):
        keys = []
    att = me.attributes.get(FACE_KEY)
    n = len(me.polygons)
    mats = list(me.materials)
    if att is None or att.domain != "FACE" or not keys or n == 0 or not mats:
        return out
    k = np.empty(n, np.int32)
    att.data.foreach_get("value", k)
    mi = np.empty(n, np.int32)
    me.polygons.foreach_get("material_index", mi)
    mi = np.clip(mi, 0, len(mats) - 1)
    own = np.asarray([not ours(m) for m in mats], bool)
    for j, key in enumerate(keys):
        sel = k == j
        total = int(sel.sum())
        if not total:
            continue
        idx = mi[sel][own[mi[sel]]]
        if len(idx) * 2 > total:
            top = int(np.bincount(idx).argmax())
            out[key] = mats[top]
        else:
            out.pop(key, None)               # the workshop's own look again (the user put it back, or picked one)
    return out


FLOOR_LIFT = 0.001                  # m: a workshop's floor mesh above its level (markings lie at 2 mm)


def write_mesh(me, part: W.Part) -> None:
    """A part into a mesh with foreach_set (CLAUDE.md 8: fast enough while the mouse moves). The slots are kept: only
    a material the mesh has no slot for yet (a new choice) rewrites them. A material the user put on a surface by hand
    stays on it (``hand_materials``, task 0700)."""
    stood = len(me.polygons) > 0
    hand = hand_materials(me) if stood else {}
    a = part.arrays()
    n = len(a["co"])
    me.clear_geometry()
    me.vertices.add(n)
    co = a["co"]
    if part.group == "floor":                    # task 0624d: the background's shadow floor lies at the same height
        co = co + np.array((0.0, 0.0, FLOOR_LIFT), dtype=co.dtype)      # as this one and turned it black
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(len(a["loop_total"]))
    me.polygons.foreach_set("loop_start", a["loop_start"])
    uv = me.uv_layers.new(name="metres")
    uv.data.foreach_set("uv", a["uv"].ravel())
    want = [hand.get((kind, choice)) or _look_of_part(part.name, kind, choice) or _kept_look(kind, choice)
            for kind, choice in a["slots"]]
    have = list(me.materials)
    if set(want) - set(have):                    # a new material: Blender rebuilds relations (~1.5 s at 25k objects)
        if have and stood:                       # so every mesh holds a slot for every kind's default from the start
            SLOTS_CHANGED[0] += 1                # (a new mesh's first slots are no rewrite)
        # A yard slab never turns into a wall, floor or lamp. Avoid the whole hall's
        # spare looks (and its wear picture) on a site with only paving.
        base = [] if part.name.startswith("yard ") else [_kept_look(k, "") for k in W.KIND_IDS]
        extra = [m for m in dict.fromkeys(have + want) if m not in base]
        if have != (base + extra)[:len(have)]:
            me.materials.clear()
            have = []
        for m in (base + extra)[len(have):]:
            me.materials.append(m)
        have = base + extra
    where = {m: i for i, m in enumerate(have)}   # the same materials in another order: renumber the faces only
    remap = np.asarray([where[m] for m in want], np.int32)
    me.polygons.foreach_set("material_index", remap[a["slot"]] if len(a["slot"]) else a["slot"])
    att = me.attributes.new(FACE_KEY, "INT", "FACE")    # clear_geometry took the old one
    att.data.foreach_set("value", np.asarray(a["slot"], np.int32))
    if part.name.startswith("opening "):
        from . import own_distance
        own_distance.mark(me, [c.startswith("own_detail#") for c in part.M])
    if hasattr(part, "pieces"):
        from . import close_up
        pieces = me.attributes.new(close_up.PIECE, "INT", "FACE")
        pieces.data.foreach_set("value", np.asarray(part.pieces, np.int32))
    keys = json.dumps([list(km) for km in a["slots"]])
    if me.get(FACE_KEYS) != keys:
        me[FACE_KEYS] = keys
    names = json.dumps({f"{k}\t{c}": m.name for (k, c), m in sorted(hand.items())}) if hand else ""
    if me.get(HAND, "") != names:
        me[HAND] = names
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)


MADE_OR_DROPPED = [0]               # task 0700: goes up whenever a part's object is made or removed (a drag asks it)


def _new_object(coll, name: str, part: W.Part):
    MADE_OR_DROPPED[0] += 1
    me = _new_mesh(PREFIX + name)
    write_mesh(me, part)
    ob = bpy.data.objects.new(PREFIX + name, me)
    ob[TAG] = name
    coll.objects.link(ob)
    return ob


def _claims(ws: W.Workshop | None, openings=None) -> dict:
    """{opening id: the hook that claims it} (0622 makes those leaves itself). ``openings``: only these."""
    out = {}
    if ws is None or not LEAF_HOOKS:
        return out
    for o in ws.openings if openings is None else openings:
        for h in LEAF_HOOKS:
            try:
                if h.claims(ws, o):
                    out[o.id] = h
                    break
            except Exception:  # noqa: BLE001 – a hook's fault never stops the building
                continue
    return out


def _leaf_names(claims: dict) -> set:
    return {f"opening {oid} leaf" for oid in claims}


def _put_parts(scene, built: dict, have: dict) -> tuple:
    coll = collection(scene)
    made = changed = 0
    with looks_kept(scene):
        for name, part in built.items():
            ob = have.get(name)
            if ob is None:
                ob = _new_object(coll, name, part)
                made += 1
            else:
                write_mesh(ob.data, part)
                changed += 1
            if name.startswith("opening "):
                from . import own_distance
                own_distance.attach(ob)
    return made, changed


def _hooks_after(scene, ws, was_claims: dict, now_claims: dict, touched: set | None) -> None:
    """The leaf hooks once the parts stand: ``remove`` for an opening no longer claimed by its hook, ``make`` for one
    newly claimed (and for every claimed one when ``touched`` is None: a whole build – its model may stand already),
    ``update`` for a claimed one the change touched (``touched`` = those openings)."""
    coll = collection(scene)
    for oid, h in was_claims.items():
        if now_claims.get(oid) is not h:
            try:
                h.remove(scene, oid)
            except Exception:  # noqa: BLE001 – a hook's fault never stops the building
                pass
    for oid, h in now_claims.items():
        try:
            if touched is None or was_claims.get(oid) is not h:
                h.make(scene, ws, oid, coll)
            elif oid in touched:
                h.update(scene, ws, oid)
        except Exception:  # noqa: BLE001
            pass


def _touched_openings(names) -> set:
    return {n.split()[1] for n in names if n.startswith("opening ")}


def _walls_openings(ws, names) -> set:
    walls = {n.split()[1] for n in names if n.startswith("wall ")}
    return {o.id for o in ws.openings if o.wall in walls}


def build(scene, problems: list | None = None, was_claims: dict | None = None) -> dict:
    """Every part made again from the stored settings (Make / Rebuild all / Detail). Objects of parts that are gone
    are taken away, objects of parts that stay keep their names and slots. Raises ``WorkshopError`` when the stored
    settings cannot be read (what stands is left as it is). ``was_claims``: the leaf hooks' openings before new
    settings were stored (``new_from``), so a door that went is removed."""
    t0 = time.perf_counter()
    ws = get(scene)
    if ws is None:
        if has_workshop(scene):
            raise WorkshopError(error(scene))
        remove_objects(scene)
        return {}
    det = detail(scene)
    probs = [] if problems is None else problems
    built = W.parts(ws, detail=det, problems=probs)
    claims = _claims(ws)
    for name in _leaf_names(claims):
        built.pop(name, None)
    from . import maker_far                           # task 0820c: buildings nobody stands in are one object each
    st = site(scene)
    far = maker_far.choose(scene, st, whole=True)
    stay = {maker_far.name_of(st.pieces[k]) for k in far} | {n for n in built if st.owner(n) not in far} if far else set(built)
    for k in far:
        for o in st.pieces[k].openings:
            claims.pop(o.id, None)
    t1 = time.perf_counter()
    _copies_out(scene)
    have = objects(scene)
    for name in set(have) - stay:
        _drop(scene, have.pop(name))
    for ob in have.values():                          # task 0700 (0666 A 8): a part moved by hand goes back
        _put_back(ob)
    n_far = maker_far.put(scene, ws, st, far, built, have)
    made, changed = _put_parts(scene, built, have)
    made, changed = made + n_far[0], changed + n_far[1]
    t2 = time.perf_counter()
    n_lamps = lamps(scene, ws)
    t3 = time.perf_counter()
    _hooks_after(scene, ws, was_claims or {}, claims, None)
    _after(scene, ws, set(built) | n_far[2], built)
    TIMES.clear()
    TIMES.update(build_geometry=t1 - t0, build_meshes=t2 - t1, build_lamps=t3 - t2, parts=len(built), made=made,
                 changed=changed, lamps=n_lamps, problems=list(probs))
    return built


def _after(scene, ws, names: set, built: dict, change=None) -> None:
    CHANGE[0], BUILT[0] = change, built
    try:
        for fn in AFTER:
            fn(scene, ws, names)
    finally:
        CHANGE[0] = BUILT[0] = None


def _short(scene, now: F.Site, names) -> F.Change | None:
    """The change from the stored workshop to ``now`` worked out on the buildings it touched (task 0820c), or None: the
    long way (few buildings, or something the whole site shares)."""
    if not has_workshop(scene) or get(scene) is None:
        return None
    was = site(scene)
    if not was.many:
        return None
    ch = F.change(was, now, detail=detail(scene), extra=names)
    if ch is None or set(names) - ch.here - ch.here_was - set(F.SHARED) - {n for n in names if n.startswith("yard ")}:
        return None
    ch.names |= set(names) & ch.here
    ch.shared |= {n for n in names if n in F.SHARED}
    return ch


def rebuild(scene, ws: W.Workshop, names: set, was_names: set | None = None, change: F.Change | None = None,
            apart=()) -> dict:
    """Store ``ws`` and remake only ``names`` (from ``core/workshop.changes``); parts that are new by the change are
    made, parts that are gone are taken away (``was_names`` = ``part_names`` before the change; without it the
    objects there are compared). ``change``: what ``core/workshop_far.change`` found (a site of many buildings: only the
    buildings touched are looked at; worked out here when the caller did not). ``apart``: rooms whose building – one object
    until now (``maker_far``) – goes apart."""
    from . import maker_far
    t0 = time.perf_counter()
    before = get(scene)
    ch = change
    if ch is None and not apart and before is not None and before is not ws and len(ws.rooms) >= F.MANY:
        ch = _short(scene, F.Site(ws), names)
    was_site = site(scene) if before is not None else None
    was_checked = _CACHE["checked"]
    was_lamps = _CACHE["lamps"]
    had = maker_far.joined(scene)
    was_still = maker_far.still(scene) if had else set()
    put(scene, ws)
    if ch is not None:
        _CACHE["site"] = ch.now
    st = site(scene)
    far = maker_far.choose(scene, st, False, was_site, apart) if had or st.many else set()
    if ch is not None and any(st.of.get(("rooms", r)) not in far | ch.mine for r in had if ("rooms", r) in st.of):
        ch = None                                     # another building goes apart too (a machine came into it): all of it
    was_claims = _claims(before, _openings(ch.was, ch.mine_was) if ch else None)
    det = detail(scene)
    claims = _claims(ws, _openings(ch.now, ch.mine) if ch else None)
    leaves = _leaf_names(claims)
    here = set(ch.here if ch else W.part_names(ws, detail=det)) - leaves
    for k in far:
        for o in st.pieces[k].openings:
            claims.pop(o.id, None)
    for oid in was_still:
        was_claims.pop(oid, None)
    _copies_out(scene)
    have = objects(scene)
    home = {n: st.owner(n) for n in here} if far else {}
    now = {n for n in here if home.get(n) not in far} if far else here          # the parts that are objects of their own
    names = set(ch.names | ch.new if ch else names) & here
    names |= now - (set(was_names) if was_names is not None and not had and ch is None else set(have))
    names |= now - set(have)                          # a part whose object went (by hand): made again
    again = {home[n] for n in names if home.get(n) in far} | {k for k in set(home.values()) & far
                                                              if maker_far.name_of(st.pieces[k]) not in have}
    names |= {n for n in here if home.get(n) in again}
    probs: list = []
    if ch is None:
        built = W.parts(ws, detail=det, only=names, problems=probs)
    else:
        built = W.parts(ch.after, detail=det, only=names - ch.shared, problems=probs)
        if ch.shared:
            built.update(W.parts(ws, detail=det, only=ch.shared, problems=probs))
            names |= ch.shared
    t1 = time.perf_counter()
    stand = {maker_far.name_of(st.pieces[k]) for k in far}
    if ch is None:
        gone = set(have) - now - stand
    else:
        rooms = ch.rooms(False)
        gone = ((ch.here_was | ch.here) - now | {n for r, n in had.items() if r in rooms}) - stand
    for name in gone & set(have):
        _drop(scene, have.pop(name))
    n_far = maker_far.put(scene, ws, st, again, built, have)
    made, changed = _put_parts(scene, built, have)
    made, changed = made + n_far[0], changed + n_far[1]
    t2 = time.perf_counter()
    if (ch is not None and (ch.gone or ch.new)) or (was_names is not None and set(was_names) != here) or \
            any(n.startswith(("lamps ", "roof ", "wall ")) for n in names):
        lamps(scene, ws, ch, was_lamps)
    elif ch is not None:
        _CACHE["lamps"] = was_lamps
    _hooks_after(scene, ch.after if ch else ws, was_claims, claims, _touched_openings(names) | _walls_openings(ws, names))
    t3 = time.perf_counter()
    _after(scene, ws, set(built) | n_far[2], built, ch)
    if ch is not None and was_checked is not None:
        _CACHE["checked"] = ch.problems(was_checked, _check)
    TIMES.clear()
    TIMES.update(rebuild_geometry=t1 - t0, rebuild_meshes=t2 - t1, rebuild_doors=t3 - t2,
                 rebuild_after=time.perf_counter() - t3, rebuilt=len(built) + n_far[0] + n_far[1], made=made, changed=changed,
                 problems=probs, short=ch is not None)
    return built


def _openings(st: F.Site, keys) -> list:
    return [o for k in keys for o in st.pieces[k].openings]


_IDENTITY = None


def _put_back(ob) -> None:
    """The workshop stands where its settings say (at the world's origin): a part moved, turned or parented by hand is
    put back (Rebuild all, Detail – task 0700). Only written when it differs (a write tags the object)."""
    global _IDENTITY
    if _IDENTITY is None:
        from mathutils import Matrix
        _IDENTITY = Matrix.Identity(4)
    if ob.parent is not None:
        ob.parent = None
    if ob.matrix_basis != _IDENTITY:
        ob.matrix_basis = _IDENTITY
    if ob.matrix_parent_inverse != _IDENTITY:
        ob.matrix_parent_inverse = _IDENTITY


_BIN: list | None = None            # task 0860b: what goes in the change under way (``one_bin``), None = at once


@contextlib.contextmanager
def one_bin():
    """Everything a change takes away goes in ONE call (each call costs ~30 ms beside 11,000 parts, and a workshop made
    again threw away twenty times). Until then it has no name, no mark and no parent, so nothing finds it."""
    global _BIN
    if _BIN is not None:
        yield
        return
    _BIN = []
    try:
        yield
    finally:
        rows, _BIN = _BIN, None
        _remove_all(rows)


def empty_bin() -> None:
    """Now (before a scene update, so it is not updated for things that go right after it)."""
    if _BIN:
        rows = list(_BIN)
        _BIN.clear()
        _remove_all(rows)


def _remove_all(rows: list) -> None:
    if rows:
        bpy.data.batch_remove(rows)


def throw_away(rows: list) -> None:
    """Objects and their meshes out of the project: at once, or together with the rest of the change (``one_bin``)."""
    if _BIN is None:
        _remove_all(rows)
        return
    for x in rows:
        if isinstance(x, bpy.types.Object):
            for k in list(x.keys()):
                del x[k]
            if x.parent is not None:
                x.parent = None
        x.name = "FR gone"
    _BIN.extend(rows)


def _linked_elsewhere(ob):
    return ob.use_fake_user or ob.asset_data or (ob.users > 1 and len(ob.users_collection) > 1)


def _drop(scene, ob) -> None:
    if _linked_elsewhere(ob):
        collection(scene).objects.unlink(ob)
        return
    MADE_OR_DROPPED[0] += 1
    data = ob.data
    if _BIN is not None:
        throw_away([ob] + ([data] if data is not None and data.users == 1 else []))
        return
    bpy.data.objects.remove(ob)
    if data is not None and data.users == 0:
        (bpy.data.meshes if isinstance(data, bpy.types.Mesh) else bpy.data.lights).remove(data)


def remove_objects(scene) -> None:
    """Take the workshop's objects and its collection away (its settings stay)."""
    coll = collection(scene, make=False)
    for oid, h in _claims(get(scene)).items():
        try:
            h.remove(scene, oid)
        except Exception:  # noqa: BLE001
            pass
    for fn in AFTER:                                  # task 0623a: the cranes go with the workshop (ws None)
        try:
            fn(scene, None, set())
        except Exception:  # noqa: BLE001
            pass
    if coll is None:
        return
    # Normally two users: this scene and its maker pointer. Leave another scene's
    # collection (or an instance source) intact.
    if coll.users > 2 or coll.library or coll.use_fake_user or coll.asset_data:
        state(scene).collection = None
        if coll.name in scene.collection.children:
            scene.collection.children.unlink(coll)
        return
    _copies_out(scene)
    obs = []
    for ob in coll.objects:
        if TAG in ob or LAMP_TAG in ob:
            if not _linked_elsewhere(ob):
                obs.append(ob)
        elif len(ob.users_collection) == 1:
            scene.collection.objects.link(ob)
    for child in coll.children:
        if child.users == 1:
            scene.collection.children.link(child)
    MADE_OR_DROPPED[0] += len(obs)
    datas = {ob.data for ob in obs if ob.data is not None}
    bpy.data.batch_remove(obs)
    bpy.data.batch_remove([d for d in datas if d.users == 0])
    bpy.data.collections.remove(coll)
    state(scene).collection = None
    maker_cleanup.release("workshop")
    _release_light()


def remove(scene) -> None:
    """Remove the workshop: its objects and its settings (one undo step for the caller)."""
    remove_objects(scene)
    st = state(scene)
    st.workshop = ""
    st.pick = ""
    forget()
    _plan_follows(scene)
    from . import surroundings
    surroundings.refresh_ground(scene)  # its earlier hook still saw the old building footprint


# ------------------------------------------------------------------------------------------------------------- lamps

LAMP_POWER = 400.0                  # W per light (Cycles) – a first guess; its look is 0621's ("lamps")


def _lamp_tree():
    g = bpy.data.node_groups.get(LAMP_TREE)
    if g is not None and not g.library:
        return g
    g = bpy.data.node_groups.new(LAMP_TREE, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    from . import maker_lamps
    maker_lamps.tree(g)
    return g


def _lamp_light():
    lc = bpy.data.collections.get(LAMP_LIGHT)
    if lc is not None and not lc.library:
        return lc
    lc = bpy.data.collections.new(LAMP_LIGHT)          # a collection of its own, not in the scene
    data = bpy.data.lights.new("FR ws lamp", "POINT")
    data.energy = LAMP_POWER
    data.shadow_soft_size = 0.25
    ob = bpy.data.objects.new(LAMP_LIGHT, data)
    lc.objects.link(ob)
    for block in (data, ob, lc):
        maker_cleanup.made(block, "lamp")
    return lc


def _release_light():
    """Release the off-scene light and its optional distant copy only as an untouched set."""
    lc = bpy.data.collections.get(LAMP_LIGHT)
    if lc is None or lc.users or lc.children or len(lc.objects) not in (1, 2):
        return
    blocks = [lc]
    for ob in lc.objects:
        if ob.type != "LIGHT" or ob.users != 1 or ob.data.users != 1 or ob.constraints or ob.modifiers:
            return
        blocks.extend((ob, ob.data))
    if all(maker_cleanup.unchanged(x, "lamp") for x in blocks):
        bpy.data.batch_remove(blocks)


def lamp_positions(scene, ws: W.Workshop) -> list:
    """Where the lights hang: just under each lamp of every room (Full detail only)."""
    return [p for pts in _lamp_rooms(scene, ws).values() for p in pts]


def _lamp_rooms(scene, ws: W.Workshop) -> dict:
    """{room id: where its lights hang}."""
    if detail(scene) != "full":
        return {}
    return {rid: [(p[0], p[1], p[2] - 0.05) for p in pts] for rid, pts in W.lamps_of(ws).items()}


def lamp_lights(scene) -> list:
    """Task 0736: the hall's lamps as (light data, place) – what "FR ws lamps" puts there – for a baked web 3D page;
    [] when they are hidden or there are none."""
    from mathutils import Matrix, Vector
    ob = lamp_object(scene)
    try:
        if ob is None or ob.hide_render or not ob.visible_get() or not len(ob.data.vertices):
            return []
    except RuntimeError:
        return []
    light = next((o.data for o in _lamp_light().objects if o.type == "LIGHT"), None)
    if light is None:
        return []
    return [(light, Matrix.Translation(ob.matrix_world @ Vector(v.co))) for v in ob.data.vertices]


# ----------------------------------------------------------------------------------- the web 3D page (task 0736)

def web_objects(scene) -> list:
    """The workshop's parts for the web 3D page (the doors' own parts are a model's and are there already); what the
    app hides stays hidden (``web3d.objects`` drops it)."""
    return list(objects(scene).values())


WEB_PARTS = web_objects


def web_left_out(scene) -> list:
    """The ground the buildings stand on, named under Export… while its tick is off (task 0852n)."""
    from . import maker_terrain, web3d_around
    if "ground" in web3d_around.ticked(scene):
        return []
    return ["the terrain the buildings stand on"] if any(ob.visible_get() for ob in maker_terrain.tiles(scene)) else []


WEB_LEFT = web_left_out


def used_slots(ob):
    """The material slots a workshop part's faces really use (its mesh holds one for every surface kind); None for
    any other part."""
    me = ob.data
    if me is None or FACE_KEYS not in me:
        return None
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    return set(np.unique(mi).tolist())


def start_view(scene) -> dict | None:
    """Where the web 3D page of a machine in its hall opens: where the app's 3D view stands now – {eye, target, vfov,
    hfov} (metres, degrees) – else what the scene's camera sees; None without either (the page then opens outside,
    with all of it in view)."""
    from . import ops_setup, web3d
    area = None if bpy.app.background else ops_setup.main_view()[1]      # (a background run has no view of the user's)
    rv = area.spaces.active.region_3d if area is not None else None
    if rv is None or rv.view_perspective == "CAMERA":
        return web3d.view_of(scene, scene.camera) if scene.camera is not None else None
    return view_from(rv)


def view_from(rv) -> dict:
    """``start_view`` of a 3D view's ``RegionView3D``; an orthographic view: the same frame, 30° wide."""
    from mathutils import Vector
    from ..core import view_camera
    inv = rv.view_matrix.inverted()
    fwd = -inv.to_3x3().col[2].normalized()
    target = rv.view_location.copy()
    if rv.is_perspective:
        t = [1.0 / rv.window_matrix[i][i] for i in (0, 1)]
        eye = inv.translation
        dist = max((target - eye).dot(fwd), 0.05)
        target = eye + fwd * dist
    else:
        h = view_camera.fit_halves(1.0 / rv.window_matrix[0][0], 1.0 / rv.window_matrix[1][1],
                                   rv.window_matrix[1][1] / rv.window_matrix[0][0])
        dist = max(h) / math.tan(math.radians(15.0))
        t = [v / dist for v in h]
        eye = target - fwd * dist
    return {"eye": [round(float(v), 4) for v in Vector(eye)], "target": [round(float(v), 4) for v in target],
            "hfov": round(math.degrees(2 * math.atan(t[0])), 3), "vfov": round(math.degrees(2 * math.atan(t[1])), 3)}


def lamps(scene, ws: W.Workshop, change=None, had=None) -> int:
    """ONE object for all lamps: a mesh of points (one per lamp, from ``lamp_points``) whose Geometry Nodes put the
    light of "FR ws lamp light" on every point. A change of their number is a change of geometry, never new objects
    (new / removed objects rebuild Blender's relations: ~1.5 s at 25,000 objects). Returns how many lights. ``change``
    with ``had`` (the lamps before it, by room – task 0820c): only the rooms it touched are worked out."""
    from . import maker_lamps
    coll = collection(scene)
    if change is not None and had is not None:
        rooms = dict(had)
        for rid in change.rooms(False):
            rooms.pop(rid, None)
        new = _lamp_rooms(scene, change.after)
        rooms.update((rid, new[rid]) for rid in change.rooms() if rid in new)
    else:
        rooms = _lamp_rooms(scene, ws)
    _CACHE["lamps"] = rooms
    pts = [p for ps in rooms.values() for p in ps]
    ob = lamp_object(scene)
    if ob is None:
        if not ws.rooms:
            return 0
        me = bpy.data.meshes.new("FR ws lamps")
        ob = bpy.data.objects.new("FR ws lamps", me)
        ob[LAMP_TAG] = "all"
        coll.objects.link(ob)
        mod = ob.modifiers.new("FR lamps", "NODES")
        new = bpy.data.node_groups.get(LAMP_TREE) is None
        mod.node_group = _lamp_tree()
        mod.node_group.nodes["light"].inputs[0].default_value = _lamp_light()
        if new:
            maker_cleanup.made(mod.node_group, "workshop")
    if len(pts) > maker_lamps.SMALL:
        maker_lamps.quick_light(_lamp_light())
    me = ob.data
    me.clear_geometry()
    if pts:
        me.vertices.add(len(pts))
        me.vertices.foreach_set("co", np.asarray(pts, np.float32).ravel())
    maker_lamps.halls(ob, site(scene), rooms)
    me.update()
    return len(pts)


# -------------------------------------------------------------------------------------------- changes the tab makes

def _change(scene, edit, extra=(), **which):
    """One change: ``edit(ws)`` on a copy of the stored settings (it returns ``(result, changes' keywords)`` or just a
    result), then the parts ``changes`` names (+ ``extra``) remade in place. ``WorkshopError`` from the edit (a
    sentence) leaves everything as it was. Under the Client view's lock nothing changes (task 0700: the page's door
    choices and the cranes' fields come here too)."""
    if locked(scene):
        return None
    ws = copy(scene)
    det = detail(scene)
    out = edit(ws)
    kw = dict(which)
    if isinstance(out, tuple) and len(out) == 2 and isinstance(out[1], dict):
        out, more = out
        kw.update(more)
    levels = _settle(scene, get(scene), ws)               # task 0834c: a building that takes the machine in
    old = site(scene)
    ch = F.change(old, F.Site(ws), det, extra, levels, **kw) if old.many else None      # task 0820c
    if ch is not None:
        rebuild(scene, ws, ch.names, change=ch)
        _plan_follows(scene)
        return out
    was = W.topology(old.ws)
    was_names = set(W.part_names(old.ws, detail=det))
    names = W.changes(ws, detail=det, was=was, **kw) | set(extra)
    for rid in levels:
        names |= W.changes(ws, detail=det, was=was, level=rid)
    rebuild(scene, ws, names, was_names)
    _plan_follows(scene)
    return out


def _settle(scene, was, ws) -> list:
    """Task 0834c: the floors go to the machines' heights (``machine_floor.settle``), just before ``ws`` is stored."""
    from . import machine_floor
    try:
        return machine_floor.settle(scene, was, ws)
    except Exception as e:  # noqa: BLE001 – a machine that cannot be measured never stops the workshop
        print(f"Fresing Render: the machine's height was not found ({e})")
        return []


def _plan_follows(scene) -> None:
    """Task 0834c: the floor plan lies on the floor, also when that floor is not at 0."""
    from . import maker_plan
    if maker_plan.plan_object(scene) is not None:
        maker_plan.on_the_floor(scene)


def _settings(obj, what: str, settings: dict) -> None:
    """Set fields of a wall / room / opening / column; an unknown setting is refused in words."""
    for k, v in settings.items():
        if k in ("id", "more") or not hasattr(obj, k):
            raise WorkshopError(f"A {what} has no setting \"{k}\".")
        setattr(obj, k, v)


def move_corner(scene, nid: str, x: float, y: float) -> dict:
    """A corner to (x, y) on the floor: its walls, the rooms beside them and every wall round those."""
    def edit(ws):
        ws.move_node(nid, x, y)
    return _change(scene, edit, node=nid)


def set_room(scene, rid: str, **settings) -> None:
    """Room settings (eaves, roof, pitch, lamps …)."""
    def edit(ws):
        _settings(ws.room(rid), "room", settings)
    _change(scene, edit, room=rid)


def set_wall(scene, wid: str, **settings) -> None:
    """Wall settings (thickness, height, plinth, bulge, material, lining)."""
    def edit(ws):
        w = ws.wall(wid)
        for k in ("a", "b"):
            if k in settings:
                raise WorkshopError("A wall's corners are changed by moving them, not by a setting.")
        _settings(w, "wall", settings)
    _change(scene, edit, wall=wid)


def set_opening(scene, oid: str, **settings) -> None:
    """Opening settings (at, width, height, sill, kind, open, flip, material). Its wall is not one of them."""
    def edit(ws):
        o = ws.opening(oid)
        if "wall" in settings:
            raise WorkshopError("An opening stays in its wall: remove it and add it to the other wall.")
        _settings(o, "opening", settings)
        if o.more.get("fittings"):
            from ..core import own_workshop
            own_workshop.check(W._Topo(ws), o)
    _change(scene, edit, opening=oid)


def add_opening(scene, wid: str, at: float, kind: str = "door", **settings) -> str:
    """A door / window … in a wall, its middle ``at`` metres from the wall's corner a. Returns its id."""
    def edit(ws):
        o = ws.add_opening(wid, at, kind, **settings)
        return o.id, {"opening": o.id}
    return _change(scene, edit)


def remove_opening(scene, oid: str) -> None:
    def edit(ws):
        o = ws.opening(oid)
        ws.openings.remove(o)
        return None, {"wall": o.wall}
    _change(scene, edit)


def _column(ws, cid: str):
    for c in ws.columns:
        if c.id == cid:
            return c
    raise WorkshopError(f"There is no column \"{cid}\".")


def add_column(scene, x: float, y: float, **settings) -> str:
    """A single column standing at (x, y). Returns its id."""
    def edit(ws):
        if not (W._is_num(x) and W._is_num(y)):
            raise WorkshopError("A column needs a place: two numbers.")
        c = W.Column(ws.new_id("c"), float(x), float(y))
        _settings(c, "column", settings)
        ws.columns.append(c)
        return c.id
    return _change(scene, edit, extra=("columns",))


def set_column(scene, cid: str, **settings) -> None:
    def edit(ws):
        _settings(_column(ws, cid), "column", settings)
    _change(scene, edit, extra=("columns",))


def remove_column(scene, cid: str) -> None:
    def edit(ws):
        ws.columns.remove(_column(ws, cid))
    _change(scene, edit, extra=("columns",))


# -------------------------------------------------- task 0624a: mezzanines, their stairs, floor markings (no button)

def _mezz(ws, mid: str) -> dict:
    from ..core import workshop_mezz as MZ
    d = MZ.entry(ws, mid)
    if d is None:
        raise WorkshopError(f"There is no mezzanine \"{mid}\".")
    return d


def _fields(d: dict, keys: tuple, what: str, settings: dict) -> None:
    """Settings into a mezzanine's / stair's / marking's dict; an unknown one is refused in words."""
    for k, v in settings.items():
        if k not in keys:
            raise WorkshopError(f"A {what} has no setting \"{k}\".")
        d[k] = v


def _mezz_ok(d: dict) -> None:
    """A value the mezzanine reader would have to replace is refused (it never stores a wrong one)."""
    from ..core import workshop_mezz as MZ
    m = MZ.Mezz(d)
    if m.bad:
        raise WorkshopError(f"A mezzanine's {MZ._WORDS.get(m.bad[0], 'its setting').removeprefix('its ')} is not what it should be (a "
                            f"number in metres in its range, a stair at one of its edges: {', '.join(MZ.EDGES)}).")
    for st in d.get("stairs", []):
        for k in st:
            if k not in MZ.STAIR_KEYS:
                raise WorkshopError(f"A stair has no setting \"{k}\".")
        if st.get("run", "out") not in MZ.RUNS:
            raise WorkshopError(f"A stair runs {', '.join(MZ.RUNS)}, not \"{st.get('run')}\".")
        for k, choices in (("kind", MZ.STAIR_KINDS), ("side", MZ.SIDES)):                     # task 0820a
            if st.get(k, choices[0]) not in choices:
                raise WorkshopError(f"A stair's {k} is {', '.join(choices)}, not \"{st.get(k)}\".")
        for k in ("at", "width"):
            if k in st and not W._is_num(st[k]):
                raise WorkshopError(f"A stair's {k} is a number in metres.")
    if d.get("rails", "free") not in MZ.RAILS:
        raise WorkshopError(f"A mezzanine's rails are {', '.join(MZ.RAILS)}, not \"{d.get('rails')}\".")
    for k, choices, what in (("deck_kind", MZ.DECK_KINDS, "deck"), ("rail_kind", MZ.RAIL_KINDS, "railing"),
                             ("support", MZ.SUPPORTS, "support")):                            # task 0820a
        if d.get(k, choices[0]) not in choices:
            raise WorkshopError(f"A mezzanine's {what} is {', '.join(choices)}, not \"{d.get(k)}\".")


def add_mezzanine(scene, rid: str | None = None, side: str = "back", **settings) -> str:
    """A mezzanine with one stair – against the ``side`` wall of room ``rid`` (``workshop_mezz.along_wall``: 60 % of
    the room's length, the deck as high as the roof leaves room for), then ``settings`` (x, y, length, depth, turn,
    deck, stairs, rails, deck_material, steel_material) over it. Without a room: the first room. Returns its id."""
    from ..core import workshop_mezz as MZ

    def edit(ws):
        if not isinstance(ws.mezzanines, list):
            ws.mezzanines = []
        T = W._Topo(ws)
        if not T.shapes:
            raise WorkshopError("A mezzanine stands in a room: draw the walls of one first.")
        room = rid if rid is not None else T.shapes[0].r.id
        if room not in T.shape_of:
            raise WorkshopError(f"There is no room \"{room}\".")
        if side not in ("back", "front"):
            raise WorkshopError("A mezzanine is put against the room's back or front wall.")
        mid = MZ.new_id(ws)
        depth = settings.get("depth", 5.0)
        if not W._is_num(depth):
            raise WorkshopError("A mezzanine's depth is a number in metres.")
        d = MZ.along_wall(ws, room, side, float(depth), deck=None, mid=mid)
        _fields(d, MZ.KEYS, "mezzanine", settings)
        _mezz_ok(d)
        ws.mezzanines.append(d)
        return mid, {"mezzanine": mid}
    return _change(scene, edit)


def set_mezzanine(scene, mid: str, **settings) -> None:
    """Mezzanine settings (x, y, length, depth, turn, deck, stairs, rails, deck_material, steel_material)."""
    def edit(ws):
        d = _mezz(ws, mid)
        new = json.loads(json.dumps(d))
        from ..core import workshop_mezz as MZ
        _fields(new, MZ.KEYS, "mezzanine", settings)
        _mezz_ok(new)
        d.clear()
        d.update(new)
    _change(scene, edit, mezzanine=mid)


def remove_mezzanine(scene, mid: str) -> None:
    def edit(ws):
        ws.mezzanines.remove(_mezz(ws, mid))
    _change(scene, edit, mezzanine=mid)


def _stair(d: dict, k: int) -> dict:
    stairs = d.get("stairs", [])
    if not isinstance(k, int) or isinstance(k, bool) or not 0 <= k < len(stairs):
        raise WorkshopError(f"The mezzanine {d.get('id')} has no stair {k + 1 if isinstance(k, int) else k}.")
    return stairs[k]


def add_stair(scene, mid: str, edge: str = "front", at: float = 0.0, width: float = 1.0, run: str = "out") -> int:
    """One more stair down from mezzanine ``mid``: at its ``edge`` (front / right / back / left), its middle ``at``
    metres from the edge's middle, ``width`` wide, running out from the edge or along it to the left / right. Returns
    its number in the mezzanine's list (0 = the first)."""
    def edit(ws):
        from ..core import workshop_mezz as MZ
        d = _mezz(ws, mid)
        if edge not in MZ.EDGES:
            raise WorkshopError(f"A stair stands at one of the edges {', '.join(MZ.EDGES)}, not \"{edge}\".")
        new = json.loads(json.dumps(d))
        new.setdefault("stairs", []).append({"edge": edge, "at": at, "width": width, "run": run})
        _mezz_ok(new)
        d.clear()
        d.update(new)
        return len(new["stairs"]) - 1
    return _change(scene, edit, mezzanine=mid)


def set_stair(scene, mid: str, k: int, **settings) -> None:
    """Stair ``k`` of mezzanine ``mid``: edge, at, width, run."""
    def edit(ws):
        from ..core import workshop_mezz as MZ
        d = _mezz(ws, mid)
        new = json.loads(json.dumps(d))
        _fields(_stair(new, k), MZ.STAIR_KEYS, "stair", settings)
        if _stair(new, k).get("edge") not in MZ.EDGES:
            raise WorkshopError(f"A stair stands at one of the edges {', '.join(MZ.EDGES)}.")
        _mezz_ok(new)
        d.clear()
        d.update(new)
    _change(scene, edit, mezzanine=mid)


def remove_stair(scene, mid: str, k: int) -> None:
    def edit(ws):
        d = _mezz(ws, mid)
        d["stairs"].remove(_stair(d, k))
    _change(scene, edit, mezzanine=mid)


def _marking_ok(d: dict) -> None:
    from ..core import workshop_marks as MK
    if d.get("kind", "line") not in MK.KINDS:
        raise WorkshopError(f"A marking is a {', '.join(MK.KINDS)}, not \"{d.get('kind')}\".")
    if d.get("look", "") not in ("",) + MK.LOOKS:
        raise WorkshopError(f"A marking's look is one of {', '.join(MK.LOOKS)}.")
    for k in ("width", "line"):
        if k in d and not W._is_num(d[k]):
            raise WorkshopError(f"A marking's {k} is a number in metres.")
    m = MK.Mark(d)
    if m.bad:
        raise WorkshopError(f"A marking's {MK._WORDS[m.bad[0]].removeprefix('its ')} is not what it should be (a "
                            f"line {MK.LINE[0]:g}–{MK.LINE[1]:g} m wide, a walkway {MK.WIDTH[0]:g}–{MK.WIDTH[1]:g} m).")
    if not m.ok:
        raise WorkshopError("A marking needs its points: two or more on the floor (three for a zone or hatching), "
                            "each two numbers.")


def _walks(ws) -> list:
    from ..core import floor_wear as FW
    return FW._walkways(ws) if ws is not None else []


def _marked(scene, was_walks: list) -> None:
    """A walkway added, changed or removed: the floor's wear map again (its people lanes, 0621's floor wear)."""
    if _walks(get(scene)) == was_walks:
        return
    from . import maker_looks_floors as LF
    if LF.after in AFTER:
        LF.walkways(scene, get(scene))


def add_marking(scene, kind: str, points, **settings) -> str:
    """A floor marking: a ``line``, a ``walkway`` (two lines ``width`` apart), a ``zone`` (a closed outline) or a
    ``hatch`` (a closed area with stripes) through ``points`` ([[x, y], …] on the floor); settings closed, width,
    line, look. Returns its id ("mk1" …)."""
    from ..core import workshop_marks as MK
    was = _walks(get(scene))

    def edit(ws):
        if not isinstance(ws.markings, list):
            ws.markings = []
        d = {"id": MK.new_id(ws), "kind": kind,
             "points": [list(p) for p in points] if isinstance(points, (list, tuple)) else points}
        _fields(d, MK.KEYS, "marking", settings)
        _marking_ok(d)
        ws.markings.append(d)
        return d["id"], {"marking": d["id"]}
    out = _change(scene, edit)
    _marked(scene, was)
    return out


def _marking(ws, kid: str) -> dict:
    from ..core import workshop_marks as MK
    d = MK.entry(ws, kid)
    if d is None:
        raise WorkshopError(f"There is no marking \"{kid}\".")
    return d


def set_marking(scene, kid: str, **settings) -> None:
    """Marking settings: kind, points, closed, width, line, look."""
    from ..core import workshop_marks as MK
    was = _walks(get(scene))

    def edit(ws):
        d = _marking(ws, kid)
        new = json.loads(json.dumps(d))
        if "points" in settings and isinstance(settings["points"], (list, tuple)):
            settings["points"] = [list(p) for p in settings["points"]]
        _fields(new, MK.KEYS, "marking", settings)
        _marking_ok(new)
        d.clear()
        d.update(new)
    _change(scene, edit, marking=kid)
    _marked(scene, was)


def remove_marking(scene, kid: str) -> None:
    was = _walks(get(scene))

    def edit(ws):
        ws.markings.remove(_marking(ws, kid))
    _change(scene, edit, marking=kid)
    _marked(scene, was)


def remove_wall(scene, wid: str) -> None:
    """A wall and its openings (rooms it closed are gone; corners left without a wall too)."""
    def edit(ws):
        w = ws.wall(wid)
        a, b = w.a, w.b
        ws.remove_wall(wid)
        left = [k for k in (a, b) if k in ws.nodes]
        return None, {"node": left[0]} if left else {}
    _change(scene, edit)


def remove_corner(scene, nid: str) -> None:
    """A corner and every wall at it."""
    def edit(ws):
        ends = {k for w in ws.walls if nid in (w.a, w.b) for k in (w.a, w.b)} - {nid}
        ws.remove_node(nid)
        left = sorted(k for k in ends if k in ws.nodes)
        return None, {"node": left[0]} if left else {}
    _change(scene, edit)


def apply_chain(scene, chain) -> list:
    """A finished Draw walls chain (``core/workshop_draw.Chain`` made on ``copy(scene)``) stored and built. Returns
    the new wall ids. The chain's workshop must be a copy: the stored one is never changed in place."""
    ws = chain.ws
    if ws is get(scene):
        raise WorkshopError("The chain was drawn on the stored workshop itself, not on a copy.")
    before = get(scene)
    det = detail(scene)
    was_names = set(W.part_names(before, detail=det)) if before is not None else set()
    was = W.topology(before) if before is not None else None
    made, touched = chain.finish()
    from . import ui_maker_mezz                        # task 0624b: a new room starts with its roof steel (Q2)
    ui_maker_mezz.new_steel(ws, [r.id for r in before.rooms] if before is not None else ())
    level = _settle(scene, before, ws)                 # task 0834c: a hall drawn round the machine
    if before is None:
        put(scene, ws)
        build(scene)
        _plan_follows(scene)
        return made
    names = set()
    for nid in touched:
        if nid in ws.nodes:
            names |= W.changes(ws, node=nid, detail=det, was=was)
    for rid in level:
        names |= W.changes(ws, detail=det, was=was, level=rid)
    rebuild(scene, ws, names, was_names)
    _plan_follows(scene)
    return made


def new_from(scene, ws: W.Workshop, before: W.Workshop | None = None) -> dict:
    """A whole new workshop (Simple page, walls from a layer, a preset, a saved one): stored, then built whole.
    ``before``: the workshop it was added to, whose floors stay."""
    was = _claims(get(scene))
    _settle(scene, before, ws)                            # task 0834c: its floor under the machine
    put(scene, ws)
    built = build(scene, was_claims=was)
    _plan_follows(scene)
    return built


def set_detail(scene, value: str) -> None:
    """Shell or Full: stored, and the workshop built again (parts appear / go)."""
    if value not in DETAIL:
        raise WorkshopError(f"The detail is \"SHELL\" or \"FULL\", not \"{value}\".")
    if locked(scene):                                 # task 0700: the page's field under the Client view's lock
        return
    st = state(scene)
    if st.get("detail") == list(DETAIL).index(value) and value == st.detail:
        return
    st["detail"] = list(DETAIL).index(value)
    if has_workshop(scene):
        build(scene)


def from_layer(scene, layer, replace: bool = True, eaves: float = 6.0, roof: str = "pitched",
               steel: bool = False) -> str:
    """Walls (with the gaps in them as openings) from a layer of the floor plan (``maker_plan.floor_lines``):
    ``replace`` = they become the workshop, else they are added to it (corners within 5 cm are joined). ``steel``
    (task 0624b, the page's button): the rooms of a new workshop start with their roof steel (Q2). Returns the
    line the page shows."""
    from ..core import workshop_trace as T
    from . import maker_plan
    traced = T.walls_from_layer(maker_plan.floor_lines(scene), layer=layer)
    if not traced.walls:
        return traced.words()
    tw = traced.to_workshop(eaves=eaves, roof=roof, name="Workshop")
    if replace or not has_workshop(scene):
        if steel:
            from . import ui_maker_mezz
            ui_maker_mezz.new_steel(tw)
        new_from(scene, tw)
        return traced.words()

    def edit(ws):
        _merge(ws, tw)
    _change(scene, edit, extra=W.part_names(get(scene), detail=detail(scene)))
    return traced.words()


def _merge(ws: W.Workshop, tw: W.Workshop) -> None:
    """Add ``tw``'s walls and openings to ``ws`` (a wall that is already there is left as it is; a room they close
    takes the settings of the room nearest to it, as ``sync_rooms`` gives every new room)."""
    to = {k: ws.node_at(x, y, reach=0.05) for k, (x, y) in tw.nodes.items()}
    walls = {}
    for w in tw.walls:
        a, b = to[w.a], to[w.b]
        if a == b:
            continue
        have = ws.wall_between(a, b)
        if have is not None:
            continue
        walls[w.id] = ws.add_wall(a, b, w.thickness, sync=False).id
    ws.sync_rooms()
    for o in tw.openings:
        if o.wall in walls:
            ws.add_opening(walls[o.wall], o.at, o.kind, width=o.width, height=o.height, sill=o.sill)


def picked_kind(found, kind: str) -> str:
    """Task 0700 (0665 row 18): the doors a layer gave take the Kind picked on the page – a roller door, a sectional
    door, a gate – where their width suits it (``core/workshop.OPENINGS[kind].widths``); the others keep the kind
    their width gives (a personnel door or double door picked: the width decides, as before). Returns words for what was
    not taken as picked ('' = all, or the page's Kind is a window – a door layer gives doors)."""
    if kind not in W.OPENINGS or not found.found or kind in ("door", "double"):
        return ""                                     # a personnel or double door: the width decides, as before
    spec = W.OPENINGS[kind]
    if kind == "window":
        return "A door layer gives doors: the picked Window was not used."
    lo, hi = spec.widths
    rows, off = [], 0
    for wid, at, width, k in found.found:
        if lo - W.EPS <= width <= hi + W.EPS:
            k = kind
        elif k != kind:
            off += 1
        rows.append((wid, at, width, k))
    found.found = rows
    if not off:
        return ""
    from ..core import words
    return (f"{words.plural(off, 'door')} not {spec.words.lower()}s by their width (a {spec.words.lower()} is "
            f"{_show(lo, 'size')}–{_show(hi, 'size')} wide).")


def doors_from_layer(scene, layer, kind: str | None = None) -> str:
    """Openings from a door layer of the plan (owner's Q6): a door line along a wall or across it (an open leaf) →
    an opening of its length, of the Kind picked on the page (``kind``; None = the page's) where its width suits it
    (task 0700). Returns the line the page shows."""
    from ..core import workshop_draw as D
    from . import maker_plan
    if get(scene) is None:
        copy(scene)                                    # raises: no workshop yet
    found = D.doors_from_layer(get(scene), maker_plan.floor_lines(scene), layer=layer)
    if kind is None:
        kind = state(scene).opening_kind.lower()
    note = picked_kind(found, kind)
    if found.found:
        ws = copy(scene)
        det = detail(scene)
        was_names = set(W.part_names(ws, detail=det))
        made = found.apply(ws)
        names = set()
        for oid in made:
            names |= W.changes(ws, opening=oid, detail=det)
        if made:
            rebuild(scene, ws, names, was_names)
    text = found.words()
    return f"{text} {note}" if note and found.found else text


# ------------------------------------------------------------------------------------------------ Place the machine

NOT_MACHINE = ["fr_ws_doors", "fr_wcrane"]   # 0622a: the workshop's own app-made models (doors, cranes) are no machine


def machine_roots(scene) -> list:
    from . import panel_cache
    return [r for r in panel_cache.model_roots(scene) if not any(t in r for t in NOT_MACHINE)]


def _model_root_of(ob, roots: set):
    """The model root ``ob`` hangs below (itself when it is one), or None."""
    seen = 0
    while ob is not None and seen < 64:
        if ob in roots:
            return ob
        ob, seen = ob.parent, seen + 1
    return None


PLACE_QUICK = 300                   # a page draw looks at no more selected objects than this (the words only)


def place_targets(scene, selected=None, quick: bool = False) -> tuple:
    """Task 0700 (0664 row 23): what Place the machine moves – ``(objects, words)``. A part or sub-assembly of a model
    selected in the main window: only that (the top ones of the selection; a free move, which Build keeps – 0093);
    else every model's root together (owner's Q4). Never a workshop object, a door or a crane."""
    roots = machine_roots(scene)
    if not roots:
        return [], "No model in the project yet"
    if selected is None:
        try:
            selected = list(bpy.context.selected_objects)
        except AttributeError:
            selected = []
    rootset = set(roots)
    if quick and len(selected) > PLACE_QUICK:          # a redraw never walks a big selection (the click does)
        return [], f"Places the {len(selected)} selected objects"
    picked = [o for o in selected if _model_root_of(o, rootset) is not None]
    if picked and not any(o in rootset for o in picked):
        chosen = set(picked)
        top = []
        for o in picked:
            p, up = o.parent, 0
            while p is not None and up < 64 and p not in chosen:
                p, up = p.parent, up + 1
            if p is None or p not in chosen:
                top.append(o)
        name = top[0].name if len(top) == 1 else ""
        return top, (f"Places the selected \"{name}\"" if name else f"Places the {len(top)} selected parts")
    if len(roots) > 1:
        return roots, f"Places every model together ({len(roots)}) – select a part in the main window to place only it"
    return roots, "Places the whole model – select a part or sub-assembly in the main window to place only it"


def place_machine(scene, x: float, y: float, turn_deg: float | None = None) -> int:
    """Moves the models' roots only (0468: their parts are never touched); several models move together, keeping
    their places to each other (owner's Q4), their middle to (x, y), turned ``turn_deg`` more about it. A root is
    never a free move, so a Build keeps the place. Task 0834c: the way 2 Structure > Place does it
    (``machine_floor.carry``: hoses, cables and drums follow, a built animation is taken off). Returns how many roots
    moved."""
    from mathutils import Matrix, Vector
    roots = machine_roots(scene)
    if not roots:
        return 0
    c = Vector((0.0, 0.0, 0.0))
    for r in roots:
        c += r.matrix_world.translation
    c /= len(roots)
    turn = Matrix.Identity(4)
    if turn_deg:
        turn = Matrix.Rotation(math.radians(turn_deg), 4, "Z")
    to = Matrix.Translation(Vector((x, y, c.z))) @ turn @ Matrix.Translation(-c)
    from . import machine_floor
    machine_floor.carry(scene, roots, to)
    return len(roots)


# ------------------------------------------------------------------------------- the picked item (the page's fields)

PICK_KINDS = ("corner", "wall", "room", "opening", "column")


def picked(scene) -> tuple:
    """(kind, id, the item or None) of ``maker.pick`` ("room r1", "wall w2" …) in the stored workshop."""
    kind, _, ident = state(scene).pick.partition(" ")
    ws = get(scene)
    if ws is None or kind not in PICK_KINDS:
        return kind, ident, None
    try:
        if kind == "corner":
            return kind, ident, ws.nodes.get(ident)
        if kind == "column":
            return kind, ident, _column(ws, ident)
        return kind, ident, getattr(ws, kind)(ident)
    except W.WorkshopError:
        return kind, ident, None


def by_size(scene, kind: str, item, key: str) -> float:
    """What an optional setting left to the size table (None) is shown as: the size table's value where it has one,
    else 0 (the page shows such a field greyed)."""
    ws = get(scene)
    try:
        if kind == "room":
            sz = W.sizes(float(item.eaves))
            return float({"parapet": sz.parapet, "overhang": sz.overhang, "column_bay": sz.bay,
                          "column_across": sz.bay, "lamp_spacing": sz.lamp_spacing, "lamp_drop": sz.lamp_drop,
                          "light_width": 0.0}.get(key, 0.0))
        if kind == "wall":
            h = float(heights(scene).get(item.id, W.FREE_WALL))
            return h if key == "height" else float(W.sizes(h).plinth)
        if kind == "column" and key == "height" and ws is not None:
            return 0.0
    except (TypeError, ValueError, AttributeError):
        pass
    return 0.0


def heights(scene) -> dict:
    """``core/workshop.wall_heights`` of the stored settings, kept per text."""
    ws = get(scene)
    if ws is None:
        return {}
    kept = _CACHE.get("heights")
    if kept is None or kept[0] != _CACHE["text"]:
        try:
            kept = (_CACHE["text"], W.wall_heights(ws))
        except Exception:  # noqa: BLE001
            kept = (_CACHE["text"], {})
        _CACHE["heights"] = kept
    return kept[1]


def locked(scene) -> bool:
    """Task 0700 (review 0666 A 10): the Client view's lock is on for this project – the page's fields are get / set
    properties, not operators (the lock's ``poll`` never sees them), so they ask this and change nothing."""
    from . import lock
    if not lock.ON[0]:
        return False
    try:
        from . import workspaces
        return workspaces.locked(scene)
    except Exception:  # noqa: BLE001 - when unsure, locked
        return True


def set_picked(scene, **settings) -> None:
    """Change the picked item's settings (the page's get / set fields call this). Nothing under the Client view's
    lock (task 0700)."""
    if locked(scene):
        return
    kind, ident, item = picked(scene)
    if item is None:
        return
    if kind == "room":
        set_room(scene, ident, **settings)
    elif kind == "wall":
        set_wall(scene, ident, **settings)
    elif kind == "opening":
        set_opening(scene, ident, **settings)
    elif kind == "column":
        set_column(scene, ident, **settings)
    elif kind == "corner":
        x, y = item
        move_corner(scene, ident, settings.get("x", x), settings.get("y", y))


def remove_picked(scene) -> str:
    """Remove the picked wall / corner / opening / column. Returns what was removed in words ("" = nothing)."""
    kind, ident, item = picked(scene)
    if item is None:
        return ""
    if kind == "room":
        return ""
    {"wall": remove_wall, "corner": remove_corner, "opening": remove_opening, "column": remove_column}[kind](
        scene, ident)
    state(scene).pick = ""
    return {"wall": "The wall", "corner": "The corner and its walls", "opening": "The opening",
            "column": "The column"}[kind] + " removed."


# ------------------------------------------------------------------------- the walls follow the plan (task 0620b)

def follow_plan(scene, was, now) -> bool:
    """The plan under the walls was moved, turned or scaled (``maker_plan.MOVED``: Move, Turn, Set the scale): the
    workshop goes with it – every corner and single column where the plan point under it went, openings keeping their
    share of their walls (DESIGN R4: the walls were drawn on the plan). Part of the plan's own undo step. False when
    there is no workshop to move (or its settings cannot be read)."""
    from ..core import workshop_draw as D
    if get(scene) is None:
        return False
    ws = copy(scene)
    det = detail(scene)
    was_names = set(W.part_names(ws, detail=det))
    D.move_with(ws, lambda x, y: now.to_floor(*was.from_floor(x, y)))
    rebuild(scene, ws, set(W.part_names(ws, detail=det)), was_names)
    return True


# ------------------------------------------------------------------------------------------------- the travel check

def travel_item(scene):
    """The workshop as an item of the travel check (owner's Q1): listed with every copy or page, kept (an info line –
    it is a building, not the company's drawing; the plan under it is listed on its own)."""
    from ..core import travel_check as core
    if not has_workshop(scene):
        return None
    ws = get(scene)
    name = ws.name if ws is not None and getattr(ws, "name", "") else "Workshop"
    try:                                              # task 0625a: a company's / department's saved workshop says so
        from . import maker_presets
        src = maker_presets.source_of(scene) or {}
    except Exception:  # noqa: BLE001 - the check lists the workshop whatever its source
        src = {}
    level = src.get("level")
    if level in ("company", "department"):
        name = f"{name} (your {level}'s saved workshop{' ' + src['file'] if src.get('file') else ''})"
    return core.Item(name=name, kind="workshop", source="own",
                     ref=("collections", COLLECTION, ""))


# ------------------------------------------------------------------------------------------- the tour and the PC check

TEST_EAVES = 7.0                    # m: the tour's / PC check's hall (task 0620e, DESIGN §8)
TEST_DOOR = 3.2                     # m: its roller door's height, so its roll stays under the crane's runway (0834a)


def _inside(pt, poly) -> bool:
    x, y = pt
    inside = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i][:2], poly[i - 1][:2]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def room_middle(scene) -> tuple:
    """The middle of the workshop's biggest room (its outline's box) – where Place the machine puts the test mill."""
    rooms = W.layout(get(scene))
    big = max(rooms, key=lambda r: r.area)
    xs = [p[0] for p in big.outline]
    ys = [p[1] for p in big.outline]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)


def set_up_test(scene, folder: str) -> dict:
    """The tour stop's and the PC check's workshop (task 0620e): the made-up DXF hall of 0619 under the model, its
    walls from the layer A-WALL (pitched roof, eaves 7 m), the roller door from A-DOOR, Detail Full with high-bay lamps, the
    model placed in the room's middle – as a user does it on the More page. Returns the times in s."""
    import time
    from . import maker_plan
    _feet_on_floor(scene)                    # first: the hall's floor is made at the machine's feet (task 0834c)
    if not maker_plan.has_plan(scene):
        maker_plan.set_up_test(scene, folder, "DXF")
    st = state(scene)
    st["detail"] = list(DETAIL).index("FULL")
    t0 = time.perf_counter()
    walls = from_layer(scene, "A-WALL", eaves=TEST_EAVES, roof="pitched")
    t_walls = time.perf_counter() - t0
    t0 = time.perf_counter()
    doors = doors_from_layer(scene, "A-DOOR")
    for o in get(scene).openings:
        set_opening(scene, o.id, height=TEST_DOOR)
    t_doors = time.perf_counter() - t0
    t0 = time.perf_counter()
    set_room(scene, get(scene).rooms[0].id, lamps="highbay")
    t_room = time.perf_counter() - t0
    x, y = room_middle(scene)
    place_machine(scene, x, y)
    bpy.context.view_layer.update()
    return {"walls": t_walls, "doors": t_doors, "room": t_room, "said": f"{walls} {doors}"}


def _feet_on_floor(scene) -> None:
    """The test mill's origin lies 0.9 m above its feet: its roots go up until the lowest part stands at z = 0, where
    the example's hall and its pictures have their floor (task 0623d)."""
    from . import maker_cranes
    box = maker_cranes._machine_box(scene)
    if box is None:
        return
    for r in machine_roots(scene):
        m = r.matrix_world.copy()
        m.translation.z -= float(box[0][2])
        r.matrix_world = m
    bpy.context.view_layer.update()


def check_test(scene) -> str:
    """What the tour stop and the PC check check: 1 room 40.0 x 22.0 m on the walls' centre lines, 4 walls, 1 roller
    door, the model's root inside the room, no stopping problem, lamps, the parts in the scene – and none of them a
    model part (the clash check never sees the workshop, owner's Q5)."""
    from . import build, clash
    ws = get(scene)
    _need(ws is not None, error(scene) or "there is no workshop in the project")
    rooms = W.layout(ws)
    _need(len(rooms) == 1, f"the workshop has {len(rooms)} rooms, the hall is one")
    xs = [p[0] for p in rooms[0].outline]
    ys = [p[1] for p in rooms[0].outline]
    sx, sy = max(xs) - min(xs), max(ys) - min(ys)
    _need(abs(sx - 40.0) < 0.05 and abs(sy - 22.0) < 0.05, f"the room is {sx:.2f} x {sy:.2f} m, not 40.00 x 22.00 m")
    _need(len(ws.walls) == 4, f"the workshop has {len(ws.walls)} walls, the hall has 4")
    _need(len(ws.openings) == 1 and ws.openings[0].kind == "roller",
          f"the workshop has {len(ws.openings)} openings, the A-DOOR layer has one roller door")
    stops = [p for p in checked(scene) if p.stops]
    _need(not stops, "the workshop has a problem: " + (stops[0].sentence(_show) if stops else ""))
    roots = machine_roots(scene)
    _need(roots, "there is no model to place")
    for r in roots:
        t = r.matrix_world.translation
        _need(_inside((t.x, t.y), rooms[0].outline), f"the model {r.name} stands outside the room")
    obs = objects(scene)
    _need(len(obs) >= 6, f"only {len(obs)} parts of the workshop are in the scene")
    lamp = lamp_object(scene)
    n_lamps = len(lamp.data.vertices) if lamp is not None and lamp.data is not None else 0
    _need(n_lamps > 0, "the hall has no lamps (Detail Full)")
    model = {o.name for o in build.iter_parts(scene)} | {o.name for o in clash.objects(scene)}
    mixed = [o.name for o in obs.values() if o.name in model or o.get(build.PROP_NAME) is not None]
    _need(not mixed, f"the clash check would see the workshop: {', '.join(mixed[:3])}")
    return (f"1 room {sx:.1f} x {sy:.1f} m, {len(ws.walls)} walls, 1 roller door, {len(obs)} parts, "
            f"{n_lamps} lamps; the model in the room")


def test_cameras(scene) -> tuple:
    """Two cameras for the tour and the PC check: "outside" from high on the door's side (the whole hall), "inside"
    at eye height a few metres from the model, looking at it. Returns (outside, inside); the scene's camera is left as it was."""
    import numpy as np
    from mathutils import Vector
    from . import cameras
    keep = scene.camera
    ws = get(scene)
    room = W.layout(ws)[0]
    xs = [p[0] for p in room.outline]
    ys = [p[1] for p in room.outline]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    z0 = W.room_level(ws, room.room.id)                                        # task 0834c: over the hall's own floor
    top = z0 + TEST_EAVES + (y1 - y0) / 2 * math.tan(math.radians(15.0)) + 0.5
    pts = np.array([(x, y, z) for x in (x0 - 0.5, x1 + 0.5) for y in (y0 - 0.5, y1 + 0.5) for z in (z0, top)])
    out = cameras.add_camera(scene, "ISO", 50.0, "Workshop outside", points=pts)
    inside = cameras.add_camera(scene, "ISO", 24.0, "Workshop inside")
    mx, my = room_middle(scene)
    eye = Vector((x0 + (mx - x0) * 0.6, y0 + (my - y0) * 0.35, z0 + 1.7))
    aim = Vector((mx, my, z0 + 1.0))
    m = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = eye
    inside.rotation_mode = "XYZ"
    inside.matrix_world = m
    scene.camera = keep
    return out, inside


W4_PITCH = {"pitched": 6.0, "mono": 10.0, "sawtooth": 25.0, "flat": 6.0}     # 6°: set_up_test's own pitched roof


def set_up_w4(scene, roof: str = "pitched", steel: str = "none", mezzanine: bool = False,
              markings: bool = False) -> None:
    """The tour stops' and the PC check's W4 hall (task 0624d), on ``set_up_test``'s workshop: the room's ``roof`` and
    roof ``steel``; with ``mezzanine`` one along the back wall with its stair (Add along a wall); with ``markings`` a
    walkway from the roller door towards the mill, a zone round the mill and a hatched area inside the door. Each
    change only when it is not so yet, so it can be asked again at every Go."""
    ws = get(scene)
    _need(ws is not None, "there is no workshop in the project")
    room = ws.rooms[0]
    if (room.roof, room.steel, room.pitch) != (roof, steel, W4_PITCH[roof]):
        set_room(scene, room.id, roof=roof, pitch=W4_PITCH[roof], steel=steel)
    have = [d["id"] for d in (get(scene).mezzanines or [])]
    if mezzanine and not have:
        add_mezzanine(scene, room.id, "back")
    elif not mezzanine:
        for mid in have:
            remove_mezzanine(scene, mid)
    have = [d["id"] for d in (get(scene).markings or [])]
    if markings and not have:
        for kind, pts, more in _w4_marks(scene):
            add_marking(scene, kind, pts, **more)
    elif not markings:
        for kid in have:
            remove_marking(scene, kid)


def _w4_marks(scene) -> list:
    """(kind, points, settings) of set_up_w4's markings, by the hall's roller door and the mill's place."""
    ws = get(scene)
    outline = W.layout(ws)[0].outline
    xs = [p[0] for p in outline]
    y0 = min(p[1] for p in outline) + 0.3           # the front wall's inside face
    mx, my = room_middle(scene)
    door = next(o for o in ws.openings if o.kind == "roller")
    wall = next(w for w in ws.walls if w.id == door.wall)
    (ax, ay), (bx, by) = ws.nodes[wall.a], ws.nodes[wall.b]
    t = door.at / math.hypot(bx - ax, by - ay)
    dx = min(max(ax + (bx - ax) * t, min(xs) + 3.0), max(xs) - 3.0)
    zx0, zx1, zy0, zy1 = mx - 3.2, mx + 3.2, my - 3.0, my + 3.0
    lane = zy0 - 1.2
    return [("walkway", [[dx + 3.6, y0 + 0.2], [dx + 3.6, lane], [mx, lane]], {"width": 1.2}),
            ("zone", [[zx0, zy0], [zx1, zy0], [zx1, zy1], [zx0, zy1]], {"line": 0.12}),
            ("hatch", [[dx - 2.6, y0 + 0.1], [dx + 2.6, y0 + 0.1], [dx + 2.6, y0 + 1.6],
                       [dx - 2.6, y0 + 1.6]], {})]


W4_VIEWS = {"out": 30.0, "out_back": 30.0, "in": 17.0, "mezzanine": 22.0, "markings": 20.0}      # lens (mm) of w4_camera


def w4_camera(scene, view: str, name: str = ""):
    """A camera for the W4 hall (``set_up_w4``): "out" from high on the door's side, "out_back" from high behind it
    (where a saw-tooth's glass faces), "in" from a corner looking up
    into the roof, "mezzanine" at it from the floor, "markings" down onto the floor. The scene's camera is left as it
    was."""
    from mathutils import Vector
    from . import cameras
    keep = scene.camera
    outline = W.layout(get(scene))[0].outline
    x0, x1 = min(p[0] for p in outline), max(p[0] for p in outline)
    y0, y1 = min(p[1] for p in outline), max(p[1] for p in outline)
    mx, my = room_middle(scene)
    eye, aim = {"out": ((x0 - 14.0, y0 - 19.0, 13.0), (mx - 4.0, my - 2.0, 3.0)),
                "out_back": ((x0 - 14.0, y1 + 19.0, 13.0), (mx - 4.0, my + 2.0, 3.0)),
                "in": ((x0 + 2.0, y0 + 2.0, 1.7), (x0 + 18.0, my + 3.0, 4.6)),
                "mezzanine": ((mx - 13.0, y0 + 3.0, 2.6), (mx - 3.0, y1 - 3.0, 2.2)),
                "markings": ((x0 + 3.0, y0 + 1.5, 5.5), (mx, my - 3.0, 0.0))}[view]
    cam = cameras.add_camera(scene, "ISO", W4_VIEWS[view], name or f"Workshop {view}")
    m = (Vector(aim) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = Vector(eye)
    cam.rotation_mode = "XYZ"
    cam.matrix_world = m
    scene.camera = keep
    return cam


def check_w4(scene, roof: str = "pitched", steel: str = "none", mezzanine: bool = False,
             markings: bool = False) -> str:
    """What the W4 tour stops and PC check lines check after ``set_up_w4`` with the same arguments: the room's roof and
    steel, the parts that show them, the mezzanine with its stair, the three markings, no stopping problem."""
    ws = get(scene)
    _need(ws is not None, error(scene) or "there is no workshop in the project")
    room = ws.rooms[0]
    _need((room.roof, room.steel) == (roof, steel),
          f"the room has a {room.roof} roof with {room.steel} steel, not {roof} with {steel}")
    stops = [p for p in checked(scene) if p.stops]
    _need(not stops, "the workshop has a problem: " + (stops[0].sentence(_show) if stops else ""))
    kinds = {k for part in W.parts(ws, detail=detail(scene)).values() for k in part.K}
    said = [f"{roof} roof at {room.pitch:g}°"]
    if roof == "sawtooth":
        _need("roof_light" in kinds, "the saw-tooth roof has no glazed faces")
    if steel != "none":
        _need("steel" in kinds, "the roof has no steel under it")
        said.append(steel)
    n = len(ws.mezzanines or [])
    _need(n == int(mezzanine), f"{n} mezzanines, not {int(mezzanine)}")
    if mezzanine:
        d = ws.mezzanines[0]
        _need({"deck", "tread", "handrail"} <= kinds, "the mezzanine has no deck, stair treads or rails")
        _need(len(d["stairs"]) == 1, f"the mezzanine has {len(d['stairs'])} stairs, not 1")
        said.append(f"a mezzanine {d['length']:.1f} x {d['depth']:.1f} m at {d['deck']:.2f} m with a stair")
    n = len(ws.markings or [])
    _need(n == (3 if markings else 0), f"{n} floor markings, not {3 if markings else 0}")
    if markings:
        _need("marking" in kinds, "the floor markings are not drawn")
        said.append("a walkway, a zone and a hatched area")
    obs = objects(scene)
    _need(len(obs) >= 6, f"only {len(obs)} parts of the workshop are in the scene")
    return ", ".join(said)


def _need(ok: bool, why: str) -> None:
    if not ok:
        raise RuntimeError(why)
