# 0476b – Every list shows its parts on a click: paint groups, welds, cables, hoses, cuts, lifting, labels … (and the Structure tree's choice)

**Who:** worker · **Status:** done (0.2.416, 8 Dec) – after **0476a** (the drawing piece) and **0498** (`tree.py`) have merged; then can
start · **Branch:** `task/0476b-part-rows`
**Started by:** lead, 4 Dec 2026 17:2x (study 0476; the owner's picks 17:20 – see `tasks/0476a-show-a-rows-parts.md`) ·
**Model:** Opus · effort Medium
**Area:** new `blender/part_rows.py` (the one table of lists + the group index), `blender/props.py` (the lists' index
lines only: `update=`), `blender/welds.py` (its index line ~217), `blender/tree.py` (the Structure setting), new
`tests/test_part_rows.py`, `tools/ui_test_part_show.py` (adds to 0476a's), appends to `pccheck/checks.py`,
`blender/tour.py`, `core/functions.py`, `tools/ci_check_pccheck.py`, `docs/USER-GUIDE.md`; `blender/logic.py` **only**
if the group index needs a hook at the end of a sorting (then after 0488a has merged – it holds `logic.py`).
**Not:** `part_show` itself (0476a's – change it only for a bug, and say so), the lists' `ui_*.py` and the zoom icon
(task **0476c**), joints and mechanisms (0476a moved them onto `part_show`; keep `_joint_clicked` /
`_mechanism_clicked`), clash rows (`_clash_row_picked` keeps its red), the lists that stand for the whole model (poses,
saved scenes, paint schemes, render queue, animations) and measurements – nothing to show.

## Owner's picks

As in `tasks/0476a-show-a-rows-parts.md` "Owner's picks": a click on a row shows its parts as a picture over the view,
in the look the user chose for that **kind** of list in Settings > Colours > "Show a row's parts" (0476a built the
setting and `part_show.show(…, kind=…)`). Standards: Structure → **Selection** (today's) · paint / look groups, sorting
rules, Find & sort results → **Edges only** · welds, decals → **Edges only** · everything else → **Tint + edges**.

## Why

The owner (3 Dec): a click on a paint group, a joint, a cable … shows which parts it is. Study 0476 found ~30 lists that
do nothing on a click today; their index properties have no `update=` (41 of 42 in `props.py`), and there is no shared
"row → parts" helper – each feature has its own.

## Read first

`tasks/0476/inventory.md` (every list: panel, index property, how to get its parts, part counts – **as of 0.2.333:
grep every name and line again**), `tasks/0476-study-show-in-model.md` "Recommendation" point 8 (the group index) and
"Open points" 6 (`update=` vs `bpy.msgbus`), `blender/part_show.py` + `core/part_show.py` (0476a: `KINDS`, `show`,
`look_for`), `blender/tree.py` (`row_objects` ~134, `select_objects` ~227, `on_index_changed` ~248 – as 0498 left it),
`blender/logic.py` `parts_in_group` (~220: a pass over every sortable part per call – 45 ms Stress, ~300 ms the 100k
ship), `blender/merged.py` (a member's face set), the parts helpers: `flex.parts_of`, `paths.parts_of`,
`tracks.parts_of`, `waycover.parts_of`, `cylinders.members`, `linkages.members`, `section.target_parts`,
`lifting.load_parts`, `sequence.movers`, `tree.row_objects`.

## Do

1. **`blender/part_rows.py`:** ONE table – list → its index property, its kind (0476a's `KINDS`), how to get the row's
   parts (call the existing helpers; for lists with none – sorting rules, visibility sets, "stays still", thrusters,
   cranes, lift points, labels, trails, bits, tools, pockets, nozzles, person actions – write the smallest helper), its
   label text; and one `clicked(list_key, context)` that the `update=` callbacks call. A row whose parts are gone or
   empty shows nothing (no error).
2. **The group index:** the members of every paint / look group (merged members as their face sets), made once per
   sorting and used per click – no pass over every part on a click. Find the cheapest "a sorting happened" signal
   (a counter the sorting already bumps, the groups' own data); if it needs one line in `logic.py`, do that line after
   0488a has merged. Say in the report what you used.
3. **`update=`** on each list's index (`props.py` – the index lines only, ~25; `welds.py` ~217) →
   `part_rows.clicked`. `props.py` is a core file (a full run); **merge `main` before you start** – 0498, 0501 and 0402
   changed it in the days before.
4. **Structure (`tree.py`):** the Structure setting decides – **Selection** (standard) = today's `on_index_changed`,
   unchanged, incl. 0498's "touch only the parts it affects"; any look → `part_show` and **no** selection change; in the
   **Client view** always the picture (Tint + edges), since a selection shows nothing there. Its "Zoom to it" stays.
5. **Tests:** pure Python (the table: every list key has an index property, a kind and a helper; no list twice);
   real app on the tour's models: a click on one row of every list in the table shows its parts, the label's count =
   the helper's count; a paint group click on Stress and on the 100k ship without a pass over every part (counter guard,
   as 0469's `NAME_SCANS`); a paint group shows **Edges only** by standard and the paint's pixels stay (0476a's ΔE
   test); Structure selects by standard, shows the picture with a look chosen, and in the Client view; changing a
   kind's setting changes the next click.
6. PC-check Full line `view.part_rows` (one row of each kind on the test crane / mill shows its parts), raise
   `MIN_LINES_FULL`; a tour stop "A paint group shows its parts" (3 Looks; `tour_versions.py --record`); the
   function entries of the lists that changed get `changed=`; guide: the kinds and their lists in 0476a's section.

## Done when

- [ ] every list in the inventory that stands for parts shows them on a click, in its kind's look
- [ ] a paint group click costs no pass over every part (ship numbers in the report: before / after)
- [ ] the Structure tree selects by standard and follows the setting
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (3 Looks: click a paint group – its parts
      get green edges, the paint stays its own colour; 4 Motion > Hoses: click a hose – tinted; 2 Structure: a click
      still selects)
- [ ] TASKS.md: this row done; 0476c's row "can start"

**Running beside it:** the lead writes this block when the task can start.

## Report (filled in by the chat that did the task)

**State:** done – released in **0.2.416** (8 Dec 2026), https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.416

**What changed**
- New `blender/part_rows.py`: ONE table (`ROWS`, 32 lists) – list key → the property group that holds it, its
  collection + index property, its kind (0476a's `KINDS`), its parts helper and label; `clicked(key, owner)` (the UI's
  path, nothing in a background Blender unless `ACTIVE`), `show_row` (tests, PC check, tour), `parts_of`, `owners(scene)`
  (every list in a project). Existing helpers called where they exist (`flex` / `paths` / `tracks.parts_of`,
  `waycover.parts_of`, `cylinders.members`, `lifting.load_parts`, `joint_show.joint_parts` / `mechanism_parts`); small
  ones for the rest (rules, search results, visibility sets, still parts, thrusters, followers, lead rows, steps by
  kind, contacts, riders, wheels, cranes, lift points, labels, trails, bits, tools, pockets, nozzles, person actions).
  An empty row, or one whose parts are gone, shows nothing and ends another list's picture.
- **Index lines: get / set, not `update=`** (`props._row_shows`, 31 lines in `props.py`, 1 in `welds.py`): 0498
  measured that any set of a property with an update makes Blender work out the whole scene (0.15 s at 25k, ~0.7 s at
  100k); a get / set costs nothing. Stored as before (the ID property of the same name): saved projects read the same,
  `tests/data/compat/fields.json` unchanged. A set to the same row does nothing (as Blender's click).
- **The group index:** `part_rows.group_members` – every group's objects and a merged object's members (`merged.expand`)
  in ONE pass, kept while `(scene, object count, logic.SORT_GEN, load/undo)` is the same. **Signal used:** a new counter
  `logic.SORT_GEN`, raised at the end of `logic.apply_rules` (one line; 0488a had merged) and in `drawn.look`; plus a
  check per click that the kept parts still carry the group (a rename, a freed part → made again once), and
  load / undo / redo handlers that drop it. Sorting rules: the rule that caught each part, once per sorting + rule list.
  Cuts on a group use the index too.
- **Structure (`tree.py`):** Selection (standard) = today's `on_index_changed` unchanged (0498's "touch only what it
  affects" kept) – it also ends a list row's picture; any other look → `part_show` and no selection change; the Client
  view (`workspaces.locked`) → always the picture (Tint + edges for Selection). "Zoom to it" unchanged.
- Not wired (on purpose): joints, mechanisms, exploded views, clash rows (their own clicks), poses, saved scenes, paint
  schemes, queue, animations (whole model), picture cards (no part), decals (no list: one per part).
- PC check Full `view.part_rows` (crane: group, second group with no pass, rule, search result, visibility set,
  Structure selects; way-cover model: cover + section), `MIN_LINES_FULL` 225. Tour stop `group_parts` (3 Looks, set
  "looks"), `MIN_LINES_TOUR` 165, `MIN_CHECKS["tour"]` 165. Function `view.part_rows`. Guide: "Every list that stands
  for parts does it" (anchor `part-rows`) in 0476a's section, a table of kinds and their lists.
- Tests: `tests/test_part_rows.py` (28: the table against the classes and the `_row_shows` lines in the source, a click
  reaches the table, groups Edges only, no pass per click + one after a sorting, rename, empty row, rules + search,
  visibility set, setting change, Structure Selection / a look / Client view; one row of every list on 14 tour sets –
  label count = helper count, look = the kind's). Real app `ui_test_part_show.py` +5 checks (the click's own setter:
  group shown Edges only with no tint, edges drawn; Structure selects; Structure with a look: picture, no selection),
  `MIN_CHECKS["partshow"]` 43.

**Measured** (bpy module, 4-core web machine, Draft import; "lookup" = finding the clicked group's parts, "click" =
the whole click incl. 0476a's arrays in Edges only, no drawing):

| Model | Before: lookup per click (`parts_in_group`) | After: index made once | After: lookup per click | Click (whole) |
| --- | --- | --- | --- | --- |
| Stress (11,542 objects, 6 biggest groups 458–3,408 parts) | 30–32 ms | 40 ms | 1.3–6.6 ms | 30–126 ms |
| 100k ship (99,101 objects, groups 4,707–21,568 parts) | 276–323 ms | 376 ms | 21–41 ms | 0.24–1.0 s |

The lookup left is a check over the group's own parts (that they still carry it), not over every part. What remains
of a big click is 0476a's arrays (`part_show`). The ship: 0465's generator at 100k **without the spread** (patched in a
scratch copy only, nothing committed), as in 0476a. PC check `view.part_rows`: a second paint group click 2–3 ms.

**Found on GitHub:** the picture's "still wanted" check first held a Python reference to the list's owner; when that
owner is an item of a collection (a cable's contacts, welds) and the collection changes, Blender frees it silently and
reading it crashed (exit 139 in `ui_test_paths.py` and `ui_test_welds.py`). It now keeps the ID's name and the property
path and finds the list again at each draw (`part_rows._address` / `_resolve`; test
`test_the_picture_keeps_no_reference_to_a_list_item`).

**Runs:** 4 full runs. 1: red – the tour stop's check returned a number, not text. 2: red – the crash above (welds,
cables). 3: red only on the tour record of the Materials set (it belongs with the version raise). 4: the claim
holder's full run after merging `main` + 0.2.416, green (47983750229). The fast-forward's run on `main` was a docs run
(only task files came in between) and published the release. The claim took ~3.5 h of waiting (four other tasks).

**Owner's check:** 3 Looks: click a paint group – its parts get green edges, the paint stays its own colour, the label
at the top counts them; 4 Motion > Hoses: click a hose – tinted; 2 Structure: a click still selects (orange).

**Open points:** person actions show only the part an action works on (a walk or greet shows nothing – the person
itself is not a model part for `part_show`); the tour sets have no nozzle, cable-rider, still-part or trail rows
(checked by the table and helpers only). Subagents: none.
