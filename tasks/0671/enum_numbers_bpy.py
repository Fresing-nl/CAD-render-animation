"""Task 0671: the stored enums' items as the registered classes hold them (Blender as a Python module).

    ~/venv/bin/python tasks/0671/enum_numbers_bpy.py     # writes tasks/0671/enum_numbers_bpy.json + a count

For each ``ENUM`` field of ``tests/data/compat/fields.json`` it reads the property's deferred definition
(``cls.__annotations__[prop].keywords["items"]``): a sequence whose tuples have 4+ entries = explicit numbers, 3 =
numbered by place, a callable = dynamic (its numbers are whatever the function returns: called once with
``(None, bpy.context)`` to see the tuples).
"""

from __future__ import annotations

import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)


def classify(items):
    seq = [t for t in items if t is not None]
    lens = {len(t) for t in seq}
    if lens and min(lens) >= 4:
        return "explicit"
    if lens == {3}:
        return "by place"
    return "mixed"


class _Rec:
    def __getattr__(self, name):
        return lambda *a, **kw: dict(kw, _args=a)


def _record(text, module):
    """Evaluate a string annotation with every bpy.props.* call replaced by one that returns its keywords."""
    rec = _Rec()
    ns = dict(vars(module))
    for n in ("EnumProperty", "BoolProperty", "FloatProperty", "IntProperty", "StringProperty",
              "PointerProperty", "CollectionProperty", "FloatVectorProperty", "IntVectorProperty"):
        ns[n] = getattr(rec, n)

    class _Bpy:
        props = rec
    ns["bpy"] = type("B", (), {"props": rec, "types": __import__("bpy").types})
    try:
        return eval(text, ns)
    except Exception as exc:  # noqa: BLE001
        return f"eval failed: {exc}"


def main():
    import bpy
    import addon_utils
    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    fields = json.load(open(os.path.join(ROOT, "tests", "data", "compat", "fields.json"), encoding="utf-8"))["fields"]
    from fresing_render.blender import compat
    classes = compat._group_classes()
    rows = []
    try:
        for name, row in sorted(fields.items()):
            if row.get("type") != "ENUM":
                continue
            cls_name, prop = name.split(".", 1)
            cls = classes.get(cls_name)
            ann = None
            for c in getattr(cls, "__mro__", ()):
                ann = getattr(c, "__annotations__", {}).get(prop)
                if ann is not None:
                    break
            how, flag = "not found", False
            if isinstance(ann, str):
                ann = _record(ann, sys.modules[cls.__module__])
            if isinstance(ann, dict):
                items = ann.get("items")
                flag = "ENUM_FLAG" in set(ann.get("options", ()))
                if callable(items):
                    try:
                        got = items(None, bpy.context)
                        how = "function: " + classify(got)
                    except Exception as exc:  # noqa: BLE001
                        how = f"function (could not call: {type(exc).__name__})"
                else:
                    how = classify(items)
            rows.append({"field": name, "kind": row["kind"], "file": row.get("file"), "how": how, "flag": flag,
                         "n_items": len(row["items"]) if isinstance(row.get("items"), dict) else None})
    finally:
        fresing_render.unregister()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "enum_numbers_bpy.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(rows, fh, indent=1)
    for k, v in sorted(collections.Counter((r["kind"], r["how"]) for r in rows).items()):
        print(f"{k[0]:8} {k[1]:30} {v}")
    print("files with stored enums numbered by place:")
    for f, n in collections.Counter(r["file"] for r in rows if r["kind"] == "choice" and "by place" in r["how"]).most_common():
        print(f"  {n:4} {f}")
    print("flag enums (stored as a bit mask):", [r["field"] for r in rows if r["flag"]])
    print("dynamic:")
    for r in rows:
        if r["how"].startswith("function"):
            print(f"  {r['kind']:8} {r['field']:36} {r['how']}")


if __name__ == "__main__":
    main()
