"""Dredger with a cutter (task 0890e3): a pontoon that stands on a spud and swings a cutter from side to side. She has no engine to sail with: she is towed. Six real sizes, 16.5 to 58.8 m of
hull (sheets linked in the task's report); her length here is her hull's, the ladder stands out over her bow."""
from ..ship_frame import Type, start
from ..ship_pontoon import CARRY


DESIGN = start(Type(
    "cutter_dredger", "Dredger with a cutter", "offshore", (16.5, 62, 38), ((16.5, 6.0, 1.5, .8), (19.8, 7.05, 2.0, 1.25), (25.5, 7.95, 2.0, 1.15), (33, 8.8, 2.5, 1.5), (49.3, 10.5, 2.8, 1.65), (58.8, 10.5, 2.8, 1.65)),
    usual={"hull": "pontoon", "house": "cutter_house", "house_at": "fore", "funnel": "none", "deck": "cutter_deck", "load": "none", "drive": "none", "ends": lambda L: [["cutter_ladder", {"pump": "yes"} if L >= 54 else {}], ["spuds", {}]],
           "stands": lambda L: [["anchor_booms", {}]] if L >= 45 else [], "cranes": lambda L: [["pillar_jib", {}]] if L >= 30 else [], "top": []},
    slim=(2.7, 6.2), flat=(4.0, 9.0), free=.18, vessel="BARGE", knots=6, scheme="BLACK_BLUE", about="A pontoon that stands on a spud and swings a cutter over the ground from side to side."))
