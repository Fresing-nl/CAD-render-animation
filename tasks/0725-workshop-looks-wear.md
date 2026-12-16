# 0725 – Workshop looks: weather on the doors, wear round the machine, the floor's wear map in place

**Who:** worker · **Status:** done, 0.2.580 (branch `claude/happy-gates-shq7tv`) · **Branch:** `task/0725-workshop-looks-wear` or the session's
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

**What changed**
- **Row 1 – doors age with the hall.** `maker_looks.doors_follow` (run first in the looks' `after` hook) gives every
  piece of the "Workshop doors" root – leaves, frames, slats, panels – the look of its surface kind at the workshop's
  weather; a door made later gets it at that change. A face with a material of its own (not a workshop look) keeps it.
  The weather check (`ui_maker_looks.check_test`) now looks at every door piece and names one that wears another age.
- **Row 2 – no truck lane under the machine.** `core/floor_wear.wear_map(..., machines=)`: the truck lanes are faded to
  nothing within `KEEP_CLEAR` 1 m of a machine's footprint (ramp 1 m); a room's aisle first tries to move sideways to a
  line clear of the machine (0.25 m steps). No machine = the same map bit for bit. The footprint = the machine root's
  parts box in its own frame (`fr_wm_box`, derived), turned with the root. Place the machine's click remakes the map once
  (`maker_looks_floors.machine_moved`, called from `ops_maker_machine.py`).
- **Row 3 – a corner moved faster.** The wear map is ONE picture of 1024 x 1024 px (`floor_looks.MAP_PX`), written in
  place (`foreach_set`, no new image, no relink) and packed only at save (`save_pre` → `pack_maps`). A floor larger
  than 256 m takes a coarser cell. An old project's picture is scaled to 1024 in place at its first change (no new
  image); until then it shows as before. After undo / redo the map is written again when the workshop differs from what
  the picture shows (`undo_post` / `redo_post`).

**Tested** (each test failed before its fix): `test_maker_looks.py` (+2: every door at the weather, also one made later;
an own material kept), `test_floor_wear_map.py` (+3: aisle clear of the machine, turned / no machine, a machine filling
the room), `test_maker_looks_floors.py` (+5: same picture and nothing packed at a corner move, a client copy holds the
map, an old project's picture kept until the first change, undo shows the right map, truck lanes follow a placed
machine). Locally 379 lane tests + the tour stop maker_workshop_looks.

**Measured** (4-core web machine, background Blender, the ship test models of `pccheck/stress_ship.py`, hall 150 x 50 m;
`tasks/0725/results/`): corner move + update, median of 5 – **25k objects 1.53 s → 0.56 s, 100k 6.41 s → 2.25 s**. The
map costs 0.17 s of it; the rest (~0.38 s at 25k, ~1.9 s at 100k) is maker_workshop's own mesh update (outside this
task). Floor sharpness unchanged: a 120 x 40 m floor's still differs from main by 0.01/255 on average (max 6/255).
Render time (1280 x 720, 48 samples, CPU): six door stills 265.7 s → 265.6 s; floor with machine 81.5 → 80.1 s; the big
floor 93.5 → 95.5 s (+2 %). Contact sheet: `tasks/0725/contact_sheet.jpg` (New / Used / Old doors shut, the floor with
the machine before / after, 100 % crops).

**Runs:** one lane run (green); one `[full run]` (run 49676495374; the first `[full run]` commit changed only `tasks/`
and started no run, a comment in `maker_looks_floors.py` carried it) – red only in real-app `switch` (task 0647, "the pill
is drawn", 21/23, a known flake), one "re-run failed jobs" green; the land run (49718099345) green at once. Merged as
0.2.580: the land merge had two conflicts (the Weather line of the doors guide page, `scene.maker_machine`'s `changed=`),
settled by hand; one tasks-only merge of `main` before the fast-forward.

**Open points**
- The doors now wear the Old material, but 0621's door recipes (`maker_looks_openings.py`) age a door only at its foot:
  a roller door looks nearly the same New / Used / Old (brightness 138.5 / 137.8 / 137.0). Owner: should Old doors
  show more (streaks, dents)? A follow-up in the looks lane.
- After a model import the world's shadow-catcher floor "FR Floor" (64 x 64 m) lies over the workshop floor and renders
  it black (main too). The stills hide it. Follow-up in the scene lane (`world.update_floor`).
- `maker_workshop.place_machine` called from a script does not remake the map (outside this task's area); the click
  does, and so does the next workshop change.
- Touched outside the listed area (no other task lists them): `ops_maker_machine.py` (one call at the click),
  `tests/test_maker_looks_floors.py`.
