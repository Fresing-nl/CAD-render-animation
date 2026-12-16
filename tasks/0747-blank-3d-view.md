# 0747 – The 3D view goes blank and every wheel tick shows an error

**Who:** worker · **Status:** done (16 Dec 2026, 0.2.579, branch `claude/admiring-euler-czatek`) · **Branch:** `task/0747-blank-3d-view` or the session's
**Started by:** lead, 15 Dec 2026 (the owner's bug, 15 Dec 23:15, on his PC) · **Model:** Opus · effort High
**Area (files you own):** `blender/view_nav.py`, `core/view_nav.py`, `blender/hover.py` (`_region_ray` only), `blender/ops_lifting.py`
(`_region_ray` only), `blender/ui_header.py` (`view_whole`, `whole_model_box`), `blender/ops_setup.py` (`FAR` in `_dress` and the window opening), the view numbers in
`blender/maker_window.py` (`_dress_view`, `frame`), `tests/test_view_nav.py`, `tools/ui_test_view_nav.py`, one PC-check line in `pccheck/lines/app.py`
**Waits for:** nothing

**Running beside it (15 Dec 23:30):** TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its end "Group of 15 Dec 23:30".
In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps both
sides' intent.

## What the owner saw

Unsaved project, **no model imported**. He built a workshop with two overhead cranes in the Surroundings maker's window (6 Cranes),
pressed Lift and move a few times, clicked once in a view (`fresing.click_pick`), changed the girders and the name. Then the **main
window's 3D view was empty grey** – no workshop, no floor, only the faint start of the grid; header, side panels and the turn
gizmo were there – while the maker's own view showed the hall normally. Each wheel tick and each middle-mouse drag over the main view put up:

```
view_nav.py line 325 (view_pivot) and line 353 (view_turn), in invoke: got = _view_under(context, event)
view_nav.py line 59, in _view_under: got = hover._region_ray(context, event)
hover.py line 682, in _region_ray: view3d_utils.region_2d_to_vector_3d(region, region.data, co)
bpy_extras/view3d_utils.py line 32: persinv = rv3d.perspective_matrix.inverted()
ValueError: Matrix.invert(ed): matrix does not have an inverse
```

So the workshop is fine; the main view's own numbers were unusable. The error boxes come on top because `_view_under` stands **outside**
the `try` of both operators, and then Blender's own zoom never runs either: the user cannot get out with the mouse.

## What the lead worked out (from the code and a calculation – not reproduced in the app)

Blender's view matrix is stored in 32-bit numbers. Its determinant comes out as exactly 0 when the near clip is tiny compared
with how far the view's centre or the world's origin is from the eye. Calculated in C with floats, 2,000 turns each, far clip 5 km, share of turns with
determinant 0:

| near clip | eye 200 m away | 400 m | 1 km | 3 km | 10 km |
| --- | --- | --- | --- | --- | --- |
| 0.00001 m (`CLIP_NEAR_MIN`) | 7 % | 7 % | 100 % | 100 % | 100 % |
| 0.0001 m | 0 | 0 | 0.4 % | 5 % | 100 % |
| 0.001 m | 0 | 0 | 0 | 0 | 0.3 % |
| 0.01 m (Blender's) | 0 | 0 | 0 | 0 | 0 |

and at the app's **`ops_setup.FAR`** (100 km, 100 km, 100 km – "nothing there", for the windows that show only a page) with distance 1 m: 1.5 % of the turns at 0.01 m,
26 – 27 % at 0.001 – 0.0001 m, 100 % at 0.00001 m.

Two candidates, neither proved:

1. **The near clip only ever goes down.** `core.clip_near_lower` (0707) lowers it to 1/100 of the depth under the pointer, down to
   1e-5 m, and nothing but Show the whole model raises it. Zoom close to or through a wall, then go far out.
   `view_whole` with **no model box** takes Blender's `view3d.view_all` and leaves the near clip as it is.
2. **The main view got `FAR`** while the maker's window was split off it, resized or closed (`_dress` writes `FAR` into every
   3D view of a window it takes for a page window). It would show exactly this: an empty view with its gizmo.

## Do

1. **Findings first.** Reproduce it in the real app (no model → workshop → two cranes → Lift and move → click, zoom, turn in both
   windows; also open / close / reopen the maker, undo, workspace change). Log `view_location`, `view_distance`, `view_rotation`,
   `clip_start`, `clip_end` of each view at every step. If the owner attached his saved project, read the same numbers from its screens first
   (never commit that file). Say in the report which candidate it is, or that it is a third. No reproduction after an honest hour: say what
   was tried, and go on with 2 – 4, which help whatever the cause.
2. **Fix the cause.** For candidate 1: a near clip that can no longer make the matrix singular for the reach of this scene, and that comes back
   up once the eye is far from everything – without bringing back 0707's fault (a close part cut away by a far one under the pointer; its tests
   stay green). For candidate 2: `FAR` only ever in a window with a page mark, and a view that has it without such a mark is put right.
3. **Never an error box, never a dead mouse.** One safe ray: a view that cannot be inverted gives None in `hover._region_ray` and its
   copy in `ops_lifting.py`. List the other callers of `region_2d_to_*` (about 15 files) in the report and route the ones that run on mouse moves through
   the same guard where that is one line; leave the rest as a list.
4. **The view heals itself.** At a wheel tick, a turn or Home over a view with unusable numbers (determinant 0, not a number, or `FAR` in a normal
   window): set the clips to what fits, and when the place itself is lost, Show the whole model – or the workshop / terrain when there is no model. One quiet
   line at the bottom: "The view was lost: showing everything again". Cost on a normal tick: measured, < 0.05 ms.
5. `view_whole` without a model frames the surroundings the maker made (workshop, else terrain) and sets the clips with `clip_range` too.

## Done when

- a test that fails before: each singular case of the table (and `FAR`) through `_region_ray`, both operators and Home – no exception, the view
  back on the scene
- the real-app test: the owner's sequence without a model, with zooming through a wall and back out to 500 m – the hall is seen, no error
- 0707's and 0564's tests unchanged and green; the tick's cost before / after in the report
- PC-check line `app.view_heals` (breaks a view on purpose, one wheel step brings it back); `changes/0747.md` in plain words; nothing new saved in projects
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

**Findings (step 1).** Reproduced in the real app (Blender 5.2.3 under xvfb, web machine, 4 cores), no model, a
30 x 15 m workshop with two cranes, the maker window opened / closed / reopened, a workspace switch: the main view
never got `ops_setup.FAR` and never a page mark (the maker window's screen is its own "temp" screen, removed on close) –
**candidate 2 was not seen**. **Candidate 1 is the cause:** main view level at the hall's front wall, the eye 0.4 mm
in front of it, wheel ticks OUT with the pointer on the wall: the first tick set the near clip to 1e-5 m (the
zoom-in floor of 0707 never lifts it on the way out), and at 241 m the view's 32-bit matrix had determinant 0 – the
owner's exact traceback (`view_nav.py` → `hover._region_ray` → `region_2d_to_vector_3d`) on every tick, the view stuck
at 241.2 m. Float32 measurement (1,000 random turns each): a fixed 1e-5 near clip is singular in 0 % at 10 m, 6.6 % at
200 m, 70.6 % at 1 km, 99.5 % at 10 km; a floor of 5e-6 x the view's reach: 0 % from 10 m to 1,000 km.

**What changed.**
- `core/view_nav.py`: `CLIP_SAFE` = 5e-6, `reach` (max of the eye's distance from the world's middle and the view
  distance), `clip_floor`, `clip_near_safe`, `usable`.
- `blender/view_nav.py`: every wheel tick / pan lifts the near clip to the floor (also when the ray hits nothing), a
  turn does at its end; `lost()` ("clip" / "place"), `heal()` (clips set to fit; a lost place → Show the whole model);
  the wheel, the middle-mouse turn and Home put a lost view right first and say "The view was lost: …" in the status
  line; never an error box (the invoke catches what is left).
- `hover._region_ray`, `ops_lifting._region_ray`: a view that cannot give a ray → None.
- `ops_setup`: `far_allowed(window)`; `FAR` (and its 1 m near clip) only in a page / output window.
- `ui_header`: `show_whole` – with no model the workshop's / terrain's box, clips from `clip_range` then the floor.
  "No model" = no model root besides the workshop doors' own (`_has_model`): the doors' root alone made it frame one
  door (found by the new real-app test; since 0746 that root also counts in `model_count`).
- `maker_window.frame`: the floor after framing.
- PC-check line `app.view_heals`; `help.view_pointer` names it (`changed="next"`); guide: a line in "Zoom and turn
  where the pointer is"; `changes/0747.md`.

**Tests.** `tests/test_view_nav.py` +35 (all fail on the old code): the floor at every near x distance of the table,
the owner's numbers singular and the ray None, `lost` clip vs place, a wheel tick heals each singular case, the
owner's sequence through the wheel, the turn and Home, FAR in the main window → the whole model, Show the whole model
without a model → the workshop, the doors not taken for the model. New real-app test `tools/ui_test_view_heal.py`
(13 checks): on the old code 6/14 – stuck at 241 m, "matrix does not have an inverse" 3 x; on the new code 13/13 –
500 m out after 77 ticks with a 2.1 mm near clip, the hall seen, one tick heals a broken view / the empty place, Home
heals. 0707's `test_hover_ray_ties.py` and 0564's `ui_test_view_nav.py` unchanged and green (24/24).

**Cost of a wheel tick** (real app, web machine, `ui_test_view_nav.py`'s own measure): before 0.47 ms mean / 1.58 ms
max, after 0.46 / 1.57 – the same. `lost()` on a normal view: 0.0026 ms per call (best of 5 x 10,000), below the
0.05 ms of the brief.

**Other `region_2d_to_*` callers left as they were** (they raise only on a view that is already lost, and the wheel,
turn and Home now heal it first): `finish_view`, `gear_window`, `joint_show`, `lesson`, `lifting`, `lifting_path`,
`maker_window`, `measure`, `ops_camera_path`, `ops_decals`, `ops_maker_plan`, `ops_maker_terrain`,
`ops_maker_workshop`, `ops_measure`, `ops_motion._raycast`, `ops_panels`, `ops_people`, `ops_place`, `ops_route`,
`ops_screen_shape`, `ops_xviews`, `own_gear_view`, `people`, `weld_symbols` (`ops_screen_models`, `gear_window` and
`own_gear_view` partly through `hover._region_ray`: safe now).

**Open points.** Zooming in through walls first and then far out can take the eye beyond 1 km, where the hall lies
behind the 1 km far clip: an empty view without any error (Home or Show the whole model brings it back) – not changed
here. Nothing new is saved in projects.

**Runs: 4.** Lane run 49673042044 green (18.5 min). `[full run]` 49676359156 green (106 min – runners scarce that
night). Landing (catch-up, ran full) 49713930106 red in one piece: my own new real-app test – task 0746, merged
meanwhile, puts the workshop round the origin and its doors' root now counts in `model_count`, so the test looked at an
empty spot and Show the whole model framed one door again; fixed (`_has_model`, the wall found by a ray) and pushed
once: 49716071005 green (11.6 min, full). Merged as 0.2.579 (main 0459a09). Queue + claim: ~2 h 25 min.

**Subagents:** none (one area, tests written by the author; no Windows code).
