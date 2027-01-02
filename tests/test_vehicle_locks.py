"""0932 – lock each choice in turn on every vehicle kind, including unlisted designs."""
import bpy  # noqa: F401
import pytest

from fresing_render.core.vehicles import page as PG, spec as S


@pytest.mark.parametrize("kind", [k.id for k in S.kinds() if S.designs_of(k.id, offered=False)])
def test_each_lock(kind):
    seen = set()
    for design in S.designs_of(kind, offered=False):
        sp = PG.sample(design)
        for f in S.fields(sp):
            if f.id in seen:
                continue
            seen.add(f.id)
            for seed in range(50):
                p = PG.Page(sp)
                p.lock(f.id)
                try:
                    p.random(seed)
                except ValueError as exc:
                    assert str(exc) and p.sp == sp
                    continue
                assert S.field_of(p.sp, f.id) is not None, (design.id, f.id, seed)
                assert p.sp.get(f.id) == sp.get(f.id), (design.id, f.id, seed)
    print(kind, len(seen))
