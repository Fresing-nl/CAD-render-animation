"""Repeat the 1018g2 comparison from the repository root with PYTHONPATH=.:tests."""
import sys

from test_building_draw_break import judge
from test_building_g2 import B, ES, IT, PT, check_grown_drawings, sample


def compare(style):
    flagged = 0
    for i, building in enumerate(sample(style, 500)):
        level = ("block", "light", "full")[i % 3]
        number = B.number_of(building)
        issues = judge(building, level, seed=number, rays=150)
        for issue in issues:
            print(style, i, level, number, *issue, flush=True)
        flagged += bool(issues)
    print(style, flagged, "of 500 flagged", flush=True)
    check_grown_drawings(style, 500)
    print(style, "checked all three distances", flush=True)
    return flagged


if __name__ == "__main__":
    assert sum(compare(style) for style in sys.argv[1:] or (IT, ES, PT)) <= 15
