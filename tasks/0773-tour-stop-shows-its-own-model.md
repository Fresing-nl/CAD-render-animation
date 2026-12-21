# 0773 – A test tour stop shows only the model it is about

**Who:** worker · **Status:** done (0.2.604) · **Branch:** `claude/confident-ritchie-sqm1ri`
**Started by:** lead, 21 Dec 2026 (owner 11:18, screenshot of stop 77 "A drawn cable route": the gantry with its hoses
and chain, the A-frame with the wire and the third model all show, "when only 1 should be") · **Model:** Opus · effort Medium
**Area:** `blender/tour.py` (`Stop`, `stop(...)`, `apply` – Go, Next, Back, the automatic run), the stops of the sets that
hold more than one model: `tour_sets/flex_drawn.py` (3 models), `winch.py` (2), `copies.py` (2), `copy.py` (2), and any
set that places more than one model by its build; `ui_tour.py` only if a row is needed; `tests/test_tour.py`.
**Not:** the lessons (0771 makes new sets – they use the new field from the start), the cable code. In `copy.py` /
`copies.py` only the existing stops' new argument (0769 may add a stop there: whoever merges second merges `main`).
**Waits for:** nothing.

## What happens

A set with several models builds them side by side in one scene (`flex_drawn`: hoses, chains, cable). Each stop is about
one of them; since 0521 Go looks through that model's close camera, but the 3D view still shows all of them (and in the
owner's view, from his own angle, the close camera does not help). A stop about the drawn cable shows the gantry, its hoses
and its chain as well.

## Do

1. **A stop names what it shows:** a new field on `stop(...)` – the model root(s) the stop is about (by the names the
   set's build gives them, as `DRAWN_CLOSE` does). A stop without it shows everything, as today.
2. **Go / Next / Back / the automatic run:** the other models of the set are hidden in the 3D view for that stop and
   shown again when the tour leaves it or moves to a stop that shows them. Hidden the way the app's own "Show only this"
   hides (in the view only, never deleted, never `hide_render` changed by surprise); a stop whose check or picture
   needs a hidden model says so and keeps it.
3. **The view goes to the stop's model:** Go frames that model (or looks through its close camera) in the owner's 3D
   view, not only `scene.camera`.
4. Every stop of `flex_drawn`, `winch`, `copies`, `copy` and any other set with several models gets the field; a stop
   that really is about all of them ("Replaced CAD parts are hidden", the kinds row) says so.
5. Saving the tour project, ending the tour, or opening another stop never leaves a model hidden.

## Done when

- [x] stop 77 "A drawn cable route" shows only the A-frame with its wire; its neighbours only theirs – a picture of
      three stops before / after (`tasks/0773/`)
- [x] every stop's check still passes; the automatic tour's pictures show one model where the stop is about one
- [x] `test_tour.py` checks that a stop's other models are hidden at Go and back after it; `changes/0773.md`
- [x] merged after a green run; report below (which stops changed, any that keep several models and why)

---

## Report (filled in by the chat that did the task)

**What changed**
- `tour.py`: `stop(..., models=…)` – the model root(s) a stop is about, by the name the set's build gives
  (`name_models(hoses=…)` → `fr_tour_model` on the root), the root's STEP name or its object name; `models=ALL` = a stop
  about every model. `apply` (Go, Next, the automatic run) first shows again what the last stop hid, then hides the set's
  other models with the eye only (`hide_set`, marked `fr_tour_hide`; never deleted, `hide_render` and the project's own
  hides untouched). What belongs to a model: its CAD tree, every object below it (joint empties, decals, a spool's rope)
  and the drawn hoses / chains / ropes, which are top-level objects – they go with the part their ends sit on
  (`_drawn_anchors`). A save shows them for the save and hides them again after it (`save_pre` / `save_post`, registered
  persistent in `ops_tour.py`), so no saved file keeps a model hidden; opening another project drops the marks with it.
- `show_in_ui`: Go also puts the 3D view's own eye on the stop's model (`context_menu.frame`), then looks through the
  camera as before – orbiting out of the camera view stays on the model.
- `pccheck/tour.py`: the automatic run's still / clip / own pictures are rendered inside `render_without_hidden` (the
  hidden models' `hide_render` on for the picture, put back after it).
- Stops: `flex_drawn` – drawn_hose, flex_kinds → hoses; drawn_chain, chain_types → the gantry; drawn_cable → the A-frame
  (their "see" texts no longer say Front / Left / Right; flex_kinds no longer describes the rope, which is not in its
  view; those five `changed="next"`); drawn_replace = ALL ("Replaced CAD parts are hidden" is about all three).
  `welds` – welds and workspace_welding → TEST.WELDMENT, welds_cad → TEST.WELDMENT.CAD (their saved scenes already hid
  the other one; nothing visible changes).
- **Sets with several models found by building all 79 sets** (more than the brief's four): welds 2, flex_drawn 3, winch 2,
  copies 2, copy 2, import 2, from_project 2, paste_across 2, maker 2 and maker_doors 2 (the mill + "Workshop doors"),
  workshop_crane 2 (mill + overhead crane), lifting / lifting_make / lifting_wrap / lifting_wrap_spreader 2 (load + crane),
  multi_lift 2, multi_window 3. **Kept on ALL** (25 stops), because each is about the models together: two copies or a
  copy beside its original (copies, copy, import ×2, from_project, paste_across), the winch with the davit (one film of
  both), the mill in its workshop / doors / under its crane (maker ×4, maker_doors, workshop_crane), every lifting stop (a
  crane lifting its load, ×14 incl. multi-crane), drawn_replace.
- `test_tour.py`: every stop's Go test now also checks that in a project of several models the stop names its model(s)
  or ALL, the others' meshes (drawn tubes included) do not show and its own does; a new test goes 77 → 76 → 78 on
  flex_drawn (hidden / back / all shown), `render_without_hidden` puts `hide_render` back, and a saved copy opens with
  nothing hidden. `tests/data/tour_dump_0585d3.json` rewritten (`--write`). Guide `140-tour.md` step 3 one paragraph;
  `changes/0773.md`.

**Tested (web machine, 4 cores):** `test_tour.py` Go + check of all 224 stops and the new test green (9 min); the named
stops again after the drawn-item fix (10 passed); `test_tour_split`, `test_pccheck`, `test_user_guide`,
`test_tour_versions` green. The guide search test failed once on my first wording ("drawn" ranked a wall question
lower) – reworded. Picture `tasks/0773/stops_75_77_before_after.png`: stops 75–77 through their close cameras, plain
solid render (hall walls left out of the picture only), before = what main showed, after = this task – 77 shows only
the A-frame with its wire.

**Runs:** 3 full runs. First `[full run]` red in 4 pieces: mine – the two new keys `fr_tour_hide`, `fr_tour_model` not
in `tests/data/compat/fields.json` (both marked derived); the tour build's time box on a slow runner; two toolbox pieces
that failed on `main`'s own code too (their 18 Nov jobs fell to the 30-day clean-up – fixed by task 0769 A, merged in).
Second `[full run]` after merging `main`: only the build time box red again (94.8 s vs 94.7 s, runner 9.6 min for a
5.4-min piece); "re-run failed jobs" green. Then claim 0.2.604, `--land` (the tour dump conflicted with 0771's new sets:
rewritten with `--write`; 0771's four new sets hold one model each – their stops pass the new check) and its run.
Note: `--land` stamped `changed=` on all 17 sets whose files got the `models=` line, so What's new marks them changed
although only flex_drawn's stops look different. The tour build time box was red twice on slow runners – it may be
near its edge (tour lane).

**Open:** the owner's own F12 render of a stop still shows the hidden models (only the automatic run leaves them out);
Blender's autosave does not call the save handlers, so an autosave file may hold a stop's hidden models (shown again by
the next Go or Show all).
