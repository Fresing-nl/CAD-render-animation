"""Task 0926: the offered lengths as they read, random sets 150 to 199 (see ``test_lifting_mixed_0926``; time)."""

import lifting_said_lengths as S

SPLIT_FROM = "test_lifting_mixed_0926"


def test_the_offered_lengths_level_the_load_as_they_read():
    got = S.sweep(range(150, 200), list(S.CHOICES))
    assert got["bad"] == [] and got["off"] >= 30 and got["offered"] >= 200, got
