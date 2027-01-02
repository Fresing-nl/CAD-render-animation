"""Waterfalls, weirs and rapids on the terrain's rivers (task 0850a). The numbers live in ``core/falls.py``, the node trees
and materials in ``maker_falls_look.py``; this file puts them in the scene. For 0850b (the buttons):
``tasks/0850/FALLS-API.md``.

**What is saved:** only the choices (``core/falls.Choice``: which place, which kind, how much water …) as one text on the
collection "FR falls" (``DATA``), a child of the terrain's collection. The meshes are worked out again from them: emptied
in ``save_pre``, written back after the save and after an open.

**Where a fall can stand** is the river's own list (``core/water.Fall``): ``places``. A river without a choice looks as it
always did.

**When it is drawn.** ``maker_water.refresh`` calls two hooks: ``cuts`` (``maker_water.CUTS``) says which pieces of the
river's mesh a fall draws itself, ``draw`` (``maker_water.AFTER_REFRESH``) writes the falls that changed. So a fall
follows its river, its level and the ground – at a stroke's end, inside the stroke's undo step. A fall is worked out again
only when what it is made from changed (``_key``); meshes are rewritten in place (CLAUDE.md 8, task 0682), and a read
after an open or an undo (``new`` False) makes no datablock.

**A fall whose place is gone** (its level dragged up until nothing drops) keeps its choice and has no objects; it comes
back with the drop. A choice of a removed river goes with the river.

Objects: "FR fall 1 rock / concrete / steel / water / drops / mist" (tag ``TAG`` = "fall 1/rock"), at the origin in world
coordinates (the river's material reads its waves there), unselectable, without ``fr_kind`` / ``fr_env`` – so no part walk
meets them, as the water."""

from __future__ import annotations

import dataclasses
import hashlib
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import falls as F
from ..core import water as W
from . import maker_falls_look as look
from . import maker_terrain as MT
from . import maker_water as MW

COLL = "FR falls"
COLL_TAG = "fr_falls"            # on the falls' collection (a child of the terrain's)
DATA = "fr_fall_choices"         # on it: the user's choices (``core/falls.to_text``) – all that is saved
TAG = "fr_fall"                  # on each object: "<choice id>/<part>"
KEY = "fr_fall_key"              # on each object: what its mesh was made from
MOD = "FR falls"
SOLID = ("rock", "concrete", "steel")
PLAYED = ("drops", "mist")

TIMES: dict = {}                 # the last times (s) – tests and measurements
STATS = {"built": 0, "written": 0}
_MADE: dict = {}                 # key -> (solids, water, points, the river's holes, numbers, tail): the last falls worked out
_PLAN: dict = {}                 # terrain collection pointer -> (what it was worked out from, [Place])
_KEEP = 16


@dataclasses.dataclass
class Place:
    """One place on a river where the water drops: ``fall`` = the river's own numbers, ``choice`` = what stands there
    (None = nothing), ``proposed`` = the kind the app proposes, ``words`` = what to say about it, in plain words."""
    fall: object
    choice: F.Choice | None
    proposed: str
    words: list


# ---------------------------------------------------------------------------------------------------- finding things

def collection(scene, make: bool = False):
    tc = MT.collection(scene)
    if tc is None:
        return None
    for c in tc.children:
        if c.get(COLL_TAG):
            return c
    if not make:
        return None
    c = bpy.data.collections.new(COLL)
    c[COLL_TAG] = True
    tc.children.link(c)
    return c


def is_fall(ob) -> bool:
    return ob is not None and ob.get(TAG) is not None


def objects(scene) -> dict:
    """{(choice id, part): object}."""
    c = collection(scene)
    return {tuple(str(ob[TAG]).rsplit("/", 1)): ob for ob in c.objects if ob.get(TAG) is not None} if c is not None else {}


def choices(scene) -> list:
    """Every choice of the scene (``core/falls.Choice``), also those whose place is gone for now."""
    c = collection(scene)
    return F.from_text(c.get(DATA)) if c is not None else []


def places(scene) -> list:
    """Every place where a river of the scene drops, in the rivers' order, with what stands there."""
    w = MW.water(scene)
    if w is None:
        return []
    cs = choices(scene)
    at = {id(f): cs[i] for i, f in F.match(cs, w.falls, _ends(cs, MT.current(scene))).items()}
    return [Place(f, at.get(id(f)), F.propose(f), F.words(at.get(id(f)) or F.Choice(f.river, F.propose(f)), f)) for f in w.falls]


def _ends(cs, t) -> dict:
    """The first and last point of each river that has a choice (``core/falls.match``)."""
    rivers = {c.river: t.stamp(c.river) for c in cs}
    return {k: (tuple(r.points[0][:2]), tuple(r.points[-1][:2])) for k, r in rivers.items() if hasattr(r, "levels")}


# ---------------------------------------------------------------------------------------------------- changes

def _put(scene, cs) -> None:
    c = collection(scene, make=bool(cs))
    if c is None:
        return
    text = F.to_text(cs)
    if c.get(DATA) != text:
        c[DATA] = text


def _changed(scene, cs) -> None:
    _put(scene, cs)
    MW.refresh(scene)


def add(scene, fall, kind: str | None = None, **settings) -> F.Choice:
    """A waterfall / weir / rapid at ``fall`` (one of ``places``' falls), the proposed kind when none is given; what
    stood there before is replaced. The caller pushes the undo step after it."""
    w = MW.water(scene)
    if w is None:
        raise F.FallError("Make the ground and a river first")
    here = next((f for f in w.falls if f.river == fall.river and abs(f.s - fall.s) < 0.01), None)
    if here is None:
        raise F.FallError("The river has no drop there any more")
    cs = choices(scene)
    t = MT.current(scene)
    at = F.match(cs, w.falls, _ends(cs, t))
    cs = [c for i, c in enumerate(cs) if at.get(i) is not here]
    c = F.Choice(river=fall.river, kind=kind or F.propose(here), id=F.new_id(cs))
    c = F.place(dataclasses.replace(c, **settings).check(), w.falls, here, _ends([c], t))
    _changed(scene, cs + [c])
    return c


def change(scene, cid: str, **settings) -> F.Choice:
    """A choice's settings changed (``kind``, ``water``, ``detail``, ``stones``, ``mist``, ``gate``, ``seed``)."""
    cs = choices(scene)
    i = next((i for i, c in enumerate(cs) if c.id == cid), None)
    if i is None:
        raise F.FallError("That fall is not there any more")
    cs[i] = dataclasses.replace(cs[i], **settings).check()
    _changed(scene, cs)
    return cs[i]


def shuffle(scene, cid: str) -> F.Choice:
    """Other rocks (the same number always gives the same ones)."""
    c = next((c for c in choices(scene) if c.id == cid), None)
    return change(scene, cid, seed=(c.seed if c else 0) + 1)


def remove(scene, cid: str) -> bool:
    cs = choices(scene)
    left = [c for c in cs if c.id != cid]
    if len(left) == len(cs):
        return False
    _changed(scene, left)
    return True


# ---------------------------------------------------------------------------------------------------- working out

def _key(choice, site, fall, river, t, above: str = "") -> str:
    """What a fall's shapes are made from: the choice, the river's numbers there and the ground round it (to 1 cm)."""
    r = 16.0 + 5.0 * site.height + 0.8 * site.width
    win = t.window(fall.x - r, fall.y - r, fall.x + r, fall.y + r)
    h = hashlib.sha1(repr((F.VERSION, choice.look(), [round(float(v), 3) for v in dataclasses.astuple(fall)[1:]],
                           [round(float(v), 2) for v in (site.width, site.depth, site.speed, site.drift, site.lo, site.hi, t.step)],
                           site.lake, site.joins, above, river.points, tuple(round(v, 3) for v in river.water_levels()))).encode())
    if win is not None:
        h.update(np.round(t.h[win] * 100).astype(np.int32).tobytes())
    return h.hexdigest()[:20]


def _made(choice, fall, river, falls, t, w, stands: bool, above) -> tuple:
    """``stands``: something is made of the next drop below too; ``above`` = (key, tail) of the fall whose water this one
    takes over, or None."""
    lake = river.meets is not None and abs(fall.bottom - float(river.meets)) < 0.05
    here = [f for f in falls if f.river == fall.river]
    site = F.site_of(choice, fall, river, t, [f for f in here if f is not fall], lake, F.drift_speed(river, here), stands,
                     above[1] if above else None)
    key = _key(choice, site, fall, river, t, above[0] if above else "")
    got = _MADE.pop(key, None)
    if got is None:
        t0 = time.perf_counter()
        m = F.build(site)
        solids, water, points, holes = F.to_world(m, fall, river, t)
        got = (solids, water, points, holes, m.numbers, m.tail)
        STATS["built"] += 1
        TIMES["build"] = time.perf_counter() - t0
        while len(_MADE) >= _KEEP:
            _MADE.pop(next(iter(_MADE)))
    _MADE[key] = got
    return key, got


def _plan(scene, t, w) -> list:
    """[(choice, fall, key, made)] of the falls that stand now."""
    c = collection(scene)
    if c is None or not c.get(DATA):
        return []
    tc = MT.collection(scene).as_pointer()
    sig = (c.get(DATA), id(t), id(w))
    last = _PLAN.get(tc)
    if last is not None and last[0] == sig and last[2] is w:
        return last[1]
    cs = F.from_text(c.get(DATA))
    out = []
    at = F.match(cs, w.falls, _ends(cs, t))
    made = {id(f) for f in at.values()}
    after = {id(a): b for a, b in zip(w.falls, w.falls[1:]) if a.river == b.river}
    tails: dict = {}                                 # what a fall hands to the next one below, down the river
    for i, fall in sorted(at.items(), key=lambda q: (q[1].river, q[1].s)):
        river = t.stamp(fall.river)
        if river is None:
            continue
        try:
            nxt = after.get(id(fall))
            key, got = _made(cs[i], fall, river, w.falls, t, w, id(nxt) in made, tails.get(id(fall)))
            if nxt is not None and got[5] is not None:
                tails[id(nxt)] = (key, got[5])
            out.append((cs[i], fall, key, got))
        except Exception as e:                       # one that cannot be made never keeps the river from being drawn
            print(f"Fresing Render: {cs[i].id} could not be made ({type(e).__name__}: {e}) - the river is drawn without it")
    _PLAN[tc] = (sig, out, w)
    return out


def cuts(scene, t, w, new) -> dict:
    """``maker_water.CUTS``: per body the pieces the falls draw themselves (the river, and what it runs into)."""
    if new:
        _follow(scene, t, w)
    out: dict = {}
    for _choice, fall, _k, made in _plan(scene, t, w):
        river = t.stamp(fall.river)
        for bid in (fall.river, river.into):
            if bid:
                out[bid] = out.get(bid, ()) + made[3]
    return out


def drifts(scene, t, w) -> dict:
    """``maker_water.DRIFTS``: a river with falls runs at the speed of its calm water, its drops not counted in – the
    same speed the falls take over and hand back."""
    cs = choices(scene)
    out = {}
    for fall in F.match(cs, w.falls, _ends(cs, t)).values():
        if fall.river not in out:
            out[fall.river] = F.drift_speed(t.stamp(fall.river), [f for f in w.falls if f.river == fall.river])
    return out


def _follow(scene, t, w) -> None:
    """The choices' places as they are now; those of a removed river go."""
    cs = choices(scene)
    if not cs:
        return
    ends = _ends(cs, t)
    at = F.match(cs, w.falls, ends)
    now = [F.place(c, w.falls, at[i], ends) if i in at else c for i, c in enumerate(cs) if t.stamp(c.river) is not None]
    if now != cs:
        _put(scene, now)


# ---------------------------------------------------------------------------------------------------- drawing

def _write(me, m: dict) -> None:
    """A mesh rewritten in place: points, faces (triangles or quads, none = points only) and its attributes."""
    me.clear_geometry()
    V, Fa = m["V"], m.get("F")
    me.vertices.add(len(V))
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(V, np.float32).reshape(-1))
    if Fa is not None and len(Fa):
        f = np.ascontiguousarray(Fa, np.int32).reshape(-1)
        me.loops.add(len(f))
        me.attributes[".corner_vert"].data.foreach_set("value", f)
        me.polygons.add(len(Fa))
        me.polygons.foreach_set("loop_start", np.arange(0, len(f), Fa.shape[1], dtype=np.int32))
        me.update(calc_edges=True)
    for name, a in m.items():
        if name in ("V", "F"):
            continue
        a = np.ascontiguousarray(a, np.float32)
        kind = "FLOAT" if a.ndim == 1 else {2: "FLOAT2", 3: "FLOAT_VECTOR"}[a.shape[1]]
        at = me.attributes.get(name)
        if at is not None and (at.data_type != kind or at.domain != "POINT"):
            me.attributes.remove(at)
            at = None
        if at is None:
            at = me.attributes.new(name, kind, "POINT")
        at.data.foreach_set("value" if kind == "FLOAT" else "vector", a.reshape(-1))
    me.update()


def _smooth(me, flat: bool) -> None:
    if len(me.polygons):
        me.polygons.foreach_set("use_smooth", np.full(len(me.polygons), not flat, bool))


def _set_input(mod, name: str, value) -> None:
    for it in mod.node_group.interface.items_tree:
        if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name == name:
            sock = getattr(mod.properties.inputs, it.identifier)
            if sock.value != value:
                sock.value = value


def _object(coll, cid: str, part: str):
    name = f"FR {cid} {part}"
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    ob[TAG] = f"{cid}/{part}"
    ob.hide_select = True
    if part == "mist":
        ob.visible_shadow = False
    coll.objects.link(ob)
    return ob


def _look(ob, part: str, river_ob, simple: bool = False) -> None:
    """The part's material and node tree."""
    me = ob.data
    if part == "water":
        src = river_ob.data.materials[0] if river_ob is not None and len(river_ob.data.materials) else None
        if src is not None:
            mapped = "fr_river_ring" in me.attributes
            key = ("mapped " if mapped else "") + f"{look.VERSION}{'s' if simple else ''} {src.name} {src.get(MW.MAT_KEY, '')}"
            have = me.materials[0] if len(me.materials) else None
            if have is None or have.get(look.RIVER_KEY) != key:
                mat = next((m for m in bpy.data.materials if m.get(look.RIVER_KEY) == key), None) \
                    or look.water(src, key, f"FR falls · {river_ob.get(MW.TAG)}", simple, mapped=mapped)
                _give(me, mat)
    else:
        mat = look.material(part)
        if part not in PLAYED:
            _give(me, mat)
    if part in PLAYED or part == "water":
        tree = look.tree(part)
        mod = ob.modifiers.get(MOD)
        if mod is None:
            mod = ob.modifiers.new(MOD, "NODES")
        if mod.node_group != tree:
            mod.node_group = tree
        if part in PLAYED:
            _set_input(mod, "Material", mat)


def _give(me, mat) -> None:
    if len(me.materials) == 1 and me.materials[0] == mat:
        return
    old = [m for m in me.materials if m is not None]
    me.materials.clear()
    me.materials.append(mat)
    for m in old:
        if m != mat and m.users == 0 and m.get(look.RIVER_KEY) is not None:
            bpy.data.materials.remove(m)


def draw(scene, t, w, new) -> None:
    """``maker_water.AFTER_REFRESH``: the falls that changed written, those that are gone taken away."""
    coll = collection(scene)
    if coll is None:
        return
    t0 = time.perf_counter()
    obs = objects(scene)
    rivers = MW.objects(scene)
    n = 0
    for choice, fall, key, (solids, water, points, _holes, _numbers, _tail) in _plan(scene, t, w):
        drops = [points[k] for k in ("drops", "splash") if k in points]
        parts = {**solids, "water": water, "mist": points.get("mist"),
                 "drops": {k: np.concatenate([p[k] for p in drops]) for k in drops[0]} if drops else None}
        for part, m in parts.items():
            if m is None:
                continue
            ob = obs.pop((choice.id, part), None)
            if ob is None:
                if not new:
                    continue
                ob = _object(coll, choice.id, part)
            if ob.get(KEY) != key or not len(ob.data.vertices):
                _write(ob.data, m)
                _smooth(ob.data, part in ("concrete", "steel"))
                if ob.get(KEY) != key:
                    ob[KEY] = key
                n += 1
            if new:
                _look(ob, part, rivers.get(fall.river), choice.detail == "simple")
    if new and obs:
        _remove(list(obs.values()))
    if new and not choices(scene) and not len(coll.objects):
        bpy.data.collections.remove(coll)
    STATS["written"] = n
    TIMES["draw"] = time.perf_counter() - t0


def _remove(obs) -> None:
    meshes = [ob.data for ob in obs]
    mats = {m for me in meshes for m in me.materials if m is not None and m.get(look.RIVER_KEY) is not None}
    bpy.data.batch_remove(obs)
    for ids in (meshes, mats):
        gone = [i for i in ids if i.users == 0]
        if gone:
            bpy.data.batch_remove(gone)


def clear() -> int:
    """Falls whose terrain is gone taken away (their collection hangs in none any more)."""
    n = 0
    for c in list(bpy.data.collections):
        if not c.get(COLL_TAG) or c.library is not None:
            continue
        if any(c.name in tc.children for tc in bpy.data.collections if tc.get(MT.COLL_TAG) is not None):
            continue
        obs = [ob for ob in c.objects if ob.get(TAG) is not None]
        n += len(obs)
        if obs:
            _remove(obs)
        bpy.data.collections.remove(c)
    return n


# ---------------------------------------------------------------------------------------------------- saving

@persistent
def save_pre(*_args) -> None:
    """Every mesh emptied: worked out again after the save (``maker_water.save_post``) and after an open."""
    found = [c for sc, _tc in MT._terrains() if (c := collection(sc)) is not None]
    if not found or MT._blocked():
        return
    for c in found:
        for ob in c.objects:
            if ob.get(TAG) is not None and len(ob.data.vertices):
                ob.data.clear_geometry()


@persistent
def save_post(*_args) -> None:
    for sc, _tc in MT._terrains():
        if any(not len(ob.data.vertices) for ob in objects(sc).values()) and MT.current(sc) is not None:
            MW.refresh(sc, new=False)


@persistent
def forget(*_args) -> None:
    _PLAN.clear()


_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_pre", forget), ("undo_post", forget), ("redo_post", forget))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    if look.shore not in MW.LOOKS:
        MW.LOOKS.append(look.shore)
    if drifts not in MW.DRIFTS:
        MW.DRIFTS.append(drifts)
    if cuts not in MW.CUTS:
        MW.CUTS.append(cuts)
    if draw not in MW.AFTER_REFRESH:
        MW.AFTER_REFRESH.append(draw)
    if clear not in MW.CLEARED:
        MW.CLEARED.append(clear)


def unregister():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    while look.shore in MW.LOOKS:
        MW.LOOKS.remove(look.shore)
    while drifts in MW.DRIFTS:
        MW.DRIFTS.remove(drifts)
    while cuts in MW.CUTS:
        MW.CUTS.remove(cuts)
    while draw in MW.AFTER_REFRESH:
        MW.AFTER_REFRESH.remove(draw)
    while clear in MW.CLEARED:
        MW.CLEARED.remove(clear)
    _MADE.clear()
    _PLAN.clear()
