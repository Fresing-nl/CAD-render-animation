# 0553c – Click pick T3: Alt+click "Pick from list" – the levels and the parts behind, a row's parts on hover

**Who:** worker · **Status:** open – can start · **Branch:** `task/0553c-pick-from-list`
**Started by:** lead, 15 Dec 2026 (owner's answers 15 Dec 22:30: all as recommended; study 0553 pick **q5 altlist ★**, 7 Dec 15:37; prep `tasks/0553c_prep/`) · **Model:** Opus ·
effort Medium (the modal list and the kept ray index touch `hover.py`, shared with 0553d – Sonnet if the lead splits off
piece (a), DESIGN §5)
**Area:** new `core/pick_list.py`, new `blender/pick_list.py`; `blender/context_menu.py` (one entry), `blender/keys.py` (one row), `fresing_render/__init__.py`
(register line), `core/functions/import_.py` (one entry), `blender/tour_sets/crane.py` (one stop), `pccheck/lines/app.py` +
`pccheck/stress.py` (one line each), `docs/guide/070-structure.md` (where "What a click picks" is) + `docs/SEARCH-WORDS.md`, tests.
**Not:** the header row, Page Up / Down, the breadcrumb (0553b – use its `set_row` / `id_of_depth`); `select_level`'s
body and the member lists (0553d); `part_show.py` and Settings > Colours (Q3); `lock.py` (declare on the class).

## Lead's review (15 Dec 2026) – read before the draft's text below

- **Since the draft (11 Dec) the way of working changed** – where the text below says otherwise, this counts: the guide is
  `docs/guide/` (one file per section; no `docs/USER-GUIDE.md`); new entries say `since="next"` / `added="next"`, What's new goes
  into `changes/0553c.md`, `tools/stamps.py --land` writes the numbers after the claim (no `tour_versions.py --record`); tour sets are in
  `fresing_render/blender/tour_sets/`; **every modal asks `hover.undo_asked(op, event)` first** (0681) and every button that
  changes the project has `UNDO` (0722's test); timing checks use `tests/steady.py` if it is on `main` (0745b).
- **Never merge the prep branch.** Start from `main`, take its new files, do its edits of existing files again by hand.
- **0553b and 0553d are merged** (0.2.481, 0.2.483): `pick.set_row`, `core/pick.id_of_depth`, `select_level`'s new body. The prep branch conflicts
  with `main` in `__init__.py`, `hover.py` and `pick.py`: take only `core/pick_list.py`, `blender/pick_list.py` and the tests from it.
- **0707 (14 Dec)** changed ties after Blender's ray in `hover.py`: the parts behind must come in the same order as a click sees
  them (the front row = what a click picks).
- Ctrl+Z while the list is open closes it and then undoes (0681's rule).

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Goal

Alt+click a part: a small list by the pointer shows its levels – the whole model down to the part – and the parts
behind it, front to back. Resting the pointer on a row shows that row's parts in the view; a click picks it. So a part
behind another, or any level in between, is one Alt+click and one click away.

## Background

- The owner (6 Dec 23:5x): *"…often it selects a part behind the one I'm trying to click. Maybe have something to easily
  select the level…"*; pick q5: *"Alt+click opens a small list: the levels and the parts behind, with their names"*.
- **Prep `tasks/0553c_prep/`** – read `DESIGN.md` (behaviour §2, files §3, interfaces §4, risks §6, the owner's
  answers §7) and `results.md`. Take from branch **`prep/0553c-pick-from-list`**: `core/pick_list.py` +
  `tests/test_pick_list.py` (8 tests), `blender/pick_list.py` (ray walk, modal list, draw, hover with a dwell, pick),
  (not its `hover.py` / `pick.py` edits: 0553d has them), `tasks/0553c_prep/ui_proto_list.py`
  (→ `tools/ui_test_pick_list.py` with a `META`), `tasks/0553c_prep/measure_list.py`.
- Prep's numbers (stress topside, 11,542 objects): opening = ray 0.7 ms + rows 1.2 ms **once the ray index survives a
  pick** (53 ms when it is made again – today every click drops it); hover of a level 80 ms median, 0.3–0.5 s for a
  whole deck (0476a's drawing); a row picked = a click (4 / 59 ms level 1). No "N below" counts – the hover label says
  how many.
- Why the app draws the list: a Blender popup says nothing about the hovered row (as task 0338's Unlock popup,
  `place_popups.py`).
- The owner's answers to DESIGN §7 (15 Dec): **Q1** a part behind is picked **alone** · **Q2** accept the 0.2 – 0.5 s on a whole deck and
  measure it on his PC (`stress.pick_list`) · **Q3** no own row in Settings (always Tint + edges) · **Q4** "Pick from list…" in
  the right-click menu.

## The work

1. **The list** (`core/pick_list.py`, `blender/pick_list.py` from the prototype): Alt+click (add-on "3D View" keymap,
   head, `CLICK` – never Blender's "Select Menu"); rows as DESIGN §2 (dot on what is picked now, "the whole model", "in
   <sub-assembly>" for a part behind, ≤ 8 behind); Up / Down / Return, Esc / right button / a click outside close; the
   wheel and middle mouse pass on. Draw with the app colour for the hovered row (`place_popups.main_colours`) at the UI
   scale; check 1.0 and 1.25 and a pointer near each edge of the view (pictures, cropped).
2. **The parts behind** (`along_ray`): one pass over `hover.box_index`; the stepped fallback without an index; a merged
   object's front member named by `hover.member_at` (no parts behind inside it – a test says so).
3. **Hover = 0476a's piece** (`part_show.show`, kind `pick`, `still=` the list is open): after `DWELL` 0.12 s, the top
   row shows nothing; cleared when the list closes. Q2: keep – no outline box.
4. **A row picked**: a level → `pick.select_level(node, front part)` + 0553b's row follows (`set_row(id_of_depth(…))`);
   a part behind → that part alone (Q1); one undo step; 2 Structure follows. Client view: no selection,
   `lock.LAST_PICK` (`fr_client_view` on the class; add it to `tests/test_client_view_frozen.py`'s list on purpose).
5. **The ray index survives a pick – already on `main`:** 0553d built it (`hover.own_selection`, `_keep_for_selection`). Use it, do
   not add the prep's `expect_selection`; leave `hover.py` and `pick.py` as they are. Prove it for the list: 0 rebuilds over
   24 openings on stress.
6. **The other way in** (Q4): "Pick from list…" in the right-click menu (`context_menu._draw`), opening the list at the
   spot that was right-clicked; Settings > Keys: a row "Alt+click – Pick from list" in Select (`blender/keys.py`).
7. **Speed**: measure with `tasks/0553c_prep/measure_list.py` on crane and stress (before / after in the report; the 100k
   ship if 0465's generator can be run in the session); `stress.pick_list` line: open + hover level 1 of the stress
   model, `ctx.metric` for each – the owner's PC answers Q2.
8. **Every visible change** (CLAUDE.md 6): guide section "Pick from list" (anchor `pick-from-list`) under "What a click
   picks", SEARCH-WORDS ("select other", "part behind", "hidden part"), a question in `tests/data/guide_questions.json`,
   function entry `structure.pick_list` (`since=`), tour stop `pick_list` (crane: Alt+click the boom's luff pin – the
   prep's spot; check: the rows, a part behind picked), PC-check line `app.pick_list`, tooltips. Nothing stored in
   projects.

## Tests

- `tests/test_pick_list.py` (pure: rows, layout in the region at any edge and scale, `row_at`, `step`, `unique_behind`).
- `tests/test_pick_list_blender.py` (bpy module, crane): `along_ray` = the stepped `hover.cast` order on 50 rays;
  `gather` rows; `pick_row` level / behind; the index kept over a pick from the list; the right-click entry opens it.
- real-app `tools/ui_test_pick_list.py` (`META` key `picklist`) from the prep's script (16 checks) + Client view, Up /
  Down / Return, the right-click way in, a pointer at the view's right edge, Ctrl+click / Shift+click still 0553a's /
  Blender's.
- lane runs while building; **one `[full run]`**; claim; merged; released.

## Done when

- [ ] Alt+click opens the list; levels + parts behind front to back; hover shows a row's parts; a click picks; Esc /
      outside close with nothing changed – in the real-app test
- [ ] the ray index is kept over the app's own pick (0 rebuilds in the stress measurement), dropped by every real change
- [ ] opening ≤ 5 ms of the app's own work on stress (median); hover numbers in the report; `stress.pick_list` line
- [ ] guide, SEARCH-WORDS, guide question, function entry, tour stop, PC-check line `app.pick_list`, tooltips, Settings >
      Keys row
- [ ] report with an **Owner's check** (≤ 5 steps on the crane: Alt+click the boom's pin, rest on BOOM.ASM, click the
      part behind, Esc) and the PC-check / Stress lines to read
- [ ] TASKS.md: this row done

## Not in this task

`pick.py`, `hover.py`; the overlay
instead of a selection (0553bd Q1); scrolling a list taller than the view.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
