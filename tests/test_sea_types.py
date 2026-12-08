"""Task 0402: ocean types, the sea's controls, "(changed)", Custom = an older project's sea, Sea presets, the sea-only
rebuild of a type switch."""

import json
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import sea_settings, surroundings  # noqa: E402
from fresing_render.core import sea  # noqa: E402
from fresing_render.core import sea_types as T


# ---- core ---------------------------------------------------------------------------------------------------------

def test_eleven_types_and_controls():
    assert len(T.ORDER) == 11 and set(T.ORDER) == set(T.TYPES)
    assert "SEVERE_STORM" in T.TYPES
    assert len(T.SIMPLE) == 9 and len(T.MORE) == 16        # the owner's picks (study 0396) + Hs, Tp up front (0554)
    assert T.ENUM_ORDER[0] == T.CUSTOM
    for c in T.CONTROLS:
        assert c.tip and c.tip[0].isupper() and "\n" not in c.tip


@pytest.mark.parametrize("tid", T.ORDER)
def test_every_type_measures_back_within_5_percent(tid):
    """0396's check: Hs and Tp measured back from the drawn sea (16 drifting buoys, 30 min) vs the type's numbers."""
    spec = T.type_spec(tid)
    m = sea.measure(sea.drawn(spec))
    hs = sea.hs_total(spec)
    assert abs(m["hs"] / hs - 1.0) < 0.05, (tid, m, hs)
    assert abs(m["tp"] / sea.peak_period(spec) - 1.0) < 0.05, (tid, m)
    assert not sea.warnings(spec), tid


def test_severe_storm_numbers():
    spec = T.type_spec("SEVERE_STORM")
    assert 10.0 <= spec.hs <= 12.0 and 13.0 < spec.tp < 14.0
    assert sea.steepness(spec.hs, spec.tp) < sea.steepness_limit(spec.tp)     # a sea that can stand
    assert sea.sea_state_code(sea.hs_total(spec)) == 8
    assert sea.spec_bft(spec) == 11


def test_wind_sea_of_a_type_is_the_apps_own():
    v = T.type_values("NORTH_SEA")
    assert {k: v[k] for k in ("hs", "tp", "gamma")} == T.from_wind(v["beaufort"], v["fetch"])


def test_directions_seen_from_the_vessel():
    v = T.type_values("NORTH_SEA")
    base = T.spec_of(v)
    assert base.toward == 0.0 and base.swells[0].toward == pytest.approx(-60.0)    # the study's sea, as typed
    v["from_deg"] = 45.0                                   # from the starboard bow: runs to +x and -y
    turned = T.spec_of(v)
    assert turned.toward == pytest.approx(-45.0)
    assert turned.swells[0].toward == pytest.approx(-105.0)  # the swell turns with the waves
    assert T.spec_of(v).current[1] == pytest.approx(base.current[1])     # the current does not


def test_changed():
    v = T.type_values("BALTIC")
    assert T.title("BALTIC", v) == "Baltic" and not T.changed_keys(v, "BALTIC")
    v["sea_moving"] = False                                # a look switch: still the type
    assert not T.changed_keys(v, "BALTIC")
    v["hs"] = 2.0
    assert T.changed_keys(v, "BALTIC") == ["hs"]
    assert T.title("BALTIC", v) == "Baltic (changed)"
    assert T.title(T.CUSTOM, v) == "Custom"


def test_white_caps_follow_the_wind_on_the_types_own_sea():
    """Point 4: the threshold is calibrated on the Spec's own foam field: the covered share is Monahan's for its wind,
    x the foam amount."""
    spec = T.type_spec("STORM")
    want = sea.whitecap_coverage(sea.bft_to_ms(9)) * T.TYPES["STORM"].foam
    assert T.coverage(spec) == pytest.approx(want, rel=0.25)
    full = T.spec_of(dict(T.type_values("STORM"), foam_amount=1.0))
    assert T.coverage(full) == pytest.approx(want / T.TYPES["STORM"].foam, rel=0.3)
    assert T.TYPES["STORM"].foam <= 0.4 and T.TYPES["SEVERE_STORM"].foam <= 0.3    # owner, 3 Dec: fewer, smaller caps
    assert T.foam_threshold(T.type_spec("HARBOUR")) == sea.THRESHOLD_MAX      # foam 0: none


def test_preset_round_trip_and_bad_files():
    v = dict(T.type_values("ATLANTIC"), hs=1.7, seed=12, quality="LOW", bigger_wave=True)
    tid, back, notes = T.read_preset(T.preset_text("ATLANTIC", v, "Mine"))
    assert tid == "ATLANTIC" and not notes
    assert back == {k: (round(x, 6) if isinstance(x, float) else x) for k, x in v.items()}
    with pytest.raises(T.PresetError):
        T.read_preset("not json")
    with pytest.raises(T.PresetError):
        T.read_preset(json.dumps({"format": "other"}))
    with pytest.raises(T.PresetError):
        T.read_preset(json.dumps({"format": T.FORMAT, "version": 99, "values": {}}))
    tid, back, notes = T.read_preset(json.dumps({"format": T.FORMAT, "version": 1, "type": "MARS",
                                                 "values": {"hs": "x", "nope": 1, "tp": 7, "quality": "ULTRA"}}))
    assert tid == T.CUSTOM and back == {"tp": 7.0} and len(notes) == 4


# ---- in Blender ---------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented block", None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    root["fr_kind"] = "assembly"
    me = bpy.data.meshes.new("Block")
    me.from_pydata([(x, y, z) for x in (-20, 20) for y in (-6, 6) for z in (0, 5)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new("Block", me)
    sc.collection.objects.link(ob)
    ob.parent = root
    ob["fr_kind"] = "part"
    ob["fr_uid"] = "block"
    bpy.context.view_layer.update()
    s = sc.fresing
    s.live_update = False
    s.background = "SEA"
    s.water_level = 2.0
    s.live_update = True
    return sc


def _sea_ob():
    return next(o for o in bpy.data.objects if o.get(surroundings.TAG) == "sea")


def _build(sc):
    from fresing_render.blender import world
    world.apply(sc, sc.fresing)
    bpy.context.view_layer.update()


def test_custom_is_todays_sea(scene):
    """An older project (no type saved) = Custom: the sea of its Calm / Rough / From the wind, unchanged."""
    s = scene.fresing
    assert s.sea.type == T.CUSTOM and sea_settings.spec(scene) is None
    for state in ("CALM", "ROUGH"):
        s.sea_state = state
        _build(scene)
        mat = _sea_ob().data.materials[0]
        assert json.loads(mat["fr_waves"]) == [[round(v, 7) for v in r] for r in sea.of_state(state)]
        assert "fr_deep" not in mat and "fr_foam_th" not in mat
    assert sea_settings.title(scene) == "Rough"


def test_picking_a_type_draws_it_and_only_the_sea_is_built_again(scene):
    s = scene.fresing
    _build(scene)
    deck = [o.name for o in bpy.data.objects if o.get(surroundings.TAG) and o.get(surroundings.TAG)
            not in surroundings.SEA_ROLES]
    keep = {n: bpy.data.objects[n].as_pointer() for n in deck}
    t0 = time.perf_counter()
    s.sea.type = "TROPICAL"
    ms = (time.perf_counter() - t0) * 1000.0
    print(f"type switch: {ms:.0f} ms")
    spec = sea_settings.spec(scene)
    want = T.type_spec("TROPICAL")
    assert spec.hs == pytest.approx(want.hs, rel=1e-5) and spec.swells[0].tp == pytest.approx(want.swells[0].tp)
    assert s.sea_clarity == 30.0 and s.sea_depth == 30.0
    mat = _sea_ob().data.materials[0]
    assert len(json.loads(mat["fr_waves"])) == sea.N_SPEC
    assert tuple(mat["fr_deep"]) == pytest.approx(T.TYPES["TROPICAL"].colours[0])
    assert mat["fr_foam_th"] == pytest.approx(T.foam_threshold(spec))
    for n, ptr in keep.items():                             # the surroundings other than the sea stood
        assert bpy.data.objects.get(n) is not None and bpy.data.objects[n].as_pointer() == ptr
    assert sea_settings.title(scene) == "Tropical"
    s.sea.hs = 1.5                                          # a More control: "(changed)", drawn at once
    assert sea_settings.title(scene) == "Tropical (changed)"
    assert sea_settings.spec(scene).hs == pytest.approx(1.5)
    sea_settings.reset(scene)
    assert sea_settings.title(scene) == "Tropical"
    s.sea.type = T.CUSTOM                                   # back: today's sea, the type's values kept
    assert json.loads(_sea_ob().data.materials[0]["fr_waves"]) == \
        [[round(v, 7) for v in r] for r in sea.of_state(s.sea_state)]


def test_how_rough_and_sea_state_set_the_waves(scene):
    s = scene.fresing
    s.live_update = False
    s.sea.type = "BALTIC"
    s.sea.beaufort = 7.0
    assert s.sea.hs == pytest.approx(T.from_wind(7.0, s.sea.fetch)["hs"], abs=1e-3)
    s.sea.fetch = 10.0                                      # a short fetch: lower waves
    assert s.sea.hs < T.from_wind(7.0, 60.0)["hs"]
    s.sea.state_code = 6
    hs = sea.hs_total(sea_settings.spec(scene))
    assert 4.0 <= hs <= 6.0 and s.sea.state_code == 6
    assert "(changed)" in sea_settings.title(scene)


def test_preset_save_and_load(scene, tmp_path, monkeypatch):
    from fresing_render.blender import locations
    monkeypatch.setattr(locations, "save_folder", lambda kind, make=True: str(tmp_path))
    monkeypatch.setattr(locations, "made", lambda folder: None)
    s = scene.fresing
    s.live_update = False
    s.sea.type = "STORM"
    s.sea.hs = 7.5
    s.sea.from_deg = 90.0
    path = sea_settings.save_preset(scene, "Our storm")
    assert os.path.basename(path) == "Our storm" + T.EXT
    s.sea.type = "LAKE"
    assert sea_settings.title(scene) == "Lake"
    assert sea_settings.load_preset(scene, path) == []
    assert s.sea.type == "STORM" and s.sea.hs == pytest.approx(7.5) and s.sea.from_deg == pytest.approx(90.0)
    assert sea_settings.title(scene) == "Storm (changed)"
    with pytest.raises(ValueError):
        sea_settings.save_preset(scene, "   ")


def test_every_types_numbers_fit_its_settings():
    """Picking a type must not clamp a number (Harbour's swell crest length 4 was clamped to 10: "(changed)")."""
    s = bpy.context.scene.fresing
    sea_rna, s_rna = s.sea.bl_rna.properties, s.bl_rna.properties
    for tid in T.ORDER:
        for k, v in T.type_values(tid).items():
            p = (s_rna if k in T.SHARED else sea_rna)[k]
            if p.type in ("FLOAT", "INT"):
                assert p.hard_min <= v <= p.hard_max, (tid, k, v)


def test_a_types_white_caps_win_over_the_weathers_foam():
    """The demo has Weather & time on: its foam channel took the Severe storm's white caps away (seen in a render)."""
    assert surroundings._foam_threshold_socket(None, 11.0, True, 0.42) == pytest.approx(0.42)
