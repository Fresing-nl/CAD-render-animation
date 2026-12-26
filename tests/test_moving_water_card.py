"""Task 0862a: the graphics card's twin (``blender/moving_water_gpu.py``) gives the same water as the processor.

The comparison runs in a program of its own: a machine without any graphics (or a driver that stops the program) must not
take the other tests with it. There the way back is what counts: the patch goes on with the processor, bit for bit. Every
machine this has run on so far has a *software* card (Mesa's llvmpipe) – a real card has not been tried."""

import os
import subprocess
import sys
from pathlib import Path

import numpy as np

import test_moving_water as shapes
from fresing_render.blender import moving_water_gpu as CARD
from fresing_render.core import moving_water as MW

ROOT = Path(__file__).resolve().parents[1]


def places(k):
    s = k / 24
    return [shapes.at(1 + s, 2), shapes.at(1 + 2 * s, 3), shapes.at(4.5 - s, 1.2, 0, turn=s), shapes.at(3, 2.6, 0.7 - s)]


def pair(cls):
    p = shapes.flat(70, 45, 0.1, 0.6, 0.8, 0.03, cls=cls)
    things = [MW.Thing(*g) for g in (shapes.cylinder(0.35, -2, 1), shapes.cylinder(0.05, -2, 1),
                                     shapes.box(1.2, 0.6, -0.3, 0.6, deck=False), shapes.box(0.5, 0.5, -0.4, 0.4))]
    p.start(list(zip(things, places(0))))
    return p, things


def play(p, things, n=40):
    bed = p.b0.copy()
    bed[20:28, 30:40] -= 0.2                                       # a rut on the way
    for k in range(1, n + 1):
        p.frame(list(zip(things, places(k))), bed=bed if k == 20 else None)
    return p


def child():
    import bpy                                                     # noqa: F401
    import gpu
    try:
        gpu.init()
        card = gpu.platform.renderer_get()
    except BaseException as e:                                     # noqa: BLE001
        print("NO GRAPHICS", repr(e))
        return
    ok, why = CARD.ready()
    print("CARD", card, ok, why)
    a, b = play(*pair(MW.Patch)), play(*pair(CARD.CardPatch))
    print("TROUBLE", repr(b.trouble))
    print("FAR", *(float(np.abs(x - y).max()) for x, y in
                   ((a.h, b.h), (a.u, b.u), (a.v, b.v), (a.foam, b.foam), (a.c[0], b.c[0]))), abs(a.border - b.border))
    print("MOVED", float(np.abs(a.h - a.h0).max()), float(a.foam.max()), CARD.patch_class().__name__)
    sys.stdout.flush()
    os._exit(0)


def test_the_card_gives_the_same_water():
    env = {**os.environ, "PYTHONPATH": os.pathsep.join((str(ROOT), str(ROOT / "tests")))}
    r = subprocess.run([sys.executable, "-c", "import test_moving_water_card as t; t.child()"], env=env, text=True,
                       capture_output=True, timeout=240)
    said = {line.split()[0]: line.split()[1:] for line in r.stdout.splitlines() if line[:2].isupper()}
    print(r.stdout, r.stderr[-2000:])
    if "FAR" not in said:                                          # no graphics here: the test below is what is left
        assert "NO" in said or "CARD" not in said, r.stdout + r.stderr
        return
    assert said["TROUBLE"] == ["''"] and said["CARD"][-1] == "True"
    h, u, v, foam, c, border = map(float, said["FAR"])
    assert h < 5e-5 and u < 5e-4 and v < 5e-4 and foam < 1e-3 and c < 1e-3 and border < 1e-3
    assert float(said["MOVED"][0]) > 0.05 and float(said["MOVED"][1]) > 0.05 and said["MOVED"][2] == "CardPatch"


def test_without_a_card_the_processor_goes_on(monkeypatch):
    """Whatever the card says, at the start or half way: the same water, bit for bit, and the reason in words."""
    def broken(*_a, **_k):
        raise RuntimeError("the driver gave up")
    monkeypatch.setattr(CARD, "_tex", broken)
    monkeypatch.setattr(CARD, "_blank", broken)
    monkeypatch.setattr(CARD, "_OK", {})
    a, b = play(*pair(MW.Patch), n=12), play(*pair(CARD.CardPatch), n=12)
    assert "the driver gave up" in b.trouble
    for x, y in ((a.h, b.h), (a.u, b.u), (a.v, b.v), (a.foam, b.foam), (a.c[0], b.c[0])):
        assert np.array_equal(x, y)
    ok, why = CARD.ready()
    assert not ok and "the driver gave up" in why and CARD.patch_class() is MW.Patch


def test_the_card_s_programs_hold_the_solver_s_numbers():
    src = CARD.sources()
    assert f"EPS = {float(MW.EPS)!r}" in src["flux"] and f"FULL = {float(MW.FULL)!r}" in src["speed"]
    assert f"{MW.DD!r}*" in src["speed"] and f"{MW.NU!r}*" in src["speed"]
    for k in ("JA", "JB", "JC", "JD", "JE"):
        assert k not in src["surf"] and repr(float(getattr(MW, k))) in src["surf"]
