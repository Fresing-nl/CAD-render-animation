# 0658 – Right-click "Find in": every list a part is in, one click to its row

**Who:** worker · **Status:** done 12 Dec 2026 – 0.2.484 · **Branch:** `claude/cad-render-task-0658-0ul49k`
**Started by:** lead, 12 Dec 2026 00:5x (owner 12 Dec 00:44: "when a part is selected and then right clicking in the view,
you get the option to find part in group, joints, structure location, paint group and painted faces and other groups
its in") · **Model:** Opus · effort High
**Area:** new `blender/find_in.py` (the reverse lookup's Blender side, the sub-menu, the operator), new
`core/find_in.py` (pure: ordering, labels, the cap), `blender/part_rows.py` (**additive**: a part → rows index next to
the group index, one function `places_of`), `blender/context_menu.py` (one sub-menu line in `_draw`; "Show in 2
Structure" moves into it), `blender/lock.py` (`ALLOWED`), `core/functions.py`, tests, `docs/USER-GUIDE.md`, the PC check
(one line), the tour (one stop, if `tour.py` is free).
**Not:** `part_show.py` / the 32 lists' `ui_*.py` (the jump uses what 0476b / 0476c made – change them only for a bug,
and say so), what one click picks (`logic.subassembly_for_pick`, the 0553 lane), the Pick from list window (0553c).

## Goal

Right-click a part in the 3D view → **Find in ›** lists every place the app knows that part: its row in 2 Structure,
its paint / look group, the groups its painted faces use, the joints and mechanisms that move it, and every other list
that holds it (welds, cables, cuts, loads, visibility sets, lead motions …). One click on an entry opens that list,
picks the row, scrolls to it and shows the row's parts (0476b's picture) – so the owner can go from a part to its
settings without hunting through panels.

## Background

- 0253 made the right-click menu (`context_menu._draw`, ~l. 138): on a part it already has **Show in 2 Structure**
  (`FRESING_OT_ctx_tree`, ~l. 409 – opens the row, picks it, scrolls it into view, opens the panel and the Fresing tab:
  the model for every jump in this task).
- 0476b made the other direction – row → parts – for **32 lists** in ONE table, `part_rows.ROWS` (~l. 398): each
  `Row` knows its property group, collection, index property, kind and how to get a row's parts. This task is that
  table read backwards. `part_rows.group_members` keeps a group index (one pass over the parts per sorting,
  `GROUP_SCANS`); painted faces live per copy in `fr_face_groups` (`faces.groups_on(ob)`, `merged.expand`).
- Not in `ROWS` but asked for: **joints** and **mechanisms** (4 Motion; `joint_show` gets the parts a joint moves,
  `joints_index` / `mechanisms_index` have their own `update=`). Cylinders are in `ROWS`.
- The owner's design rule (1 Dec): on big models an action touches only the parts it affects. The right-click menu
  must stay instant; the 100k ship is the yardstick (0465 / 0553d use it).
- In the Client view the right-click menu has only viewing entries (0253, 0449).

## Choices made by the lead (the owner may change them before the start – then this block is updated)

1. **A sub-menu "Find in ›"**, right under the part's name, in place of today's "Show in 2 Structure" (that entry becomes
   the sub-menu's first line, so nothing is lost). Sections, in this order, each with a small header, empty sections
   left out: **Structure** (the path, e.g. "Deck frame › Boom › Plate 12") · **Paint group** (the part's group; a merged
   part: the member's) · **Painted faces** (one line per other group its faces use: "4 faces · RAL 3000 Red") ·
   **Joints** ("Boom luff – moves it", "Slew – carries it" for a joint it rides on, mechanisms the same) · **Other
   lists** (the list's name + the row's label, e.g. "Welds · W12", "Visibility sets · Deck only").
2. **Many places:** at most 12 lines; past that the last line is "All 37 places…", a small window with the same
   sections and a filter box. Nothing found: one grey line "Not in any list".
3. **A click on an entry** = what "Show in 2 Structure" does today, for that list: the Fresing tab, the panel (and its
   parent panel / fold) opened, the row picked through the list's index property (so 0476b shows its parts in that
   list's look), the row scrolled into view. A row in a sub-list (a cable's contacts, a load's points) opens its parent
   row first. Painted faces: the group picked in 3 Looks' group list, the picture showing **only those faces** (0476b's
   members). A list in a panel the current workspace hides: the entry stays but greyed, tooltip "In <panel> – not in
   this workspace".
4. **Client view:** only the entries of lists the Client view shows (Structure, visibility sets …) – nothing that opens
   an editing panel.
5. **Undo:** a jump is one step that changes nothing in the project (list indexes only) – it goes in `lock.ALLOWED`.

## Do

1. **Read first:** `context_menu.py` (`_draw`, `FRESING_OT_ctx_tree`, `target_of`), `part_rows.py` (`ROWS`, `Row`,
   `parts_of`, `show_row`, the group and rule indexes), `joint_show.py` (how a joint's moved parts and riders are got),
   `tree.py` (`row_of`, `reveal`), `panels.open_to`, `faces.groups_on`, `merged.expand`, 0476b's and 0476c's reports.
2. **The reverse lookup** – `part_rows.places_of(scene, ob) -> list[Place]` (list key, row index(es) up the parent
   chain, label, how: "in it" / "moves it" / "carries it" / "faces"): built from a **part → rows index** made in the same
   pass as the group index (paint / look groups, painted faces) plus one pass over the **rows** of the other lists (a
   few hundred rows, not 100k parts) and the joints / mechanisms. Kept with the same key as `_GI` plus a generation
   number of the lists (raised by the lists' index-line set and by add / remove of rows; if that is not cheap to see,
   a count of rows per list in the key). **Never a pass over every part per right-click.**
   The pure part (sorting the places, the labels, the 12-line cap, the section order) in `core/find_in.py` with its
   own tests.
3. **The sub-menu** (`find_in.py`): a `Menu` class drawn as `layout.menu(...)` from `context_menu._draw` – one line
   there. Its places are worked out when the sub-menu **draws** (hover), not when the right-click menu opens, and kept
   for the part until the next right-click (Blender redraws menus often).
4. **The jump operator** `fresing.find_in_go` (list key, row path): as `FRESING_OT_ctx_tree`; joints / mechanisms
   through their own index (their `update=` already shows the arrow). Its status-bar line: "Boom luff: picked in
   4 Motion › Joints".
5. **Speed – measure and write in the report** (the web machine, real Blender): opening the sub-menu on (a) the CNC
   demo, (b) the 100k ship (stress model of 0465 / 0553d), first time and again; the right-click menu itself must be no
   slower than before (compare `DRAWN` timing before / after). Aim: the sub-menu under **0.1 s** on the 100k ship after
   the first index; the first index no slower than 0476b's group index (21–41 ms at 100k) + the row pass.
6. **Tests:** `tests/test_find_in.py` (core: order, labels, cap, empty); real app `ui_test_find_in.py`: a part in a paint
   group, with painted faces, moved by a joint riding on another, in a weld, a cable and a visibility set → each entry
   present and each jump picks the right row in the right panel and shows its parts; a sub-list row (a load's point)
   opens its parent; a renamed group and an undo don't give stale entries; "All n places…" past 12; Client view shows
   only its entries; Full access keeps Blender's own menu (0253's rule); `GROUP_SCANS` does not rise on a second
   right-click. **An agent that did not write the code breaks it** (CLAUDE.md section 2, "Subagents") – findings back
   to the author.
7. **Guide** (0253's right-click section): what Find in lists, one picture of the sub-menu on the demo; function entry
   `view.find_in` (`since=`); PC-check line `view.find_in` (opening time on the stress assembly); a tour stop on the
   demo if `tour.py` is free (`tour_versions.py --record`).

## Done when

- [x] Right-click a part → **Find in ›** with Structure, Paint group, Painted faces, Joints, Other lists, as above;
      "Show in 2 Structure" lives inside it
- [x] every entry jumps to its row (panel open, row picked and visible, its parts shown); sub-list rows open their
      parent; greyed when the workspace hides the panel; Client view only its entries
- [x] the sub-menu under 0.1 s on the 100k ship after the first index (measured, web machine); no pass over every part
      per right-click (`GROUP_SCANS` test)
- [x] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (demo: right-click a part on a joint → Find in ›
      Joints → the joint is picked in 4 Motion with its arrow; Find in › Paint group → the group is picked in 3 Looks)
- [x] TASKS.md: this row done

**Running beside it (12 Dec 00:5x):** `context_menu.py` – no running branch; **0553c** (Pick from list, brief later)
will add one line to the same `_draw` – whoever merges second merges `main`. `part_rows.py` – no running branch
(0553c's prep only reads it). `lock.py`: additive line only.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 12 Dec 2026. Branch `claude/cad-render-task-0658-0ul49k` (the web
session's own branch name, not `task/0658-…`).

**What changed:**
- **Right-click a part → Find in ›** (first line under the part's name; "Show in 2 Structure" is its Structure line):
  sections Structure (the right-clicked level and the part, "… › a › b › c"), Paint group, Painted faces ("4 faces ·
  Red"), Joints ("Boom luff – moves it", "Slew – carries it", mechanisms), Other lists (every `part_rows.ROWS` list,
  "Welds · W12", sub-list rows "Boom up › Turn", a person's actions). ≤ 12 lines, else 11 + **All n places…** (a
  window with a filter box); none: grey "Not in any list". `core/find_in.py` (no Blender: order, words, cap, filter,
  paths), `blender/find_in.py` (places, the menu, the jump `fresing.find_in_go`, the window `fresing.find_in_all`),
  `part_rows.places_of` (one pass over the lists' rows and the part's own parents – never over every part; the group
  index is not used).
- **The jump** picks the row through the list's own index (0476b shows its parts), opens its panel, the panel above it
  and its fold, shows the Fresing tab; joints / mechanisms through their index; painted faces: the group picked in
  3 Looks and only those faces drawn (`part_show.member_faces` now also takes a normal part's face sets – a change to
  `part_show.py` beyond a bug fix: `-1 - k` = face set k). Status line "Boom luff: picked in 4 Motion › Joints". A line
  whose row was removed / moved since the right-click is refused ("right-click the part again"), never another row.
  Workspace-hidden lists are greyed, their tooltip and a click say "In <panel> – not in this workspace"; Client view:
  only its lists (today none, so no Find in line there); both operators declared `fr_client_view`.
- The right-click menu no longer looks objects up by name per draw (`context_menu.ref`): faster than before on big
  models (below).
- Guide: section `find-in` under Keys and the right-click menu, picture `view_find_in.png`, `view_right_click.png`
  again, SEARCH-WORDS line, a guide question. Function `view.find_in` (help family, order 2865), `help.right_click`
  title. PC check `view.find_in` (Full, crane) and `stress.find_in` (Stress). Tour stop `find_in` (crane, order 1605),
  stop `keys` text. Real-app test `tools/ui_test_find_in.py` (17 checks); `ui_test_keys.py`: Return on the first entry
  now meets Find in (32 checks, unchanged count). Dumps rewritten: `tests/test_functions_split.py --write`,
  `tests/test_tour_split.py --write`; `tools/tour_versions.py --record`.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a Python module unless named):
- `tests/test_find_in.py` 36 tests (core; crane: joint, riding joint "carries it", label, visibility set, Sales /
  Client view, 12-line cap, stale rows, persons; every row of every `ROWS` list on 16 tour models found from its part
  and its jump picks it – all lists but found / visibility / riders / still / trails / nozzles / actions / lead_rows,
  which the crane tests and the PC check cover; painted faces after later paints). Real app (xvfb, real Blender):
  `ui_test_find_in` 17/17, `ui_test_keys` 32/32.
- **Speed, 100k ship** (0465's generator at 100k without the spread, scratch copy only – nothing committed; Draft
  import 246–275 s, 99,101 objects, 96,520 parts; a joint on the deck crane): places of a part 0.2–0.7 ms first,
  0.1–0.2 ms again; 0 group-index passes (0476b's index: 288–308 ms, not used). Right-click menu draw (layout stand-in,
  no graphics card): **before 17–19 ms** (a name lookup ~8 ms a call at 100k), **after: 0.1 ms without Find in, 0.3–0.8
  ms with Find in and its sub-menu.** The first measurement with lookups by name was 49–54 ms – the profile showed two
  `bpy.data.objects.get` calls, now gone.
- **CNC learning sets** (tour models mill / atc / coolant, every part): places median 0.12–0.19 ms, max 1.4 ms; at most
  12 places (the ATC's carousel disc).
- **Stress model** (small, PC check `stress.find_in`): 0.1–0.6 ms. Crane (`view.find_in`): 0.5 ms.
- Blender lays out a sub-menu when its parent menu opens (measured in the real app): the places are worked out when the
  right-click menu opens, once per right-click (not on hover as the brief said) – at the cost above.

**Independent tester** (a subagent that did not write the code; its findings came back here and were fixed, with
regression tests): (1) a greyed Structure line still jumped; (2) a kept line picked another row after a row was
removed, and named the old one; (3) a person's name with "/" broke the jump (paths are JSON now); (4) the person's jump
switched its `hide_select` off (now untouched; picking the person still makes it the active one – its actions list is
the active person's); (5) painted faces showed the faces of the first jump after a later paint (read fresh now); (6) a
merged object's hand-painted faces were given to every member (now listed only on a right-click on those faces – once
painted, they no longer say which member they came from); (7) "Rule 7 → {part_type}" (now the group it gave). Held:
broken paths refused without a traceback, no pass over every part, jumps change only indexes.

**Runs:** lane run 1 red (version stamps above the branch's version; tour record and split dumps; `ui_test_keys`'s
first entry), lane run 2 green; `[full run]` 1 red (the independent workspace test's cap on the Client view's
allow-list – Find in's two buttons; `ui_test_quiet` once, timing on a slow runner, 148/148 here and on the next run),
`[full run]` 2 red (the PC check's dump `tests/test_pccheck_split.py --write`), `[full run]` 3 red by one crash outside
this task (`test_project_files.py`'s reset with a helper thread, exit 139) – that job re-run alone: green. Claim
0.2.484 after ~4 h in the merge queue (8 tasks ahead); merge of `main` (conflicts only in lists both sides add to:
search words, guide questions, PC-check lines, the Client view's lists and counts), run in mode full (`main` brought
core files) green in 11 min; `main` had moved by queue lines only – merged again, fast-forward, the docs run on `main`
published 0.2.484 (Publish, the old version's update on Windows, Offer: green). Runs: 2 lane + 3 `[full run]` + 1 after
the merge + main's docs run.

**Open points / follow-up tasks:**
- A merged object's hand-painted faces are listed only on a right-click on those faces (see (6)).
- The Client view shows none of the lists today, so it has no Find in line; it comes by itself when a list shows there.
- 0553c (Pick from list) adds a line to the same `context_menu._draw`: whoever merges second merges `main`.

**Owner's check:** open the crane in the Learning hub (or any project with a joint), right-click the boom → **Find in ›**
→ **Boom luff – moves it**: 4 Motion > Joints opens with that joint picked and its arrow shown; right-click again →
Find in › the paint group line: 3 Looks opens with that group picked and its parts edged green.
