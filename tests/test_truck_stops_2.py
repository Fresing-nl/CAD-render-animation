"""Truck suspension at both stops, seeds 126 to 251."""

SECS = 108

from test_truck_stops import check_stops

SPLIT_FROM = "test_truck_stops"


def test_trucks_at_full_lock():
    check_stops(126)
