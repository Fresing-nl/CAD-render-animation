"""Vessels that sail and things that float on the web 3D page (task 0844b), no Blender: the page's ``sail`` block – what is
in it, how it is thinned and read back. ``web/fr_sail.js`` is the twin of ``matrix`` (``tests/test_web3d_sail.py`` compares them).

Everything on the page hangs in a **group** that the page moves as one piece: a node's ``fr_vm`` names it, no name = the main
group. The parts' own places in the file are those of a still sea with every vessel where it was put; a group's matrix M(t)
puts them where the app has them at that moment of the film.

* a vessel k has three, all from one set of keys: with her (``group(k, "")``), level (heave, no roll and pitch) and still on
  her (her way alone). Vessel 0 is the page's main one: ``""``, ``LEVEL``, ``S0``; the others ``R1``, ``L1``, ``S1`` …
* a floating thing i: ``F0``, ``F1`` … – before it is let go it goes with ``with`` (the ship of the crane that holds it),
* ``STILL``: the world.

``block`` = {``fps``, ``n`` frames (key k is at k / fps s of the film), ``title``, ``follow`` (the vessel the view goes with at
the start, -1 none), ``far``, ``ships``: [{name, sails, long, pivot, psi, live (heave, roll and pitch where she was put, sums of
sines), way (x, y, turn), ride (heave, roll, pitch)}], ``floats``: [{with, from, c, d, q}],
``mid`` (the middle of the drawn waves, as the app's camera sets it, or nothing)}. A table of keys is {``k``: frame steps, ``v``:
[per column the steps from key to key, whole numbers of ``s``]}."""

from __future__ import annotations

import math

import numpy as np

from .web3d_env import channel, vessel_matrix
from .web3d_film import _quat_of
from .web3d_keys import rot_matrix, slerp_flat, unit
from .web3d_tubes import thin

WAY_TOL = 0.002                      # m a vessel may be beside her line between two keys
RIDE_TOL = 0.002                     # m … up and down at her ends
FLOAT_TOL = 0.002                    # m a floating thing's far end may be off
MID_TOL = 1.0                        # m the middle of the drawn waves
STEP_M = 2e-4                        # the whole numbers' steps: m …
STEP_A = 5e-6                        # … rad
STEP_Q = 1e-5
ONE = np.eye(4)


def group(k: int, mode: str = "") -> str:
    """The name of vessel ``k``'s group for a mark ("" with her, LEVEL, STILL)."""
    if k == 0 and mode in ("", "LEVEL"):
        return mode
    return {"": "R", "LEVEL": "L", "STILL": "S"}[mode] + str(k)


def read_group(name: str) -> tuple[str, int]:
    """(R | L | S | F | the world "", number)."""
    if name == "STILL":
        return "", 0
    if name in ("", "LEVEL"):
        return ("R" if name == "" else "L"), 0
    return name[0], int(name[1:])


# ---------------------------------------------------------------------------
# tables of keys
# ---------------------------------------------------------------------------

def table(values, steps, tols) -> dict:
    """``values`` (frames, columns) thinned: between two kept frames a straight blend is within ``tols`` everywhere."""
    v = np.asarray(values, np.float64)
    steps, tols = np.asarray(steps, np.float64), np.asarray(tols, np.float64)
    q = np.round(v / steps).astype(np.int64)
    r = q * steps

    def error(a, b, i):
        w = ((i - a) / np.maximum(b - a, 1))[:, None]
        return (np.abs(r[a] * (1 - w) + r[b] * w - v[i]) / tols).max(axis=1)
    keys = np.zeros(1, int) if np.ptp(v, axis=0).max(initial=0.0) == 0.0 or len(v) < 2 else thin(len(v), error)
    if len(keys) == 2 and np.array_equal(q[keys[0]], q[keys[1]]):
        keys = keys[:1]
    return {"k": np.diff(keys, prepend=0).tolist(), "s": [float(s) for s in steps],
            "v": [np.diff(q[keys, c], prepend=0).tolist() for c in range(v.shape[1])]}


def quat_table(pos, quat, reach: float) -> tuple[dict, dict]:
    """(places, turns) on the same kept frames: a point ``reach`` m from the middle stays within ``FLOAT_TOL``."""
    pos, q = np.asarray(pos, np.float64), unit(np.array(quat, np.float64))
    pi, qi = np.round(pos / STEP_M).astype(np.int64), np.round(q / STEP_Q).astype(np.int64)
    pr, qr = pi * STEP_M, unit(qi * STEP_Q)

    def error(a, b, i):
        w = (i - a) / np.maximum(b - a, 1)
        ep = np.linalg.norm(pr[a] * (1 - w)[:, None] + pr[b] * w[:, None] - pos[i], axis=1)
        s = unit(slerp_flat(qr[a], qr[b], w))
        turn = 2.0 * np.linalg.norm(s - q[i] * np.sign((s * q[i]).sum(axis=1))[:, None], axis=1)
        return (ep + reach * turn) / FLOAT_TOL
    keys = thin(len(pos), error)
    if len(keys) == 2 and np.array_equal(pi[keys[0]], pi[keys[1]]) and np.array_equal(qi[keys[0]], qi[keys[1]]):
        keys = keys[:1]
    k = np.diff(keys, prepend=0).tolist()
    return ({"k": k, "s": [STEP_M] * 3, "v": [np.diff(pi[keys, c], prepend=0).tolist() for c in range(3)]},
            {"k": k, "s": [STEP_Q] * 4, "v": [np.diff(qi[keys, c], prepend=0).tolist() for c in range(4)]})


def at(tab: dict, x: float) -> tuple[np.ndarray, np.ndarray, float]:
    """(values of the kept frame before, after, the share of the later one) at frame ``x``."""
    k = np.cumsum(tab["k"])
    v = np.array([np.cumsum(c) for c in tab["v"]], np.float64).T * np.asarray(tab["s"])
    if len(k) < 2 or x <= k[0]:
        return v[0], v[0], 0.0
    i = int(np.clip(np.searchsorted(k, x, side="right") - 1, 0, len(k) - 2))
    return v[i], v[i + 1], float(np.clip((x - k[i]) / (k[i + 1] - k[i]), 0.0, 1.0))


def blend(tab: dict, x: float) -> np.ndarray:
    a, b, w = at(tab, x)
    return a * (1.0 - w) + b * w


# ---------------------------------------------------------------------------
# the matrices
# ---------------------------------------------------------------------------

def ship_matrix(pivot, psi: float, way, ride, kind: str) -> np.ndarray:
    """T(x, y, pivot z + heave) Rz(turn) Ry(pitch) Rx(roll) Rz(-psi) T(-pivot): ``vessel_sail._nodes``. ``way`` = (x, y, turn) of
    her pivot, ``psi`` = the turn where she was put; ``ride`` = (heave, roll, pitch); L leaves out roll and pitch, S all three."""
    p = np.asarray(pivot, np.float64)
    heave, r, t = (ride[0], ride[1], ride[2]) if kind == "R" else (ride[0], 0.0, 0.0) if kind == "L" else (0.0, 0.0, 0.0)

    def rz(a):
        c, s = math.cos(a), math.sin(a)
        return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    ry = np.array([[math.cos(t), 0.0, math.sin(t)], [0.0, 1.0, 0.0], [-math.sin(t), 0.0, math.cos(t)]])
    rx = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(r), -math.sin(r)], [0.0, math.sin(r), math.cos(r)]])
    out = np.eye(4)
    out[:3, :3] = rz(way[2]) @ ry @ rx @ rz(-psi)
    out[:3, 3] = np.array([way[0], way[1], p[2] + heave]) - out[:3, :3] @ p
    return out


def matrix(block: dict, vessel: dict | None, name: str, s: float, sails: bool = True, moves: bool = True,
           sea: float = 0.0) -> np.ndarray:
    """A group's matrix at ``s`` seconds of the film (``sails``) or, switched off, with every vessel where it was put, on the
    waves of the sea's second ``sea``. ``moves``: the page's Vessel motion. ``vessel``: the page's one vessel, asked when the block
    has none of its own (only things that float)."""
    kind, k = read_group(name)
    if not kind:
        return ONE.copy()
    if kind == "F":
        f = block["floats"][k]
        x = s * block["fps"]
        if not sails or x < f["from"]:
            return matrix(block, vessel, f["with"], s, sails, moves, sea)
        c = np.asarray(f["c"], np.float64)
        qa, qb, w = at(f["q"], x - f["from"])
        out = np.eye(4)
        out[:3, :3] = rot_matrix(unit(slerp_flat(unit(qa[None]), unit(qb[None]), np.array([w]))))[0]
        out[:3, 3] = c + blend(f["d"], x - f["from"]) - out[:3, :3] @ c
        return out
    if not block["ships"]:
        return vessel_matrix(vessel, sea, name) if vessel and moves else ONE.copy()
    h = block["ships"][k]
    if sails:
        x = s * block["fps"]
        way, ride = blend(h["way"], x), blend(h["ride"], x)
    else:
        way, ride = [*h["pivot"][:2], h["psi"]], [float(channel(h["live"][c], sea)) for c in ("heave", "roll", "pitch")]
    return ship_matrix(h["pivot"], h["psi"], way, ride if moves else (0.0, 0.0, 0.0), kind)


# ---------------------------------------------------------------------------
# making it
# ---------------------------------------------------------------------------

def ship(name: str, sails: bool, pivot, psi: float, length: float, live: dict, frames) -> dict:
    """One vessel: ``frames`` (n, 6) = x, y, turn, heave, roll, pitch of her pivot at every frame."""
    f = np.array(frames, np.float64)
    f[:, 2] = np.unwrap(f[:, 2])
    f[:, 2] -= 2 * math.pi * round((f[0, 2] - psi) / (2 * math.pi))
    lever = max(length / 2.0, 1.0)
    return {"name": name, "sails": bool(sails), "long": round(float(length), 2), "pivot": [round(float(v), 5) for v in pivot], "psi": float(psi),
            "live": live,
            "way": table(f[:, :3], (STEP_M, STEP_M, STEP_A), (WAY_TOL, WAY_TOL, WAY_TOL / lever)),
            "ride": table(f[:, 3:], (STEP_M, STEP_A, STEP_A), (RIDE_TOL, RIDE_TOL / lever, RIDE_TOL / lever))}


def floating(before: str, first: int, centre, reach: float, moves) -> dict:
    """One thing that floats from frame number ``first`` on: ``moves`` (n, 4, 4) = its group's matrix from there."""
    m = np.asarray(moves, np.float64)
    c = np.asarray(centre, np.float64)
    q = _quat_of(m[:, :3, :3])
    d, t = quat_table(m[:, :3, :3] @ c + m[:, :3, 3] - c, q, reach)
    return {"with": before, "from": int(first), "c": [round(float(v), 5) for v in c], "d": d, "q": t}


def drawn_round(places, near: float, her=None) -> np.ndarray:
    """The middle of the drawn waves (sea's x, y) at every frame: the camera's place, but never further than ``near`` / 2 from
    the machine – or from ``her``, the places of a driven vessel (``surroundings._camera_centre``)."""
    her = 0.0 if her is None else np.asarray(her, np.float64)
    e = np.asarray(places, np.float64) - her
    r = np.maximum(np.hypot(e[:, 0], e[:, 1]), 1e-6)
    return e * np.minimum(1.0, 0.5 * near / r)[:, None] + her


def middle(places, near: float, her=None) -> dict | None:
    """``drawn_round`` for the page."""
    e = drawn_round(places, near, her)
    return table(e, (0.05, 0.05), (MID_TOL, MID_TOL)) if len(e) else None


def far(block: dict) -> float:
    """How far (m) the vessels get from where they were put."""
    out = 0.0
    for h in block["ships"]:
        x, y = (np.cumsum(h["way"]["v"][c]) * h["way"]["s"][c] for c in (0, 1))
        out = max(out, float(np.hypot(x - h["pivot"][0], y - h["pivot"][1]).max()))
    return round(out, 2)


def words(block: dict) -> str:
    """For the export's result: "2 sailing vessels, 1 floating thing"."""
    from .words import plural
    n = sum(1 for h in block["ships"] if h["sails"])
    return ", ".join([plural(n, "sailing vessel")] * bool(n) + [plural(len(block["floats"]), "floating thing")] * bool(block["floats"]))
