"""Task 0930b, the words (no Blender): why a row is amber or red, nothing green that no longer hangs there, the set's own name
only while it is the set of that name."""

from types import SimpleNamespace

import pytest

from fresing_render.core import lifting as L
from fresing_render.core import lifting_gear_list as GL
from fresing_render.core import lifting_path as P
from fresing_render.core import lifting_set as LS


def _row(stale=False, **part):
    host = SimpleNamespace(plan=SimpleNamespace(hung=True, rig_stale=stale, rig_legs=[], limits=L.DEFAULT_LIMITS,
                                                rig_checks=[{"check": "C4", "title": "Lift points", "parts": [part]}]))
    return P.Checks._rigging(host)[0]


def test_the_reason_is_in_the_sentence():
    row = _row(title="sling on point 2", status=L.AMBER, use=0.23, message="", why="it is slack and carries nothing")
    assert row.words == "sling on point 2: 23 % of its WLL – amber: it is slack and carries nothing."
    row = _row(title="sling on point 1", status=L.RED, use=0.27, message="", why="the eye (21 mm) does not go through")
    assert row.words == "sling on point 1: 27 % of its WLL – red: the eye (21 mm) does not go through."
    assert _row(title="sling A", status=L.AMBER, use=0.95, message="").words.endswith("amber, your limit is 90 %.")


def test_the_whole_set_is_said_against_its_rating():
    row = _row(title="the whole set", status=L.RED, use=1.01, message="", of="rating")
    assert row.words.startswith("the whole set: 101 % of its rating – red") and row.limit == "rating"


@pytest.mark.parametrize("status, stays", [(L.OK, False), (L.AMBER, True), (L.RED, True)])
def test_a_hang_out_of_date_is_never_green(status, stays):
    row = _row(stale=True, title="sling A", status=status, use=0.5, message="")
    assert (row.status == status) == stays and row.status != L.OK and "Hang on the hook again" in row.words
    assert _row(title="sling A", status=status, use=0.5, message="").status == status


def test_a_changed_set_loses_the_cards_name():
    g = LS.beam_round_part_set()
    GL.named(g, "Beam + 2 slings round a part")
    assert GL.set_name(g) == "Beam + 2 slings round a part"
    next(n for n in g.nodes if n["kind"] == "web_sling")["length"] = 4.0
    g = LS.Graph.from_json(g.to_json())                    # another length: still that set
    assert GL.set_name(g) == "Beam + 2 slings round a part"
    b = [n["id"] for n in g.nodes if n["kind"] == LS.ROUND_PART][1]
    sling, sp = g.parent(b), g.parent(g.parent(b))
    g.remove(b), g.remove(sling)
    c, p = g.add("chain", grade=8, diameter=10, length=4.0), g.add("lift_point", name="1")
    g.link(sp, c, 1), g.link(c, p)
    assert GL.set_name(g) == "Spreader set, 2 legs"
    g.extra.pop("name_of")                                 # a name typed by hand, or of an older project: kept
    assert GL.set_name(g) == "Beam + 2 slings round a part"
