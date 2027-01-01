"""The test model of the ready joints (task 0857c, ``data/test_ready_joints.step``) set up from the same clicks a user makes,
and how far each part stands beside where its real machine would hold it. For the test tour, the PC check, the guide's
pictures and the tests – generic, invented (tools/make_test_ready_joints.py has the numbers)."""

from __future__ import annotations

import math

import numpy as np
from mathutils import Vector

from ..core import joint_sets as J
from . import auto_joints, build, joint_sets, joints, logic

BALL, JOINT, SPINDLE = np.array((0.0, 0.0, 0.4)), np.array((0.6, 0.0, 0.3)), np.array((1.1, 0.0, 0.15))
QUILL, TABLE = np.array((1.5, 0.0, 0.3)), np.array((1.9, 0.0, 0.12))
SECOND = np.array((math.cos(math.radians(25)), math.sin(math.radians(25)), 0.0))
ALONG = np.array((math.cos(math.radians(20)), 0.0, math.sin(math.radians(20))))
PIN = np.array((2.36, 0.0, 0.18)) + 0.02 * ALONG
PITCH = 0.004
NAMES = {J.BALL: "Hook", J.UNIVERSAL: "Drive shaft", J.SCREW: "Spindle", J.CYLINDRICAL: "Quill", J.FLAT: "Block", J.SLOT: "Lever"}
MOVES = {J.BALL: "HOOK.ASM", J.CYLINDRICAL: "QUILL.ASM", J.FLAT: "PLATE.ASM", J.SLOT: "LEVER.ASM"}
# kind: the clicks (part, a spot near the face, m)
CLICKS = {
    J.BALL: (("BENCH", BALL + (0, 0.02, 0)),),
    J.UNIVERSAL: (("SHAFT A", (0.5, 0, 0.31)), ("SHAFT B", JOINT + SECOND * 0.08 + (0, 0, 0.01)), ("CROSS", (0.6, 0, 0.329))),
    J.SCREW: (("SPINDLE", (1.2, 0, 0.16)), ("NUT", (1.12, -0.025, 0.15))),
    J.CYLINDRICAL: (("QUILL", (1.5, -0.015, 0.38)),),
    J.FLAT: (("BENCH", (1.8, -0.1, 0.12)),),
    J.SLOT: (("LEVER", PIN + (0, 0.02, 0.008)), ("BENCH", (2.41, 0.006, 0.19))),
}


def _named(scene, name: str):
    ob = next((o for o in scene.objects if o.get(build.PROP_NAME) == name), None)
    if ob is None:
        raise RuntimeError(f"The test model has no '{name}'")
    return ob


def _click(scene, name: str, spot) -> joint_sets.Click:
    ob = _named(scene, name)
    M = logic.world(ob)
    ok, loc, normal, polygon = ob.closest_point_on_mesh(M.inverted() @ Vector(spot))
    if not ok:
        raise RuntimeError(f"No face of '{name}' near the click")
    return joint_sets.click(ob, polygon, M @ loc, M.to_3x3() @ normal)


def set_up_test_model(scene, kinds=tuple(J.KINDS)) -> dict:
    """{kind: the ready joint's name}, each made as its clicks make it."""
    return {k: joint_sets.make(scene, k, [_click(scene, *c) for c in CLICKS[k]],
                               [_named(scene, MOVES[k])] if k in MOVES else (), name=NAMES[k])["name"] for k in kinds}


def put(scene, kind: str, **values) -> None:
    """Sliders of a kind's joint to these values (degrees, mm)."""
    st = joint_sets.find(scene, NAMES[kind])
    for role, v in values.items():
        j = st.by[role]
        joints.set_value(j, joints.from_display(j.kind, v))


def test_errors(scene) -> dict:
    """{kind: mm that the parts stand beside where the real machine would hold them}, from the parts alone (the model's place
    in the file is its rest)."""
    memo: dict = {}

    def moved(name) -> np.ndarray:
        ob = _named(scene, name)
        return np.array(ob.matrix_world @ auto_joints._cad_world(ob, memo).inverted())

    def at(D, p) -> np.ndarray:
        return D[:3, :3] @ np.asarray(p) + D[:3, 3]

    def apart(p, q) -> float:
        return float(np.linalg.norm(np.asarray(p) - np.asarray(q))) * 1000.0
    x, z = np.array((1.0, 0.0, 0.0)), np.array((0.0, 0.0, 1.0))
    have = {st.kind.key for st in joint_sets.every(scene)}
    out = {}
    if J.BALL in have:
        out[J.BALL] = apart(at(moved("HOOK"), BALL), BALL)                    # the ball's middle stays in its socket
    if J.UNIVERSAL in have:
        A, B, X = moved("SHAFT A"), moved("SHAFT B"), moved("CROSS")
        p2 = np.array((SECOND[1], -SECOND[0], 0.0))
        out[J.UNIVERSAL] = max([apart(at(M, JOINT + s * 0.022 * p), at(X, JOINT + s * 0.022 * p))      # each pin in its fork
                                for M, p in ((A, z), (B, p2)) for s in (1, -1)]
                               + [apart(at(A, JOINT - 0.12 * x), JOINT - 0.12 * x),                    # … each shaft in its bearing
                                  apart(at(B, JOINT + 0.12 * SECOND), JOINT + 0.12 * SECOND)])
    if J.SCREW in have:
        S, N = moved("SPINDLE"), moved("NUT")
        j = joint_sets.find(scene, NAMES[J.SCREW]).by["turn"]
        go = PITCH * joints.get_value(j) / (2 * math.pi)                      # a right-hand thread
        out[J.SCREW] = max(apart(at(S, SPINDLE), SPINDLE), apart(at(N, SPINDLE + (0, 0.02, 0)), SPINDLE + (0, 0.02, 0) - go * x))
    if J.CYLINDRICAL in have:
        p = at(moved("QUILL"), QUILL)
        out[J.CYLINDRICAL] = float(np.hypot(*(p - QUILL)[:2])) * 1000.0       # on the bush's line
    if J.FLAT in have:
        D = moved("PLATE")
        out[J.FLAT] = max(abs(float(at(D, TABLE + d)[2] - TABLE[2])) for d in ((0.045, 0.03, 0), (-0.045, 0.03, 0), (0, 0, 0))) * 1000.0
    if J.SLOT in have:
        d = at(moved("LEVER"), PIN) - PIN
        out[J.SLOT] = float(np.linalg.norm(d - ALONG * float(np.clip(d @ ALONG, -0.02, 0.08)))) * 1000.0
    return out
