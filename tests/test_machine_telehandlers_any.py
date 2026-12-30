"""Task 0891d: telehandlers on a fixed frame with every other piece, at any pose, and their skin close up (cut from ``test_machine_telehandlers``: too long for one file)."""
import random

import pytest
from test_machine_telehandlers import CHOICES, F, H, KINDS, STARTS, V, kit, lay, loose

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
