"""1018q. Track a separate list of the owner's decisions through mixed edits.

    ~/venv/bin/python tests/test_building_recipe_break.py --count 5000 --workers 4

Each row has its own seed. Pytest runs the first row for every kind and style.
"""

import argparse
import json
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fresing_render.core import building as B  # noqa: E402
from fresing_render.core import building_gen as G  # noqa: E402
from fresing_render.core import building_grow as H  # noqa: E402
from fresing_render.core import building_kinds as K  # noqa: E402
from fresing_render.core import building_styles as ST  # noqa: E402

STYLES = [ST.BASE, *ST.ids()]
GROUPS = [(kind, style) for style in STYLES for kind in K.kinds(style)]
SEED = 101817


def _save(house):
    return json.dumps(B.to_data(house), sort_keys=True, allow_nan=False)


def _hand(rng, house):
    part = rng.choice(house.parts)
    options = [
        ("plot/fence", rng.choice(ST.FENCES)),
        ("name", f"House {rng.randrange(100)}"),
        ("things/main", rng.choice(["solar", "", "antenna"])),
        ("details/eaves", rng.choice(["none", "cornice"])),
        ("looks/door", rng.choice(["paint red", "timber oak"])),
        (part.id + "/looks/wall", rng.choice(["brick red", "limewash cream"])),
    ]
    rows = house.parts[0].walls[0].rows
    if len(rows) > 1 and rows[-1] and house.parts[0].body == "walls":
        options.append((f"main/0/{len(rows) - 1}/{len(rows[-1]) - 1}", "-"))
    return rng.choice(options)


def _verify(house, kind, style, number, fixed, edits, wishes):
    assert (house.kind, house.style, B.number_of(house)) == (kind, style, number)
    assert house.made.get("fixed", {}) == fixed
    for key, value in fixed.items():
        assert getattr(house, key) == value
    assert {**house.edits, **house.dropped} == edits
    assert not house.edits.keys() & house.dropped.keys()
    for path, value in edits.items():
        if "/looks/wall" in path:
            part = B.part(house, path.split("/")[0])
            if part is None:
                assert house.dropped[path] == value
                continue
            assert part.looks["wall"] == value
        elif path.startswith("main/"):
            _, _, floor, bay = path.split("/")
            rows = house.parts[0].walls[0].rows
            if int(floor) >= len(rows) or int(bay) >= len(rows[int(floor)]):
                assert house.dropped[path] == value
                continue
            assert rows[int(floor)][int(bay)] == value
        elif path == "name":
            assert house.name == value
        else:
            group, slot = path.split("/")
            assert getattr(house, group)[slot] == value
            if group == "things":
                assert [t.what for t in H.things(house) if t.slot == slot] == ([value] if value else [])
        assert house.edits[path] == value
    assert house.more["growth"]["options"]["fixed"] == wishes
    items = {item["id"]: item for item in H.items(house)}
    unplaced = False
    for key, wanted in wishes.items():
        if wanted is None:
            assert key not in items, key
        elif key not in items:
            unplaced = True
            assert any(key.replace("_", " ") in reason for reason in house.left_out), key
        else:
            assert wanted.items() <= items[key].items(), key
    return unplaced


def _row(index):
    rng = random.Random(SEED + index)
    kind, style = GROUPS[index % len(GROUPS)]
    number = rng.randrange(999_999_980)
    fixed, edits, wishes = {}, {}, {}
    counts = Counter(rows=1)
    history = [(kind, number, style)]
    house = H.grow(G.make(kind, number, style))
    for step in range(rng.randint(2, 12)):
        action = rng.choice(["hand", "hand", "hand", "design", "add", "remove", "grow", "again", "file"])
        counts[action] += 1
        counts["steps"] += 1
        try:
            if action == "file":
                history.append(action)
                saved = _save(house)
                house = B.from_data(json.loads(saved))
                assert _save(house) == saved
            elif action == "again":
                number += 1
                api = rng.choice([H, G])
                history.append((api.__name__, action))
                house = api.again(house)
            elif action in ("hand", "design"):
                if action == "hand":
                    key, value = _hand(rng, house)
                    edits[key] = value
                else:
                    key = rng.choice(["kind", "style", "care", "year"])
                    if key == "kind":
                        value = kind = rng.choice(K.kinds(style))
                    elif key == "style":
                        value = style = rng.choice([s for s in STYLES if kind in K.kinds(s)])
                    else:
                        value = fixed[key] = rng.choice(B.CARE) if key == "care" else rng.randint(1830, 2026)
                history.append((key, value))
                house = G.change(house, key, value)
            else:
                ids = [i["id"] for i in H.items(house)]
                key = rng.choice(ids if ids and action == "remove" else sorted(H.rules()))
                value = None if action == "remove" else {}
                if value is not None and rng.randrange(2):
                    value["year"] = rng.randint(1900, 2026)
                history.append((action, key, value))
                if action == "grow":
                    wishes[key] = dict(value)
                    house = H.grow(house, fixed={key: value})
                else:
                    wishes[key] = None if value is None else {**(wishes.get(key) or {}), **value}
                    house = H.change(house, key, value)
            counts["steps with unplaced wishes"] += _verify(house, kind, style, number, fixed, edits, wishes)
            counts["steps with dropped edits"] += bool(house.dropped)
            # Alternate the entry point, comparing the entire house.
            again = H.again if step % 2 else G.again
            before = _save(house)
            assert _save(again(house, number=number)) == before, "Same number changed the house"
        except Exception as exc:
            raise AssertionError(f"Row {index}, seed {SEED + index}, history {history}") from exc
    return counts


@pytest.mark.parametrize("index", range(len(GROUPS)), ids=["-".join(group) for group in GROUPS])
def test_house_recipe(index):
    assert 2 <= _row(index)["steps"] <= 12


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=5000)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.count < len(GROUPS):
        parser.error("Choose at least one row per kind and style.")
    total = Counter()
    with ProcessPoolExecutor(args.workers) as pool:
        for start in range(0, args.count, 100):
            for result in pool.map(_row, range(start, min(start + 100, args.count))):
                total.update(result)
            if total["rows"] % 500 == 0:
                print(dict(total), flush=True)
    print("Seed", SEED, "groups", len(GROUPS), "totals", dict(total))
    assert total["rows"] == args.count
