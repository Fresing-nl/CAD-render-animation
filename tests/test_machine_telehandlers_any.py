"""Task 0891d: telehandlers on a fixed frame with every other piece, at any pose, and their skin close up (cut from ``test_machine_telehandlers``: too long for one file)."""
import random

import pytest
from test_machine_telehandlers import CHOICES, F, H, KINDS, STARTS, V, drawn, kit, lay, loose, smooth_check

SPLIT_FROM = "test_machine_telehandlers"


@pytest.mark.parametrize("i, choices", CHOICES, ids=lambda c: c if isinstance(c, str) else "-".join(f"{k}_{v}" for k, v in c.items()))
def test_other_pieces_and_other_sizes(i, choices):
    q = lay(i, **choices)
    assert q.clashes == [] and H.hits(q) == [] and loose(q) == []
    assert kit.triangles(F.make(V.change(STARTS[i][1], **{k: v for k, v in choices.items() if not k.startswith("to_")}), "near").parts) <= 60000


@pytest.mark.parametrize("k", range(4))
@pytest.mark.parametrize("kind", KINDS)
def test_any_machine_at_any_pose(kind, k):
    """Any size, tool and pose: it draws, and its body, cab, boom and wheels keep clear of each other."""
    rng = random.Random(f"{kind}-{k}")
    d = next(d for d in F.designs() if d.id == "machine_" + kind)
    for _ in range(40):
        q = F.FRAME.layout(H.anyone(rng, [d], sizes=0.0))
        assert all(H.sentence(c.text) for c in q.clashes), q.clashes
        if not q.clashes:                                                # else a pose it refuses: a tool in the ground
            break
    assert q.clashes == []
    own = [a for a in H.hits(q) if not any(w in a[0] for w in ("LOAD", "BALE", "PALLET", "FORK", "BUCKET", "BASKET", "JIB", "HOOK", "ROPE"))]
    assert own == []


@pytest.mark.parametrize("i", ("compact_6m", "farm_7m"))                   # one that is quick to make and one that is not: the others were looked at by hand (REF-telehandlers.md)
def test_its_surfaces_stay_smooth(i):
    P = drawn(i, "close").parts
    assert kit.triangles(P) <= 200000
    got, _out = smooth_check.check(P)
    painted = [q for q in got if P[q.index].mat == "body"]
    assert len(got) <= 40 and len(painted) <= 20 and max([q.much for q in painted if q.kind != "edge"] or [0]) < 10, "\n".join(q.text() for q in [*painted, *got][:20])
