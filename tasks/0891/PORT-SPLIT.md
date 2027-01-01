# How 0891e is split (port machines)

Everybody: `git merge claude/sharp-ride-4fr0r9` in your worktree first. Read `tasks/0891/MACHINE-API.md`, `MACHINE-WAY.md`, `tasks/0885/SMOOTH.md`, your part of `tasks/0891/REF-port.md`. **One owner per file; nobody pushes, nobody edits a file of another.**

| Files | Who | What |
| --- | --- | --- |
| `core/vehicles/port_kit.py` | lead | the drawing kit (`@drawn`, `slab`, `cushion`, `box`, `boss`, `pin`, `hinge`, `ladder`, `rails`, `stripes` …); need something: put it in your own file |
| `machine_parts/port_wheels.py`, `port_cabs.py`, `port_bodies.py` | lead | runs `port_twin` (twin in front, rear steers), `port_twin_old`; places `port_cab`, `port_cab_old`; bodies `port_truck`, `port_truck_old` (empty handler, container forklift, log handler), `port_reach`, `port_reach_old` |
| `machine_parts/port_reach.py`, `machine_tools/port_spreader.py`, `machine_kinds/reach_stacker.py` | lead | the boom, the spreader that turns, the kind |
| `machine_parts/port_masts.py`, `machine_tools/port_side.py`, `port_top.py`, `port_clamp.py`, `machine_kinds/empty_handler.py`, `container_forklift.py`, `log_handler.py` | helper A | two heavy masts, the side spreader for empties (one or two boxes), the frame on top, the clamp for logs and pipes, three kinds |
| `machine_parts/port_tractor.py`, `machine_tools/port_trailers.py`, `machine_kinds/terminal_tractor.py` | helper B | terminal tractor, its lifting coupling plate (an arm with `head="plate"`), yard trailers as tools (`heads=("plate",)`) with a hinge of their own |
| `machine_parts/port_harbour.py`, `machine_kinds/harbour_crane.py` | helper C | the mobile harbour crane |
| `tools/port_sheet.py`, `port_check.py`, `tests/test_machine_port.py`, `tasks/0891_page/e/` | lead | pictures, checks, tests, page |

**Look:** two looks where one sees both: today's = angular, large louvres, black trims, tinted glass; the nineties' = round hood, painted rims, square cab. A look is a frozen dataclass of numbers, not a second drawing.
**Checks for each kind before it is handed over:** `tools/port_check.py tri <kind> <size>` (no `!!`), `hits <kind> 20` (nothing over 12 mm, nothing loose, nothing "does not go"), `smooth <kind>`; three rounds of pictures beside the maker's photo from the same place, the ten largest differences written down and mended.
