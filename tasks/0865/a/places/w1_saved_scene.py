"""Saved scenes and templates: which of the new choices come back? (0805 floor, 0815 Things around, ocean type for comparison)"""
from common import *
from fresing_render.blender import world, ops_main
sc = fresh("test_sea.step"); s = sc.fresing
def look(): return {k: getattr(s, k) for k in ("background", "env_look", "env_things", "sea_depth", "sea_cutaway", "sea_floor", "sea_floor_kind", "sea_floor_much", "sea_floor_shuffle", "sea_floor_left")} | {"type": s.sea.type, "clarity": getattr(s, "sea_clarity", None)}
s.background = "SEA"; s.sea.type = "TROPICAL"; s.sea_depth = 12; s.sea_cutaway = True; s.sea_floor = True; s.sea_floor_kind = "ROCK"; s.sea_floor_much = .9; s.sea_floor_shuffle = 7; s.sea_floor_left = True; up()
A = look(); states.save_shot(sc, "Tropical rock"); s.sea.type = "NORTH_SEA"; s.sea_depth = 30; s.sea_cutaway = False; s.sea_floor_kind = "MUD"; s.sea_floor_much = .2; s.sea_floor_shuffle = 1; s.sea_floor_left = False; up(); states.save_shot(sc, "North mud"); B = look()
print("Use 'Tropical rock':", states.apply_shot(sc, "Tropical rock")); C = look(); print("  came back:", [k for k in A if A[k] != B[k] and C[k] == A[k]]); print("  NOT back:", {k: (A[k], "->", C[k]) for k in A if C[k] != A[k]})
s.background = "QUAY"; s.env_look = "REAL"; s.env_things = 20; up(); states.save_shot(sc, "Quiet quay"); s.env_things = 90; states.apply_shot(sc, "Quiet quay"); print("Things around back:", s.env_things == 20)
from fresing_render.blender import workspaces as WS
sc = fresh("test_car.step"); car(sc); print("in_use names of a project whose only work is a vehicle:", WS.in_use(sc) if hasattr(WS, "in_use") else [n for n in dir(WS) if "use" in n])
