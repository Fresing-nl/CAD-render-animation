"""Task 0549a3 (P2): texts and lines drawn straight on the 3D view get a dark under-line on a light 3D view only.

With ``palette().under`` None (Dark, Blender Light) a drawing issues exactly the calls it did before; with
``U.LIGHT_VIEW`` each line / text is drawn once more beneath. Fake gpu / blf count the calls; the palette is asked once
per draw call.
"""

import inspect
import sys
import types

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import (  # noqa: E402
    lifting, lifting_path, maker_window, maker_workshop_draw, ops_camera_path, ops_route, own_gear_view, people,
    ui_colours, xview_client, xviews)
from fresing_render.core import ui_colours as U  # noqa: E402

MODULES = (lifting, lifting_path, maker_window, maker_workshop_draw, ops_camera_path, ops_route, own_gear_view, people,
           xview_client, xviews)
DRAWS = (lifting._draw_cog, lifting_path._draw_marker, lifting_path._draw_bar, people._draw_paths, ops_route._draw_view,
         ops_camera_path._draw_view, xview_client._draw_stand, xviews._draw, maker_window.draw_pixel,
         maker_workshop_draw.draw_view, own_gear_view.draw_pixel)


class Calls:
    def __init__(self):
        self.batches = 0
        self.texts = 0
        self.palette = 0


@pytest.fixture
def fake(monkeypatch):
    c = Calls()

    class Sh:
        def uniform_float(self, *a):
            pass

    class Batch:
        def draw(self, sh):
            c.batches += 1

    gpu = types.ModuleType("gpu")
    gpu.shader = types.SimpleNamespace(from_builtin=lambda n: Sh())
    gpu.state = types.SimpleNamespace(**{n: (lambda *a: None) for n in (
        "blend_set", "line_width_set", "depth_test_set", "point_size_set", "depth_mask_set")})
    extras = types.ModuleType("gpu_extras")
    batch = types.ModuleType("gpu_extras.batch")
    batch.batch_for_shader = lambda *a, **k: Batch()
    extras.batch = batch
    blf = types.ModuleType("blf")
    blf.draw = lambda *a: setattr(c, "texts", c.texts + 1)
    blf.size = blf.color = blf.position = lambda *a: None
    blf.dimensions = lambda *a: (50.0, 10.0)
    for name, m in (("gpu", gpu), ("gpu_extras", extras), ("gpu_extras.batch", batch), ("blf", blf)):
        monkeypatch.setitem(sys.modules, name, m)
    return c


def _ground(monkeypatch, c, ground):
    pal = U.palette(ground)

    def palette():
        c.palette += 1
        return pal
    monkeypatch.setattr(ui_colours, "palette", palette)


@pytest.mark.parametrize("module", MODULES)
def test_under_helper(module, monkeypatch):
    monkeypatch.setattr(ui_colours, "palette", lambda: U.palette(U.DARK))
    assert module._under() is None
    monkeypatch.setattr(ui_colours, "palette", lambda: U.palette(U.LIGHT))
    assert module._under() is None
    monkeypatch.setattr(ui_colours, "palette", lambda: U.palette(U.LIGHT_VIEW))
    assert module._under() == U.UNDER

    def boom():
        raise RuntimeError("no theme")
    monkeypatch.setattr(ui_colours, "palette", boom)
    assert module._under() is None


@pytest.mark.parametrize("fn", DRAWS, ids=lambda f: f.__qualname__)
def test_a_draw_asks_once_not_per_label(fn):
    assert inspect.getsource(fn).count("_under()") == 1


def _marker(monkeypatch):
    m = {"ring": [(0, 0, 0), (1, 0, 0)], "post": [(0, 0, 0), (0, 0, 1)], "cross": [[(0, 0, 0), (1, 1, 0)]]}
    monkeypatch.setattr(lifting_path, "set_down_marker", lambda scene: m)
    from bpy_extras import view3d_utils
    monkeypatch.setattr(view3d_utils, "location_3d_to_region_2d", lambda r, v, p: types.SimpleNamespace(x=p[0], y=p[1]))


def _count(monkeypatch, fake, ground):
    _ground(monkeypatch, fake, ground)
    _marker(monkeypatch)
    lifting_path._draw_marker(None, None, None)
    return fake.batches, fake.texts, fake.palette


def test_set_down_marker(monkeypatch, fake):
    dark = _count(monkeypatch, fake, U.DARK)
    fake.batches = fake.texts = fake.palette = 0
    assert _count(monkeypatch, fake, U.LIGHT) == dark
    fake.batches = fake.texts = fake.palette = 0
    b, t, p = _count(monkeypatch, fake, U.LIGHT_VIEW)
    assert (b, t, p) == (dark[0] + 3, dark[1] + 1, 1)
    assert dark[2] == 1


def _maker_window(monkeypatch, fake, ground):
    ctx = types.SimpleNamespace(region=types.SimpleNamespace(type="WINDOW"), region_data=None, scene=None,
                                preferences=types.SimpleNamespace(system=types.SimpleNamespace(ui_scale=1.0)))
    monkeypatch.setattr(maker_window.bpy, "context", ctx, raising=False)
    monkeypatch.setattr(maker_window, "is_view", lambda c: True)
    from bpy_extras import view3d_utils
    monkeypatch.setattr(view3d_utils, "location_3d_to_region_2d", lambda r, v, p: types.SimpleNamespace(x=p[0], y=p[1]))
    monkeypatch.setattr(maker_window, "HELP", {"text": "hi", "a": (0, 0), "b": (5, 5), "snap": "corner", "label": "x",
                                               "bad": False})
    _ground(monkeypatch, fake, ground)
    maker_window.draw_pixel()
    return fake.batches, fake.texts, fake.palette


def test_maker_window_help(monkeypatch, fake):
    dark = _maker_window(monkeypatch, fake, U.DARK)
    fake.batches = fake.texts = fake.palette = 0
    assert _maker_window(monkeypatch, fake, U.LIGHT) == dark
    fake.batches = fake.texts = fake.palette = 0
    b, t, p = _maker_window(monkeypatch, fake, U.LIGHT_VIEW)
    assert (b, t, p) == (dark[0] + 3, dark[1] + 1, 1)      # the line + two rings, and the label words


def _gear(monkeypatch, fake, ground):
    ctx = types.SimpleNamespace(region=types.SimpleNamespace(height=100),
                                preferences=types.SimpleNamespace(system=types.SimpleNamespace(ui_scale=1.0)))
    monkeypatch.setattr(own_gear_view.bpy, "context", ctx, raising=False)
    monkeypatch.setattr(own_gear_view, "is_view", lambda c: True)
    monkeypatch.setattr(own_gear_view, "markers", lambda region: [(None, "cog", (10, 10)), (None, "cog", (20, 20))])
    monkeypatch.setattr(own_gear_view, "colour_of", lambda q, w: (1, 1, 1, 1))
    monkeypatch.setitem(own_gear_view.OG.S, "item", object())
    monkeypatch.setitem(own_gear_view.OG.S, "msg", "hello")
    monkeypatch.setitem(own_gear_view.OG.S, "bad", False)
    _ground(monkeypatch, fake, ground)
    own_gear_view.draw_pixel()
    return fake.batches, fake.texts, fake.palette


def test_own_gear_labels(monkeypatch, fake):
    dark = _gear(monkeypatch, fake, U.DARK)
    fake.batches = fake.texts = fake.palette = 0
    assert _gear(monkeypatch, fake, U.LIGHT) == dark
    fake.batches = fake.texts = fake.palette = 0
    b, t, p = _gear(monkeypatch, fake, U.LIGHT_VIEW)
    assert (b, t, p) == (dark[0], dark[1] + 3, 1)           # two labels and the message, asked once


def _workshop(monkeypatch, fake, ground):
    ctx = types.SimpleNamespace(region=types.SimpleNamespace(width=10, height=10), scene=None,
                                preferences=types.SimpleNamespace(system=types.SimpleNamespace(ui_scale=1.0)))
    monkeypatch.setattr(maker_workshop_draw.bpy, "context", ctx, raising=False)
    monkeypatch.setattr(maker_window, "is_view", lambda c: True)
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    monkeypatch.setattr(maker_workshop_draw, "DRAW", {
        "plan": [sq], "show_pick": False, "outline": [sq], "chain": None, "clicks": None, "opening": None,
        "point": None, "level": None})
    _ground(monkeypatch, fake, ground)
    maker_workshop_draw.draw_view()
    return fake.batches, fake.palette


def test_workshop_lines(monkeypatch, fake):
    dark = _workshop(monkeypatch, fake, U.DARK)
    fake.batches = fake.palette = 0
    assert _workshop(monkeypatch, fake, U.LIGHT) == dark
    fake.batches = fake.palette = 0
    assert _workshop(monkeypatch, fake, U.LIGHT_VIEW) == (dark[0] + 2, 1)
