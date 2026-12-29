"""Model for 3D printing (task 0871): the whole job – a crane that moves, its pieces, files and sheet; track sets that
tilt and an arm that goes under the ground are bare things of ``print_jobs`` (task 0949a)."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import zipfile

import numpy as np
import pytest

import print_jobs
from print_jobs import CRANE, ROOT, closed

from fresing_render.core import print_files as pf
from fresing_render.core import print_model as pm
from fresing_render.core import print_plate, print_solid as ps


def way(M, j, v):
    """The place of a joint's moving side, worked out here."""
    k = np.asarray(j.axis, float) / np.linalg.norm(j.axis)
    o, W = np.asarray(j.origin, float), np.eye(4)
    if j.kind == "SLIDE":
        W[:3, 3] = k * v
        return M @ W
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    W[:3, :3] = np.eye(3) + math.sin(v) * K + (1 - math.cos(v)) * K @ K
    W[:3, 3] = o - W[:3, :3] @ o
    return M @ W


def sides(res) -> dict:
    """body -> its finished pieces together."""
    out = {}
    for p in res["pieces"]:
        out.setdefault(p.body, []).append(p.solid)
    return {b: ps.union(s) for b, s in out.items()}


@pytest.fixture(scope="module")
def crane():
    job, meshes = print_jobs.machine(ratio=100.0, how="ASSEMBLY")
    return pm.work(job, meshes)


def test_the_crane_slews_lifts_and_bends(crane):
    links = {m.link.name: m.link for m in crane["made"]}
    assert set(links) == set(CRANE)
    whole = sides(crane)
    for name in CRANE[:3]:
        j = links[name]
        lo, hi = (-math.pi, math.pi) if j.lo is None else (j.lo, j.hi)
        assert hi - lo > math.radians(50)
        for v in np.linspace(lo, hi, 13):
            q = whole[j.child].transform(way(np.eye(4), j, v)[:3])
            both = whole[j.parent] ^ q
            assert both.is_empty() or both.volume() < 0.02, f"{name} at {math.degrees(v):.0f}°: {both.volume():.2f} mm³ in one another"


def test_every_piece_is_one_closed_body_that_fits(crane):
    for p in crane["pieces"]:
        V, T = ps.as_mesh(p.solid)
        assert closed(V, T) and len(p.solid.decompose()) == 1 and p.solid.volume() > 0, p.name
        assert (np.ptp(V, axis=0) < 320).all()


def test_the_files_read_back(crane, tmp_path):
    got = pm.write(crane, str(tmp_path / "out é"))
    assert not got["wrong"]
    names = {os.path.basename(f) for f in got["files"]}
    assert any(n.endswith(".pdf") for n in names) and any("Gap test" in n for n in names)
    stl = [f for f in got["files"] if f.endswith(".stl")]
    assert len(stl) == len([p for p in got["pieces"]])
    plate = next(f for f in got["files"] if f.endswith("plate 1.3mf"))
    with zipfile.ZipFile(tmp_path / "out é" / plate) as z:
        text = z.read(next(n for n in z.namelist() if n.endswith(".model"))).decode("utf-8")
    assert 'unit="millimeter"' in text and "<m:colorgroup" in text
    for p in crane["pieces"]:
        assert p.name.split("&")[0] in text


STYLES = {print_jobs.crane: {"Slew": "TURNTABLE", "Boom": "HINGE", "Boom bend": "HINGE", "Hook": "THREAD"},
          print_jobs.tilting_sets: {"Set 1": "LOOSE", "Set 2": "LOOSE"},
          print_jobs.post_with_arms: {"Arm": "HINGE", "Back arm": "HINGE"}}


@pytest.mark.parametrize("make, ratio", [(print_jobs.crane, 150), (print_jobs.tilting_sets, 100), (print_jobs.tilting_sets, 150),
                                         (print_jobs.post_with_arms, 100), (print_jobs.post_with_arms, 150)],
                         ids=lambda v: getattr(v, "__name__", str(v)))
def test_every_joint_moves_and_it_stands_on_its_ground(make, ratio):
    """The crane, two track sets on their pins and an arm with an arm on its back: all of it moves, also at 1 : 150."""
    job, meshes = print_jobs.machine(make, ratio=float(ratio), how="ASSEMBLY", base=True, ground=True, trench=45.0)
    res = pm.work(job, meshes)
    assert {j["name"]: j["style"] for j in res["joints"]} == STYLES[make] and not res["refused"]
    for j in res["joints"]:
        assert j["least"] is None or j["least"] > 0.08, j
    assert res["stand"]["room"] > 0
    for p in res["pieces"]:
        assert closed(*ps.as_mesh(p.solid)) and len(p.solid.decompose()) == 1, p.name
    plate, = [ps.as_mesh(p.solid)[0] for p in res["pieces"] if p.name == "Base plate"]
    if make is print_jobs.tilting_sets:                          # uneven under the sets on one side only
        assert plate[plate[:, 1] > 5][:, 2].max() > 1.0 and plate[plate[:, 1] < -5][:, 2].max() < 0.1
    if make is print_jobs.post_with_arms:                        # a trench as deep as the arm goes
        assert set(res["deep"]) == {"Arm"} and plate[:, 2].min() < -res["deep"]["Arm"][2] < -20


def test_the_job_runs_as_a_program_of_its_own(tmp_path):
    V, T = ps.as_mesh(ps.union([print_plate.box((0, 0, 0), (10, 5, 2))]))
    job = {"parts": [{"name": "BLOCK é", "mesh": 0, "at": np.eye(4).tolist(), "group": "", "assembly": "", "bolt": False,
                      "colour": [0.5, 0.5, 0.5], "body": 0}], "joints": [], "settings": {"name": "Block", "ratio": 100.0}}
    pm.save_job(str(tmp_path / "job"), job, [(V, T)])
    r = subprocess.run([sys.executable, os.path.join(ROOT, "fresing_render", "core", "print_model.py"), str(tmp_path / "job"),
                        str(tmp_path / "out")], capture_output=True, text=True, timeout=100, encoding="utf-8")
    last = json.loads(r.stdout.strip().splitlines()[-1])
    assert r.returncode == 0 and "done" in last, r.stdout + r.stderr
    f = next(f for f in last["done"]["files"] if f.endswith(".stl"))
    V, _T = pf.read_stl(str(tmp_path / "out" / f))
    assert sorted(np.ptp(V, axis=0)) == pytest.approx([20, 50, 100], abs=0.05)          # 1 : 100 in mm


def test_a_plate_with_letters_and_a_logo():
    V = np.array([[0, 0, 0], [3, 0, 0], [3, 1, 0], [0, 1, 0.0]])
    T = np.array([[0, 1, 2], [0, 2, 3]])
    logo = np.zeros((40, 40), bool)
    logo[10:30, 10:30] = True
    vol = {}
    for how in ("RAISED", "SUNK"):
        (_n, plate), = print_plate.base_plate((0, 0), (100, 60), {"letters": how}, [(V, T)], logo, 0.8, [], None, [])
        assert closed(*ps.as_mesh(plate)) and len(plate.decompose()) == 1
        vol[how] = plate.volume()
    assert vol["RAISED"] > vol["SUNK"]


def test_the_model_files_are_the_makers():
    import make_test_print_crane as mk

    from fresing_render.blender import print_model
    with open(os.path.join(ROOT, "tests", "data", "test_print_crane.step"), "rb") as a, \
            open(os.path.join(ROOT, "fresing_render", "data", "test_print_crane.step"), "rb") as b:
        assert a.read() == b.read()
    assert [tuple(j) for j in mk.JOINTS] == list(print_model.TEST_JOINTS)


def test_the_crane_s_files_hold_in_32_bits(crane):
    """An STL file rounds every corner to 32 bits where the piece lies on the bed: no two may become one."""
    for p in crane["pieces"]:
        V, T = ps.as_mesh(p.solid.transform(np.asarray(p.turn, float)[:3]))
        W, at = np.unique((V - V.min(0)).astype(np.float32), axis=0, return_inverse=True)
        assert closed(W, at.ravel()[np.asarray(T)]), p.name


def test_the_result_window_draws_before_anything_was_made():
    """Another project, or a new start: nothing was made yet (the PC check's app.windows line found it)."""
    from fresing_render.blender import ops_print_model as op
    from fresing_render.blender import ui_settings
    op.draw_result(ui_settings._Any(), __import__("bpy").context, None, "")
