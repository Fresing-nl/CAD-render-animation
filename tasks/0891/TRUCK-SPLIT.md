# 0891c: who draws which truck

Base: `machine_parts/_lift.py`, `lift_mast.py`, `roll_wheels.py`, pattern `reach.py` + `machine_kinds/reach_truck.py`; how: `TRUCK-KIT.md`. Every machine: `kind=("forklift", "Forklift")`, `offered=False`, sizes as real steps
(`tasks/0891/REF-machines.md` section c), ids never those of an existing module (`machine_frame.SHELF` refuses a second one). Ids of machine types → what the user reads.

| Group | Machine ids and starts | Files (one owner each) |
| --- | --- | --- |
| **W** warehouse (the session itself) | `reach_truck`, `reach_fourway`, `stacker`, `pallet_ride`, `pallet_walk`, `pallet_hand`, `order_picker`, `tow_tractor`, `stacker_agv`, `aisle_manup` | `machine_parts/reach.py`, `walkie.py`, `tow.py` …, `machine_kinds/warehouse.py`, `reach_truck.py`, and the shared files above |
| **S** small counterbalance trucks | `truck_e3` electric, three wheels, 1.4 – 2 t · `truck_e4` electric, four wheels, 1.6 – 5 t · `truck_ic` diesel or gas of today, 1.6 – 5 t, guard or cab · `truck_old` the old gas one, 1.5 – 3 t, square and boxy | `machine_parts/truck_small.py` (+ `truck_small_*.py`), `truck_old.py`, `machine_kinds/trucks_small.py` |
| **B** big ones | `truck_mid` 5 – 9 t, twin or single tyres · `truck_heavy` 10 – 18 t, twin tyres, closed cab in the middle · `truck_steel` 25 – 50 t for steel and stone, a low roof for ships as a choice · `rough` rough ground, 2.5 – 5 t, big wheels in front | `machine_parts/truck_big.py` (+ `truck_big_*.py`), `rough.py`, `machine_kinds/trucks_big.py` |
| **X** special ones | `side_loader` 3 – 8 t · `four_way` for pipes and timber, 3 – 6 t · `carried` behind a truck, 2 – 3 t · `bent_aisle` narrow aisle, bent in the middle, 1.5 – 2.5 t | `machine_parts/side_loader.py`, `four_way.py`, `carried.py`, `bent_aisle.py`, `machine_kinds/trucks_special.py` |

Shared files (`_lift.py`, `lift_mast.py`, `roll_wheels.py`, `looks.py`, `machine_frame.py`, `machine_space.py`, `machine_kit.py`, tests, tools): only additions, at the end, small; named in the hand-over. Nobody but the session pushes, edits
`TASKS.md` or touches 0891a / b / h's modules.

Done = pictures from all sides at Close-up look like the real one beside its photo; the arm at both ends; `truck_check.py <starts> --ends` clean; `smooth_check.py` at Close-up under 20 places and none over 10° on paint; the smallest and the
largest size too; `pytest tests/test_machine_frame.py -k "<ids>"` green.
