"""Attachment clearance, from trench tools to grabs."""

SECS = 197      # until a run has recorded it (task 1022)
import pytest
import test_attachments as T

SPLIT_FROM = "test_attachments"


@pytest.mark.parametrize('kind,size,more,tool', T.SOME[::2])
def test_nothing_is_in_anything_else_over_the_whole_way(kind, size, more, tool):
    T.nothing_is_in_anything_else_over_the_whole_way(kind, size, more, tool)
