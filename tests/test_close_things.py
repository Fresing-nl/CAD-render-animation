"""1034a: the six things that hold up close – made by a script, the right size, and nothing goes through anything that moves."""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "close_things")
CODE = """
import json, sys
sys.path.insert(0, {here!r})
import kit as K
import check, fit, photos, importlib, numpy as np
import stage as S
{body}
print("OUT" + json.dumps(out))
"""


def run(body):
    """In a program of its own: the things empty the open file."""
    p = subprocess.run([sys.executable, "-c", CODE.format(here=HERE, body=body)], capture_output=True, text=True, timeout=600)
    line = [x for x in p.stdout.splitlines() if x.startswith("OUT")]
    assert line, p.stderr[-2000:]
    return json.loads(line[0][3:])


def test_chair_folds_without_going_through_itself():
    assert run("out = len(check.fold(5))") == 0


@pytest.mark.parametrize("thing,size", [("chair", (478, None, 858)), ("barbecue", (None, None, 990)), ("bike", (1800, None, 1130)), ("radio", (None, None, None))])
def test_size_and_lighter_levels(thing, size):
    out = run(f"""
out = []
for lv in (1, 2):
    S.fresh(); K.LEVEL = lv
    r = importlib.import_module({thing!r}).build()
    lo, hi = S.box_of(r)
    out.append([K.triangles(r), *[float(x) * 1000 for x in hi - lo]])
""")
    assert out[1][0] < out[0][0]
    for is_, should in zip(out[0][1:], size):
        assert should is None or abs(is_ - should) < .05 * should, (thing, out[0])


def test_same_thing_every_time():
    out = run("""
out = []
for _ in (0, 1):
    S.fresh(); K.LEVEL = 1
    r = importlib.import_module("chair").build()
    out.append([sorted((o.name.split(".")[0], len(o.data.vertices)) for o in r.children_recursive if o.type == "MESH"), S.box_of(r)[1].tolist()])
""")
    assert out[0] == out[1]


def test_grain_is_true_round_a_drilled_hole():
    """Blender's cut leaves the new points without a place in the wood; the grain swirled round every bolt."""
    out = run("""
S.fresh(); K.LEVEL = 0
r = importlib.import_module("chair").build()
o = next(o for o in r.children_recursive if o.name.startswith("long leg"))
n = len(o.data.vertices)
p, q = np.empty(n * 3), np.empty(n * 3)
o.data.vertices.foreach_get("co", p); o.data.attributes["rest"].data.foreach_get("vector", q)
p = np.c_[p.reshape(-1, 3), np.ones(n)]; q = q.reshape(-1, 3)
out = float(np.abs(p @ np.linalg.lstsq(p, q, rcond=None)[0] - q).max())
""")
    assert out < .1


def test_camera_from_a_photo_comes_back():
    out = run("""
rng = np.random.default_rng(1)
pts = [tuple(map(float, x)) for x in rng.uniform(-300, 300, (9, 3)) + (0, 0, 400)]
q = np.array((900., -2600., 1300., .32, -.3, .02, .4))
px = fit.see(q, pts, 1200, 900)[0]
a = fit.solve(pts, px, 1200, 900)
out = float(fit.report(a, pts, px, 1200, 900)[1].max())
""")
    assert out < 3
