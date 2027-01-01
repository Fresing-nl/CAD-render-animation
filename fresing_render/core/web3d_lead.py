"""Lead motions on the web 3D page (task 0310), no Blender: the numbers of the clips and of the page's mixing.

A lead motion (task 0309, ``core/lead_motions.py``) moves joints; the page gets **one glTF clip per joint** the lead
motions use – the parts' places while that joint alone goes from the lowest to the highest value any lead motion gives
it (clip time 0 … 1 s = ``(value − lo) / (hi − lo)``) – and the lead motions' **rows** (joint, values, windows, easing)
as plain data. The page works out each joint's value from the sliders exactly as the app does (``joint_values``, the
same formulas as ``core/lead_motions.values``; a joint in two lead motions takes the value of the one moved last –
0309's rule) and puts the joints' clips together as moves of the world: a joint's move of a part is
``D = M(v) · M0⁻¹`` (M0 = the part's place in the file, the export's pose), the part's place ``D_last · … · D_first · M0``
– exact for joints that ride on joints (a trolley on a boom) when the carrier's move comes last. Which joint carries
which is measured at export (``outer``, both joints set at once in Blender) and handed to the page as one ``apply``
number per joint (``apply_order``).

``mixed`` is the page's sum in plain Python (fr_page.js ``leadPose`` does the same): the tests compare both with Blender.
Why one clip per joint and not per lead motion: two lead motions that share a joint (the crane's "Boom up and out" and
"Boom up") cannot be put together from their own clips – the trolley's place mixes both joints – but from the joints'
clips they can, exactly as in the app; and a joint used by several lead motions is in the file once.
"""

from __future__ import annotations

import numpy as np

from . import lead_motions as lm_core

STEPS = 100                    # joint values read per clip (the keys are thinned afterwards)


def joint_ranges(lms) -> dict:
    """{joint: (lo, hi)}: the lowest and highest value any lead motion gives each joint (rad / m)."""
    out: dict = {}
    for lm in lms:
        for r in lm_core._rows(lm):
            if lm_core.is_child(r):
                continue                  # a child row runs another lead motion: its joints come from that one's rows
            lo, hi = sorted((float(r.v0), float(r.v1)))
            if r.joint in out:
                lo, hi = min(lo, out[r.joint][0]), max(hi, out[r.joint][1])
            out[r.joint] = (lo, hi)
    return out


def values(lo: float, hi: float, steps: int = STEPS) -> np.ndarray:
    """The joint values read for a clip: ``steps`` even steps from lo to hi."""
    if hi - lo < 1e-12:
        return np.array([lo, lo])
    return np.linspace(lo, hi, max(2, int(steps)) + 1)


def clip_time(v, lo: float, hi: float):
    """The clip's time (0 … 1) of a joint value."""
    if hi - lo < 1e-12:
        return np.zeros_like(np.asarray(v, np.float64))
    return np.clip((np.asarray(v, np.float64) - lo) / (hi - lo), 0.0, 1.0)


def far_index(mats: np.ndarray, rest: np.ndarray) -> int:
    """The read value where the parts are furthest from the export's pose (``mats`` (V, N, 4, 4), ``rest``
    (N, 4, 4)): the moment used to measure which of two joints is the carrier."""
    d = np.abs(np.asarray(mats, np.float64) - np.asarray(rest, np.float64)[None]).reshape(len(mats), -1).max(axis=1)
    return int(np.argmax(d)) if len(d) else 0


def delta(m: np.ndarray, m0: np.ndarray) -> np.ndarray:
    """The move of the world that takes a part from ``m0`` to ``m`` (4 x 4, or stacks of them)."""
    return np.asarray(m, np.float64) @ np.linalg.inv(np.asarray(m0, np.float64))


def outer(m0: np.ndarray, ma: np.ndarray, mb: np.ndarray, both: np.ndarray, reach: np.ndarray | None = None) -> int:
    """Which of two joints carries the other on the parts both move: ``m0`` (N, 4, 4) their places in the file, ``ma``
    / ``mb`` with only A / only B moved, ``both`` with both moved (Blender). +1: A is the carrier (applied last),
    -1: B, 0: either order gives the same places. ``reach``: each part's size (m), so a turn counts at its far end."""
    da, db = delta(ma, m0), delta(mb, m0)
    m0 = np.asarray(m0, np.float64)
    both = np.asarray(both, np.float64)
    w = np.ones(len(m0)) if reach is None else np.maximum(np.asarray(reach, np.float64), 1e-3)

    def err(m):
        e_t = np.linalg.norm(m[:, :3, 3] - both[:, :3, 3], axis=1)
        e_r = np.abs(m[:, :3, :3] - both[:, :3, :3]).max(axis=(1, 2)) * w
        return float(np.maximum(e_t, e_r).max(initial=0.0))

    ea, eb = err(da @ db @ m0), err(db @ da @ m0)
    if abs(ea - eb) <= 1e-6 + 1e-4 * min(ea, eb):
        return 0
    return 1 if ea < eb else -1


def apply_order(n: int, carriers: dict, sizes=None) -> list:
    """One ``apply`` number per joint (0 = applied first): ``carriers`` {(i, j): +1 if i carries j, -1 if j carries i};
    a carrier comes after what rides on it. Without a rule (or in a loop of rules) the one moving fewer parts
    (``sizes``) comes first."""
    sizes = list(sizes) if sizes is not None else [0] * n
    after = {i: set() for i in range(n)}              # i must come after these
    for (i, j), s in carriers.items():
        if s > 0:
            after[i].add(j)
        elif s < 0:
            after[j].add(i)
    order: list = []
    left = set(range(n))
    while left:
        ready = [i for i in left if not (after[i] & left)] or list(left)
        i = min(ready, key=lambda k: (sizes[k], k))
        order.append(i)
        left.discard(i)
    out = [0] * n
    for k, i in enumerate(order):
        out[i] = k
    return out


def _pieces(chain: list, ids: dict) -> list:
    """[[page joint, [the joints of the chain that follow it there]]] from the ground up, neighbours put together."""
    out: list = []
    for j in chain:
        i = ids.get(j)
        if i is None:
            continue
        if out and out[-1][0] == i:
            out[-1][1].append(j)
        else:
            out.append([i, [j]])
    return out


def _loops(edges: dict) -> list:
    """The (carrier, rider) pairs of ``edges`` that lie on a loop."""
    to: dict = {}
    for a, b in edges:
        to.setdefault(a, set()).add(b)

    def reach(a):
        seen, todo = set(), [a]
        while todo:
            for x in to.get(todo.pop(), ()):
                if x not in seen:
                    seen.add(x)
                    todo.append(x)
        return seen

    far = {a: reach(a) for a in to}
    return [(a, b) for a, b in edges if a in far.get(b, ())]


def to_free(chains: list, follows: dict, can: set, page: set) -> set:
    """Task 0866a: the followers that need a clip of their own, so that the page's sum (one move per page joint, each
    applied once, in one order) can be right. ``chains``: for every joint the joints that carry it, from the ground up to
    itself; ``follows`` {follower: its top joint}; ``can`` = the followers that may be freed; ``page`` = the joints that
    have a clip already.

    A follower left in its top's clip moves with it in one go. That is wrong where another page joint sits between the two
    on one chain (a car's tie rod: it turns with the wheel's travel, behind the steering, which rides on that same travel),
    and where two chains want the opposite order of the same two. So the follower furthest out is freed – and whatever
    hangs behind it and follows the same top is then beyond a joint of its own, and is freed in the next round."""
    freed: set = set()
    while True:
        ids = {**{f: t for f, t in follows.items()}, **{j: j for j in page}, **{f: f for f in freed}}
        put = [_pieces(c, ids) for c in chains]
        more: set = set()
        for ps in put:
            last: dict = {}
            for n, (i, js) in enumerate(ps):
                if i in last:                    # ``i`` … another joint … ``i`` again
                    if js[0] in can and js[0] not in freed:
                        more.add(js[0])
                    else:
                        more |= {x for x in ps[last[i]][1] if x in can and x not in freed}
                    break
                last[i] = n
        if not more:
            edges: dict = {}
            for ps in put:
                for a in range(len(ps)):
                    for b in range(a + 1, len(ps)):
                        if ps[a][0] != ps[b][0]:
                            e = edges.setdefault((ps[a][0], ps[b][0]), [0, set(), set()])
                            e[0] += 1
                            e[1] |= {x for x in ps[b][1][:1] if x in can and x not in freed}
                            e[2] |= {x for x in ps[a][1] if x in can and x not in freed}
            bad = [edges[e] for e in _loops(edges) if edges[e][1] or edges[e][2]]
            if bad:
                e = min(bad, key=lambda e: (e[0], sorted(e[1] or e[2])))
                more = e[1] or e[2]
        if not more:
            return freed
        freed |= more


def _win(r) -> tuple:
    a = min(max(float(r["start"]), 0.0), 100.0)
    b = min(max(float(r["end"]), 0.0), 100.0)
    return (a, b) if a <= b else (b, a)


def _share(r, pct: float) -> float:
    a, b = _win(r)
    pct = min(max(float(pct), 0.0), 100.0)
    if b - a < 1e-9:
        return 1.0 if pct >= b else 0.0
    return lm_core.ease(r["easing"], (pct - a) / (b - a))


def _kid(motions, r, path):
    """The page's lead motion a child row runs (its index), or None: a loop, a 5th level, a missing one (as
    ``core/lead_motions._child``)."""
    k = r["m"]
    if k in path or len(path) >= lm_core.MAX_DEPTH or not 0 <= k < len(motions):
        return None
    if _reach(motions, k) & set(path):                 # task 0695: it runs one on the way – the whole loop left out
        return None
    return k


def _reach(motions, k) -> set:
    """Every lead motion ``k`` runs at any depth (itself too when it is on a loop) – fr_page.js ``reachOf``."""
    out, todo = set(), [k]
    while todo:
        m = todo.pop()
        for r in motions[m]["rows"]:
            c = r.get("m")
            if c is not None and 0 <= c < len(motions) and c not in out:
                out.add(c)
                todo.append(c)
    return out


def motion_values(motions: list, k: int, pct: float, path=None) -> dict:
    """{joint id: value} lead motion ``k`` gives at slider position ``pct`` – joint rows and child rows (task 0572e;
    fr_page.js ``motionValues``): a child row runs the child over part of its range (``from`` → ``to``, through the
    row's window and easing, rule 1); of two entries for one joint the one whose window started last at or before
    ``pct`` wins (rule 2). Same numbers as ``core/lead_motions.values``."""
    path = (k,) if path is None else path
    contribs = []
    for i, r in enumerate(motions[k]["rows"]):
        a = _win(r)[0]
        if "j" in r:
            contribs.append((a, i, r["j"], r["v0"] + (r["v1"] - r["v0"]) * _share(r, pct)))
            continue
        c = _kid(motions, r, path)
        if c is None:
            continue
        cp = r["from"] + (r["to"] - r["from"]) * _share(r, pct)
        for j, v in motion_values(motions, c, cp, path + (c,)).items():
            contribs.append((a, i, j, v))
    out: dict = {}
    for a, _i, j, v in sorted(contribs, key=lambda c: (c[0], c[1])):
        if j in out and a > pct + 1e-9:
            continue
        out[j] = v
    return out


def child_positions(motions: list, k: int, pct: float, path=None) -> dict:
    """{lead motion index: its own slider %} when ``k`` stands at ``pct`` – the children follow (pick 8; fr_page.js
    ``childPositions``; ``core/lead_motions.child_positions``)."""
    path = (k,) if path is None else path
    entries = []
    for i, r in enumerate(motions[k]["rows"]):
        if "m" not in r:
            continue
        c = _kid(motions, r, path)
        if c is None:
            continue
        a = _win(r)[0]
        cp = r["from"] + (r["to"] - r["from"]) * _share(r, pct)
        entries.append((a, i, c, cp))
        for m, v in child_positions(motions, c, cp, path + (c,)).items():
            entries.append((a, i, m, v))
    out: dict = {}
    for a, _i, m, v in sorted(entries, key=lambda e: (e[0], e[1])):
        if m in out and a > pct + 1e-9:
            continue
        out[m] = v
    return out


def follower_value(entry: dict, v: float) -> float:
    """task 0613a: a follower joint's value from its top joint's (``entry`` = the page's joint entry with ``of``):
    ``k * v + c``, or piecewise straight through ``xs`` / ``ys`` and straight on beyond the ends (``joints.interp``)."""
    if "xs" not in entry:
        return float(entry.get("k", 1.0)) * float(v) + float(entry.get("c", 0.0))
    xs, ys = np.asarray(entry["xs"], float), np.asarray(entry["ys"], float)
    if v <= xs[0]:
        return float(ys[0] + (v - xs[0]) * (ys[1] - ys[0]) / max(1e-12, xs[1] - xs[0]))
    if v >= xs[-1]:
        return float(ys[-1] + (v - xs[-1]) * (ys[-1] - ys[-2]) / max(1e-12, xs[-1] - xs[-2]))
    return float(np.interp(v, xs, ys))


def sum_value(entry: dict, vals: dict) -> float:
    """task 0857b: a joint that follows several at once (``entry["sum"]`` = parts that are added up: ``t`` = [[joint id,
    number, its value in the file], …], ``c``, and a curve ``xs`` / ``ys`` of that sum); one not in ``vals`` stands as in
    the file. fr_page.js ``jointValues`` does the same."""
    out = 0.0
    for p in entry["sum"]:
        v = p["c"] + sum(k * vals.get(i, at) for i, k, at in p["t"])
        out += follower_value(p, v) if "xs" in p else v
    return float(out)


def with_followers(vals: dict, joints: list) -> dict:
    """task 0613a: ``vals`` {joint id: value} plus every follower (an entry with ``of``) whose top joint is set –
    fr_page.js ``jointValues`` does the same after the sliders' values."""
    out = dict(vals)
    for j, e in enumerate(joints or ()):
        if "sum" in e and any(i in vals for p in e["sum"] for i, _k, _at in p["t"]):
            out[j] = sum_value(e, vals)
    for j, e in enumerate(joints or ()):
        if "of" in e and e["of"] in vals:
            out[j] = follower_value(e, vals[e["of"]])
    return out


def joint_values(motions: list, positions: list, used: list) -> dict:
    """{joint id: value} the sliders give (fr_page.js ``jointValues``): ``motions`` = the page's lead motions
    (``rows`` with ``j`` = joint id, or ``m`` = a child), ``positions`` their sliders (%), ``used[k]`` when lead motion
    k was last moved (0: never; higher = later). A joint in several of them takes the value of the one moved last; a
    joint no moved slider names is not set (it stays as in the file)."""
    out: dict = {}
    for k in sorted((k for k in range(len(motions)) if used[k]), key=lambda k: used[k]):
        out.update(motion_values(motions, k, positions[k]))
    return out


def mixed(rest: np.ndarray, places: dict, apply: dict) -> np.ndarray:
    """The parts' places the page shows (fr_page.js ``leadPose``): ``rest`` (N, 4, 4) their places in the file;
    ``places`` {joint id: (N, 4, 4) the places its clip gives at the joint's value, NaN where the clip does not move a
    part}; ``apply`` {joint id: its order}."""
    rest = np.asarray(rest, np.float64)
    out = rest.copy()
    inv = np.linalg.inv(rest)
    for j in sorted(places, key=lambda j: apply[j]):
        c = np.asarray(places[j], np.float64)
        on = ~np.isnan(c[:, 0, 0])
        if on.any():
            out[on] = c[on] @ inv[on] @ out[on]
    return out


def motion_entry(lm, joint_ids: dict, at, ends, kids: dict | None = None) -> dict:
    """A lead motion in the page's settings (``ST.lead.motions``): name, description, seconds, its rows with joint ids,
    the slider position of the export's pose (``at``, None when none fits) and the slider's two end labels.
    Task 0572e: a row that runs another lead motion is ``{"m": k, "from", "to", "start", "end", "easing"}`` with ``k``
    = ``kids[child name]`` (the child's index in the page's list; a child not in ``kids`` is left out); ``"menu":
    false`` when "Show in the menu" is off (it only moves inside another); ``"stops": [{"name", "at"}]`` when it has
    any. A lead motion of joint rows only, with no stops and in the menu, gives exactly what it gave before."""
    kids = kids or {}
    rows = []
    for r in lm_core._rows(lm):
        if lm_core.is_child(r):
            if r.child in kids:
                rows.append({"m": int(kids[r.child]), "from": float(r.child_from), "to": float(r.child_to),
                             "start": float(r.start), "end": float(r.end),
                             "easing": r.easing if r.easing in lm_core.EASINGS else "LINEAR"})
        elif r.joint in joint_ids:
            rows.append({"j": int(joint_ids[r.joint]), "v0": float(r.v0), "v1": float(r.v1), "start": float(r.start),
                         "end": float(r.end), "easing": r.easing if r.easing in lm_core.EASINGS else "SMOOTH"})
    out = {"name": lm.name, "about": getattr(lm, "description", "") or "", "seconds": round(float(lm.seconds), 3),
           "rows": rows, "at": None if at is None else round(float(at), 3), "ends": [str(e) for e in ends]}
    if not getattr(lm, "in_menu", True):
        out["menu"] = False
    stops = sorted(getattr(lm, "stops", None) or (), key=lambda s: float(s.at))
    if stops:
        out["stops"] = [{"name": str(s.name), "at": round(min(max(float(s.at), 0.0), 100.0), 3)} for s in stops]
    return out


def joint_entry(clip: int, lo: float, hi: float, apply: int, kind: str, parts: int) -> dict:
    """A joint in the page's settings (``ST.lead.joints``): its clip, value range, order and kind."""
    return {"clip": int(clip), "lo": float(lo), "hi": float(hi), "apply": int(apply), "kind": str(kind),
            "parts": int(parts)}


# ---------------------------------------------------------------------------
# reading a file back as the page plays it (tests, the PC check)
# ---------------------------------------------------------------------------

def _trs(t, q, s) -> np.ndarray:
    from . import web3d_keys
    m = np.eye(4)
    m[:3, :3] = web3d_keys.rot_matrix(np.asarray(q, np.float64)[None])[0] * np.asarray(s, np.float64)[None, :]
    m[:3, 3] = t
    return m


def file_places(doc: dict, node_ids: list) -> np.ndarray:
    """The places of these nodes as the file holds them (their parent's coordinates), (N, 4, 4)."""
    out = []
    for n in node_ids:
        nd = doc["nodes"][n]
        if "matrix" in nd:
            out.append(np.array(nd["matrix"], np.float64).reshape(4, 4).T)
        else:
            out.append(_trs(nd.get("translation", [0, 0, 0]), nd.get("rotation", [0, 0, 0, 1]),
                            nd.get("scale", [1, 1, 1])))
    return np.array(out)


def clip_places(doc: dict, binary: bytes, clip: int, node_ids: list, t: float) -> np.ndarray:
    """The places a clip gives these nodes at its time ``t`` as three.js plays it, NaN where it does not move one."""
    from . import web3d, web3d_keys
    anim = doc["animations"][clip]
    got: dict = {}
    for c in anim["channels"]:
        smp = anim["samplers"][c["sampler"]]
        kt = web3d.accessor_array(doc, binary, smp["input"])[:, 0].astype(np.float64)
        kv = web3d.accessor_array(doc, binary, smp["output"]).astype(np.float64)
        got.setdefault(c["target"]["node"], {})[c["target"]["path"]] = web3d_keys.played(kt, kv, [t],
                                                                                          c["target"]["path"])[0]
    out = np.full((len(node_ids), 4, 4), np.nan)
    for k, n in enumerate(node_ids):
        if n in got:
            nd = doc["nodes"][n]
            out[k] = _trs(got[n].get("translation", nd.get("translation", [0, 0, 0])),
                          got[n].get("rotation", nd.get("rotation", [0, 0, 0, 1])),
                          got[n].get("scale", nd.get("scale", [1, 1, 1])))
    return out


def page_places(doc: dict, binary: bytes, block: dict, node_ids: list, moves: list) -> np.ndarray:
    """What the page shows these nodes after the slider moves ``moves`` = [(lead motion index, %), …] in that order
    (``block`` = the page's ``ST.lead``)."""
    motions = block["motions"]
    from . import web3d_xview
    moves = web3d_xview.one_view(motions, moves)          # task 0480g: one exploded view at a time
    pos, used = [0.0] * len(motions), [0] * len(motions)
    for n, (k, p) in enumerate(moves):
        pos[k], used[k] = float(p), n + 1
    vals = with_followers(joint_values(motions, pos, used), block["joints"])
    js = block["joints"]
    places = {j: clip_places(doc, binary, js[j]["clip"], node_ids, float(clip_time(v, js[j]["lo"], js[j]["hi"])))
              for j, v in vals.items()}
    return mixed(file_places(doc, node_ids), places, {j: js[j]["apply"] for j in vals})


# ---------------------------------------------------------------------------
# task 0613a: a multi-crane lift's share bars on the page

STATUS = {"green": 0, "amber": 1, "red": 2}


def lift_entry(master: int, xs, bars: list, tol_t: float = 0.05) -> dict:
    """The page's ``ST.lead.lifts`` item of one multi-crane lift: ``master`` = its master's index in
    ``ST.lead.motions``, ``xs`` (%) and ``bars`` [{crane: (share kg, use 0–1 or nan, rope °, status)}] from the
    lift's table (``lifting_multi_table._BARS``). Thinned: a sample stays where the straight line between the kept
    ones would show a share more than ``tol_t`` off (the lift-off ramp, the hand-over); shares in t to 10 kg,
    use in ‰, rope in 0.01°; the page draws the bars by straight lines between them, status from the nearer sample
    (``lift_at`` = its twin)."""
    xs = np.asarray(xs, float)
    cranes = list(bars[0]) if bars else []
    def cols(i):                                     # every column in units of its own tolerance
        r = []
        for c in cranes:
            kg, use, deg, _st = bars[i][c]
            r += [kg / 1000.0 / tol_t, (use if np.isfinite(use) else 0.0) / 0.005, deg / 0.05]
        return r
    idx = set(_thin(xs, np.array([cols(i) for i in range(len(xs))]), 1.0))
    for c in cranes:                                 # where a status changes: both sides kept
        idx |= {i for i in range(1, len(xs)) if bars[i][c][3] != bars[i - 1][c][3]} | \
               {i - 1 for i in range(1, len(xs)) if bars[i][c][3] != bars[i - 1][c][3]}
    idx = sorted(idx)
    out = {"m": int(master), "cranes": cranes, "x": [round(float(xs[i]), 2) for i in idx]}
    for c in cranes:
        out.setdefault("t", []).append([round(bars[i][c][0] / 1000.0, 2) for i in idx])
        out.setdefault("use", []).append([None if not np.isfinite(bars[i][c][1]) else int(round(bars[i][c][1] * 1000))
                                          for i in idx])
        out.setdefault("deg", []).append([round(float(bars[i][c][2]), 2) for i in idx])
        out.setdefault("st", []).append("".join(str(STATUS.get(bars[i][c][3], 0)) for i in idx))
    return out


def _thin(xs, ys, tol: float) -> list:
    """Indexes kept so that the straight line between them is within ``tol`` of every ``ys`` row (Douglas–Peucker
    on each column at once)."""
    keep, todo = {0, len(xs) - 1}, [(0, len(xs) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        u = (xs[a + 1:b] - xs[a]) / max(1e-12, xs[b] - xs[a])
        line = ys[a] + (ys[b] - ys[a]) * u[:, None]
        off = np.abs(ys[a + 1:b] - line).max(axis=1)
        k = int(np.argmax(off))
        if off[k] > tol:
            m = a + 1 + k
            keep.add(m)
            todo += [(a, m), (m, b)]
    return sorted(keep)


def lift_at(entry: dict, pct: float) -> list:
    """[(crane, share t, share of the load 0–1, use 0–1 or None, rope °, status 0/1/2)] at ``pct`` – what the page's
    bars show (fr_player.js does the same)."""
    xs = entry["x"]
    i = int(np.clip(np.searchsorted(xs, pct), 1, len(xs) - 1))
    a, b = xs[i - 1], xs[i]
    u = 0.0 if b - a < 1e-12 else min(max((pct - a) / (b - a), 0.0), 1.0)
    rows = []
    for k, c in enumerate(entry["cranes"]):
        t = entry["t"][k][i - 1] + (entry["t"][k][i] - entry["t"][k][i - 1]) * u
        ua, ub = entry["use"][k][i - 1], entry["use"][k][i]
        use = None if ua is None or ub is None else (ua + (ub - ua) * u) / 1000.0
        g = entry["deg"][k][i - 1] + (entry["deg"][k][i] - entry["deg"][k][i - 1]) * u
        rows.append([c, t, use, g, int(entry["st"][k][i - 1 if u < 0.5 else i])])
    total = sum(max(r[1], 0.0) for r in rows) or 1.0
    return [(c, t, max(t, 0.0) / total, use, g, s) for c, t, use, g, s in rows]
