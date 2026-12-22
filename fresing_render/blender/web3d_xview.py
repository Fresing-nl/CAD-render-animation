"""Exploded views as sliders on the web 3D page (task 0480g, pick P3): one glTF clip per view, read in Blender.

For every exploded view of the project its plan is worked out (``xviews.plan_of``, with each piece's part of the
slider – a realistic take-apart's rounds) and the pieces are put at the shares where a part of the slider starts or ends
(``core/web3d_xview.moments``) as ``xviews.show`` puts them, and every plain part's place is read. A view shown in the
app when the page is made is set aside first: every plan is worked out with the model at its CAD places (a cylinder's
frames turn with the pieces a view moves, so a plan worked out with another view standing comes out different), and
each view's clip starts from the CAD places, as the app shows one view at a time. A part that ever stands elsewhere than in the file gets a track in the view's clip (thinned by
``web3d_keys.node_track``); a part the view does not move gets none. Afterwards the app shows what it showed before
(the view then shown at its %, else none) – nothing of the project changes (``xviews.show`` writes no choice).

``read`` adds the views to the page's block of the lead motions (``web3d_lead.read``) – the page plays both alike –
and to the file's ``extras.fr_lead``; each clip's ``extras.fr_xview`` holds the view's name.
"""

from __future__ import annotations

import time

import bpy
import numpy as np

from ..core import web3d as w3
from ..core import web3d_keys as keys_core
from ..core import web3d_xview as core
from ..core import xviews as X

STATS: dict = {}


def _read(obs: list) -> np.ndarray:
    return np.array([np.array(ob.matrix_world) for ob in obs], np.float64)


def _keep(ob) -> tuple:
    """``ob``'s own transform channels (setting ``matrix_basis`` back would round them by a float32 step)."""
    return (ob, ob.location.copy(), ob.rotation_mode, ob.rotation_euler.copy(), ob.rotation_quaternion.copy(),
            ob.rotation_axis_angle[:], ob.scale.copy())


def _put(k) -> None:
    ob, loc, mode, eul, quat, aa, scale = k
    try:
        ob.location, ob.rotation_mode, ob.rotation_euler, ob.rotation_quaternion = loc, mode, eul, quat
        ob.rotation_axis_angle, ob.scale = aa, scale
    except ReferenceError:
        pass


def place(pieces, share: float) -> None:
    """The pieces at ``share`` of the slider, as ``xviews.show`` puts them (a piece hung on a cylinder's frame twice:
    that frame turns once the others stand) – without ``show``'s book-keeping, the app's view is put back after."""
    from . import xviews
    hung = []
    for ob, off, w, sp in pieces:
        ob.matrix_basis = xviews.placed(ob, off, X.share_at(w, share), sp)
        if xviews._conj(ob) is not None:
            hung.append((ob, off, w, sp))
    bpy.context.view_layer.update()
    if hung:
        for ob, off, w, sp in hung:
            ob.matrix_basis = xviews.placed(ob, off, X.share_at(w, share), sp)
        bpy.context.view_layer.update()


def _clip(job, pairs, rest, cad, reach, view, times, mats, now):
    """The view's clip from the places read: (clip, parts moved, name, kind, at %, keys) or None.

    ``rest`` = the parts' places in the file (the view shown in the app stands in them), ``cad`` = with no view shown,
    ``mats`` = this view's places from the CAD places. The page puts a clip's move of the world ``M(s) · rest⁻¹`` on
    the file's places: the view shown in the app gets its places as they are (at 0 % its move takes that view away),
    every other view ``P(s) · cad⁻¹ · rest`` – its own move from the CAD places. The page shows one view at a time
    (moving one puts the others at 0 %, as the app does), so the two add up to the view's places."""
    from . import web3d_lead
    moved = np.abs(mats - cad[None]).max(axis=(0, 2, 3)) > 1e-6
    shown = now is not None and now[0] == view.name and now[1] > 0.0
    if not shown:
        mats = mats @ np.linalg.inv(cad)[None] @ rest[None]
    tracks, kept = [], 0
    for n in np.where(moved)[0]:
        _ob, node = pairs[n]
        web3d_lead._trs(job.gltf.doc["nodes"][node], rest[n])
        t, q, _s = w3.decompose(mats[:, n])
        tr = keys_core.node_track(t, q, None, reach=reach[n], frames=times, packed=job.gltf.compress)
        kept += len(tr.keys)
        for path in ("translation", "rotation"):               # rotation: where a piece turns (0480j's unscrewing)
            if path in tr.paths:
                tracks.append((node, path, tr.paths[path][0], "LINEAR", times[tr.keys], tr.how(path)))
    if not tracks:
        return None
    n_clips = sum(1 for a in job.gltf.doc.get("animations", []) if "fr_xview" in a.get("extras", {}))
    label = f"Exploded view {n_clips + 1}" if job.hide_names else view.name
    clip = job.gltf.animation(label, times, tracks)
    job.gltf.doc["animations"][clip]["extras"] = {"fr_xview": view.name}      # a view's name is no part name
    at = now[1] if now is not None and now[0] == view.name else 0.0
    return clip, int(moved.sum()), view.name, view.kind, at, kept


def read(job, block: dict | None) -> dict | None:
    """Adds one clip per exploded view to ``job.gltf`` and returns the page's block with the views in it (``block``
    as ``web3d_lead.read`` gave it, None when the project has no lead motion)."""
    from . import xview_client, xviews
    scene = job.scene
    views = list(getattr(scene.fresing, "exploded_views", []))
    if not views:
        return block
    pairs = [(ob, node) for ob, node in job._nodes if not job._drawn.kind(ob) or ob.name in job._bends]
    obs = [ob for ob, _n in pairs]
    if not obs:
        return block
    t0 = time.perf_counter()
    now = xview_client._now(scene)
    bpy.context.view_layer.update()
    rest = _read(obs)
    reach = np.array([job._reach(ob) for ob in obs])
    out, reads = [], 0
    mdl = xviews.model(scene)
    kept_S = {k: (dict(xviews._S[k]) if isinstance(xviews._S.get(k), dict) else xviews._S.get(k))
              for k in ("plan", "key", "touched", "put", "stand", "windows", "spins", "view", "shown")}
    kept_b = [_keep(mdl.by_uid[uid]) for uid in xviews._S["touched"] if uid in mdl.by_uid]
    xviews.reset(scene)                                # every plan worked out with the model at its CAD places
    xviews._S["plan"] = None
    bpy.context.view_layer.update()
    cad = _read(obs)
    try:
        plans = []
        for view in views:
            wins: dict = {}
            spins: dict = {}
            plan = xviews.plan_of(scene, view, wins, spins)   # the active view: the plan the app keeps (what it shows)
            pieces = [(mdl.by_uid[uid], off, wins.get(uid), spins.get(uid)) for uid, (off, _why) in plan.items()
                      if uid in mdl.by_uid and float(off.length) > 1e-9]
            hung = any(xviews._conj(ob) is not None for ob, _o, _w, _s in pieces)
            turning = [(wins.get(uid), sp[2]) for uid, sp in spins.items() if uid in plan]
            plans.append((view, pieces, core.moments((wins.get(uid) for uid in plan), even=core.EVEN if hung else 0,
                                                     turning=turning)))
        for k, (view, pieces, times) in enumerate(plans):
            if not pieces:
                continue
            job.text = f"Exploded views: {k + 1} of {len(views)}"
            bases = [_keep(ob) for ob, _o, _w, _s in pieces]
            mats = np.empty((len(times), len(obs), 4, 4))
            try:
                for i, s in enumerate(times):
                    place(pieces, float(s))
                    mats[i] = _read(obs)
                    reads += 1
            finally:
                for k in bases:
                    _put(k)
                bpy.context.view_layer.update()
            out.append(_clip(job, pairs, rest, cad, reach, view, times, mats, now))
    finally:                                           # the app exactly as it was: the places, the kept plan
        for k in kept_b:
            _put(k)
        xviews._S.update(kept_S)
        xviews._S["batch"]["key"] = None
        bpy.context.view_layer.update()
    out = [x for x in out if x is not None]
    kept = sum(x[5] for x in out)
    out = [x[:5] for x in out]
    STATS.update(seconds=time.perf_counter() - t0, reads=reads, keys=kept, views=len(out))
    if not out:
        return block
    job.result["xviews"] = len(out)
    job.result["xview_keys"] = kept
    merged = core.merge({k: v for k, v in block.items() if k != "t"} if block is not None else None, out,
                        float(job.lead_time))
    merged.pop("t", None)
    job.gltf.doc.setdefault("extras", {})["fr_lead"] = merged       # for other viewers (Fresing Viewer)
    return dict(merged, t=float(job.lead_time))
