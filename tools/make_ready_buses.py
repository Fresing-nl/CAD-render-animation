"""The twelve buses that come with the app (task 0888g): written into ``fresing_render/data/ready_vehicles.json``, the others there stay as they are.

    ~/venv/bin/python tools/make_ready_buses.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bpy                                                    # noqa: E402, F401 - first: it brings mathutils
from fresing_render.core import vehicles as V                 # noqa: E402
from fresing_render.core.vehicles import own                  # noqa: E402


def livery(scheme, *colours, **more):
    return {"scheme": scheme, **dict(zip(("c1", "c2", "c3"), colours)), **more}


READY = (  # id, name, number, what is chosen (the rest: as ``bus_uses`` draws it for that number)
    ("bus_town", "City bus, electric", 11, dict(use="city", design="bus_city", length="l3", floor="low", doors="front_middle", power="battery", mirror="cameras", sign="12 Station", sign_colour="amber", dirt=.08,
                                                paint=livery("swoosh", "RAL 9016", "RAL 6018", "RAL 5015", name="Lijnvaro"))),
    ("bus_three_doors", "City bus with three doors", 12, dict(use="city", design="bus_city", length="l3", floor="low", doors="three", power="battery", sign="4 Centrum", dirt=.12, paint=livery("halves", "RAL 3020", "RAL 7016", "RAL 9010"))),
    ("bus_double", "Double-deck city bus", 13, dict(use="city", design="bus_double_city", length="l1", doors="front_middle", sign="58 University", sign_colour="amber", dirt=.1, paint=livery("halves", "RAL 1021", "RAL 7016", "RAL 9010"))),
    ("bus_region", "Regional line", 14, dict(use="region", design="bus_city", length="l4", power="diesel", seat="travel", sign="351 Oudermare", dirt=.3, paint=livery("line", "RAL 5015", "RAL 9010", "RAL 5010"))),
    ("bus_airport", "Airport shuttle", 15, dict(use="shuttle", design="bus_city", length="l3", floor="low", sign="Terminal 2", sign_colour="white", dirt=.05, paint=livery("diagonal", "RAL 9016", "RAL 2004", "RAL 7016"))),
    ("bus_holiday", "Holiday coach", 16, dict(use="holiday", design="bus_coach", length="l3", floor="high", rim="alloy", mirror="ears", sign="Zilverkust", dirt=.08, paint=livery("letters", "RAL 9016", name="Quarrelby Coaches"))),
    ("bus_ski", "Long coach with a ski box", 17, dict(use="holiday", design="bus_coach", length="l5", floor="high", rim="alloy", mirror="ears", at_rear=("ski_box",), sign="Berghem Tal", dirt=.35,
                                                      paint=livery("swoosh", "RAL 9006", "RAL 5010", "RAL 5015", name="MERANVO"))),
    ("bus_express", "Double-deck express coach", 18, dict(use="express", design="bus_double_coach", length="l2", sign="480 Brevholm", dirt=.15, paint=livery("one", "RAL 6018"))),
    ("bus_crew", "Crew bus for a building site", 19, dict(use="crew", design="bus_coach", length="l1", floor="high", sign="Site shuttle", dirt=.65, paint=livery("white"))),
    ("bus_school", "School bus", 20, dict(use="school_run", design="bus_old_coach", length="l2", sign="School bus", dirt=.3, paint=livery("one", "RAL 1015"))),
    ("bus_restored", "Restored city bus", 21, dict(use="museum", design="bus_old_city", length="l1", doors="front_middle", sign="8 Harbour", dirt=0.0, paint=livery("line", "RAL 1014", "RAL 3004", "RAL 3003"))),
    ("bus_camper", "Camper made of an old coach", 22, dict(use="camper", design="bus_old_coach", length="l1", at_rear=("bike_rack",), sign="Anywhere", dirt=.3, paint=livery("line", "RAL 9001", "RAL 6021", "RAL 6011"))),
)


def main():
    with open(own.READY_FILE, encoding="utf-8") as f:
        rows = [r for r in json.load(f) if not r["id"].startswith("bus_")]
    for i, name, number, hold in READY:
        sp = V.random_spec(number, hold)
        wrong = [k for k, v in hold.items() if (list(v) if isinstance(v, tuple) else v) != sp.get(k)]
        if wrong or V.problems(sp):
            raise SystemExit(f"{i}: {wrong} {V.problems(sp)}")
        rows.append({"id": i, "name": name, "vehicle": json.loads(V.write(sp))})
        print(i, V.title(sp))
    with open(own.READY_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("[\n" + ",\n".join(json.dumps(r, sort_keys=False, ensure_ascii=False) for r in rows) + "\n]\n")


if __name__ == "__main__":
    main()
