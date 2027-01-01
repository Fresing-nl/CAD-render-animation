"""Use PYTHONPATH pointing at 1018u with --write FILE. Repeat here with FILE."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fresing_render.core import building as B, building_draw as D, building_rows as R


def fingerprint(record):
    b = B.from_data(record)
    result = {}
    for level in D.LEVELS:
        d = D.draw(b, level)
        h = hashlib.sha256()
        for pack in (d.mesh, *(p.placed() for p in d.puts)):
            h.update(repr(pack.looks).encode())
            for key in pack.KEYS:
                value = getattr(pack, key)
                h.update(b"-" if value is None else value.tobytes())
        result[level] = [d.level, d.triangles(), h.hexdigest()]
    return result


def picture_houses():
    """The fifteen 1018u examples with two houses from each street."""
    import runpy
    from fresing_render.core import building_gen as G

    cases = runpy.run_path("tests/test_building_styles_in_one.py")["CASES"]
    records = {}
    for style, kind, n in cases:
        a = G.make(kind, n, style)
        if kind == "row":
            b, c = R.row(n, kind, style, count=6)[:2]
        else:
            b, c = G.make(kind, n-1, style), G.make(kind, n+1, style)
        for i, house in enumerate((a, b, c)):
            records[f"{style}/{i}"] = B.to_data(house)
    assert len(records) == 45
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--pictures", action="store_true", help="write the 1018u picture sample instead of the block and fixtures")
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    if args.write:
        if args.pictures:
            records = picture_houses()
        else:
            houses = R.block([(0, 0), (95, 0), (95, 78), (0, 78)], 1018, {"shop": 1, "row": 2}, "plain", depth=10)
            assert len(houses) == 45
            records = {f"block {i}": B.to_data(b) for i, b in enumerate(houses)}
            records.update(json.loads(Path("tests/data/building_golden.json").read_text()))
        records = json.loads(json.dumps(records))
    else:
        records, expected = json.loads(args.file.read_text())
    with ProcessPoolExecutor(3) as pool:
        got = dict(zip(records, pool.map(fingerprint, records.values())))
    if args.write:
        args.file.write_text(json.dumps([records, got]))
    else:
        failures = [(name, lv) for name in records for lv in got[name] if got[name][lv] != expected[name][lv]]
        assert not failures, failures
    print(len(got), "houses at", list(D.LEVELS))
