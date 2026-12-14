"""Lead motions as sliders on the web 3D page (task 0310): one glTF clip per joint they use, read in Blender.

For every joint a lead motion with a usable row names, the joint alone is stepped from the lowest to the highest value
any lead motion gives it (``core/web3d_lead.values``) – through ``joints.set_value``, as the app's slider sets it,
followers and mechanisms along – and every plain part's place is read. A part that ever stands elsewhere than in the
file gets a track in that joint's clip (thinned by ``web3d_keys.node_track``: within 0.1 mm / 0.05° of every read
value). Which joint carries which is measured with both set at once (``core.outer``). Hoses, cables, ropes, spools and
track links (drawn by modifiers, task 0142) are not in the clips: they stay where the page starts. Afterwards every
joint goes back and the frame shown is set again.

``read`` writes the clips and returns the page's settings block ``ST.lead`` = {t, joints, motions}; the same block
(without ``t``) is the file's ``extras.fr_lead`` for other viewers (Fresing Viewer).
"""

from __future__ import annotations

from contextlib import contextmanager

import bpy
import numpy as np

from ..core import lead_motions as lm_core
from ..core import web3d as w3
from ..core import web3d_keys as keys_core
from ..core import web3d_lead as core

FOLLOWERS = True                                 # PREP 0613: followers as joints of their own (False = as before)


def wanted(scene) -> list:
    """The lead motions that can go on the page: those with at least one joint that can move."""
    from . import lead_motions
    return [lm for lm in getattr(scene.fresing, "lead_motions", []) if lead_motions.usable(scene, lm)]


@contextmanager
def _held(scene):
    """While the joints are stepped: hoses and cables are not worked out (they are not in the clips), milling and
    coolant do not redraw; the joints and the frame shown are put back afterwards."""
    from . import clash, flex, joints, lead_motions, paths
    keep = {j.name: joints.get_value(j) for j in lead_motions.free_joints(scene)}
    frame = scene.frame_current
    flex._STATE["busy"] += 1
    paths._STATE["busy"] += 1
    guard = clash._Guard()
    guard.__enter__()
    try:
        yield keep
    finally:
        try:
            _put(scene, keep)
            scene.frame_set(frame)
        finally:
            guard.__exit__(None, None, None)
            flex._STATE["busy"] -= 1
            paths._STATE["busy"] -= 1


def _follow(scene) -> None:
    """Mechanisms follow the joints now (in the app their handler does; here also with no window)."""
    from . import linkages
    if len(getattr(scene.fresing, "mechanisms", [])):
        linkages.refresh_all(scene)
    bpy.context.view_layer.update()


_FREE: dict = {}                        # PREP 0613: followers read as joints of their own: {name: (path, index)}


def followers_of(scene, names) -> dict:
    """PREP 0613: {follower name: (top name, joints.Map)} – every follower whose chain ends at one of ``names`` (the
    joints the lead motions set). On the page a follower is a joint of its own whose value the page works out from its
    top joint: its move is then a ride on its carriers like any joint's (the hook's swing, which turns against the
    luff about a point the telescope moves, was 0.33 m off when it was baked into the luff's clip)."""
    from . import joints
    out = {}
    for j in scene.fresing.joints:
        if not j.follows or j.motion is None:
            continue
        top, m = joints.chain_map(scene, j)
        if top is not None and top.name in names:
            out[j.name] = (top.name, m)
    return out


@contextmanager
def _freed(scene, fol: dict, current: dict):
    """PREP 0613: the followers' couplings muted while the clips are read, each held at its present value; a follower
    is then set by writing its motion's channel (``_put``)."""
    from . import joints
    if not fol:
        yield
        return
    keep = {n: joints.get_value(joints.find(scene, n)) for n in fol}
    motions = {joints.find(scene, n).motion.name for n in fol}
    joints._mute_couplings(scene, True, only=motions)
    for n in fol:
        _FREE[n] = joints._channel(joints.find(scene, n).kind)
    current.update(keep)
    try:
        _put(scene, keep)
        yield
    finally:
        _FREE.clear()
        joints._mute_couplings(scene, False, only=motions)
        _follow(scene)


def _put(scene, vals: dict) -> None:
    """Joints to these values ({name: value}), limits as the slider has them; mechanisms follow."""
    from . import joints
    for name, v in vals.items():
        j = joints.find(scene, name)
        if j is None:
            continue
        if name in _FREE:                               # PREP 0613: a freed follower
            path, index = _FREE[name]
            getattr(j.motion, path)[index] = float(v)
            j.motion[joints.VALUE] = float(v)
            joints.tag_moved(j.motion)
        else:
            joints.set_value(j, v)
    _follow(scene)


def _read(obs: list) -> np.ndarray:
    return np.array([np.array(ob.matrix_world) for ob in obs], np.float64)


def _trs(nd: dict, m: np.ndarray) -> None:
    """A node an animation moves holds its place as translation / rotation / scale (glTF: no ``matrix``)."""
    if "matrix" not in nd:
        return
    nd.pop("matrix")
    t, q, s = w3.decompose(np.asarray(m, np.float64)[None])
    nd["translation"] = [float(v) for v in t[0]]
    nd["rotation"] = [float(v) for v in q[0]]
    if np.abs(s[0] - 1.0).max() > 1e-5:
        nd["scale"] = [float(v) for v in s[0]]


def read(job) -> dict | None:
    """Writes one clip per joint the lead motions use into ``job.gltf`` and returns the page's block
    ``{t, joints, motions}`` (None when the project has no lead motion that can move a part the file holds).
    ``job._nodes`` = (object, node) of the parts in the file; only plain parts (not drawn by a modifier) move."""
    from . import joints as jmod
    from . import lead_motions
    scene = job.scene
    lms = wanted(scene)
    if not lms:
        return None
    pairs = [(ob, node) for ob, node in job._nodes if not job._drawn.kind(ob)]
    obs = [ob for ob, _n in pairs]
    if not obs:
        return None
    cores = [lead_motions.to_core(lm) for lm in lms]
    usable = [{j.name for j in lead_motions.usable(scene, lm)} for lm in lms]
    for c, ok in zip(cores, usable):
        # joint rows of joints that cannot move are left out; a row that runs another lead motion stays (task 0572e)
        c.rows = [r for r in c.rows if lm_core.is_child(r) or r.joint in ok]
    lib = {c.name: c for c in cores}
    order = [j.name for j in scene.fresing.joints]
    ranges = core.joint_ranges(cores)
    fol = followers_of(scene, set(ranges)) if FOLLOWERS else {}
    for n, (top, m) in fol.items():                     # PREP 0613: a follower's range = its map over its top's
        lo, hi = ranges[top]
        ys = np.atleast_1d(m(np.linspace(lo, hi, 201)))
        ranges[n] = (float(ys.min()), float(ys.max()))
    names = sorted(ranges, key=lambda n: order.index(n) if n in order else len(order))
    reads = []
    with _held(scene) as current, _freed(scene, fol, current):
        _follow(scene)
        rest = _read(obs)
        reach = np.array([job._reach(ob) for ob in obs])
        for name in names:
            lo, hi = ranges[name]
            jj = jmod.find(scene, name)                # PREP 0613: a joint that turns far (a hoist drum) gets a read
            steps = core.STEPS                           # value at least every 5°, or the chord cuts its turn
            if jj is not None and jj.kind == "ROTATE":
                steps = max(steps, int(np.ceil(abs(hi - lo) / np.radians(5.0))))
            vs = core.values(lo, hi, steps)
            mats = np.empty((len(vs), len(obs), 4, 4))
            for i, v in enumerate(vs):
                _put(scene, {name: float(v)})
                mats[i] = _read(obs)
            job.text = f"Lead motions: joint {len(reads) + 1} of {len(names)}"
            _put(scene, {name: current.get(name, 0.0)})
            reads.append((name, vs, mats))
        moved = [np.abs(m - rest[None]).max(axis=(0, 2, 3)) > 1e-6 for _n, _v, m in reads]
        far = [core.far_index(m, rest) for _n, _v, m in reads]
        carriers = {}
        for a in range(len(reads)):
            for b in range(a + 1, len(reads)):
                both = moved[a] & moved[b]
                if not both.any():
                    continue
                _put(scene, {reads[a][0]: float(reads[a][1][far[a]]), reads[b][0]: float(reads[b][1][far[b]])})
                m_both = _read(obs)
                _put(scene, {reads[a][0]: current.get(reads[a][0], 0.0), reads[b][0]: current.get(reads[b][0], 0.0)})
                s = core.outer(rest[both], reads[a][2][far[a]][both], reads[b][2][far[b]][both], m_both[both],
                               reach[both])
                if s:
                    carriers[(a, b)] = s
    apply = core.apply_order(len(reads), carriers, [int(m.sum()) for m in moved])
    ids, joints_out, kept = {}, [], 0
    for k in sorted(range(len(reads)), key=lambda k: apply[k]):   # the clips in the order the page applies them
        name, vs, mats = reads[k]
        if not moved[k].any():
            continue                                     # moves no part the file holds (a cable's speed)
        lo, hi = ranges[name]
        times = core.clip_time(vs, lo, hi)
        tracks = []
        for n in np.where(moved[k])[0]:
            ob, node = pairs[n]
            _trs(job.gltf.doc["nodes"][node], rest[n])
            t, q, _s = w3.decompose(mats[:, n])
            tr = keys_core.node_track(t, q, None, reach=reach[n], frames=times, packed=job.gltf.compress)
            kept += len(tr.keys)
            for path in ("translation", "rotation"):
                if path in tr.paths:
                    tracks.append((node, path, tr.paths[path][0], "LINEAR", times[tr.keys], tr.how(path)))
        if not tracks:
            continue
        j = jmod.find(scene, name)
        label = f"Joint {len(ids) + 1}" if job.hide_names else name
        clip = job.gltf.animation(label, times, tracks)
        ids[name] = len(ids)
        e = core.joint_entry(clip, lo, hi, len(joints_out), getattr(j, "kind", "ROTATE"), int(moved[k].sum()))
        if name in fol:
            e["top"] = fol[name]
        job.gltf.doc["animations"][clip]["extras"] = {"fr_lead_joint": ids[name]}
        joints_out.append(e)
    for e in joints_out:                         # PREP 0613: a follower names its top joint's id and its map
        if "top" not in e:
            continue
        top, m = e.pop("top")
        if top not in ids:
            e["of"] = -1                              # its top moves no part: never set (stays as in the file)
            continue
        e["of"] = ids[top]
        if m.is_table:
            e["xs"], e["ys"] = [float(x) for x in m.xs], [float(y) for y in m.ys]
        else:
            e["k"], e["c"] = float(m.k), float(m.c)
    # task 0572e: every lead motion that moves a joint the page has goes in – also one that is not in the menu (it
    # moves inside a composite): its index is its place in this list; a child row names it
    put = [c for c in cores if any(n in ids for n in lm_core.joints_of(c, lib))]
    kids = {c.name: i for i, c in enumerate(put)}
    motions = []
    from . import units_choice                     # task 0536i: the ends in the project's Units for outputs
    out_units = units_choice.output_choice(scene)
    for c in put:
        c.rows = [r for r in c.rows if lm_core.is_child(r) or r.joint in ids]    # a joint that moves no part: out
        at = lm_core.position_of(c, {n: current.get(n, 0.0) for n in ids}, lib=lib)
        ends = lm_core.end_labels(c, lambda jn, v: lead_motions.unit_text(scene, jn, v, out_units))
        motions.append(core.motion_entry(c, ids, at, ends, kids))
    if not motions:
        return None
    job.result["lead_motions"] = len(motions)
    job.result["lead_joints"] = len(joints_out)
    job.result["lead_keys"] = kept
    block = {"joints": joints_out, "motions": motions}
    lifts = lift_blocks(scene, put)                  # PREP 0613: each multi-crane lift's share bars
    if lifts:
        block["lifts"] = lifts
    job.gltf.doc.setdefault("extras", {})["fr_lead"] = block      # for other viewers (Fresing Viewer)
    return dict(block, t=float(job.lead_time))


def lift_blocks(scene, put) -> list:
    """PREP 0613: ``ST.lead.lifts`` – one entry per multi-crane lift whose master slider is on the page, its share
    bars from the lift's table (made now when a reopen has not made it yet)."""
    try:
        from . import lifting_multi as ML
        from . import lifting_multi_table as T
    except Exception:  # noqa: BLE001
        return []
    names = [c.name for c in put]
    out = []
    for it in ML.lifts(scene):
        m = ML.master_of(scene, it)
        if m is None or m.name not in names:
            continue
        if not T.ready(it):
            T.remake(scene, it)
        got = T._BARS.get(it.uid)
        if got is None or not got[1]:
            continue
        out.append(core.lift_entry(names.index(m.name), got[0], got[1]))
    return out
