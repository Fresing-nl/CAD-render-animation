"""Task 0504: slings round a part in the hang – the wrap ends as the hang solver's legs, solved until the wraps settle.

A wrap end gives the solver (``core/lifting_hang``) what a lift point gives it today: a point on the load (rest
coordinates) and a leg length. A choke: the choke point, and the sling's length less what lies round the part. A
basket: a point on the part's middle line in the sling's plane (the basket hangs like a rope over a pulley there) with
the length that puts the basket's two legs exactly as long as the sling allows. As the load comes to rest the legs'
directions change, so the wraps are worked out again in the load's own frame and the load solved again (2–4 rounds,
till the points move less than 1 mm). Only the legs between the part and the hook change per frame of a lift; the wrap
rides with the part.
"""

from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

import wrap as W                                         # noqa: E402
from fresing_render.core import lifting_hang as HG       # noqa: E402

G = 9.80665
# sling kinds (invented numbers in public ranges): drawn diameter / band width, loaded thickness, kg/m
COLOURS = {1: "violet", 2: "green", 3: "yellow", 4: "grey", 5: "red", 6: "brown", 8: "blue", 10: "orange"}


def round_sling(wll_t: float, length: float):
    d = (28 + 6 * wll_t) / 1000.0                       # task 0232's rule for the round sling's drawn diameter
    return {"kind": "round_sling", "wll": wll_t * 1000.0, "length": length, "d": d, "thickness": 0.5 * d,
            "width": d, "colour": COLOURS.get(int(round(wll_t)), "orange"), "kgm": 0.12 + 0.14 * wll_t}


def web_sling(wll_t: float, length: float):
    w = 0.030 * wll_t                                   # makers: about 30 mm of width per tonne (duplex)
    return {"kind": "web_sling", "wll": wll_t * 1000.0, "length": length, "d": 0.007, "thickness": 0.007,
            "width": w, "eye": max(0.25, min(0.45, 3.2 * w)), "colour": COLOURS.get(int(round(wll_t)), "orange"),
            "kgm": 0.35 * wll_t}


def chain_sling(d_mm: float, wll_t: float, length: float, grade: int = 8):
    d = d_mm / 1000.0
    return {"kind": "chain", "wll": wll_t * 1000.0, "length": length, "d": d, "thickness": 1.35 * d * 0 + 3.35 * d,
            "width": 3.35 * d, "grade": grade, "kgm": 0.022 * d_mm ** 2}


@dataclass
class End:
    """A 'Round a part' end: the part (its mesh, rest), the spot clicked, the hitch, the sling."""
    name: str
    V: np.ndarray
    T: np.ndarray
    spot: np.ndarray
    hitch: str                      # "choke" | "basket"
    sling: dict
    double: bool = False
    turn_deg: float = 0.0
    choke_at: float | None = None   # where the choke point was put (None: towards the hook)
    held: float | None = None       # where the choke settled in the first round: friction holds it there afterwards
    protected: bool = False
    top: object = None              # None: the crane hook; or a fixed world point (a spreader's hook)
    sec: object = None
    curve: object = None
    wrap: object = None
    point: np.ndarray = None        # rest: the point the solver's leg ends at
    leg_length: float = 0.0
    points: list = None             # rest: the solver's legs' bottoms (a basket: its two tangent points)
    lengths: list = None
    timings: dict = field(default_factory=dict)


def prepare(e: End) -> None:
    t = time.perf_counter()
    e.sec = W.section(e.V, e.T, e.spot, None, e.turn_deg)
    t1 = time.perf_counter()
    e.curve = W.Curve(e.sec.hull, e.sling["thickness"] / 2 if e.sling["kind"] != "chain" else e.sling["d"] * 1.7)
    e.timings["section"] = t1 - t
    e.timings["curve"] = time.perf_counter() - t1


def _wrap_len(w) -> float:
    P = w.path
    return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def place_end(e: End, hook_rest) -> None:
    """The wrap for a leg pulling towards ``hook_rest`` (the hook as seen in the load's rest frame)."""
    t = time.perf_counter()
    h2 = e.sec.to2(hook_rest)[0]
    turns = 2 if e.double else 1
    if e.hitch == "basket":
        # the basket point: on the curve's middle; the leg's length so that the basket's two legs are as long as the
        # sling allows (the length of the wrap with the hook at distance D, solved for D)
        c = e.curve.P.mean(axis=0)
        u = h2 - c
        u /= np.linalg.norm(u)
        extra = (turns - 1) * e.curve.length
        lo, hi = 1e-3, 50.0
        for _ in range(60):
            D = 0.5 * (lo + hi)
            w = W.basket(e.curve, c + u * (max(D, 1e-3) + np.ptp(e.curve.P, axis=0).max()))
            L = _wrap_len(w) + extra
            if L > e.sling["length"]:
                hi = D
            else:
                lo = D
        D = 0.5 * (lo + hi) + np.ptp(e.curve.P, axis=0).max()
        hk2 = c + u * D
        e.wrap = W.basket(e.curve, hk2)
        # the solver gets the basket's two legs (hook -> each tangent point), each as long as it is with the sling's
        # whole length used: a basket that does not slide round the part (friction) – its legs share the load
        hk3 = e.sec.to3(hk2)[0]
        e.points = [e.sec.to3(q)[0] for q in e.wrap.legs]
        e.lengths = [float(np.linalg.norm(hk3 - q)) for q in e.points]
        # the hook seen in the plane can lie off the plane (along the part): keep the legs' lengths from the real hook
        off = float((hook_rest - e.sec.origin) @ e.sec.n)
        e.lengths = [math.sqrt(L * L + off * off) for L in e.lengths]
        e.point = e.sec.to3(c)[0]
        e.leg_length = D
    else:
        at = e.choke_at if e.choke_at is not None else e.held
        e.wrap = W.choke(e.curve, h2, at, mu=W.MU[e.sling["kind"]], turns=turns)
        if e.held is None:
            # once the choke is pulled tight it does not slide round again as the load turns a little (friction):
            # without this a choke on a round part is neutral and the rounds wander (6 rounds, the pipe rolled 9°)
            c0 = e.curve.P.mean(axis=0)
            q = e.wrap.legs[0] - c0
            e.held = math.degrees(math.atan2(q[1], q[0]))
        loop = e.wrap.path[:-1]                         # C round and back to C
        lw = float(np.linalg.norm(np.diff(loop, axis=0), axis=1).sum()) + (turns - 1) * e.curve.length
        e.point = e.sec.to3(e.wrap.legs[0])[0]
        e.leg_length = e.sling["length"] - lw
        e.points, e.lengths = [e.point], [e.leg_length]
        if e.leg_length <= 0.05:
            raise ValueError(f"Sling {e.name} is too short to go round the part: it needs at least "
                             f"{lw + 0.05:.2f} m.")
    e.timings["wrap"] = e.timings.get("wrap", 0.0) + time.perf_counter() - t


@dataclass
class Result:
    hang: object
    ends: list
    rounds: int
    ratings: list
    seconds: float


def solve(ends, mass: float, cog, hook, max_rounds: int = 6, tol: float = 1e-3) -> Result:
    """Hang a load from its wrap ends. ``hook``: the crane hook (world) for ends without their own ``top``."""
    t0 = time.perf_counter()
    for e in ends:
        if e.sec is None:
            prepare(e)
    hook = np.asarray(hook, float)
    pose = np.eye(4)
    prev = None
    h = None
    for rnd in range(1, max_rounds + 1):
        Pi = np.linalg.inv(pose)
        for e in ends:
            top = hook if e.top is None else np.asarray(e.top, float)
            place_end(e, (Pi @ np.r_[top, 1.0])[:3])
        pts = np.array([q for e in ends for q in e.points])
        legs, owner = [], []
        for e in ends:
            for i, (q, L) in enumerate(zip(e.points, e.lengths)):
                nm = e.name if len(e.points) == 1 else f"{e.name}{i + 1}"
                legs.append(HG.Leg(nm, None if e.top is None else HG.fixed(e.top), (0, q), L))
                owner.append(e)
        h = HG.solve([HG.Body(mass, tuple(cog))], legs, hook)
        pose = np.asarray(h.poses[0])
        if prev is not None and float(np.max(np.linalg.norm(pts - prev, axis=1))) < tol:
            break
        prev = pts
    ratings = []
    R = pose[:3, :3]
    for e in ends:
        mine = [lg for lg, o in zip(h.legs, owner) if o is e]
        cs = W.corners(e.sec.hull)
        lo, hi = e.wrap.contact
        touched = [c for c in cs if _on_arc(c, lo, hi, e)]
        n_w = R @ e.sec.n
        leans = []
        for lg in mine:
            v = (lg.top - lg.bottom) / max(1e-12, np.linalg.norm(lg.top - lg.bottom))
            leans.append(math.degrees(math.asin(min(1.0, abs(float(v @ n_w))))))
        lean = max(leans)
        force = sum(float(lg.force) for lg in mine) / G
        betas = [lg.angle for lg in mine]
        if e.hitch == "basket":
            rr = W.rate_wrap(e.sling["kind"], e.sling["wll"], "basket", betas, contact_corners=touched,
                             thickness=e.sling["thickness"], chain_d=e.sling["d"], round_load=_round(cs),
                             double=e.double, lean_deg=lean, protected=e.protected)
            strand = max(float(lg.force) for lg in mine) / G
        else:
            rr = W.rate_wrap(e.sling["kind"], e.sling["wll"], "choke", betas, e.wrap.choke_angle, touched,
                             e.sling["thickness"], e.sling["d"], double=e.double, lean_deg=lean,
                             protected=e.protected)
            strand = force
        ratings.append((e.name, rr, force, strand, betas, lean))
    return Result(h, ends, rnd, ratings, time.perf_counter() - t0)


def _round(cs) -> bool:
    return any(c.turn > math.radians(300) for c in cs) or (len(cs) <= 2 and sum(c.turn for c in cs) > 5.5)


def _on_arc(c, lo, hi, e) -> bool:
    """Is the corner where the sling lies (its point near the contact arc)?"""
    pts, _ = e.curve.arc(lo, hi)
    return float(np.min(np.linalg.norm(pts - c.at, axis=1))) < e.curve.r * 1.5 + 0.02


def world_path(e: End, pose, top) -> np.ndarray:
    """The sling's middle line in the world for drawing (the wrap moved with the load + its legs to ``top``)."""
    turns = 2 if e.double else 1
    pitch = e.sling["width"] * 1.15
    pts = W.to_world(e.sec, e.wrap, np.zeros(3), turns, pitch)
    if e.hitch == "basket":
        body = pts[1:-1]
    else:
        body = pts[:-1]
    M = np.asarray(pose, float)
    bw = body @ M[:3, :3].T + M[:3, 3]
    top = np.asarray(top, float)
    if e.hitch == "basket":
        return np.vstack([top, bw, top])
    return np.vstack([bw, top])
