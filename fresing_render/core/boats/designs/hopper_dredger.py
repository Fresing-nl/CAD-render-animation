"""Ship that carries sand (task 0890a the first, plain; task 0890e2 the look): her sizes: tasks/0890/REF-ships.md. The draughts here are those of an empty one: with sand in her hopper she lies deeper by herself."""
from ..ship_frame import Type, start


def _pipes(L):
    """A small one works with one pipe, a large one with one on each side, the port one shorter."""
    return [["suction_pipe", {"side": "starboard"}]] if L < 125 else [["suction_pipe", {"side": "starboard"}], ["suction_pipe", {"side": "port", "long": round(.30 * L * 2) / 2}]]


DESIGN = start(Type(
    "hopper_dredger", "Dredger that carries its sand", "offshore", (70, 225, 192), ((70, 14.8, 5.6, 2.55), (92.1, 19, 7.25, 3.9), (128, 22, 10, 4.9), (155, 31, 12.8, 6.2), (201, 28, 15, 7.4)),
    usual={"hull": "dredger", "hull_bow": "bulb", "hull_full": .80, "hull_middle": .45, "hull_fore": lambda L: float(min(.235, .195 + max(0, L - 70) / 3300)) * L, "hull_fore_high": lambda L: 1.9 if L < 125 else 2.6, "house": "dredge_house", "house_at": "aft", "funnel": "none", "deck": "sand_hopper", "load": "sand", "drive": "screws", "drive_count": 2,
           "stands": _pipes, "cranes": lambda L: [["hopper_crane", {}]] if L >= 82 else [], "ends": ["dredge_bow"], "top": ["radar_mast"]},
    often={"hull": {"dredger": 1}, "house": {"dredge_house": 1}, "house_at": {"aft": 1}, "deck": {"sand_hopper": 1}, "load": {"sand": 2, "none": 1}, "drive": {"screws": 1}, "funnel": {"none": 1}}, slim=(4.4, 7.6), flat=(1.9, 6.0), free=.11, vessel="CLV", knots=13, scheme="BLUE",
    version=2, about="One long hold for sand, pipes along her sides that suck it from the seabed."))
