"""A city bus, two axles (sizes: REF-buses.md, part 1)."""
from ..bus_frame import Bus, Step
from ._floors import ENTRY, LOW

MODULE = Bus("city", "City bus", kin=("city", "service"), ahead=2.75, arch=.17, steps=(Step("l1", 9.30, (4.50,)), Step("l2", 10.60, (4.40,)), Step("l3", 12.20, (6.35,)), Step("l4", 13.50, (7.25,))), levels={"low": LOW, "entry": ENTRY},
             doors=("front_middle", "front", "three", "front_rear"), kerb=11.2, offered=True, usual={"length": "l3", "power": "battery", "door": "swing_in", "mirror": "cameras", "on_roof": ("aircon", "rails", "antenna"), "inside": ("wheelchair",)}, often=6, about="Low floor, two or three doors")
