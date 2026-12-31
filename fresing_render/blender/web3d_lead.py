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

FOLLOWERS = True        # task 0613a: followers as joints of their own on the page (False = baked into the top's clip)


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
    if len(getattr(scene.fresing, "mechanisms", [])) or len(scene.fresing.loops):
        linkages.refresh_all(scene)
    bpy.context.view_layer.update()


_FREE: dict = {}                        # task 0613a: followers read as joints of their own: {name: (path, index)}


def carriers_of(scene) -> list:
    """Task 0866a: for every joint and every link of a mechanism the joints that carry it, from the ground up, itself last
    ([names]). A link of a mechanism counts as the joint that drives the mechanism, sitting on what the mechanism stands on."""
    from . import build, linkages
    motion = {j.motion.name: j for j in scene.fresing.joints if j.motion is not None}
    link, frames = {}, []
    for m in getattr(scene.fresing, "mechanisms", []):
        j = linkages.input_joint(scene, m)
        if j is None or m.frame is None:
            continue
        frames.append((m.frame, j.name))
        for ln in m.links:
            if ln.empty is not None:
                link[ln.empty.name] = (m.frame, j.name)

    def below(ob) -> list:
        out, seen = [], set()
        while ob is not None and ob.name not in seen:
            seen.add(ob.name)
            if ob.name in motion:
                j = motion[ob.name]
                out.append(j.name)
                ob = j.frame if j.frame is not None else build.above(ob)
            elif ob.name in link:
                frame, name = link[ob.name]
                out.append(name)
                ob = frame
            else:
                hangs = next((c.target for c in ob.constraints if c.type == "CHILD_OF" and not c.mute
                              and c.target is not None), None)
                ob = build.above(ob) if hangs is None else hangs
        return out[::-1]

    out = [below(j.frame) + [j.name] for j in scene.fresing.joints if j.motion is not None]
    return out + [below(f) + [n] for f, n in frames]


def followers_of(scene, names, obs=None) -> tuple[dict, dict]:
    """task 0613a: (freed, baked), each {follower name: (top name, joints.Map)} – the followers whose chain ends at one
    of ``names`` (the joints the lead motions set).

    **freed** – a joint of its own on the page, whose value the page works out from its top joint: a follower that
    rides on a page joint its top does not ride on (the hook swing follows the luff but rides on the telescope: baked
    into the luff's clip it turned about a point the telescope moves, 0.33 m off), and (task 0866a) one that hangs
    behind another page joint which itself sits on something its top moves (``core.to_free``: a tie rod follows the wheel's
    travel behind the steering), and (task 0857b) one that two joints move whose clips do not add up. Its move is then a
    ride on its carriers like any joint's. **baked** – every other follower stays in its top's clip, as before: exact there, and
    each freed joint costs the export a pass over the parts (a stress model's doors that follow its boom: +54 %).
    ``obs`` = the parts the file holds: a top joint that moves none of them itself (a cable's speed, which only turns
    the rollers that follow it) is not on the page, so its followers are always baked."""
    from . import joints
    cand, moves = {}, {}
    inside = None if obs is None else set(obs)

    def moves_a_part(top) -> bool:
        if inside is None:
            return True
        if top.name not in moves:
            mine = {*joints.moved_objects(scene, top), top.motion}
            hit = False
            seen: set = set()
            for ob in inside:                        # up its parents and what it hangs on (task 0735: a load hangs on
                todo = [ob]                          # the hook by a constraint – its crane may be hidden)
                while todo and not hit:
                    x = todo.pop()
                    if x is None or x in seen:
                        continue
                    seen.add(x)
                    hit = x in mine
                    todo += [x.parent, *(c.target for c in x.constraints if c.type == "CHILD_OF" and not c.mute)]
                if hit:
                    break
            moves[top.name] = hit
        return moves[top.name]

    def rides(j) -> list:                            # the joints ``j`` rides on, nearest first
        out, seen = [], {j.name}
        x = joints.rides_on(scene, j)
        while x is not None and x.name not in seen:
            out.append(x.name)
            seen.add(x.name)
            x = joints.rides_on(scene, x)
        return out

    for j in scene.fresing.joints:
        if not j.follows or j.motion is None:
            continue
        top, m = joints.chain_map(scene, j)
        if top is not None and top.name in names and moves_a_part(top):
            cand[j.name] = (top, m, rides(j))
    two = {n: tops for n, tops in _two_leaders(scene, names).items()   # task 0857b: worked out on the page from both
           if len(tops) > 1 and all(moves_a_part(joints.find(scene, t)) for t in tops)}
    freed: dict = {n: (None, joints.value_of(scene, joints.find(scene, n))) for n in two
                   if not _adds_up(scene, joints.find(scene, n), names)}
    page = set(names) | set(freed)
    while True:                                      # a freed follower is a page joint for the ones riding on it
        more = {n for n, (top, _m, on) in cand.items() if n not in freed
                and any(x in page and x not in {top.name, *rides(top)} for x in on)}
        also = {n for n in two if n not in freed and any(x in freed for x in rides(joints.find(scene, n)))}
        if not more and not also:
            break
        for n in more:
            freed[n] = (cand[n][0].name, cand[n][1])
        for n in also:
            freed[n] = (None, joints.value_of(scene, joints.find(scene, n)))
        more |= also
        page |= more
    # task 0866a: and those that hang behind another page joint their own top sits below – at any depth, also through a
    # mechanism's links (their place comes from the joint that drives it). Here also with a top that moves no part itself
    # (a wheel's "up / down"): what follows it further in keeps its clip on the page
    follows, maps = {}, {}
    for j in scene.fresing.joints:
        if j.follows and j.motion is not None and j.name not in freed:
            top, m = joints.chain_map(scene, j)
            if top is not None and top.name in names:
                follows[j.name], maps[j.name] = top.name, m
    chains = carriers_of(scene)
    # (task 0857b's followers of two joints: worked out on the page as well when something that moves on the page by a clip
    # other than its own two joints' – or by both of them – carries it, at any depth)
    on = {c[-1]: c[:-1] for c in chains}
    both = {}
    for n, tops in _two_leaders(scene, names).items():
        v = joints.value_of(scene, joints.find(scene, n)) if len(tops) > 1 else None
        if v is not None:
            carry = {t.name for x in on.get(n, ()) for t in joints.tops(scene, joints.find(scene, x))} & set(names)
            both[n] = (v, len(carry) > 1 or not carry <= set(tops))
    while True:
        more = core.to_free(chains, follows, set(follows) - set(freed), page)
        for n in more:
            freed[n] = (follows[n], maps[n])
        also = {n for n, (_v, apart) in both.items()
                if n not in freed and (apart or any(x in freed for x in on.get(n, ())))}
        for n in also:
            freed[n] = (None, both[n][0])
        page |= more | also
        if not also:
            break
    baked = {n: (top.name, m) for n, (top, m, _on) in cand.items() if n not in freed}
    return freed, baked


def _two_leaders(scene, names) -> dict:
    """task 0857b: {follower: its joints among ``names``} for the followers more than one of them moves. Each one's
    share is in that joint's own clip, so the page adds them up."""
    from . import joints
    out = {}
    for j in scene.fresing.joints:
        if j.follows and joints.has_more(scene, j):
            tops = [t.name for t in joints.tops(scene, j)]
            if len(tops) > 1 and (mine := [n for n in tops if n in names]):
                out[j.name] = mine
    return out


def _adds_up(scene, j, ids) -> bool:
    """Do the clips of the joints that move ``j`` show it right together? Not when it stops or runs through a curve of
    their sum, nor when more than one of the page's joints – or one that is not its own – also carries it (as
    ``followers_of``: it cannot be freed)."""
    from . import joints
    v = joints.value_of(scene, j)
    if v is None or any(len(inner) > 1 for inner, _f in v.curves):
        return v is None
    x, seen, carry = joints.rides_on(scene, j), set(), set()
    while x is not None and x.name not in seen:
        seen.add(x.name)
        carry |= {t.name for t in joints.tops(scene, x) if t.name in ids}
        x = joints.rides_on(scene, x)
    return not carry or len(carry) == 1 and carry <= {t.name for t in joints.tops(scene, j)}


def _span(m, lo: float, hi: float) -> tuple:
    """(lowest, highest) value of a follower over its top's range."""
    if m.is_table:                                   # (a cam's top lies between two of a few even steps)
        from ..core.follow_curve import Fn
        return Fn(m.xs, m.ys, m.repeat).range_over(lo, hi)
    ys = (float(m(lo)), float(m(hi)))
    return min(ys), max(ys)


def _keys_over(m, lo: float, hi: float) -> tuple:
    """A follower's table for the page; one that repeats (task 0857b): written out over its top's range."""
    if not m.repeat:
        return m.xs, m.ys
    from ..core import follow_curve as FC
    f = FC.Fn(m.xs, m.ys, True)
    a = int(np.floor((lo - f.xs[0]) / f.span))
    n = int(np.floor((hi - f.xs[0]) / f.span)) - a + 1
    if n * len(f.xs) > 4000:                         # (hundreds of turns on one slider: even steps do)
        xs = np.linspace(lo, hi, 4001)
        return xs, f(xs)
    xs, ys = f.rounds(a, n)
    keep = (xs > lo) & (xs < hi)
    return np.concatenate([[lo], xs[keep], [hi]]), np.concatenate([[f(lo)], ys[keep], [f(hi)]])


CHORD = {"ROTATE": np.radians(0.03), "SLIDE": 5e-5}     # a curve and the straight line between two reads differ by this at most


def _reads(kind: str, m, lo: float, hi: float) -> int:
    """How many reads from ``lo`` to ``hi`` draw a follower's curve within ``CHORD``: 72 a round (5° of a cam) or more."""
    n = max(int(np.ceil(72.0 * (hi - lo) / max(float(m.xs[-1] - m.xs[0]), 1e-9))), core.STEPS)
    while n < 7200:
        y = np.asarray(m(np.linspace(lo, hi, 4 * n + 1)), float)
        ends, w = y[::4], np.arange(1, 4) / 4.0
        if max(float(np.abs(y[k::4] - (ends[:-1] * (1.0 - w[k - 1]) + ends[1:] * w[k - 1])).max()) for k in (1, 2, 3)) \
                <= CHORD[kind]:
            break
        n = int(1.5 * n)
    return min(n, 7200)


def _sum_of(scene, value, ids: dict, ranges: dict, current: dict) -> list:
    """``core.sum_value``'s parts of a joint that follows several (``joints.value_of``); a joint that is not on the page
    stands where it is."""
    from . import joints
    out = []
    for p in value.channels():
        at = {n: current.get(n, joints.get_value(joints.find(scene, n))) for n in p.ks}
        e = {"t": [[ids[n], float(k), float(at[n])] for n, k in p.ks.items() if n in ids],
             "c": float(p.c + sum(k * at[n] for n, k in p.ks.items() if n not in ids))}
        if p.fn is not None:
            ends = [[k * v for v in ranges.get(n, (at[n],) * 2)] for n, k in p.ks.items() if n in ids]
            lo, hi = e["c"] + sum(min(x) for x in ends), e["c"] + sum(max(x) for x in ends)
            xs, ys = _keys_over(joints.Map(xs=p.fn.xs, ys=p.fn.ys, repeat=p.fn.repeat), lo, hi)
            e["xs"], e["ys"] = [float(x) for x in xs], [float(y) for y in ys]
        out.append(e)
    return out


def _steps(scene, name: str, lo: float, hi: float, baked: dict) -> int:
    """task 0613a: read values for a joint's clip: ``core.STEPS``, and at least one every 5° of its own turn and of
    each turning follower baked into it (a hoist drum turns ~20 times: with too few reads the chord cuts its turn)."""
    from . import joints
    steps = core.STEPS
    turns = [(name, lambda v: v)] + [(n, m) for n, (top, m) in baked.items() if top == name]
    for n, f in turns:
        j = joints.find(scene, n)
        if j is not None and j.kind == "ROTATE":
            ys = np.atleast_1d(f(np.linspace(lo, hi, 201))) if n != name else np.array([lo, hi])
            steps = max(steps, int(np.ceil(float(np.ptp(ys)) / np.radians(5.0))))
    curves = [(n, m) for n, m in turns[1:]] + [(n, joints.map_from(scene, joints.find(scene, n), name))
                                               for n in _two_leaders(scene, {name})]
    for n, m in curves:                              # task 0857b: a curve's bends (the page draws straight between reads)
        j = joints.find(scene, n)
        if j is not None and joints.has_more(scene, j) and isinstance(m, joints.Map) and m.is_table:
            steps = max(steps, _reads(j.kind, m, lo, hi))
    return steps


@contextmanager
def _freed(scene, fol: dict, current: dict):
    """task 0613a: the followers' couplings muted while the clips are read, each held at its present value; a follower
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
        if name in _FREE:                               # task 0613a: a freed follower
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


def _layer_changes(scene, coils):
    """Sample both ends of each winding change. A uniform hoist clip can miss a whole transition."""
    from . import joints
    out = {}
    for coil in coils:
        if not coil.animation_data:
            continue
        fc = coil.animation_data.drivers.find("scale", index=0)
        if not fc:
            continue
        drum = next((j for j in scene.fresing.joints if j.motion == coil.parent), None)
        table = joints.table_of(drum) if drum else None
        if table is None:
            continue
        # The angle and winding drivers use the same abscissae (joints._table_driver).
        xs, _, k = joints.table_keys(*table)
        ys = np.array([p.co.y for p in fc.keyframe_points])
        if len(xs) == len(ys):
            i = np.flatnonzero(np.diff(ys))
            out[drum.follows] = xs[np.r_[i, i + 1]] / k
    return out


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
    pairs = [(ob, node) for ob, node in job._nodes if not job._drawn.kind(ob) or ob.name in job._bends]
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
    fol, baked = followers_of(scene, set(ranges), obs) if FOLLOWERS else ({}, {})
    for n, (top, m) in fol.items():                     # task 0613a: a follower's range = its map over its top's
        if top is None:                                 # task 0857b: of two joints
            continue
        lo, hi = ranges[top]
        ranges[n] = _span(m, lo, hi)
    ranges.update({n: jmod.reach_of(scene, jmod.find(scene, n), ranges) for n, (top, _m) in fol.items() if top is None})
    names = sorted(ranges, key=lambda n: order.index(n) if n in order else len(order))
    windings = {r["nodes"][-1] for r in job._ropes if "wheels" in r}
    layers = _layer_changes(scene, [ob for ob, node in pairs if node in windings])
    reads = []
    with _held(scene) as current, _freed(scene, fol, current):
        _follow(scene)
        rest = _read(obs)
        reach = np.array([job._reach(ob) for ob in obs])
        for name in names:
            lo, hi = ranges[name]
            vs = core.values(lo, hi, _steps(scene, name, lo, hi, baked))    # task 0613a: a read every 5° of a turn
            if name in layers:
                x = layers[name]
                vs = np.unique(np.r_[vs, x[(x > lo) & (x < hi)]])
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
            t, q, scale = w3.decompose(mats[:, n])
            tr = keys_core.node_track(t, q, scale if node in windings else None, reach=reach[n],
                                      frames=times, packed=job.gltf.compress)
            kept += len(tr.keys)
            for path in ("translation", "rotation", "scale"):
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
    for e in joints_out:                         # task 0613a: a follower names its top joint's id and its map
        if "top" not in e:
            continue
        top, m = e.pop("top")
        if top is None:                           # task 0857b
            e["sum"] = _sum_of(scene, m, ids, ranges, current)
            continue
        if top not in ids:
            e["of"] = -1                              # its top moves no part: never set (stays as in the file)
            continue
        e["of"] = ids[top]
        if m.is_table:
            xs, ys = _keys_over(m, *ranges[top])
            e["xs"], e["ys"] = [float(x) for x in xs], [float(y) for y in ys]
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
    # task 0857a: each clip holds one joint's own motion; two that both move an end of a ball cylinder are put on top of
    # each other by the page, and its aim is then only near (test model: 1 mm at 3° + 3°, 5 at 6° + 6°, 21 at 12° + 12°)
    from . import cylinders
    near = [c.name for c in scene.fresing.cylinders if c.ends == "BALLS" and cylinders.is_valid(c)
            and len([n for n in cylinders.tops_above(scene, c) if n in ids]) > 1]
    if near:
        job.result["lead_near"] = near
    rings = rings_near(scene, set(ids))              # task 0857f
    if rings:
        job.result["lead_rings"] = rings
    two = [n for n, tops in _two_leaders(scene, ids).items()            # task 0857b
           if len(tops) > 1 and n not in fol and not _adds_up(scene, jmod.find(scene, n), ids)]
    if two:
        job.result["lead_two"] = two
    block = {"joints": joints_out, "motions": motions}
    lifts = lift_blocks(scene, put)                  # task 0613a: each multi-crane lift's share bars
    if lifts:
        block["lifts"] = lifts
    job.gltf.doc.setdefault("extras", {})["fr_lead"] = block      # for other viewers (Fresing Viewer)
    return dict(block, t=float(job.lead_time))


def rings_near(scene, names=None) -> list:
    """task 0857f: what holds a closed ring together (names) whose place two or more of the page's sliders share. Each clip
    moves the ring exactly; two on top of each other only nearly. ``names``: the page's joints (None: all the wanted
    lead motions')."""
    from . import joints, lead_motions, loops
    if not loops.active(scene):
        return []
    if names is None:
        names = {j.name for lm in wanted(scene) for j in lead_motions.usable(scene, lm)}
    out = []
    for r in loops.plan(scene).rings:
        tops = {t.name for n in r.lp._used for t in joints.tops(scene, scene.fresing.joints[n])}
        if len(tops & set(names)) > 1:
            out += r.ties
    return out


def lift_blocks(scene, put) -> list:
    """task 0613a: ``ST.lead.lifts`` – one entry per multi-crane lift whose master slider is on the page, its share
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
