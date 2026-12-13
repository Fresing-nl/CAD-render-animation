"""Task 0403: vessel motion on an ocean type, inside Blender (bpy as a module).

Custom (Calm / Rough / From the wind) keeps its rig key, its terms and its swell; on an ocean type the rig is
``core.spec_motion`` of the rows the sea draws (no swell added: the sea's Geometry Nodes rows are the Spec's 64), the
Heading row is the sea's "Waves from", the bow either way gives the same sea seen from the vessel, the rig is built
again for what moves things (Hs, Waves from, current …) and not for the looks (foam, ripples, colours)."""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import sea_settings, surroundings, vessel_motion as VM  # noqa: E402
from fresing_render.core import sea as S, vessel_motion as V  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()


@pytest.fixture(scope="module")
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    s.env_detail = "DETAILED"
    s.background = "SEA"
    s.vessel.enabled = True
    update()
    return sc


def _key(sc):
    return str(VM.rig("vessel").get("fr_key", ""))


def test_custom_keeps_its_key_terms_and_swell(scene):
    sc = scene
    s = sc.fresing
    sea_settings.apply_type(sc, "CUSTOM")
    s.sea_state = "ROUGH"
    update()
    st = VM.core_settings(sc)
    assert st.sea == ""
    assert "|sea" not in V.key(st) and "|sea" not in _key(sc)
    mo = VM.motion(sc)
    want = V.motion(st, VM._sea_waves(sc))
    for ch in ("heave", "roll", "pitch"):
        assert getattr(mo, ch).terms == getattr(want, ch).terms
    assert VM.swell_rows(s) and VM.swell_key(s)


def test_a_type_moves_the_vessel_by_its_own_rows(scene):
    sc = scene
    s = sc.fresing
    sea_settings.apply_type(sc, "NORTH_SEA")
    update()
    assert VM.swell_rows(s) == [] and VM.swell_key(s) == ""
    st = VM.core_settings(sc)
    assert st.sea == S.motion_key(surroundings.sea_spec(s)) and st.sea
    assert "|sea" in _key(sc)
    rows, lam = surroundings.own_waves(s)
    want, _z = V.spec_motion(rows, st.length, st.beam, st.centre, st.roll_period, st.strength, lam=lam)
    mo = VM.motion(sc)
    for ch in ("heave", "roll", "pitch"):
        assert np.allclose(np.array(getattr(mo, ch).terms), np.array(getattr(want, ch).terms))
    # the drawn sea has the Spec's rows and nothing more (no legacy swell with vessel motion on)
    sea = VM._sea_object()
    mat = sea.data.materials[0]
    assert len(json.loads(mat.get("fr_waves", "[]"))) == S.N_SPEC
    assert "North Sea" in VM.header(sc)


def test_heading_is_the_seas_waves_from(scene):
    sc = scene
    s = sc.fresing
    sea_settings.apply_type(sc, "NORTH_SEA")
    assert bpy.ops.fresing.vessel_waves_from(heading="BEAM") == {"FINISHED"}
    assert s.sea.from_deg == pytest.approx(90.0)
    assert VM.waves_from(sc) == ("BEAM", pytest.approx(90.0))
    k_beam = _key(sc)
    s.sea.from_deg = -45.0
    assert VM.waves_from(sc)[0] == "BOW"
    assert bpy.ops.fresing.vessel_waves_from(heading="STERN") == {"FINISHED"}
    assert s.sea.from_deg == pytest.approx(-135.0)          # (stays on the side it was on)
    s.sea.from_deg = 30.0
    assert VM.waves_from(sc) == (None, pytest.approx(30.0))
    assert _key(sc) != k_beam


def test_looks_rebuild_no_rig_what_moves_does(scene):
    sc = scene
    s = sc.fresing
    sea_settings.apply_type(sc, "NORTH_SEA")
    k = _key(sc)
    s.sea.foam_amount = 0.3
    s.sea.ripples = 0.5
    assert _key(sc) == k
    s.sea.chop = 0.2                   # (the crest push: the mean water the hull rides on – it moves the rig)
    assert _key(sc) != k
    k = _key(sc)
    sea_settings.typed(s.sea, "hs", 3.0)
    assert _key(sc) != k
    k = _key(sc)
    s.sea.current = 1.2
    assert _key(sc) != k


def test_bow_either_way_gives_the_same_sea_seen_from_the_vessel(scene):
    sc = scene
    s = sc.fresing
    sea_settings.apply_type(sc, "NORTH_SEA")
    s.weather.bow = "NEG_X"
    a = surroundings.sea_spec(s)
    s.weather.bow = "POS_X"
    b = surroundings.sea_spec(s)
    s.weather.bow = "AUTO"
    assert b.toward == pytest.approx(S._wrap_deg(a.toward + 180.0))
    assert b.current[1] == pytest.approx(S._wrap_deg(a.current[1] + 180.0))
    for sa, sb in zip(a.swells, b.swells):
        assert sb.toward == pytest.approx(S._wrap_deg(sa.toward + 180.0))


def test_what_moves_things_is_in_the_rebake_keys_and_the_looks_are_not(scene):
    """The re-bake route (vessel_motion.follow -> paths.motion_changed / flex / cameras, force=False) asks
    ``vessel_motion.motion_key`` and ``paths.water_key``: they change for the type, Hs, Waves from, a swell and the
    current, and not for foam, ripples, chop, foam fade or quality (a counter of changes)."""
    from fresing_render.blender import paths
    sc = scene
    s = sc.fresing
    s.weather.bow = "NEG_X"                 # (a fixed bow: "from the hull" is read again at the next sea build)
    sea_settings.apply_type(sc, "NORTH_SEA")
    sea_settings.apply_type(sc, "NORTH_SEA")

    def keys():
        return (VM.motion_key(sc), paths.water_key(sc))

    changes = 0
    k = keys()
    for look in (lambda: setattr(s.sea, "foam_amount", 0.4), lambda: setattr(s.sea, "ripples", 0.7),
                 lambda: setattr(s.sea, "foam_fade", 6.0)):
        look()
        changes += keys() != k
        k = keys()
    assert changes == 0
    for move in (lambda: sea_settings.typed(s.sea, "hs", 2.6), lambda: sea_settings.typed(s.sea, "tp", 7.5),
                 lambda: setattr(s.sea, "from_deg", 70.0), lambda: setattr(s.sea, "swell_hs", 1.1),
                 lambda: setattr(s.sea, "current", 0.9), lambda: setattr(s.sea, "chop", 0.3),
                 lambda: sea_settings.apply_type(sc, "STORM")):
        move()
        changes += keys() != k
        k = keys()
    assert changes == 7
    cur = json.loads(paths.water_key(sc))[-1]
    assert isinstance(cur, list) and len(cur) == 2
    sea_settings.apply_type(sc, "CUSTOM")
    assert len(json.loads(paths.water_key(sc))) == 3         # (Custom: the key as before task 0403)
