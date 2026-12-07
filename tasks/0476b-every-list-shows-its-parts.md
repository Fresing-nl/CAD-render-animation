# 0476b – Every list shows its parts on a click: paint groups, welds, cables, hoses, cuts, lifting, labels … (and the Structure tree's choice)

**Who:** worker · **Status:** running (7 Dec) – after **0476a** (the drawing piece) and **0498** (`tree.py`) have merged; then can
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
