"""Pressed seams in the other half of the site machines."""

SECS = 123      # until a run has recorded it (task 1022)
import pytest
import test_site_machines as T

SPLIT_FROM = "test_site_machines"


@pytest.mark.parametrize('kind', T.KINDS[1::2])
def test_no_sheet_is_closed_with_a_folded_end(kind, monkeypatch):
    T.no_sheet_is_closed_with_a_folded_end(kind, monkeypatch)
