"""Truck suspension at both stops, seeds 252 to 377."""

SECS = 133

from test_truck_stops import check_stops

SPLIT_FROM = "test_truck_stops"


def test_trucks_at_full_lock():
    check_stops(252)
