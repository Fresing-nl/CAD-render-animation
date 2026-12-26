"""Task 0536i: the 3D page speaks the project's "Units for outputs".

``fresing_render/web/fr_units.js`` is the page's twin of ``core/units.show``: run under node, it must give the same
strings for the kinds the page shows (Sizes, Distances, Mass, Angle, Speed, Sea speed) – Metric, Imperial and with a
decimal comma, with the knot symbol kt, feet + inches, chosen decimals. The page's settings carry the choice; the page's
numeric data stays SI.
"""
import json
import math
import os
import random
import shutil
import subprocess

import pytest

from fresing_render.core import units as U
from fresing_render.core import web3d_env as env

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "..", "fresing_render", "web")
UNITS_JS = os.path.join(WEB, "fr_units.js")
MEASURE_JS = os.path.join(WEB, "fr_measure.js")
NODE = shutil.which("node")
PAGE_KINDS = ("size", "distance", "mass", "angle", "speed", "sea_speed")

needs_node = pytest.mark.skipif(NODE is None, reason="no node")


def _node(code: str):
    out = subprocess.run([NODE, "-e", code], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def _values(n=200, seed=536):
    rnd = random.Random(seed)
    vals = [0.0, -0.0, 1e-9, -1e-9, 0.00005, 0.0125, 0.125, 0.0135, 0.6921, 1.0, 12.5, 999.95, 12345.678, -0.0025,
            -1234.5, 0.05, 0.15, 0.25, 0.35, 2.675, 1.005, 1e6, 0.30479999, 1 / 3]
    while len(vals) < n:
        e = rnd.uniform(-5, 5)
        v = rnd.choice((-1, 1)) * 10 ** e
        if rnd.random() < 0.3:                      # numbers on a grid: ties and exact roundings
            v = round(v, rnd.randint(0, 4))
        vals.append(v)
    return vals


CHOICES = {
    "metric": U.Choice(U.METRIC, decimal="."),
    "imperial": U.Choice(U.IMPERIAL, decimal="."),
    "comma": U.Choice(U.METRIC, decimal=","),
    "imperial_comma_kt": U.Choice(U.IMPERIAL.copy(knot="kt"), decimal=","),
    "own": U.Choice(U.Preset("Site", units={"size": "ft_in", "distance": "km", "mass": "sh_tn", "angle": "rad",
                                            "speed": "kn", "sea_speed": "m_s"},
                             decimals={"size": 2, "distance": 4, "mass": 1}, fraction=32), decimal=","),
    "cm_m_ft": U.Choice(U.Preset("Mix", units={"size": "cm", "distance": "ft", "mass": "kg", "speed": "km_h",
                                               "sea_speed": "mph"}), decimal="."),
}


@needs_node
@pytest.mark.parametrize("name", sorted(CHOICES))
def test_the_page_writes_numbers_as_units_show(name):
    ch = CHOICES[name]
    vals = _values()
    cases = [(v, k, {}) for v in vals for k in PAGE_KINDS]
    cases += [(v, "size", {"decimals": 2}) for v in vals[:60]]
    cases += [(v, "distance", {"trim": True}) for v in vals[:60]]
    cases += [(v, "size", {"sig": 3}) for v in vals[:60]]
    cases += [(v, "size", {"word": False}) for v in vals[:60]]
    cases += [(v, "size", {"unit": "ft_in"}) for v in vals[:60]]
    js_cases = [[v if v != 0 or math.copysign(1, v) > 0 else "-0", k, o] for v, k, o in cases]
    code = (f"const U = require({json.dumps(UNITS_JS)}); const c = U.choice({json.dumps(ch.as_units())});"
            f"const cases = {json.dumps(js_cases)};"
            "console.log(JSON.stringify(cases.map(x => U.show(x[0] === '-0' ? -0 : x[0], x[1], c, x[2]))));")
    got = _node(code)
    for (v, k, o), js in zip(cases, got):
        want = U.show(v, k, choice=ch, **o)
        assert js == want, (name, v, k, o, js, want)


@needs_node
def test_the_tables_are_the_same():
    """Every unit of every kind: the same word, factor and decimals; the same Metric and Imperial sets."""
    got = _node(f"const U = require({json.dumps(UNITS_JS)}); console.log(JSON.stringify("
                "{k: U.KINDS, m: U.METRIC_UNITS, i: U.IMPERIAL_UNITS}));")
    assert got["m"] == U.METRIC_UNITS and got["i"] == U.IMPERIAL_UNITS
    assert set(got["k"]) == set(U.KINDS)
    for kind, units in U.KINDS.items():
        assert set(got["k"][kind]) == set(units), kind
        for key, u in units.items():
            j = got["k"][kind][key]
            assert (j["word"], j["decimals"]) == (u.word, u.decimals), (kind, key)
            assert abs(j["factor"] - u.factor) <= 1e-15 * u.factor, (kind, key)
            assert abs(j["scale"] - u.scale) <= 1e-12 * u.scale, (kind, key)


@needs_node
def test_metric_and_imperial_on_the_page_keep_the_exported_sign():
    exported = CHOICES["imperial_comma_kt"].as_units()
    got = _node(f"const U = require({json.dumps(UNITS_JS)}); const e = {json.dumps(exported)};"
                "const m = U.builtin('metric', e), i = U.builtin('imperial', e), x = U.choice(e);"
                "console.log(JSON.stringify([U.show(0.0135, 'size', m), U.show(0.0135, 'size', i),"
                " U.show(2.0, 'sea_speed', m), U.system(m), U.system(i), U.system(x), x.name]));")
    assert got == ["13,5 mm", "0,531 in", "3,9 kt", "metric", "imperial", "imperial", "Imperial"]


@needs_node
def test_the_measure_tool_follows_the_units():
    """fr_measure.js: without units its old mm texts; with units the app's own measure rule (below 1 m Sizes,
    from 1 m Distances – ``core/measure.mine``)."""
    from fresing_render.core import measure as core
    code = (f"const M = require({json.dumps(MEASURE_JS)}); const U = require({json.dumps(UNITS_JS)});"
            "const out = [M.mm(0.0135), M.mm(1.2345), M.angleText(45)];"
            f"M.setUnits(U.choice({json.dumps(CHOICES['imperial'].as_units())}));"
            "out.push(M.mm(0.0135), M.mm(1.2345), M.mm(-0.5), M.angleText(45));"
            f"M.setUnits(U.choice({json.dumps(CHOICES['comma'].as_units())}));"
            "out.push(M.mm(0.0135), M.mm(1.2345), M.angleText(45.25));"
            "M.setUnits(null); out.push(M.mm(0.0135));"
            "console.log(JSON.stringify(out));")
    got = _node(code)
    imp, com = CHOICES["imperial"], CHOICES["comma"]
    assert got[:3] == ["13.5 mm", "1\u2009234.5 mm", "45.0°"]
    assert got[3:7] == [core.mine(0.0135, choice=imp), core.mine(1.2345, choice=imp), core.mine(-0.5, choice=imp),
                        U.show(math.radians(45), "angle", choice=imp)]
    assert got[3:5] == ["0.531 in", "4′ 5/8″"]                  # task 0705: Imperial's distances in feet + inches
    assert got[7:10] == [core.mine(0.0135, choice=com), core.mine(1.2345, choice=com),
                         U.show(math.radians(45.25), "angle", choice=com)]
    assert got[10] == "13.5 mm"


def test_the_page_carries_the_choice_and_the_data_stays_si():
    """The same page in Metric and Imperial: only the ``units`` block differs; the page holds the twin."""
    st = {"views": [], "sky": {"kind": "SKY"}, "bounds": [0.0, 1.0, 2.5]}
    glb = b"glTF" + bytes(64)
    pages = {}
    for name in ("metric", "imperial"):
        s = dict(st, units=env.units_block(CHOICES[name]))
        pages[name] = env.page_html("t", glb, s, {})
    def settings(page):
        start = page.index('id="fr-env">') + len('id="fr-env">')
        return json.loads(page[start:page.index("</script>", start)])
    a, b = settings(pages["metric"]), settings(pages["imperial"])
    assert a.pop("units")["units"]["size"] == "mm" and b.pop("units")["units"]["size"] == "in"
    assert a == b
    assert env.page_glb(pages["metric"]) == env.page_glb(pages["imperial"]) == glb
    assert "FRUnits" in pages["metric"] and env.SCRIPTS.index(env.UNITS_FILE) < env.SCRIPTS.index(env.MEASURE_FILE)
    blk = env.units_block(CHOICES["imperial_comma_kt"])
    assert blk["decimal"] == "," and blk["knot"] == "kt" and U.from_dict(blk)[0].units == U.IMPERIAL_UNITS


# ---------------------------------------------------------------------------------------------------------------------
# labels' live fields in videos, stills and the page's Film (``callouts.label_text`` -> ``core.callouts.fill``)

def test_label_fields_without_a_choice_are_as_before():
    from fresing_render.core import callouts as C
    t = "Load {load} t\nRadius {radius} m\nSpeed {speed} m/min\nTop {top} kN · {use} % · {worst}"
    v = dict(load=12.5, radius=23.456, speed=3.25, top=1234.5, use=55.2, worst="OK")
    want = "Load 12.50 t\nRadius 23.5 m\nSpeed 3.2 m/min\nTop 1234.5 kN · 55 % · OK"
    assert C.fill(t, v) == want
    assert C.fill(t, v, CHOICES["metric"]) == want            # Metric keeps the units the label was written for
    assert C.fill("{top} {bottom}", {}, CHOICES["imperial"]) == "– –"


def test_label_fields_in_imperial_and_with_a_comma():
    from fresing_render.core import callouts as C
    t = "Load {load} t\nRadius {radius} m\nAngle {angle}°\nSpeed {speed} m/min\nTop {top} kN, {use} %"
    v = dict(load=12.5, radius=23.456, angle=12.0, speed=3.25, top=1234.5, use=55.2)
    got = C.fill(t, v, CHOICES["imperial_comma_kt"])
    assert got == ("Load 27 558 lb\nRadius 76′ 11 7/16″\nAngle 12°\nSpeed 11 ft/min\nTop 277,53 kip, 55 %"), got
    assert C.fill("Radius {radius}", {"radius": 2.0}, CHOICES["imperial"]) == "Radius 6′ 6 3/4″"   # no word typed (0705: feet + inches)
    assert C.fill("Radius {radius}", {"radius": 2.0}, CHOICES["metric"]) == "Radius 2.0"
    assert C.fill("L {layback}m/x", {"layback": 2.0}, CHOICES["imperial"]) == "L 6′ 6 3/4″m/x"  # "m/x" is no "m"
    assert C.fill("{radius} m", {"radius": 1234.5}, CHOICES["comma"]) == "1234,5 m"     # four digits stay whole
    assert C.fill("{radius} m", {"radius": 12345.5}, CHOICES["comma"]) == "12\u00a0345,5 m"


# ---------------------------------------------------------------------------------------------------------------------
# the page in a browser: the measure tool, its unit button, the slice's Move field

def test_the_measure_tool_and_its_unit_button_in_the_page(tmp_path):
    import test_web_tools as W
    if NODE is None:
        pytest.skip("no node")
    st = env.settings(dict(env.default_choice(), shadows=False, auto=False, quality="BALANCED"), [0.0, 0.0, 0.0],
                      [0.83, 0.2, 0.15], sky={"kind": "SKY", "sun": env.sun_vector(40, 30)}, plain=True)
    st["units"] = env.units_block(CHOICES["imperial"])
    path = str(tmp_path / "imperial.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(env.page_html("Units", W.model(), st, note="Made with Fresing Render"))
    try:
        works = W.probe(path, [])["ok"]
    except Exception:  # noqa: BLE001 - no Chromium here (GitHub's Linux runner): the scripts are checked by node
        works = False
    if not works:
        page = open(path, encoding="utf-8").read()
        assert env._inline(env._read(env.UNITS_FILE)) in page
        for name in (env.UNITS_FILE, env.MEASURE_FILE, env.TOOLS_FILE, env.PAGE_FILE):
            subprocess.run([NODE, "--check", os.path.join(WEB, name)], check=True)
        return
    steps = [{"eval": W.CAM}, {"wait": 300}, {"key": "d"}]
    steps += W.clicks("block_top", "shaft_top")                                          # 3, 4
    steps += [{"eval": "[...document.querySelectorAll('#fr-units button')].map(b => b.dataset.units + ':' + b.textContent)"},
              {"eval": "frPage.partTools.setUnits('metric')"},                           # 6
              {"eval": "frPage.partTools.setUnits('exported')"}]                          # 7
    out = W.probe(path, steps)
    assert out["ok"], out
    o = out["out"]
    assert o[4]["result"]["lines"][0] == "Between the planes 1.969 in" and o[4]["units"] == "exported", o[4]
    assert o[5] == ["metric:m", "feet:ft", "exported:ft+in"], o[5]        # task 0705: named for what they show
    assert o[6]["result"]["lines"][0] == "Between the planes 50.0 mm" and o[6]["units"] == "metric"
    assert o[7]["result"]["lines"][0] == "Between the planes 1.969 in"
