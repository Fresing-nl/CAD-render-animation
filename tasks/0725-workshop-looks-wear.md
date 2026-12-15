# 0725 – Workshop looks: weather on the doors, wear round the machine, the floor's wear map in place

**Who:** worker · **Status:** running (branch `claude/happy-gates-shq7tv`) · **Branch:** `task/0725-workshop-looks-wear` or the session's
**Started by:** lead, 15 Dec 2026 (0666 "Looks" row, 0669 G6; 0621f has merged) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/ui_maker_looks.py` (`set_weather`, `restyle`, the check), `blender/maker_looks.py`, `core/floor_wear.py`, `blender/maker_looks_floors.py`,
`blender/floor_looks.py` (`map_image`, `set_map`, `map_nodes`), `tests/test_maker_looks.py`, `tests/test_floor_wear_map.py`
**Not:** `maker_workshop.py`, `ui_maker_workshop.py` (0624b, 0625a); `ground_looks.py` (0631b / c)
**Waits for:** nothing

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## The rows (checked in the code of `main`, 15 Dec 23:30: all three still open)

1. **Weather leaves the doors new** (0666, B 0621a-1 / -2). `set_weather` restyles `MW.objects(scene)`; the doors are models of their own and keep their look. New / Used / Old
   must reach every door's leaf, frame and slats, also a door made later. The weather check (`ui_maker_looks`, "wears … not the workshop's weather") must look at the doors too – write it so that
   it fails today.
2. **The truck aisle's wear runs under the machine** (0666, B 0621e-2: traffic 0.66 there, room mean 0.15). Keep the tyre lane clear of where the machine stands: its
   footprint plus a margin, the lane bends or ends before it. No machine in the project: as today. Placing the machine anew updates the map once, at the end of the move –
   not while the mouse moves.
3. **A moved corner is slow on big projects** (0669 G6: 6.4 s at 100,000 parts, 2.0 s at 25,000). `map_image` makes a NEW picture whenever the floor's size in pixels changes, and Blender then
   rebuilds its relations. One picture of a fixed size, written in place; `fr_wm_b` already says where it lies. Pack it at save, not at every change. The floor must look as sharp as
   today: compare a still at the largest hall (120 × 40 m) before / after.

## Careful

- A project saved before this opens with the same floor look. The old map picture is replaced at the first change of the workshop, not at opening.
- The picture must be in the saved file and in a copy for a client (travel check), and survive undo.

## Done when

- a test per row that failed before; row 3 measured on the 25k and 100k ship before / after (0669's driver; target ~0.6 s / ~1.5 s on the web machine)
- three stills each New / Used / Old with doors shut, and one floor with the machine – looked at at 100 %, one contact sheet in `tasks/0725/`
- render time of the workshop within 5 % of today's
- guide ("Workshop looks"), function entries `changed="next"`, `changes/0725.md`
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

_Not started._
