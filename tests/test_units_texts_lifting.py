"""Task 0536e: lifting texts in the user's units – the helpers 0536e added to `core/units_text.py` (mass, force, moment,
ground pressure, speed) and the Make a crane dialog (`ui_lifting_make`, `lifting_model/params.py`): on the Metric
standard with a point it is the dialog as before (the numbers), else each number is a text in the user's units that is
read back with `units.read` and stored as before. The lifting files' own texts: `test_units_texts_lifting_a/b/c.py`."""

import pytest

from fresing_render.core import units, units_text as ut
from fresing_render.lifting_model import params as P

METRIC = units.METRIC_CHOICE
from units_feet import FEET as IMPERIAL  # noqa: E402  (task 0705: written for decimal feet)
COMMA = units.Choice(units.METRIC, decimal=",")


@pytest.fixture
def chosen():
    old = units.current()

    def use(choice):
        units.set_current(choice)
    yield use
    units.set_current(old)


# ---- the helpers ----------------------------------------------------------------------------------------------------

def test_metric_reads_as_the_old_texts():
    assert ut.t(12.5, 2, choice=METRIC) == "12.50 t" and ut.t(30, choice=METRIC) == "30 t"
    assert ut.kg(25, choice=METRIC) == "25 kg"
    assert ut.kn(122.6, choice=METRIC) == "122.6 kN" and ut.tm(140, choice=METRIC) == "140.0 t·m"
    assert ut.kpa(250, choice=METRIC) == "250 kPa" and ut.speed(9.8, choice=METRIC) == "9.8 m/s"
    assert ut.dist(30.4, choice=METRIC) == "30.4 m" and ut.size(0.0254, "g", choice=METRIC) == "25.4 mm"
    assert ut.cm(0.05, choice=METRIC) == "5 cm" and ut.angle(12.5, choice=METRIC) == "12.5°"
    assert ut.number(1.5, "distance", choice=METRIC) == "1.5"


def test_imperial_lb_kip_kipft_psi():
    assert ut.t(12.5, 2, choice=IMPERIAL) == "27\u00a0558 lb"          # one mass unit: a row and its limit alike
    assert ut.kg(25, choice=IMPERIAL) == "55 lb"
    assert ut.kn(122.6, choice=IMPERIAL) == "27.56 kip"
    assert ut.tm(140, choice=IMPERIAL) == "1012.6 kip·ft"
    assert ut.kpa(250, choice=IMPERIAL) == "36.3 psi"
    assert ut.speed(9.8, choice=IMPERIAL) == "21.9 mph"
    assert ut.dist(30.4, choice=IMPERIAL) == "99.7 ft" and ut.cm(0.05, choice=IMPERIAL) == "1.969 in"


def test_comma_and_own_decimals():
    assert ut.t(12.5, 2, choice=COMMA) == "12,50 t" and ut.kn(1.5, choice=COMMA) == "1,5 kN"
    own = units.Choice(units.METRIC.copy(decimals={"mass": 1}), decimal=".")
    assert ut.t(12.5, 2, choice=own) == "12.5 t"


# ---- the crane dialog's words (params) ------------------------------------------------------------------------------

def test_params_texts_metric_as_before(chosen):
    chosen(METRIC)
    v = P.of_class("AT-40")
    v = dict(v, rated=1500.0)
    probs = [p.text for p in P.validate("AT", v) if p.rule == "range:rated"]
    assert probs == ["Rated capacity: 1500 t is outside 10 … 1200 t."]
    assert P.mass_words("AT", P.of_class("AT-40")).startswith("These masses are without the counterweight: the crane is ")
    assert " t without it" in P.mass_words("AT", P.of_class("AT-40"))


def test_params_texts_imperial(chosen):
    chosen(IMPERIAL)
    v = dict(P.of_class("AT-40"), rated=1500.0)
    probs = [p.text for p in P.validate("AT", v) if p.rule == "range:rated"]
    assert [p.replace("\u00a0", " ") for p in probs] == ["Rated capacity: 3 306 934 lb is outside 22 046 … 2 645 547 lb."]
    assert " lb without it" in P.mass_words("AT", P.of_class("AT-40"))


def test_params_texts_comma(chosen):
    chosen(COMMA)
    v = dict(P.of_class("AT-40"), wind_max=25.5)
    probs = [p.text for p in P.validate("AT", v) if p.rule == "range:wind_max"]
    assert probs == ["Chart wind speed: 25,5 m/s is outside 5 … 20 m/s."]


# ---- the dialog (Blender) -------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy
    fresing_render.unregister()


def _field(kind, key):
    return next(f for f in P.FIELDS[kind] if f.key == key)


def test_metric_dialog_draws_the_numbers(app, chosen):
    from fresing_render.blender import ui_lifting_make as UM
    chosen(METRIC)
    assert not any(UM.in_my_units(f) for f in P.FIELDS["AT"])
    chosen(COMMA)
    assert UM.in_my_units(_field("AT", "Lmax"))                 # a comma: the text, "34,00 m"
    chosen(IMPERIAL)
    assert UM.in_my_units(_field("AT", "Lmax")) and not UM.in_my_units(_field("AT", "sections"))


def test_dialog_round_trip_imperial(app, chosen):
    from fresing_render.blender import ui_lifting_make as UM
    chosen(IMPERIAL)
    m = UM.settings(app.context)
    m.kind, m.start = "AT", "AT-40"
    assert abs(m.at_Lmax - 34.0) < 1e-4
    assert m.at_Lmax_u == "111.5 ft"
    m.at_Lmax_u = "100 ft"                                      # typed in his units, stored in m as before
    assert abs(m.at_Lmax - 30.48) < 1e-4
    m.at_Lmax_u = "30 m"                                         # another unit typed with its word
    assert abs(m.at_Lmax - 30.0) < 1e-4
    m.at_rated_u = "88 000"                                      # a bare number: his unit (lb)
    assert abs(m.at_rated - 39.916) < 1e-3
    m.at_Lmax_u = "1,500"                                        # cannot be read: kept, the reason is drawn
    assert abs(m.at_Lmax - 30.0) < 1e-4 and "did you mean" in UM.TYPED["at_Lmax_u"]
    m.at_Lmax_u = "31 m"
    assert "at_Lmax_u" not in UM.TYPED
    UM.load_class(m, "AT-40")


def test_dialog_round_trip_comma_and_list(app, chosen):
    from fresing_render.blender import ui_lifting_make as UM
    chosen(COMMA)
    m = UM.settings(app.context)
    m.kind, m.start = "CC", "CC-100"
    f = _field("CC", "boom_lengths")
    before = getattr(m, "cc_boom_lengths")
    shown = getattr(m, "cc_boom_lengths_u")
    assert ";" in shown and shown.endswith(" m")
    setattr(m, "cc_boom_lengths_u", "24; 30,5; 36")
    assert getattr(m, "cc_boom_lengths") == "24, 30.5, 36"
    chosen(IMPERIAL)
    setattr(m, "cc_boom_lengths_u", "80, 100, 120 ft")
    assert P.parse_list(getattr(m, "cc_boom_lengths")) == pytest.approx((24.384, 30.48, 36.576))
    assert UM.field_text(f, "24.384, 30.48, 36.576", choice=IMPERIAL) == "80.0, 100.0, 120.0 ft"
    setattr(m, "cc_boom_lengths", before)
    UM.load_class(m, "CC-100")
