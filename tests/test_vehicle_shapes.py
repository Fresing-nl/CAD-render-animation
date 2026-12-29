"""1006a. Finished vehicle geometry, including the shared meshes and their placements.

Rebuild from the repository root with PYTHONPATH=. python tests/test_vehicle_shapes.py --record.
"""
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core.vehicles import assembly, bake, far, spec  # noqa: E402

TABLE = Path(__file__).parent / "data" / "vehicle_shapes.json"


def mesh(vertices, faces=()):
    # Stable across float32/64 storage, including signed zero.
    h = hashlib.sha256()
    h.update(np.rint(np.asarray(vertices, float) * 1e5).astype("<i4").tobytes())
    h.update(np.asarray(faces, "<i4").tobytes())
    return h.hexdigest()[:20]


def shell(model, parts, lamp_room, wheel=0.):
    # The picture has no bearing on the vertices. Use the real Far shell and assembly.
    v, n = far.shell(model, far.LIMIT - lamp_room, wheel)
    return dict(V=v.reshape(-1, 3), N=n.reshape(-1, 3), uv=np.zeros((v.size // 3, 2)))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:20]


def measure(designs):
    cache = {}

    def piece(p, budget, limit, folder, split):
        if p.key not in cache:
            levels = ("near", "light", "close") if p.module.close else ("near", "light")
            data = bake.bake_piece(p, budget, limit, levels=levels)
            for level in levels:
                if level in data:
                    a = data[level]
                    data[level] = dict(V=a["V"], checksum=mesh(a["V"], a["T"]))
            if not p.module.close and "near" in data:
                data["close"] = data["near"]
            cache[p.key] = data
        return cache[p.key]

    for d in designs:
        sp = spec.new(d.kind, design=d.id)
        with patch.object(bake, "far", shell), patch.object(bake, "cached_piece", piece):
            if d.frame:
                layout = d.frame.drawn(sp)
                w = assembly.put_together(layout.pieces(), layout.axle_list(), layout.size(), *d.frame.limits)
                sums = {level: digest([(r.at, r.turn, r.rot, w.shapes[r.shape].data[level]["checksum"])
                                       for r in w.rows["body"] if level in w.shapes[r.shape].data])
                        for level in ("close", "near", "light")}
                distant = w.far
            else:
                data = bake.bake(sp)
                sums = {level: mesh(data[level]["V"], data[level]["T"]) for level in ("near", "light")}
                sums["close"] = sums["near"]
                distant = data["far"]
        sums["far"] = digest([mesh(distant["V"]), mesh(distant["lamp_V"], distant["lamp_T"])])
        yield d.id, sums


def inputs():
    """Only reuse expensive measurements with identical builders, shared tools and choices.

    A change in kit, wheels, assembly or another common file invalidates every family.
    Treat unfamiliar files as shared. Normalize Windows line endings.
    """
    base = Path(spec.__file__).parent
    files = sorted(base.rglob("*.py")) + [base.parent / "lamps.py", Path(__file__)]
    source = {}
    for p in files:
        name = p.relative_to(base).as_posix() if p.is_relative_to(base) else p.name
        source[name] = digest(p.read_text(encoding="utf-8"))
    return digest(source)


def entry(d, source, sums):
    sp = spec.new(d.kind, design=d.id)
    # Rebuild the layout even on a hit. Identical menu choices can call different
    # builders or put the same wheel at a different point.
    pieces = []
    if d.frame:
        pieces = [(p.key, p.module.make.__module__, p.module.make.__qualname__, np.round(p.matrix, 9).tolist())
                  for p in d.frame.drawn(sp).pieces()]
    return dict(version=sp["made"], **sums, inputs=digest([source, spec.shape_key(sp), pieces, sums]))


def check_version(name, before, now):
    if before and before["version"] == now["version"]:
        changed = [level for level in ("close", "near", "light", "far") if before[level] != now[level]]
        if changed:
            raise AssertionError(f"{name} {', '.join(changed)} changed: raise the version of the changed module or design (now {now['version']}) before --record")


def check(record=False):
    old = json.loads(TABLE.read_text()) if TABLE.exists() else {}
    designs = {d.id: d for d in spec.designs_of("", False)}
    source = inputs()
    current, draw = {}, []
    for name, d in designs.items():
        row = old.get(name)
        if row and not record and d.kind in ("bus", "van", "truck", "rail_coach", "rail_loco", "rail_wagon", "rail_tram", "rail_metro"):
            sums = {level: row[level] for level in ("close", "near", "light", "far")}
            if entry(d, source, sums) == row:
                current[name] = row
                continue
        draw.append(d)
    for name, sums in measure(draw):
        now = entry(designs[name], source, sums)
        check_version(name, old.get(name), now)
        current[name] = now
    if record:
        TABLE.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n")
    else:
        missing = sorted(set(old) ^ set(current))
        changed = sorted(name for name in old.keys() & current.keys() if old[name]["version"] != current[name]["version"])
        assert not missing + changed, f"Run --record for {missing + changed}"


def test_every_design_at_every_distance():
    check()


def test_record_refuses_a_changed_shape_without_a_version():
    old = dict(version=1, close="a", near="b", light="c", far="d")
    with pytest.raises(AssertionError, match="example far changed: raise"):
        check_version("example", old, dict(old, far="e"))


if __name__ == "__main__":
    if sys.argv[1:] != ["--record"]:
        raise SystemExit(__doc__)
    check(record=True)
