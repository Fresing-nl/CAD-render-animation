"""Review 0667 (gear): the printed plan's gear list words (0547, ``core/lifting_gear_list.py``) – plain Python.

Run: ~/venv/bin/python -m pytest -q -s tasks/0667/gear/proofs/test_gear_list_words.py
"""

from fresing_render.core import gear_layout as GLY
from fresing_render.core import lifting_gear_list as GL
from fresing_render.core import lifting_set as LS
from fresing_render.core import units


def test_a_user_name_with_a_colon_loses_its_first_word():
    """``clean`` takes any short word before a colon for a library code: a saved set the user named 'Skid: 4 legs'
    prints as '4 legs' on the sheet (and 'AT-40: tandem' as 'tandem')."""
    for name, printed in (("Skid: 4 legs", "4 legs"), ("AT-40: tandem", "tandem"), ("Job12:west", "west")):
        g = LS.template("4 legs")
        g.extra["name"] = name
        got = GL.gear(g, 30.0, 5000.0).name
        print(f"\nset named {name!r} -> sheet {got!r}")
        assert got == printed


def test_one_item_reads_1_items_and_the_hook_counts_as_an_item():
    """``words``: without mass the line says '1 items'; the crane hook (no rigging the crew brings) is counted."""
    g = LS.Graph({"nodes": [{"id": "n1", "kind": "crane_hook"}, {"id": "n2", "kind": "lift_point", "name": "A"}],
                  "links": [{"from": "n1", "to": "n2"}], "next": 3})
    gr = GL.gear(g, 0.0, 1000.0)
    print("\nhook straight in a padeye:", GL.words(gr))
    assert GL.words(gr).endswith("1 items")
    gr4 = GL.gear(LS.template("4 legs"), 30.0, 5000.0)
    print("4-leg card:", GL.words(gr4), "| rows:", [r[0] + " x" + r[3] for r in GL.rows(gr4)])
    assert "10 items" in GL.words(gr4) and GL.rows(gr4)[0][0] == "Crane hook"      # 1 hook + 1 quad + 4 legs + 4 shackles


def test_the_strip_tooltip_and_canvas_words_stay_in_t_in_imperial():
    """0536e's area named the gear window's texts; the strip's hover keeps 't' in Imperial (gear_layout.tooltip)."""
    old = units.current()
    try:
        units.set_current(units.IMPERIAL_CHOICE)
        tip = GLY.tooltip("shackle", "Bow shackle", {"wll": 4.75})
        print("\nstrip tooltip (Imperial):", tip)
        assert tip.endswith("WLL 4.75 t")
    finally:
        units.set_current(old)
