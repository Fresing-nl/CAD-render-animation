# 0572d – Lead motions L4: the drop-down – ◆ composites, stop chips, Show in the menu

**Who:** worker · **Status:** open – can start (0572c merged 0.2.478; 0610 merged 0.2.467) · **Branch:** `task/0572d-lead-dropdown`
**Started by:** lead, 12 Dec 2026 17:2x (study 0572, picked 7 Dec 21:46, all ★) · **Model:** Sonnet · effort Medium
**Area:** `blender/ui_lead_motions.py` (`draw_menu` and its helpers only – not `draw_editor` / `draw_bars`),
`blender/ops_lead_motions.py` (one new operator + `fresing.lead_show_all`), the Client view's allow list (its
declaration + `tests/test_client_view_frozen.py`), `blender/lessons/crane.py` (one step), the guide's Lead motions
section, tests.

## Goal

The Lead motions drop-down (top bar, right of the Fresing menu) stays short and useful on big projects: only the lead
motions ticked **"Show in the menu"** are listed; a lead motion made of lead motions is marked **◆**; its **named stops
are chips** under its slider – one click plays it to that stop (also in the Client view, where a client may play but
not edit). Show every function skips the hidden ones.

## The owner's picks (7 Dec 2026 21:46 – the table at the top of `tasks/0572-study-lead-motions-of-lead-motions.md`)

| # | Pick | For this task |
| --- | --- | --- |
| 6 | stops ★ | named stops: click a stop to play there – **chips in the drop-down**, in the Client view (0572e did the 3D page, 0572b the step "to stop") |
| 8 | follow ★ | children's sliders follow the composite; "moved by …" kept (0309's text) – **the drop-down shows it** |
| 9 | tick ★ | a tick **"Show in the menu"** per lead motion; the drop-down lists only those (`in_menu`, saved by 0572b, **not read yet**) |

## Background (read first)

- 0572b's report: `in_menu` is saved but not read; "moved by" kept; stops are `lm.stops` (name + place).
- 0572c's report (0.2.478): the editor draws the stops (`_stops`, "Add stop at Now", "Stops at the bar ends"); the strip
  shows them as ticks. Its open points (a 1 % bar on an empty lead motion; layout time) are not this task's.
- **0610's report (multi-crane lifts):** Propose makes one lead motion per crane phase with `in_menu` **off** and
  `made_by` = the lift's uid, plus a master with stops at the lift's events, and the **share bars under the master's
  slider** (one line in `ui_lead_motions.py` calling `ui_lifting_multi.py`) – keep that line working: test a lift's
  master with its bars and its event stops as chips, its crane phases not listed.
- The drop-down today: `ui_lead_motions.draw_menu` (~line 30), the panel `TOPBAR_PT_fresing_lead`, `draw_button`;
  "Show every function" = `fresing.lead_show_all` (`ops_lead_motions.py` ~206). The Client view's frozen lists in
  `tests/test_client_view_frozen.py` (`FROZEN_ALLOWED` has `fresing.lead_play`, `lead_test`, `lead_back_to_start`,
  `lead_keep_open`); every allowed operator says why (test `test_every_allowed_operator_says_why`) – 0536b's way of
  adding one is the pattern (its report: counts and the cap).
- 0572e (0.2.453) made the 3D page's stop chips – same words and order here.

## Do

1. **Show in the menu:** the drop-down lists the lead motions with `in_menu` on; a line at the end "N more not shown –
   Edit lead motions…" when some are hidden; the editor's row gets the tick (one `prop` in the editor's picked-row
   details is allowed – say where). A new lead motion: `in_menu` on (as 0572b's default – check).
2. **◆** before a composite's name (one that has child rows); its children that are not in the menu still move with it.
   "moved by <name>" under a child's slider when the composite moved it last (0309's words – keep them).
3. **Stop chips** under a lead motion's slider (a wrapping row of small buttons, names cut at ~14 characters with the
   full name as tooltip); a click plays from where the slider is to that stop at the lead motion's own pace (as
   `fresing.lead_play` does to 100 %) – new operator `fresing.lead_play_to_stop` (index + name); the chip of the stop
   the slider is at is shown pressed. Allowed in the Client view, with its "why" line.
4. **Show every function** (`fresing.lead_show_all`) skips the hidden ones – or say clearly why it should not (a test
   either way).
5. **Crane lesson step** (`blender/lessons/crane.py`): one step "Click the stop chip <name> in the Lead motions menu"
   on the lesson's own lead motion (add a stop to the lesson's model the way the lesson sets up its other data); its
   check reads the slider at the stop.
6. **Big projects:** the drop-down draws in < 1 ms with 50 lead motions of which 10 shown and 5 with 6 stops each
   (measure; a draw only reads).
7. Tests: `in_menu` filters; ◆; chips call the operator; the Client view allows it (frozen lists updated); a lift's
   master (0610) keeps its share bars and lists its event stops as chips, its phases hidden; real-app test
   `tools/ui_test_lead_dropdown.py` (menu with hidden ones, a chip click plays there, Client view click, Ctrl+Z).
8. Guide: the Lead motions section – "Show in the menu", ◆, the chips (one picture of the drop-down); search words;
   the function entry's `changed=`; tour: the existing lead-motion stop's `changed=` if it draws the drop-down.

## Done when

- [ ] the drop-down lists only "Show in the menu" ones (+ the "N more" line); ◆; "moved by" kept; stop chips play there
- [ ] Client view: chips allowed and tested; Show every function skips hidden ones
- [ ] crane lesson step; guide + picture; tests incl. 0610's lift master; draw time measured
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"**
- [ ] TASKS.md: this row done

## Not in this task

The edit window's strip and bars (0572c's, done); the 3D page (0572e's, done); the clash check along the slider (0572
pick 11, LATER – its own task); the multi-crane set-up window (0611); `props.py` (nothing new is saved).

**Running beside it (lead 12 Dec 17:2x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files):**
- **0621b–e** workshop looks (`maker_looks*.py`, `floor_looks.py`, `core/workshop_looks.py`, `core/workshop_doors.py`,
  `core/floor_wear.py`, `tools/colour_inventory.py`, `fields.json`) – 0621f after them.
- **0579b1–b3** Screens (`ops_screens.py`, `ui_screens.py`, `logic.py`, `fade.py`, `reimport.py`, `remove.py`,
  `section.py`, `core/places.py`, `item_window.py`, `ops_screens_window.py`, `ui_screens_window.py`, **`ui_topbar.py`
  one menu line**, `__init__.py`, `ops_screen_video.py`, `travel_check.py`, **`web3d.py`**, `core/travel_check.py`,
  `tests/test_client_view_frozen.py`, `fields.json`, `core/functions/scene.py`) – 0579b4 after them.
- **0604f** slings made visible (`pccheck/lines/lifting.py`, `core/functions/lifting.py`, `props_scale.py`,
  `tour_sets/lifting_wrap.py`, guide).
- **0622d** doors that open (`maker_doors.py`, `ui_maker_workshop.py`, `pccheck/heavy.py`, `pccheck/lines/scene.py`,
  `core/functions/scene.py`, guide).
- **0659a / 0659b / 0659c** the test box (`pccheck/runner.py`, `selftest.py`, `pccheck/core.py`, new `nights.py`,
  `pccheck/stress.py`, new `stress_ship.py`).
- **The same wave (briefed together, 12 Dec 17:2x):** 0549b (Look: Light · Dark · Follow Windows), 0572d (Lead motions
  drop-down), 0612 (multi-crane plan sheets), 0608 (round faces keep their own radius), 0536c (company / department unit
  presets), 0536d (shown fields), 0536e (lifting texts), 0536f (cables / sea / weather texts), 0536i (3D page + video
  in output units); 0536k (plan sheet / drawings / DXF in output units) waits for 0536e and 0612.
- **Shared one-line entries** (the guide, `docs/SEARCH-WORDS.md`, `tests/data/functions_dump.json`,
  `tests/data/guide_questions.json`, `tests/data/tour_versions.json`, `tests/data/compat/fields.json`, the Client view's
  frozen lists, a PC-check `lines/*.py` file, a `core/functions/*.py` entry, a menu line): add yours; **whoever merges
  second merges `main` and keeps both.**

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
