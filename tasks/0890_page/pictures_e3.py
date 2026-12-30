"""Task 0890e3: every picture of the page of the cutter dredger (tools/ship_pictures.py), into e3/img/c/<name>.jpg; the way of working is pictures_e2.py's.

    ~/venv/bin/python tasks/0890_page/pictures_e3.py [--only bow,side] [--quick]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import pictures_e2 as Q  # noqa: E402

DIG = {"length": 58.8, "ends": [["cutter_ladder", {"state": "dig", "pump": "yes", "depth": 14}], ["spuds", {"down": "work", "ground": 14}]], "stands": [["anchor_booms", {}]]}
MID = {"length": 49.3}
Q.SHIPS = {"c": ("cutter_dredger", [
    ({"length": 58.8}, "close", "bow,side,stern,above,aft_above,top", {}),
    ({"length": 58.8}, "close", "bridge", {}),
    ({"length": 58.8}, "close", "crown,mouth,hinge", {}),
    (DIG, "close", "side_block,pump,pump_back", {}),
    (MID, "close", "reeving,boom_end,rest,grip,carriage,hatch,valve,drums,gate,console", {}),
    ({**MID, "stands": [["floating_pipe", {}]]}, "close", "float", {}),
    ({"length": 58.8}, "close", "grey,grey_side,grey_aft,dusk", {}),
    (DIG, "close", "dig", {}),
    ({"length": 58.8}, "near", "", {"near": Q.cam([62, 34, 11], [10, 0, 4], 46), "grey_near": Q.cam([62, 34, 11], [10, 0, 4], 46, "grey")}),
    ({"length": 25.5}, "close", "", {"small": Q.cam([30, 17, 6], [3, 0, 2], 44), "small_aft": Q.cam([-27, -14, 8], [-2, 0, 2.5], 40)}),
    ({"length": 38}, "close", "", {"middle": Q.cam([46, 24, 9], [5, 0, 3], 46)}),
    ({"length": 16.5}, "close", "", {"smallest": Q.cam([20, 12, 4.5], [2.5, 0, 1.5], 44)})])}

if __name__ == "__main__":
    os.environ.setdefault("OUT", os.path.join(HERE, "e3", "img"))
    Q.main(sys.argv[1:])
