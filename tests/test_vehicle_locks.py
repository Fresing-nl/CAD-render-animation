"""0932 – lock each choice in turn on every vehicle kind, including unlisted designs."""

SECS = 18      # until a run has recorded it (task 1022)
from functools import lru_cache

import bpy  # noqa: F401
import pytest

from fresing_render.core.vehicles import page as PG, spec as S


@pytest.fixture(scope="module", autouse=True)
def repeat_draws():
    """Different locks often ask for exactly the same base draw. Share only identical inputs."""
    draw = S.random_spec

    @lru_cache(1024)
    def drawn(seed, held):
        return draw(seed, dict(held))

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(S, "random_spec", lambda seed, hold=None: drawn(seed, tuple((hold or {}).items())))
        patch.setattr(PG.train_uses, "random_train", lru_cache(50)(PG.train_uses.random_train))
        yield


def check_locks(kind, seeds=range(50)):
    seen = set()
    for design in S.designs_of(kind, offered=False):
        sp = PG.sample(design)
        for f in S.fields(sp):
            if f.id in seen:
                continue
            seen.add(f.id)
            for seed in seeds:
                p = PG.Page(sp)
                p.lock(f.id)
                try:
                    p.random(seed)
                except ValueError as exc:
                    assert str(exc) and p.sp == sp
                    continue
                assert S.field_of(p.sp, f.id) is not None, (design.id, f.id, seed)
                assert p.sp.get(f.id) == sp.get(f.id), (design.id, f.id, seed)
    assert seen


# Keep the longer checks in separate pytest pieces. New kinds join this file.
PIECES = {
    "boxes": ("semi_curtain", "semi_box", "semi_reefer", "semi_flat", "semi_container"),
    "beds": ("semi_tipper", "semi_tank", "semi_low", "semi_long", "semi_heavy"),
    "drawbar": ("trailer_drawbar", "trailer_car", "trailer_link"),
    "site": ("forklift", "telehandler"),
    "lifts": ("boom_lift", "digger", "scissor"),
    "cranes": ("rope_crawler", "walker", "wheel_loader"),
    "bus": ("bus", "van"),
}
SEPARATE = {"truck"}.union(*PIECES.values())


@pytest.mark.parametrize("kind", [k.id for k in S.kinds() if k.id not in SEPARATE and S.designs_of(k.id, offered=False)])
def test_each_lock(kind):
    check_locks(kind)
