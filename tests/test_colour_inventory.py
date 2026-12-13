"""Task 0549a: the colour checklist – a drawing that picks its own colour is named and classified."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import colour_inventory as inv  # noqa: E402


def test_every_file_with_its_own_colours_is_classified():
    _rows, unclassified, stale, untested, stale_t, _app = inv.build()
    assert not unclassified, "add a row to tools/colour_inventory.py PLACES (what, ground, dark?, fix kind): " \
        + ", ".join(p for p, _c in unclassified)
    assert not untested, "add the test / tool to TESTS: " + ", ".join(p for p, _c in untested)
    assert not (stale + stale_t), "rows whose file no longer draws a colour: " + ", ".join(stale + stale_t)


def test_a_row_that_says_it_asks_ui_colours_does():
    assert not inv.asks_problems()


def test_nothing_is_left_to_fix():
    # a new place with its own colour that needs a light variant fails here: make it ask ui_colours (CLAUDE.md 6)
    planned: set = set()          # task 0549a: every place asks ui_colours – the checklist is strict from here on
    assert set(inv.to_do()) <= planned, "a new place to fix – make it ask ui_colours: " + ", ".join(set(inv.to_do()) - planned)
