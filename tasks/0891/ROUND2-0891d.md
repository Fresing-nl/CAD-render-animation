# 0891d, round 2 – who mends and draws what

The owner on the pictures (30 Dec): **"More details, look at real ones."** The reading is `tasks/1024/d/REF.md`: read its sections "Where the mechanism breaks", "How the parts work together",
"Travel record" and your rows of the build list **before** you draw. Row and section numbers below are its. The first round's way of working still holds: `PEOPLE-KIT.md`, `MACHINE-API.md`, `MACHINE-WAY.md`.

**Order of work, for everybody**
1. What cannot work (the § rows). An engineer looks at it: a cable that ends in the air, a foot that slides over the ground under load, a pad inside the steel are wrong however good the picture is.
2. The rows named "first" (they change the picture most).
3. The rest of your rows from the top, until what is seen from 3 m is right. A row that does not fit a machine, or that turns out wrong when you look at the real one, is left out **and named with its reason**.
4. Nothing in anything else, nothing in the air: none left.

**What a detail must be:** it starts at one real thing and ends at another; it is held (clip, bolt, bracket); it moves with the part it sits on and still fits at both ends of every move. A hose has a length that stays.
No maker's name, badge, safety text or load numbers; symbols and hazard blocks are our own. Links go into your REF file, never a picture.

## Owners (one owner per file; nobody edits another's)

| Who | Files | § | Rows, first | Rows, after |
| --- | --- | --- | --- | --- |
| **T** – telehandlers site and turning | `machine_parts/telehandler_17.py`, `machine_looks/telehandler_site.py`, `machine_parts/tele_turning.py`, `machine_kinds/telehandlers.py`, new `machine_parts/telehandler_inside.py`; `tests/test_machine_telescopes*.py`, `test_telehandler_site.py` | 3, 4 (turning), 5, 6 (the 1 mm), 8 (site, turning) | 01, 04, 05, 06, 18, 23, 69 | 16, 17, 25 – 27, 30, 33 – 36, 38 – 45, 68, 70 – 74 |
| **S** – the session: small, farm, heavy, and every shared file | `tele_small.py`, `tele_farm.py`, `tele_farm_old.py`, `tele_heavy.py`, `booms.py`, `_tele.py`, `shapes.py`, `machine_arm.py`, `machine_space.py`, `machine_frame.py`, new `steering.py`, `machine_kinds/telehandlers_fixed.py`, `tools/`, the page; `tests/test_machine_telehandlers*.py`, `test_machine_frame*.py` | 8 (compact, farm, heavy), 9 | 01, 23 | 14, 15, 19, 33, 35, 37, 49 |
| **L** – boom lifts, spiders, trailers | `lift_turntable.py`, `lift_straight.py`, `lift_bent.py`, `lift_old.py`, `fold_lift.py`, `spider.py`, `trailer_lift.py`, `machine_kinds/boom_lifts.py`, `spiders.py`; `tests/test_machine_boom_lifts*.py`, `test_machine_spiders.py` | 4 (spider, trailer), 6 (straight 20 and every other boom that has the same sum), 7, 11 | 01, 02, 03, 12 | 07, 08, 20, 22, 28, 29, 31, 32, 60 – 62, 64, 66, 67 |
| **C** – scissor and mast lifts | `scissors.py`, `scissor_electric.py`, `scissor_old.py`, `scissor_rough.py`, `mast_lift.py`, `_people.py`, `machine_kinds/scissors.py`; `tests/test_machine_scissors.py` | 1, 2, 10, 11 (what is in `_people.py`) | 09, 12, 10, 13 | 11, 21, 24, 47, 48, 50 – 59, 63, 65, 67 |

`_people.py` is C's, but L's baskets use it: C keeps every function's name, order of arguments and what it draws by default; what L needs otherwise goes into L's own file. `_lift.py` belongs to 0891c: nobody changes it.
`_tele.py` (collars, pads, sections) is S's. L asks for a change with the sentence "S: …" in its report, or draws its own pads in `lift_turntable.py`.

## What S gives the others

- **Steering that really pushes: `Plan.link`.** `link(x, y, r, w)` -> `Link(rod, high, r, root, tall, beam, rim, reach)` or None, for each steered axle. The frame then makes, for every steer choice and every angle: the rod that slides
  across (node `steer_rod_f` / `_r`), a tie rod at each end (nodes `steer_link_fl` …) and the arm on each wheel's hub, their lengths kept. The axle's drawing draws only the cylinder's **barrel** (fixed), never its rod.
  `machine_parts/steering.py` holds the shapes and the sums. Units metres; `back` = from the axle to the rod, + = ahead; `high` = over the wheel's middle; `end` = the rod's ball from the machine's middle; `arm` = how far
  inside the wheel's middle the arm's ball sits, None = worked out so that both wheels follow; `rod` = the rod's radius; `root` = how far inside the wheel's middle the arm is bolted on.
- **§9:** the barrel of every cylinder is hollow to its foot (`shapes.ram_tube`).

## Limits

- Triangles, whole machine, every ready one and with the largest tool: close up ≤ 200,000, near ≤ 60,000, light ≤ 6,000. **The turning ones stand at 199,000 now, the heavy ones at 198,000**: a new detail there is paid for by
  something nobody sees (hidden faces, bolts of 14 sides, letters on tyres). `N` rows show in near and close, `C` rows close only.
- Smooth check close up under 20 places on the paint, none over 10°.
- The sizes over all stay within 3 % of the sheets (`REF-*.md`), the same at every level.
- A test file stays under 5 minutes on GitHub; a new one says `SPLIT_FROM` when it is cut from another.
- At most two programs at once per person, `OMP_NUM_THREADS=1`; no command over about a minute in the foreground.

## The checker (1023a, not on `main` yet)

```bash
ROOT=<your worktree> ~/venv/bin/python /tmp/claude-0/s/081862330527/scratchpad/bc.py <out folder> <start> [<start> …]     # ~40 to 200 s a machine; rest and at work
```
It says what overlaps and what ends in the air, with places. The numbers before round 2 are in `/tmp/claude-0/s/081862330527/scratchpad/bc0/<start>.txt`. Beside it `tools/truck_check.py <start> --ends`, as in round 1.

## What comes back

Commit on your worktree's branch as you go (never push, never `TASKS.md`, no version). At the end a report of at most 60 lines: every § and row of yours with done / left out and why; what you measured (the checker before and after,
triangles, smooth places); which real photo or drawing you held it against; what S must change; five pictures worth looking at with their commands.
