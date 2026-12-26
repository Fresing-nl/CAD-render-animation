"""Task 0480g: an exploded view's slider in the Client view (the owner's pick P2 of study 0480) and the Exploded views
window under the Client view's lock (review 0551, 0480c #3), Blender as a Python module.

#3: with the lock on, nothing in the Exploded views window changes the project – typed X / Y / Z mm, From / To, Shown,
the list's row, Kind, Spread and a rename are put back; Explode stays refused. P2: the views' sliders in the top bar's
Lead motions drop-down show a view at a % (a realistic one round by round), never write a row, a field, the active
view or a key, keep the CAD places in a save, and leaving the Client view puts the model back as it was. Above
``xviews.BIG`` objects the slider moves a stand-in and the pieces once it stands still. The clicks in a window:
tools/ui_test_client_keys.py (the drop-down's slider).
"""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import lock, workspaces, xview_client, xviews  # noqa: E402

CRANE = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def crane(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    workspaces.switch(sc, "All functions")
    yield sc
    workspaces.switch(bpy.context.scene, "All functions")      # a test may have opened its saved copy


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def two_views(sc):
    """Two views of the whole model (Levels and Radial), both made by Explode, the CAD places standing."""
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    assert bpy.ops.fresing.xv_new() == {"FINISHED"}
    v = xviews.active_view(sc)
    v.kind = "RADIAL"
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = 0
    xviews._S["quiet"] = False
    xviews.reset(sc)
    bpy.context.view_layer.update()
    assert len(sc.fresing.exploded_views) == 2 and not xviews.shown_now(sc)


def fields(sc):
    """Everything the project keeps of its exploded views (the lock's before / after compare)."""
    s = sc.fresing
    out = {"index": s.exploded_views_index}
    for v in s.exploded_views:
        out[v.name] = (v.kind, round(v.spread, 9), v.target,
                       [(r.uid, tuple(round(x, 9) for x in r.offset), r.keep, r.order_only, r.together, r.win_set,
                         round(r.win_start, 6), round(r.win_end, 6)) for r in v.parts])
    return out


def bases(sc):
    return {o.name: np.array(o.matrix_basis) for o in sc.objects}


def keys(sc):
    return sum(1 for o in sc.objects if o.animation_data is not None and o.animation_data.action is not None)


def same_places(a, b, tol=1e-6):
    return set(a) == set(b) and max(float(np.abs(a[k] - b[k]).max()) for k in a) <= tol


def client(sc):
    workspaces.switch(sc, "Client view")
    assert lock.ON[0] and workspaces.locked(sc) and xviews.locked(sc)


def test_the_window_changes_nothing_under_the_lock(crane):
    """0551's proof (0480c #3): typed mm wrote a row and moved the trolley 0.94 m. Now every field is put back."""
    sc = crane
    two_views(sc)
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}          # the first view shown, as the window leaves it
    before, places, n_keys = fields(sc), bases(sc), keys(sc)
    client(sc)
    try:
        assert not lock.allowed("fresing.xv_explode") and not bpy.ops.fresing.xv_explode.poll()
        assert not lock.allowed("fresing.xv_window")
        st = xviews.state()
        st.current = ob(sc, "TROLLEY.ASM")["fr_uid"]
        st.x_mm = st.x_mm + 250.0
        st.y_mm = 40.0
        st.win_from = 30.0
        st.shown = 50.0
        v = sc.fresing.exploded_views[0]
        v.kind = "X" if v.kind != "X" else "LEVELS"
        v.spread = 2.5
        v.name = "Renamed"
        sc.fresing.exploded_views_index = 1
        bpy.context.view_layer.update()
        assert fields(sc) == before
        assert st.shown == pytest.approx(100.0)
        assert same_places(bases(sc), places) and keys(sc) == n_keys
    finally:
        workspaces.switch(sc, "All functions")
    # without the lock the same fields work again (they were refused, not broken)
    st = xviews.state()
    st.current = ob(sc, "TROLLEY.ASM")["fr_uid"]
    st.x_mm = st.x_mm + 250.0
    assert fields(sc) != before


def test_the_page_is_read_only_under_the_lock(crane):
    from fresing_render.blender import ui_xviews

    class Lay:
        def __init__(self):
            self.enabled = True
            self.texts, self.kids = [], []

        def __getattr__(self, name):
            return self._any

        def _any(self, *a, **k):
            if "text" in k:
                self.texts.append(k["text"])
            c = Lay()
            self.kids.append(c)
            return c

        def column(self, *a, **k):
            c = Lay()
            self.kids.append(c)
            return c

    sc = crane
    assert bpy.ops.fresing.xv_explode() == {"FINISHED"}
    lay = Lay()
    ui_xviews.draw_page(lay, bpy.context)
    assert not any("read only" in t for t in lay.texts)
    client(sc)
    try:
        lay = Lay()
        ui_xviews.draw_page(lay, bpy.context)
        assert any("read only" in t for t in lay.texts)
        assert lay.kids and any(k.enabled is False for k in lay.kids)
    finally:
        workspaces.switch(sc, "All functions")


def test_the_client_views_slider_shows_a_view_and_changes_nothing(crane, tmp_path):
    sc = crane
    two_views(sc)
    before, places, n_keys = fields(sc), bases(sc), keys(sc)
    tro = ob(sc, "TROLLEY.ASM")
    cad = np.array(tro.matrix_world)
    client(sc)
    try:
        wm = bpy.context.window_manager
        assert list(wm.fresing_xv_client)[:2] == [0.0, 0.0]
        # view 2 (Radial) at 50 % while view 1 stays the active one
        vals = list(wm.fresing_xv_client)
        vals[1] = 50.0
        wm.fresing_xv_client = vals
        bpy.context.view_layer.update()
        assert wm.fresing_xv_client[1] == pytest.approx(50.0) and wm.fresing_xv_client[0] == 0.0
        p = xviews.plan(sc, sc.fresing.exploded_views[1])
        uid = tro["fr_uid"]
        assert uid in p
        half = np.array(xviews.world_at(tro, p[uid][0], 0.5))
        assert np.abs(np.array(tro.matrix_world) - half).max() < 1e-5
        assert np.abs(np.array(tro.matrix_world) - cad).max() > 0.05      # it moved
        assert fields(sc) == before and keys(sc) == n_keys                 # nothing of the project changed
        # a save keeps the CAD places and the slider's view stands again afterwards
        path = str(tmp_path / "client.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
        bpy.context.view_layer.update()
        assert wm.fresing_xv_client[1] == pytest.approx(50.0)
        assert np.abs(np.array(tro.matrix_world) - half).max() < 1e-5
        # the other view's slider takes over; the ▶ operator is allowed and plays (no window: straight to the end)
        assert lock.allowed("fresing.xv_slide") and bpy.ops.fresing.xv_slide.poll()
        assert bpy.ops.fresing.xv_slide(index=0) == {"FINISHED"}
        assert wm.fresing_xv_client[0] == pytest.approx(100.0) and wm.fresing_xv_client[1] == 0.0
        assert bpy.ops.fresing.xv_slide(index=0, to=25.0) == {"FINISHED"}
        assert wm.fresing_xv_client[0] == pytest.approx(25.0)
        assert fields(sc) == before and keys(sc) == n_keys
    finally:
        workspaces.switch(sc, "All functions")
    bpy.context.view_layer.update()
    assert same_places(bases(sc), places)                                  # leaving puts the model back


def test_the_saved_file_keeps_the_cad_places(crane, tmp_path):
    sc = crane
    two_views(sc)
    places = bases(sc)
    client(sc)
    try:
        xview_client.slide(sc, 1, 80.0)
        path = str(tmp_path / "saved.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    finally:
        workspaces.switch(sc, "All functions")
    bpy.ops.wm.open_mainfile(filepath=path)
    sc2 = bpy.context.scene
    # task 0551b: the view the slider showed is shown again at load, worked out from its choices – the file's own
    # places are the CAD ones (put away, nothing else moves)
    at = sc2[xviews.SAVED_KEY]
    assert at["view"] == sc2.fresing.exploded_views[1].name and at["shown"] == pytest.approx(0.8)
    assert xviews.shown_now(sc2)
    xviews.reset(sc2)
    bpy.context.view_layer.update()
    got = {o.name: np.array(o.matrix_basis) for o in sc2.objects}
    assert same_places({k: got[k] for k in places if k in got}, {k: places[k] for k in places if k in got})


def test_leaving_puts_back_the_view_shown_before(crane):
    sc = crane
    two_views(sc)
    xviews.show(sc, 0.6)                       # the active view at 60 % when the lock goes on
    bpy.context.view_layer.update()
    places = bases(sc)
    client(sc)
    try:
        xview_client.slide(sc, 1, 100.0)
        bpy.context.view_layer.update()
        assert not same_places(bases(sc), places)
    finally:
        workspaces.switch(sc, "All functions")
    bpy.context.view_layer.update()
    assert same_places(bases(sc), places)


def test_a_big_model_slides_a_stand_in_then_the_pieces(crane, monkeypatch):
    sc = crane
    two_views(sc)
    monkeypatch.setattr(xviews, "BIG", 0)
    places = bases(sc)
    client(sc)
    try:
        xview_client.slide(sc, 0, 70.0)
        assert xviews._S["stand"] is not None and xviews._S["stand"]["view"] == sc.fresing.exploded_views[0].name
        assert same_places(bases(sc), places)                             # only the stand-in moved
        assert bpy.context.window_manager.fresing_xv_client[0] == 0.0 or xviews._S["stand"]
        lines = xviews._stand_boxes(sc, xviews.model(sc), 0.7, sc.fresing.exploded_views[0])
        assert len(lines) > 0
        xviews._S["stand"]["since"] -= 10.0
        xviews._settle()                                                  # the slider stood still: the pieces follow
        bpy.context.view_layer.update()
        assert xviews._S["stand"] is None and not same_places(bases(sc), places)
        assert bpy.context.window_manager.fresing_xv_client[0] == pytest.approx(70.0)
    finally:
        workspaces.switch(sc, "All functions")


def test_the_drop_down_lists_the_views(crane):
    from fresing_render.blender import ui_lead_motions

    class Lay:
        def __init__(self, log):
            self.log = log
            self.ui_units_x = 0
            self.alignment = ""

        def __getattr__(self, name):
            def f(*a, **k):
                self.log.append((name, a, k))
                return Lay(self.log)
            return f

    sc = crane
    log = []
    ui_lead_motions.draw_menu(Lay(log), bpy.context)
    assert not any(a[:2] == ("fresing_xv_client",) or (len(a) > 1 and a[1] == "fresing_xv_client")
                   for _n, a, _k in log)
    two_views(sc)
    for locked in (False, True):
        if locked:
            client(sc)
        try:
            log = []
            ui_lead_motions.draw_menu(Lay(log), bpy.context)
            props = [k.get("index") for n, a, k in log if n == "prop" and len(a) > 1 and a[1] == "fresing_xv_client"]
            assert props == [0, 1]
            ops = [a[0] for n, a, _k in log if n == "operator"]
            assert ops.count("fresing.xv_slide") == 2
            texts = [k.get("text") for n, _a, k in log if n == "label"]
            assert sc.fresing.exploded_views[1].name in texts
        finally:
            if locked:
                workspaces.switch(sc, "All functions")
