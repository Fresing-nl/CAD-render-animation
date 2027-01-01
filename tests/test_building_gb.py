"""Task 1018c: the pieces of the British thirties (``building_pieces/gb.py``) – found by name, worn by the style, light enough,
inside the room their opening has. No Blender."""

from __future__ import annotations

import numpy as np
import pytest

from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_pieces as P
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST
from fresing_render.core.building_pieces import gb

STYLE = "gb_thirties"
DOOR = {"w": 1.25, "h": 2.45, "depth": .85, "frame": .07, "glass": "stained", "surround": "none"}
BAY = {"leaves": 5, "top": .28, "glass": "leaded", "depth": .05, "frame": .08, "ledge": "tile", "from": -.9, "to": 2.65, "ground_storey": 1}


def reach(p) -> np.ndarray:
    return np.array([p.V.min(0), p.V.max(0)])


def test_the_pieces_are_found_and_the_style_may_say_their_words():
    for name, fn in gb.PIECES.items():
        family, word = name.split("/")
        said: set = set()
        assert P.find(family, word, said) is fn and not said, name
        table = {"box": ST.OPENING_WORDS["box"]["form"], "leaf": ST.OPENING_WORDS["panel"], "chimney": ST.DETAIL_WORDS["chimney_top"],
                 "fence": ST.FENCES}.get(family) or ST.OPENING_WORDS[family]
        assert word in table, name
    assert set(gb.APRONS) == set(ST.OPENING_WORDS["apron"]) - {"none"}
    assert ST.problems(ST.raw(STYLE)) == []


def test_the_style_wears_every_piece():
    seen = set()
    for n in range(24):
        for kind in ("semi", "row"):
            b = G.make(kind, n, STYLE)
            letters = {c for p in b.parts for w in p.walls for r in w.rows for c in r} - {"-"}
            for c in letters:
                w = ST.piece(b, c)
                seen |= {f"{f}/{w.get(k)}" for f, k in (("lintel", "lintel"), ("over", "over"), ("leaf", "panel"), ("apron", "apron"))}
                seen.add(f"box/{(w.get('box') or {}).get('form')}")
            seen |= {f"chimney/{ST.details(b)['chimney_top']}", f"fence/{b.plot['fence']}"}
    assert set(gb.PIECES) | {f"apron/{a}" for a in gb.APRONS} <= seen


def test_every_semi_has_its_arched_porch_and_nothing_hangs_over_it():
    for n in range(20):
        w = ST.piece(G.make("semi", n, STYLE), "D")
        assert (w["head"], w["lintel"], w["over"]) == ("round", "porch_arch", "none") and w["recess"] > .5


@pytest.mark.parametrize("kind", ["semi", "detached", "row", "shop"])
def test_drawn_whole_and_light_enough(kind):
    for n in range(5):
        for b in (R.row(n, kind, STYLE, count=2) if kind == "semi" else [G.make(kind, n, STYLE)]):
            for level in (D.BLOCK, D.LIGHT, D.FULL):
                d = D.draw(b, level)
                assert d.said == set() and 0 < d.triangles() <= D.MOST[level], (n, level, d.said)
                q = d.whole()
                assert np.isfinite(q.V).all() and d.triangles() == q.triangles()


def openings() -> list:
    """(name, the piece at a level, its size, the room beside it)."""
    out = []
    for form in ("cant", "bow"):
        for apron in ("none", *gb.APRONS):
            w = {**BAY, "apron": apron, "box": {"d": .7, "form": form, "roof": "goes on"}}
            out.append((f"{form} {apron}", ("window", 2.5, 1.5), w, .3))
    for room in (.3, .15, .05):
        out.append((f"porch {room}", ("door", 1.25, 2.45), {**DOOR, "head": "round", "lintel": "porch_arch", "panel": "sunburst"}, room))
        out.append((f"hood {room}", ("door", 1.0, 2.1), {**DOOR, "head": "flat", "depth": .12, "over": "gabled_hood", "over_d": .8, "panel": "sunburst"}, room))
    return out


@pytest.mark.parametrize("name,size,words,room", openings(), ids=[o[0] for o in openings()])
def test_a_piece_keeps_to_its_budget_and_its_room(name, size, words, room):
    for level, most in ((D.LIGHT, 220 if "bow" in name else 170), (D.FULL, 1200)):
        _key, p = P.opening(*size, level, words, (room, room), .2, "home", 1.0)
        assert not p.said
        assert p.shared.triangles() + p.body.triangles() <= most, (level, p.shared.triangles() + p.body.triangles())
        for q in (p.shared, p.body):
            lo, hi = reach(q)
            assert lo[0] >= -room - 1e-6 and hi[0] <= size[1] + room + 1e-6, (level, lo, hi)
            if size[0] == "door":
                assert hi[2] <= size[2] + 1.0 and lo[1] > -1.0


def test_the_apron_stays_between_the_two_windows():
    for form in ("cant", "bow"):
        for level in (D.LIGHT, D.FULL):
            for apron, what in (("hung_tiles", "tiles"), ("timbered", "timber")):
                _key, p = P.opening("window", 2.5, 1.5, level, {**BAY, "apron": apron, "box": {"d": .7, "form": form, "roof": "goes on"}})
                z = [q.V[np.repeat(q.tag % P.STEP == P.WHAT[what], q.N)][:, 2] for q in (p.shared, p.body)]
                z = np.concatenate(z)
                assert len(z) and z.min() > 1.5 + .06 and z.max() < BAY["to"], (form, apron)


def test_the_two_halves_of_a_stack_meet_at_the_party_wall():
    a, b = R.row(8, "semi", STYLE, count=2)
    line = b.at[0]
    for h, end in ((a, 1), (b, 0)):
        q = D.draw(h, "full")
        m = q.mesh
        crown = m.V[np.repeat([q.place(t) == ("main/chimney/0", "chimney") for t in m.tag], m.N)]
        assert abs(reach_x(crown)[end] + h.at[0] - line) < 1e-6


def reach_x(v) -> tuple:
    return v[:, 0].min(), v[:, 0].max()
