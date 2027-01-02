# What was red in your run (read by the lead, 2 January 2027, 23:00)

A chat of the second AI cannot read GitHub's logs, so the failing lines stand here. Mend all points of your task, run the named
tests, push **once** with `[full run]`. "Ran out of time" points were cut off, not failed: bring `main` in (`git merge origin/main`,
then `python3 tools/merge_train.py --settle`) and they run with newer times.

## 1054a (run 53356596707)
- `realapp:quiet`: "one drawing of Blender's part in the header" fails: `draw_pause` now stands in the chain
  (`_header, VIEW3D_HT_header.draw, draw_pause, _draw_view_header, _draw_header, _draw, _dummy_header`). The recorder's wrapper
  makes Blender's own header part be drawn or counted twice. Keep one drawing; do not loosen the check.
- `tests/test_workspaces_independent.py::test_nothing_on_the_allow_list_edits_the_model_by_its_name`: 208 < 207. Your new
  button made the list of buttons allowed in the Client view one longer. Look whether it belongs there; if it does, raise the
  number with a line why.
- Windows, PC check `app.speed` ("Record what is slow in a 4K window"): no answer in 4 minutes. GitHub's Windows machine has no
  graphics card that can open such a window. Without one the line must say "skipped" within seconds, never fail.
- Ran out of time: `tests/test_slots_shapes.py` (not yours).

## 1054b (run 53356137060)
- `tests/test_functions_split.py`: the entry `settings.graphics` differs from the recorded list. Meant:
  `python tests/test_functions_split.py --write`.
- Test suite piece 63: `tests/test_pccheck_split.py` or a neighbour; run that file and mend what it says.
- Ran out of time: `tests/test_van_frame_fits.py` (not yours).

## 1054f (run 53357202226, stopped in the first check)
- The PC check line `render.coast` stands at no entry of the function list (`fresing_render/core/functions/`). Nothing else ran.

## 1054g (green, not queued: one question)
- The lifting crane on the coast came out slower after the change in both tables: Build after an edit 5.36 to 14.26 s and, on
  one core, 8.05 to 15.13 s; pictures a second 1.82 to 0.87 and 2.00 to 0.82. That may be the shared machine, but it is the same
  way twice. Count instead of timing: how many times Build works the scene out (`frame_set` and view layer updates) before and
  after, for that film. Equal or fewer: say so in the report, bring `main` in, fill the Done row, push. More: mend it first.

## 1052f (run 53355482676)
- `tests/test_list_items_rule.py`: `blender/samples.py:119 remove`: `joint` is read after `joints.remove_members()` changed the
  list. Take it again by its name.
- `tests/test_flex_panel.py` and `tests/test_paths_panel.py` `::test_buttons_are_grey_when_they_cannot_work`: the panel now shows
  without a model. Meant by your task: change the test to what should hold now (the panel shows, its buttons are grey with a reason).
- `tests/test_tour_go_10.py[test_pieces]`: the check `_check_samples` finds nothing.
- `tests/test_workspaces.py`: the Client view shows `scene.start` and no button for it works there.
- `tests/test_workspaces_independent.py::test_whats_next_goes_per_project_after_a_render_and_in_the_client_view`: "What's next"
  and "Make" show together; only one may.
- `tests/test_pccheck_split.py`: the order of the lines differs (`maker.without_model`, `scene.before_import`): record it again.
- Real app: `surroundings_first` (2 checks still expect the old words of an empty project), `add_list` ("no list before there is a
  machine"), `toolbox` ("with no model open the What's next card shows the house with Bake now": this one is a real loss).

## 1052a (run 53354764661)
- `fresing_render/licenses/COMPANY-USE.md` must be a copy of `docs/COMPANY-USE.md`; the network table in it does not match the code
  (`tests/test_picture_privacy.py::test_network_table`).
- `tests/test_functions_split.py` (the new entry `scene.place_map`, and `help.about` is missing: a loss or meant?),
  `tests/test_tour_split.py`, `tests/test_pccheck_split.py`: record again when meant.
- `tests/test_ci_tools.py::test_lane_plan_web3d_picks_the_web_tests_not_milling`: your real-app test `place_map` is picked too;
  add it to the allowed names in the test.
- Windows PC check, piece p2: failed, cause not read. Ran out of time: `tests/test_tour_go_8.py` (not yours).
