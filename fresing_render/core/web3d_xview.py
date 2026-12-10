"""Exploded views as sliders on the web 3D page (task 0480g, the owner's pick P3 of study 0480), no Blender.

An exploded view (``core/xviews.py``) moves its pieces from their CAD places (0 %) to the view's (100 %); in a
realistic take-apart each piece in its own part of the slider (task 0480i). On the page a view is played exactly like
a lead motion (task 0310, ``core/web3d_lead.py``): it gets **one glTF clip** – one translation track per part that
moves (a rotation track too once a piece turns: 0480j's unscrewing reaches the page through the same read) – and the
page's settings get a "joint" of its own (``kind`` "XVIEW", value 0 … 1 = the slider's share, clip time 0 … 1 s) and a
"motion" with one LINEAR row over the whole slider, so the page's sliders, ▶, links and mixing need nothing new.

Where the clip has keys (``moments``): every share where a piece's part of the slider starts or ends – between them
every part moves in a straight line (a piece's place is ``T(offset x share) @ rest``, sub-assemblies add up), so
LINEAR keys there give the view exactly – except a piece hung on a cylinder's frame, which turns with the pins the view
moves: then ``EVEN`` even steps too. A view's joint is applied **first** (``apply`` below every joint of the lead
motions): its offsets are in the pieces' parents' frames, which the joints then turn.
"""

from __future__ import annotations

import numpy as np

MOMENTS_MAX = 400            # more different window ends than this: even steps (the keys are thinned afterwards)
EVEN = 24                    # even steps where a piece hangs on a cylinder's frame (a turn, not a straight line)
SECONDS = 4.0                # ▶ on the page: together → apart in this time
ENDS = ["Together", "Apart"]


def moments(windows, cap: int = MOMENTS_MAX, even: int = 0, turning=()) -> np.ndarray:
    """The shares (0 … 1, sorted) the clip is read at: 0, 1, every window's start and end, and ``even`` even steps (a
    piece hung on a cylinder's frame turns with the pins the view moves – not in a straight line; the keys are thinned
    afterwards, so a straight track keeps its two). ``turning`` = (window, Thread) of each screw or nut that
    turns out (task 0480j): ``unscrew.STEPS_PER_TURN`` keys per turn while it turns (never half a turn between two
    keys); they are not capped (a cap would put the turns' keys too far apart)."""
    from . import unscrew
    pts = {0.0, 1.0} | {round(i / even, 6) for i in range(1, even)} if even > 1 else {0.0, 1.0}
    spun = set()
    for w, th in turning:
        spun.update(round(x, 6) for x in unscrew.key_shares(w, th))
    for w in windows:
        if w is None:
            continue
        for x in w:
            pts.add(min(1.0, max(0.0, round(float(x), 6))))
    out = np.array(sorted(pts), np.float64)
    if len(out) > cap + 1:
        out = np.linspace(0.0, 1.0, cap + 1)
    if spun:
        out = np.array(sorted(set(out.tolist()) | spun), np.float64)
    return out


def joint_entry(clip: int, apply: int, parts: int) -> dict:
    """The view's "joint" in the page's settings (``ST.lead.joints``): value = the slider's share."""
    return {"clip": int(clip), "lo": 0.0, "hi": 1.0, "apply": int(apply), "kind": "XVIEW", "parts": int(parts)}


def one_view(motions: list, moves: list) -> list:
    """The page's rule for the views (fr_page.js ``setMotion``), as the app has it: moving a view's slider first puts
    every other view at 0 %. ``moves`` = [(motion index, %), …] in the order the sliders moved; returns them with the
    other views' 0 % put in front of each view's move."""
    out = []
    for k, p in moves:
        if motions[k].get("xview"):
            out += [(i, 0.0) for i, m in enumerate(motions) if i != k and m.get("xview")]
        out.append((k, p))
    return out


def about(kind: str) -> str:
    if kind == "REALISTIC":
        return "Exploded view: the pieces leave one round after another"
    return "Exploded view: the pieces move apart"


def view_entry(name: str, joint: int, kind: str, at: float = 0.0) -> dict:
    """The view's "motion" in the page's settings (``ST.lead.motions``): one row over the whole slider."""
    return {"name": str(name), "about": about(kind), "seconds": SECONDS,
            "rows": [{"j": int(joint), "v0": 0.0, "v1": 1.0, "start": 0.0, "end": 100.0, "easing": "LINEAR"}],
            "at": round(float(min(max(at, 0.0), 100.0)), 3), "ends": list(ENDS), "xview": str(name)}


def merge(block: dict | None, views: list, t: float) -> dict | None:
    """The page's block with the views added: ``views`` = [(clip, parts, name, kind, at %)]. Their joints come after
    the lead motions' (ids go on), applied first (``apply`` below theirs; the view shown when the page was made – ``at``
    above 0 – before the others: at 0 % its clip takes it off the file's places); their motions after the lead
    motions. The page shows one view at a time: moving a view's slider puts the other views at 0 % (``one_view``)."""
    if not views:
        return block
    out = dict(block) if block is not None else {"joints": [], "motions": [], "t": float(t)}
    joints = list(out.get("joints", []))
    motions = list(out.get("motions", []))
    first = min([int(j["apply"]) for j in joints], default=0)
    rank = {k: r for r, k in enumerate(sorted(range(len(views)), key=lambda k: (views[k][4] <= 0.0, k)))}
    for k, (clip, parts, name, kind, at) in enumerate(views):
        jid = len(joints)
        joints.append(joint_entry(clip, first - len(views) + rank[k], parts))
        motions.append(view_entry(name, jid, kind, at))
    out["joints"], out["motions"] = joints, motions
    return out
