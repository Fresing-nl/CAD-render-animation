"""The checked format list (task 0416a): ``tests/data/compat/fields.json``.

    ~/venv/bin/python tools/compat_fields.py            # what differs between the list and the code (exit 1 = some)
    ~/venv/bin/python tools/compat_fields.py --record   # write the list as the code has it now

``--record`` keeps every line's kind, adds new settings and ``fr_`` keys as ``"guess:<kind>"`` (the test fails until
you mark them: remove ``guess:`` or write the right kind – choice / derived / stamp / name, CLAUDE.md section 6),
drops lines whose setting or key is gone, and writes the enum numbers and defaults as the code has them. Before the
baseline that is all a changed number or default needs; from the baseline on it needs a chain step too.

Needs Blender as a Python module (the venv's ``bpy``) to read the settings; ``python3`` (no bpy) is refused.
"""

from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def found():
    """(fields, keys) as the code has them now (registers the app in bpy)."""
    import addon_utils
    import bpy  # noqa: F401

    import fresing_render
    from fresing_render.blender import compat
    from fresing_render.core import compat_fields as cf
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        fields = compat.saved_fields()
    finally:
        fresing_render.unregister()
    return fields, cf.scan_keys(ROOT)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--record", action="store_true", help="write tests/data/compat/fields.json from the code")
    args = ap.parse_args(argv)
    try:
        import bpy  # noqa: F401
    except ImportError:
        print("needs Blender as a Python module: run it with ~/venv/bin/python")
        return 2
    from fresing_render.core import compat as core
    from fresing_render.core import compat_fields as cf
    path = os.path.join(ROOT, cf.LIST)
    listed = cf.load(path)
    fields, keys = found()
    if args.record:
        new, said = cf.record(listed, fields, keys, core.not_a_choice)
        cf.dump(new, path)
        for line in said:
            print(line)
        guesses = [n for part in ("fields", "keys") for n, r in new[part].items()
                   if str(r.get("kind", "")).startswith("guess:")]
        print(f"{cf.LIST}: {len(new['fields'])} settings, {len(new['keys'])} keys written"
              + (f"; mark {len(guesses)} line(s) still 'guess:…'" if guesses else ""))
        return 0
    out = cf.problems(listed, fields, keys, core.BASELINE_FORMAT) + cf.kind_problems(listed, core.NOT_CHOICES)
    for line in out:
        print(line)
    print("OK" if not out else f"{len(out)} problem(s)")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
