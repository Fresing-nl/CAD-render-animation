# 0658 – Right-click "Find in": every list a part is in, one click to its row

**Who:** worker · **Status:** open · **Branch:** `task/0658-find-in`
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

- [ ] Right-click a part → **Find in ›** with Structure, Paint group, Painted faces, Joints, Other lists, as above;
      "Show in 2 Structure" lives inside it
- [ ] every entry jumps to its row (panel open, row picked and visible, its parts shown); sub-list rows open their
      parent; greyed when the workspace hides the panel; Client view only its entries
- [ ] the sub-menu under 0.1 s on the 100k ship after the first index (measured, web machine); no pass over every part
      per right-click (`GROUP_SCANS` test)
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report with an **"Owner's check"** line (demo: right-click a part on a joint → Find in ›
      Joints → the joint is picked in 4 Motion with its arrow; Find in › Paint group → the group is picked in 3 Looks)
- [ ] TASKS.md: this row done

**Running beside it (12 Dec 00:5x):** `context_menu.py` – no running branch; **0553c** (Pick from list, brief later)
will add one line to the same `_draw` – whoever merges second merges `main`. `part_rows.py` – no running branch
(0553c's prep only reads it). `lock.py`: additive line only.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
