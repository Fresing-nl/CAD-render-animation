"""What drives the offshore ships (task 0892e): the tug's pods in rings, under ships of 40 to 130 m."""
from ..ship_frame import Drive
from .tug_pods import pod_rooms, pods

MODULES = (Drive("ship_pods", "Two pods in rings under a long stern", pods, ships=(38, 130), weight=0, asks=("spots",), what="pod", count=lambda v: 2, rooms=pod_rooms, mass=lambda v: 7.5 * v.spots[0][3] ** 2, high=lambda v: .01, limits=(26000, 7000, 900)),)
