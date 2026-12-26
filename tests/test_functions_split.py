"""Task 0585d2: the function list in one file per family (core/functions/<family>.py) gives exactly what the single
file gave. ``tests/data/functions_dump.json`` was written from ``main`` BEFORE the move; this test compares today's list
with it (every entry, every field, the order, the tables). A task that adds or changes an entry rewrites the dump:
``~/venv/bin/python tests/test_functions_split.py --write`` (and says so in its report)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
DUMP = os.path.join(ROOT, "tests", "data", "functions_dump.json")
# the fields an entry had before the split (``order``, ``common`` and ``task_ws`` are new: where it stands in the list
# and which of the id lists of the workspaces it was in)
OLD_FIELDS = ("id", "title", "family", "panel", "fold", "button", "text", "prop", "guide", "tour", "pccheck", "lesson",
              "since", "changed", "workspaces", "manual_estimate", "headline", "short")


def dump() -> dict:
    from fresing_render.core import functions as F
    listed = lambda t: [list(x) if isinstance(x, tuple) else x for x in t]
    return {
        "families": dict(F.FAMILIES), "workspace_keys": list(F.WORKSPACE_KEYS), "everything": list(F.EVERYTHING),
        "family_workspaces": {k: list(v) for k, v in F.FAMILY_WORKSPACES.items()},
        "task_workspaces": {k: sorted(v) for k, v in F.TASK_WORKSPACES.items()},
        "no_client": list(F.NO_CLIENT), "always": list(F.ALWAYS), "menus": dict(F.MENUS), "reading": sorted(F.READING),
        "short_max": F.SHORT_MAX, "duplicates": list(F.DUPLICATES),
        "functions": [{k: listed([getattr(f, k)])[0] for k in OLD_FIELDS} for f in F.FUNCTIONS.values()],
    }


def test_the_split_function_list_is_the_one_before_it():
    with open(DUMP, encoding="utf-8") as fh:
        before = json.load(fh)
    now = json.loads(json.dumps(dump()))
    assert [f["id"] for f in now["functions"]] == [f["id"] for f in before["functions"]], "ids or their order changed"
    for a, b in zip(before["functions"], now["functions"]):
        assert _no_stamps(a) == _no_stamps(b), a["id"]
    for key in before:
        assert _no_stamps(now[key]) == _no_stamps(before[key]), key


def _no_stamps(x):
    """Task 0584c: since= / changed= are written at merge time (tools/stamps.py --land), not part of the move."""
    if isinstance(x, dict):
        return {k: _no_stamps(v) for k, v in x.items() if k not in ("since", "changed")}
    if isinstance(x, list):
        return [_no_stamps(v) for v in x]
    return x


def test_every_entry_stands_in_the_file_of_its_family_with_its_own_order():
    from fresing_render.core import functions as F
    folder = os.path.join(ROOT, "fresing_render", "core", "functions")
    seen = {}
    for name in os.listdir(folder):
        if name.endswith(".py") and name != "__init__.py":
            text = open(os.path.join(folder, name), encoding="utf-8").read()
            seen[name[:-3].rstrip("_")] = text
    assert set(seen) == set(F.FAMILIES), "one file per family"
    for f in F.FUNCTIONS.values():
        assert f'id="{f.id}"' in seen[f.family], f"{f.id} is not in the file of its family {f.family}"
    orders = [f.order for f in F.FUNCTIONS.values()]
    assert orders == sorted(orders) and len(set(orders)) == len(orders), "order= must be unique and in list order"


if __name__ == "__main__":
    if "--write" in sys.argv:
        with open(DUMP, "w", encoding="utf-8") as fh:
            json.dump(dump(), fh, indent=0, ensure_ascii=False)
            fh.write("\n")
        print("written", DUMP)


def test_screens_are_in_the_sales_workspace():
    """Task 0714: Search "screen" greyed 'Go there' in Sales – the screens functions are in its list."""
    from fresing_render.core import functions as F
    for fid in ("scene.screens", "scene.screens_window", "scene.screens_shape", "scene.screens_ready"):
        assert fid in F.TASK_WORKSPACES["sales"], fid
