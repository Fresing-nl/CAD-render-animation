"""A city bus that bends (sizes: REF-buses.md, part 3)."""
from ..bus_frame import Bus, Step
from ._floors import LOW

MODULE = Bus("articulated", "Articulated bus", kin=("city", "service", "articulated"), ahead=2.75, arch=.17, steps=(Step("l1", 18.10, (5.90, 11.90), (7.65,)), Step("l2", 18.75, (5.95, 12.55), (7.70,)), Step("l3", 24.70, (5.90, 11.90, 19.25), (7.65, 13.65))),
             levels={"low": LOW}, doors=("half", "four", "three"), kerb=11.2, usual={"length": "l1", "power": "battery", "door": "swing_in", "on_roof": ("aircon", "rails", "antenna"), "inside": ("wheelchair",)}, often=2, about="Two halves and a bellows")
