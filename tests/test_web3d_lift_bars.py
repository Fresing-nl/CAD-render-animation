"""Task 0613b: a multi-crane lift's share bars on the 3D page – under the lift's slider in Motions, the numbers of
``core.web3d_lead.lift_at`` (in Chromium; without a browser the scripts are checked by node, as test_web_player)."""

import os

from fresing_render.core import web3d_env as env
from fresing_render.core import web3d_lead as lead

import test_web_player as P

# three samples of two cranes: level, a hand-over that turns amber then red, a use that is not known
LIFT = {"m": 0, "cranes": ["West", "East crane with a very long name"], "x": [0.0, 1.0, 2.5, 100.0],
        "t": [[0.0, 3.0, 6.0, 9.0], [0.0, 3.0, 6.0, 3.0]], "use": [[0, 250, 494, 900], [None, None, 494, 250]],
        "deg": [[0.0, 0.1, 0.3, 1.0], [0.0, 0.1, 0.3, 0.0]], "st": ["0012", "0000"]}
AT = (0.0, 1.75, 50.0, 100.0)


def page(tmp_path, name="lift.html", units=None):
    path, _n = P.write(os.path.join(str(tmp_path), name), lead=2, animated=False)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    st = env.page_settings(text)
    st["lead"]["lifts"] = [LIFT]
    if units:
        st["units"] = units
    glb = P.model(False, lead=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(env.page_html("Lift bars", glb, st, animated=False))
    return path


def rows_text(entry, pct):
    return [[c, f"{t:.1f} t · {int(s * 100 + 0.5)} %", "use –" if u is None else f"use {int(u * 100 + 0.5)} %",
             f"{g:.1f}°"] for c, t, s, u, g, _st in lead.lift_at(entry, pct)]


TEXTS = ("[...document.querySelectorAll('.fr-lcrane')].map(e => [...e.children].filter(c => c.className !== 'fr-lbar')"
         ".map(c => c.textContent.replace(/\\u00a0/g, ' ')))")


@P.browser_test
def test_the_rows_are_lift_at(tmp_path):
    steps = []
    for p in AT:
        steps += [{"eval": f"frPage.setMotion(0, {p}), frPage.liftState(0)"}, {"eval": TEXTS}]
    o = P.probe(page(tmp_path), [{"eval": "frPage.openMotions(true), 1"}] + steps, query="soft=0")
    assert o["ok"], o
    for n, p in enumerate(AT):
        got, text = o["out"][1 + 2 * n], o["out"][2 + 2 * n]
        want = lead.lift_at(LIFT, p)
        assert len(got) == len(want)
        for g, w in zip(got, want):
            assert g[0] == w[0] and g[5] == w[5] and (g[3] is None) == (w[3] is None)
            assert all(abs(g[i] - w[i]) < 1e-9 for i in (1, 2, 4)) and (w[3] is None or abs(g[3] - w[3]) < 1e-9)
        assert text == rows_text(LIFT, p), p


@P.browser_test
def test_red_and_amber_and_the_other_slider(tmp_path):
    cls = "[...document.querySelectorAll('.fr-lcrane')].map(e => e.className)"
    o = P.probe(page(tmp_path), [{"eval": "frPage.openMotions(true), document.querySelectorAll('.fr-lift').length"},
                                 {"eval": f"frPage.setMotion(0, 2), {cls}"},
                                 {"eval": f"frPage.setMotion(0, 100), {cls}"},
                                 {"eval": "frPage.setMotion(1, 10), frPage.liftState(0)[0][1]"}], query="soft=0")
    assert o["ok"], o
    assert o["out"][0] == 1                                          # only under the lift's own slider
    assert o["out"][1] == ["fr-lcrane fr-lamber", "fr-lcrane"]
    assert o["out"][2] == ["fr-lcrane fr-lred", "fr-lcrane"]
    assert o["out"][3] == 9.0                                        # another slider leaves the lift's bars


@P.browser_test
def test_a_phone_keeps_its_width(tmp_path):
    path = page(tmp_path)
    for size in ("390x740", "740x390"):
        o = P.probe(path, [{"eval": "frPage.openMotions(true), frPage.setMotion(0, 100), 1"}, {"wait": 200},
                           {"eval": "(() => { const l = document.querySelector('#fr-mpanel .fr-mlist'), "
                                    "p = document.getElementById('fr-mpanel').getBoundingClientRect(); "
                                    "return [l.scrollWidth - l.clientWidth, document.documentElement.scrollWidth - innerWidth, "
                                    "[...document.querySelectorAll('.fr-lcrane > span')].filter(s => "
                                    "s.getBoundingClientRect().right > p.right + 0.5).length, "
                                    "Math.min(...[...document.querySelectorAll('.fr-lbar')].map(b => b.clientWidth))]; })()"},
                           {"eval": "frPage.layoutCheck()"}], query="soft=0", size=size, mobile=True)
        assert o["ok"], o
        side, page_side, outside, bar = o["out"][2]
        assert side <= 0 and page_side <= 0 and outside == 0 and bar >= 30, (size, o["out"][2])
        # sideways, the first visit's hint sits behind the panel with or without bars: not the bars' matter
        over = [pair for pair in o["out"][3]["overlaps"] if "hint" not in pair]
        assert not over and not o["out"][3]["outside"], (size, o["out"][3])


@P.browser_test
def test_the_words_follow_the_units(tmp_path):
    units = {"name": "Imperial", "units": {"mass": "lb"}, "decimals": {}, "decimal": "."}
    o = P.probe(page(tmp_path, units=units),
                [{"eval": "frPage.openMotions(true), frPage.setMotion(0, 2.5), 1"}, {"eval": TEXTS},
                 {"eval": "frPage.setUnitMode('metric'), 1"}, {"eval": TEXTS}], query="soft=0")
    assert o["ok"], o
    assert o["out"][1][0][1] == "13 228 lb · 50 %"
    assert o["out"][3][0][1] == "6.0 t · 50 %"
