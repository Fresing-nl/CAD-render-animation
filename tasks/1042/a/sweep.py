"""Reproduce the two-machine checks from the repository root with the Blender Python environment.

python tasks/1042/a/sweep.py            # sampled pairs and steering
python tasks/1042/a/sweep.py --random 10000
"""
import copy
import itertools
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from test_trailer_full import F, V, build_check, opened, sample  # noqa: E402

CURTAIN = tuple(key for key, _ in F.TRAVEL)
LOW = ("detach", "locker")


def clear(m, where):
    rows = build_check.check(m, "full")
    if rows:
        raise AssertionError((where, rows[:3]))


def pairs(low):
    sp = V.change(sample(low), quality="full")
    m = F.make(sp, "full", True)
    q = copy.copy(m)
    for i in range(25):
        t = round(i * 100 / 24)
        for a, b in itertools.combinations(LOW if low else CURTAIN, 2):
            state = dict(sp, **{a: t, b: 100 - t})
            if "swing_posts" in (a, b):
                state.update(curtains="left")
            q.parts = opened(m.parts, m.doors, F.pose(state))
            clear(q, (i, a, b))
        if low:
            angle = round(-45 + 90 * i / 24)
            clear(F.make(V.change(sp, lock_angle=angle), "full"), angle)
        print(sp["design"], i + 1, flush=True)


def random_poses(count):
    """Sample editable choices, including their text round trip. No shape generation here."""
    rng = random.Random(1042)
    specs = [V.change(sample(low), quality="full") for low in (False, True)]
    for i in range(count):
        low = i % 2
        changes = {key: rng.randrange(101) for key in (LOW if low else CURTAIN)}
        if low and rng.randrange(2):
            changes.update(detach=0, lock_angle=rng.randint(-45, 45))
        sp = V.change(specs[low], **changes)
        assert not V.problems(sp), (i, sp)
        assert V.write(V.read(V.write(sp))) == V.write(sp), (i, sp)
        shares = F.pose(sp)
        assert all(-1e-8 <= x <= 1 + 1e-8 for x in shares.values()), (i, sp)
        if low:
            assert not shares["loading"] or shares["neck"] == 1
            assert not shares["pickup"] or shares["support"] == shares["disconnect"] == shares["safety"] == 1
    print(count, "Full configurations passed")


if __name__ == "__main__":
    if "--random" in sys.argv:
        random_poses(int(sys.argv[-1]))
    else:
        pairs(True)
        pairs(False)
