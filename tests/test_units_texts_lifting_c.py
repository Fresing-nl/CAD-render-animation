"""Task 0536e (agent C): the lifting texts of `blender/` in the user's units – the rigging, hook, readout, ground and
crane set-up texts. Metric with the point choice reads exactly as before; an Imperial and a decimal-comma case each."""

from types import SimpleNamespace

import pytest

pytest.importorskip("bpy")

from fresing_render.core import units                                              # noqa: E402
from fresing_render.blender import lifting, lifting_rig as RG, setup_crane as SC   # noqa: E402
from fresing_render.blender import ui_lifting as UL                                # noqa: E402

METRIC = units.METRIC_CHOICE
from units_feet import FEET as IMPERIAL  # noqa: E402  (task 0705: written for decimal feet)
COMMA = units.Choice(units.METRIC, decimal=",")


@pytest.fixture
def chosen():
    """Sets the screen's choice for the test and puts it back."""
    old = units.current()

    def use(choice):
        units.set_current(choice)
    yield use
    units.set_current(old)


# ---- ui_lifting ----------------------------------------------------------------------------------------------------

def test_load_mass_metric_as_before(chosen):
    chosen(METRIC)
    assert UL._t(12345.0) == "12.35 t"                  # was f"{t:.2f} t"
    assert UL._t(123456.0) == "123.5 t"                 # was f"{t:.1f} t" from 100 t
    assert UL._m3(1.5) == "1.500 m³"
    assert UL.cog_line((1.0, -2.5, 0.25)) == "x 1.000  y −2.500  z 0.250 m"


def test_load_mass_imperial_and_comma(chosen):
    chosen(IMPERIAL)
    assert UL._t(1000.0).endswith(" lb") and "t" not in UL._t(1000.0)
    assert UL.cog_line((1.0, 0.0, 0.25)).endswith(" ft")
    assert " m³" not in UL._m3(1.5)
    chosen(COMMA)
    assert UL._t(12345.0) == "12,35 t"
    assert UL._m3(1.5) == "1,500 m³"
    assert UL.cog_line((1.0, 0.0, 0.25)) == "x 1,000  y 0,000  z 0,250 m"


def _ro(**kw):
    d = dict(radius=12.345, height=8.0, boom=30.4, boom_angle=55.25, jib=None, second_angle=None)
    d.update(kw)
    return SimpleNamespace(**d)


def test_readout_lines(chosen):
    chosen(METRIC)
    assert UL.readout_lines(_ro(), kept=True) == ["Radius 12.35 m · hook height 8.00 m", "Boom 30.40 m (kept) at 55.2°"]
    assert UL.readout_lines(_ro(jib=10.5, second_angle=15.0))[1] == "Boom 30.40 m at 55.2° · jib 10.5 m at 15.0° to the boom"
    assert UL.readout_lines(_ro(second_angle=-12.0))[1].endswith(" · knuckle −12.0°")
    chosen(IMPERIAL)
    a, b = UL.readout_lines(_ro())
    assert a.startswith("Radius 40.") and " ft · hook height " in a and b.startswith("Boom 99.") and " m " not in b
    chosen(COMMA)
    assert UL.readout_lines(_ro())[0] == "Radius 12,35 m · hook height 8,00 m"


# ---- lifting / lifting_rig / setup_crane ---------------------------------------------------------------------------

def test_boom_words(chosen):
    chosen(METRIC)
    assert lifting.boom_words(SimpleNamespace(boom_m=31.5)) == "boom kept at 31.5 m (your choice)"
    assert lifting.boom_words(SimpleNamespace(boom_m=0.0)) == "the shortest boom that reaches"
    chosen(IMPERIAL)
    assert lifting.boom_words(SimpleNamespace(boom_m=31.5)).endswith(" ft (your choice)")
    chosen(COMMA)
    assert lifting.boom_words(SimpleNamespace(boom_m=31.5)) == "boom kept at 31,5 m (your choice)"


def test_wrap_words(chosen):
    w = {"name": "A", "part": "PIPE", "hitch": "choke", "angle": 120.0, "wll": 1600.0}
    chosen(METRIC)
    assert RG.wrap_words(w) == "Sling A round PIPE – choke 120°, 1.60 t"
    chosen(IMPERIAL)
    assert RG.wrap_words(w).endswith(" lb") and "120°" in RG.wrap_words(w)
    chosen(COMMA)
    assert RG.wrap_words(w) == "Sling A round PIPE – choke 120°, 1,60 t"


def test_ground_problem(chosen, monkeypatch):
    load = SimpleNamespace(name="SKID", rig_state="HUNG")
    monkeypatch.setattr(RG, "ground_gap", lambda scene, ld: {"gap": -0.25, "what": "the ground"})
    chosen(METRIC)
    assert RG.ground_problem(None, load) == "SKID is 0.25 m into the ground: hoist the hook up."
    chosen(IMPERIAL)
    assert RG.ground_problem(None, load).startswith("SKID is 0.8") and " ft into the ground" in RG.ground_problem(None, load)
    chosen(COMMA)
    assert RG.ground_problem(None, load) == "SKID is 0,25 m into the ground: hoist the hook up."


def test_setup_crane_place(chosen):
    chosen(METRIC)
    assert SC.where_words(1.2, -0.5, 3.0) == "at +1.20, −0.50, 3.00 m"
    chosen(IMPERIAL)
    assert SC.where_words(1.2, -0.5, 3.0).endswith(" ft") and SC.where_words(1.2, -0.5, 3.0).startswith("at +3.9")
    chosen(COMMA)
    assert SC.where_words(1.2, -0.5, 3.0) == "at +1,20, −0,50, 3,00 m"
