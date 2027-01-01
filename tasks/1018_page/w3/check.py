"""Supply the folder with 1023g build_check.py as for 1018l. Compare both drawings with identical grouping."""
import runpy
from pathlib import Path

check = runpy.run_path(str(Path(__file__).resolve().parents[1] / "l" / "check.py"))
from fresing_render.core.building_pieces.shell import new_front


def check_one(b):
    d = check["D"].draw(b, "close")
    assert not d.said and d.level == 3
    faults = check["inspect"](list(check["parts"](d)))
    return sorted((f.kind, tuple(f.names)) for f in faults)


if __name__ == "__main__":
    from collections import Counter
    added = 0
    for style, n, house in check["sample"]():
        before, after = check_one(house), check_one(new_front(house))
        extra = Counter(after) - Counter(before)
        added += sum(extra.values())
        print(style, n, len(before), len(after), dict(extra), flush=True)
    assert not added
