"""Tracks that give with the ground, in the scene (task 0922a). The rule and the solver: ``core/track_chain.py``.

At Build, after every key is written (``track_ride.bake_joints`` calls ``bake``), each track of a machine on track sets whose
ground is not even gets a hidden object "FR track ground <name>":

* its points are **how far each pin stands from where the loop as drawn has it** (metres in the table's own coordinates: a CAD
  track's carrier, a made chain's plane), one row of all links per moment, a row of zeros first;
* the point attribute ``fr_row`` (at the number of the frame) says which row a frame shows, so standing still costs one row.

The track's own modifier then runs on the **same tree with these numbers added** ("… on ground"): it reads the row of the frame
shown, linear between two frames, and every link goes from its own pin to the next one's. No Python while playing. The same
inputs come first in both trees, so the driver of Travel stays as it is. ``after_clear`` (Stop, the next Build) puts the plain
tree back and takes the table away. A track whose ground is even everywhere keeps the plain tree: nothing is stored.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import chain_make as C
from ..core import track_chain as K
from ..core import track_ride as T
from . import build, flex, joints

TABLE = "FR track ground"           # + the track's name
GIVES = "fr_track_gives"            # on the table: the track's key
ROW = "fr_row"
INPUTS = (("Pins", "NodeSocketObject"), ("First", "NodeSocketInt"), ("Frames", "NodeSocketInt"),
          ("Links", "NodeSocketInt"), ("Start", "NodeSocketFloat"), ("Step", "NodeSocketFloat"))
LEVEL = math.cos(math.radians(8.0))         # a loop that leans more to the side is left as it is drawn
STATS: dict = {}


# ------------------------------------------------------------------------------------------------ the nodes

def offsets(b, G, index) -> list:
    """For a run's tree: how far pin ``index`` and the next one stand from their places as drawn, at the frame shown.
    ``b``: ``chain_make._B``; ``G``: the group's inputs."""
    pins = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.link(G["Pins"], pins.inputs["Object"])
    pins = pins.outputs["Geometry"]
    last = b.i("SUBTRACT", G["Frames"], 1)
    f = b.f("SUBTRACT", b.new("GeometryNodeInputSceneTime").outputs["Frame"], G["First"])
    f = b.f("MINIMUM", b.f("MAXIMUM", f, 0.0), last)
    i0 = b.floor(b.f("ADD", f, 1e-4))
    t = b.f("MAXIMUM", b.f("SUBTRACT", f, i0), 0.0)
    r0, r1 = (b.i("MULTIPLY", b.sample(pins, i, ROW, "INT"), G["Links"]) for i in (i0, b.i("MINIMUM", b.i("ADD", i0, 1), last)))
    out = []
    for k in (0, 1):
        i = b.i("FLOORED_MODULO", b.i("ADD", index, k), G["Links"])
        out.append(b.mix(t, *(_at(b, pins, b.i("ADD", r, i)) for r in (r0, r1))))
    return out


def _at(b, geo, index):
    n = b.new("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT")
    b.link(geo, n.inputs["Geometry"])
    b.put(index, n.inputs["Index"])
    b.link(b.new("GeometryNodeInputPosition").outputs[0], flex._sock(n.inputs, "Value"))
    return flex._sock(n.outputs, "Value")


# ------------------------------------------------------------------------------------------------ a track's chain, read from the model

class Drawn:
    """A track's ``core.track_chain.Chain`` with what ties it to what is drawn: ``back`` (3, 2) turns the set's x, z into the
    table's coordinates; ``start`` is the loop's place of pin 0; ``size``: how many times larger the machine stands in the scene
    than its track was read (metres of ``chain`` per metre of the track's own travel)."""

    def __init__(self, item, chain, back, start, size=1.0):
        self.item, self.chain, self.back, self.start, self.size = item, chain, back, start * size, size


def of_track(scene, model, M: np.ndarray, item, tr: dict) -> Drawn | None:
    """``M``: levelled model -> machine coordinates, the set as drawn. None: this track stays as it is drawn (no lower or upper
    run, a chain whose loop gets longer, one that leans)."""
    from . import chain_make, tracks
    if item is None or not item.enabled or tracks.loop_object(scene, item) is None or not tracks._alive(scene, item.run):
        return None
    low = min(z for _x, z in tr["shape"])
    if chain_make.is_made(item):
        try:
            m, st = chain_make.solved(item)
        except C.ChainError:
            return None
        if len(st.total) > 1:                                          # (a boom's chain: links come and go)
            return None
        W = M @ _carrier_at(scene, model, item) @ np.array(chain_make._state(item)["frame"], float).reshape(4, 4)
        if abs(W[1, 2]) < LEVEL * np.linalg.norm(W[:3, 2]):
            return None
        plane = W[np.ix_([0, 2], [0, 1, 3])]
        small = [(q[2], q[3]) for q in C.statics(m) if q[1] < 0]
        ch = K.of_loop(m.loop, m.links, plane, 0.0, small, small)
        back = np.zeros((3, 2))
        back[:2] = np.linalg.inv(plane[:, :2])
        return _with_out(item, ch, low, back, 0.0, math.sqrt(abs(float(np.linalg.det(plane[:, :2])))))
    rows = [r for r in tracks._rows_of_data(item) if r["kind"] == "link"]
    part = next((o for o in ((bpy.data.objects.get(r["name"]), r) for r in rows) if o[0] is not None), None)
    if part is None or len(rows) != item.links:
        return None
    ob, r = part
    # a link's place in the CAD pose = carrier . F(c0) . local: so where the carrier is there
    W = M @ model.at(ob) @ np.linalg.inv(tracks.frame_at(scene, item, r["c0"]) @ np.array(r["local"], float).reshape(4, 4))
    A, _X, _Z = tracks.table_of(scene, item)
    P = A @ W[:3, :3].T + W[:3, 3]
    if np.ptp(P[:, 1]) > 0.14 * np.ptp(P[:, 0]):
        return None
    small, drive = [], None
    for w in item.wheels:
        if w.part is None:
            continue
        ax = tracks.wheel_axis(w.part)
        if ax is None:
            continue
        B = M @ model.at(w.part)
        c = B[:3, :3] @ np.asarray(ax[0], float) + B[:3, 3]
        if not w.wrapped:
            small.append((c[0], c[2]))
        elif drive is None:
            drive = (c[0], c[2])
    size = abs(float(np.linalg.det(W[:3, :3]))) ** (1.0 / 3.0)
    long = size * float(item.length)
    ch = K.of_points(P[:, [0, 2]], long, int(item.links), long / int(item.links), 0.0, small, small, drive)
    return _with_out(item, ch, low, np.linalg.inv(W[:3, :3])[:, [0, 2]], float(rows[0]["c0"]), size)


def _with_out(item, ch, low: float, back, start: float, size: float = 1.0) -> Drawn | None:
    if ch is None:
        return None
    line = 0.5 * float(ch.at(ch.low[0])[1] + ch.at(ch.low[1])[1])
    ch.out = line - low                                                 # what the ride lays on the ground is ``shape``
    return Drawn(item, ch, back, start, size) if 0.0 <= ch.out < 3.0 * ch.pitch else None


def _carrier_at(scene, model, item) -> np.ndarray:
    """A made chain's carrier in the levelled model, the set as drawn."""
    ob = item.carrier
    # (a joint's frame stands where its motion stands at 0: as drawn both are one place)
    j = next((j for j in scene.fresing.joints if j.motion is not None and ob in (j.motion, j.frame)), None)
    return model.at(ob) if j is None else model.carried_by(j)


def chains(scene, rig, sp: dict) -> list:
    """Per set, per track: ``Drawn`` or None."""
    from . import track_ride as TR
    out = [[None] * len(s["tracks"]) for s in sp["sets"]]
    if not any(t.get("key") for s in sp["sets"] for t in s["tracks"]):
        return out
    try:
        model = TR._Model(scene, rig.top)
        M = np.linalg.inv(TR._levelled(model, sp))
    except (RuntimeError, np.linalg.LinAlgError):
        return out
    for i, s in enumerate(sp["sets"]):
        for k, t in enumerate(s["tracks"]):
            item = TR.track_item(scene, t.get("key", ""))
            try:
                out[i][k] = of_track(scene, model, M, item, t)
            except (RuntimeError, KeyError, ValueError, np.linalg.LinAlgError):       # a track half gone: as it is drawn
                out[i][k] = None
    return out


def give_to(m: T.Machine, got: list) -> T.Machine:
    for s, one in zip(m.sets, got):
        for t, d in zip(s.tracks, one):
            t.chain = d.chain if d is not None else None
    return m


# ------------------------------------------------------------------------------------------------ Build

def keep(k, rig, f0: int, ride: T.Ride) -> None:
    """A stretch of this Build that ``rig`` rode over the ground, from frame ``f0`` on."""
    if getattr(ride, "over", None) is not None:
        if not hasattr(k, "track_rides"):
            k.track_rides = {}
        k.track_rides.setdefault(rig.uid, []).append((int(f0), ride))


def bake(scene, k, frames: int) -> None:
    """Every track of every machine that rode: its pins over the whole film."""
    from . import track_ride as TR
    STATS.clear()
    for uid, rides in getattr(k, "track_rides", {}).items():
        rig = TR.by_uid(scene, uid)
        if rig is None:
            continue
        rides.sort(key=lambda q: q[0])
        starts = np.array([f0 for f0, _r in rides])
        f = np.arange(1, frames + 1)
        which = np.maximum(np.searchsorted(starts, f, "right") - 1, 0)
        got = [(T.profiles(r.over[0], r, r.over[1]), len(r.place)) for _f0, r in rides]
        row = np.array([min(max(q - starts[w], 0), got[w][1] - 1) for q, w in zip(f, which)])
        jobs = []
        for i, one in enumerate(rides[-1][1].over[2]):
            for t, d in enumerate(one):
                if d is None or any(p[i][t] is None or p[i][t][2].shape[1:] != got[0][0][i][t][2].shape[1:] for p, _n in got):
                    continue
                if not any(p[i][t][0].any() for p, _n in got):          # (even ground all the way: as it is drawn)
                    continue
                run = travel(scene, d.item, f)
                if run is not None:
                    jobs.append((d, run, _heights(d, [p[i][t] for p, _n in got], which, row), got[0][0][i][t][3]))
        for d, run, (keys, G, x0), step in jobs:
            _bake_one(scene, d, run, keys, G, x0, step)


def travel(scene, item, frames):
    """Metres of chain at each frame, not wound back; None when its keys do not tell."""
    from . import tracks
    top, k, c, _why = tracks.speed_map(scene, item)
    if top is None:
        return np.zeros(len(frames))
    v = joints.played(scene, top, frames)
    return None if v is None else k * np.asarray(v, float) + c


def _heights(d: Drawn, ps: list, which, row) -> tuple:
    """((n,) a number per different ground, (n, G) heights, (n,) where they begin) at every frame of the film."""
    ch = d.chain
    a, b = ch.at(ch.low[0]), ch.at(ch.low[1])
    first = min(a[0], b[0]) - ch.pitch
    x = first + ps[0][3] * np.arange(ps[0][2].shape[1])
    X0 = np.full(len(row), first)
    level = a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) - ch.out
    keys, G = np.zeros(len(row), dtype=np.int64), np.tile(level, (len(row), 1))
    n = 1
    for w, (rough, x0, H, _step) in enumerate(ps):
        at = np.cumsum(rough) - 1
        here = np.flatnonzero(which == w)
        here = here[rough[row[here]]]
        keys[here] = n + at[row[here]]
        G[here], X0[here] = H[at[row[here]]], x0[at[row[here]]]
        n += len(H)
    return keys, G, X0


def _bake_one(scene, d: Drawn, run, keys, G, x0, step: float) -> None:
    ch = d.chain
    # frames that stand still are one row
    same = np.unique(np.stack([keys.astype(float), np.round(run, 6)], 1), axis=0, return_index=True, return_inverse=True)
    pick, of = same[1], same[2].reshape(-1)
    at = run[pick] * d.size + d.start
    order = np.argsort(pick)                                            # (in the film's own order: the solver starts from its neighbour)
    pins = np.empty((len(pick), ch.links, 2))
    pins[order] = K.solve(ch, at[order], x0[pick[order]], step, G[pick[order]])
    off = (pins - ch.drawn(at)) @ d.back.T                              # (rows, links, 3)
    _put(scene, d, off, of + 1)
    STATS[build_key(d.item)] = {"rows": len(pick), "frames": len(run), "links": ch.links}


def build_key(item) -> str:
    from . import tracks
    return tracks.key_of(item)


def _put(scene, d: Drawn, off, rows) -> None:
    from . import chain_make, tracks
    item, ch = d.item, d.chain
    name = f"{TABLE} {tracks.label(item)}"
    P = np.concatenate([np.zeros((1, ch.links, 3)), off]).reshape(-1, 3).astype(np.float32)
    n = max(len(P), len(rows))
    co = np.zeros((n, 3), np.float32)
    co[:len(P)] = P
    r = np.zeros(n, np.int32)
    r[:len(rows)] = rows
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set("co", co.reshape(-1))
    me.attributes.new(ROW, "INT", "POINT").data.foreach_set("value", r)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob[GIVES], ob[build.PROP_KIND] = tracks.key_of(item), "track"
    flex._collection(scene).objects.link(ob)
    ob.hide_select = ob.hide_viewport = ob.hide_render = True
    mod = item.run.modifiers.get(tracks.RUN_MOD)
    made = chain_make.is_made(item)
    tree = chain_make.ground_tree(mod.node_group) if made else tracks._tree("ground")
    mod.node_group = tree
    ins = chain_make._inputs(tree) if made else tracks._inputs(tree)
    for key, v in (("Pins", ob), ("First", 1), ("Frames", len(rows)), ("Links", ch.links),
                   ("Start", d.start / d.size), ("Step", ch.pitch / d.size)):       # (in the table's own metres)
        flex._put(mod, ins[key], v)
    item.run.update_tag()


def table(scene, item):
    """The table a built animation gave this track, or None."""
    key = build_key(item)
    col = bpy.data.collections.get(flex.COLLECTION)
    return next((o for o in col.objects if o.get(GIVES) == key), None) if col is not None else None


def offsets_now(scene, item):
    """(links, 3) how far each pin stands from the loop as drawn, at the frame shown – what the nodes add; None: nothing."""
    ob = table(scene, item)
    if ob is None or not on_ground(item):
        return None
    P = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", P)
    r = np.empty(len(ob.data.vertices), np.int32)
    ob.data.attributes[ROW].data.foreach_get("value", r)
    from . import chain_make, tracks
    mod = item.run.modifiers[tracks.RUN_MOD]
    ins = (chain_make._inputs if chain_make.is_made(item) else tracks._inputs)(mod.node_group)
    first, frames, links = (int(getattr(mod.properties.inputs, ins[q]).value) for q in ("First", "Frames", "Links"))
    f = min(max(scene.frame_current_final - first, 0.0), frames - 1.0)
    a = int(math.floor(f))
    z = min(a + 1, frames - 1)
    P = P.reshape(-1, 3).astype(float)
    row = [P[r[q] * links:(r[q] + 1) * links] for q in (a, z)]
    return row[0] * (1.0 - (f - a)) + row[1] * (f - a)


def start_of(item) -> float:
    """The loop's place of pin 0 of a CAD track on uneven ground."""
    from . import tracks
    mod = item.run.modifiers[tracks.RUN_MOD]
    return float(getattr(mod.properties.inputs, tracks._inputs(mod.node_group)["Start"]).value)


def on_ground(item) -> bool:
    from . import tracks
    mod = item.run.modifiers.get(tracks.RUN_MOD) if item.run is not None else None
    return mod is not None and mod.node_group is not None and any(
        q.name == "Pins" for q in mod.node_group.interface.items_tree if getattr(q, "item_type", "") == "SOCKET")


def after_clear(scene) -> None:
    """Stop, or the next Build: every track as drawn again."""
    from . import chain_make, tracks
    col = bpy.data.collections.get(flex.COLLECTION)
    gone = [o for o in col.objects if GIVES in o] if col is not None else []
    if not gone:
        return
    for item in tracks.items(scene):
        if tracks._alive(scene, item.run) and on_ground(item):
            mod = item.run.modifiers[tracks.RUN_MOD]
            mod.node_group = chain_make.plain_tree(mod.node_group) if chain_make.is_made(item) else tracks._tree("run")
            item.run.update_tag()
    drop(gone)
    chain_make.drop_unused_trees()
    tracks._drop_unused_tree()


def drop(obs: list) -> None:
    for ob in obs:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def forget(scene, item) -> None:
    """This track is taken off or drawn anew."""
    ob = table(scene, item)
    if ob is not None:
        drop([ob])
