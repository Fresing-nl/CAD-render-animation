"""Vessels that sail and things that float on the web 3D page (task 0844b), no Blender: the keys are thinned within their
tolerance, the page's script puts a group where its Python twin does, and a page without them holds nothing of it."""

import json
import math
import os
import shutil
import subprocess

import numpy as np
import pytest

from fresing_render.core import web3d_env as env
from fresing_render.core import web3d_sail as K
from fresing_render.core.web3d import WEB_DIR

NODE = shutil.which("node")
N, FPS = 401, 25.0


def turn(ax, ay, az):
    cx, sx, cy, sy, cz, sz = (f(v) for v in (ax, ay, az) for f in (math.cos, math.sin))
    return np.array([[cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx], [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
                     [-sy, cy * sx, cy * cx]])


def made():
    """(block, the ship's frames, the thing's matrices): a ship in a bend, one that lies, a crate let go at frame 100."""
    t = np.arange(N) / FPS
    q = 0.4 + 0.02 * t ** 1.5
    x, y = 5.0 + np.cumsum(4.0 * np.cos(q)) / FPS, -3.0 + np.cumsum(4.0 * np.sin(q)) / FPS
    ride = np.stack([0.6 * np.sin(0.7 * t), 0.05 * np.sin(0.6 * t + 1), 0.02 * np.cos(0.8 * t)], 1)
    f = np.column_stack([x, y, q, ride])
    live = {c: [0.0, [[a, w, 0.3]]] for c, a, w in (("heave", 0.5, 0.7), ("roll", 0.04, 0.6), ("pitch", 0.02, 0.8))}
    lies = np.column_stack([np.full(N, 50.0), np.full(N, 60.0), np.full(N, 1.0), ride * 0.5])
    c = np.array([9.0, 2.0, 1.0])
    moves = []
    for k in range(100, N):
        M = np.eye(4)
        M[:3, :3] = turn(0.3 * math.sin(k / 30), 0.2 * math.sin(k / 41), (k - 100) / 60)
        M[:3, 3] = c + [0.01 * (k - 100), 0.3, 0.4 * math.sin(k / 25)] - M[:3, :3] @ c
        moves.append(M)
    b = {"fps": FPS, "n": N, "title": "Sailing vessels", "follow": 0,
         "ships": [K.ship("Anna", True, (5.0, -3.0, 0.5), 0.4, 40.0, live, f), K.ship("Berta", False, (50.0, 60.0, 0.2), 1.0, 25.0, live, lies)],
         "floats": [K.floating("L1", 100, c, 3.0, moves)]}
    b["far"] = K.far(b)
    return b, f, np.array(moves), c


def test_the_keys_are_thinned_and_stay_within_two_millimetres():
    b, f, moves, c = made()
    s = b["ships"][0]
    ends = np.array([[25.0, -3.0, 0.5, 1.0], [-15.0, -3.0, 0.5, 1.0]])
    for k in range(N):
        want = K.ship_matrix((5.0, -3.0, 0.5), 0.4, f[k, :3], f[k, 3:], "R")
        have = K.matrix(b, None, "", k / FPS)
        assert np.linalg.norm((ends @ (have - want).T)[:, :3], axis=1).max() < 0.012       # (three times 2 mm along, 2 mm riding)
    for k in range(100, N):
        far = np.array([[*(c + np.array(d) * 3.0), 1.0] for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1))])
        assert np.linalg.norm((far @ (K.matrix(b, None, "F0", k / FPS) - moves[k - 100]).T)[:, :3], axis=1).max() < 0.004
    assert len(s["way"]["k"]) < N / 3 and len(s["ride"]["k"]) < N / 3
    assert len(json.dumps(b)) < 20_000
    # one that lies has one key for her way; before it is let go the crate goes with the ship that holds it
    assert b["ships"][1]["way"]["k"] == [0]
    assert np.allclose(K.matrix(b, None, "F0", 2.0), K.matrix(b, None, "L1", 2.0))
    assert b["far"] == pytest.approx(np.hypot(f[:, 0] - 5.0, f[:, 1] + 3.0).max(), abs=0.1)


def test_switched_off_every_vessel_lies_where_she_was_put():
    b, *_ = made()
    M = K.matrix(b, None, "", 11.0, sails=False, moves=False)
    assert np.allclose(M, np.eye(4))
    a, z = (K.matrix(b, None, "", 11.0, sails=False, sea=s) for s in (3.0, 5.0))     # … on the running sea
    assert not np.allclose(a, z)
    p = np.array([5.0, -3.0, 0.5, 1.0])
    assert np.allclose((a @ p)[:2], p[:2]) and abs((a @ p)[2] - 0.5) <= 0.5
    assert np.allclose(K.matrix(b, None, "STILL", 5.0), np.eye(4))


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_the_script_and_its_twin_give_the_same():
    b, *_ = made()
    vessel = {"pivot": [1.0, 2.0, 0.0], **b["ships"][0]["live"]}
    alone = dict(b, ships=[], floats=[dict(b["floats"][0], **{"with": ""})])       # (one vessel that lies, a thing that floats)
    cases = [(bl, n, s, sails, moves) for bl, names in ((0, ("", "LEVEL", "S0", "R1", "L1", "S1", "F0", "STILL")), (1, ("", "LEVEL", "F0")))
             for n in names for s in (0.0, 1.234, 4.0, 7.77, 16.0, 40.0) for sails in (True, False) for moves in (True, False)]
    code = ("const M=require(%s),F=require(%s);const J=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "const R=J.blocks.map(b=>F.read(b,J.vessel,M));"
            "console.log(JSON.stringify(J.cases.map(c=>R[c[0]].matrix(c[1],c[2],c[3],c[4],c[2]+9))));"
            % (json.dumps(os.path.join(WEB_DIR, "fr_math.js")), json.dumps(os.path.join(WEB_DIR, "fr_sail.js"))))
    r = subprocess.run([NODE, "-e", code], input=json.dumps({"blocks": [b, alone], "vessel": vessel, "cases": cases}),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for (bl, n, s, sails, moves), got in zip(cases, json.loads(r.stdout)):
        want = K.matrix([b, alone][bl], vessel, n, s, sails, moves, s + 9)
        assert np.abs(np.array(got).reshape(4, 4).T - want).max() < 1e-9, (bl, n, s, sails, moves)


def test_a_page_without_them_holds_nothing_of_it():
    for st in ({}, {"ride": True}, {"wake": {"at": 1}}, {"ride": True, "wake": {"at": 1}}):
        text = env.page_script(st)
        assert "SAIL" not in text and "FRSail" not in text and "[sail]" not in text, st
    text = env.page_script({"sail": {"n": 1}, "ride": True, "wake": {"at": 1}})
    assert "FRSail" in text and "FRRide.now(SAIL.forRides" in text and "ST.wake.sails" in text
    assert "ST.wake.sails" not in env.page_script({"sail": {"n": 1}})
    plain = env.page_html("T", b"x", env.settings(env.default_choice(), [0, 0, 0], [1, 1, 1]))
    assert "[sail]" not in plain and "fr-follow" not in plain and '"sail":{' not in plain


def test_the_groups_names():
    for k in range(3):
        for mode in ("", "LEVEL", "STILL"):
            kind, n = K.read_group(K.group(k, mode))
            assert (kind, n) == ({"": "R", "LEVEL": "L", "STILL": "S"}[mode], k)
    assert K.group(0) == "" and K.group(0, "LEVEL") == "LEVEL"      # the main ship's: as on every page before
    assert K.read_group("STILL")[0] == "" and K.read_group("F12") == ("F", 12)
